"""v3.16: günlük mührü, şifreli yedek, aktif oturumlar, yönetici 2FA, hesap bazlı kilit (SENTETİK veri)."""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path

import pytest

import db
import guvenlik
import sifreli_yedek as sy

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
RFC = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
H_Y = guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)
H_K = guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)


@pytest.fixture(autouse=True)
def _anahtar_sifirla():
    db.muhur_anahtari_ayarla("")
    yield
    db.muhur_anahtari_ayarla("")


def _hesap(k_totp=None, y_totp=None):
    k = {"username": "kurucu_test", "password_hash": H_K}
    y = {"username": "okul_yonetici", "password_hash": H_Y}
    if k_totp:
        k["totp_secret"] = k_totp
    if y_totp:
        y["totp_secret"] = y_totp
    return {"yonetici": y, "kurucu": k}


def _app(sayfa, rol="", hesap=None, oturum_id=""):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = hesap or _hesap()
    at.session_state["ana_menu"] = sayfa
    at.session_state["dil"] = "Türkçe"
    if rol:
        at.session_state["yonetici_giris"] = True
        at.session_state["yonetici_rol"] = rol
        at.session_state["yonetici_adi"] = {"kurucu": "kurucu_test", "yonetici": "okul_yonetici"}[rol]
        at.session_state["son_etkinlik"] = time.time()
        at.session_state["giris_zamani"] = time.time()
        if oturum_id:
            at.session_state["oturum_id"] = oturum_id
    return at


def _sql(sorgu, *arg):
    c = sqlite3.connect(db.DB_YOLU)
    try:
        c.execute(sorgu, arg)
        c.commit()
    finally:
        c.close()


# ------------------------------------------------------------------ günlük mührü
def test_muhur_zinciri_saglam(temiz_veritabani):
    assert db.gunluk_butunlugu()["durum"] == "bos"
    for i in range(5):
        db.denetim_ekle("kurucu_test", f"islem {i}", "ayrinti")
    b = db.gunluk_butunlugu()
    assert b["durum"] == "saglam" and b["muhurlu"] >= 5


def test_muhur_degisiklik_silme_ekleme_yakalanir(temiz_veritabani):
    for i in range(6):
        db.denetim_ekle("a", f"islem {i}")
    ids = [r[0] for r in sqlite3.connect(db.DB_YOLU).execute("SELECT id FROM denetim_kaydi ORDER BY id")]
    ortadaki = ids[len(ids) // 2]
    # 1) içerik değiştirme
    _sql("UPDATE denetim_kaydi SET islem = 'degistirildi' WHERE id = ?", ortadaki)
    b = db.gunluk_butunlugu()
    assert b["durum"] == "bozuk" and b["bozuk_id"] == ortadaki
    _sql("UPDATE denetim_kaydi SET islem = ? WHERE id = ?", f"islem {ids.index(ortadaki)}", ortadaki)
    assert db.gunluk_butunlugu()["durum"] == "saglam"
    # 2) ortadan satır silme
    _sql("DELETE FROM denetim_kaydi WHERE id = ?", ortadaki)
    assert db.gunluk_butunlugu()["durum"] == "bozuk"


def test_muhur_son_kayitlar_silinirse_yakalanir(temiz_veritabani):
    for i in range(4):
        db.denetim_ekle("a", f"islem {i}")
    son = sqlite3.connect(db.DB_YOLU).execute("SELECT MAX(id) FROM denetim_kaydi").fetchone()[0]
    _sql("DELETE FROM denetim_kaydi WHERE id = ?", son)
    b = db.gunluk_butunlugu()
    assert b["durum"] == "bozuk" and "silinmiş" in b["ayrinti"]


def test_muhursuz_satir_araya_eklenirse_yakalanir(temiz_veritabani):
    db.denetim_ekle("a", "bir"); db.denetim_ekle("a", "iki")
    _sql("INSERT INTO denetim_kaydi (zaman, aktor, islem, ayrinti, muhur) VALUES ('2026-01-01 00:00:00','x','sahte','','')")
    assert db.gunluk_butunlugu()["durum"] == "bozuk"


def test_eski_muhursuz_kayitlar_bozuk_sayilmaz(temiz_veritabani):
    _sql("INSERT INTO denetim_kaydi (zaman, aktor, islem, ayrinti) VALUES ('2025-01-01 00:00:00','eski','eski islem','')")
    db.denetim_ekle("yeni", "yeni islem")
    b = db.gunluk_butunlugu()
    assert b["durum"] == "saglam" and b["eski"] == 1 and b["muhurlu"] == 1


def test_muhur_anahtari_degisince_alarm_degil_uyari(temiz_veritabani):
    db.muhur_anahtari_ayarla("gizli-anahtar-1")
    db.denetim_ekle("a", "bir"); db.denetim_ekle("a", "iki")
    assert db.gunluk_butunlugu()["durum"] == "saglam"
    db.muhur_anahtari_ayarla("baska-anahtar")
    assert db.gunluk_butunlugu()["durum"] == "anahtar_degisti"
    db.muhur_anahtari_ayarla("gizli-anahtar-1")
    assert db.gunluk_butunlugu()["durum"] == "saglam"


def test_muhur_paralel_yazimda_zincir_bozulmaz(temiz_veritabani):
    import threading
    def yaz(n):
        for i in range(15):
            db.denetim_ekle(f"t{n}", f"islem {i}")
    ts = [threading.Thread(target=yaz, args=(n,)) for n in range(4)]
    [t.start() for t in ts]; [t.join() for t in ts]
    b = db.gunluk_butunlugu()
    assert b["durum"] == "saglam" and b["muhurlu"] == 60


def test_gunluk_sayfasi_gostergesi(temiz_veritabani):
    db.denetim_ekle("a", "bir")
    at = _app("Yönetim günlüğü", "kurucu"); at.run()
    assert not at.exception and any("sağlam" in s.value for s in at.success)
    _sql("UPDATE denetim_kaydi SET islem = 'oynandi' WHERE id = (SELECT MIN(id) FROM denetim_kaydi WHERE muhur != '')")
    at = _app("Yönetim günlüğü", "kurucu"); at.run()
    assert any("BOZULMUŞ" in e.value for e in at.error)


# ------------------------------------------------------------------ şifreli yedek
def test_sifreli_yedek_gidis_donus_ve_hatalar():
    veri = b"SQLite format 3\x00" + bytes(range(256)) * 10
    blob = sy.sifrele(veri, "uzun-bir-parola-1", yineleme=2000)
    assert veri not in blob and sy.sifreli_mi(blob)
    assert sy.coz(blob, "uzun-bir-parola-1") == veri
    with pytest.raises(sy.YedekHatasi):
        sy.coz(blob, "yanlis-parola-12")
    bozuk = bytearray(blob); bozuk[-5] ^= 1
    with pytest.raises(sy.YedekHatasi):
        sy.coz(bytes(bozuk), "uzun-bir-parola-1")
    with pytest.raises(sy.YedekHatasi):
        sy.sifrele(veri, "kisa")
    with pytest.raises(sy.YedekHatasi):
        sy.coz(b"bu bir yedek degil", "uzun-bir-parola-1")
    assert sy.sifrele(veri, "uzun-bir-parola-1", yineleme=2000) != blob      # her seferinde yeni tuz


def test_sifreli_yedek_sayfasi_ve_geri_yukleme(temiz_veritabani, monkeypatch):
    monkeypatch.setattr(sy, "YINELEME", 2000)
    at = _app("Yedekleme ve geri yükleme", "kurucu"); at.run()
    assert not at.exception
    at.text_input(key="sy_parola1").input("kisa"); at.text_input(key="sy_parola2").input("kisa")
    [b for b in at.button if b.label == "Şifreli yedek oluştur"][0].click(); at.run()
    assert any("en az 10" in e.value for e in at.error)
    at.text_input(key="sy_parola1").input("uzun-parola-2026"); at.text_input(key="sy_parola2").input("uzun-parola-2026")
    [b for b in at.button if b.label == "Şifreli yedek oluştur"][0].click(); at.run()
    assert not at.exception
    blob = at.session_state["sifreli_yedek_hazir"]["veri"]
    assert sy.sifreli_mi(blob) and sy.coz(blob, "uzun-parola-2026").startswith(b"SQLite format 3")
    assert "uzun-parola-2026" not in " ".join(str(r) for r in db.denetim_getir(50))      # parola günlüğe yazılmaz


# ------------------------------------------------------------------ oturumlar
def test_oturum_kaydi_ve_kapatma(temiz_veritabani):
    db.oturum_ac("abc123", "yonetici", "okul_yonetici")
    assert [o["id"] for o in db.aktif_oturumlar(1800)] == ["abc123"]
    assert db.oturum_dokun("abc123") is True and db.oturum_dokun("yok-boyle") is True
    db.oturum_kapat("abc123", "kurucu_test")
    assert db.oturum_dokun("abc123") is False and db.aktif_oturumlar(1800) == []


def test_aktif_oturum_listesi_zaman_asimi(temiz_veritabani):
    db.oturum_ac("eski", "yonetici", "okul_yonetici")
    _sql("UPDATE oturum_kaydi SET son_etkinlik = '2000-01-01 00:00:00' WHERE id = 'eski'")
    assert db.aktif_oturumlar(1800) == []


def test_giris_oturum_kaydi_olusturur(temiz_veritabani):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = _hesap()
    at.session_state["ana_menu"] = "Yönetici girişi"; at.session_state["dil"] = "Türkçe"
    at.run()
    at.text_input[0].input("okul_yonetici"); at.text_input[1].input("Yonetici-Test-2026!")
    at.button[0].click(); at.run()
    assert not at.exception and at.session_state["yonetici_giris"] is True
    assert at.session_state["oturum_id"] and [o["kullanici"] for o in db.aktif_oturumlar(1800)] == ["okul_yonetici"]


def test_kurucu_oturumu_kapatinca_yonetici_cikis_yapar(temiz_veritabani):
    db.oturum_ac("yon1", "yonetici", "okul_yonetici")
    at = _app("Bildirim inceleme", "yonetici", oturum_id="yon1"); at.run()
    assert not at.exception and at.session_state["yonetici_giris"] is True
    db.oturum_kapat("yon1", "kurucu_test")
    at.run()
    assert not at.session_state["yonetici_giris"]
    assert any("Kurucu tarafından kapatıldı" in " ".join(str(r) for r in db.denetim_getir(20)) for _ in [0])


def test_kurucu_panelinde_oturum_listesi_ve_kapat_dugmesi(temiz_veritabani):
    db.oturum_ac("kur1", "kurucu", "kurucu_test"); db.oturum_ac("yon2", "yonetici", "okul_yonetici")
    at = _app("Kurucu kontrol paneli", "kurucu", oturum_id="kur1"); at.run()
    assert not at.exception
    anahtarlar = [b.key for b in at.button]
    assert "oturum_kapat_yon2" in anahtarlar and "oturum_kapat_kur1" not in anahtarlar   # kendi oturumunu kapatamaz
    [b for b in at.button if b.key == "oturum_kapat_yon2"][0].click(); at.run()
    assert db.oturum_dokun("yon2") is False and db.oturum_dokun("kur1") is True


# ------------------------------------------------------------------ yönetici 2FA ve hesap bazlı kilit
def _gonder(at, kullanici, parola, kod=None):
    at.run()
    at.text_input[0].input(kullanici); at.text_input[1].input(parola)
    if kod is not None:
        at.text_input[2].input(kod)
    at.button[0].click(); at.run()
    assert not at.exception
    return at


def test_yonetici_girisi_2fa_ister(temiz_veritabani):
    def yeni():
        a = AppTest.from_file(APP, default_timeout=60)
        a.secrets["hesaplar"] = _hesap(y_totp=RFC)
        a.session_state["ana_menu"] = "Yönetici girişi"; a.session_state["dil"] = "Türkçe"
        return a
    at = _gonder(yeni(), "okul_yonetici", "Yonetici-Test-2026!", "000002")
    assert not at.session_state["yonetici_giris"]
    at = _gonder(yeni(), "okul_yonetici", "Yonetici-Test-2026!", guvenlik.totp_kod(RFC))
    assert at.session_state["yonetici_giris"] is True and at.session_state["yonetici_rol"] == "yonetici"


def test_gecersiz_kurucu_totp_yalniz_kurucuyu_kapatir(temiz_veritabani):
    hesap = _hesap(k_totp="KURULUMDAN_SONRA_SITENIN_VERDIGI_ANAHTAR!")
    k = AppTest.from_file(APP, default_timeout=60); k.secrets["hesaplar"] = hesap
    k.session_state["ana_menu"] = "Kurucu girişi"; k.session_state["dil"] = "Türkçe"; k.run()
    assert not k.exception and any("geçersiz" in e.value for e in k.error) and len(k.text_input) == 0
    y = AppTest.from_file(APP, default_timeout=60); y.secrets["hesaplar"] = hesap
    y.session_state["ana_menu"] = "Yönetici girişi"; y.session_state["dil"] = "Türkçe"
    y = _gonder(y, "okul_yonetici", "Yonetici-Test-2026!")
    assert y.session_state["yonetici_giris"] is True               # yönetici etkilenmez


def test_guvenlik_merkezi_yonetici_2fa_kurulumu(temiz_veritabani):
    at = _app("Güvenlik merkezi", "kurucu"); at.run()
    assert not at.exception
    at.radio(key="totp_rol").set_value("Yönetici"); at.run()
    [b for b in at.button if b.key == "totp_baslat_yonetici"][0].click(); at.run()
    anahtar = at.session_state["_totp_kurulum_yonetici"]
    assert guvenlik.totp_anahtar_gecerli_mi(anahtar) and "_totp_kurulum" not in at.session_state
    at.text_input(key="totp_kurulum_kodu_yonetici").input(guvenlik.totp_kod(anahtar))
    [b for b in at.button if b.label == "Doğrula"][0].click(); at.run()
    assert any("[hesaplar.yonetici]" in c.value and anahtar in c.value for c in at.code)


def test_kontrol_listesi_yeni_maddeler():
    import kurucu_araclari as ka
    o = dict(hesap_hatasi="", ayni_kullanici=False, demo_modu=False, ai_acik=True, ai_zorla_kapali=False,
             son_yedek_gun=1, basarisiz_24s=0, bildirim_alimi_acik=True, db_boyut_mb=0.1)
    liste = ka.kontrol_listesi(**o, kurucu_2fa="hata", yonetici_2fa=False, gunluk="bozuk")
    d = {x["baslik"]: x["durum"] for x in liste}
    assert d["Kurucu iki adımlı doğrulama"] == "hata" and d["Yönetici iki adımlı doğrulama"] == "oneri" and d["Günlük mührü"] == "hata"
    assert not any("mührü" in x["baslik"] for x in ka.kontrol_listesi(**o))


def test_sifreli_yedekten_geri_yukleme_veriyi_korur(temiz_veritabani):
    db.denetim_ekle("a", "geri yuklenecek kayit")
    blob = sy.sifrele(db.veritabani_yedegi_uret(), "uzun-parola-2026", yineleme=2000)
    db.denetim_ekle("a", "yedekten sonra eklenen")
    db.veritabani_yedegini_yukle(sy.coz(blob, "uzun-parola-2026"))
    islemler = [r["islem"] for r in db.denetim_getir(50)]
    assert "geri yuklenecek kayit" in islemler and "yedekten sonra eklenen" not in islemler
    assert db.gunluk_butunlugu()["durum"] == "saglam"             # mühür yedekle birlikte tutarlı


def test_eski_sema_yedegi_muhur_sutunsuz_acilir(temiz_veritabani, tmp_path):
    ham = db.veritabani_yedegi_uret()
    p = tmp_path / "eski.db"; p.write_bytes(ham)
    c = sqlite3.connect(p)
    c.executescript("CREATE TABLE d2 AS SELECT id, zaman, aktor, islem, ayrinti FROM denetim_kaydi; DROP TABLE denetim_kaydi; "
                    "ALTER TABLE d2 RENAME TO denetim_kaydi; DROP TABLE oturum_kaydi; PRAGMA user_version = 5;")
    c.commit(); c.close()
    db.veritabani_yedegini_yukle(p.read_bytes())
    db.denetim_ekle("a", "yeni")
    assert db.gunluk_butunlugu()["durum"] == "saglam" and db.aktif_oturumlar(1800) == []


def test_yalniz_hazirla_ile_acilan_veritabaninda_gunluk_yazilir(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_YOLU", tmp_path / "yalniz_hazirla.db")
    db.hazirla()                      # anonim_hazirla() çağrılmadan
    db.denetim_ekle("a", "ilk kayit")
    assert db.gunluk_butunlugu()["durum"] == "saglam"
