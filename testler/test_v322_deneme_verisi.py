"""v3.22: Kurucu'ya özel, onaylı ve yedekli "Deneme verilerini sil" aracı (SENTETİK veri). Otomatik silme YOK."""
from __future__ import annotations

import pytest

import db
import deneme_verisi as dv
from testler.test_v312_uzak_yedek import _kayit
from testler.test_v321_anlamsiz_kayit import _calisma
from testler.test_v37_denetim import _app


def _doldur():
    _kayit()
    with db.baglanti() as c:
        no = c.execute("SELECT takip_no FROM bildirimler LIMIT 1").fetchone()[0]
    db.not_ekle(no, "Sentetik inceleme notu", "ogretmen1")
    _calisma("Siber zorbalık semineri", "Ayşe Yılmaz", "Rehberlik servisi")
    return no


def test_sayilar_ve_bos_veritabani(temiz_veritabani):
    assert dv.sayilar() == {"bildirimler": 0, "onleyici": 0, "giris": 0}
    _doldur()
    s = dv.sayilar()
    assert s["bildirimler"] >= 3 and s["onleyici"] == 1      # bildirim + not + işlem geçmişi


def test_yedek_olmadan_silinmez(temiz_veritabani):
    _doldur()
    with pytest.raises(RuntimeError, match="yedek"):
        dv.sil(["bildirimler"], "kurucu_test", yedek_alindi=False)
    assert dv.sayilar()["bildirimler"] > 0


def test_kategori_secilmeden_veya_bilinmeyen_kategoriyle_silinmez(temiz_veritabani):
    _doldur()
    with pytest.raises(RuntimeError):
        dv.sil([], "kurucu_test", True)
    with pytest.raises(RuntimeError, match="Bilinmeyen"):
        dv.sil(["denetim_kaydi"], "kurucu_test", True)       # günlük silinemez
    assert dv.sayilar()["bildirimler"] > 0


def test_yalniz_secilen_kategori_silinir_ve_gunluge_yazilir(temiz_veritabani):
    _doldur()
    onceki = db.veri_sayilari()["denetim"]
    sonuc = dv.sil(["bildirimler"], "kurucu_test", True)
    assert sonuc["bildirimler"] >= 3
    s = dv.sayilar()
    assert s["bildirimler"] == 0 and s["onleyici"] == 1       # çalışma kaydına dokunulmadı
    assert db.veri_sayilari()["denetim"] == onceki + 1
    assert db.son_denetim_zamani("Kurucu: Deneme verileri silindi")


def test_onleyici_silinir_cocuk_tablolari_once(temiz_veritabani):
    _calisma("Siber zorbalık semineri", "Ayşe Yılmaz", "Rehberlik servisi")
    with db.baglanti() as c:
        cid = c.execute("SELECT id FROM onleyici_calismalar").fetchone()[0]
        c.execute("INSERT INTO onleyici_calisma_gecmisi (calisma_id, zaman, aktor, islem, ayrinti) VALUES (?,?,?,?,?)",
                  (cid, db.simdi(), "ogretmen1", "olusturuldu", "sentetik"))
    sonuc = dv.sil(["onleyici"], "kurucu_test", True)          # FK ihlali olursa burada patlar
    assert sonuc["onleyici"] == 2 and dv.sayilar()["onleyici"] == 0


def test_gunluk_muhru_ve_ayarlar_korunur(temiz_veritabani):
    _doldur()
    db.ayar_yaz("duyuru", "Sentetik duyuru")
    dv.sil(["bildirimler", "onleyici", "giris"], "kurucu_test", True)
    assert db.ayar_getir("duyuru") == "Sentetik duyuru"
    assert db.gunluk_butunlugu()["durum"] in ("saglam", "bos") and db.gunluk_butunlugu()["toplam"] >= 1


def test_onay_kelimesi():
    assert dv.onay_gecerli("SIL") and dv.onay_gecerli(" SIL ")
    assert not dv.onay_gecerli("sil") and not dv.onay_gecerli("") and not dv.onay_gecerli("SİL")


def test_kurucu_panelinde_gorunur_yonetici_panelinde_yok(temiz_veritabani):
    at = _app("Kurucu kontrol paneli", "kurucu"); at.run()
    assert not at.exception
    assert any("Deneme verilerini sil" in m.value for m in at.markdown)
    assert any("SIL" in t.label for t in at.text_input)
    sil = [b for b in at.button if "Seçili deneme verilerini sil" in b.label]
    assert sil and sil[0].disabled                            # onay yokken düğme kapalı
    at2 = _app("Kurucu kontrol paneli", "yonetici"); at2.run()
    assert not any("Deneme verilerini sil" in m.value for m in at2.markdown)


def test_arayuzden_onayla_sil_yedek_ve_kutular_sifirlanir(temiz_veritabani):
    _doldur()
    at = _app("Kurucu kontrol paneli", "kurucu"); at.run()
    assert not at.exception
    [c for c in at.checkbox if c.key == "dv_bildirimler_0"][0].check()
    [c for c in at.checkbox if c.key == "dv_onay_0"][0].check()
    [t for t in at.text_input if t.key == "dv_yazi_0"][0].input("yanlis")
    at.run()
    assert [b for b in at.button if b.key == "dv_sil_0"][0].disabled        # yanlış kelime
    [t for t in at.text_input if t.key == "dv_yazi_0"][0].input("SIL")
    at.run()
    [b for b in at.button if b.key == "dv_sil_0"][0].click()
    at.run()
    assert not at.exception and dv.sayilar()["bildirimler"] == 0
    assert at.session_state["dv_yedek"]["veri"][:15] == b"SQLite format 3"   # silme öncesi yedek indirilebilir
    assert at.session_state["dv_n"] == 1
    assert any("Deneme verileri silindi" in s.value for s in at.success)
    assert not [c for c in at.checkbox if c.key == "dv_onay_1"][0].value     # yeni onay gerekir
