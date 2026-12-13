"""v3.22: yedek 404/401 hatalarının nedeni ayrıştırılır; mesaja istek adresi ve GitHub'ın 'message' alanı eklenir,
token ASLA yazılmaz (sahte GitHub; yalnızca SENTETİK veri)."""
from __future__ import annotations

import json

import pytest

import db
import uzak_yedek as uy
from testler.test_v312_uzak_yedek import ANAHTAR, TOKEN, _kayit  # noqa: F401


class Yonlendirici:
    """URL'ye göre yanıt veren sahte GitHub: repo / branches / contents."""
    def __init__(self, repo=(200, {"permissions": {"push": True}}), dal=(200, {}), get=(404, {"message": "Not Found"}),
                 put=(404, {"message": "Not Found"})):
        self.repo, self.dal, self.get, self.put = repo, dal, get, put
        self.cagrilar = []

    def __call__(self, yontem, url, token, govde=None, kabul="", timeout=0):
        self.cagrilar.append((yontem, url))
        assert token == TOKEN
        if "/branches/" in url:
            d, g = self.dal
        elif "/contents/" in url:
            d, g = self.get if yontem == "GET" else self.put
        else:
            d, g = self.repo
        return d, json.dumps(g).encode()


@pytest.fixture
def ortam(monkeypatch):
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_TOKEN", TOKEN)
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_DEPO", "sahip/yedek-depo")
    monkeypatch.setenv("GUVENLI_OKUL_YEDEK_ANAHTAR", ANAHTAR)
    uy._durum["dogrulandi"] = False
    yield monkeypatch
    uy._durum["dogrulandi"] = False


def _kur(ortam, **kw):
    y = Yonlendirici(**kw)
    ortam.setattr(uy, "_http", y)
    return y


def test_depo_yok_404(ortam):
    _kur(ortam, repo=(404, {"message": "Not Found"}))
    ok, m = uy.depo_durumu(uy.yapilandirma())
    assert not ok and "Depo bulunamadı" in m
    assert "https://api.github.com/repos/sahip/yedek-depo" in m and "Not Found" in m and TOKEN not in m


def test_token_gecersiz_401(ortam):
    _kur(ortam, repo=(401, {"message": "Bad credentials"}))
    ok, m = uy.depo_durumu(uy.yapilandirma())
    assert not ok and "401" in m and "Bad credentials" in m and TOKEN not in m


def test_yazma_izni_yok(ortam):
    _kur(ortam, repo=(200, {"permissions": {"push": False}}))
    ok, m = uy.depo_durumu(uy.yapilandirma())
    assert not ok and "yazma izni yok" in m


def test_dal_yok_bos_depo(ortam):
    _kur(ortam, dal=(404, {"message": "Branch not found"}))
    ok, m = uy.depo_durumu(uy.yapilandirma())
    assert not ok and "dalı yok" in m and "/branches/main" in m and "Branch not found" in m


def test_her_sey_tamam(ortam):
    _kur(ortam)
    ok, m = uy.depo_durumu(uy.yapilandirma())
    assert ok


def test_yazma_404_depo_ve_dal_tamam_ama_dosya_yazilamadi(temiz_veritabani, ortam):
    _kur(ortam)           # repo 200 push True, dal 200; contents GET 404, PUT 404
    _kayit()
    with pytest.raises(RuntimeError) as e:
        uy.yukle()
    m = str(e.value)
    assert "Depo ve dal bulundu ama dosya yazılamadı" in m and "Contents" in m
    assert "PUT https://api.github.com/repos/sahip/yedek-depo/contents/" in m and "Not Found" in m
    assert TOKEN not in m and "***" not in m or TOKEN not in m


def test_yazma_404_depo_yok_nedeni_gosterilir(temiz_veritabani, ortam):
    _kur(ortam, repo=(404, {"message": "Not Found"}), put=(404, {"message": "Not Found"}))
    _kayit()
    with pytest.raises(RuntimeError) as e:
        uy.yukle()
    assert "Depo bulunamadı" in str(e.value) and "Only select repositories" in str(e.value)


def test_dene_404_once_depo_durumu(temiz_veritabani, ortam):
    _kur(ortam, repo=(404, {"message": "Not Found"}))
    ok, m = uy.dene()
    assert not ok and "Depo bulunamadı" in m and TOKEN not in m


def test_dene_depo_tamam_yedek_yok(temiz_veritabani, ortam):
    _kur(ortam)
    ok, m = uy.dene()
    assert ok and "henüz yedek yok" in m
    assert "contents/" in m and TOKEN not in m


def test_istek_ozeti_sorgu_dizesini_ve_token_yazmaz():
    s = uy._istek_ozeti("GET", "https://api.github.com/repos/a/b/contents/x?ref=main&access_token=GIZLI", 404, b'{"message":"Not Found"}')
    assert "GIZLI" not in s and "?ref" not in s and "Not Found" in s
