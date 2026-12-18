"""v3.19: öğretmen hesapları (Secrets), hesap bazlı askıya alma, Kurucu 'Öğretmen hesapları' sayfası (SENTETİK veri)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

import db
import guvenlik
from testler.test_v312_uzak_yedek import _kayit

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
H = lambda p: guvenlik.parola_hashle(p, 100_000)  # noqa: E731
H_Y, H_K = H("Yonetici-Test-2026!"), H("Kurucu-Test-2026!")
H_1, H_2 = H("Ogretmen1-Test-2026!"), H("Ogretmen2-Test-2026!")


def _hesap(ekstra=None):
    h = {"yonetici": {"username": "okul_yonetici", "password_hash": H_Y},
         "kurucu": {"username": "kurucu_test", "password_hash": H_K},
         "ogretmenler": {"ogretmen1": {"password_hash": H_1}, "ogretmen2": {"password_hash": H_2}}}
    if ekstra:
        h["ogretmenler"].update(ekstra)
    return h


def _app(sayfa, rol="", ad="", hesap=None):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = hesap or _hesap()
    at.session_state["ana_menu"] = sayfa
    at.session_state["dil"] = "Türkçe"
    if rol:
        at.session_state["yonetici_giris"] = True
        at.session_state["yonetici_rol"] = rol
        at.session_state["yonetici_adi"] = ad or {"kurucu": "kurucu_test", "yonetici": "okul_yonetici"}[rol]
        at.session_state["son_etkinlik"] = time.time()
        at.session_state["giris_zamani"] = time.time()
    return at


# ---------------------------------------------------------------- yükleyici
def test_yukleyici_gecerli_hesaplar():
    sec = {"hesaplar": _hesap()}
    h, hata = guvenlik.ogretmen_hesaplarini_yukle(sec, {"okul_yonetici", "kurucu_test"})
    assert set(h) == {"ogretmen1", "ogretmen2"} and hata == []
    assert h["ogretmen1"]["role"] == "yonetici" and h["ogretmen1"]["username"] == "ogretmen1"


def test_yukleyici_gecersiz_hesap_digerlerini_etkilemez():
    sec = {"hesaplar": _hesap({"ogretmen3": {"password_hash": "pbkdf2_sha256$...BURAYA"},
                               "okul_yonetici": {"password_hash": H_1},
                               "kisa": {"password_hash": H_1}, "ab": {"password_hash": H_1}})}
    h, hata = guvenlik.ogretmen_hesaplarini_yukle(sec, {"okul_yonetici", "kurucu_test"})
    assert "ogretmen1" in h and "ogretmen2" in h and "ogretmen3" not in h and "okul_yonetici" not in h
    assert any("ogretmen3" in x for x in hata) and any("okul_yonetici" in x for x in hata) and any("ab:" in x for x in hata)


def test_yukleyici_bolum_yoksa_bos():
    assert guvenlik.ogretmen_hesaplarini_yukle({"hesaplar": {}}) == ({}, [])
    assert guvenlik.ogretmen_hesaplarini_yukle({}) == ({}, [])


# ---------------------------------------------------------------- giriş
def _giris(ad, parola):
    at = _app("Yönetici girişi"); at.run()
    at.text_input[0].input(ad); at.text_input[1].input(parola)
    [b for b in at.button if "giriş yap" in b.label][0].click(); at.run()
    return at


def test_ogretmen_kendi_adiyla_girer_ve_gunlukte_adi_gorunur(temiz_veritabani):
    at = _giris("ogretmen1", "Ogretmen1-Test-2026!")
    assert not at.exception and at.session_state["yonetici_giris"]
    assert at.session_state["yonetici_adi"] == "ogretmen1" and at.session_state["yonetici_rol"] == "yonetici"
    with db.baglanti() as c:
        assert c.execute("SELECT COUNT(*) FROM denetim_kaydi WHERE aktor='ogretmen1' AND islem LIKE '%girişi'").fetchone()[0] == 1


def test_ogretmen_yanlis_parola_ve_baska_parola_girmez(temiz_veritabani):
    assert not _giris("ogretmen1", "yanlis-parola-123").session_state["yonetici_giris"]
    assert not _giris("ogretmen1", "Ogretmen2-Test-2026!").session_state["yonetici_giris"]   # başkasının parolası
    assert not _giris("ogretmen9", "Ogretmen1-Test-2026!").session_state["yonetici_giris"]   # tanımsız kullanıcı


def test_ana_yonetici_hala_girer(temiz_veritabani):
    at = _giris("okul_yonetici", "Yonetici-Test-2026!")
    assert at.session_state["yonetici_giris"] and at.session_state["yonetici_adi"] == "okul_yonetici"


def test_ogretmen_kurucu_girisinden_giremez(temiz_veritabani):
    at = _app("Kurucu girişi"); at.run()
    at.text_input[0].input("ogretmen1"); at.text_input[1].input("Ogretmen1-Test-2026!")
    [b for b in at.button if "giriş yap" in b.label][0].click(); at.run()
    assert not at.session_state["yonetici_giris"]


def test_ogretmen_kurucu_sayfalarina_giremez(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="yonetici", ad="ogretmen1"); at.run()
    assert not at.exception and not [b for b in at.button if b.key and b.key.startswith("oh_")]


# ---------------------------------------------------------------- askıya alma
def test_askiya_alinan_ogretmen_giremez_digeri_girer(temiz_veritabani):
    db.hesap_askisi_yaz("ogretmen1", True)
    a = _giris("ogretmen1", "Ogretmen1-Test-2026!")
    assert not a.session_state["yonetici_giris"] and any("askıya alındı" in e.value for e in a.error)
    b = _giris("ogretmen2", "Ogretmen2-Test-2026!")
    assert b.session_state["yonetici_giris"]
    c = _giris("okul_yonetici", "Yonetici-Test-2026!")          # ana yönetici etkilenmez
    assert c.session_state["yonetici_giris"]


def test_askidaki_ogretmenin_acik_oturumu_duser(temiz_veritabani):
    db.hesap_askisi_yaz("ogretmen1", True)
    at = _app("Bildirim inceleme", rol="yonetici", ad="ogretmen1"); at.run()
    assert not at.session_state["yonetici_giris"]
    ok = _app("Bildirim inceleme", rol="yonetici", ad="ogretmen2"); ok.run()
    assert ok.session_state["yonetici_giris"]


def test_secrets_ten_silinen_ogretmenin_oturumu_duser(temiz_veritabani):
    at = _app("Bildirim inceleme", rol="yonetici", ad="ogretmen7"); at.run()
    assert not at.session_state["yonetici_giris"]


# ---------------------------------------------------------------- Kurucu sayfası
def test_kurucu_sayfasi_hesaplari_listeler(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="kurucu"); at.run()
    assert not at.exception
    satirlar = at.dataframe[0].value
    assert set(satirlar["Hesap"]) == {"okul_yonetici", "ogretmen1", "ogretmen2"}


def test_kurucu_sayfasi_hesap_bazli_askiya_alma(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="kurucu"); at.run()
    at.selectbox(key="oh_hesap").select("ogretmen2").run()
    assert [b for b in at.button if b.key == "oh_askiya_al"][0].disabled
    [c for c in at.checkbox if c.key == "oh_askiya_onay"][0].check().run()
    [b for b in at.button if b.key == "oh_askiya_al"][0].click().run()
    assert db.hesap_askida("ogretmen2") and not db.hesap_askida("ogretmen1") and not db.yonetici_askida()
    [b for b in at.button if b.key == "oh_askiyi_kaldir"][0].click().run()
    assert not db.hesap_askida("ogretmen2")


def test_ana_yonetici_askisi_eski_anahtari_kullanir(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="kurucu"); at.run()
    at.selectbox(key="oh_hesap").select("okul_yonetici").run()
    [c for c in at.checkbox if c.key == "oh_askiya_onay"][0].check().run()
    [b for b in at.button if b.key == "oh_askiya_al"][0].click().run()
    assert db.yonetici_askida()


def test_kurucu_sayfasi_hesap_bazli_uyari(temiz_veritabani):
    _kayit()
    with db.baglanti() as c:
        no = c.execute("SELECT takip_no FROM bildirimler LIMIT 1").fetchone()[0]
        for _ in range(10):
            db._islem(c, no, "Durum değiştirildi", "a → b", "ogretmen2")
    at = _app("Öğretmen hesapları", rol="kurucu"); at.run()
    sat = {r["Hesap"]: r["Uyarı"] for _, r in at.dataframe[0].value.iterrows()}
    assert sat["ogretmen2"] >= 1 and sat["ogretmen1"] == 0
    assert any("kırmızı uyarı" in e.value for e in at.error)


def test_kurucu_sayfasi_gecersiz_hesap_uyarisi_gosterir(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="kurucu", hesap=_hesap({"ogretmen3": {"password_hash": "pbkdf2_sha256$...BURAYA"}})); at.run()
    assert not at.exception and any("ogretmen3" in w.value for w in at.warning)


def test_parola_ozeti_araci_uretir_ve_gizli_bilgiyi_kaydetmez(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="kurucu"); at.run()
    at.text_input(key="oh_p_ad").input("ogretmen3")
    [b for b in at.button if "Secrets satırlarını üret" in b.label][0].click(); at.run()
    assert not at.exception
    kod = " ".join(c.value for c in at.code)
    assert "[hesaplar.ogretmenler.ogretmen3]" in kod and "pbkdf2_sha256$" in kod
    # üretilen parola veritabanına/günlüğe yazılmaz
    with db.baglanti() as c:
        gunluk = " ".join(f"{r[0]} {r[1]}" for r in c.execute("SELECT islem, ayrinti FROM denetim_kaydi"))
    assert "Öğretmen parola özeti üretildi" in gunluk and "pbkdf2" not in gunluk
    uyari = " ".join(w.value for w in at.warning)
    sifre = uyari.split("`")[1]
    assert len(sifre) >= 10 and guvenlik.parola_dogru_mu(sifre, kod.split('"')[1])


def test_parola_ozeti_araci_gecersiz_ad_ve_kisa_parola(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="kurucu"); at.run()
    at.text_input(key="oh_p_ad").input("A B")
    [b for b in at.button if "Secrets satırlarını üret" in b.label][0].click(); at.run()
    assert any("3-64" in e.value for e in at.error)
    at.text_input(key="oh_p_ad").input("ogretmen4"); at.text_input(key="oh_p_parola").input("kisa")
    [b for b in at.button if "Secrets satırlarını üret" in b.label][0].click(); at.run()
    assert any("en az 10" in e.value for e in at.error)


def test_v325_en_cok_bes_ogretmen_hesabi():
    assert guvenlik.MAKS_OGRETMEN == 5
    tablo = {f"ogretmen{i}": {"password_hash": H_1} for i in range(1, 9)}
    h, hata = guvenlik.ogretmen_hesaplarini_yukle({"hesaplar": {"ogretmenler": tablo}})
    assert len(h) == 5 and set(h) == {f"ogretmen{i}" for i in range(1, 6)}
    assert len(hata) == 3 and all("en çok 5" in x for x in hata)
