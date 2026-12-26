"""v3.26 DENEME: pasif yönlendirme basamakları (yalnızca SENTETİK veri)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

import db
import guvenlik
import i18n
import yonlendirme as yb

APP = str(Path(__file__).resolve().parents[1] / "app.py")
Y_PAROLA = "Yonetici-Test-2026!"
HESAPLAR = {
    "yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle(Y_PAROLA, 100_000)},
    "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)},
}


# ------------------------------------------------------------------ eşleme
@pytest.mark.parametrize("seviye, puan, beklenen", [
    ("Mavi", 1, 1), ("Mavi", 3, 1), ("Mavi", 5, 2), ("Mavi", 6, 4), ("Mavi", 7, 5), ("Mavi", 8, 6),
    ("Sarı", 2, 3), ("Sarı", 6, 4), ("Sarı", 9, 6),
    ("Turuncu", 1, 5), ("Turuncu", 7, 5), ("Turuncu", 8, 6),
    ("Kırmızı", 1, 6), ("Kırmızı", 10, 6),
])
def test_esleme_tablosu(seviye, puan, beklenen):
    assert yb.basamak_oner(seviye, puan).basamak == beklenen


def test_oneri_hicbir_tabanin_altina_dusmez():
    for seviye, taban in yb.SEVIYE_BASAMAK.items():
        for puan in range(0, 11):
            for nihai in ("", "Mavi", "Sarı", "Turuncu", "Kırmızı"):
                b = yb.basamak_oner(seviye, puan, nihai).basamak
                assert 1 <= b <= 6
                assert b >= taban and b >= yb.risk_basamagi(puan)


def test_nihai_oncelik_yalniz_yukseltir():
    assert yb.basamak_oner("Kırmızı", 9, "Mavi").basamak == 6      # yetkili düşürse de öneri düşmez
    assert yb.basamak_oner("Mavi", 1, "Kırmızı").basamak == 6
    assert yb.T_G_NIHAI in yb.basamak_oner("Mavi", 1, "Turuncu").gerekceler


def test_bilinmeyen_seviye_dusuk_sayilmaz():
    assert yb.basamak_oner("", 1).basamak == 3


def test_risk_gerekcesi_yalniz_risk_yukseltince():
    assert yb.T_G_RISK in yb.basamak_oner("Mavi", 8).gerekceler
    assert yb.T_G_RISK not in yb.basamak_oner("Kırmızı", 8).gerekceler


def test_renkler_yesilden_kirmiziya():
    assert [r for _, _, r in yb.BASAMAKLAR] == ["yesil", "yesil", "sari", "sari", "turuncu", "kirmizi"]


# ------------------------------------------------------------------ HTML: pasif
@pytest.mark.parametrize("basamak", range(1, 7))
def test_html_pasif_ve_tek_secili(basamak):
    h = yb.html_uret(yb.BasamakOnerisi(basamak, [yb.T_G_SEVIYE]), ai_kullanildi=True).lower()
    for yasak in ("<button", "<a ", "<form", "<input", "onclick", "href=", "javascript:"):
        assert yasak not in h
    assert h.count("yb-secili") - h.count(".yb-secili") == 1          # CSS kuralı hariç tek seçili
    assert h.count("aria-disabled='true'") == 7                       # 1 büyük + 6 liste
    assert "yapay zekâ önerisi" in h


def test_ai_yoksa_kural_tabanli_etiket():
    h = yb.html_uret(yb.BasamakOnerisi(1), ai_kullanildi=False)
    assert yb.T_KURAL in h and yb.T_AI not in h


def test_html_ceviri_kacisli():
    h = yb.html_uret(yb.BasamakOnerisi(2), False, tr=lambda s: "<script>x</script>")
    assert "<script>" not in h and "&lt;script&gt;" in h


# ------------------------------------------------------------------ 7 dil
METINLER = [e for _, e, _ in yb.BASAMAKLAR] + [yb.T_BASLIK, yb.T_AI, yb.T_KURAL, yb.T_G_SEVIYE, yb.T_G_RISK,
                                               yb.T_G_NIHAI, yb.T_NOT, yb.T_TUM, yb.T_G_KENDINE_ZARAR]


@pytest.mark.parametrize("dil", [d for d in i18n.LANGUAGES if d != i18n.TR])
def test_yedi_dilde_ceviri(dil):
    for m in METINLER:
        sonuc = i18n.translate(m, dil)
        assert sonuc and sonuc != m, (dil, m)
        if dil != "English":
            assert sonuc != yb.CEVIRI_EN[m], (dil, m)   # İngilizce yedeğe düşmemeli
    assert i18n.translate(yb.T_BASLIK, i18n.TR) == yb.T_BASLIK


# ------------------------------------------------------------------ uygulama (AppTest, gerçek tarayıcı değil)
def _app(sayfa, rol="", dil="Türkçe"):
    from streamlit.testing.v1 import AppTest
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
    return at


def _md(at) -> str:
    return "\n".join(str(x.value) for x in at.markdown)


def _bildirim(**kw):
    temel = dict(olay_turu="Tehdit", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Birkaç kez oldu",
                 aciklama="Sentetik açıklama metni", anonim=True, devam_durumu="Evet", acil_destek="Hayır")
    temel.update(kw)
    return db.bildirim_ekle(**temel)["takip_no"]


def test_inceleme_ekraninda_gorunur_ve_buton_eklemez(temiz_veritabani):
    pytest.importorskip("streamlit.testing.v1")
    _bildirim()                                  # Tehdit + devam ediyor → Kırmızı → 6. basamak
    once = db.kayitlari_getir()
    at = _app("Bildirim inceleme", rol="yonetici").run()
    assert not at.exception
    md = _md(at)
    assert "Yönlendirme basamakları" in md and "yb-buyuk" in md
    assert "<span class='yb-no'>6</span>Okul polisi / Emniyet Genel Müdürlüğü" in md
    etiketler = {e for _, e, _ in yb.BASAMAKLAR}
    assert not [b for b in at.button if b.label in etiketler]   # tıklanabilir düğme yok
    assert db.kayitlari_getir() == once                         # hiçbir şey yazılmadı


def test_ingilizce_inceleme(temiz_veritabani):
    pytest.importorskip("streamlit.testing.v1")
    _bildirim(olay_turu="Dışlama", tekrar_durumu="Bir kez oldu", devam_durumu="Hayır",
              acil_destek="Hayır", aciklama="Sentetik kısa bir dışlama metni")
    at = _app("Bildirim inceleme", rol="yonetici", dil="English").run()
    assert not at.exception
    md = _md(at)
    assert "Referral steps" in md and "Yönlendirme basamakları" not in md


def test_ogrenci_sorgu_ekraninda_gorunmez(temiz_veritabani):
    pytest.importorskip("streamlit.testing.v1")
    kod = _bildirim()
    at = _app("Bildirim sorgula").run()
    at.text_input[0].input(kod)
    [b for b in at.button if b.label == "Durumu göster"][0].click()
    at.run()
    assert not at.exception
    assert "Yönlendirme basamakları" not in _md(at) and "yb-kutu" not in _md(at)


def test_modul_silinirse_uygulama_calisir(temiz_veritabani, monkeypatch):
    pytest.importorskip("streamlit.testing.v1")
    _bildirim()
    monkeypatch.setitem(sys.modules, "yonlendirme", None)       # import yonlendirme → ImportError
    at = _app("Bildirim inceleme", rol="yonetici").run()
    assert not at.exception
    md = _md(at)
    assert "Önerilen öncelik" in md and "Yönlendirme basamakları" not in md


# ------------------------------------------------------------------ v3.26: kendine zarar → 5. basamak
def test_kendine_zarar_siddetsiz_psikiyatri():
    o = yb.basamak_oner("Kırmızı", 10, "Kırmızı", kendine_zarar=True, siddet=False)
    assert o.basamak == 5 and o.gerekceler == [yb.T_G_KENDINE_ZARAR]


def test_kendine_zarar_ve_siddet_polis_kalir():
    assert yb.basamak_oner("Kırmızı", 10, kendine_zarar=True, siddet=True).basamak == 6


def test_kendine_zarar_ifadeleri_sozlukte_var():
    import hakaret_tespiti as ht
    acil = {i for kat, i, _ in ht.SOZLUK if kat == "acil"} | {i for kat, i, *_ in ht.BAGLAM_KURALLARI if kat == "acil"}
    assert yb.KENDINE_ZARAR_IFADELERI <= acil
    assert acil - yb.KENDINE_ZARAR_IFADELERI                       # silah/bıçak ifadeleri ayrı kalır


@pytest.mark.parametrize("kayit, beklenen", [
    (dict(olay_turu="Dışlama", aciklama="Artık yaşamak istemiyorum diyor, çok üzgün."), (True, False)),
    (dict(olay_turu="Hakaret veya alay", aciklama="Kendine zarar verdiğini anlattı."), (True, False)),
    (dict(olay_turu="Dışlama", aciklama="Yarın okula bıçak getireceğim dedi ve intihar edeceğini söyledi."), (True, True)),
    (dict(olay_turu="Tehdit", aciklama="Ölmek istiyorum dedi."), (True, True)),
    (dict(olay_turu="Fiziksel zorbalık şüphesi", devam_durumu="Evet", aciklama="Ölmek istiyorum dedi."), (True, True)),
    (dict(olay_turu="Fiziksel zorbalık şüphesi", devam_durumu="Hayır", aciklama="Ölmek istiyorum dedi."), (True, False)),
    (dict(olay_turu="Dışlama", aciklama="Seni döverim dedi."), (False, True)),
    (dict(olay_turu="Dışlama", aciklama="Teneffüste oyuna almadılar."), (False, False)),
])
def test_metin_sinyalleri(kayit, beklenen):
    assert yb.metin_sinyalleri(kayit) == beklenen


def test_kayit_kendine_zarar_uctan_uca(temiz_veritabani):
    _bildirim(olay_turu="Dışlama", tekrar_durumu="Birkaç kez oldu", devam_durumu="Evet", acil_destek="Evet",
              aciklama="Sentetik: arkadaşım artık yaşamak istemiyorum diye yazdı.")
    k = db.kayitlari_getir()[0]
    import oncelik as onc
    assert onc.kayit_icin_oneri(k).seviye == "Kırmızı"
    assert yb.kayit_icin(k).basamak == 5


def test_kayit_silah_sinyali_polis(temiz_veritabani):
    _bildirim(olay_turu="Dışlama", aciklama="Sentetik: yarın okula silah getireceğim dedi.")
    assert yb.kayit_icin(db.kayitlari_getir()[0]).basamak == 6


def test_inceleme_ekraninda_kendine_zarar_psikiyatri(temiz_veritabani):
    pytest.importorskip("streamlit.testing.v1")
    _bildirim(olay_turu="Dışlama", devam_durumu="Evet", acil_destek="Evet",
              aciklama="Sentetik: arkadaşım ölmek istiyorum diye yazdı.")
    at = _app("Bildirim inceleme", rol="yonetici").run()
    assert not at.exception
    md = _md(at)
    assert "yb-buyuk' role='listitem' aria-disabled='true'><span class='yb-no'>5</span>Psikiyatri desteği" in md
    assert yb.T_G_KENDINE_ZARAR in md
