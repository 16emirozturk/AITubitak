"""v3.17: tek seferlik, onaylı, Kurucu'ya özel sistem sıfırlama (yalnızca SENTETİK veri)."""
from __future__ import annotations

import pytest

import db
import uzak_yedek as uy
from testler.test_v312_uzak_yedek import github, _kayit  # noqa: F401  (sahte GitHub fixture'ı)
from testler.test_v37_denetim import _app


def _tablo_say(tablo):
    with db.baglanti() as c:
        return c.execute(f"SELECT COUNT(*) FROM {tablo}").fetchone()[0]


def test_sifirlama_kayitlari_siler_gunlugu_ve_ayarlari_korur(temiz_veritabani):
    for _ in range(3):
        _kayit()
    db.ayar_yaz("duyuru", "Sentetik duyuru")
    onceki_gunluk = _tablo_say("denetim_kaydi")
    sayilar = db.sistemi_sifirla("kurucu_test")
    assert sayilar["bildirimler"] == 3
    assert _tablo_say("bildirimler") == 0
    assert db.ayar_getir("duyuru", "") == "Sentetik duyuru"          # ayarlar korunur
    assert _tablo_say("denetim_kaydi") == onceki_gunluk + 1          # günlük korunur, sıfırlama günlüğe yazılır
    assert db.gunluk_butunlugu()["durum"] in ("saglam", "bos")       # mühür bozulmaz


def test_sifirlama_otomatik_silme_degil_eski_kural_korunur(temiz_veritabani):
    with pytest.raises(RuntimeError, match="kayıt silme devre dışıdır"):
        db.sonuclanmis_kayitlari_sil(360, "test")


def test_sifirlama_arayuzu_onay_olmadan_dugme_kapali(temiz_veritabani):
    _kayit()
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert not at.exception
    d = [b for b in at.button if b.key == "kp_sifirla_dugme"][0]
    assert d.disabled
    [c for c in at.checkbox if c.key == "kp_sifirla_onay1"][0].check().run()
    d = [b for b in at.button if b.key == "kp_sifirla_dugme"][0]
    assert d.disabled                                                # yazı onayı da gerekli
    [t for t in at.text_input if t.key == "kp_sifirla_onay2"][0].input("yanlis").run()
    assert [b for b in at.button if b.key == "kp_sifirla_dugme"][0].disabled
    assert _tablo_say("bildirimler") == 1                            # hiçbir şey silinmedi


def test_sifirlama_arayuzu_onayla_siler(temiz_veritabani):
    _kayit(); _kayit()
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    [c for c in at.checkbox if c.key == "kp_sifirla_onay1"][0].check().run()
    [t for t in at.text_input if t.key == "kp_sifirla_onay2"][0].input("sifirla").run()
    [b for b in at.button if b.key == "kp_sifirla_dugme"][0].click().run()
    assert not at.exception
    assert _tablo_say("bildirimler") == 0
    assert any("Sistem sıfırlandı." in s.value for s in at.success)


def test_sifirlama_yonetici_panelinde_yok(temiz_veritabani):
    _kayit()
    at = _app("Kurucu kontrol paneli", rol="yonetici"); at.run()
    assert not [b for b in at.button if b.key == "kp_sifirla_dugme"]
    assert _tablo_say("bildirimler") == 1


def test_sifirlama_uzak_yedegi_sifirlanmis_veritabaniyla_gunceller(temiz_veritabani, github):
    _kayit()
    assert uy.simdi_yedekle()[0]
    eski = github.dosya[1]
    db.sistemi_sifirla("kurucu_test")
    ok, _ = uy.simdi_yedekle()                    # normal yedek: boş veritabanı korumasıyla yazmaz
    assert ok and github.dosya[1] == eski
    ok, _ = uy.simdi_yedekle(zorla=True)          # sıfırlama sonrası zorunlu yazım
    assert ok and github.dosya[1] != eski
    veri = uy.indir()
    db.veritabani_yedegini_yukle(veri)
    assert _tablo_say("bildirimler") == 0         # yeniden başlatmada eski kayıtlar geri gelmez


def test_sifirlama_bagli_kayitlar_varken_de_calisir(temiz_veritabani):
    sonuc = _kayit()
    with db.baglanti() as c:
        takip = c.execute("SELECT takip_no FROM bildirimler LIMIT 1").fetchone()[0]
    db.not_ekle(takip, "Sentetik not", "rehber_test")
    assert _tablo_say("inceleme_notlari") == 1 and _tablo_say("islem_gecmisi") >= 0 and sonuc
    db.sistemi_sifirla("kurucu_test")
    assert _tablo_say("bildirimler") == 0 and _tablo_say("inceleme_notlari") == 0 and _tablo_say("islem_gecmisi") == 0
