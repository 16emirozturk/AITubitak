"""v3.15 Kurucu iki adımlı doğrulama (TOTP). Yalnızca SENTETİK veri ve sahte anahtar."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

import db
import guvenlik

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
RFC = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"      # RFC 6238 test anahtarı ("12345678901234567890")
H_Y = guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)
H_K = guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)


def _hesap(totp=None):
    k = {"username": "kurucu_test", "password_hash": H_K}
    if totp:
        k["totp_secret"] = totp
    return {"yonetici": {"username": "okul_yonetici", "password_hash": H_Y}, "kurucu": k}


def _giris_app(totp=None):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = _hesap(totp)
    at.session_state["ana_menu"] = "Kurucu girişi"
    at.session_state["dil"] = "Türkçe"
    return at


def _gonder(at, parola="Kurucu-Test-2026!", kod=None):
    at.run()
    assert not at.exception
    at.text_input[0].input("kurucu_test")
    at.text_input[1].input(parola)
    if kod is not None:
        at.text_input[2].input(kod)
    at.button[0].click()
    at.run()
    assert not at.exception
    return at


def test_rfc6238_test_vektoru():
    assert guvenlik.totp_kod(RFC, 59) == "287082"            # RFC 6238, T=59 (6 haneli kesilmiş)
    assert guvenlik.totp_kod(RFC, 1111111109) == "081804"
    assert guvenlik.totp_kod(RFC, 20000000000) == "353130"


def test_dogrulama_penceresi_ve_hatali_giris():
    t = 1_700_000_000
    k = guvenlik.totp_kod(RFC, t)
    assert guvenlik.totp_dogrula(RFC, k, t) is not None
    assert guvenlik.totp_dogrula(RFC, k, t + 30) is not None      # bir adım sapma kabul
    assert guvenlik.totp_dogrula(RFC, k, t + 120) is None         # eski kod reddedilir
    for kotu in ("", "12345", "abcdef", "1234567", None, "000000" if k != "000000" else "111111"):
        assert guvenlik.totp_dogrula(RFC, kotu, t) is None
    assert guvenlik.totp_dogrula("bozuk!", k, t) is None


def test_anahtar_uretimi_ve_uri():
    a, b = guvenlik.totp_anahtar_uret(), guvenlik.totp_anahtar_uret()
    assert a != b and guvenlik.totp_anahtar_gecerli_mi(a) and len(a) == 32
    u = guvenlik.totp_uri(a, "kurucu test")
    assert u.startswith("otpauth://totp/GuvenliOkul%3Akurucu%20test?secret=" + a) and "digits=6" in u and "period=30" in u
    assert not guvenlik.totp_anahtar_gecerli_mi("kisa") and not guvenlik.totp_anahtar_gecerli_mi("1" * 20)


def test_hesap_yukleme_totp_gecersizse_hata():
    sonuc, hata = guvenlik.rol_hesaplarini_yukle({"hesaplar": _hesap("bozuk!!")})
    assert not hata and "totp_secret" not in sonuc["kurucu"]           # v3.16: yalnızca bu hesap kapanır
    assert "totp_secret geçersiz" in sonuc["kurucu"]["totp_hatasi"] and "totp_hatasi" not in sonuc["yonetici"]
    sonuc, hata = guvenlik.rol_hesaplarini_yukle({"hesaplar": _hesap(RFC.lower())})
    assert not hata and sonuc["kurucu"]["totp_secret"] == RFC
    sonuc, hata = guvenlik.rol_hesaplarini_yukle({"hesaplar": _hesap()})
    assert not hata and "totp_secret" not in sonuc["kurucu"]


def test_totp_yoksa_giris_eskisi_gibi(temiz_veritabani):
    at = _gonder(_giris_app(), kod=None)
    assert at.session_state["yonetici_giris"] is True and at.session_state["yonetici_rol"] == "kurucu"


def test_totp_varsa_dogru_kodla_girer(temiz_veritabani):
    at = _giris_app(RFC)
    at.run()
    assert len(at.text_input) == 3                               # kod alanı görünür
    _gonder(at, kod=guvenlik.totp_kod(RFC))
    assert at.session_state["yonetici_giris"] is True and at.session_state["yonetici_rol"] == "kurucu"


@pytest.mark.parametrize("kod", ["", "000000", "12ab56"])
def test_totp_varsa_yanlis_veya_bos_kod_girmez(temiz_veritabani, kod):
    at = _gonder(_giris_app(RFC), kod=kod if kod else "")
    assert not at.session_state["yonetici_giris"]
    assert any("doğrulama kodu" in e.value for e in at.error)


def test_totp_varsa_dogru_parola_kodsuz_girmez(temiz_veritabani):
    at = _gonder(_giris_app(RFC), kod="000001")
    assert not at.session_state["yonetici_giris"]
    assert db.basarisiz_giris_sayisi(15) >= 1                    # başarısız deneme sayılır


def test_totp_ayni_kod_tekrar_kullanilamaz(temiz_veritabani):
    kod = guvenlik.totp_kod(RFC)
    at = _gonder(_giris_app(RFC), kod=kod)
    assert at.session_state["yonetici_giris"] is True
    at2 = _gonder(_giris_app(RFC), kod=kod)                      # aynı kod, yeni oturum
    assert not at2.session_state["yonetici_giris"]


def test_totp_yanlis_parola_dogru_kod_girmez(temiz_veritabani):
    at = _gonder(_giris_app(RFC), parola="Yanlis-Parola-1", kod=guvenlik.totp_kod(RFC))
    assert not at.session_state["yonetici_giris"]


def test_yonetici_giris_formu_kod_istemez(temiz_veritabani):
    at = _giris_app(RFC)
    at.session_state["ana_menu"] = "Yönetici girişi"
    at.run()
    assert not at.exception and len(at.text_input) == 2


def _guvenlik_app(totp=None):
    at = _giris_app(totp)
    at.session_state["ana_menu"] = "Güvenlik merkezi"
    at.session_state["yonetici_giris"] = True
    at.session_state["yonetici_rol"] = "kurucu"
    at.session_state["yonetici_adi"] = "kurucu_test"
    at.session_state["son_etkinlik"] = time.time()
    return at


def test_kurulum_ekrani_anahtar_uretir_ve_dogrular(temiz_veritabani):
    at = _guvenlik_app()
    at.run()
    assert not at.exception
    [b for b in at.button if b.key == "totp_baslat"][0].click()
    at.run()
    anahtar = at.session_state["_totp_kurulum"]
    assert guvenlik.totp_anahtar_gecerli_mi(anahtar)
    assert any(c.value == anahtar for c in at.code)              # elle giriş için gösterilir
    assert not any("totp_secret" in c.value for c in at.code)    # doğrulamadan önce Secrets satırı yok
    at.text_input(key="totp_kurulum_kodu").input("000000")
    [b for b in at.button if b.label == "Doğrula"][0].click()
    at.run()
    assert any("yanlış" in e.value for e in at.error)
    at.text_input(key="totp_kurulum_kodu").input(guvenlik.totp_kod(anahtar))
    [b for b in at.button if b.label == "Doğrula"][0].click()
    at.run()
    assert not at.exception
    assert any(f'totp_secret = "{anahtar}"' in c.value for c in at.code)
    gunluk = " ".join(str(r) for r in db.denetim_getir(100))
    assert "kurulumu doğrulandı" in gunluk and anahtar not in gunluk   # olay yazılır, anahtar yazılmaz


def test_kurulu_ekran_durumu_ve_kod_deneme(temiz_veritabani):
    at = _guvenlik_app(RFC)
    at.run()
    assert not at.exception
    assert any("Açık." in s.value for s in at.success)
    at.text_input(key="totp_deneme_alani").input(guvenlik.totp_kod(RFC))
    [b for b in at.button if b.label == "Kodu kontrol et"][0].click()
    at.run()
    assert any("Kod doğru" in s.value for s in at.success)
    assert at.session_state["yonetici_rol"] == "kurucu"           # deneme formu oturumu değiştirmez


def test_kontrol_listesi_2fa_maddesi():
    import kurucu_araclari as ka
    ortak = dict(hesap_hatasi="", ayni_kullanici=False, demo_modu=False, ai_acik=True, ai_zorla_kapali=False,
                 son_yedek_gun=1, basarisiz_24s=0, bildirim_alimi_acik=True, db_boyut_mb=0.1)
    assert not any("iki adımlı" in x["baslik"] for x in ka.kontrol_listesi(**ortak))
    kapali = [x for x in ka.kontrol_listesi(**ortak, kurucu_2fa=False) if "iki adımlı" in x["baslik"]]
    acik = [x for x in ka.kontrol_listesi(**ortak, kurucu_2fa=True) if "iki adımlı" in x["baslik"]]
    assert kapali[0]["durum"] == "uyari" and acik[0]["durum"] == "ok"


def test_ingilizce_giris_kod_alani_ceviri(temiz_veritabani):
    at = _giris_app(RFC)
    at.session_state["dil"] = "English"
    at.run()
    assert not at.exception
