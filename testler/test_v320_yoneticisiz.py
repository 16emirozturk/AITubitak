"""v3.20: ortak Yönetici hesabı olmadan (yalnızca öğretmen hesapları + Kurucu) çalışma (SENTETİK veri)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

import guvenlik
from testler.test_v319_ogretmen_hesaplari import H_1, H_2, H_K, H_Y, _giris as _giris_ham  # noqa: F401

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _yoneticisiz(ogretmen=True):
    h = {"kurucu": {"username": "kurucu_test", "password_hash": H_K}}
    if ogretmen:
        h["ogretmenler"] = {"ogretmen1": {"password_hash": H_1}, "ogretmen2": {"password_hash": H_2}}
    return h


def _app(sayfa, hesap, rol="", ad=""):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = hesap
    at.session_state["ana_menu"] = sayfa
    at.session_state["dil"] = "Türkçe"
    if rol:
        at.session_state["yonetici_giris"] = True
        at.session_state["yonetici_rol"] = rol
        at.session_state["yonetici_adi"] = ad or "kurucu_test"
        at.session_state["son_etkinlik"] = time.time()
        at.session_state["giris_zamani"] = time.time()
    return at


def _giris(hesap, sayfa, ad, parola):
    at = _app(sayfa, hesap); at.run()
    at.text_input[0].input(ad); at.text_input[1].input(parola)
    [b for b in at.button if "giriş yap" in b.label][0].click(); at.run()
    return at


def test_yukleyici_yonetici_bolumu_olmadan_kabul_eder():
    h, hata = guvenlik.rol_hesaplarini_yukle({"hesaplar": _yoneticisiz()})
    assert hata == "" and set(h) == {"kurucu"}


def test_yukleyici_kurucu_zorunlu_kalir_ve_yarim_yonetici_reddedilir():
    _, hata = guvenlik.rol_hesaplarini_yukle({"hesaplar": {"yonetici": {"username": "okul_yonetici", "password_hash": H_Y}}})
    assert "kurucu" in hata
    _, hata = guvenlik.rol_hesaplarini_yukle({"hesaplar": {"kurucu": {"username": "kurucu_test", "password_hash": H_K},
                                                          "yonetici": {"username": "okul_yonetici"}}})
    assert "zorunludur" in hata


def test_ogretmen_ortak_yonetici_olmadan_girer(temiz_veritabani):
    at = _giris(_yoneticisiz(), "Yönetici girişi", "ogretmen1", "Ogretmen1-Test-2026!")
    assert not at.exception and at.session_state["yonetici_giris"] and at.session_state["yonetici_adi"] == "ogretmen1"


def test_eski_ortak_yonetici_artik_giremez_ve_yanlis_parola_girmez(temiz_veritabani):
    assert not _giris(_yoneticisiz(), "Yönetici girişi", "okul_yonetici", "Yonetici-Test-2026!").session_state["yonetici_giris"]
    assert not _giris(_yoneticisiz(), "Yönetici girişi", "ogretmen1", "yanlis-parola").session_state["yonetici_giris"]


def test_kurucu_yoneticisiz_da_girer(temiz_veritabani):
    at = _giris(_yoneticisiz(), "Kurucu girişi", "kurucu_test", "Kurucu-Test-2026!")
    assert at.session_state["yonetici_giris"] and at.session_state["yonetici_rol"] == "kurucu"


def test_hic_yonetici_ve_ogretmen_yoksa_yonetici_girisi_hata_verir(temiz_veritabani):
    at = _app("Yönetici girişi", _yoneticisiz(ogretmen=False)); at.run()
    assert not at.exception and any("yapılandırılmamış" in e.value for e in at.error)
    k = _giris(_yoneticisiz(ogretmen=False), "Kurucu girişi", "kurucu_test", "Kurucu-Test-2026!")
    assert k.session_state["yonetici_giris"]          # Kurucu her durumda girer (acil durum)


def test_kurucu_sayfalari_yoneticisiz_calisir(temiz_veritabani):
    for sayfa in ("Kurucu kontrol paneli", "Öğretmen hesapları", "Güvenlik merkezi"):
        at = _app(sayfa, _yoneticisiz(), rol="kurucu"); at.run()
        assert not at.exception, sayfa
    at = _app("Öğretmen hesapları", _yoneticisiz(), rol="kurucu"); at.run()
    assert set(at.dataframe[0].value["Hesap"]) == {"ogretmen1", "ogretmen2"}


def test_guvenlik_listesinde_olmayan_yonetici_icin_satir_yok(temiz_veritabani):
    at = _app("Güvenlik merkezi", _yoneticisiz(), rol="kurucu"); at.run()
    basliklar = " ".join(str(v) for v in at.dataframe[0].value["Kontrol"])
    assert "Kurucu iki adımlı doğrulama" in basliklar or "Kurucu" in basliklar
    assert "Yönetici iki adımlı doğrulama" not in basliklar
