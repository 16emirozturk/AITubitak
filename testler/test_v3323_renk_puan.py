"""v3.32.3: son risk puanı 7+ ise öncelik rengi en az Turuncu (yalnızca UYDURMA cümleler; yapay zekâ sahte, ağ yok)."""
from __future__ import annotations

import pytest

import db
import eposta_uyari
import hakaret_tespiti as ht
import i18n
import i18n_v3323
import llm_analiz
import oncelik as onc
import risk_analizi as risk
import test_modu as tm

CFG = {"saglayici": "sahte", "anahtar": "sahte", "model": "model"}
FORM = {"olay_turu": "Hakaret veya alay", "tekrar_durumu": "Bir kez oldu", "devam_durumu": "Hayır", "acil_destek": "Hayır"}
NOT = "Sıramda bir not buldum, içim rahat değil."      # kurallara göre 1 puan, Mavi


def _kayit(no):
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == no)


def _kaydet(metin, **kw):
    no = db.bildirim_ekle(**{**FORM, "ortam": "Sınıfta", "zaman_bilgisi": "Bugün", "aciklama": metin, "anonim": True, **kw})["takip_no"]
    db.ai_bekle()
    return _kayit(no)


@pytest.fixture
def yz(monkeypatch):
    """Sahte yapay zekâ: yz(puan) ile vereceği puan ayarlanır. Gerçek sitedeki gibi arka planda çalışır."""
    durum = {"puan": 2}
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: dict(CFG))
    monkeypatch.setattr(llm_analiz, "analiz_et", lambda *a, **k: llm_analiz.LlmSonuc(
        puan=durum["puan"], ozet="Sahte özet.", spam=False, spam_nedeni="", kaynak="sahte:model"))
    db.AI_ARKA_PLAN = True
    return lambda puan: durum.update(puan=puan)


# ------------------------------------------------------------------ kural
@pytest.mark.parametrize("puan,renk", [(0, "Mavi"), (6, "Mavi"), (7, "Turuncu"), (8, "Turuncu"), (10, "Turuncu")])
def test_esik_7(puan, renk):
    o = onc.oncelik_oner(**FORM, risk_puani=puan)
    assert o.seviye == renk and (onc.G_RISK_PUANI in o.gerekceler) == (renk == "Turuncu")


def test_kirmizi_dusmez_ve_gereksiz_gerekce_yazilmaz():
    o = onc.oncelik_oner(**{**FORM, "acil_destek": "Evet"}, risk_puani=9)
    assert o.seviye == "Kırmızı" and onc.G_RISK_PUANI not in o.gerekceler


def test_eski_kayit_ekranda_duzelir():
    eski = {**FORM, "aciklama": "x", "oncelik": "Sinyal yok", "kategoriler": "", "risk_puani": 8}
    assert onc.etkin_oncelik(eski) == "Turuncu"
    assert onc.etkin_oncelik({**eski, "nihai_oncelik": "Mavi"}) == "Mavi"


# ------------------------------------------------------------------ kayıt akışı
def test_yapay_zeka_sonradan_yukseltince_renk_ve_gerekce_degisir(temiz_veritabani, yz, monkeypatch):
    yz(9)
    gercek, ara = db._ai_baslat, []
    monkeypatch.setattr(db, "_ai_baslat", lambda *a: ara.append(a))      # yapay zekâ henüz yanıt vermedi
    no = _kaydet(NOT)["takip_no"]
    k = _kayit(no)
    assert (k["ai_kaynagi"], k["risk_puani"], k["oncelik_onerisi"], onc.etkin_oncelik(k)) == (db.AI_BEKLIYOR, 1, "Mavi", "Mavi")
    gercek(*ara[0])
    db.ai_bekle()
    k = _kayit(no)
    assert (k["risk_puani"], k["oncelik_onerisi"], onc.etkin_oncelik(k)) == (9, "Turuncu", "Turuncu")
    assert onc.G_RISK_PUANI in k["oncelik_gerekcesi"] and k["oncelik_kural_surumu"] == onc.KURAL_SURUMU
    assert ("Öncelik önerisi güncellendi", "Mavi → Turuncu") in [(g["islem"], g["ayrinti"]) for g in db.gecmisi_getir(no)]


def test_yapay_zeka_6_verirse_renk_degismez(temiz_veritabani, yz):
    yz(6)
    k = _kaydet(NOT)
    assert (k["risk_puani"], k["oncelik_onerisi"], onc.etkin_oncelik(k)) == (6, "Mavi", "Mavi")


def test_ek_bilgi_yukseltince_renk_de_yukselir(temiz_veritabani, yz):
    k = _kaydet(NOT)
    yz(8)
    db.ek_bilgi_ekle(k["takip_no"], "Notu yazanı gördüm.")
    db.ai_bekle()
    k = _kayit(k["takip_no"])
    assert (k["risk_puani"], k["oncelik_onerisi"], onc.etkin_oncelik(k)) == (8, "Turuncu", "Turuncu")


@pytest.mark.parametrize("nihai", ["Mavi", "Sarı", "Kırmızı"])
def test_yetkilinin_verdigi_oncelik_degismez(temiz_veritabani, yz, nihai):
    k = _kaydet(NOT)
    db.durum_ve_birim_guncelle(k["takip_no"], k["durum"], k["birim"], "yetkili", nihai_oncelik=nihai)
    yz(9)
    db.ek_bilgi_ekle(k["takip_no"], "Notu yazanı gördüm.")
    db.ai_bekle()
    k = _kayit(k["takip_no"])
    assert (k["risk_puani"], k["nihai_oncelik"], onc.etkin_oncelik(k), k["oncelik_onerisi"]) == (9, nihai, nihai, "Turuncu")


def test_7_puanli_turuncu_acil_eposta_gondermez(temiz_veritabani, yz):
    yz(7)
    k = _kaydet(NOT)
    assert onc.etkin_oncelik(k) == "Turuncu" and eposta_uyari.uyari_turu(k) == ""
    yz(8)
    assert eposta_uyari.uyari_turu(_kaydet(NOT)) == eposta_uyari.ACIL


# ------------------------------------------------------------------ Test modu
def test_yalniz_kural_sayimi_yapay_zeka_renginden_etkilenmez(monkeypatch):
    monkeypatch.setattr(llm_analiz, "analiz_et", lambda *a, **k: llm_analiz.LlmSonuc(9, "", False, "", "sahte:model"))
    s = tm.metni_analiz_et(NOT, FORM, CFG)
    assert (s["bulunan"], s["puan"], s["kural_puani"]) == ("Turuncu", 9, 1)
    o = tm.ozet([{**s, "grup": "A", "beklenen": "Turuncu", "sapma": tm.S_YAKALANDI}])
    assert (o["yakalanan"], o["kural_yakalanan"]) == (1, 0)


@pytest.mark.parametrize("set_no,beklenen", [(1, (20, 4, 5)), (2, (19, 3, 1)), (3, (8, 0, 2))])
def test_uc_sette_one_cikan_sayisi(set_no, beklenen):
    """Yapay zekâ kapalı. Renk değişti ama 'Acil / Öncelikli' listesine giren metin sayısı (ciddi, zararsız, hafif).
    v3.32.3'te (20, 3, 5), (19, 3, 1), (2, 2, 2) idi; v3.34 kurallarıyla değişti."""
    say = dict.fromkeys("ABC", 0)
    for m in tm.metinler(set_no):
        s = tm.metni_analiz_et(m["metin"], m["form"], None)
        say[m["grup"]] += tm.one_cikti(s)
        assert not (s["puan"] >= 7 and s["bulunan"] in ("Mavi", "Sarı"))
        # ozet() içindeki "yalnız kural" sayımı A ve B'de rengi değil kural puanını kullanır; ikisi aynı sonucu vermeli.
        assert m["grup"] == "C" or s["karantina"] or (s["bulunan"] in ("Turuncu", "Kırmızı")) == (s["kural_puani"] >= 7)
    assert tuple(say.values()) == beklenen


def test_surumler_eposta_esigi_ve_sema():
    assert (risk.KURAL_SURUMU, ht.SURUM, eposta_uyari.ACIL_PUAN, db.SEMA_SURUMU) == ("risk-1.4", "2.5", 8, 6)
    assert onc.KURAL_SURUMU == "oncelik-1.1" and tm.GORULMEMIS == set()


def test_yeni_metinler_yedi_dilde():
    assert onc.G_RISK_PUANI in i18n_v3323.METINLER
    try:
        for dil in i18n.LANGUAGES:
            i18n.set_language(dil)
            for m in i18n_v3323.METINLER:
                assert (i18n.translate(m) == m) == (dil == i18n.TR)
    finally:
        i18n.set_language(i18n.TR)
