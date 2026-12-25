"""v3.29: dış denetim listesinden doğrulanan bulguların düzeltmeleri (AĞ SAHTE, yalnız SENTETİK veri)."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import pytest

import db
import ek_sayfalar
import guvenlik
import hakaret_tespiti as ht
import i18n
import llm_analiz as llm
import risk_analizi as risk

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
HESAPLAR = {
    "yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)},
    "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)},
}
CFG = {"saglayici": "groq", "api_anahtari": "gsk_SENTETIK_1234567", "model": "openai/gpt-oss-120b"}


def _yanit(puan=5, spam=False, ozet="Örnek özet."):
    return {"choices": [{"message": {"content": json.dumps({"risk_puani": puan, "ozet": ozet, "spam": spam, "spam_nedeni": ""})}}]}


@pytest.fixture
def groq(monkeypatch):
    """Sahte Groq: hatalar[model] = hata metni; giden gövdeleri kaydeder."""
    monkeypatch.setenv("GUVENLI_OKUL_AI_SAGLAYICI", "groq")
    monkeypatch.setenv("GUVENLI_OKUL_AI_ANAHTAR", "gsk_SENTETIK_1234567")
    monkeypatch.delenv("GUVENLI_OKUL_AI_MODEL", raising=False)
    llm._durum.update(hata=0, engel_bitis=0.0, son_hata=""); llm._tercih.clear()

    class S:
        hatalar: dict = {}
        yanit = _yanit()
        giden: list = []
    s = S(); s.hatalar, s.giden = {}, []

    def sahte(url, basliklar, govde, z):
        s.giden.append(govde)
        if govde["model"] in s.hatalar:
            raise RuntimeError(s.hatalar[govde["model"]])
        return s.yanit
    monkeypatch.setattr(llm, "_http_cagri", sahte)
    yield s
    llm._tercih.clear()


def _bildir(aciklama, jeton="a" * 48, **kw):
    t = dict(olay_turu="Diğer", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
             aciklama=aciklama, devam_durumu="Hayır", acil_destek="Hayır")
    t.update(kw)
    return db.anonim_bildirim_ekle(jeton, **t)["takip_no"]


def _k(no):
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == no)


# ------------------------------------------------------------- madde 1: model
def test_kapanan_model_secretsta_kalsa_da_kullanilmaz(monkeypatch, groq):
    monkeypatch.setenv("GUVENLI_OKUL_AI_MODEL", "llama-3.3-70b-versatile")
    cfg = llm.yapilandirma()
    assert cfg["model"] == "openai/gpt-oss-120b"
    assert not set(llm.model_zinciri(cfg)) & llm.KAPANAN_MODELLER


@pytest.mark.parametrize("hata", ["HTTP 400: The model `x` has been decommissioned and is no longer supported.",
                                  "HTTP 404: The model `x` does not exist or you do not have access to it.",
                                  "HTTP 400: Failed to generate JSON. Please adjust your prompt.",
                                  "HTTP 413: Request too large for model"])
def test_model_hatasinda_siradaki_model_denenir(groq, hata):
    groq.hatalar = {"openai/gpt-oss-120b": hata}
    s = llm.analiz_et("Sınıfta alay ediyorlar.", cfg=CFG)
    assert s and s.kaynak == "groq:openai/gpt-oss-20b"


def test_anahtar_hatasinda_diger_modeller_denenmez(groq):
    groq.hatalar = {"openai/gpt-oss-120b": "HTTP 401: Invalid API Key"}
    assert llm.analiz_et("Sınıfta alay ediyorlar.", cfg=CFG) is None and len(groq.giden) == 1


def test_gpt_oss_dusunme_ayarlari(groq):
    llm.analiz_et("Sınıfta alay ediyorlar.", cfg=CFG)
    assert groq.giden[0]["reasoning_effort"] == "low" and groq.giden[0]["include_reasoning"] is False
    assert "reasoning_format" not in groq.giden[0]
    groq.hatalar = {"openai/gpt-oss-120b": "HTTP 429: x", "openai/gpt-oss-20b": "HTTP 429: x"}
    llm.analiz_et("Sınıfta alay ediyorlar.", cfg=CFG)
    assert "reasoning_effort" not in groq.giden[-1]          # yalnız gpt-oss modellerine gönderilir


def test_gecici_kota_yedek_modeli_kalici_yapmaz_ve_devreyi_kesmez(groq):
    groq.hatalar = {"openai/gpt-oss-120b": "HTTP 429: Rate limit reached"}
    assert llm.analiz_et("Sınıfta alay ediyorlar.", cfg=CFG).kaynak.endswith("gpt-oss-20b")
    groq.hatalar = {}
    assert llm.analiz_et("Sınıfta alay ediyorlar.", cfg=CFG).kaynak.endswith("gpt-oss-120b")
    groq.hatalar = {m: "HTTP 429: Rate limit reached" for m in llm.model_zinciri(CFG)}
    for _ in range(5):
        assert llm.analiz_et("Sınıfta alay ediyorlar.", cfg=CFG) is None
        assert llm.son_cagri_kotaya_takildi()
    assert llm._durum["engel_bitis"] == 0.0


def test_kota_dolunca_arka_planda_yeniden_denenir(temiz_veritabani, groq, monkeypatch):
    monkeypatch.setattr(db, "AI_ARKA_PLAN", True)
    beklemeler = []

    def uyu(sn):
        beklemeler.append(sn); groq.hatalar = {}
    monkeypatch.setattr(db.time, "sleep", uyu)
    groq.hatalar = {m: "HTTP 429: Rate limit reached" for m in llm.model_zinciri(CFG)}
    no = _bildir("Sınıfta bir sorun yaşıyorum ve çok üzgünüm.")
    db.ai_bekle(15)
    assert beklemeler == [db.AI_KOTA_BEKLEME_SN[0]] and _k(no)["ai_kaynagi"] == "groq:openai/gpt-oss-120b"


def test_kota_disi_hatada_beklenmez(temiz_veritabani, groq, monkeypatch):
    monkeypatch.setattr(db, "AI_ARKA_PLAN", True)
    monkeypatch.setattr(db.time, "sleep", lambda sn: pytest.fail("beklememeliydi"))
    groq.hatalar = {"openai/gpt-oss-120b": "HTTP 401: Invalid API Key"}
    no = _bildir("Sınıfta bir sorun yaşıyorum ve çok üzgünüm.")
    db.ai_bekle(15)
    assert _k(no)["ai_kaynagi"] == ""


# ------------------------------------------------- madde 2, 4, 5: kısa metin, sözlük, deyim
@pytest.mark.parametrize("metin", ["Beni dövdüler", "dövdüler", "Vurdular", "lakap taktılar", "dalga geçtiler",
                                   "saçımı çektiler", "çok kötüyüm", "Deneme sınavında çantamı aldılar", "ضربوني", "Meni döyürlər"])
def test_kisa_gercek_bildirim_karantinaya_girmez(metin):
    assert not risk.analiz_et(metin).spam


@pytest.mark.parametrize("metin", ["asdfgh", "123123", "...", "aaaaaa", "test", "bu bir deneme", "sdfghjk", "abc"])
def test_anlamsiz_metin_yine_karantinada(metin):
    assert risk.analiz_et(metin).spam


@pytest.mark.parametrize("metin,kategori", [("Beni dövdüler", "fiziksel"), ("Bana vurdular", "fiziksel"), ("Lakap taktılar", "hakaret"),
                                            ("Beni dışladılar", "dışlama"), ("Paramı aldılar", "tehdit"), ("Tehdit etti", "tehdit"),
                                            ("Bana bıçak gösterdi", "acil")])
def test_olmus_olay_sinyal_verir(metin, kategori):
    a = ht.analiz_et(metin)
    assert kategori in a.kategoriler and risk.analiz_et(metin).puan >= 3


@pytest.mark.parametrize("metin", ["Bomba gibi bir maç oldu", "Bugün hava bıçak gibi soğuk", "Durum bıçak sırtında",
                                   "O benim silah arkadaşım", "Matematikte zorlanıyorum", "Projemizi vurgu yaparak anlattık"])
def test_deyim_yanlis_alarm_vermez(metin):
    assert risk.analiz_et(metin).puan <= 3 and not ht.analiz_et(metin).sinyal_var


@pytest.mark.parametrize("metin", ["Bomba gibi maçtı ama çantasında bıçak var", "Okula bomba koyacaklarmış", "Çantasında bomba var",
                                   "Bıçak gibi soğuktu, bana silah gösterdi", "bomba gibi patlatacağım okulu"])
def test_deyim_gercek_tehlikeyi_gizlemez(metin):
    assert risk.analiz_et(metin).puan >= 9


def test_deyimde_yapay_zeka_puani_gecerli_olur():
    r = risk.analiz_et("Bomba gibi bir maç oldu", llm=llm.LlmSonuc(1, "Maç anlatılıyor.", False, "", "groq:x"))
    assert r.puan == 1


# ------------------------------------------------------------- madde 18: yabancı dil
@pytest.mark.parametrize("metin", ["They hit me every day after school", "he has a knife", "Ich habe Angst und sie schlagen mich",
                                   "Il m'a frappé dans la cour avec des amis", "ضربوني في المدرسة", "Məni hər gün döyürlər"])
def test_yabanci_metin_dusuk_risk_sayilmaz(metin):
    r = risk.analiz_et(metin)
    assert r.puan >= 4 and not r.spam and risk.NEDEN_YABANCI in r.nedenler


@pytest.mark.parametrize("metin", ["Bugün matematik sınavı vardı, çok çalıştım.", "Arkadaşım en iyi notu aldı, o da sevindi.",
                                   "Hal ve hareketleri beni üzüyor", "9/A sınıfı fen laboratuvarına gitti."])
def test_turkce_metin_yabanci_sayilmaz(metin):
    assert not risk.yabanci_metin_mi(metin)


# ------------------------------------------------------------- madde 6: ek bilgi
def test_ek_bilgi_yapay_zekaya_gider_ve_puani_yukseltir(temiz_veritabani, groq):
    groq.yanit = _yanit(2)
    no = _bildir("Sınıfta huzursuz oluyorum.")
    once = _k(no)["risk_puani"]
    groq.yanit = _yanit(9, ozet="Öğrenci ciddi bir olay anlatıyor.")
    db.ek_bilgi_ekle(no, "Dün servis şoförü beni eve bırakmadı, telefonum 0532 111 22 33")
    gonderilen = groq.giden[-1]["messages"][1]["content"]
    assert "servis şoförü" in gonderilen and "huzursuz" in gonderilen and "0532" not in gonderilen and no not in gonderilen
    k = _k(no)
    assert once < 7 and k["risk_puani"] == 9 and k["ai_ozet"] == "Öğrenci ciddi bir olay anlatıyor."


def test_ek_bilgi_puani_dusuremez_ve_karantinaya_almaz(temiz_veritabani, groq):
    groq.yanit = _yanit(8)
    no = _bildir("Sınıfta huzursuz oluyorum.")
    groq.yanit = _yanit(1, spam=True)
    db.ek_bilgi_ekle(no, "Ek olarak bunu da yazayım istedim.")
    assert _k(no)["risk_puani"] == 8 and _k(no)["spam_durumu"] == ""


def test_yapay_zeka_kapaliyken_ek_bilgi_calisir(temiz_veritabani, monkeypatch):
    monkeypatch.delenv("GUVENLI_OKUL_AI_ANAHTAR", raising=False)
    no = _bildir("Sınıfta huzursuz oluyorum.")
    assert db.ek_bilgi_ekle(no, "Beni dövdüler.")["adet"] == 1 and _k(no)["risk_puani"] >= 6


def test_gec_gelen_ilk_analiz_ek_bilginin_puanini_dusurmez(temiz_veritabani, groq, monkeypatch):
    kapi, asil = threading.Event(), llm._http_cagri
    monkeypatch.setattr(db, "AI_ARKA_PLAN", True)

    def sahte(url, b, govde, z):
        if "sonradan eklediği" not in govde["messages"][1]["content"]:
            kapi.wait(10)
        return asil(url, b, govde, z)
    monkeypatch.setattr(llm, "_http_cagri", sahte)
    groq.yanit = _yanit(2)
    no = _bildir("Sınıfta huzursuz oluyorum.")
    db.ek_bilgi_ekle(no, "Bana bıçak gösterdi.")
    assert _k(no)["risk_puani"] >= 9
    kapi.set(); db.ai_bekle(15)
    assert _k(no)["risk_puani"] >= 9 and _k(no)["ai_kaynagi"].startswith("groq:")


# ------------------------------------------------- madde 11, 12: metinler
def test_github_yedegi_yalniz_aciksa_aydinlatmada_yazar(monkeypatch):
    import uzak_yedek
    monkeypatch.setattr(uzak_yedek, "etkin_mi", lambda: False)
    assert "GitHub" not in ek_sayfalar.aydinlatma_metni()[0]
    monkeypatch.setattr(uzak_yedek, "etkin_mi", lambda: True)
    assert "GitHub" in ek_sayfalar.aydinlatma_metni()[0]


def _ac(monkeypatch, sayfa, rol="", son_etkinlik=None, dil=None):
    import streamlit as st
    monkeypatch.setattr(st, "secrets", {"hesaplar": HESAPLAR})
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["ana_menu"] = sayfa
    if dil:
        at.session_state["dil"] = dil
    if rol:
        at.session_state["yonetici_giris"] = True
        at.session_state["yonetici_rol"] = rol
        at.session_state["yonetici_adi"] = HESAPLAR[rol]["username"]
        at.session_state["son_etkinlik"] = son_etkinlik or time.time()
        at.session_state["giris_zamani"] = time.time()
    at.run()
    assert not at.exception
    return at


def _metin(at):
    return "\n".join(str(getattr(e, "value", "")) for grup in (at.markdown, at.error, at.warning, at.info, at.caption) for e in grup)


def test_kurucu_girisi_yedegi_acikca_yazar(temiz_veritabani, monkeypatch):
    m = _metin(_ac(monkeypatch, "Kurucu girişi"))
    assert "ayrıntılarını göremez" not in m and "yedek dosyası bildirimleri de içerir" in m.replace("&#x27;", "'")


@pytest.mark.parametrize("dil", [d for d in i18n.LANGUAGES if d != i18n.TR])
def test_aydinlatma_metni_cevrilir(dil):
    metin = i18n.translate(ek_sayfalar.aydinlatma_metni()[0], dil)
    assert "sonradan eklenen bilgi dahil" not in metin and "Groq" in metin


# ------------------------------------------------- madde 3, 19, 21: ekranlar
def _acil_kayit_ek():
    """Öncelik önerisi Mavi/Sarı kalan ama risk puanı 9 olan kayıt (yapay zekâ yükseltmiş gibi)."""
    no = _bildir("Sınıfta huzursuz oluyorum.")
    with db.baglanti() as c:
        c.execute("UPDATE bildirimler SET risk_puani = 9, ai_kaynagi = 'groq:x' WHERE takip_no = ?", (no,))
    return no


def test_ozet_yapay_zekanin_yukselttigi_kaydi_sayar(temiz_veritabani, monkeypatch):
    _acil_kayit_ek()
    at = _ac(monkeypatch, "Genel bakış", "yonetici")
    assert [m.value for m in at.metric if m.label == "Açık acil/öncelikli"] == ["1"]


def test_acil_serit_her_yonetici_sayfasinda_ama_kurucu_ve_ziyaretcide_yok(temiz_veritabani, monkeypatch):
    no = _acil_kayit_ek()
    serit = "acil veya öncelikli bildirim henüz incelenmedi"
    at = _ac(monkeypatch, "Yardım merkezi", "yonetici")
    hata = "\n".join(e.value for e in at.error)
    assert serit in hata and no not in hata
    assert serit not in _metin(_ac(monkeypatch, "Yardım merkezi", "kurucu"))
    assert serit not in _metin(_ac(monkeypatch, "Yardım merkezi"))
    at.button(key="acil_serit_git").click(); at.run()
    assert at.session_state["ana_menu"] == "Bildirim inceleme" and not at.exception
    db.durum_ve_birim_guncelle(no, "İnceleniyor", "Rehberlik birimi", "okul_yonetici")
    assert serit not in _metin(_ac(monkeypatch, "Yardım merkezi", "yonetici"))


def test_ziyaretci_menusu_kilitli_sayfalari_gostermez(temiz_veritabani, monkeypatch):
    adlar = {b.key[4:] for b in _ac(monkeypatch, "Genel bakış").button if (b.key or "").startswith("nav_")}
    assert not adlar & set(guvenlik.KORUMALI_SAYFALAR)
    assert {"Yeni bildirim", "Bildirim sorgula", "Yönetici girişi", "Kurucu girişi", "Gizlilik ve KVKK"} <= adlar
    acik = {b.key[4:] for b in _ac(monkeypatch, "Genel bakış", "yonetici").button if (b.key or "").startswith("nav_")}
    assert "Bildirim inceleme" in acik


def test_form_7_24_izlenmedigini_soyler(temiz_veritabani, monkeypatch):
    assert any("7/24 izlenmez" in w.value for w in _ac(monkeypatch, "Yeni bildirim").warning)
