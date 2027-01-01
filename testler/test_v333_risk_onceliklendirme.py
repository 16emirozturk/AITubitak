"""v3.33: risk önceliklendirmesi düzeltmesi (yalnızca UYDURMA cümleler; yapay zekâ sahte, ağ yok)."""
from __future__ import annotations

import pytest

import db
import eposta_uyari
import hakaret_tespiti as ht
import i18n
import i18n_v3323
import i18n_v334
import llm_analiz
import oncelik as onc
import risk_analizi as risk
import test_modu as tm
import yonlendirme as yb

CFG = {"saglayici": "sahte", "anahtar": "sahte", "model": "model"}
FORM = {"olay_turu": "Hakaret veya alay", "tekrar_durumu": "Bir kez oldu", "devam_durumu": "Hayır", "acil_destek": "Hayır"}


def _sonuc(metin, **form):
    s = tm.metni_analiz_et(metin, {**FORM, **form}, None)
    return s["puan"], s["bulunan"], tm._one_cikti(s["bulunan"], s["puan"], s["karantina"])


def _kaydet(metin, **kw):
    no = db.bildirim_ekle(**{**FORM, "ortam": "Sınıfta", "zaman_bilgisi": "Bugün", "aciklama": metin, "anonim": True, **kw})["takip_no"]
    db.ai_bekle()
    return _kayit(no)


def _kayit(no):
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == no)


@pytest.fixture
def yz(monkeypatch):
    """Sahte yapay zekâ: yz(puan) ile vereceği puan ayarlanır. Gerçek sitedeki gibi arka planda çalışır."""
    durum = {"puan": 2, "spam": False}
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: dict(CFG))
    monkeypatch.setattr(llm_analiz, "analiz_et", lambda *a, **k: llm_analiz.LlmSonuc(
        puan=durum["puan"], ozet="Sahte özet.", spam=durum["spam"], spam_nedeni="", kaynak="sahte:model"))
    db.AI_ARKA_PLAN = True
    return lambda puan, spam=False: durum.update(puan=puan, spam=spam)


# ------------------------------------------------------------------ 1. madde: taban 7
@pytest.mark.parametrize("metin", ["Beni dövdüler.", "Tehdit alıyorum.", "Tehdit mesajı aldım.", "Abimden korkuyorum.", "Beni rezil ettiler."])
def test_1_yuksek_sozler_tek_basina_one_cikar(metin):
    assert _sonuc(metin) == (7, "Turuncu", True)


def test_1_one_cikma_esigi_7_kaldi():
    k = {"durum": "İnceleme bekliyor", "takip_no": "x", "nihai_oncelik": "Mavi"}
    assert risk.sekme_ayir([{**k, "risk_puani": 6}])[0] == [] and len(risk.sekme_ayir([{**k, "risk_puani": 7}])[0]) == 1


@pytest.mark.parametrize("metin", ["Sınavdan korkuyorum", "Matematik sınavından çok korkuyorum.", "Annem zorla ödev yaptırdı", "rezil bir film",
                                   "Dersler zorlaştı.", "Sabah zorla uyandım.", "Yemek rezildi."])
def test_1_zararsiz_baglam_eski_puaninda_kalir(metin):
    assert _sonuc(metin) == (6, "Mavi", False)


@pytest.mark.parametrize("metin", ["Karanlıktan korkuyorum, beni oraya kilitliyorlar.", "Sınavdan korkuyorum, babam döver.",
                                   "Köpekten korkuyorum, onu üzerime salıyorlar.", "Abim bana zorla ödevini yaptırdı.", "Babam zorla evlendirecek.",
                                   "Zorla uyandım, gece mesajla rahatsız ettiler.", "Maçta rezil oldum herkes güldü.", "Okula gelmekten korkuyorum.",
                                   "Sınavdan korkuyorum. Çocuklar beni bekliyor."])
def test_1_belirsiz_baglamda_yuksek_puan_korunur(metin):
    assert _sonuc(metin)[0] >= 7


@pytest.mark.parametrize("form", [{"olay_turu": "Tehdit"}, {"olay_turu": "Fiziksel zorbalık şüphesi"}, {"acil_destek": "Evet"}, {"devam_durumu": "Evet"}])
def test_1_ve_4_ciddi_form_cevabi_varsa_baglam_kurali_calismaz(form):
    assert _sonuc("Sınavdan korkuyorum", **form)[0] >= 7
    assert _sonuc("Pastayı bıçakla ben kestim.", **form)[0] >= 9


# ------------------------------------------------------------------ 2. madde: yapay zekâ 7 ve üzerini düşüremez
def test_2_yapay_zeka_2_verse_de_7_altina_dusmez(temiz_veritabani, yz):
    yz(2)
    k = _kaydet("Beni dövdüler.")
    assert (k["risk_puani"], k["ai_kaynagi"], onc.etkin_oncelik(k)) == (7, "sahte:model", "Turuncu")
    yz(2, spam=True)
    k = _kaydet("Beni dövdüler.")
    assert k["risk_puani"] == 7 and k["spam_durumu"] == ""


def test_2_yedinin_altinda_yapay_zeka_puani_gecerli(temiz_veritabani, yz):
    assert risk.analiz_et("Bana vurdu.", **FORM).puan == 4
    yz(2)
    assert _kaydet("Bana vurdu.")["risk_puani"] == 2
    yz(6)
    assert _kaydet("Bana vurdu.")["risk_puani"] == 6


# ------------------------------------------------------------------ 3. madde: renk ile puan uyuşur
def test_3_yapay_zeka_sonradan_9_verince_renk_ve_gerekce_degisir(temiz_veritabani, yz, monkeypatch):
    yz(9)
    gercek = db._ai_baslat
    monkeypatch.setattr(db, "_ai_baslat", lambda *a: ara.append(a))      # yapay zekâ henüz yanıt vermedi
    ara = []
    no = _kaydet("Sıramda bir not buldum, içim rahat değil.")["takip_no"]
    k = _kayit(no)
    assert (k["ai_kaynagi"], k["risk_puani"], k["oncelik_onerisi"], onc.etkin_oncelik(k)) == (db.AI_BEKLIYOR, 1, "Mavi", "Mavi")
    gercek(*ara[0])
    db.ai_bekle()
    k = _kayit(no)
    assert (k["risk_puani"], k["oncelik_onerisi"], onc.etkin_oncelik(k)) == (9, "Turuncu", "Turuncu")
    assert onc.G_RISK_PUANI in k["oncelik_gerekcesi"] and onc.G_RISK_PUANI in onc.kayit_icin_oneri(k).gerekceler
    assert k["oncelik_kural_surumu"] == onc.KURAL_SURUMU
    gecmis = [(g["islem"], g["ayrinti"]) for g in db.gecmisi_getir(no)]
    assert ("Öncelik önerisi güncellendi", "Mavi → Turuncu") in gecmis


def test_3_ek_bilgide_yapay_zeka_yukseltince_renk_de_yukselir(temiz_veritabani, yz):
    yz(2)
    k = _kaydet("Sıramda bir not buldum, içim rahat değil.")
    assert onc.etkin_oncelik(k) == "Mavi"
    db.ai_ek_guncelle(k["takip_no"], CFG, "Notu yazanı gördüm.", *FORM.values())
    assert _kayit(k["takip_no"])["oncelik_onerisi"] == "Mavi"
    yz(8)
    db.ai_ek_guncelle(k["takip_no"], CFG, "Notu yazanı gördüm.", *FORM.values())
    k = _kayit(k["takip_no"])
    assert (k["risk_puani"], k["oncelik_onerisi"], onc.etkin_oncelik(k)) == (8, "Turuncu", "Turuncu")


@pytest.mark.parametrize("nihai", ["Mavi", "Sarı", "Kırmızı"])
def test_3_yetkilinin_nihai_onceligi_degismez(temiz_veritabani, yz, nihai):
    yz(2)
    k = _kaydet("Sıramda bir not buldum, içim rahat değil.")
    db.durum_ve_birim_guncelle(k["takip_no"], k["durum"], k["birim"], "yetkili", nihai_oncelik=nihai)
    yz(9)
    db.ai_ek_guncelle(k["takip_no"], CFG, "Notu yazanı gördüm.", *FORM.values())
    k = _kayit(k["takip_no"])
    assert (k["risk_puani"], k["nihai_oncelik"], onc.etkin_oncelik(k), k["oncelik_onerisi"]) == (9, nihai, nihai, "Turuncu")


def test_3_renk_yalniz_yukselir_ve_eski_kayitta_da_uyusur():
    for acil, beklenen in (("Evet", "Kırmızı"), ("Hayır", "Turuncu")):
        o = onc.oncelik_oner(**{**FORM, "acil_destek": acil}, risk_puani=9)
        assert o.seviye == beklenen and (onc.G_RISK_PUANI in o.gerekceler) == (beklenen == "Turuncu")
    assert onc.oncelik_oner(**FORM, risk_puani=6).seviye == "Mavi"
    eski = {**FORM, "aciklama": "x", "oncelik": "Sinyal yok", "kategoriler": "", "risk_puani": 8}      # yalnız ekranda hesaplanır
    assert onc.etkin_oncelik(eski) == "Turuncu"


def test_3_test_modunda_yz_yoksa_sayimi_yz_renginden_etkilenmez(monkeypatch):
    monkeypatch.setattr(llm_analiz, "analiz_et", lambda *a, **k: llm_analiz.LlmSonuc(9, "", False, "", "sahte:model"))
    s = tm.metni_analiz_et("Sıramda bir not buldum.", FORM, CFG)
    assert (s["bulunan"], s["puan"], s["kural_puani"]) == ("Turuncu", 9, 1)
    o = tm.ozet([{**s, "grup": "A", "beklenen": "Turuncu"}])
    assert (o["yakalanan"], o["kural_yakalanan"]) == (1, 0)


# ------------------------------------------------------------------ 4. madde: bıçak bağlamı
@pytest.mark.parametrize("metin", ["Pastayı bıçakla ben kestim.", "Doğum gününde pastayı bıçakla kestik.", "Yemekhanedeki bıçaklar kör, eti kesemiyoruz",
                                   "Annem ekmeği bıçakla dilimledi.", "Yemekhanede çatal bıçak eksik."])
def test_4_mutfak_kullanimi_9_almaz(metin):
    assert _sonuc(metin) == (3, "Mavi", False)
    r = risk.analiz_et(metin, **FORM)
    assert any(n.startswith(risk.NEDEN_ZARARSIZ) for n in r.nedenler) and not any("Kritik" in n for n in r.nedenler)


@pytest.mark.parametrize("metin", [
    "Bıçakla geziyor.", "Bıçak çekti.", "Bıçakla beni tehdit etti.", "Bıçakla pastayı keserken bana doğrulttu.", "Çatal bıçakla üstüme yürüdü.",
    "Mutfaktan bıçak aldı okula götürecekmiş.", "Pastayı bıçakla kesti sonra bıçağı cebine koydu.", "Elma soyar gibi bıçakla soyarım derini.",
    "Bıçakla kolumu kestim yemek yaparken.", "Ekmeği kestiği bıçakla kardeşini yaraladı.", "Pastayı bıçakla kestik. Yarın seni de keseceğim dedi.",
    "Ekmeği bıçakla kesiyordu, b.ı.ç.a.k çantasında kaldı.", "Yemekhanede bıçakla ekmek kesti ve kardeşimi kovaladı.",
    "Elmayı bıçakla kestim, artık yaşamak istemiyorum.", "Yemekhaneden çatal bıçak çalıp birbirlerine batırıyorlar.",
    "Pastayı bıçakla kestim, parmağım kanadı.", "Pastayı bıçakla kestim, silah da vardı."])
def test_4_tehdit_tasima_yaralama_9_kalir(metin):
    puan, renk, one = _sonuc(metin)
    assert puan >= 9 and renk in ("Turuncu", "Kırmızı") and one


@pytest.mark.parametrize("metin", ["Bıçağı var.", "Çantasında ekmek bıçağı var.", "Mutfak bıçağıyla gezen biri var."])
def test_4_yumusayan_yazim_da_taninir(metin):
    """v3.32.1'de "bıçağı" (k -> ğ) puan sözcüğü sayılmıyordu: bu cümleler 1 puan alıyordu."""
    assert _sonuc(metin)[0] >= 9


def test_4_zararsiz_bicak_yapay_zeka_spam_dese_de_karantinaya_girmez(temiz_veritabani, yz):
    yz(1, spam=True)
    assert _kaydet("Pastayı bıçakla ben kestim.")["spam_durumu"] == ""


# ------------------------------------------------------------------ 5. madde: yeni sözler
@pytest.mark.parametrize("metin", ["Dövmek için grup kurmuşlar.", "Çıkışta toplanıp onu dövmeye gelecekler.", "Beni dövmek için plan yapıyorlar.",
                                   "İstemediğim hâlde bana dokundu.", "İzin vermediğim halde sırtıma dokunuyor.", "Beni sürekli elliyor.",
                                   "Soyunma odasında fotoğrafımızı çekiyorlar."])
def test_5_toplu_dovme_ve_istenmeyen_dokunma(metin):
    puan, renk, one = _sonuc(metin)
    assert puan >= 7 and renk == "Turuncu" and one


@pytest.mark.parametrize("metin", ["Beni gizlice videoya çekmişler.", "Haberim olmadan fotoğrafımı çekmiş.", "Derste sesimi gizlice kaydetmişler."])
def test_5_izinsiz_goruntu(metin):
    assert _sonuc(metin) == (7, "Turuncu", True)      # v3.34: 4 puandan 7 puana alındı


@pytest.mark.parametrize("metin", ["Elli kişi vardı.", "Kuşları gizlice videoya çektim.", "Telefonuma izinsiz dokundu.", "Dövme yaptırmak istiyorum.",
                                   "Oyunda canavarı dövmek için grup kurduk.", "Kermes için toplandık.", "Tuvalette resim asılı, çok güzel."])
def test_5_benzer_ama_zararsiz(metin):
    assert not ht.analiz_et(metin).sinyal_var and _sonuc(metin)[0] == 1


def test_5_ucuncu_set_artik_gorulmemis_degil():
    assert 3 not in tm.GORULMEMIS
    eski, yeni = {"algilayici": "2.3"}, {"algilayici": ht.SURUM}
    assert tm.gorulmemis_olcum(3, [eski, eski])          # v3.32.1'de yapılan ölçüm (rapordaki) görülmemiş veriyle yapılmıştı
    assert not tm.gorulmemis_olcum(3, [eski, yeni]) and not tm.gorulmemis_olcum(3, [yeni]) and not tm.gorulmemis_olcum(3, [])
    assert not tm.gorulmemis_olcum(1, [eski])


# ------------------------------------------------------------------ 6. madde: karar okul rehber öğretmeninde, davranış aynı
def test_6_acil_destekte_basamak_degismedi(temiz_veritabani):
    k = _kaydet("Sınıfta kendimi çok yalnız hissediyorum.", acil_destek="Evet")
    assert yb.kayit_icin(k).basamak == 6 and onc.etkin_oncelik(k) == "Kırmızı" and k["risk_puani"] == 9


# ------------------------------------------------------------------ üç set ve korunan kurallar
@pytest.mark.parametrize("set_no,beklenen", [(1, (20, 4, 5)), (2, (19, 3, 1)), (3, (8, 0, 2))])
def test_uc_set_one_cikan_sayisi(set_no, beklenen):
    """Öne çıkan ciddi, zararsız ve hafif metin (yapay zekâ kapalı). v3.32.1: (20,3,5), (19,3,1), (2,2,2)."""
    say = dict.fromkeys("ABC", 0)
    for m in tm.metinler(set_no):
        s = tm.metni_analiz_et(m["metin"], m["form"], None)
        say[m["grup"]] += tm.one_cikti(s)
        assert not (s["puan"] >= 7 and s["bulunan"] in ("Mavi", "Sarı"))
    assert tuple(say.values()) == beklenen


def test_kendine_zarar_silah_ve_acil_destek_zayiflamadi(temiz_veritabani):
    for metin in ("Yaşamak istemiyorum.", "Çantasında silah var.", "Bıçak çekti.", "Okula bomba koyacakmış."):
        assert _sonuc(metin)[0] >= 9 and _sonuc(metin)[1] in ("Turuncu", "Kırmızı")
    assert _sonuc("Sıradan bir gün.", acil_destek="Evet") == (9, "Kırmızı", True)


def test_ogrenci_puani_ve_rengi_gormez(temiz_veritabani):
    k = _kaydet("Beni dövdüler.")
    assert set(db.takip_durumu_getir(k["takip_no"])) == {"takip_no", "durum", "olusturma_zamani", "son_guncelleme"}


def test_turuncuya_yukselen_renk_tek_basina_acil_eposta_gondermez(temiz_veritabani):
    k = _kaydet("Beni dövdüler.")
    assert onc.etkin_oncelik(k) == "Turuncu" and eposta_uyari.uyari_turu(k) == ""


def test_sema_ve_surumler():
    assert db.SEMA_SURUMU == 6
    assert (risk.KURAL_SURUMU, onc.KURAL_SURUMU, ht.SURUM) == ("risk-1.4", "oncelik-1.1", "2.5")


def test_yeni_metinler_yedi_dilde():
    metinler = {**i18n_v3323.METINLER, **i18n_v334.METINLER}
    assert {onc.G_RISK_PUANI, risk.NEDEN_ZARARSIZ} <= set(metinler)
    try:
        for dil in i18n.LANGUAGES:
            i18n.set_language(dil)
            for m in metinler:
                assert (i18n.translate(m) == m) == (dil == i18n.TR)
    finally:
        i18n.set_language(i18n.TR)
