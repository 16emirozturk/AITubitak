"""Yönetici faaliyet izleme (v3.18). Kimseyi kendi başına engellemez; Kurucu'ya uyarı üretir.

Kurallar yerel ve ücretsizdir (yönetici işlem sayıları, giriş saatleri, notların dili). İsteğe bağlı olarak
Kurucu düğmeye basınca yöneticinin YAZDIĞI notlar (hassas veri maskelenmiş) yapay zekâya tonu için gönderilir;
öğrenci bildirim metinleri bu işe hiç gönderilmez. Karar her zaman Kurucu'dadır.
"""
from __future__ import annotations

from datetime import datetime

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
    return uy


def son_notlar(yonetici_adi: str, dakika: int = NOT_PENCERESI_DK, limit: int = 20) -> list[dict]:
    with db.baglanti() as c:
        return [dict(takip_no=r[0], zaman=r[1], metin=r[2]) for r in c.execute(
            "SELECT takip_no, zaman, not_metni FROM inceleme_notlari WHERE zaman >= ? AND lower(yazar) = lower(?) "
            "ORDER BY id DESC LIMIT ?", (db._onceki(dakika), yonetici_adi, limit))]


def not_kurallari(yonetici_adi: str) -> list[dict]:
    """Yöneticinin yazdığı notlarda yerel hakaret/tehdit dili denetimi (yapay zekâ gerektirmez)."""
    sonuc = []
    for n in son_notlar(yonetici_adi):
        a = ht.analiz_et(n["metin"])
        if a.sinyal_var and any(k in ("Hakaret", "Küfür", "Tehdit") or "akaret" in k or "üfür" in k or "ehdit" in k
                                for k in a.kategoriler):
            sonuc.append(_u("uygunsuz_not", "kirmizi", "Uygunsuz dilli inceleme notu",
                            f"{n['zaman']} · kayıt {n['takip_no']}: not metninde uygunsuz ifade algılandı."))
    return sonuc


def yapay_zeka_not_taramasi(yonetici_adi: str) -> tuple[bool, list[dict], str]:
    """Kurucu düğmesi: son notları maskeleyip yapay zekâya tonu için gönderir. (başarılı, uyarılar, bilgi)."""
    if not llm_analiz.etkin_mi():
        return False, [], "Yapay zekâ kapalı veya anahtar tanımlı değil."
    notlar = son_notlar(yonetici_adi)
    if not notlar:
        return True, [], "Son 24 saatte yöneticinin yazdığı not yok."
    maskeli = [guvenlik.hassas_veri_maskele(n["metin"])[0] for n in notlar]
    sonuclar = llm_analiz.not_tonu(maskeli)
    if sonuclar is None:
        return False, [], "Yapay zekâ yanıt vermedi: " + (llm_analiz.durum_ozeti().get("son_hata") or "bilinmeyen hata")
    uy = []
    for s in sonuclar:
        i = s["no"] - 1
        if 0 <= i < len(notlar) and s["uygunsuz"]:
            uy.append(_u("ai_uygunsuz_not", "kirmizi", "Yapay zekâ: uygunsuz ton",
                         f"{notlar[i]['zaman']} · kayıt {notlar[i]['takip_no']}: {s['neden'] or 'gerekçe yok'}"))
    return True, uy, f"{len(notlar)} not tarandı."


def hesap_ozeti(kullanici: str) -> dict:
    """Panel tablosu için: son giriş zamanı ve son 24 saatteki işlem sayısı (salt okuma)."""
    with db.baglanti() as c:
        son = c.execute("SELECT zaman FROM denetim_kaydi WHERE lower(aktor) = lower(?) AND islem LIKE '%girişi' "
                        "ORDER BY id DESC LIMIT 1", (kullanici,)).fetchone()
        islem = int(c.execute("SELECT COUNT(*) FROM islem_gecmisi WHERE lower(aktor) = lower(?) AND zaman >= ?",
                              (kullanici, db._onceki(24 * 60))).fetchone()[0])
    return {"son_giris": son[0] if son else "", "islem_24s": islem}
