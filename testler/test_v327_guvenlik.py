"""v3.27: günlük hak, hesap bazlı kilit, öğretmen 2FA, yalnız şifreli yedek, yeni metinler (SENTETİK veri)."""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

import pytest

import db
import guvenlik
import i18n
import kurucu_araclari as ka

pytest.importorskip("streamlit.testing.v1")
from testler.test_v319_ogretmen_hesaplari import H_1, H_2, H_K, H_Y, _app  # noqa: E402

RFC = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
JETON = "a" * 48
KW = dict(olay_turu="Dışlama", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
          aciklama="Sentetik deneme: arkadaşlarım beni oyuna almıyor.", demo=False)
P_1, P_2, P_Y, P_K = "Ogretmen1-Test-2026!", "Ogretmen2-Test-2026!", "Yonetici-Test-2026!", "Kurucu-Test-2026!"


# ---------------------------------------------------------------- günlük hak
def test_hak_ertesi_gun_yenilenir_ayni_gun_yenilenmez(temiz_veritabani, monkeypatch):
    for gun in ("2030-01-01", "2030-01-02", "2030-01-09"):
        monkeypatch.setattr(db, "_bugun", lambda g=gun: g)
        assert not db.anonim_kota_dolu_mu(JETON)
        db.anonim_bildirim_ekle(JETON, **KW)
        assert db.anonim_kota_dolu_mu(JETON)
        with pytest.raises(db.AnonimHata) as e:
            db.anonim_bildirim_ekle(JETON, **KW)
        assert e.value.kod == "kota"
    assert db.veri_sayilari()["bildirim"] == 3


def test_ertesi_gun_kayit_basarisizsa_hak_geri_verilir(temiz_veritabani, monkeypatch):
    monkeypatch.setattr(db, "_bugun", lambda: "2030-01-01")
    db.anonim_bildirim_ekle(JETON, **KW)
    monkeypatch.setattr(db, "_bugun", lambda: "2030-01-02")
    asil = db.bildirim_ekle

    def patla(**_):
        raise RuntimeError("sentetik hata")
    monkeypatch.setattr(db, "bildirim_ekle", patla)
    with pytest.raises(RuntimeError):
        db.anonim_bildirim_ekle(JETON, **KW)
    monkeypatch.setattr(db, "bildirim_ekle", asil)
    assert not db.anonim_kota_dolu_mu(JETON)
    db.anonim_bildirim_ekle(JETON, **KW)


def test_ertesi_gun_es_zamanli_gonderimde_tek_kayit(temiz_veritabani, monkeypatch):
    monkeypatch.setattr(db, "_bugun", lambda: "2030-01-01")
    db.anonim_bildirim_ekle(JETON, **KW)
    monkeypatch.setattr(db, "_bugun", lambda: "2030-01-02")
    sonuc = []

    def gonder():
        try:
            db.anonim_bildirim_ekle(JETON, **KW)
            sonuc.append("ok")
        except db.AnonimHata:
            sonuc.append("kota")
    isler = [threading.Thread(target=gonder) for _ in range(8)]
    [t.start() for t in isler]; [t.join() for t in isler]
    assert sorted(sonuc) == ["kota"] * 7 + ["ok"]


# ---------------------------------------------------------------- hesap bazlı kilit
def _hesap(t1=None, y=None):
    h = {"yonetici": {"username": "okul_yonetici", "password_hash": H_Y}, "kurucu": {"username": "kurucu_test", "password_hash": H_K},
         "ogretmenler": {"ogretmen1": {"password_hash": H_1}, "ogretmen2": {"password_hash": H_2}}}
    if t1:
        h["ogretmenler"]["ogretmen1"]["totp_secret"] = t1
    if y:
        h["yonetici"]["totp_secret"] = y
    return h


def _dene(ad, parola, sayfa="Yönetici girişi", jeton=None, kod=None, hesap=None):
    """Her çağrı yeni bir tarayıcı oturumudur (sayfa yenileme gibi)."""
    at = _app(sayfa, hesap=hesap or _hesap())
    if jeton:
        at.session_state["cihaz_jetonu_deger"] = jeton
    at.run()
    at.text_input[0].input(ad); at.text_input[1].input(parola)
    if kod is not None:
        at.text_input[2].input(kod)
    [b for b in at.button if "giriş yap" in b.label][0].click(); at.run()
    assert not at.exception
    return at


def _girdi(at):
    return at.session_state["yonetici_giris"] is True


def _saldir(ad, n, rol="yonetici"):
    for _ in range(n):
        db.giris_denemesi_kaydet(False, db.giris_hesap_anahtari(rol, ad))


def test_bir_hesaba_saldiri_digerlerini_kilitlemez(temiz_veritabani):
    for _ in range(10):
        assert not _girdi(_dene("ogretmen1", "yanlis"))          # her deneme yeni oturum: yenileme sayacı sıfırlamaz
    kilitli = _dene(" OGRETMEN1 ".lower(), P_1)
    assert not _girdi(kilitli) and any("15 dakika" in e.value for e in kilitli.error)
    assert _girdi(_dene("ogretmen2", P_2))
    assert _girdi(_dene("okul_yonetici", P_Y))
    assert _girdi(_dene("kurucu_test", P_K, sayfa="Kurucu girişi"))


def test_cok_sayida_bilinmeyen_ad_kimseyi_kilitlemez(temiz_veritabani):
    for i in range(60):
        _saldir(f"uydurma{i}", 1)
    assert _girdi(_dene("ogretmen1", P_1))


def test_olmayan_hesap_da_ayni_kilit_yanitini_verir(temiz_veritabani):
    _saldir("boyle_biri_yok", 10)
    assert any("15 dakika" in e.value for e in _dene("boyle_biri_yok", "x").error)


def test_hesabin_kendi_cihazi_saldiridan_etkilenmez(temiz_veritabani):
    ogretmen, saldirgan = "b" * 48, "c" * 48
    assert _girdi(_dene("ogretmen1", P_1, jeton=ogretmen))
    _saldir("ogretmen1", 10)
    assert not _girdi(_dene("ogretmen1", P_1, jeton=saldirgan))
    assert _girdi(_dene("ogretmen1", P_1, jeton=ogretmen))
    # güvenilen cihaz parolayı atlatmaz ve kendi sınırı vardır
    for _ in range(10):
        assert not _girdi(_dene("ogretmen1", "yanlis", jeton=ogretmen))
    assert not _girdi(_dene("ogretmen1", P_1, jeton=ogretmen))
    # bir hesabın cihazı başka hesap için güvenilir değildir
    _saldir("ogretmen2", 10)
    assert not _girdi(_dene("ogretmen2", P_2, jeton=ogretmen))


def test_kilit_suresi_dolunca_acilir(temiz_veritabani):
    _saldir("ogretmen1", 10)
    c = sqlite3.connect(db.DB_YOLU)
    c.execute("UPDATE giris_denemeleri SET zaman = ?", (db._onceki(16),)); c.commit(); c.close()
    assert _girdi(_dene("ogretmen1", P_1))


def test_kullanici_adi_ve_jeton_acik_yazilmaz(temiz_veritabani):
    _dene("Yanlislikla-Yazilan-Parola", "x", jeton=JETON)
    _dene("ogretmen1", P_1, jeton=JETON)
    ham = db.veritabani_yedegi_uret()
    assert b"Yanlislikla" not in ham and b"yanlislikla" not in ham and JETON.encode() not in ham
    assert db.giris_cihaz_anahtari(JETON) != db._jeton_ozeti(JETON)


def test_eski_veritabani_giris_sutunlarini_alir(temiz_veritabani):
    c = sqlite3.connect(db.DB_YOLU)
    c.executescript("DROP TABLE giris_denemeleri; DROP TABLE guvenilir_cihaz; CREATE TABLE giris_denemeleri "
                    "(id INTEGER PRIMARY KEY AUTOINCREMENT, zaman TEXT NOT NULL, basarili INTEGER NOT NULL);"
                    "INSERT INTO giris_denemeleri (zaman, basarili) VALUES ('2026-12-01 10:00:00', 0);")
    c.close()
    db.hazirla()
    assert len(db.giris_denemeleri_getir()) == 1 and _girdi(_dene("ogretmen1", P_1))


# ---------------------------------------------------------------- öğretmen 2FA
def test_ogretmen_2fa_yalniz_kendi_hesabinda_istenir(temiz_veritabani):
    h = _hesap(t1=RFC)
    assert not _girdi(_dene("ogretmen1", P_1, kod="", hesap=h))
    assert not _girdi(_dene("ogretmen1", P_1, kod="000000", hesap=h))
    kod = guvenlik.totp_kod(RFC)
    assert _girdi(_dene("ogretmen1", P_1, kod=kod, hesap=h))
    assert not _girdi(_dene("ogretmen1", P_1, kod=kod, hesap=h))      # aynı kod ikinci kez kullanılamaz
    assert _girdi(_dene("ogretmen2", P_2, kod="", hesap=h))
    assert _girdi(_dene("okul_yonetici", P_Y, kod="", hesap=h))


def test_kod_kullanimi_hesaplar_arasinda_karismaz(temiz_veritabani):
    h = _hesap(t1=RFC, y=RFC)
    kod = guvenlik.totp_kod(RFC)
    assert _girdi(_dene("okul_yonetici", P_Y, kod=kod, hesap=h))
    assert _girdi(_dene("ogretmen1", P_1, kod=kod, hesap=h))


def test_gecersiz_totp_yalniz_o_hesabi_kapatir(temiz_veritabani):
    h = _hesap(t1="BURAYA_ANAHTAR!")
    at = _dene("ogretmen1", P_1, hesap=h)
    assert not _girdi(at) and any("doğrulama anahtarı geçersiz" in e.value for e in at.error)
    assert _girdi(_dene("ogretmen2", P_2, hesap=h))
    h = _hesap(y="BURAYA_ANAHTAR!")
    assert not _girdi(_dene("okul_yonetici", P_Y, hesap=h))
    assert _girdi(_dene("ogretmen2", P_2, hesap=h))
    yanlis = _dene("okul_yonetici", "yanlis", hesap=h)                 # parola yanlışken anahtar durumu söylenmez
    assert not any("doğrulama anahtarı" in e.value for e in yanlis.error)


def test_ogretmen_icin_kurulum_dogru_bolumu_gosterir(temiz_veritabani):
    at = _app("Güvenlik merkezi", rol="kurucu", hesap=_hesap()); at.run()
    at.radio(key="totp_rol").set_value("ogretmen2").run()
    at.button(key="totp_baslat_ogretmen_ogretmen2").click().run()
    anahtar = at.session_state["_totp_kurulum_ogretmen_ogretmen2"]
    at.text_input(key="totp_kurulum_kodu_ogretmen_ogretmen2").input(guvenlik.totp_kod(anahtar))
    [b for b in at.button if b.label == "Doğrula"][0].click().run()
    assert not at.exception
    kod = " ".join(c.value for c in at.code)
    assert "[hesaplar.ogretmenler.ogretmen2]" in kod and f'totp_secret = "{anahtar}"' in kod
    assert anahtar not in " ".join(str(r) for r in db.denetim_getir(50))


# ---------------------------------------------------------------- yedek ve metinler
def test_sifresiz_yedek_indirilemez():
    kaynak = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    assert "SQLite yedeğini indir" not in kaynak and "x-sqlite3" not in kaynak
    assert not (Path(__file__).resolve().parents[1] / "deneme_verisi.py").exists()


def test_kontrol_listesi_yalniz_kurucuda(temiz_veritabani):
    at = _app("Güvenli kullanım"); at.run()
    metin = " ".join(m.value for m in at.markdown)
    assert not at.exception and "7/24 izlenmez" in metin and "ABD'deki bir sunucuda" in metin
    assert "SSO" not in metin and "Veri sorumlusunun adı" not in metin and "Gerçek bir okul" not in metin
    k = _app("Güvenlik merkezi", rol="kurucu"); k.run()
    assert ka.VERI_SORUMLUSU_MADDESI in " ".join(m.value for m in k.markdown)
    k = _app("Güvenlik merkezi", rol="kurucu"); k.secrets["kvkk"] = {"veri_sorumlusu": "Sentetik Kurum"}; k.run()
    assert ka.VERI_SORUMLUSU_MADDESI not in " ".join(m.value for m in k.markdown)


def _sinirlar():
    import ast
    agac = ast.parse((Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8"))
    return next(ast.literal_eval(n.value) for n in agac.body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SINIRLAR")


@pytest.mark.parametrize("dil", [d for d in i18n.LANGUAGES if d != "Türkçe"])
def test_yeni_metinler_ekranda_cevrilir(temiz_veritabani, dil):
    at = _app("Güvenli kullanım"); at.session_state["dil"] = dil; at.run()
    ekran = "\n".join(m.value for m in at.markdown)
    for tr in _sinirlar():
        assert tr not in ekran and i18n.translate(tr, dil) in ekran
    k = _app("Güvenlik merkezi", rol="kurucu"); k.session_state["dil"] = dil; k.run()
    ekran = "\n".join(m.value for m in k.markdown)
    for tr in ka.CANLI_KULLANIM_MADDELERI:
        assert tr not in ekran and i18n.translate(tr, dil) in ekran
    i18n.set_language("Türkçe")
