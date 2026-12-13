"""v3.21.1: uzak yedek yalnızca bildirimi değil çalışma kaydını/günlüğü de kapsar; açılışta erişim hatasında iyi yedeğin
üzerine yazılmaz (sahte GitHub; yalnızca SENTETİK veri)."""
from __future__ import annotations

import pytest

import db
import uzak_yedek as uy
from testler.test_v312_uzak_yedek import github, _kayit  # noqa: F401
from testler.test_v321_anlamsiz_kayit import _calisma


@pytest.fixture(autouse=True)
def _sifirla():
    uy._durum["dogrulandi"] = False
    yield
    uy._durum["dogrulandi"] = False


def _bildirim_say():
    return db.veri_sayilari()["bildirim"]


def test_bos_veritabani_yazilmaz(temiz_veritabani, github):
    assert "boş" in uy.yukle()
    assert github.dosya is None


def test_yalniz_calisma_kaydi_olsa_da_yedeklenir(temiz_veritabani, github):
    _calisma("Siber zorbalık semineri", "Ayşe Yılmaz", "Rehberlik servisi")
    assert _bildirim_say() == 0
    assert "şifreli yedek yazıldı" in uy.yukle()
    assert github.dosya is not None


def test_yalniz_gunluk_ve_ayar_olsa_da_yedeklenir(temiz_veritabani, github):
    db.ayar_yaz("duyuru", "Sentetik duyuru")
    db.denetim_ekle("kurucu_test", "Kurucu: Duyuru yayınlandı")
    assert "şifreli yedek yazıldı" in uy.yukle()


def test_yeniden_baslatmada_calisma_kaydi_geri_gelir(temiz_veritabani, github):
    _calisma("Siber zorbalık semineri", "Ayşe Yılmaz", "Rehberlik servisi")
    uy.yukle()
    with db.baglanti() as c:                                   # siteyi yeniden başlatma: disk sıfırlanır
        c.execute("DELETE FROM onleyici_calisma_gecmisi"); c.execute("DELETE FROM onleyici_calismalar")
        c.execute("DELETE FROM denetim_kaydi")
    assert db.veri_sayilari() == {"bildirim": 0, "onleyici": 0, "denetim": 0}
    uy._durum["dogrulandi"] = False
    assert "geri yüklendi" in uy.acilista_geri_yukle()
    assert db.veri_sayilari()["onleyici"] == 1


def test_dolu_veritabani_acilista_ezilmez(temiz_veritabani, github):
    _calisma("Eski çalışma", "Ayşe Yılmaz", "Rehberlik servisi")
    uy.yukle()
    _calisma("Yeni çalışma", "Mehmet Kaya", "Rehberlik servisi")
    uy._durum["dogrulandi"] = False
    assert uy.acilista_geri_yukle() == ""
    assert db.veri_sayilari()["onleyici"] == 2


def test_acilista_depoya_erisilemezse_iyi_yedegin_ustune_yazilmaz(temiz_veritabani, github):
    _calisma("Gerçek çalışma", "Ayşe Yılmaz", "Rehberlik servisi")
    uy.yukle()
    iyi = github.dosya[1]
    with db.baglanti() as c:                                   # yeniden başlatma: yeni boş disk
        c.execute("DELETE FROM onleyici_calisma_gecmisi"); c.execute("DELETE FROM onleyici_calismalar")
        c.execute("DELETE FROM denetim_kaydi")
    uy._durum["dogrulandi"] = False
    github.durum_kodu = 502                                    # açılışta GitHub hata veriyor
    assert uy.acilista_geri_yukle() == ""
    assert not uy._durum["dogrulandi"]
    db.denetim_ekle("(bilinmiyor)", "Başarısız yönetici giriş denemesi")    # biri siteye girdi: veritabanı artık boş değil
    with pytest.raises(RuntimeError, match="koruma"):
        uy.yukle()
    github.durum_kodu = None
    assert github.dosya[1] == iyi                              # depodaki iyi yedek bozulmadı


def test_erisim_duzelince_gecikmeli_geri_yukleme_ve_yazma(temiz_veritabani, github):
    _calisma("Gerçek çalışma", "Ayşe Yılmaz", "Rehberlik servisi")
    uy.yukle()
    with db.baglanti() as c:
        c.execute("DELETE FROM onleyici_calisma_gecmisi"); c.execute("DELETE FROM onleyici_calismalar")
        c.execute("DELETE FROM denetim_kaydi")
    uy._durum["dogrulandi"] = False
    github.durum_kodu = 502
    uy.acilista_geri_yukle()
    db.denetim_ekle("(bilinmiyor)", "Başarısız yönetici giriş denemesi")
    github.durum_kodu = None                                   # GitHub düzeldi
    assert "şifreli yedek yazıldı" in uy.yukle()
    assert db.veri_sayilari()["onleyici"] == 1                 # çalışma kaydı gecikmeli olarak geri geldi
    assert uy._durum["dogrulandi"]
