"""v3.23 denetim düzeltmeleri: canlı kullanımda "demo" ifadesi, KVKK yer tutucuları, maskeleme türü çevirisi,
PDF cümlesi, gizlilik sayfası ve Streamlit ayarları (SENTETİK veri)."""
from __future__ import annotations

import io
import re
from pathlib import Path

import pytest

import db
import ek_sayfalar
import gelistirmeler
import i18n
import mimari_metinleri
from testler.test_v37_denetim import _app

KOK = Path(__file__).resolve().parents[1]


def _tum_metin(at) -> str:
    parcalar = []
    for g in ("markdown", "caption", "info", "warning", "error", "success", "title", "header", "subheader"):
        parcalar += [v for v in (str(getattr(e, "value", "")) for e in getattr(at, g, [])) if not v.lstrip().startswith("<style")]
    return "\n".join(parcalar)


def test_aydinlatma_metninde_yer_tutucu_yok():
    metin, _ = ek_sayfalar.aydinlatma_metni()
    assert not re.search(r"\[[A-ZÇĞİÖŞÜ /ÖĞ:.,]{6,}\]", metin)          # [OKUL ADI / KURUM] gibi köşeli yer tutucular
    assert "demo" not in metin.lower()
    assert "Streamlit Community Cloud" in metin and "Groq" in metin and "Bozüyük Fen Lisesi" in metin


def test_kvkk_ayarlari_secrets_ile_degisir(monkeypatch):
    monkeypatch.setattr(ek_sayfalar.st, "secrets", {"kvkk": {"veri_sorumlusu": "Örnek Lise Müdürlüğü", "iletisim": "kvkk@ornek.test",
                                                              "hukuki_sebep": "Sentetik hukuki sebep"}})
    metin, tamam = ek_sayfalar.aydinlatma_metni()
    assert "Örnek Lise Müdürlüğü" in metin and "kvkk@ornek.test" in metin and "Sentetik hukuki sebep" in metin and tamam


@pytest.mark.parametrize("dil", ["Türkçe", "English"])
def test_kvkk_sayfasi_demo_ve_yer_tutucu_icermez(temiz_veritabani, dil):
    at = _app("Gizlilik ve KVKK", "yonetici", dil=dil)
    at.secrets["uygulama"] = {"demo_modu": "false"}          # canlı mod
    at.run()
    assert not at.exception
    t = _tum_metin(at)
    assert "demo" not in t.lower() and "Demo" not in t
    assert "[OKUL ADI" not in t and "[KVKK" not in t and "[HUKUK" not in t and "[BARINDIRMA" not in t


def test_etki_merkezi_demo_demez(temiz_veritabani):
    at = _app("Etki Merkezi", "yonetici")
    at.secrets["uygulama"] = {"demo_modu": "false"}
    at.run()
    assert not at.exception and "demo amaçlıdır" not in _tum_metin(at)


def test_pdf_canli_kullanimda_demo_verisi_demez(temiz_veritabani):
    from pypdf import PdfReader
    for dil, beklenen in (("Türkçe", "toplu istatistiklerle"), ("English", "aggregate statistics")):
        pdf = gelistirmeler.pdf_proje_raporu(dil)
        metin = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
        assert beklenen in metin and "demo verileri" not in metin and "demonstration data" not in metin


def test_pdf_demo_kaydi_varsa_eski_cumle_korunur(temiz_veritabani):
    from pypdf import PdfReader
    db.bildirim_ekle(olay_turu="Diğer", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="İlk kez",
                     aciklama="Sentetik demo kaydı.", anonim=True, demo=True)
    pdf = gelistirmeler.pdf_proje_raporu("English")
    metin = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "demonstration data" in metin


def test_maskelenen_tur_adlari_ingilizcede_cevrilir(temiz_veritabani):
    at = _app("Yeni bildirim", dil="English")
    at.session_state["cihaz_jetonu_deger"] = "c" * 48
    at.session_state["son_bildirim"] = {"takip_no": "GO-TEST123456", "maskelenen": ["telefon", "T.C. kimlik no"],
                                        "oncelik": "Düşük", "acil_destek": "Hayır"}
    at.run()
    t = _tum_metin(at)
    assert "phone number" in t and "national ID number" in t and "telefon" not in t


def test_onem_sinyali_degeri_ingilizcede_cevrilir(temiz_veritabani):
    db.bildirim_ekle(olay_turu="Tehdit", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
                     aciklama="Sentetik tehdit metni, beni dövecekler.", anonim=True, devam_durumu="Evet", acil_destek="Evet")
    at = _app("Bildirim inceleme", "yonetici", dil="English")
    at.run()
    assert not at.exception
    t = _tum_metin(at)
    assert "Priority signal:** High" in t or "Priority signal:** Urgent" in t or "Priority signal:** Medium" in t
    assert "Priority signal:** Yüksek" not in t and "Priority signal:** Acil" not in t


def test_gizlilik_sayfasi_guncel_ozellikleri_anlatir():
    metin = " ".join(x[0] for sekme in mimari_metinleri.SEKMELER for x in sekme[2])
    for anahtar in ("iki adımlı doğrulama", "öğretmen", "mühür", "GitHub deposuna", "yeniden başlarsa", "Yönetici izleme"):
        assert anahtar in metin, anahtar
    for _tr_, _en in (x[:2] for sekme in mimari_metinleri.SEKMELER for x in sekme[2]):
        assert _tr_.strip() and _en.strip() and _en != _tr_


def test_streamlit_ayarlari_hata_ayrintisini_gizler():
    cfg = (KOK / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert 'showErrorDetails = "none"' in cfg and "gatherUsageStats = false" in cfg and "enableXsrfProtection = true" in cfg


def test_gelistirme_gereksinimleri_pypdf_icerir():
    assert "pypdf" in (KOK / "requirements-dev.txt").read_text(encoding="utf-8")
