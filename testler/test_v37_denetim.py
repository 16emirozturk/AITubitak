"""v3.7 denetim düzeltmeleri (yalnızca SENTETİK veri)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

import db
import guvenlik
import llm_analiz as llm

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
HESAP = {"yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)},
         "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)}}


@pytest.mark.parametrize("metin, yasak", [
    ("TC: 100 000 001 46", "100 000 001 46"),
    ("T.C. 123.456.789.01", "123.456.789.01"),
    ("kimlik no 12345678901", "12345678901"),          # sağlama geçmese de anahtar kelimeyle maskelenir
    ("kimlik numaram 98765432109 beni", "98765432109"),
    ("kart 4111 1111 1111 1111 yaz", "4111 1111 1111 1111"),
    ("0 532 123 45 67 aradı", "123 45 67"),
    ("+90 (532) 123-45-67", "123-45-67"),
    ("mail: a.b+c@öğrenci.k12.tr", "a.b+c@"),
    ("iban TR33 0006 1005 1978 6457 8413 26", "6457 8413"),
])
def test_kisisel_veri_maskelenir(metin, yasak):
    maskeli, bulunan = guvenlik.hassas_veri_maskele(metin)
    assert yasak not in maskeli and bulunan


@pytest.mark.parametrize("metin", ["sınıf 9A 2024 yılında 12 kişi", "tarih 12.05.2024 saat 14:30", "9 8 7 6 5 4 3 2 1 0 1",
                                   "4111-1111-1111-1112", "Beni 3 kişi itti"])
def test_masum_metin_degismez(metin):
    assert guvenlik.hassas_veri_maskele(metin)[0] == metin


def test_saatlik_ai_siniri(monkeypatch):
    monkeypatch.setenv("GUVENLI_OKUL_AI_ANAHTAR", "gsk_SENTETIKANAHTAR123")
    monkeypatch.delenv("GUVENLI_OKUL_AI_SAGLAYICI", raising=False)
    llm._durum.update(hata=0, engel_bitis=0.0, son_hata="")
    llm._cagri_zamanlari.clear()
    monkeypatch.setattr(llm, "SAATLIK_LIMIT", 2)
    n = []
    def sahte(*a):
        n.append(1)
        return {"choices": [{"message": {"content": '{"risk_puani":2,"ozet":"x","spam":false}'}}]}
    monkeypatch.setattr(llm, "_http_cagri", sahte)
    for _ in range(4):
        llm.analiz_et("merhaba arkadaşlar")
    assert len(n) == 2 and "Saatlik" in llm._durum["son_hata"]
    llm._cagri_zamanlari.clear()


def test_bayat_bekliyor_acilista_temizlenir(temiz_veritabani):
    no = db.bildirim_ekle(olay_turu="Diğer", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="İlk kez",
                          aciklama="Sınıfta bir sorun var.", anonim=True, devam_durumu="Hayır", acil_destek="Hayır")["takip_no"]
    with db.baglanti() as c:
        c.execute("UPDATE bildirimler SET ai_kaynagi='bekliyor', olusturma_zamani='2020-01-01 10:00:00' WHERE takip_no=?", (no,))
        c.execute("INSERT INTO bildirimler (takip_no, olusturma_zamani, olay_turu, ortam, zaman_bilgisi, tekrar_durumu, aciklama,"
                  " eslesmeler, durum, demo, anonim, ai_kaynagi) VALUES ('GO-TAZE','2999-01-01 10:00:00','Diğer','Sınıfta','Bugün','İlk kez',"
                  "'x','','İnceleme bekliyor',1,1,'bekliyor')")
    db.hazirla()
    k = {r["takip_no"]: r for r in db.kayitlari_getir()}
    assert k[no]["ai_kaynagi"] == "" and k["GO-TAZE"]["ai_kaynagi"] == "bekliyor"


def _app(sayfa, rol="", dil="Türkçe"):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = HESAP
    at.secrets["uygulama"] = {"demo_modu": "true"}
    at.session_state["ana_menu"] = sayfa
    at.session_state["dil"] = dil
    if rol:
        at.session_state["yonetici_giris"] = True
        at.session_state["yonetici_rol"] = rol
        at.session_state["yonetici_adi"] = HESAP[rol]["username"]
        at.session_state["son_etkinlik"] = time.time()
    return at


def test_takip_kodu_dosya_olarak_indirilebilir(temiz_veritabani):
    at = _app("Yeni bildirim")
    at.session_state["cihaz_jetonu_deger"] = "c" * 48
    at.session_state["son_bildirim"] = {"takip_no": "GO-TEST123456", "maskelenen": [], "oncelik": "Düşük", "acil_destek": "Hayır"}
    at.run()
    assert not at.exception
    assert any("yenilersen" in c.value for c in at.caption)


def test_yedek_indirme_dugmesi_kalici(temiz_veritabani):
    at = _app("Yedekleme ve geri yükleme", rol="kurucu").run()
    at.text_input(key="sy_parola1").input("uzun-parola-2026"); at.text_input(key="sy_parola2").input("uzun-parola-2026")
    [b for b in at.button if b.label == "Şifreli yedek oluştur"][0].click()
    at.run()
    assert not at.exception and at.session_state["sifreli_yedek_hazir"]["veri"].startswith(b"GOYEDEK1")
    at.run()   # sayfa yeniden çalışınca düğme için veri hâlâ oturumda
    assert at.session_state["sifreli_yedek_hazir"]["ad"].endswith(".goyedek")


def test_pdf_indirme_kalici(temiz_veritabani):
    at = _app("PDF proje raporu", rol="yonetici").run()
    [b for b in at.button if b.label == "PDF raporunu oluştur"][0].click()
    at.run()
    assert not at.exception and at.session_state["pdf_hazir"]["veri"].startswith(b"%PDF")


def test_ceviri_hizli_calisir():
    """Regresyon: çeviri her çağrıda ~1000 regex derliyordu; sayfalar saniyelerce yavaşlıyordu."""
    import i18n
    anahtarlar = list(i18n.CATALOG)[:300]
    t0 = time.time()
    for dil in ("English", "Deutsch"):
        for k in anahtarlar:
            i18n.translate(k + " ek metin", dil)
    assert time.time() - t0 < 3
    assert i18n.translate("Toplam kayıt: 5", "English").startswith("Total reports")
    assert i18n.translate("Sınıfta beni dışlıyorlar", "English") == "Sınıfta beni dışlıyorlar"   # serbest metin çevrilmez


@pytest.mark.parametrize("dil, beklenen", [("Türkçe", "Proje Ozeti"), ("English", "Project Summary"), ("Deutsch", "Projekt")])
def test_pdf_yazi_tipi_yoksa_secilen_dil_korunur(temiz_veritabani, tmp_path, dil, beklenen):
    """Regresyon: fonts/ klasörü yüklenmeyince her dil İngilizce PDF üretiyordu."""
    import io
    import gelistirmeler
    from pypdf import PdfReader
    bos = [tmp_path]   # içinde yazı tipi olmayan klasör
    assert gelistirmeler.pdf_yazi_uyarisi(dil, bos)
    pdf = gelistirmeler.pdf_proje_raporu(dil, font_dizinleri=bos)
    metin = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    assert beklenen in metin and "?" not in metin.split("Page")[0][:200]


def test_pdf_yazi_tipi_varken_uyari_yok():
    import gelistirmeler
    assert gelistirmeler.pdf_yazi_uyarisi("Türkçe") is None


def test_demo_modu_varsayilan_kapali_ve_canli_etiketi():
    """v3.9: artık prototip değil; secrets'ta demo_modu yoksa DEMO etiketi ve uyarı çubuğu çıkmaz."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = HESAP
    at.run()
    assert not at.exception
    metin = " ".join(m.value for m in at.markdown)
    assert "CANLI" in metin and "DEMO" not in metin
    assert "Gerçek okul sistemine bağlı değildir" not in metin
