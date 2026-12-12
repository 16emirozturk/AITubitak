"""Streamlit AppTest ile uçtan uca arayüz testleri (yalnızca SENTETİK veri, gerçek tarayıcı değildir)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

import db  # noqa: E402
import guvenlik  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
Y_PAROLA, K_PAROLA = "Yonetici-Test-2026!", "Kurucu-Test-2026!"
HESAPLAR = {
    "yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle(Y_PAROLA, 100_000)},
    "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle(K_PAROLA, 100_000)},
}
KORUMALI = sorted(guvenlik.KORUMALI_SAYFALAR)


def _app(sayfa="Genel bakış", rol="", dil="Türkçe", **ek):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = HESAPLAR
    at.secrets["uygulama"] = {"demo_modu": "true"}
    at.session_state["ana_menu"] = sayfa
    at.session_state["dil"] = dil
    if rol:
        at.session_state["yonetici_giris"] = True
        at.session_state["yonetici_rol"] = rol
        at.session_state["yonetici_adi"] = HESAPLAR[rol]["username"]
        at.session_state["son_etkinlik"] = time.time()
    for k, v in ek.items():
        at.session_state[k] = v
    return at


def _metin(at) -> str:
    parcalar = []
    for grup in (at.markdown, at.caption, at.info, at.warning, at.error, at.success, at.title, at.subheader):
        parcalar += [str(x.value) for x in grup]
    parcalar += [str(m.label) for m in at.metric]
    parcalar += [str(s.label) for s in at.selectbox] + [str(t.label) for t in at.text_input]
    return "\n".join(parcalar)


def _bildirim(**kw):
    temel = dict(olay_turu="Tehdit", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Birkaç kez oldu",
                 aciklama="Sentetik açıklama metni", anonim=True, devam_durumu="Evet", acil_destek="Hayır")
    temel.update(kw)
    return db.bildirim_ekle(**temel)["takip_no"]


@pytest.mark.parametrize("sayfa", KORUMALI)
def test_ogrenci_yonetim_sayfalarini_acamaz(temiz_veritabani, sayfa):
    kod = _bildirim()
    at = _app(sayfa).run()
    assert not at.exception
    assert "Yetkili giriş gerekli" in _metin(at)
    assert kod not in _metin(at)


@pytest.mark.parametrize("sayfa", ["Bildirim inceleme", "Etki Merkezi", "Yönetici bildirim merkezi"])
def test_kurucu_bireysel_bildirim_alanlarina_giremez(temiz_veritabani, sayfa):
    kod = _bildirim()
    at = _app(sayfa, rol="kurucu").run()
    assert not at.exception
    assert kod not in _metin(at)
    assert any("Yönetici hesabıyla" in w.value for w in at.warning)


@pytest.mark.parametrize("rol, sayfa", [("kurucu", "Yönetim günlüğü"), ("kurucu", "Yedekleme ve geri yükleme"),
                                        ("kurucu", "PDF proje raporu"), ("yonetici", "PDF proje raporu"),
                                        ("yonetici", "Bildirim inceleme")])
def test_yetkili_rol_sayfayi_acar(temiz_veritabani, rol, sayfa):
    at = _app(sayfa, rol=rol).run()
    assert not at.exception
    assert "Yetkili giriş gerekli" not in _metin(at)


def test_yonetici_ise_kurucu_alanina_giremez(temiz_veritabani):
    at = _app("Yedekleme ve geri yükleme", rol="yonetici").run()
    assert any("Kurucu hesabıyla" in w.value for w in at.warning)


def test_session_state_ile_rol_atlatma_engellenir(temiz_veritabani):
    kod = _bildirim()
    at = _app("Bildirim inceleme", rol="yonetici", yonetici_adi="sahte_kullanici").run()
    assert at.session_state["yonetici_giris"] is False and kod not in _metin(at)
    at = _app("Bildirim inceleme", rol="yonetici", yonetici_rol="admin").run()
    assert at.session_state["yonetici_giris"] is False and kod not in _metin(at)


def test_oturum_zaman_asimi(temiz_veritabani):
    at = _app("Bildirim inceleme", rol="yonetici", son_etkinlik=time.time() - 31 * 60).run()
    assert at.session_state["yonetici_giris"] is False


def _form_gonder(at, kullanici, parola):
    girdiler = [t for t in at.text_input]
    girdiler[0].input(kullanici)
    girdiler[1].input(parola)
    gonder = [b for b in at.get("button") if "giriş yap" in str(getattr(b, "label", "")).lower()]
    gonder[0].click()
    return at.run()


def test_yonetici_girisi_calisir(temiz_veritabani):
    at = _form_gonder(_app("Yönetici girişi").run(), "okul_yonetici", Y_PAROLA)
    assert at.session_state["yonetici_giris"] is True and at.session_state["yonetici_rol"] == "yonetici"


def test_kurucu_girisi_calisir(temiz_veritabani):
    at = _form_gonder(_app("Kurucu girişi").run(), "kurucu_test", K_PAROLA)
    assert at.session_state["yonetici_giris"] is True and at.session_state["yonetici_rol"] == "kurucu"


def test_kurucu_bilgisi_yonetici_ekraninda_reddedilir_ve_kilit(temiz_veritabani):
    at = _app("Yönetici girişi").run()
    for _ in range(5):
        at = _form_gonder(at, "kurucu_test", K_PAROLA)
        assert at.session_state["yonetici_giris"] is False
    assert at.session_state["kilit_bitis"] > time.time()
    at.run()  # kilit sonraki çizimde formun yerine gösterilir
    assert any("hatalı deneme" in e.value for e in at.error)
    assert not at.text_input  # kilitliyken giriş formu yok


def test_yeni_bildirim_formu_yeni_sorulari_kaydeder(temiz_veritabani):
    at = _app("Yeni bildirim", cihaz_jetonu_deger="c" * 48).run()
    assert not at.exception
    radyolar = {r.label: r for r in at.radio}
    radyolar["Olay hâlâ devam ediyor mu?"].set_value("Evet")
    radyolar["Şu anda bir yetişkinin acil desteğine ihtiyaç var mı?"].set_value("Hayır")
    at.text_area[0].input("Sentetik: teneffüste tekrar tekrar itildiğini yazdı.")
    at.checkbox[0].check()
    [b for b in at.button if b.label == "Bildirimi gönder"][0].click()
    at.run()
    assert not at.exception
    kayit = db.kayitlari_getir()[0]
    assert kayit["devam_durumu"] == "Evet" and kayit["acil_destek"] == "Hayır"
    assert kayit["oncelik_onerisi"] in ("Mavi", "Sarı", "Turuncu", "Kırmızı")
    assert any(kayit["takip_no"] in c.value for c in at.code)


def test_takip_sorgusu_aciklama_ve_oncelik_gostermez(temiz_veritabani):
    kod = _bildirim(aciklama="Sentetik gizli açıklama")
    at = _app("Bildirim sorgula").run()
    at.text_input[0].input(kod)
    [b for b in at.button if b.label == "Durumu göster"][0].click()
    at.run()
    metin = _metin(at)
    assert kod in metin and "Sentetik gizli açıklama" not in metin and "Önerilen öncelik" not in metin


def test_inceleme_panelinde_atama_ve_nihai_oncelik_kaydedilir(temiz_veritabani):
    kod = _bildirim()
    at = _app("Bildirim inceleme", rol="yonetici").run()
    assert not at.exception
    assert "Önerilen öncelik" in _metin(at)
    at.text_input(key=f"sorumlu_{kod}").input("Rehber öğretmen (sentetik)")
    at.selectbox(key=f"nihai_{kod}").set_value("Turuncu")
    [b for b in at.button if b.label == "Değişiklikleri kaydet"][0].click()
    at.run()
    assert not at.exception
    k = db.kayitlari_getir()[0]
    assert k["sorumlu_kisi"] == "Rehber öğretmen (sentetik)" and k["nihai_oncelik"] == "Turuncu"
    assert k["oncelik_onerisi"] == "Kırmızı"


@pytest.mark.parametrize("dil, beklenen", [("English", "Suggested priority"), ("Deutsch", "Vorgeschlagene Priorität"),
                                           ("العربية", "الأولوية المقترحة"), ("Azərbaycan dili", "Təklif olunan prioritet")])
def test_dil_gecisi_sutun_ici_metinleri_cevirir(temiz_veritabani, dil, beklenen):
    _bildirim()
    at = _app("Bildirim inceleme", rol="yonetici", dil=dil).run()
    assert not at.exception
    metin = _metin(at)
    assert beklenen in metin
    etiketler = [m.label for m in at.metric]
    assert "Toplam kayıt" not in etiketler and "Açık Kırmızı/Turuncu" not in etiketler
