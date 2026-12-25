"""v3.30: acil bildirimde e-posta uyarısı (SMTP SAHTE, yalnız SENTETİK veri; gerçek sunucuya bağlanılmaz)."""
from __future__ import annotations

import smtplib
import threading
import time
from pathlib import Path

import pytest

import db
import eposta_uyari as eu
import guvenlik
import i18n
import i18n_v330
import llm_analiz as llm

pytest.importorskip("streamlit.testing.v1")
import streamlit as st  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
SIFRE = "abcdefghijklmnop"
AYAR = {"smtp_sunucu": "smtp.gmail.com", "port": 587, "kullanici": "uyari@example.com",
        "uygulama_sifresi": "abcd efgh ijkl mnop", "alicilar": ["rehber@example.com", "mudur@example.com"]}
HESAPLAR = {
    "yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)},
    "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)},
}
ACIL_METIN = "Okul çıkışında bana bıçak gösterdi, çok korkuyorum."


class Sunucu:
    """smtplib.SMTP / SMTP_SSL yerine geçer."""
    def __init__(self):
        self.giden, self.adimlar, self.girisler, self.baglanan = [], [], [], []
        self.baglanti_hatasi = self.giris_hatasi = self.gonderim_hatasi = None
        self.reddedilen, self.kapi = {}, None

    def uret(self, tur):
        s = self

        class Baglanti:
            def __init__(self, host, port, timeout=None, context=None):
                assert timeout and timeout <= 15
                s.baglanan.append((tur, host, port))
                if s.kapi:
                    s.kapi.wait(10)
                if s.baglanti_hatasi:
                    raise s.baglanti_hatasi
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def starttls(self, context=None):
                assert context is not None and context.check_hostname
                s.adimlar.append("tls")
            def login(self, k, p):
                s.adimlar.append("giris"); s.girisler.append((k, p))
                if s.giris_hatasi: raise s.giris_hatasi
            def send_message(self, m):
                if s.gonderim_hatasi: raise s.gonderim_hatasi
                s.giden.append(m)
                return s.reddedilen
        return Baglanti


@pytest.fixture
def smtp(monkeypatch):
    s = Sunucu()
    monkeypatch.setattr(smtplib, "SMTP", s.uret("starttls"))
    monkeypatch.setattr(smtplib, "SMTP_SSL", s.uret("ssl"))
    monkeypatch.delenv("GUVENLI_OKUL_AI_ANAHTAR", raising=False)
    return s


@pytest.fixture
def acik(temiz_veritabani, smtp, monkeypatch):
    monkeypatch.setattr(st, "secrets", {"eposta": dict(AYAR)})
    db.ACIL_KANCASI = eu.kontrol_et
    return smtp


def _bildir(aciklama, jeton="a", **kw):
    t = dict(olay_turu="Diğer", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
             aciklama=aciklama, devam_durumu="Hayır", acil_destek="Hayır")
    t.update(kw)
    return db.anonim_bildirim_ekle((jeton * 48)[:48], **t)["takip_no"]


def _bekle(kosul, sure=5):
    son = time.time() + sure
    while time.time() < son:
        if kosul():
            return True
        time.sleep(0.01)
    return False


def _dur(sure=0.3):
    """Arka plan bitsin; gönderilmemesi gereken bir e-posta varsa ortaya çıksın."""
    eu.bekle(); time.sleep(sure)


# ------------------------------------------------------------- ne zaman gider
@pytest.mark.parametrize("kw", [dict(aciklama=ACIL_METIN), dict(aciklama="Sınıfta huzursuz oluyorum.", acil_destek="Evet")])
def test_acil_bildirimde_eposta_gider(acik, kw):
    _bildir(**kw)
    assert _bekle(lambda: eu.durum_ozeti()["son_basari"])
    assert len(acik.giden) == 1 and acik.adimlar == ["tls", "giris"]
    assert acik.girisler == [("uyari@example.com", SIFRE)]


def test_acil_olmayan_ve_karantinadaki_bildirimde_gitmez(acik):
    _bildir("Sınıfta huzursuz oluyorum.")
    _bildir("asdfgh", "b")
    _dur()
    assert not acik.baglanan


def test_eposta_icerik_sizdirmaz(acik):
    no = _bildir("Ayşe Yılmaz bana bıçak gösterdi, telefonum 0532 111 22 33", olay_turu="Tehdit veya zorlama")
    assert _bekle(lambda: acik.giden)
    m = acik.giden[0]
    ham = m.as_string() + m.get_content() + m["Subject"]
    for gizli in (no, "Ayşe", "bıçak", "0532", "Tehdit", "/10", SIFRE, "Sınıfta"):
        assert gizli not in ham
    assert m["Subject"] == "Acil bir bildirim var" and m["To"] == "rehber@example.com, mudur@example.com"
    g = m.get_content()
    assert "Bildirim inceleme" in g and "https://yanindayim.streamlit.app/" in g and ":00 civarı" in g
    assert not list(m.iter_attachments())


def test_yapay_zekanin_sonradan_yukselttigi_kayitta_gider(acik, monkeypatch):
    monkeypatch.setattr(db, "AI_ARKA_PLAN", True)
    monkeypatch.setenv("GUVENLI_OKUL_AI_SAGLAYICI", "groq")
    monkeypatch.setenv("GUVENLI_OKUL_AI_ANAHTAR", "gsk_SENTETIK_1234567")
    kapi = threading.Event()

    def analiz(*a, **k):
        kapi.wait(10)
        return llm.LlmSonuc(9, "Ciddi bir olay.", False, "", "groq:x")
    monkeypatch.setattr(llm, "analiz_et", analiz)
    _bildir("Sınıfta huzursuz oluyorum.")
    _dur(0.1)
    assert not acik.baglanan
    kapi.set(); db.ai_bekle(10)
    assert _bekle(lambda: len(acik.giden) == 1)


def test_ek_bilgi_acile_cevirirse_gider_ve_ayni_bildirim_iki_kez_haber_vermez(acik, monkeypatch):
    monkeypatch.setattr(eu, "ARALIK_SN", 0)
    monkeypatch.setattr(db, "EK_BEKLEME_SN", 0)
    no = _bildir("Sınıfta huzursuz oluyorum.")
    db.ek_bilgi_ekle(no, "Bana bıçak gösterdi.")
    assert _bekle(lambda: len(acik.giden) == 1)
    db.ek_bilgi_ekle(no, "Yarın yine bıçak getirecekmiş.")
    _dur()
    assert len(acik.giden) == 1


# ------------------------------------------------------------- karantina (v3.30.1)
@pytest.mark.parametrize("kw", [dict(acil_destek="Evet"), dict(devam_durumu="Evet")])
def test_karantinadaki_acil_isaretli_bildirimde_ayri_uyari_gider(acik, kw):
    no = _bildir("asdfgh", **kw)
    assert _bekle(lambda: acik.giden)
    _dur()
    m, = acik.giden
    assert m["Subject"] == "Spam şüphesi: karantinada 1 bildirim var"
    assert "Spam / Karantina" in m.get_content() and "asdfgh" not in m.get_content() and no not in m.as_string()


def test_yapay_zeka_karantinaya_alirsa_isaretli_bildirimde_uyari_gider(acik, monkeypatch):
    """Metinde risk sözcüğü yok, yalnız 'devam ediyor' işaretli; yapay zekâ spam diyor."""
    monkeypatch.setattr(db, "AI_ARKA_PLAN", True)
    monkeypatch.setenv("GUVENLI_OKUL_AI_SAGLAYICI", "groq")
    monkeypatch.setenv("GUVENLI_OKUL_AI_ANAHTAR", "gsk_SENTETIK_1234567")
    monkeypatch.setattr(llm, "analiz_et", lambda *a, **k: llm.LlmSonuc(1, "", True, "Anlamsız.", "groq:x"))
    no = _bildir("mavi kapı uçan patates masa", devam_durumu="Evet")
    db.ai_bekle(10)
    assert next(k for k in db.kayitlari_getir() if k["takip_no"] == no)["spam_durumu"] == "karantina"
    assert _bekle(lambda: acik.giden) and acik.giden[0]["Subject"].startswith("Spam şüphesi")


def test_acil_uyarisi_gittiyse_karantina_icin_ikinci_eposta_gitmez(acik, monkeypatch):
    monkeypatch.setattr(db, "AI_ARKA_PLAN", True)
    monkeypatch.setenv("GUVENLI_OKUL_AI_SAGLAYICI", "groq")
    monkeypatch.setenv("GUVENLI_OKUL_AI_ANAHTAR", "gsk_SENTETIK_1234567")
    kapi = threading.Event()

    def analiz(*a, **k):
        kapi.wait(10)
        return llm.LlmSonuc(1, "", True, "Anlamsız.", "groq:x")
    monkeypatch.setattr(llm, "analiz_et", analiz)
    _bildir("mavi kapı uçan patates masa", acil_destek="Evet")
    assert _bekle(lambda: len(acik.giden) == 1) and acik.giden[0]["Subject"] == "Acil bir bildirim var"
    kapi.set(); db.ai_bekle(10); _dur()
    assert len(acik.giden) == 1


def test_saka_bildirimler_gercek_acil_uyarisini_geciktirmez(acik):
    for h in "abcde":
        _bildir("asdfgh", h, acil_destek="Evet")
    assert _bekle(lambda: len(acik.giden) == 1)
    _bildir(ACIL_METIN, "z")
    assert _bekle(lambda: len(acik.giden) == 2)
    assert [m["Subject"] for m in acik.giden] == ["Spam şüphesi: karantinada 1 bildirim var", "Acil bir bildirim var"]


def test_spam_yagmuru_kutuyu_doldurmaz_tek_toplu_eposta_gider(acik, monkeypatch):
    monkeypatch.setattr(eu, "KARANTINA_ARALIK_SN", 1.5)
    _bildir("asdfgh", "a", acil_destek="Evet")
    assert _bekle(lambda: len(acik.giden) == 1)
    for i in range(12):
        db.anonim_bildirim_ekle(f"{i:048d}", olay_turu="Diğer", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
                                aciklama="asdfgh", devam_durumu="Evet", acil_destek="Evet")
    assert len(acik.giden) == 1
    assert _bekle(lambda: len(acik.giden) == 2)
    _dur(1.7)
    assert [m["Subject"] for m in acik.giden][1:] == ["Spam şüphesi: karantinada 12 bildirim var"]


def test_spam_siniri_saatte_bir(acik):
    _bildir("asdfgh", "a", acil_destek="Evet")
    assert _bekle(lambda: acik.giden)
    _bildir("asdfgh", "b", acil_destek="Evet"); eu.bekle()
    assert 3500 < eu._zamani[eu.KARANTINA] - time.time() <= 3600 and len(acik.giden) == 1


def test_gonderilemeyen_toplu_uyarida_sayi_kaybolmaz(acik, monkeypatch):
    monkeypatch.setattr(eu, "YENIDEN_DENEME_SN", (0.4,))
    acik.baglanti_hatasi = OSError("x")
    _bildir("asdfgh", "a", acil_destek="Evet")
    assert _bekle(lambda: eu.durum_ozeti()["son_hata"])
    _bildir("asdfgh", "b", acil_destek="Evet"); acik.baglanti_hatasi = None
    assert _bekle(lambda: acik.giden) and "karantinada 2 bildirim" in acik.giden[0]["Subject"]


def test_yetkilinin_elle_ayirdigi_kayitta_uyari_yok(acik, monkeypatch):
    db.ACIL_KANCASI = None
    no = _bildir("Sınıfta huzursuz oluyorum.", acil_destek="Evet")
    db.spam_durumu_degistir(no, "karantina", "okul_yonetici")
    eu.kontrol_et(no); _dur()
    assert not acik.baglanan


# ------------------------------------------------------------- hız sınırı
def test_yogun_anda_tek_eposta_gider_kalani_sirada_bekler(acik):
    for h in "abcdefgh":
        _bildir(ACIL_METIN, h)
    assert _bekle(lambda: acik.giden)
    _dur()
    assert len(acik.giden) == 1
    # İlk e-posta çıktıktan sonra gelen bildirim kaybolmaz: süre dolunca gidecek uyarı sırada.
    _bildir(ACIL_METIN, "z"); eu.bekle()
    assert len(acik.giden) == 1 and eu.durum_ozeti()["bekleyen"]
    assert 0 < eu._zamani[eu.ACIL] - time.time() <= eu.ARALIK_SN


def test_arada_gelenler_sure_dolunca_tek_epostada_haber_verilir(acik, monkeypatch):
    monkeypatch.setattr(eu, "ARALIK_SN", 1.0)
    _bildir(ACIL_METIN, "a")
    assert _bekle(lambda: len(acik.giden) == 1)
    for h in "bcd":
        _bildir(ACIL_METIN, h)
    assert _bekle(lambda: len(acik.giden) == 2)
    _dur(1.2)
    assert len(acik.giden) == 2


def test_tek_bildirim_sure_dolsa_da_bir_kez_haber_verir(acik, monkeypatch):
    """v3.30.2: kimse incelemese bile aynı bildirim için e-posta yinelenmez; yeni bildirim için gider."""
    assert eu.ARALIK_SN == 180
    monkeypatch.setattr(eu, "ARALIK_SN", 0.2)
    no = _bildir(ACIL_METIN)
    assert _bekle(lambda: len(acik.giden) == 1)
    _dur(1.0)                          # beş aralık boyu
    for _ in range(3):
        eu.kontrol_et(no)
    _dur()
    assert len(acik.giden) == 1 and not eu.durum_ozeti()["bekleyen"]
    _bildir(ACIL_METIN, "b")
    assert _bekle(lambda: len(acik.giden) == 2)


def test_saatte_bes_acil_epostadan_sonra_ara_uzar(acik, monkeypatch):
    monkeypatch.setattr(eu, "ARALIK_SN", 0)
    for i, h in enumerate("abcde", 1):
        _bildir(ACIL_METIN, h)
        assert _bekle(lambda: len(acik.giden) == i)
    _bildir(ACIL_METIN, "f"); eu.bekle()
    assert 590 < eu._zamani[eu.ACIL] - time.time() <= 600 and len(acik.giden) == 5


# ------------------------------------------------------------- hata kaydı engellemez
def test_eposta_sunucusu_takilsa_da_bildirim_hemen_kaydedilir(acik):
    acik.kapi = threading.Event()
    t = time.time()
    no = _bildir(ACIL_METIN)
    assert time.time() - t < 2 and db.takip_durumu_getir(no)
    acik.kapi.set()


def test_kanca_patlarsa_kayit_yine_olusur(temiz_veritabani, smtp):
    def patla(_no):
        raise RuntimeError("x")
    db.ACIL_KANCASI = patla
    assert db.takip_durumu_getir(_bildir(ACIL_METIN))


def test_gecici_hatada_yeniden_denenir(acik, monkeypatch):
    monkeypatch.setattr(eu, "YENIDEN_DENEME_SN", (0.2, 0.2))
    acik.baglanti_hatasi = TimeoutError("timed out")
    _bildir(ACIL_METIN)
    assert _bekle(lambda: eu.durum_ozeti()["son_hata"] == eu.H_BAGLANTI)
    acik.baglanti_hatasi = None
    assert _bekle(lambda: len(acik.giden) == 1 and eu.durum_ozeti()["son_basari"])
    assert eu.durum_ozeti()["son_hata"] == ""


def test_yeniden_deneme_sinirli(acik, monkeypatch):
    monkeypatch.setattr(eu, "YENIDEN_DENEME_SN", (0.02, 0.02))
    acik.baglanti_hatasi = OSError("x")
    _bildir(ACIL_METIN)
    assert _bekle(lambda: len(acik.baglanan) == 3)
    _dur()
    assert len(acik.baglanan) == 3 and not eu.durum_ozeti()["bekleyen"]


def test_yanlis_sifrede_israr_edilmez_ve_sifre_sizmaz(acik, monkeypatch, capfd):
    monkeypatch.setattr(eu, "YENIDEN_DENEME_SN", (0.02,))
    acik.giris_hatasi = smtplib.SMTPAuthenticationError(535, f"bad {SIFRE} uyari@example.com".encode())
    _bildir(ACIL_METIN)
    assert _bekle(lambda: eu.durum_ozeti()["son_hata"] == eu.H_GIRIS)
    _dur()
    assert len(acik.baglanan) == 1
    out = "".join(capfd.readouterr()) + str(eu.durum_ozeti()) + str(eu._durum) + str(db.denetim_getir())
    assert SIFRE not in out and "abcd efgh" not in out and "uyari@example.com" not in out


def test_bir_alici_reddedilirse_panelde_gorunur(acik):
    acik.reddedilen = {"mudur@example.com": (550, b"yok")}
    _bildir(ACIL_METIN)
    assert _bekle(lambda: eu.durum_ozeti()["son_basari"])
    assert eu.durum_ozeti()["son_hata"] == eu.H_ALICI and len(acik.giden) == 1


# ------------------------------------------------------------- ayarlar
def test_secrets_yoksa_tamamen_pasif(temiz_veritabani, smtp, monkeypatch):
    monkeypatch.setattr(st, "secrets", {})
    db.ACIL_KANCASI = eu.kontrol_et
    _bildir(ACIL_METIN)
    assert not eu._isler and not smtp.baglanan
    d = eu.durum_ozeti()
    assert not d["etkin"] and d["hatali_satir"] == "" and eu.dene() == (False, eu.H_AYAR)


@pytest.mark.parametrize("degisen,satir", [
    ({"uygulama_sifresi": "BURAYA_UYGULAMA_SIFRESI"}, "uygulama_sifresi"), ({"uygulama_sifresi": ""}, "uygulama_sifresi"),
    ({"kullanici": "BURAYA_GMAIL_ADRESI"}, "kullanici"), ({"alicilar": []}, "alicilar"), ({"alicilar": ["x"]}, "alicilar"),
    ({"alicilar": ["a@example.com\nBcc: b@example.com"]}, "alicilar"), ({"alicilar": [f"a{i}@example.com" for i in range(6)]}, "alicilar"),
    ({"port": 25}, "port"), ({"port": "x"}, "port"), ({"site_adresi": "http://x"}, "site_adresi")])
def test_hatali_satir_soylenir_ve_baglanilmaz(temiz_veritabani, smtp, monkeypatch, degisen, satir):
    monkeypatch.setattr(st, "secrets", {"eposta": {**AYAR, **degisen}})
    db.ACIL_KANCASI = eu.kontrol_et
    _bildir(ACIL_METIN); _dur(0.1)
    d = eu.durum_ozeti()
    assert d["hatali_satir"] == satir and not d["etkin"] and not smtp.baglanan


def test_en_az_ayar_yeter_ve_465_dogrudan_sifreli(temiz_veritabani, smtp, monkeypatch):
    b = {"kullanici": "uyari@example.com", "uygulama_sifresi": "abcd\u00a0efgh ijkl mnop", "alicilar": "a@example.com, b@example.com"}
    monkeypatch.setattr(st, "secrets", {"eposta": b})
    c = eu.yapilandirma()
    assert (c["sunucu"], c["port"], c["sifre"], c["alicilar"]) == ("smtp.gmail.com", 587, SIFRE, ["a@example.com", "b@example.com"])
    monkeypatch.setattr(st, "secrets", {"eposta": {**b, "port": 465}})
    assert eu.dene()[0] and smtp.baglanan == [("ssl", "smtp.gmail.com", 465)] and smtp.adimlar == ["giris"]


# ------------------------------------------------------------- Kurucu paneli
def _ac(monkeypatch, rol="kurucu", dil=None, eposta=AYAR, sayfa="Kurucu kontrol paneli"):
    gizli = {"hesaplar": HESAPLAR}
    if eposta:
        gizli["eposta"] = dict(eposta)
    monkeypatch.setattr(st, "secrets", gizli)
    at = AppTest.from_file(APP, default_timeout=60)
    for k, v in {"ana_menu": sayfa, "yonetici_giris": True, "yonetici_rol": rol,
                 "yonetici_adi": HESAPLAR[rol]["username"], "son_etkinlik": time.time(), "giris_zamani": time.time(),
                 **({"dil": dil} if dil else {})}.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception
    return at


def _metin(at):
    return "\n".join(str(getattr(e, "value", "")) for grup in (at.markdown, at.error, at.warning, at.info, at.caption, at.success) for e in grup)


def test_panelde_deneme_dugmesi(temiz_veritabani, smtp, monkeypatch):
    at = _ac(monkeypatch)
    m = _metin(at)
    assert "AÇIK · alıcı sayısı: 2" in m and "e-posta gönderilmedi" in m
    at.button(key="kp_eposta_dene").click(); at.run()
    m = _metin(at)
    assert not at.exception and "Deneme e-postası gönderildi" in m and "Son gönderilen e-posta:" in m
    assert smtp.giden[0]["Subject"].startswith("Deneme") and "denemedir" in smtp.giden[0].get_content()
    assert SIFRE not in m and "example.com" not in m
    assert any("Deneme e-postası gönderildi" in r["islem"] for r in db.denetim_getir())
    at.button(key="kp_eposta_dene").click(); at.run()
    assert len(smtp.giden) == 1 and "yarım dakika" in _metin(at)


def test_panelde_hata_ve_kapali_durumu(temiz_veritabani, smtp, monkeypatch):
    smtp.giris_hatasi = smtplib.SMTPAuthenticationError(535, b"bad")
    at = _ac(monkeypatch)
    at.button(key="kp_eposta_dene").click(); at.run()
    assert "uygulama şifresi kabul edilmedi" in _metin(at) and "Son gönderim başarısız" not in _metin(at)
    at.run()
    assert "Son gönderim başarısız" in _metin(at)
    kapali = _ac(monkeypatch, eposta=None)
    assert "[eposta] bölümü eklenir" in _metin(kapali) and not [b for b in kapali.button if b.key == "kp_eposta_dene"]
    hatali = _ac(monkeypatch, eposta={**AYAR, "alicilar": []})
    assert "`alicilar`" in _metin(hatali)


def test_yonetici_panelinde_gorunmez(temiz_veritabani, smtp, monkeypatch):
    assert "e-posta uyarısı" not in _metin(_ac(monkeypatch, "yonetici", sayfa="Genel bakış"))


def test_uygulama_kancayi_baglar(temiz_veritabani, smtp, monkeypatch):
    _ac(monkeypatch)
    assert db.ACIL_KANCASI is eu.kontrol_et
    _bildir(ACIL_METIN)
    assert _bekle(lambda: len(smtp.giden) == 1)


@pytest.mark.parametrize("i,dil", list(enumerate(i18n_v330.DILLER)))
def test_kart_cevrilir(temiz_veritabani, smtp, monkeypatch, i, dil):
    m = _metin(_ac(monkeypatch, dil=dil))
    for tr in ("Acil bildirimde e-posta uyarısı", "Site son açıldığından beri e-posta gönderilmedi."):
        assert i18n_v330.METINLER[tr][i] in m and tr not in m
    for tr, c in i18n_v330.METINLER.items():
        assert i18n.translate(tr, dil) == c[i]
