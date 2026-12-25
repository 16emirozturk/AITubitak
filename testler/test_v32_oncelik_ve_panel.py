"""v3.2: akıllı öncelik, sorumlu kişi, SLA, göç ve geri yükleme testleri (yalnızca SENTETİK veri)."""
from __future__ import annotations

import io
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import db
import gelistirmeler
import oncelik as onc

KOK = Path(__file__).resolve().parents[1]


def _oner(**kw):
    temel = dict(olay_turu="Hakaret veya alay", tekrar_durumu="Bir kez oldu", devam_durumu="Hayır",
                 acil_destek="Hayır", metin_sinyali="Sinyal yok", kategoriler=())
    temel.update(kw)
    return onc.oncelik_oner(**temel)


# ------------------------------------------------------------- öncelik kuralları
@pytest.mark.parametrize("girdi, beklenen", [
    (dict(acil_destek="Evet"), "Kırmızı"),
    (dict(olay_turu="Tehdit", devam_durumu="Evet"), "Kırmızı"),
    (dict(metin_sinyali="Acil", kategoriler=("acil",)), "Kırmızı"),
    (dict(olay_turu="Fiziksel zorbalık şüphesi", tekrar_durumu="Sık sık / sürekli oluyor", devam_durumu="Evet"), "Kırmızı"),
    (dict(olay_turu="Fiziksel zorbalık şüphesi", tekrar_durumu="Birkaç kez oldu"), "Turuncu"),
    (dict(olay_turu="Tehdit"), "Turuncu"),
    (dict(olay_turu="Dijital zorbalık", kategoriler=("dijital",)), "Turuncu"),
    (dict(olay_turu="Hakaret veya alay", tekrar_durumu="Birkaç kez oldu"), "Sarı"),
    (dict(olay_turu="Dışlama", tekrar_durumu="Sık sık / sürekli oluyor"), "Sarı"),
    (dict(olay_turu="Dijital zorbalık", tekrar_durumu="Birkaç kez oldu"), "Sarı"),
    (dict(olay_turu="Hakaret veya alay"), "Mavi"),
    (dict(olay_turu="Dışlama"), "Mavi"),
])
def test_oncelik_kurallari(girdi, beklenen):
    o = _oner(**girdi)
    assert o.seviye == beklenen
    assert o.gerekceler, "her önerinin gerekçesi olmalı"


def test_fiziksel_her_zaman_kirmizi_degildir():
    o = _oner(olay_turu="Fiziksel zorbalık şüphesi")
    assert o.seviye == "Sarı"
    assert onc.G_FIZIKSEL_TEK in o.gerekceler


def test_dijital_otomatik_dusuk_degildir():
    assert _oner(olay_turu="Dijital zorbalık", tekrar_durumu="Birkaç kez oldu").seviye != "Mavi"


def test_eksik_bilgi_dusuk_risk_sayilmaz():
    for kw in (dict(devam_durumu="Emin değilim"), dict(acil_destek="Emin değilim"),
               dict(tekrar_durumu="Emin değilim"), dict(olay_turu="Diğer"), dict(devam_durumu="", acil_destek="")):
        o = _oner(**kw)
        assert o.seviye != "Mavi", kw
        assert any(g in o.gerekceler for g in (onc.G_EKSIK, onc.G_ESKI_KAYIT))


def test_celiskili_bilgi_insan_incelemesi_ister():
    o = _oner(tekrar_durumu="Bir kez oldu", devam_durumu="Evet")
    assert onc.G_CELISKI in o.gerekceler and o.seviye != "Mavi"


def test_yesil_oncelik_seviyesi_yok():
    assert "Yeşil" not in onc.SEVIYELER


def test_etkin_oncelik_nihai_karari_tercih_eder():
    k = dict(olay_turu="Hakaret veya alay", tekrar_durumu="Bir kez oldu", devam_durumu="Hayır", acil_destek="Hayır")
    assert onc.etkin_oncelik(k) == "Mavi"
    k["nihai_oncelik"] = "Turuncu"
    assert onc.etkin_oncelik(k) == "Turuncu"


# ------------------------------------------------------------ veritabanı akışı
def _ekle(**kw):
    temel = dict(olay_turu="Tehdit", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Birkaç kez oldu",
                 aciklama="Sentetik örnek: teneffüste tehdit edildiğini yazdı.", anonim=True,
                 devam_durumu="Evet", acil_destek="Hayır")
    temel.update(kw)
    return db.bildirim_ekle(**temel)


def _kayit(takip_no):
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == takip_no)


def test_yeni_bildirim_oneriyi_ayri_saklar(temiz_veritabani):
    sonuc = _ekle()
    k = _kayit(sonuc["takip_no"])
    assert k["oncelik_onerisi"] == "Kırmızı" and k["oncelik_gerekcesi"]
    assert k["nihai_oncelik"] == "" and k["oncelik_kural_surumu"] == onc.KURAL_SURUMU
    assert k["devam_durumu"] == "Evet" and k["acil_destek"] == "Hayır"
    islemler = [g["islem"] for g in db.gecmisi_getir(sonuc["takip_no"])]
    assert "Öncelik önerisi hesaplandı" in islemler


def test_gecersiz_form_degeri_kaydedilmez(temiz_veritabani):
    k = _kayit(_ekle(devam_durumu="<script>", acil_destek="X")["takip_no"])
    assert k["devam_durumu"] == "" and k["acil_destek"] == ""


def test_nihai_oncelik_ve_sorumlu_kalici_ve_gecmise_yazilir(temiz_veritabani):
    no = _ekle()["takip_no"]
    degisen = db.durum_ve_birim_guncelle(no, "İnceleniyor", "Rehberlik birimi", "test_yonetici",
                                         sorumlu_kisi="  Rehber   öğretmen (sentetik) ", nihai_oncelik="Turuncu",
                                         oncelik_notu="Görüşme sonrası düşürüldü")
    assert set(degisen) == {"durum", "birim", "sorumlu", "oncelik"}
    k = _kayit(no)
    assert k["sorumlu_kisi"] == "Rehber öğretmen (sentetik)"
    assert k["nihai_oncelik"] == "Turuncu" and k["oncelik_onerisi"] == "Kırmızı"
    gecmis = {g["islem"]: g for g in db.gecmisi_getir(no)}
    assert "Sorumlu kişi atandı" in gecmis and "Nihai öncelik değiştirildi" in gecmis
    assert "Kırmızı" not in gecmis["Nihai öncelik değiştirildi"]["ayrinti"]  # öneri → Turuncu
    assert gecmis["Nihai öncelik değiştirildi"]["aktor"] == "test_yonetici"
    # Değişiklik yoksa yazılmaz
    assert db.durum_ve_birim_guncelle(no, "İnceleniyor", "Rehberlik birimi", "t",
                                      sorumlu_kisi="Rehber öğretmen (sentetik)", nihai_oncelik="Turuncu") == []
    # Öneriye geri dön
    assert db.durum_ve_birim_guncelle(no, "İnceleniyor", "Rehberlik birimi", "t", nihai_oncelik="") == ["oncelik"]


def test_eski_cagri_imzasi_calisir(temiz_veritabani):
    no = _ekle()["takip_no"]
    assert db.durum_ve_birim_guncelle(no, "İnceleniyor", "Okul yönetimi", "t") == ["durum", "birim"]
    assert _kayit(no)["sorumlu_kisi"] == ""


def test_gecersiz_oncelik_ve_uzun_sorumlu_reddedilir(temiz_veritabani):
    no = _ekle()["takip_no"]
    with pytest.raises(ValueError):
        db.durum_ve_birim_guncelle(no, "İnceleniyor", "Okul yönetimi", "t", nihai_oncelik="Yeşil")
    with pytest.raises(ValueError):
        db.durum_ve_birim_guncelle(no, "İnceleniyor", "Okul yönetimi", "t", sorumlu_kisi="x" * 101)


def test_sla_24_saat(temiz_veritabani):
    no = _ekle()["takip_no"]
    for saat, beklenen in ((23, False), (24, True), (30, True)):
        zaman = (datetime.now(db.TZ) - timedelta(hours=saat, minutes=1 if saat == 24 else 0)).strftime("%Y-%m-%d %H:%M:%S")
        with db.baglanti() as c:
            c.execute("UPDATE bildirimler SET olusturma_zamani=? WHERE takip_no=?", (zaman, no))
        assert db.sla_gecikmis_mi(_kayit(no)) is beklenen, saat
    db.durum_ve_birim_guncelle(no, "İnceleniyor", "Okul yönetimi", "t")
    assert db.sla_gecikmis_mi(_kayit(no)) is False


def test_istatistik_demo_ve_seviye(temiz_veritabani):
    _ekle(demo=True)
    _ekle(demo=False, olay_turu="Hakaret veya alay", tekrar_durumu="Bir kez oldu", devam_durumu="Hayır",
          aciklama="Sentetik örnek: teneffüste adımla dalga geçti.")
    s = db.istatistik_ozeti()
    assert s["toplam"] == 2 and s["demo"] == 1 and s["gercek"] == 1
    assert sum(s["oncelik_seviyesi"].values()) == 2
    assert s["oncelik_seviyesi"]["Kırmızı"] == 1 and s["oncelik_seviyesi"]["Mavi"] == 1


def test_ek_bilgi_oneriyi_gunceller(temiz_veritabani):
    jeton = "a" * 48
    sonuc = db.anonim_bildirim_ekle(jeton, olay_turu="Hakaret veya alay", ortam="Sınıfta", zaman_bilgisi="Bugün",
                                    tekrar_durumu="Bir kez oldu", aciklama="Sentetik: alay ettiler.",
                                    devam_durumu="Hayır", acil_destek="Hayır")
    db.ek_bilgi_ekle(sonuc["takip_no"], "Sentetik: okul çıkışında seni döverim dedi.")
    k = _kayit(sonuc["takip_no"])
    assert k["oncelik_onerisi"] in ("Turuncu", "Kırmızı")
    assert "Öncelik önerisi güncellendi" in [g["islem"] for g in db.gecmisi_getir(sonuc["takip_no"])]


# ----------------------------------------------------- göç ve eski kayıt koruma
def _v2_veritabani(yol: Path) -> str:
    """v3.1.7 şemasını (sürüm 2) taklit eden, tek sentetik kayıtlı veritabanı."""
    c = sqlite3.connect(yol)
    c.executescript("""
        CREATE TABLE bildirimler (id INTEGER PRIMARY KEY AUTOINCREMENT, takip_no TEXT UNIQUE NOT NULL,
          olusturma_zamani TEXT NOT NULL, olay_turu TEXT NOT NULL, ortam TEXT NOT NULL, zaman_bilgisi TEXT NOT NULL,
          tekrar_durumu TEXT NOT NULL, aciklama TEXT NOT NULL, eslesmeler TEXT NOT NULL,
          durum TEXT NOT NULL DEFAULT 'İnceleme bekliyor', demo INTEGER NOT NULL DEFAULT 1,
          anonim INTEGER NOT NULL DEFAULT 1, birim TEXT NOT NULL DEFAULT 'Henüz atanmadı',
          oncelik TEXT NOT NULL DEFAULT 'Sinyal yok');
        CREATE TABLE denetim_kaydi (id INTEGER PRIMARY KEY AUTOINCREMENT, zaman TEXT NOT NULL, aktor TEXT NOT NULL,
          islem TEXT NOT NULL, ayrinti TEXT NOT NULL DEFAULT '');
        INSERT INTO bildirimler (takip_no, olusturma_zamani, olay_turu, ortam, zaman_bilgisi, tekrar_durumu,
          aciklama, eslesmeler, durum) VALUES ('GO-ESKIKAYIT2', '2025-01-10 10:00:00', 'Dışlama', 'Sınıfta',
          'Dün', 'Birkaç kez oldu', 'Sentetik eski kayıt', '', 'İnceleniyor');
        PRAGMA user_version = 2;
    """)
    c.commit()
    c.close()
    return "GO-ESKIKAYIT2"


def test_v2_veritabani_goc_veri_kaybetmez(tmp_path, monkeypatch):
    yol = tmp_path / "eski.db"
    kod = _v2_veritabani(yol)
    monkeypatch.setattr(db, "DB_YOLU", yol)
    db.hazirla()
    db.anonim_hazirla()
    db.hazirla()  # ikinci çalıştırma da güvenli olmalı
    with db.baglanti() as c:
        assert c.execute("PRAGMA user_version").fetchone()[0] == db.SEMA_SURUMU
    k = _kayit(kod)
    assert k["aciklama"] == "Sentetik eski kayıt" and k["durum"] == "İnceleniyor"
    assert k["oncelik_onerisi"] == "" and k["nihai_oncelik"] == ""
    oneri = onc.kayit_icin_oneri(k)
    assert oneri.seviye == "Sarı" and onc.G_ESKI_KAYIT in oneri.gerekceler


def test_geri_yukleme_once_kopya_alir_ve_goc_calistirir(temiz_veritabani, tmp_path):
    mevcut = _ekle()["takip_no"]
    eski = tmp_path / "yedek_v2.db"
    eski_kod = _v2_veritabani(eski)
    kopya = db.veritabani_yedegini_yukle(eski.read_bytes())
    assert kopya is not None and kopya.exists() and kopya.name.endswith(".pre-restore.bak")
    # Önceki veri kopyada korunur
    c = sqlite3.connect(kopya)
    assert c.execute("SELECT COUNT(*) FROM bildirimler WHERE takip_no=?", (mevcut,)).fetchone()[0] == 1
    c.close()
    # Eski şemalı yedek yüklendikten sonra uygulama işlevleri çalışır
    assert _kayit(eski_kod)["aciklama"] == "Sentetik eski kayıt"
    _ekle()
    db.istatistik_ozeti()
    db.onleyici_ozeti()


def test_daha_yeni_semali_yedek_reddedilir(temiz_veritabani, tmp_path):
    yeni = tmp_path / "yeni.db"
    _v2_veritabani(yeni)
    c = sqlite3.connect(yeni)
    c.execute(f"PRAGMA user_version = {db.SEMA_SURUMU + 1}")
    c.commit()
    c.close()
    with pytest.raises(ValueError):
        db.veritabani_yedegini_yukle(yeni.read_bytes())


def test_otomatik_veri_silme_kodu_yok():
    kaynak = "\n".join(p.read_text(encoding="utf-8") for p in KOK.glob("*.py"))
    assert not re.search(r"DELETE\s+FROM\s+(bildirimler|inceleme_notlari|islem_gecmisi|ek_bilgiler|denetim_kaydi|"
                         r"onleyici_calismalar)\b", kaynak, re.I)
    assert not re.search(r"DROP\s+TABLE", kaynak, re.I)
    with pytest.raises(RuntimeError):
        db.sonuclanmis_kayitlari_sil(360, "test")


# -------------------------------------------------------------------- PDF
@pytest.mark.parametrize("dil", ["Türkçe", "English", "Deutsch", "Français", "Español", "العربية", "Azərbaycan dili"])
def test_pdf_tum_dillerde_uretilir(temiz_veritabani, dil):
    _ekle()
    pdf = gelistirmeler.pdf_proje_raporu(dil)
    assert pdf.startswith(b"%PDF-") and len(pdf) > 5000
    assert b"Sentetik" not in pdf  # açıklamalar rapora girmez
