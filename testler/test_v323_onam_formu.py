"""v3.23: gönüllü katılım ve veli onam formu PDF'i (boş form; SENTETİK; hiçbir veri toplamaz)."""
from __future__ import annotations

import io

import pytest

import onam_formu as o
from testler.test_v37_denetim import _app

pypdf = pytest.importorskip("pypdf")


def _metin(pdf: bytes) -> str:
    ham = "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(pdf)).pages)
    return " ".join(ham.split())          # satır sonu kaymalarına dayanıklı


def test_18_alti_ogrenci_ve_veli_bolumleri_var():
    pdf = o.onam_formu_pdf(o.YAS_KUCUK, "Türkçe")
    assert pdf[:5] == b"%PDF-" and len(pypdf.PdfReader(io.BytesIO(pdf)).pages) == 2
    t = _metin(pdf)
    for beklenen in ("GÖNÜLLÜ KATILIM VE VELİ ONAM FORMU", "BOZÜYÜK FEN LİSESİ", "A. Öğrenci (katılımcı) beyanı",
                     "B. Veli / yasal temsilci izni", "Kişisel verilerin korunması", "6698 sayılı", "İmza", "Gönüllülük ve ayrılma hakkı"):
        assert beklenen in t, beklenen
    assert "Sayfa 1 / 2" in t and "Sayfa 2 / 2" in t


def test_18_ustu_yalniz_kendi_onami_veli_yok():
    t = _metin(o.onam_formu_pdf(o.YAS_BUYUK, "Türkçe"))
    assert "Katılımcının kendi onamı" in t and "veli izni gerekmez" in t
    assert "B. Veli / yasal temsilci izni" not in t and "Yakınlık derecesi" not in t


def test_yasal_belirsiz_alanlar_koseli_parantezle_bos_birakilir():
    t = _metin(o.onam_formu_pdf(o.YAS_KUCUK, "Türkçe"))
    for alan in ("[hukuk danışmanı tarafından belirlenecektir]", "[KVKK iletişim adresi]", "[süre]", "[Ad Soyad]"):
        assert alan in t, alan
    assert "kesinlikle" not in t.lower() and "m.5" not in t        # uydurma madde atfı yok


def test_turkce_karakterler_bozulmaz_ve_soru_isareti_yok():
    t = _metin(o.onam_formu_pdf(o.YAS_KUCUK, "Türkçe"))
    assert "ğ" in t and "ş" in t and "İ" in t and "ü" in t and "ı" in t
    assert "?" not in t and "■" not in t


def test_ingilizce_surum_ve_diger_diller_ingilizceye_duser():
    en = _metin(o.onam_formu_pdf(o.YAS_KUCUK, "English"))
    assert "VOLUNTARY PARTICIPATION AND PARENTAL CONSENT FORM" in en and "Parent / legal guardian permission" in en
    assert o.dil_sec("Deutsch") == "English" and o.dil_sec("Türkçe") == "Türkçe"


def test_gecersiz_yas_grubu_reddedilir():
    with pytest.raises(ValueError):
        o.onam_formu_pdf("bilinmiyor")


def test_dosya_adlari():
    assert o.dosya_adi("Türkçe", o.YAS_KUCUK) == "onam_formu_18_alti.pdf"
    assert o.dosya_adi("English", o.YAS_BUYUK) == "consent_form_18_over.pdf"


def test_arayuzde_pdf_indirme_dugmesi_var_txt_yok(temiz_veritabani):
    at = _app("Gizlilik ve KVKK", "yonetici")
    at.run()
    assert not at.exception
    etiketler = [b.label for b in at.get("download_button")] if hasattr(at, "get") else []
    assert any("(PDF)" in e for e in etiketler) and not any(".txt" in e for e in etiketler)
    assert any(r.key == "onam_pdf_yas" for r in at.radio)


def test_arayuz_ingilizce_dugme_adi(temiz_veritabani):
    at = _app("Gizlilik ve KVKK", "yonetici", dil="English")
    at.run()
    assert not at.exception
    etiketler = [b.label for b in at.get("download_button")]
    assert any("parental consent form (PDF)" in e for e in etiketler)
