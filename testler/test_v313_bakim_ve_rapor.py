"""v3.13: bakım modu, modern rapor, sadeleşen Güvenlik merkezi (yalnızca SENTETİK veri)."""
from __future__ import annotations

import re

import pytest

import db
import rapor_modern
from testler.test_v37_denetim import _app


def _kayit(metin="Sentetik deneme metni, kısa bir olay anlatımı."):
    return db.bildirim_ekle(olay_turu="Hakaret veya alay", ortam="Sınıfta", zaman_bilgisi="Bugün",
                            tekrar_durumu="Bir kez oldu", aciklama=metin, anonim=True)


def _metin(at):
    return " ".join([m.value for m in at.markdown] + [i.value for i in at.info] + [w.value for w in at.warning])


# ------------------------------------------------------------------ bakım modu
def test_bakim_kapaliyken_normal_sayfa(temiz_veritabani):
    at = _app("Genel bakış"); at.run()
    assert not at.exception and "bk-card" not in _metin(at)


def test_bakim_modu_ziyaretciye_ekran_gosterir_ve_112_gorunur(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1"); db.ayar_yaz("bakim_mesaji", "15 dakika içinde döneceğiz.")
    at = _app("Genel bakış"); at.run()
    assert not at.exception
    m = _metin(at)
    assert "Bakımdayız" in m and "15 dakika içinde döneceğiz." in m
    assert "112" in m and "183" in m and "444 0 632" in m


def test_bakim_modu_mesaji_html_kacirilir(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1"); db.ayar_yaz("bakim_mesaji", "<script>alert(1)</script>")
    at = _app("Genel bakış"); at.run()
    assert "<script>alert(1)</script>" not in _metin(at) and "&lt;script&gt;" in _metin(at)


def test_bakim_modu_yoneticiyi_de_engeller(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1")
    at = _app("Bildirim inceleme", rol="yonetici"); at.run()
    assert "Bakımdayız" in _metin(at)


def test_bakim_modunda_kurucu_girisi_ve_kurucu_calisir(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1")
    g = _app("Kurucu girişi"); g.run()
    assert not g.exception and "Bakımdayız" not in _metin(g)      # giriş ekranı erişilebilir kalır
    k = _app("Kurucu kontrol paneli", rol="kurucu"); k.run()
    assert not k.exception and "Bakımdayız" not in _metin(k)
    assert any("Bakım modu AÇIK" in i.value for i in k.info)


def test_bakim_modunda_yeni_bildirim_gonderilemez(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1")
    at = _app("Yeni bildirim"); at.run()
    assert "Bakımdayız" in _metin(at)
    assert db.veritabani_durumunu_kontrol_et()["bildirim"] == 0


def test_kurucu_bakim_modunu_acar_ve_kapatir(temiz_veritabani):
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    [c for c in at.checkbox if "bakım ekranına" in c.label][0].check().run()
    [b for b in at.button if b.label == "Bakım modunu aç"][0].click().run()
    assert db.ayar_getir("bakim_modu", "0") == "1"
    assert any("Bakım modu" in r["islem"] for r in db.denetim_getir())
    [b for b in at.button if b.label == "Bakım modunu kapat"][0].click().run()
    assert db.ayar_getir("bakim_modu", "0") == "0"


def test_bakim_ekrani_ingilizce(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1")
    at = _app("Genel bakış", dil="English"); at.run()
    assert "We are under maintenance" in _metin(at)


# ------------------------------------------------------------------ modern rapor
@pytest.mark.parametrize("dil", ["Türkçe", "English"])
def test_modern_rapor_uretilir(temiz_veritabani, dil):
    _kayit(); _kayit()
    veri = rapor_modern.modern_rapor(dil)
    assert veri.startswith(b"%PDF") and len(veri) > 10_000
    assert len(re.findall(rb"/Type\s*/Page\b", veri)) == 4


def test_modern_rapor_bos_veritabaniyla_calisir(temiz_veritabani):
    assert rapor_modern.modern_rapor("Türkçe").startswith(b"%PDF")


def test_modern_rapor_kisisel_metin_icermez(temiz_veritabani):
    benzersiz = "BENZERSIZ_ACIKLAMA_XYZ_987"
    no = _kayit(f"{benzersiz} sentetik metin burada")["takip_no"]
    veri = rapor_modern.modern_rapor("English")
    assert benzersiz.encode() not in veri and no.encode() not in veri


def test_kurucu_panelinden_modern_rapor_indirilir(temiz_veritabani):
    _kayit()
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    [b for b in at.button if b.label == "Modern raporu oluştur"][0].click().run()
    assert not at.exception
    assert at.session_state["modern_rapor"]["veri"].startswith(b"%PDF")
    assert any(r["islem"] == "Kurucu: Modern rapor oluşturuldu" or "Modern rapor" in r["islem"] for r in db.denetim_getir())


# ------------------------------------------------------------------ sadeleşen güvenlik merkezi
def test_guvenlik_merkezinde_yedek_kurulumu_ve_notlar_yok_parola_araci_var(temiz_veritabani):
    at = _app("Güvenlik merkezi", rol="kurucu"); at.run()
    basliklar = [s.value for s in at.subheader]
    assert not at.exception
    assert "Kalıcı yedek kurulumu" not in basliklar and "Güvenlik notları" not in basliklar
    assert "Güvenli parola özeti aracı" in basliklar


def test_bakim_ekrani_donus_saati_ve_yetkili_girisi(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1"); db.ayar_yaz("bakim_donus", "16:30")
    at = _app("Genel bakış"); at.run()
    assert not at.exception and "16:30" in _metin(at)
    assert any(b.label == "Yetkili girişi" for b in at.button)
    [b for b in at.button if b.label == "Yetkili girişi"][0].click().run()
    assert at.session_state["ana_menu"] == "Kurucu girişi" and "Bakımdayız" not in _metin(at)


def test_bakim_ekrani_donus_html_kacirilir(temiz_veritabani):
    db.ayar_yaz("bakim_modu", "1"); db.ayar_yaz("bakim_donus", "<img src=x onerror=alert(1)>")
    at = _app("Genel bakış"); at.run()
    assert "<img src=x" not in _metin(at)
