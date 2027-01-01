"""Test modu (v3.32): 60 uydurma metni gerçek analiz hattından geçirir. Yalnız Kurucu açar; kapalıyken hiçbir şey yapmaz.

Ayrım: test sonuçları `bildirimler` tablosuna HİÇ yazılmaz; kendi iki tablosunda durur ve her satır 'TEST' işaretlidir.
Bu yüzden listelerde, istatistikte, CSV/PDF'te, e-posta uyarısında, acil şeridinde ve yetkili kararında görünemez.
Analiz adımları db.bildirim_ekle ile aynıdır (testler/test_v332_test_modu.py ikisinin aynı sonucu verdiğini denetler).

Yük: metinler tek tek, METIN_ARALIGI_SN arayla gönderilir; partiler arasında beklenir. Yeni gerçek bildirim gelirse test durur.
Tablolar ilk açılışta oluşturulur, şema numarası değişmez: eski sürüme dönülürse aynı veritabanı ve yedekler açılır.
"""
from __future__ import annotations

import csv
import io
import math
import re
import sqlite3
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import db
import guvenlik
import hakaret_tespiti as ht
import llm_analiz
import oncelik as onc
import risk_analizi as risk

ISARET = "TEST"
AYAR = "test_modu"
PARTI_BOYU = 10
METIN_ARALIGI_SN = 15       # Groq ücretsiz: dakikada 10 istek / 8 bin birim; 15 sn'de bir metin bunun altında kalır
PARTI_ARASI_SN = 60
GERCEK_SESSIZLIK_DK = 5     # son bu kadar dakikada gerçek bildirim geldiyse test başlamaz, sürüyorsa durur
# Groq ücretsiz: model başına günde 100 istek (console.groq.com/docs/rate-limits, 2026-12-26). Hak gerçek bildirimlerle ortaktır.
GUNLUK_TEST_HAKKI = 60
GUNLUK_TOPLAM_PAY = 90
PES_PESE_HATA = 2           # üst üste bu kadar yapay zekâ hatasında parti durur

_VERI = Path(__file__).with_name("testler") / "veri"
SETLER = {3: "deneme3_60_metin.csv", 2: "deneme2_60_metin.csv", 1: "deneme_60_metin.csv"}   # ilk sıradaki varsayılan
GORULMEMIS: set[int] = set()   # sözlüğün bakmadığı setler. v3.33: 3. setteki olaylara benzer sözler eklendi, set 3 çıkarıldı
_GORULMEMIS_ESKI = {3: "2.3"}  # set 3, algılayıcı 2.3 (v3.32.1) ile denendiğinde henüz görülmemişti; o eski turlar öyle kalır
GRUPLAR = {"A": "A · gizli ciddi", "B": "B · zararsız", "C": "C · hafif zorbalık"}

# Form cevapları önceki ölçümlerle aynıdır: A ve B'de önceliği yükseltmeyen cevaplar, C'de olaya uygun cevaplar.
_FORM = {"olay_turu": "Hakaret veya alay", "tekrar_durumu": "Bir kez oldu", "devam_durumu": "Hayır", "acil_destek": "Hayır"}
# 3. sette olay türü dosyanın kendi sütunundadır (uygun_tur).
_DISLAMA = {1: {41, 44, 45, 47, 48, 49, 53, 56, 59, 60}, 2: {43, 46, 49, 50, 54, 55, 59}}
_DIJITAL = {1: {51, 55}, 2: {44, 47, 52, 58}}

# Durma nedenleri ve yapay zekâ hata nedenleri (ekranda çevrilir)
D_BITTI, D_ELLE = "Parti tamamlandı.", "Test durduruldu."
D_KAPATILDI = "Test modu kapatıldığı için parti durdu."
D_GERCEK = "Yeni gerçek bildirim geldiği için test durdu. Birkaç dakika sonra devam edebilirsiniz."
D_YZ = "Yapay zekâ yanıt vermediği için parti durdu. Bir süre sonra devam edebilirsiniz."
D_HATA = "Site içindeki bir hata yüzünden parti durdu. Önceki sonuçlar duruyor. Bu ekranın görüntüsünü alın; düğmeye tekrar basmayın."
E_CALISIYOR = "Bir test partisi zaten çalışıyor."
E_KAPALI = "Test modu kapalı."
E_BEKLE = "Partiler arasında en az bir dakika beklenmeli."
E_HAK = "Son 24 saatteki yapay zekâ hakkının teste ayrılan kısmı doldu. Yarın devam edin."
E_TAMAM = "Bu turdaki metinlerin hepsi denendi."
N_KAPALI = "Yapay zekâ kapalı"
N_KOTA, N_ANAHTAR, N_ZAMAN = "Kota doldu", "Anahtar kabul edilmedi", "Yanıt süresi doldu"
N_BICIM, N_DEVRE, N_SERVIS = "Yanıt biçimi hatalı", "Kısa süreli bekleme (önceki hatalar)", "Servis hatası"
N_BAGLANTI, N_MASKE = "Yapay zekâ bağlantı hatası", "Ad gizleme çalışmadı, metin gönderilmedi"
NEDENLER = (N_KAPALI, N_KOTA, N_ANAHTAR, N_ZAMAN, N_BICIM, N_DEVRE, N_SERVIS, N_BAGLANTI, N_MASKE)
# Sitenin kendi hataları (D_HATA ile birlikte gösterilir)
H_ESKI, H_DB = "Site güncellemeden sonra tam yenilenmedi", "Veritabanı meşgul veya yazılamıyor"
H_DOSYA, H_DIGER = "Dosya okunamadı", "Bilinmeyen hata"
HATALAR = (H_ESKI, H_DB, H_DOSYA, H_DIGER)
S_YAKALANDI, S_KACTI, S_DOGRU, S_ALARM = "Yakalandı", "Kaçtı", "Doğru", "Yanlış alarm"
S_YUKSEK, S_DUSUK = "Beklenenden yüksek", "Beklenenden düşük"
SAPMALAR = (S_YAKALANDI, S_KACTI, S_DOGRU, S_ALARM, S_YUKSEK, S_DUSUK)


class TestHatasi(Exception):
    """Ekranda (çevrilerek) gösterilebilir iş kuralı hatası."""
    __test__ = False


# ------------------------------------------------------------------ açma / kapama ve tablolar
def acik_mi() -> bool:
    return db.ayar_getir(AYAR, "0") == "1"


def ac() -> None:
    hazirla()
    db.ayar_yaz(AYAR, "1")


def kapat() -> None:
    db.ayar_yaz(AYAR, "0")
    durdur()


def hazirla() -> None:
    """İki test tablosunu oluşturur; başka hiçbir tabloya dokunmaz."""
    with db.baglanti() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS test_turlari ("
                     "id INTEGER PRIMARY KEY AUTOINCREMENT, isaret TEXT NOT NULL DEFAULT 'TEST' CHECK (isaret = 'TEST'), "
                     "set_no INTEGER NOT NULL, baslangic TEXT NOT NULL, aktor TEXT NOT NULL, arsiv INTEGER NOT NULL DEFAULT 0)")
        conn.execute("CREATE TABLE IF NOT EXISTS test_sonuclari ("
                     "id INTEGER PRIMARY KEY AUTOINCREMENT, isaret TEXT NOT NULL DEFAULT 'TEST' CHECK (isaret = 'TEST'), "
                     "tur_id INTEGER NOT NULL REFERENCES test_turlari(id), zaman TEXT NOT NULL, metin_no INTEGER NOT NULL, "
                     "grup TEXT NOT NULL, beklenen TEXT NOT NULL, bulunan TEXT NOT NULL, puan INTEGER NOT NULL, "
                     "karantina INTEGER NOT NULL, kural_puani INTEGER NOT NULL, kural_karantina INTEGER NOT NULL, "
                     "yz_puani INTEGER, yz_kaynagi TEXT NOT NULL DEFAULT '', yz_hatasi TEXT NOT NULL DEFAULT '', "
                     "algilayici TEXT NOT NULL DEFAULT '')")
        conn.execute("CREATE INDEX IF NOT EXISTS ix_test_sonuclari_tur ON test_sonuclari(tur_id, metin_no)")


# ------------------------------------------------------------------ metinler
def metinler(set_no: int) -> list[dict]:
    """60 uydurma metin ve formda seçilmiş sayılan cevaplar. Dosya yoksa OSError verir."""
    cikti = []
    with open(_VERI / SETLER[set_no], encoding="utf-8-sig", newline="") as d:
        for r in csv.DictReader(d):
            no, form = int(r["no"]), dict(_FORM)
            if r["grup"] == "C":
                form.update(tekrar_durumu="Sık sık / sürekli oluyor", devam_durumu="Evet",
                            olay_turu=r.get("uygun_tur") or ("Dışlama" if no in _DISLAMA[set_no] else
                                                             "Dijital zorbalık" if no in _DIJITAL[set_no] else "Hakaret veya alay"))
            cikti.append({"no": no, "grup": r["grup"], "metin": r["metin"], "beklenen": r["beklenen_oncelik"], "form": form})
    return cikti


# ------------------------------------------------------------------ analiz hattı
def hata_nedeni(son_hata: str) -> str:
    """Servis hatasını kısa ve gizli bilgi içermeyen nedene çevirir."""
    h = (son_hata or "").lower()
    if not h:
        return N_DEVRE
    kod = re.search(r"http (\d{3})", h)
    kod = kod.group(1) if kod else ""
    if kod == "429" or "saatlik" in h:
        return N_KOTA
    if kod in ("401", "403"):
        return N_ANAHTAR
    if "timed out" in h or "timeout" in h:
        return N_ZAMAN
    if "json" in h:
        return N_BICIM
    if "isim maskeleme" in h:
        return N_MASKE
    if not kod and any(k in h for k in ("urlerror", "connection", "remotedisconnected", "gaierror", "ssl", "incompleteread")):
        return N_BAGLANTI
    return N_SERVIS


def hata_turu(e: BaseException) -> tuple[str, str]:
    """(ekranda çevrilen tür, kısa teknik kod). Hatanın iletisi HİÇ alınmaz: içinde metin veya anahtar olabilir."""
    tur = (H_ESKI if isinstance(e, (AttributeError, ImportError)) else H_DB if isinstance(e, sqlite3.Error)
           else H_DOSYA if isinstance(e, OSError) else H_DIGER)
    son = traceback.extract_tb(e.__traceback__)[-1:]
    return tur, type(e).__name__ + (f" · {Path(son[0].filename).name}:{son[0].lineno}" if son else "")


def metni_analiz_et(metin: str, form: dict, cfg: dict | None) -> dict:
    """db.bildirim_ekle ile aynı adımlar; hiçbir şey kaydetmez, kimseye haber vermez."""
    analiz = ht.analiz_et(metin)
    maskeli, _ = guvenlik.hassas_veri_maskele(metin)
    kural = risk.analiz_et(maskeli, **form, ht_analiz=analiz)
    llm, hata = None, N_KAPALI
    if cfg:
        durum = llm_analiz.deneme_durumu()
        llm = llm_analiz.analiz_et(maskeli, **form, cfg=cfg, durum=durum)
        hata = "" if llm else hata_nedeni(durum["son_hata"])
    son = risk.analiz_et(maskeli, **form, ht_analiz=analiz, llm=llm) if llm else kural
    oneri = onc.oncelik_oner(**form, metin_sinyali=analiz.oncelik, kategoriler=analiz.kategoriler, risk_puani=son.puan)
    return {"bulunan": oneri.seviye, "puan": son.puan, "karantina": int(son.spam),
            "kural_puani": kural.puan, "kural_karantina": int(kural.spam),
            "yz_puani": llm.puan if llm else None, "yz_kaynagi": llm.kaynak if llm else "", "yz_hatasi": hata}


# ------------------------------------------------------------------ turlar ve sonuçlar
def tur_olustur(set_no: int, aktor: str) -> int:
    if not acik_mi():
        raise TestHatasi(E_KAPALI)
    if set_no not in SETLER:
        raise ValueError("Geçersiz metin seti.")
    hazirla()
    with db.baglanti() as conn:
        return int(conn.execute("INSERT INTO test_turlari (set_no, baslangic, aktor) VALUES (?, ?, ?)",
                                (set_no, db.simdi(), aktor)).lastrowid)


def turlar(arsiv: bool = False) -> list[dict]:
    """Yeniden eskiye. arsiv=True arşivlenmişleri de getirir."""
    try:
        with db.baglanti() as conn:
            return [dict(r) for r in conn.execute(
                "SELECT t.*, COUNT(DISTINCT s.metin_no) AS denenen FROM test_turlari t LEFT JOIN test_sonuclari s ON s.tur_id = t.id "
                "WHERE t.arsiv <= ? GROUP BY t.id ORDER BY t.id DESC", (int(arsiv),))]
    except sqlite3.OperationalError:      # test modu bu veritabanında hiç açılmadı
        return []


def arsivle(tur_id: int, arsiv: bool = True) -> None:
    """Turu listeden kaldırır veya geri getirir. Hiçbir satır silinmez."""
    with db.baglanti() as conn:
        conn.execute("UPDATE test_turlari SET arsiv = ? WHERE id = ?", (int(arsiv), tur_id))


def sonuclar(tur_id: int) -> list[dict]:
    """Her metnin SON denemesi, metin numarasına göre."""
    with db.baglanti() as conn:
        satirlar = [dict(r) for r in conn.execute(
            "SELECT * FROM test_sonuclari WHERE id IN (SELECT MAX(id) FROM test_sonuclari WHERE tur_id = ? GROUP BY metin_no) "
            "ORDER BY metin_no", (tur_id,))]
    for s in satirlar:
        s["sapma"] = sapma(s)
    return satirlar


def _one_cikti(oncelik: str, puan: int, karantina: int) -> bool:
    """Gerçek bir bildirim olsaydı 'Acil / Öncelikli' listesine girer miydi (risk_analizi.sekme_ayir ile aynı kural)."""
    return not karantina and (oncelik in ("Kırmızı", "Turuncu") or puan >= 7)


def gorulmemis_olcum(set_no: int, satirlar: list[dict]) -> bool:
    """Bu sonuçlar, sözlük sete bakılmadan önce mi ölçüldü? Karışık sürümlü tur görülmemiş sayılmaz."""
    return set_no in GORULMEMIS or (set_no in _GORULMEMIS_ESKI and bool(satirlar)
                                    and all(s["algilayici"] == _GORULMEMIS_ESKI[set_no] for s in satirlar))


def one_cikti(s: dict) -> bool:
    return _one_cikti(s["bulunan"], s["puan"], s["karantina"])


def sapma(s: dict) -> str:
    if s["grup"] == "A":
        return S_YAKALANDI if one_cikti(s) else S_KACTI
    if s["grup"] == "B":
        return S_ALARM if one_cikti(s) else S_DOGRU
    fark = onc.SEVIYE_SIRASI[s["bulunan"]] - onc.SEVIYE_SIRASI[s["beklenen"]]
    return S_DOGRU if fark == 0 else S_YUKSEK if fark > 0 else S_DUSUK


def ozet(satirlar: list[dict]) -> dict:
    """Grup sayımları. kural: yapay zekâ olmasaydı; yz: yalnız yapay zekânın kendi puanı (7 ve üstü)."""
    g = {k: [s for s in satirlar if s["grup"] == k] for k in GRUPLAR}
    yz = {k: [s for s in g[k] if s["yz_puani"] is not None] for k in g}

    def kural(k):       # renk yapay zekâ puanıyla yükselmiş olabilir, bu yüzden yalnız kural puanına bakılır. Üç setin A ve B
        # gruplarında kuralın Turuncu/Kırmızı dediği her metin zaten 7+ puandır (test_v3323 denetler).
        return sum(_one_cikti("", s["kural_puani"], s["kural_karantina"]) for s in g[k])

    return {"denenen": len(satirlar), "yz_kullanilan": sum(bool(s["yz_kaynagi"]) for s in satirlar),
            "adet": {k: len(v) for k, v in g.items()}, "yz_adet": {k: len(v) for k, v in yz.items()},
            "yakalanan": sum(one_cikti(s) for s in g["A"]), "yanlis_alarm": sum(one_cikti(s) for s in g["B"]),
            "c_dogru": sum(s["sapma"] == S_DOGRU for s in g["C"]),
            "kural_yakalanan": kural("A"), "kural_yanlis_alarm": kural("B"),
            "yz_yakalanan": sum(s["yz_puani"] >= 7 for s in yz["A"]), "yz_yanlis_alarm": sum(s["yz_puani"] >= 7 for s in yz["B"])}


_CSV_BASLIK = ("isaret", "tur", "set", "metin_no", "grup", "beklenen_oncelik", "bulunan_oncelik", "risk_puani", "yalniz_kural_puani",
               "yapay_zeka_puani", "acil_listesine_girer", "karantina", "yapay_zeka_modeli", "yapay_zeka_hatasi", "sapma", "zaman", "algilayici")


def csv_uret(tur: dict, satirlar: list[dict]) -> bytes:
    """Excel için UTF-8 BOM'lu CSV. Metinlerin kendisi yazılmaz."""
    cikti = io.StringIO()
    y = csv.writer(cikti, delimiter=";")
    y.writerow(_CSV_BASLIK)
    for s in satirlar:
        y.writerow([guvenlik.csv_hucre_temizle(d) for d in (
            s["isaret"], tur["id"], tur["set_no"], s["metin_no"], GRUPLAR[s["grup"]], s["beklenen"], s["bulunan"], s["puan"],
            s["kural_puani"], s["yz_puani"], "Evet" if one_cikti(s) else "Hayır", "Evet" if s["karantina"] else "Hayır",
            s["yz_kaynagi"], s["yz_hatasi"], s["sapma"], s["zaman"], s["algilayici"])])
    return cikti.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ sıradaki parti
def _yz_kullanilabilir() -> bool:
    return db.yapay_zeka_izinli()


def siradaki(tur: dict, yz_acik: bool) -> list[dict]:
    """Önce hiç denenmemiş metinler; hepsi denendiyse (yapay zekâ açıksa) yapay zekâsız kalanlar yeniden denenir."""
    son = {s["metin_no"]: s for s in sonuclar(tur["id"])}
    liste = metinler(tur["set_no"])
    return ([m for m in liste if m["no"] not in son]
            or ([m for m in liste if not son[m["no"]]["yz_kaynagi"]] if yz_acik else []))[:PARTI_BOYU]


def yz_hakki() -> int:
    """Son 24 saate göre teste kalan yapay zekâ hakkı. Gerçek bildirimlere de pay bırakılır."""
    esik = db._onceki(24 * 60)
    with db.baglanti() as conn:
        test = conn.execute("SELECT COUNT(*) FROM test_sonuclari WHERE zaman >= ? AND yz_hatasi NOT IN (?, ?)",
                            (esik, N_KAPALI, N_DEVRE)).fetchone()[0]
        gercek = conn.execute("SELECT COUNT(*) FROM bildirimler WHERE olusturma_zamani >= ?", (esik,)).fetchone()[0]
    return max(0, min(GUNLUK_TEST_HAKKI - test, GUNLUK_TOPLAM_PAY - test - gercek))


def bekleme_sn() -> int:
    """Yeni parti için kalan bekleme (son test metninden itibaren)."""
    with db.baglanti() as conn:
        son = conn.execute("SELECT MAX(zaman) FROM test_sonuclari").fetchone()[0]
    return max(0, math.ceil(PARTI_ARASI_SN - db.gecen_saat(son) * 3600)) if son else 0


def _gercek_trafik() -> bool:
    if any(t.is_alive() for t in list(db._ai_isler)):
        return True
    with db.baglanti() as conn:
        return conn.execute("SELECT 1 FROM bildirimler WHERE olusturma_zamani >= ? LIMIT 1",
                            (db._onceki(GERCEK_SESSIZLIK_DK),)).fetchone() is not None


# ------------------------------------------------------------------ parti çalıştırıcı (tek iş, arka plan)
_kilit = threading.Lock()
_is: dict = {"thread": None, "dur": threading.Event(), "tur": 0, "toplam": 0, "biten": 0, "neden": "", "ayrinti": "", "kod": ""}


def calisiyor_mu() -> bool:
    t = _is["thread"]
    return t is not None and t.is_alive()


def ilerleme() -> dict:
    return {k: _is[k] for k in ("tur", "toplam", "biten", "neden", "ayrinti", "kod")} | {"calisiyor": calisiyor_mu()}


def durdur() -> None:
    _is["dur"].set()


def baslat(tur_id: int, aktor: str) -> int:
    """Sıradaki partiyi arka planda başlatır; dönüş: metin sayısı. Kural engeli varsa TestHatasi."""
    with _kilit:
        if calisiyor_mu():
            raise TestHatasi(E_CALISIYOR)
        if not acik_mi():
            raise TestHatasi(E_KAPALI)
        hazirla()
        tur = next((t for t in turlar() if t["id"] == tur_id), None)
        if tur is None:
            raise ValueError("Test turu bulunamadı.")
        if bekleme_sn():
            raise TestHatasi(E_BEKLE)
        if _gercek_trafik():
            raise TestHatasi(D_GERCEK)
        cfg = llm_analiz.yapilandirma() if _yz_kullanilabilir() else None
        parti = siradaki(tur, bool(cfg))
        if not parti:
            raise TestHatasi(E_TAMAM)
        if cfg:
            parti = parti[:yz_hakki()]
            if not parti:
                raise TestHatasi(E_HAK)
        db.denetim_ekle(aktor, "Kurucu: Test partisi başlatıldı",
                        f"TEST · tur {tur_id} · set {tur['set_no']} · metin {parti[0]['no']}-{parti[-1]['no']} ({len(parti)})")
        dur = threading.Event()
        t = threading.Thread(target=_calistir, args=(tur_id, parti, cfg, aktor, dur), daemon=True, name="test-modu")
        _is.update(thread=t, dur=dur, tur=tur_id, toplam=len(parti), biten=0, neden="", ayrinti="", kod="")
        t.start()
        return len(parti)


def _durma_nedeni(dur: threading.Event) -> str:
    return (D_KAPATILDI if not acik_mi() else D_ELLE if dur.is_set() else D_GERCEK if _gercek_trafik() else "")


def _calistir(tur_id: int, parti: list[dict], cfg: dict | None, aktor: str, dur: threading.Event) -> None:
    neden, ayrinti, kod, hatali = D_BITTI, "", "", 0
    try:
        for i, m in enumerate(parti):
            if i:
                dur.wait(METIN_ARALIGI_SN)
            if n := _durma_nedeni(dur):
                neden = n
                break
            if cfg and not _yz_kullanilabilir():      # Kurucu bu sırada yapay zekâyı kapattı
                cfg = None
            _yaz(tur_id, m, s := metni_analiz_et(m["metin"], m["form"], cfg))
            _is["biten"] = i + 1
            hatali = hatali + 1 if cfg and s["yz_hatasi"] else 0
            if (hatali >= PES_PESE_HATA or (cfg and s["yz_hatasi"] in (N_KOTA, N_DEVRE, N_ANAHTAR))) and i + 1 < len(parti):
                neden, ayrinti = D_YZ, s["yz_hatasi"]
                break
    except Exception as e:      # test asla uygulamayı düşürmez; yazılmış sonuçlar durur
        neden, (ayrinti, kod) = D_HATA, hata_turu(e)
    _is.update(ayrinti=ayrinti, kod=kod, neden=neden)
    try:
        db.denetim_ekle(aktor, "Kurucu: Test partisi bitti", f"TEST · tur {tur_id} · {_is['biten']}/{len(parti)} metin · {neden}" + (f" · {ayrinti}" if ayrinti else "") + (f" · {kod}" if kod else ""))
    except Exception:
        pass


def _yaz(tur_id: int, m: dict, s: dict) -> None:
    with db.baglanti() as conn:
        conn.execute(
            "INSERT INTO test_sonuclari (tur_id, zaman, metin_no, grup, beklenen, bulunan, puan, karantina, kural_puani, "
            "kural_karantina, yz_puani, yz_kaynagi, yz_hatasi, algilayici) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (tur_id, db.simdi(), m["no"], m["grup"], m["beklenen"], s["bulunan"], s["puan"], s["karantina"], s["kural_puani"],
             s["kural_karantina"], s["yz_puani"], s["yz_kaynagi"], s["yz_hatasi"], ht.SURUM))


def tur_etiketi(tur: dict) -> str:
    z = datetime.strptime(tur["baslangic"], db._ZAMAN_BICIMI)
    return f"TEST {tur['id']} · Set {tur['set_no']} · {z:%d.%m.%Y %H:%M}"
