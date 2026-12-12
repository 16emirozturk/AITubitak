"""v3.3: risk puanı, otomatik özet, karantina sekmesi (yalnızca SENTETİK veri)."""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path

import pytest

import db
import risk_analizi as risk
import guvenlik

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
Y_PAROLA = "Yonetici-Test-2026!"
HESAPLAR = {
    "yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle(Y_PAROLA, 100_000)},
    "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)},
}


def _ekle(aciklama, **kw):
    temel = dict(olay_turu="Diğer", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="İlk kez",
                 aciklama=aciklama, anonim=True, devam_durumu="Hayır", acil_destek="Hayır")
    temel.update(kw)
    return db.bildirim_ekle(**temel)


def _k(no):
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == no)


def test_kritik_metin_yuksek_puan():
    r = risk.analiz_et("Okul çıkışında seni döverim dedi.", olay_turu="Tehdit")
    assert 1 <= r.puan <= 10 and r.puan >= 7 and not r.spam
    assert risk.analiz_et("Artık yaşamak istemiyorum.").puan >= 9


def test_puan_siniri():
    for m in ["a", "bıçak silah öldürürüm intihar tehdit acil", "Bugün hava güzel ve ders iyiydi."]:
        r = risk.analiz_et(m, olay_turu="Tehdit", tekrar_durumu="Sık sık / sürekli oluyor",
                           devam_durumu="Evet", acil_destek="Evet")
        assert 1 <= r.puan <= 10


def test_ozet_ilk_cumle():
    r = risk.analiz_et("Sınıfta bana sürekli alay ediyorlar. Çok üzgünüm. Yardım istiyorum.")
    assert r.ozet and "alay" in r.ozet.lower() and len(r.ozet) <= 190


@pytest.mark.parametrize("m", ["asdfgh", "test", "????", "aaaaaa", "123456", "deneme"])
def test_anlamsiz_metin_spam(m):
    assert risk.analiz_et(m).spam


@pytest.mark.parametrize("kw", [dict(olay_turu="Tehdit"), dict(devam_durumu="Evet"), dict(acil_destek="Evet"),
                                dict(tekrar_durumu="Sık sık / sürekli oluyor")])
def test_form_cevaplari_anlamsiz_metni_korumaz(kw):
    """v3.5: kötü niyetli kullanıcı formu rastgele işaretleyebilir; anlamsız metin yine spamdır."""
    assert risk.analiz_et("asdf", **kw).spam


def test_acil_isaretli_karantina_uyarisi(temiz_veritabani):
    a = _ekle("asdfgh", acil_destek="Evet", olay_turu="Tehdit")["takip_no"]
    _ekle("asdfgh")
    uyari = risk.acil_isaretli_karantina(db.kayitlari_getir())
    assert [k["takip_no"] for k in uyari] == [a]


@pytest.mark.parametrize("m", ["Bana tehdit ediyorlar", "yardım", "zorbalık var acil", "intihar"])
def test_risk_kelimesi_spam_olmaz(m):
    assert not risk.analiz_et(m).spam


def test_kalici_ve_sekme_ayirma(temiz_veritabani):
    a = _ekle("Okul çıkışında seni döverim dedi, her gün tehdit ediyor.", olay_turu="Tehdit")["takip_no"]
    b = _ekle("Sınıfta arkadaşlarım beni dışlıyor, biraz üzgünüm.")["takip_no"]
    c = _ekle("asdfgh")["takip_no"]
    assert _k(a)["risk_puani"] >= 7 and _k(a)["ai_ozet"]
    assert _k(c)["spam_durumu"] == "karantina"
    acil, genel, kar = risk.sekme_ayir(db.kayitlari_getir())
    nolar = lambda l: {k["takip_no"] for k in l}  # noqa: E731
    assert a in nolar(acil) and b in nolar(genel) and c in nolar(kar)
    assert len(acil) + len(genel) + len(kar) == 3
    assert nolar(acil).isdisjoint(nolar(genel)) and nolar(kar).isdisjoint(nolar(genel))


def test_karantina_silmez_ve_geri_alinir(temiz_veritabani):
    c = _ekle("asdfgh")["takip_no"]
    assert db.spam_durumu_degistir(c, "serbest", "okul_yonetici", "Gerçek bildirim")
    assert _k(c)["spam_durumu"] == "serbest"
    assert not risk.karantinada_mi(_k(c))
    assert db.spam_durumu_degistir(c, "karantina", "okul_yonetici")
    assert len(db.kayitlari_getir()) == 1
    islemler = [g["islem"] for g in db.gecmisi_getir(c)]
    assert any("Karantina" in i for i in islemler)


def test_istatistik_filtrelenen(temiz_veritabani):
    _ekle("asdfgh")
    _ekle("????")
    _ekle("Okul çıkışında seni döverim dedi.", olay_turu="Tehdit")
    o = db.istatistik_ozeti()
    assert o["filtrelenen"] == 2
    assert sum(o["risk_dagilimi"].values()) == 1  # karantina dağılıma girmez
    assert o["yuksek_risk_acik"] >= 1


def test_eski_kayit_icin_anlik_hesap():
    k = {"aciklama": "Seni döverim", "olay_turu": "Tehdit", "risk_puani": 0, "spam_durumu": ""}
    assert risk.kayit_risk(k) >= 7


def test_eski_sema_gocu(tmp_path, monkeypatch):
    yol = tmp_path / "eski.db"
    c = sqlite3.connect(yol)
    c.execute("CREATE TABLE bildirimler (id INTEGER PRIMARY KEY AUTOINCREMENT, takip_no TEXT UNIQUE, olay_turu TEXT, aciklama TEXT, durum TEXT, "
              "olusturma_zamani TEXT, anonim INTEGER)")
    c.execute("INSERT INTO bildirimler (takip_no,olay_turu,aciklama,durum,olusturma_zamani,anonim) VALUES ('GO-TEST','Tehdit','Sentetik kayıt','Yeni','2026-01-01 10:00:00',1)")
    c.commit(); c.close()
    monkeypatch.setattr(db, "DB_YOLU", yol)
    db.hazirla(); db.anonim_hazirla()
    k = _k("GO-TEST")
    assert k["risk_puani"] == 0 and k["spam_durumu"] in ("", None)
    assert risk.kayit_risk(k) >= 1


def _app_yonetici(dil="Türkçe"):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = HESAPLAR
    at.secrets["uygulama"] = {"demo_modu": "true"}
    for a, b in {"ana_menu": "Bildirim inceleme", "dil": dil, "yonetici_giris": True, "yonetici_rol": "yonetici",
                 "yonetici_adi": "okul_yonetici", "son_etkinlik": time.time()}.items():
        at.session_state[a] = b
    return at


@pytest.mark.parametrize("dil", ["Türkçe", "English", "العربية"])
def test_panel_uc_sekme(temiz_veritabani, dil):
    _ekle("Okul çıkışında seni döverim dedi.", olay_turu="Tehdit")
    _ekle("Sınıfta beni dışlıyorlar.")
    _ekle("asdfgh")
    at = _app_yonetici(dil).run()
    assert not at.exception
    etiketler = [t.label for t in at.tabs]
    assert len(etiketler) >= 5
    assert "(1)" in etiketler[0] and "(1)" in etiketler[1] and "(1)" in etiketler[2]


def test_karantina_dugmesi_ve_serbest_birakma(temiz_veritabani):
    c = _ekle("asdfgh")["takip_no"]
    at = _app_yonetici().run()
    assert not at.exception
    # karantina sekmesinde kayıt seçilip "Genel bildirimlere taşı" ile serbest bırakılır
    at.session_state["kar_secili"] = c
    at.run()
    dugme = [b for b in at.button if b.key == f"spam_cikar_{c}"]
    assert dugme, "Karantina kaydı için serbest bırakma düğmesi bulunamadı"
    dugme[0].click()
    at.run()
    assert _k(c)["spam_durumu"] == "serbest"


def test_trend_sayfasi_az_kayitla_hata_vermez(temiz_veritabani):
    """v3.2.1'de az kayıt varken _tr yerel değişken hatası vardı."""
    _ekle("Sınıfta beni dışlıyorlar.")
    at = _app_yonetici("Deutsch")
    at.session_state["ana_menu"] = "Trend ve ortam"
    at.session_state["yonetici_rol"] = "kurucu"
    at.session_state["yonetici_adi"] = "kurucu_test"
    at.run()
    assert not at.exception
