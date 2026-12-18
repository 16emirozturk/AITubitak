"""v3.25: bildirim ekleri (resim + bağlantı). Yalnızca sentetik resimler kullanılır."""
from __future__ import annotations

import io

import pytest
from PIL import Image

import db
import ekler
from sabitler import OLAY_TURLERI

OLAY = OLAY_TURLERI[0]


class _Dosya:
    def __init__(self, ad: str, veri: bytes):
        self.name, self._veri = ad, veri

    def getvalue(self) -> bytes:
        return self._veri


def _resim(bicim="JPEG", boyut=(2400, 1600), exif=True) -> bytes:
    r = Image.new("RGB", boyut, (40, 90, 160))
    b = io.BytesIO()
    if exif and bicim == "JPEG":
        ex = Image.Exif()
        ex[0x010F] = "SentetikKamera"          # Make
        ex[0x8825] = {1: "N", 2: (39.0, 55.0, 0.0)}   # GPS
        r.save(b, format=bicim, exif=ex)
    else:
        r.save(b, format=bicim)
    return b.getvalue()


def test_resim_exif_temizlenir_ve_kucultulur():
    ham = _resim()
    assert Image.open(io.BytesIO(ham)).getexif()          # kaynakta EXIF var
    temiz = ekler.resim_isle(ham)
    r = Image.open(io.BytesIO(temiz))
    assert r.format == "JPEG" and max(r.size) <= ekler.MAKS_KENAR
    assert not r.getexif() and b"SentetikKamera" not in temiz


def test_png_saydam_kabul_edilir():
    r = Image.new("RGBA", (50, 50), (255, 0, 0, 120)); b = io.BytesIO(); r.save(b, format="PNG")
    assert Image.open(io.BytesIO(ekler.resim_isle(b.getvalue()))).mode == "RGB"


@pytest.mark.parametrize("veri", [b"", b"bu bir resim degil", b"%PDF-1.4 sahte"])
def test_gecersiz_resim_reddedilir(veri):
    with pytest.raises(ekler.EkHata):
        ekler.resim_isle(veri)


def test_buyuk_dosya_ve_fazla_resim_reddedilir():
    with pytest.raises(ekler.EkHata):
        ekler.resim_isle(b"0" * (ekler.MAKS_RESIM_BAYT + 1))
    with pytest.raises(ekler.EkHata):
        ekler.resimleri_isle([_Dosya(f"r{i}.jpg", _resim(boyut=(10, 10))) for i in range(4)])
    with pytest.raises(ekler.EkHata):
        ekler.resimleri_isle([_Dosya("zararli.svg", _resim(boyut=(10, 10)))])


def test_baglanti_dogrulama():
    sonuc = ekler.baglantilari_ayikla("https://ornek.test/gonderi/1\nhttp://ornek.test/a  https://ornek.test/gonderi/1")
    assert [e["url"] for e in sonuc] == ["https://ornek.test/gonderi/1", "http://ornek.test/a"]
    assert ekler.baglantilari_ayikla("") == []
    for kotu in ("javascript:alert(1)", "data:text/html,x", "ftp://ornek.test/x", "https://kullanici:parola@ornek.test/",
                 "https://localhost/x", "ornek.test/x", "https://" + "a" * 600 + ".test"):
        with pytest.raises(ekler.EkHata):
            ekler.baglantilari_ayikla(kotu)
    with pytest.raises(ekler.EkHata):
        ekler.baglantilari_ayikla(" ".join(f"https://ornek.test/{i}" for i in range(4)))


def test_ekler_bildirimle_kaydedilir_ve_getirilir(temiz_veritabani):
    liste = ekler.resimleri_isle([_Dosya("a.jpg", _resim(boyut=(30, 30)))]) + ekler.baglantilari_ayikla("https://ornek.test/x")
    s = db.anonim_bildirim_ekle("j" * 40, olay_turu=OLAY, ortam="Sınıfta", zaman_bilgisi="Bugün",
                                tekrar_durumu="Bir kez oldu", aciklama="Sentetik deneme metni, gerçek kişi yok.",
                                demo=True, ekler=liste)
    kayit = db.bildirim_eklerini_getir(s["takip_no"])
    assert [e["tur"] for e in kayit] == ["resim", "baglanti"]
    assert kayit[0]["veri"][:2] == b"\xff\xd8" and kayit[1]["url"] == "https://ornek.test/x"
    with db.baglanti() as c:
        assert c.execute("SELECT COUNT(*) FROM islem_gecmisi WHERE takip_no=? AND islem='Ek eklendi'",
                         (s["takip_no"],)).fetchone()[0] == 1


def test_eksiz_bildirim_bos_liste(temiz_veritabani):
    s = db.anonim_bildirim_ekle("k" * 40, olay_turu=OLAY, ortam="Sınıfta", zaman_bilgisi="Bugün",
                                tekrar_durumu="Bir kez oldu", aciklama="Sentetik deneme metni.", demo=True)
    assert db.bildirim_eklerini_getir(s["takip_no"]) == []
