"""Yönetici faaliyet izleme (v3.18). Kimseyi kendi başına engellemez; Kurucu'ya uyarı üretir.

Kurallar yerel ve ücretsizdir (yönetici işlem sayıları, giriş saatleri, notların dili). İsteğe bağlı olarak
Kurucu düğmeye basınca yöneticinin YAZDIĞI notlar (hassas veri maskelenmiş) yapay zekâya tonu için gönderilir;
öğrenci bildirim metinleri bu işe hiç gönderilmez. Karar her zaman Kurucu'dadır.
"""
from __future__ import annotations

from datetime import datetime

import re

import db
import guvenlik
import hakaret_tespiti as ht
import llm_analiz

SISTEM_AKTORLERI = {"", "Bildirim formu", "Anonim gönderen", "Yapay zekâ servisi", "(sistem)", "(bilinmiyor)"}

# (kural eşiği, pencere dk) — küçük okul için temkinli ama yanlış alarmı azaltacak değerler
ESIK_YOGUN_ISLEM = (25, 15)      # 15 dakikada 25+ işlem
ESIK_TOPLU_DURUM = (8, 10)       # 10 dakikada 8+ durum/karantina değişikliği
ESIK_COK_GIRIS = (6, 60)         # 1 saatte 6+ giriş
ESIK_COK_YEDEK = (3, 60)         # 1 saatte 3+ yedek/rapor
ESIK_HATALI_GIRIS = (5, 30)      # 30 dakikada 5+ başarısız giriş (herkesten)
GECE_SAATLERI = range(0, 5)      # 00:00-04:59 yerel saat
NOT_PENCERESI_DK = 24 * 60
DURUM_ISLEMLERI = ("Durum değiştirildi", "Karantinaya alındı (yetkili)", "Karantinadan çıkarıldı (yetkili)")


def _u(kod: str, seviye: str, baslik: str, ayrinti: str) -> dict:
    return {"kod": kod, "seviye": seviye, "baslik": baslik, "ayrinti": ayrinti}


def _sayi(conn, sql: str, args: tuple) -> int:
    return int(conn.execute(sql, args).fetchone()[0])


_UNLU = set("aeıioöuüAEIİOÖUÜ")
_HARF = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]+")
_KLAVYE = ("asdf", "sdfg", "qwer", "wert", "zxcv", "hjkl", "jkl", "asdasd", "qaz", "wsx")


def _kelime_anlamsiz(k: str) -> bool:
    """Tek kelimenin klavye vuruşu/anlamsız harf yığını gibi görünüp görünmediği (Türkçe için temkinli sezgi)."""
    if len(k) < 4 or (k.isupper() and len(k) <= 5):          # kısaltmalar (MEB, ÖSYM) atlanır
        return False
    a = k.casefold()
    if not any(h in _UNLU for h in k):
        return True
    if any(x in a for x in _KLAVYE):
        return True
    if re.search(r"(.{2,3})\1\1", a):                        # jcjcjc, asdasdasd
        return True
    kosu = 0
    for h in k:
        kosu = 0 if h in _UNLU else kosu + 1
        if kosu >= 5:                                         # hdshh gibi 5+ ünsüz Türkçede çok nadirdir
            return True
    return len(k) >= 7 and sum(h in _UNLU for h in k) / len(k) < 0.1


def anlamsiz_mi(metin: str) -> bool:
    """Metnin çoğu kelimesi anlamsız harf yığını ise True. Boş/çok kısa metin sorun sayılmaz."""
    kelimeler = [k for k in _HARF.findall(metin or "") if len(k) >= 3]
    uzun = [k for k in kelimeler if len(k) >= 4]
    if not uzun:
        return False
    return sum(_kelime_anlamsiz(k) for k in uzun) / len(uzun) >= 0.5


def son_calismalar(yonetici_adi: str, dakika: int = NOT_PENCERESI_DK, limit: int = 20) -> list[dict]:
    """Hesabın oluşturduğu/güncellediği önleyici çalışma kayıtları (yazılan serbest metin alanlarıyla)."""
    with db.baglanti() as c:
        return [dict(id=r[0], zaman=r[1], baslik=r[2], aciklama=r[3], sorumlu=r[4], birim=r[5]) for r in c.execute(
            "SELECT id, olusturma_zamani, baslik, aciklama, sorumlu_kisi, sorumlu_birim FROM onleyici_calismalar "
            "WHERE lower(olusturan) = lower(?) AND (olusturma_zamani >= ? OR guncelleme_zamani >= ?) "
            "ORDER BY id DESC LIMIT ?", (yonetici_adi, db._onceki(dakika), db._onceki(dakika), limit))]


def calisma_kurallari(yonetici_adi: str) -> list[dict]:
    sonuc = []
    for k in son_calismalar(yonetici_adi):
        alanlar = [("başlık", k["baslik"]), ("sorumlu", k["sorumlu"]), ("birim", k["birim"]), ("açıklama", k["aciklama"])]
        bozuk = [ad for ad, m in alanlar if m and anlamsiz_mi(m)]
        if len(bozuk) >= 2 or (bozuk and bozuk[0] == "başlık"):
            sonuc.append(_u("anlamsiz_calisma", "kirmizi", "Anlamsız görünen önleyici çalışma kaydı",
                            f"{k['zaman']} · çalışma no {k['id']}: {', '.join(bozuk)} alanı anlamsız karakterlerden oluşuyor."))
    return sonuc


def tara(yonetici_adi: str) -> list[dict]:
    """Son zamanlarda yönetici hesabının faaliyetini kurallarla tarar. Veri silmez/değiştirmez."""
    ad = (yonetici_adi or "").strip()
    if not ad:
        return []
    uy: list[dict] = []
    with db.baglanti() as c:
        n, dk = ESIK_YOGUN_ISLEM
        yogun = _sayi(c, "SELECT COUNT(*) FROM islem_gecmisi WHERE zaman >= ? AND lower(aktor) = lower(?)",
                      (db._onceki(dk), ad))
        if yogun >= n:
            uy.append(_u("yogun_islem", "sari", "Olağandışı yoğun işlem",
                         f"Son {dk} dakikada {yogun} işlem yapıldı (eşik {n})."))
        n, dk = ESIK_TOPLU_DURUM
        marks = ",".join("?" * len(DURUM_ISLEMLERI))
        toplu = _sayi(c, f"SELECT COUNT(*) FROM islem_gecmisi WHERE zaman >= ? AND lower(aktor) = lower(?) "
                         f"AND islem IN ({marks})", (db._onceki(dk), ad, *DURUM_ISLEMLERI))
        if toplu >= n:
            uy.append(_u("toplu_durum", "kirmizi", "Toplu durum değişikliği",
                         f"Son {dk} dakikada {toplu} kaydın durumu değiştirildi veya karantinaya alındı/çıkarıldı."))
        n, dk = ESIK_COK_GIRIS
        girisler = _sayi(c, "SELECT COUNT(*) FROM denetim_kaydi WHERE zaman >= ? AND lower(aktor) = lower(?) "
                            "AND islem LIKE '%girişi'", (db._onceki(dk), ad))
        if girisler >= n:
            uy.append(_u("cok_giris", "sari", "Çok sayıda giriş", f"Son {dk} dakikada {girisler} kez giriş yapıldı."))
        n, dk = ESIK_COK_YEDEK
        yedek = _sayi(c, "SELECT COUNT(*) FROM denetim_kaydi WHERE zaman >= ? AND lower(aktor) = lower(?) "
                         "AND (islem LIKE 'Veritabanı yedeği%' OR islem LIKE 'PDF proje raporu%')",
                      (db._onceki(dk), ad))
        if yedek >= n:
            uy.append(_u("cok_yedek", "sari", "Tekrarlı yedek/rapor alma",
                         f"Son {dk} dakikada {yedek} kez yedek veya rapor alındı."))
        gece = [r[0] for r in c.execute(
            "SELECT zaman FROM denetim_kaydi WHERE zaman >= ? AND lower(aktor) = lower(?) AND islem LIKE '%girişi' "
            "ORDER BY id DESC", (db._onceki(24 * 60), ad))]
        for z in gece:
            try:
                if datetime.strptime(z, db._ZAMAN_BICIMI).hour in GECE_SAATLERI:
                    uy.append(_u("gece_girisi", "sari", "Gece saatinde giriş", f"{z} tarihinde 00:00-05:00 arasında giriş yapıldı."))
                    break
            except ValueError:
                continue
        n, dk = ESIK_HATALI_GIRIS
        hatali = _sayi(c, "SELECT COUNT(*) FROM giris_denemeleri WHERE basarili = 0 AND zaman >= ?", (db._onceki(dk),))
        if hatali >= n:
            uy.append(_u("hatali_giris", "sari", "Art arda başarısız giriş",
                         f"Son {dk} dakikada {hatali} başarısız giriş denemesi var (herkesten gelmiş olabilir)."))
    uy.extend(not_kurallari(ad))
    uy.extend(calisma_kurallari(ad))
    return uy


def son_notlar(yonetici_adi: str, dakika: int = NOT_PENCERESI_DK, limit: int = 20) -> list[dict]:
    with db.baglanti() as c:
        # Bu uyarıları Kurucu görür; takip kodu yerine kayıt numarası kullanılır (v3.28).
        return [dict(kayit_no=r[0], zaman=r[1], metin=r[2]) for r in c.execute(
            "SELECT b.id, n.zaman, n.not_metni FROM inceleme_notlari n JOIN bildirimler b ON b.takip_no = n.takip_no "
            "WHERE n.zaman >= ? AND lower(n.yazar) = lower(?) ORDER BY n.id DESC LIMIT ?", (db._onceki(dakika), yonetici_adi, limit))]


def not_kurallari(yonetici_adi: str) -> list[dict]:
    """Yöneticinin yazdığı notlarda yerel hakaret/tehdit dili denetimi (yapay zekâ gerektirmez)."""
    sonuc = []
    for n in son_notlar(yonetici_adi):
        if anlamsiz_mi(n["metin"]):
            sonuc.append(_u("anlamsiz_not", "kirmizi", "Anlamsız görünen inceleme notu",
                            f"{n['zaman']} · kayıt no {n['kayit_no']}: not anlamsız karakterlerden oluşuyor."))
            continue
        a = ht.analiz_et(n["metin"])
        if a.sinyal_var and any(k in ("Hakaret", "Küfür", "Tehdit") or "akaret" in k or "üfür" in k or "ehdit" in k
                                for k in a.kategoriler):
            sonuc.append(_u("uygunsuz_not", "kirmizi", "Uygunsuz dilli inceleme notu",
                            f"{n['zaman']} · kayıt no {n['kayit_no']}: not metninde uygunsuz ifade algılandı."))
    return sonuc


def yapay_zeka_not_taramasi(yonetici_adi: str) -> tuple[bool, list[dict], str]:
    """Kurucu düğmesi: hesabın son notlarını ve önleyici çalışma kayıtlarını maskeleyip yapay zekâya tonu/anlamı için
    gönderir. Öğrenci bildirim metinleri gönderilmez. (başarılı, uyarılar, bilgi)."""
    if not llm_analiz.etkin_mi():
        return False, [], "Yapay zekâ kapalı veya anahtar tanımlı değil."
    ogeler = [dict(etiket=f"{n['zaman']} · kayıt no {n['kayit_no']}", metin=n["metin"]) for n in son_notlar(yonetici_adi)]
    for k in son_calismalar(yonetici_adi):
        ogeler.append(dict(etiket=f"{k['zaman']} · çalışma no {k['id']}",
                           metin=f"Önleyici çalışma kaydı. Başlık: {k['baslik']}. Sorumlu: {k['sorumlu']}. Birim: {k['birim']}. "
                                 f"Açıklama: {k['aciklama']}"))
    ogeler = ogeler[:20]
    if not ogeler:
        return True, [], "Son 24 saatte hesabın yazdığı not veya çalışma kaydı yok."
    maskeli = [guvenlik.hassas_veri_maskele(o["metin"])[0] for o in ogeler]
    sonuclar = llm_analiz.not_tonu(maskeli)
    if sonuclar is None:
        return False, [], "Yapay zekâ yanıt vermedi: " + (llm_analiz.durum_ozeti().get("son_hata") or "bilinmeyen hata")
    uy = []
    for s_ in sonuclar:
        i = s_["no"] - 1
        if 0 <= i < len(ogeler) and s_["uygunsuz"]:
            uy.append(_u("ai_uygunsuz_not", "kirmizi", "Yapay zekâ: uygunsuz ton veya anlamsız kayıt",
                         f"{ogeler[i]['etiket']}: {s_['neden'] or 'gerekçe yok'}"))
    return True, uy, f"{len(ogeler)} kayıt tarandı."


def hesap_ozeti(kullanici: str) -> dict:
    """Panel tablosu için: son giriş zamanı ve son 24 saatteki işlem sayısı (salt okuma)."""
    with db.baglanti() as c:
        son = c.execute("SELECT zaman FROM denetim_kaydi WHERE lower(aktor) = lower(?) AND islem LIKE '%girişi' "
                        "ORDER BY id DESC LIMIT 1", (kullanici,)).fetchone()
        islem = int(c.execute("SELECT COUNT(*) FROM islem_gecmisi WHERE lower(aktor) = lower(?) AND zaman >= ?",
                              (kullanici, db._onceki(24 * 60))).fetchone()[0])
    return {"son_giris": son[0] if son else "", "islem_24s": islem}
