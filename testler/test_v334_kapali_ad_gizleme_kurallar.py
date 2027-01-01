"""v3.34: yapay zekâ varsayılan kapalı, ad gizleme düzeltmesi, açık ve zararsız ifadeler (yalnızca UYDURMA cümleler; ağ yok)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

import db
import eposta_uyari
import hakaret_tespiti as ht
import i18n
import i18n_v334
import isim_maskeleme as im
import llm_analiz
import risk_analizi as risk
from testler.test_v37_denetim import _app, HESAP  # noqa: F401

KOK = Path(__file__).resolve().parents[1]
FORM = {"olay_turu": "Hakaret veya alay", "tekrar_durumu": "Bir kez oldu", "devam_durumu": "Hayır", "acil_destek": "Hayır"}


def puan(metin):
    return risk.analiz_et(metin, **FORM).puan


# ------------------------------------------------------------------ yapay zekâ varsayılan kapalı
def test_modul_anahtari_bastan_kapali():
    """conftest anahtarı açar; gerçek başlangıç değeri ayrı bir Python sürecinde denenir."""
    kod = "import llm_analiz as l; assert l.ZORLA_KAPALI is True and l.yapilandirma() is None; l.ZORLA_KAPALI = False; assert l.yapilandirma()"
    ortam = {**os.environ, "GUVENLI_OKUL_AI_SAGLAYICI": "gemini", "GUVENLI_OKUL_AI_ANAHTAR": "SENTETIK-TEST-ANAHTARI-123"}
    s = subprocess.run([sys.executable, "-c", kod], cwd=KOK, env=ortam, capture_output=True, text=True)
    assert s.returncode == 0, s.stderr


def test_izin_yoksa_kapali_eski_kayit_acmaz(temiz_veritabani):
    assert not db.yapay_zeka_izinli()
    db.ayar_yaz("yapay_zeka", "acik")                     # eski sürümden veya eski yedekten kalan kayıt
    assert not db.yapay_zeka_izinli()
    db.ayar_yaz(db.YAPAY_ZEKA_IZNI, "acik")
    assert db.yapay_zeka_izinli()


def test_uygulama_kapali_baslar_ve_kurucu_acabilir(temiz_veritabani, monkeypatch):
    monkeypatch.setenv("GUVENLI_OKUL_AI_SAGLAYICI", "gemini")
    monkeypatch.setenv("GUVENLI_OKUL_AI_ANAHTAR", "SENTETIK-TEST-ANAHTARI-123")
    at = _app("Kurucu kontrol paneli", rol="kurucu").run()
    assert not at.exception and llm_analiz.ZORLA_KAPALI is True and llm_analiz.yapilandirma() is None
    next(b for b in at.button if b.label == "Yapay zekâyı aç").click().run()
    assert db.yapay_zeka_izinli()


# ------------------------------------------------------------------ ad gizleme
@pytest.mark.parametrize("metin,ad", [
    ("özlem bana vurdu", "özlem"), ("çınar çantamı aldı", "çınar"), ("sınıftaki umut beni itti", "umut"), ("dün deniz bana küfretti", "deniz"),
    ("arkadaşım yağmur ağladı", "yağmur"), ("Savaş beni tehdit etti", "Savaş"), ("sercan bana parmak salladı", "sercan"), ("tubanın abisi beni sıkıştırdı", "tuba"),
    ("bahçede Cömert topu kafama attı", "Cömert")])
def test_ad_gizlenir(metin, ad):
    assert ad.lower() not in im.maskele(metin)[0].lower()


@pytest.mark.parametrize("metin", ["savaş filmi izledik", "denize gittik", "yağmur yağıyordu", "umut ediyorum ki geçer", "iki ay önce başladı",
                                   "Kız arkadaşımın çantasını aldılar", "Yeni geldiğim için dışladılar", "nefes alamadım"])
def test_gunluk_sozcuk_gizlenmez(metin):
    assert im.maskele(metin)[0] == metin


# ------------------------------------------------------------------ açık ifadeler
@pytest.mark.parametrize("metin", [
    "Beni dövdüler", "tehdit alıyorum", "dövmek için grup kurmuşlar", "Yüzüme yumruk attı.", "Bana yumruk attılar.", "Kafama yumruk vurdu.",
    "İstemediğim hâlde bana dokunuyor.", "elini bacağıma koydu", "Dokunmasını istemiyorum.", "Beni gizlice videoya çekmiş.",
    "Gizlice videomu çekmişler.", "Haberim yokken videoya aldılar.", "Beni dövüp kaçtılar.", "Kaç zamandır tehdit altındayım."])
def test_acik_ifade_one_cikar(metin):
    assert puan(metin) == 7                              # öne çıkar ama tek başına e-posta eşiğine (8) ulaşmaz


def test_cekimli_dovme_sozu_iki_kez_sayilmaz():
    assert puan("dövüldüm") == 7


@pytest.mark.parametrize("metin", ["Yüzüme yumruk attı.", "İstemediğim hâlde bana dokunuyor.", "Beni gizlice videoya çekmiş."])
def test_yapay_zeka_acikken_de_7_altina_dusmez(metin):
    llm = llm_analiz.LlmSonuc(puan=2, ozet="", spam=True, spam_nedeni="", kaynak="sahte:model")
    r = risk.analiz_et(metin, **FORM, llm=llm)
    assert r.puan == 7 and not r.spam


@pytest.mark.parametrize("metin", [
    "Pastayı bıçakla ben kestim", "Salatayı bıçakla doğradık.", "Kantinde bıçak yok.", "Maket bıçağı ile karton kestik.", "Kaleci topa yumruk attı.",
    "Duvara yumruk attım.", "Halıyı dövdük.", "Nesli tehdit altındaki hayvanlar var.", "Annem bana sarıldı.", "Gezide video çektik.", "Ders için grup kurduk."])
def test_zararsiz_cumle_yuksek_puan_almaz(metin):
    assert puan(metin) < 7


@pytest.mark.parametrize("metin", ["Bıçakla pastayı keserken bana doğrulttu.", "Maket bıçağıyla karton kesiyordu, sonra beni tehdit etti.",
                                   "Maket bıçağını boğazıma dayadı.", "Kantinde bıçak yok ama çantasında var."])
def test_zararsiz_gorunen_ama_tehlikeli_cumle_9_kalir(metin):
    assert puan(metin) >= 9


def test_eposta_esigi_degismedi():
    assert eposta_uyari.ACIL_PUAN == 8 and (risk.KURAL_SURUMU, ht.SURUM) == ("risk-1.4", "2.5")


def test_yeni_metinler_yedi_dilde():
    try:
        for dil in i18n.LANGUAGES:
            i18n.set_language(dil)
            for m in i18n_v334.METINLER:
                assert (i18n.translate(m) == m) == (dil == i18n.TR)
    finally:
        i18n.set_language(i18n.TR)
