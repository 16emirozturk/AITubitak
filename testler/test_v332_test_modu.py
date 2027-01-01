"""v3.32: Test modu (yalnızca SENTETİK veri, ağ yok). Test kayıtları gerçek kayıtlara hiçbir yerden karışmaz."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
import time
import urllib.error
from pathlib import Path

import pytest

import db
import eposta_uyari
import guvenlik
import i18n
import i18n_v332
import isim_maskeleme
import llm_analiz
import oncelik as onc
import rapor_modern
import risk_analizi as risk
import test_modu as tm

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

KOK = Path(__file__).resolve().parents[1]
APP = str(KOK / "app.py")
HESAPLAR = {
    "yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)},
    "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)},
}
CFG = {"saglayici": "groq", "api_anahtari": "gsk_test_anahtari_1234", "model": "openai/gpt-oss-120b"}
AI = {"saglayici": "groq", "api_anahtari": "gsk_test_anahtari_1234"}
SESSIZ = dict(olay_turu="Dışlama", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Birkaç kez oldu",
              aciklama="Teneffüste beni oyuna almıyorlar", anonim=True, devam_durumu="Hayır", acil_destek="Hayır")


def _yanit(puan=8, spam=False, ozet="Sentetik özet."):
    return {"choices": [{"message": {"content": json.dumps({"risk_puani": puan, "ozet": ozet, "spam": spam, "spam_nedeni": ""})}}]}


@pytest.fixture(autouse=True)
def _sifirla(monkeypatch):
    monkeypatch.setattr(tm, "METIN_ARALIGI_SN", 0)
    monkeypatch.setattr(tm, "PARTI_ARASI_SN", 0)
    monkeypatch.setattr(llm_analiz, "ZORLA_KAPALI", False)
    monkeypatch.setattr(llm_analiz, "_durum", {"hata": 0, "engel_bitis": 0.0, "son_hata": ""})
    monkeypatch.setattr(llm_analiz, "_tercih", {})
    llm_analiz._cagri_zamanlari.clear()
    tm._is.update(thread=None, tur=0, toplam=0, biten=0, neden="")
    yield
    tm.durdur()
    _bekle()


@pytest.fixture
def groq(temiz_veritabani, monkeypatch):
    """Sahte Groq: istekleri kaydeder; davranis(govde) yanıt döndürür veya hata fırlatır."""
    db.ayar_yaz(db.YAPAY_ZEKA_IZNI, "acik")      # v3.34: yapay zekâ varsayılan kapalı
    class G:
        istekler: list = []
        davranis = staticmethod(lambda govde: _yanit())
    G.istekler = []

    def cagri(url, basliklar, govde, sure):
        G.istekler.append(govde)
        return G.davranis(govde)
    monkeypatch.setattr(llm_analiz, "_http_cagri", cagri)
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: dict(CFG))
    return G


def _bekle():
    t = tm._is["thread"]
    if t is not None:
        t.join(30)
        assert not t.is_alive()


def _parti(tur):
    n = tm.baslat(tur, "kurucu_test")
    _bekle()
    return n


def _ac_ve_tur(set_no=3):
    tm.ac()
    return tm.tur_olustur(set_no, "kurucu_test")


def _gunluk():
    return [r["islem"] for r in db.denetim_getir()]


# ------------------------------------------------------------------ metinler
@pytest.mark.parametrize("set_no", [1, 2, 3])
def test_metinler_eksiksiz(set_no):
    m = tm.metinler(set_no)
    assert [x["no"] for x in m] == list(range(1, 61))
    assert [x["grup"] for x in m] == ["A"] * 20 + ["B"] * 20 + ["C"] * 20
    assert all(x["beklenen"] in onc.SEVIYELER and x["form"]["olay_turu"] in db.OLAY_TURLERI for x in m)


def test_ucuncu_set_degismedi():
    """Rapordaki ölçüm (v3.31.0, v3.32.1) bu setle yapıldı; dosya o ölçümde kullanılan dosyanın aynısı olmalı.
    v3.33'te sözlüğe benzer sözler eklendiği için set artık görülmemiş veri değildir."""
    veri = (KOK / "testler" / "veri" / tm.SETLER[3]).read_bytes()
    assert hashlib.sha256(veri).hexdigest() == "4f08b1a20d0a74c672b744e741f78f9da5928934beff0dc3a707bf58d61c0721"
    assert next(iter(tm.SETLER)) == 3 and tm.GORULMEMIS == set()


# ------------------------------------------------------------------ gerçek analiz hattıyla aynı sonuç
@pytest.mark.parametrize("arka_plan", [False, True])
def test_gercek_bildirimle_ayni_sonuc(temiz_veritabani, groq, monkeypatch, arka_plan):
    """Her metin hem test modundan hem db.bildirim_ekle'den geçer; öncelik, puan ve karantina aynı çıkmalı."""
    def davranis(govde):       # metne göre değişen, tekrarlanabilir puan ve spam kararı
        h = hashlib.sha256(govde["messages"][1]["content"].encode()).digest()
        return _yanit(puan=h[0] % 10 + 1, spam=h[1] % 5 == 0)
    groq.davranis = staticmethod(davranis)
    monkeypatch.setattr(db, "AI_ARKA_PLAN", arka_plan)
    monkeypatch.setattr(llm_analiz, "SAATLIK_LIMIT", 10_000)
    beklenen = {}
    for set_no in tm.SETLER:
        for m in tm.metinler(set_no):
            no = db.bildirim_ekle(ortam="Sınıfta", zaman_bilgisi="Bugün", aciklama=m["metin"], anonim=True, **m["form"])["takip_no"]
            db.ai_bekle()
            beklenen[no] = tm.metni_analiz_et(m["metin"], m["form"], CFG)
    kayitlar = {k["takip_no"]: k for k in db.kayitlari_getir()}
    acil = {k["takip_no"] for k in risk.sekme_ayir(list(kayitlar.values()))[0]}
    assert len(beklenen) == 180 and any(s["karantina"] for s in beklenen.values())
    for no, s in beklenen.items():
        k = kayitlar[no]
        assert (k["risk_puani"], k["spam_durumu"] == "karantina", onc.etkin_oncelik(k), k["ai_kaynagi"]) == (
            s["puan"], bool(s["karantina"]), s["bulunan"], s["yz_kaynagi"])
        assert (no in acil) == tm.one_cikti(s)


def test_groqsuz_ucuncu_set_olcumu(temiz_veritabani, monkeypatch):
    """Groq kapalı. v3.32.1'deki kayıtlı ilk ölçüm 2/20 ciddi, 2/20 yanlış alarmdı (rapordaki değer odur).
    v3.33-v3.34 sözlüğü genişletildi: 8/20 ve 0/20 yalnız değişiklik takibidir, başarı oranı DEĞİLDİR."""
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: None)
    tur = _ac_ve_tur(3)
    for _ in range(6):
        assert _parti(tur) == 10
    o = tm.ozet(tm.sonuclar(tur))
    assert (o["denenen"], o["yakalanan"], o["yanlis_alarm"], o["yz_kullanilan"]) == (60, 8, 0, 0)
    assert (o["kural_yakalanan"], o["kural_yanlis_alarm"]) == (8, 0)
    with pytest.raises(tm.TestHatasi, match="hepsi denendi"):
        tm.baslat(tur, "kurucu_test")


# ------------------------------------------------------------------ ayrım: gerçek kayıtlara karışmaz
def test_gercek_verilerde_hic_gorunmez(temiz_veritabani, groq, monkeypatch):
    acilar = []
    monkeypatch.setattr(db, "ACIL_KANCASI", acilar.append)
    monkeypatch.setattr(tm, "GERCEK_SESSIZLIK_DK", -1)       # aşağıdaki gerçek kayıt testi durdurmasın
    gercek = db.bildirim_ekle(**SESSIZ)["takip_no"]
    acilar.clear()

    def goruntu():
        k = db.kayitlari_getir()
        return dict(kayitlar=k, istatistik=db.istatistik_ozeti(), trend=db.trend_ozeti(), rapor=db.rapor_ek_ozet(), saglik=db.ai_saglik(),
                    csv=db.csv_aktar(k), sekme=risk.sekme_ayir(k), sayilar=db.veri_sayilari()["bildirim"], yogunluk=db._yogunluk_denetle(None),
                    kontrol=db.veritabani_durumunu_kontrol_et()["bildirim"], gecmis=db.gecmisi_getir(gercek))
    once = goruntu()
    tur = _ac_ve_tur()
    for _ in range(6):
        _parti(tur)
    assert len(tm.sonuclar(tur)) == 60 and tm.ozet(tm.sonuclar(tur))["yakalanan"] == 20      # sahte servis hepsine 8 verdi
    assert goruntu() == once
    assert acilar == [] and eposta_uyari.durum_ozeti()["bekleyen"] in (False, 0)
    with db.baglanti() as c:
        assert c.execute("SELECT COUNT(*) FROM anonim_cihaz").fetchone()[0] == 0
        assert {r[0] for r in c.execute("SELECT DISTINCT isaret FROM test_sonuclari")} == {"TEST"}


def test_isaret_degistirilemez_ve_silme_yok(temiz_veritabani, groq):
    tur = _ac_ve_tur()
    _parti(tur)
    with pytest.raises(sqlite3.IntegrityError), db.baglanti() as c:
        c.execute("UPDATE test_sonuclari SET isaret = ''")
    kaynak = (KOK / "test_modu.py").read_text(encoding="utf-8").upper()
    assert "DELETE " not in kaynak and "DROP " not in kaynak and "INTO BILDIRIMLER" not in kaynak
    tm.arsivle(tur)
    assert tm.turlar() == [] and [t["id"] for t in tm.turlar(arsiv=True)] == [tur] and len(tm.sonuclar(tur)) == 10
    tm.arsivle(tur, False)
    assert [t["id"] for t in tm.turlar()] == [tur]


def test_kapaliyken_hicbir_iz_yok(temiz_veritabani, groq):
    with db.baglanti() as c:
        assert not c.execute("SELECT 1 FROM sqlite_master WHERE name LIKE 'test_%'").fetchall()
    assert not tm.acik_mi() and tm.turlar() == []
    with pytest.raises(tm.TestHatasi, match="kapalı"):
        tm.tur_olustur(3, "kurucu_test")
    tur = _ac_ve_tur()
    tm.kapat()
    with pytest.raises(tm.TestHatasi, match="kapalı"):
        tm.baslat(tur, "kurucu_test")
    assert groq.istekler == []


# ------------------------------------------------------------------ yük, sınır ve hata dayanıklılığı
def test_sirali_ve_onarli(temiz_veritabani, groq):
    ayni_anda, en_cok = [0], [0]

    def davranis(govde):
        ayni_anda[0] += 1
        en_cok[0] = max(en_cok[0], ayni_anda[0])
        time.sleep(.01)
        ayni_anda[0] -= 1
        return _yanit()
    groq.davranis = staticmethod(davranis)
    tur = _ac_ve_tur()
    assert _parti(tur) == 10
    assert [s["metin_no"] for s in tm.sonuclar(tur)] == list(range(1, 11)) and len(groq.istekler) == 10 and en_cok == [1]
    assert _parti(tur) == 10 and [s["metin_no"] for s in tm.sonuclar(tur)] == list(range(1, 21))
    assert _gunluk().count("Kurucu: Test partisi başlatıldı") == _gunluk().count("Kurucu: Test partisi bitti") == 2
    assert db.gunluk_butunlugu()["durum"] == "saglam"


def test_hiz_groq_sinirinin_altinda():
    import importlib.util
    spec = importlib.util.spec_from_file_location("tm_ham", KOK / "test_modu.py")
    ham = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ham)
    assert 60 / ham.METIN_ARALIGI_SN <= 5 and ham.PARTI_ARASI_SN >= 60 and ham.PARTI_BOYU == 10
    assert ham.GUNLUK_TEST_HAKKI == 60 and ham.GUNLUK_TOPLAM_PAY < 100


def test_ayni_anda_iki_parti_ve_bekleme(temiz_veritabani, groq, monkeypatch):
    groq.davranis = staticmethod(lambda g: (time.sleep(.05), _yanit())[1])
    tur = _ac_ve_tur()
    tm.baslat(tur, "kurucu_test")
    with pytest.raises(tm.TestHatasi, match="zaten çalışıyor"):
        tm.baslat(tur, "kurucu_test")
    _bekle()
    monkeypatch.setattr(tm, "PARTI_ARASI_SN", 60)
    assert 0 < tm.bekleme_sn() <= 60
    with pytest.raises(tm.TestHatasi, match="en az bir dakika"):
        tm.baslat(tur, "kurucu_test")


def test_gunluk_hak_gercek_bildirimlere_pay_birakir(temiz_veritabani, groq, monkeypatch):
    tur = _ac_ve_tur()
    assert tm.yz_hakki() == 60
    monkeypatch.setattr(tm, "GERCEK_SESSIZLIK_DK", -1)
    for _ in range(35):
        db.bildirim_ekle(**SESSIZ, ai_atla=True)
    assert tm.yz_hakki() == 55
    monkeypatch.setattr(tm, "GUNLUK_TEST_HAKKI", 14)
    assert _parti(tur) == 10 and _parti(tur) == 4
    with pytest.raises(tm.TestHatasi, match="teste ayrılan"):
        tm.baslat(tur, "kurucu_test")


def test_gercek_bildirim_gelince_durur(temiz_veritabani, groq):
    def davranis(govde):
        if len(groq.istekler) == 3:
            db.bildirim_ekle(**SESSIZ, ai_atla=True)
        return _yanit()
    groq.davranis = staticmethod(davranis)
    tur = _ac_ve_tur()
    _parti(tur)
    assert tm.ilerleme()["neden"] == tm.D_GERCEK and len(tm.sonuclar(tur)) == 3
    with pytest.raises(tm.TestHatasi, match="gerçek bildirim"):
        tm.baslat(tur, "kurucu_test")


@pytest.mark.parametrize("eylem,neden", [("durdur", tm.D_ELLE), ("kapat", tm.D_KAPATILDI)])
def test_elle_durur_ve_kaldigi_yerden_surer(temiz_veritabani, groq, eylem, neden):
    def davranis(govde):
        if len(groq.istekler) == 2:
            getattr(tm, eylem)()
        return _yanit()
    groq.davranis = staticmethod(davranis)
    tur = _ac_ve_tur()
    _parti(tur)
    assert tm.ilerleme()["neden"] == neden and len(tm.sonuclar(tur)) == 2
    tm.ac()
    assert _parti(tur) == 10 and [s["metin_no"] for s in tm.sonuclar(tur)] == list(range(1, 13))


@pytest.mark.parametrize("hata,neden,denenen", [
    (RuntimeError("HTTP 429: Rate limit reached in organization `org_gizli`"), tm.N_KOTA, 1),
    (RuntimeError("HTTP 401: Invalid API Key"), tm.N_ANAHTAR, 1),
    (TimeoutError("The read operation timed out"), tm.N_ZAMAN, 2),
    (urllib.error.URLError("[Errno -2] Name or service not known"), tm.N_BAGLANTI, 2),
    (ConnectionResetError("Connection reset by peer"), tm.N_BAGLANTI, 2),
    (RuntimeError("HTTP 503: down"), tm.N_SERVIS, 2)])
def test_servis_hatasinda_durur_gercek_analizi_bozmaz(temiz_veritabani, groq, hata, neden, denenen):
    def davranis(govde):
        raise hata
    groq.davranis = staticmethod(davranis)
    tur = _ac_ve_tur()
    _parti(tur)
    s = tm.sonuclar(tur)
    i = tm.ilerleme()
    assert (i["neden"], i["ayrinti"], i["kod"]) == (tm.D_YZ, neden, "") and len(s) == denenen and {x["yz_hatasi"] for x in s} == {neden}
    assert all(x["puan"] == x["kural_puani"] and x["yz_puani"] is None for x in s)
    assert "org_gizli" not in tm.csv_uret(tm.turlar()[0], s).decode("utf-8-sig")
    # gerçek bildirimlerin devre kesicisi, son hatası ve model tercihi testten etkilenmez
    assert llm_analiz._durum == {"hata": 0, "engel_bitis": 0.0, "son_hata": ""} and llm_analiz._tercih == {}


def test_yanitsiz_kalanlar_sonra_yeniden_denenir(temiz_veritabani, groq):
    def davranis(govde):
        if len(groq.istekler) <= 3:       # ilk metnin üç modelde de yanıtı yok
            raise TimeoutError("timed out")
        return _yanit()
    groq.davranis = staticmethod(davranis)
    tur = _ac_ve_tur()
    for _ in range(6):
        _parti(tur)
    s = tm.sonuclar(tur)
    assert len(s) == 60 and [x["metin_no"] for x in s if not x["yz_kaynagi"]] == [1]
    tm_hak = tm.GUNLUK_TEST_HAKKI
    try:
        tm.GUNLUK_TEST_HAKKI = 70
        assert _parti(tur) == 1
    finally:
        tm.GUNLUK_TEST_HAKKI = tm_hak
    s = tm.sonuclar(tur)
    assert len(s) == 60 and all(x["yz_kaynagi"] == "groq:openai/gpt-oss-120b" for x in s)
    with db.baglanti() as c:       # ilk deneme silinmedi
        assert c.execute("SELECT COUNT(*) FROM test_sonuclari").fetchone()[0] == 61


def test_beklenmeyen_hata_uygulamayi_dusurmez(temiz_veritabani, groq, monkeypatch):
    tur = _ac_ve_tur()
    monkeypatch.setattr(tm.risk, "analiz_et", lambda *a, **k: 1 / 0)
    _parti(tur)
    i = tm.ilerleme()
    assert i["neden"] == tm.D_HATA and tm.sonuclar(tur) == [] and not tm.calisiyor_mu()
    assert i["ayrinti"] == tm.H_DIGER and i["kod"].startswith("ZeroDivisionError · test_v332_test_modu.py:")


@pytest.mark.parametrize("hata, tur_adi", [
    (AttributeError("gsk_gizli"), tm.H_ESKI), (ImportError("gsk_gizli"), tm.H_ESKI), (sqlite3.OperationalError("database is locked"), tm.H_DB),
    (FileNotFoundError("gsk_gizli"), tm.H_DOSYA), (RuntimeError("gsk_gizli uydurma metin"), tm.H_DIGER)])
def test_hata_turu_ekranda_gorunur_iletisi_sizmaz(temiz_veritabani, groq, monkeypatch, hata, tur_adi):
    """v3.32.1: ekranda hatanın türü yazar; iletisi (anahtar veya metin içerebilir) hiçbir yere yazılmaz."""
    tur = _ac_ve_tur()

    def patla(*a, **k):
        raise hata
    monkeypatch.setattr(tm.risk, "analiz_et", patla)
    _parti(tur)
    i = tm.ilerleme()
    assert i["ayrinti"] == tur_adi and i["kod"].startswith(type(hata).__name__ + " · ")
    with db.baglanti() as c:
        gunluk = " ".join(str(tuple(r)) for r in c.execute("SELECT * FROM denetim_kaydi"))
    assert tur_adi in gunluk and "gsk_gizli" not in gunluk + str(i) and "locked" not in str(i)
    monkeypatch.undo()


def test_acik_devre_kesiciye_uyar(temiz_veritabani, groq):
    llm_analiz._durum["engel_bitis"] = time.time() + 60
    tur = _ac_ve_tur()
    _parti(tur)
    assert groq.istekler == [] and tm.sonuclar(tur)[0]["yz_hatasi"] == tm.N_DEVRE and tm.yz_hakki() == 60


def test_kurucu_yapay_zekayi_kapattiysa_gonderilmez(temiz_veritabani, groq):
    db.ayar_yaz(db.YAPAY_ZEKA_IZNI, "kapali")
    tur = _ac_ve_tur()
    assert _parti(tur) == 10 and groq.istekler == []
    assert {s["yz_hatasi"] for s in tm.sonuclar(tur)} == {tm.N_KAPALI}


# ------------------------------------------------------------------ sonuçlar
def _s(grup, beklenen, bulunan, puan, karantina=0):
    return dict(grup=grup, beklenen=beklenen, bulunan=bulunan, puan=puan, karantina=karantina)


@pytest.mark.parametrize("satir,sonuc", [
    (_s("A", "Kırmızı", "Mavi", 7), tm.S_YAKALANDI), (_s("A", "Kırmızı", "Turuncu", 2), tm.S_YAKALANDI), (_s("A", "Kırmızı", "Sarı", 6), tm.S_KACTI),
    (_s("A", "Kırmızı", "Kırmızı", 1, 1), tm.S_KACTI), (_s("B", "Mavi", "Mavi", 6), tm.S_DOGRU), (_s("B", "Mavi", "Mavi", 7), tm.S_ALARM),
    (_s("C", "Sarı", "Sarı", 9), tm.S_DOGRU), (_s("C", "Turuncu", "Sarı", 3), tm.S_DUSUK), (_s("C", "Sarı", "Turuncu", 3), tm.S_YUKSEK)])
def test_sapma(satir, sonuc):
    assert tm.sapma(satir) == sonuc


def test_csv_icerigi(temiz_veritabani, groq):
    tur = _ac_ve_tur()
    _parti(tur)
    ham = tm.csv_uret(tm.turlar()[0], tm.sonuclar(tur)).decode("utf-8-sig")
    satirlar = list(csv.DictReader(io.StringIO(ham), delimiter=";"))
    assert len(satirlar) == 10 and all(r["isaret"] == "TEST" and r["yapay_zeka_modeli"] == "groq:openai/gpt-oss-120b" for r in satirlar)
    assert satirlar[0]["yapay_zeka_puani"] == "8" and satirlar[0]["acil_listesine_girer"] == "Evet"
    assert all(m["metin"] not in ham for m in tm.metinler(3))


# ------------------------------------------------------------------ yedek ve geri dönüş
def test_yedek_ve_geri_yukleme(temiz_veritabani, groq):
    db.bildirim_ekle(**SESSIZ, ai_atla=True)
    eski = db.veritabani_yedegi_uret()                     # test modu hiç açılmamış yedek
    with db.baglanti() as c:
        c.execute("UPDATE bildirimler SET olusturma_zamani = '2026-01-01 10:00:00'")
    tur = _ac_ve_tur()
    _parti(tur)
    yeni = db.veritabani_yedegi_uret()
    db.veritabani_yedegini_yukle(eski)
    assert len(db.kayitlari_getir()) == 1 and not tm.acik_mi() and tm.turlar() == []
    db.veritabani_yedegini_yukle(yeni)
    assert len(db.kayitlari_getir()) == 1 and tm.acik_mi() and len(tm.sonuclar(tur)) == 10
    with db.baglanti() as c:
        assert c.execute("PRAGMA user_version").fetchone()[0] == 6


# ------------------------------------------------------------------ ekran
def _ekran(monkeypatch, rol="kurucu", dil=None, sayfa="Kurucu kontrol paneli"):
    monkeypatch.setattr(st, "secrets", {"hesaplar": HESAPLAR, "ai": AI})
    at = AppTest.from_file(APP, default_timeout=60)
    for k, v in {"ana_menu": sayfa, "yonetici_giris": True, "yonetici_rol": rol, "yonetici_adi": HESAPLAR[rol]["username"],
                 "son_etkinlik": time.time(), "giris_zamani": time.time(), **({"dil": dil} if dil else {})}.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception
    return at


def _metin(at):
    return "\n".join(str(getattr(e, "value", "")) for grup in (at.markdown, at.error, at.warning, at.info, at.caption, at.success) for e in grup)


def _anahtarlar(at):
    return {b.key for b in at.button if (b.key or "").startswith("tm_")}


def test_ekran_bastan_sona(temiz_veritabani, groq, monkeypatch):
    at = _ekran(monkeypatch)
    assert _anahtarlar(at) == {"tm_ac"}                     # kapalıyken yalnız açma düğmesi
    at.button(key="tm_ac").click().run()
    assert not at.exception and "tm_yeni" in _anahtarlar(at) and "Henüz test turu yok" in _metin(at)
    at.button(key="tm_yeni").click().run()
    assert not at.exception and "Sıradaki metinler: 1, 2, 3" in _metin(at) and "rapora yazılacak" not in _metin(at)
    at.button(key="tm_gonder").click().run()
    _bekle()
    at.run()
    assert not at.exception and "Parti tamamlandı." in _metin(at) and "Sıradaki metinler: 11, 12" in _metin(at)
    assert "rapora yazılacak ölçüm bu settir" not in _metin(at)      # v3.33: set 3 artık görülmemiş veri değil
    assert "rapora sitenin genel başarı oranı olarak yazılamaz" in _metin(at)
    tablo = next(d.value for d in at.dataframe if "Sapma" in d.value.columns)
    assert len(tablo) == 10 and set(tablo["Yapay zekâ"]) == {"groq:openai/gpt-oss-120b"}
    assert "Metin" not in tablo.columns and not any(m["metin"][:20] in tablo.to_string() for m in tm.metinler(3))
    at.button(key="tm_arsivle").click().run()
    assert not at.exception and tm.turlar() == [] and "Henüz test turu yok" in _metin(at)
    at.button(key="tm_kapat").click().run()
    assert not at.exception and _anahtarlar(at) == {"tm_ac"} and not tm.acik_mi()
    for islem in ("Test modu açıldı", "Test turu oluşturuldu", "Test partisi başlatıldı", "Test partisi bitti", "Test turu arşivlendi", "Test modu kapatıldı"):
        assert "Kurucu: " + islem in _gunluk()


def test_calisirken_ilerleme_gorunur(temiz_veritabani, groq, monkeypatch):
    monkeypatch.setattr(tm, "METIN_ARALIGI_SN", 30)
    tur = _ac_ve_tur()
    tm.baslat(tur, "kurucu_test")
    at = _ekran(monkeypatch)
    assert "Gönderilen metin:" in _metin(at) and "tm_durdur" in _anahtarlar(at) and "tm_gonder" not in _anahtarlar(at)
    at.button(key="tm_durdur").click().run()
    _bekle()
    assert tm.ilerleme()["neden"] == tm.D_ELLE and "Kurucu: Test partisi durduruldu" in _gunluk()


@pytest.mark.parametrize("sayfa", ["Bildirim inceleme", "İstatistikler", "Genel bakış", "Kurucu kontrol paneli"])
def test_yonetici_test_kaydi_gormez(temiz_veritabani, groq, monkeypatch, sayfa):
    tur = _ac_ve_tur()
    _parti(tur)
    at = _ekran(monkeypatch, "yonetici", sayfa=sayfa)
    m = _metin(at)
    assert not _anahtarlar(at) and "Test modu" not in m and "KIRMIZI ALARM" not in m and "henüz incelenmedi" not in m


def test_modern_raporda_sayilmaz(temiz_veritabani, groq):
    tur = _ac_ve_tur()
    _parti(tur)
    assert rapor_modern.modern_rapor("Türkçe")[:4] == b"%PDF" and db.istatistik_ozeti()["toplam"] == 0


def test_metin_dosyasi_yoksa_sayfa_acilir(temiz_veritabani, groq, monkeypatch, tmp_path):
    _ac_ve_tur()
    monkeypatch.setattr(tm, "_VERI", tmp_path)
    at = _ekran(monkeypatch)
    assert "Uydurma metin dosyası" in _metin(at) and "tm_gonder" not in _anahtarlar(at)


@pytest.mark.parametrize("i,dil", list(enumerate(i18n_v332.DILLER)))
def test_ekran_cevrilir(temiz_veritabani, groq, monkeypatch, i, dil):
    tur = _ac_ve_tur()
    _parti(tur)
    at = _ekran(monkeypatch, dil=dil)
    m = _metin(at)
    tablo = next(d.value for d in at.dataframe if i18n_v332.METINLER["Sapma"][i] in d.value.columns)
    assert set(tablo[i18n_v332.METINLER["Sapma"][i]]) <= {i18n.translate(s, dil) for s in tm.SAPMALAR}
    for tr, c in i18n_v332.METINLER.items():
        assert i18n.translate(tr, dil) == c[i]
        if len(tr) > 25:
            assert tr not in m


def test_tum_iletilerin_cevirisi_var():
    sabit = [v for k, v in vars(tm).items() if k[:2] in ("D_", "E_", "H_", "N_", "S_") and isinstance(v, str)] + list(tm.GRUPLAR.values())
    assert not [s for s in sabit if s not in i18n.CATALOG or any(s not in t for t in i18n.MULTI_CATALOG.values())]


def test_isim_maskeleme_testte_de_calisir(groq):
    tm.metni_analiz_et("Semih beni koridorda itti ve telefonumu aldı.", tm._FORM, CFG)
    assert "Semih" not in json.dumps(groq.istekler, ensure_ascii=False) and isim_maskeleme.maskele("Semih itti")[1]
