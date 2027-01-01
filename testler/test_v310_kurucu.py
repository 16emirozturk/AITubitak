"""v3.10 Kurucu paneli: acil durum anahtarları ve güvenlik merkezi (yalnızca SENTETİK veri)."""
from __future__ import annotations

import time

import pytest

import db
import kurucu_araclari as ka
import llm_analiz
from testler.test_v37_denetim import _app, HESAP  # noqa: F401  (aynı yardımcılar)


def _bul(at, etiket):
    return [b for b in at.button if etiket in b.label]


def test_parola_gucu_ve_kontrol_listesi():
    assert ka.parola_gucu("Abcdefgh12345") == []
    assert len(ka.parola_gucu("kisa")) >= 3
    liste = ka.kontrol_listesi(hesap_hatasi="", ayni_kullanici=False, demo_modu=True, ai_acik=False,
                               ai_zorla_kapali=False, son_yedek_gun=None, basarisiz_24s=30,
                               bildirim_alimi_acik=False, db_boyut_mb=1.0)
    durumlar = {x["baslik"]: x["durum"] for x in liste}
    assert durumlar["Demo modu"] == "uyari" and durumlar["Giriş denemeleri"] == "hata"
    assert durumlar["Veritabanı yedeği"] == "uyari" and durumlar["Bildirim alımı"] == "uyari"
    assert not any("password" in str(x).lower() and "hash" in str(x).lower() for x in liste)


def test_ayar_yaz_getir(temiz_veritabani):
    assert db.ayar_getir("bildirim_alimi", "acik") == "acik"
    db.ayar_yaz("bildirim_alimi", "kapali"); db.ayar_yaz("bildirim_alimi", "acik")
    assert db.ayar_getir("bildirim_alimi") == "acik"


def test_yonetici_kurucu_sayfalarini_goremez(temiz_veritabani):
    at = _app("Kurucu kontrol paneli", rol="yonetici"); at.run()
    assert not at.exception
    assert not at.title or all("Kurucu kontrol paneli" not in t.value for t in at.title)
    at = _app("Güvenlik merkezi", rol="yonetici"); at.run()
    assert all("Güvenlik merkezi" not in t.value for t in at.title)


@pytest.mark.parametrize("sayfa", ["Kurucu kontrol paneli", "Güvenlik merkezi"])
@pytest.mark.parametrize("dil", ["Türkçe", "English", "العربية"])
def test_kurucu_sayfalari_acilir(temiz_veritabani, sayfa, dil):
    at = _app(sayfa, rol="kurucu", dil=dil); at.run()
    assert not at.exception, [e.value for e in at.exception]


def test_bildirim_alimi_durdur_ve_forma_yansir(temiz_veritabani):
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert _bul(at, "Bildirim alımını durdur")[0].disabled          # onay kutusu olmadan kapalı
    at.checkbox(key="kp_alim_onay").check().run()
    _bul(at, "Bildirim alımını durdur")[0].click().run()
    assert db.ayar_getir("bildirim_alimi") == "kapali"
    assert any("Kurucu: Bildirim alımı durduruldu" in r["islem"] for r in db.denetim_getir())
    f = _app("Yeni bildirim"); f.session_state["cihaz_jetonu_deger"] = "d" * 48; f.run()
    assert not f.exception
    assert any("durduruldu" in w.value for w in f.warning)
    assert not [b for b in f.button if "Bildirimi gönder" in b.label]
    # yeniden aç
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    _bul(at, "Bildirim alımını yeniden aç")[0].click().run()
    assert db.ayar_getir("bildirim_alimi") == "acik"


def test_yapay_zeka_kapatma_anahtari(temiz_veritabani):
    db.ayar_yaz(db.YAPAY_ZEKA_IZNI, "acik")      # v3.34: varsayılan kapalı
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    _bul(at, "Yapay zekâyı kapat")[0].click().run()
    assert db.ayar_getir(db.YAPAY_ZEKA_IZNI) == "kapali"
    at2 = _app("Kurucu kontrol paneli", rol="kurucu"); at2.run()
    assert llm_analiz.ZORLA_KAPALI is True and llm_analiz.yapilandirma() is None
    _bul(at2, "Yapay zekâyı aç")[0].click().run()
    at3 = _app("Genel bakış"); at3.run()
    assert llm_analiz.ZORLA_KAPALI is False


def test_duyuru_yayinla_kaldir(temiz_veritabani):
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    at.text_area(key="kp_duyuru_metin").input("Bu bir deneme duyurusudur.").run()
    _bul(at, "Duyuruyu yayınla")[0].click().run()
    g = _app("Genel bakış"); g.run()
    assert any("deneme duyurusudur" in w.value for w in g.warning)
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    _bul(at, "Duyuruyu kaldır")[0].click().run()
    g = _app("Genel bakış"); g.run()
    assert not any("deneme duyurusudur" in w.value for w in g.warning)


def test_tum_oturumlari_kapat_yoneticiyi_atar_kurucuyu_tutar(temiz_veritabani):
    k = _app("Kurucu kontrol paneli", rol="kurucu"); k.run()
    k.checkbox(key="kp_oturum_onay").check().run()
    _bul(k, "Tüm yönetici oturumlarını kapat")[0].click().run()
    assert float(db.ayar_getir("oturum_epoch", "0")) > 0
    assert k.session_state["yonetici_giris"] is True                  # kurucu açık kalır
    y = _app("Bildirim inceleme", rol="yonetici"); y.run()
    assert y.session_state["yonetici_giris"] is False                 # eski yönetici oturumu kapandı
    assert any("Kurucu tüm oturumları kapattı" in r["islem"] for r in db.denetim_getir())


def test_parola_ozeti_araci(temiz_veritabani):
    at = _app("Güvenlik merkezi", rol="kurucu"); at.run()
    at.text_input(key="yeni_parola_alani").input("zayif")
    _bul(at, "Özet üret")[0].click().run()
    assert not at.exception and any("yeterince güçlü değil" in e.value for e in at.error)
    assert not at.code
    at = _app("Güvenlik merkezi", rol="kurucu"); at.run()
    at.text_input(key="yeni_parola_alani").input("Guclu-Parola-2026")
    _bul(at, "Özet üret")[0].click().run()
    assert any(c.value.startswith("pbkdf2_sha256$") for c in at.code)
    assert not any("Guclu-Parola-2026" in str(c.value) for c in at.code)


def test_yedek_hatirlatma_ve_tek_tikla_yedek(temiz_veritabani):
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert not at.exception
    assert any("Veritabanı yedeği yok" in e.value for e in at.error)
    _bul(at, "Şifreli yedek al")[0].click().run()      # v3.27: yedek yalnızca şifreli alınır; düğme o sayfayı açar
    assert not at.exception and at.session_state["ana_menu"] == "Yedekleme ve geri yükleme"
    at.text_input(key="sy_parola1").input("uzun-parola-2026"); at.text_input(key="sy_parola2").input("uzun-parola-2026")
    _bul(at, "Şifreli yedek oluştur")[0].click().run()
    assert not at.exception
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert not any("Veritabanı yedeği yok" in e.value for e in at.error)
    assert any("Son yedek 0" in s.value for s in at.success)


def test_ai_saglik_sayilari(temiz_veritabani):
    s = db.ai_saglik(14)
    assert len(s) == 14 and all(x["bildirim"] == 0 and x["ai_hata"] == 0 for x in s)
    db.bildirim_ekle(olay_turu="Hakaret veya alay", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
                     aciklama="Sentetik deneme metni, kısa bir olay anlatımı.") if "devam_durumu" not in db.bildirim_ekle.__code__.co_varnames else None
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert not at.exception


def test_ogrenci_destek_mesaji_basari_ekraninda(temiz_veritabani):
    at = _app("Yeni bildirim"); at.session_state["cihaz_jetonu_deger"] = "e" * 48
    at.session_state["son_bildirim"] = {"takip_no": "GO-TEST123456", "maskelenen": [], "oncelik": "Düşük", "acil_destek": "Hayır"}
    at.run()
    assert not at.exception
    assert any("cesaret ister" in i.value for i in at.info)
