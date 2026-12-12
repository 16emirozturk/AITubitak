"""v3.12 şifreli uzak yedek (sahte GitHub API; yalnızca SENTETİK veri). Canlı GitHub çağrısı YAPILMAZ."""
from __future__ import annotations

import base64
import json
import time

import pytest

import db
import uzak_yedek as uy
from testler.test_v37_denetim import _app

ANAHTAR = uy.anahtar_uret()
TOKEN = "github_pat_SENTETIK_TOKEN_123"


class SahteGitHub:
    def __init__(self):
        self.dosya = None       # (sha, bytes)
        self.cagrilar = []
        self.durum_kodu = None  # hata simülasyonu

    def __call__(self, yontem, url, token, govde=None, kabul="", timeout=0):
        self.cagrilar.append((yontem, url, token))
        assert token == TOKEN
        if self.durum_kodu:
            return self.durum_kodu, b"{}"
        if yontem == "GET":
            if self.dosya is None:
                return 404, b"{}"
            if "raw" in kabul:
                return 200, self.dosya[1]
            return 200, json.dumps({"sha": self.dosya[0]}).encode()
        istek = json.loads(govde)
        if self.dosya is not None:
            assert istek.get("sha") == self.dosya[0]
        self.dosya = (f"sha{len(self.cagrilar)}", base64.b64decode(istek["content"]))
        return 200, b"{}"


@pytest.fixture
def github(monkeypatch):
    sg = SahteGitHub()
    monkeypatch.setattr(uy, "_http", sg)
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_TOKEN", TOKEN)
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_DEPO", "sahip/yedek-depo")
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_ANAHTAR", ANAHTAR)
    return sg


def _kayit():
    return db.bildirim_ekle(olay_turu="Hakaret veya alay", ortam="Sınıfta", zaman_bilgisi="Bugün",
                            tekrar_durumu="Bir kez oldu", aciklama="Sentetik deneme metni, kısa bir olay anlatımı.", anonim=True)


def test_yapilandirma_eksikse_kapali(monkeypatch):
    for k in ("TOKEN", "DEPO", "ANAHTAR"):
        monkeypatch.delenv(f"GUVENLI_OKUL_YEDEK_{k}", raising=False)
    assert uy.yapilandirma() is None and not uy.etkin_mi()
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_TOKEN", TOKEN)
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_DEPO", "gecersiz depo adi")
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_ANAHTAR", ANAHTAR)
    assert uy.yapilandirma() is None
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_DEPO", "sahip/depo")
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_ANAHTAR", "bozuk-anahtar")
    assert uy.yapilandirma() is None


def test_sifreli_yazilir_cozulur_ve_yanlis_anahtar_reddedilir(temiz_veritabani, github):
    _kayit()
    assert "yazıldı" in uy.yukle()
    ham = github.dosya[1]
    assert b"SQLite format 3" not in ham and b"Sentetik deneme" not in ham      # depoda düz metin yok
    assert uy.indir().startswith(b"SQLite format 3")
    with pytest.raises(ValueError):
        uy.coz(ham, uy.anahtar_uret())
    ok, msg = uy.dene()
    assert ok and "başarılı" in msg


def test_bos_veritabani_yedegin_ustune_yazmaz(temiz_veritabani, github):
    _kayit(); uy.yukle()
    onceki = github.dosya
    # site yeniden başlamış gibi: boş veritabanı
    db.DB_YOLU.unlink(); db.hazirla(); db.anonim_hazirla()
    assert "yazılmadı" in uy.yukle()
    assert github.dosya == onceki


def test_acilista_bos_veritabani_yedekten_geri_yuklenir(temiz_veritabani, github):
    no = _kayit()["takip_no"]
    uy.yukle()
    db.DB_YOLU.unlink(); db.hazirla(); db.anonim_hazirla()
    assert db.veritabani_durumunu_kontrol_et()["bildirim"] == 0
    assert "geri yüklendi" in uy.acilista_geri_yukle()
    assert db.veritabani_durumunu_kontrol_et()["bildirim"] == 1
    assert no
    assert any("Uzak yedekten" in r["islem"] for r in db.denetim_getir())
    # dolu veritabanında bir daha dokunmaz
    assert uy.acilista_geri_yukle() == ""


def test_hata_mesaji_token_icermez(temiz_veritabani, github):
    _kayit()
    github.durum_kodu = 403
    ok, msg = uy.simdi_yedekle()
    assert not ok and "403" in msg and TOKEN not in msg and ANAHTAR not in msg
    assert TOKEN not in uy.durum_ozeti()["son_hata"]


def test_degisiklik_kancasi_ve_aralik(temiz_veritabani, github, monkeypatch):
    monkeypatch.setattr(uy, "MIN_ARALIK_SN", 0.4)
    uy._durum["son_gonderim"] = time.time()          # az önce yedeklenmiş gibi: patlama sonda tek yedekte birleşir
    db.DEGISIKLIK_KANCASI = uy.gonder_zamanla
    _kayit()
    for _ in range(5):
        db.denetim_ekle("test", "deneme")
    assert uy.durum_ozeti()["bekleyen"] is True
    time.sleep(1.2)
    puts = [c for c in github.cagrilar if c[0] == "PUT"]
    assert len(puts) == 1                                   # patlama tek yedekte toplandı
    assert uy.durum_ozeti()["son_basari"] and not uy.durum_ozeti()["son_hata"]


def test_kurucu_paneli_uzak_yedek_ui(temiz_veritabani, github):
    _kayit()
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert not at.exception
    assert not any("Tanımlı değil" in w.value for w in at.warning)
    [b for b in at.button if "Şimdi uzak yedekle" in b.label][0].click().run()
    assert any("yazıldı" in s.value for s in at.success) and github.dosya is not None
    [b for b in at.button if "şifre çözmeyi dene" in b.label][0].click().run()
    assert any("şifre çözme başarılı" in s.value for s in at.success)


def test_yapilandirma_yokken_uyari_ve_anahtar_uretme(temiz_veritabani, monkeypatch):
    for k in ("TOKEN", "DEPO", "ANAHTAR"):
        monkeypatch.delenv(f"GUVENLI_OKUL_YEDEK_{k}", raising=False)
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert any("Tanımlı değil" in w.value for w in at.warning)
    assert uy.sifrele(b"x", uy.anahtar_uret())          # anahtar üretimi kodda duruyor (arayüz düğmesi v3.13'te kaldırıldı)


def test_anahtar_olarak_uzun_yazi_kullanilabilir(temiz_veritabani, github, monkeypatch):
    yazi = "kitap masa bulut 7241 yildiz nehir 9083"
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_ANAHTAR", yazi)
    _kayit()
    assert uy.etkin_mi() and "yazıldı" in uy.yukle()
    assert uy.indir().startswith(b"SQLite format 3")                  # aynı yazı = aynı anahtar
    assert b"Sentetik deneme" not in github.dosya[1]
    with pytest.raises(ValueError):
        uy.coz(github.dosya[1], "baska bir uzun yazi 123456")        # farklı yazı çözemez
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_ANAHTAR", "kisa")
    assert not uy.etkin_mi()                                          # çok kısa yazı reddedilir
