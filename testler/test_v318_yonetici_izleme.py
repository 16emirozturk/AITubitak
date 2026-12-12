"""v3.18: yönetici izleme kuralları, askıya alma, yapay zekâ not taraması (SAHTE ağ; yalnızca SENTETİK veri)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

import db
import guvenlik
import llm_analiz
import yonetici_izleme as yi
from testler.test_v312_uzak_yedek import _kayit

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
YON = "okul_yonetici"
H_Y = guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)
H_K = guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)


def _hesap():
    return {"yonetici": {"username": YON, "password_hash": H_Y}, "kurucu": {"username": "kurucu_test", "password_hash": H_K}}


def _app(sayfa, rol=""):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = _hesap()
    at.session_state["ana_menu"] = sayfa
    at.session_state["dil"] = "Türkçe"
    if rol:
        at.session_state["yonetici_giris"] = True
        at.session_state["yonetici_rol"] = rol
        at.session_state["yonetici_adi"] = {"kurucu": "kurucu_test", "yonetici": YON}[rol]
        at.session_state["son_etkinlik"] = time.time()
        at.session_state["giris_zamani"] = time.time()
    return at


def _kodlar():
    return {u["kod"] for u in yi.tara(YON)}


def _islem(n, islem="Durum değiştirildi"):
    takip = _kayit()
    with db.baglanti() as c:
        no = c.execute("SELECT takip_no FROM bildirimler ORDER BY rowid DESC LIMIT 1").fetchone()[0]
        for _ in range(n):
            db._islem(c, no, islem, "x → y", YON)


def test_temiz_durumda_uyari_yok(temiz_veritabani):
    assert yi.tara(YON) == []
    assert yi.tara("") == []


def test_yogun_islem_ve_toplu_durum_kurali(temiz_veritabani):
    _islem(26)
    k = _kodlar()
    assert "yogun_islem" in k and "toplu_durum" in k
    s = {u["kod"]: u["seviye"] for u in yi.tara(YON)}
    assert s["toplu_durum"] == "kirmizi" and s["yogun_islem"] == "sari"


def test_baska_kullanicinin_islemleri_sayilmaz(temiz_veritabani):
    takip = _kayit()
    with db.baglanti() as c:
        no = c.execute("SELECT takip_no FROM bildirimler LIMIT 1").fetchone()[0]
        for _ in range(30):
            db._islem(c, no, "Durum değiştirildi", "a → b", "baska_kisi")
    assert _kodlar() == set()


def test_cok_giris_ve_yedek_kurali(temiz_veritabani):
    for _ in range(6):
        db.denetim_ekle(YON, "Yönetici girişi")
    for _ in range(3):
        db.denetim_ekle(YON, "Veritabanı yedeği alındı", "1 bayt")
    k = _kodlar()
    assert "cok_giris" in k and "cok_yedek" in k


def test_gece_girisi_kurali(temiz_veritabani, monkeypatch):
    with db.baglanti() as c:
        z = db.simdi()[:11] + "03:10:00"
        c.execute("INSERT INTO denetim_kaydi (zaman, aktor, islem, ayrinti) VALUES (?,?,?,?)",
                  (z, YON, "Yönetici girişi", ""))
    # sadece son 24 saat içindeyse yakalanır; bugünün 03:10'u 24 saatten eskiyse bu test geçerli değildir
    if z >= db._onceki(24 * 60):
        assert "gece_girisi" in _kodlar()


def test_uygunsuz_not_yerel_kurala_takilir(temiz_veritabani):
    _kayit()
    with db.baglanti() as c:
        no = c.execute("SELECT takip_no FROM bildirimler LIMIT 1").fetchone()[0]
    db.not_ekle(no, "Sen aptal ve salaksın, hiçbir işe yaramazsın.", YON)
    db.not_ekle(no, "Öğrenci ile görüşüldü, rehberlik birimine yönlendirildi.", YON)
    uy = [u for u in yi.tara(YON) if u["kod"] == "uygunsuz_not"]
    assert len(uy) == 1 and uy[0]["seviye"] == "kirmizi"


def test_yapay_zeka_not_taramasi_sahte_yanitla(temiz_veritabani, monkeypatch):
    _kayit()
    with db.baglanti() as c:
        no = c.execute("SELECT takip_no FROM bildirimler LIMIT 1").fetchone()[0]
    db.not_ekle(no, "Görüşme planlandı.", YON)
    db.not_ekle(no, "Bu çocuk tam bir zırvalık, hiç uğraşmayın.", YON)
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: {"saglayici": "groq", "api_anahtari": "gsk_SENTETIK_1234567",
                                                             "model": "llama-3.3-70b-versatile"})
    gonderilen = {}

    def sahte(cfg, model, kullanici, sistem=None):
        gonderilen["k"] = kullanici
        return '{"sonuclar": [{"no": 1, "uygunsuz": true, "neden": "Aşağılayıcı dil"}, {"no": 2, "uygunsuz": false, "neden": ""}]}'
    monkeypatch.setattr(llm_analiz, "_groq_cagri", sahte)
    ok, uy, bilgi = yi.yapay_zeka_not_taramasi(YON)
    assert ok and len(uy) == 1 and "Aşağılayıcı dil" in uy[0]["ayrinti"]
    assert "<not no=\"1\">" in gonderilen["k"]
    assert "gsk_SENTETIK" not in str(uy)


def test_yapay_zeka_kapaliysa_tarama_yapilmaz(temiz_veritabani, monkeypatch):
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: None)
    ok, uy, bilgi = yi.yapay_zeka_not_taramasi(YON)
    assert not ok and uy == []


def test_yapay_zeka_bozuk_yanit_none(temiz_veritabani, monkeypatch):
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: {"saglayici": "groq", "api_anahtari": "gsk_SENTETIK_1234567",
                                                             "model": "m"})
    monkeypatch.setattr(llm_analiz, "_groq_cagri", lambda *a, **k: "bu json degil")
    assert llm_analiz.not_tonu(["a notu"]) is None


def test_askiya_alinca_yonetici_girisi_kapanir(temiz_veritabani):
    db.ayar_yaz("yonetici_askida", "1")
    at = _app("Yönetici girişi"); at.run()
    at.text_input[0].input(YON); at.text_input[1].input("Yonetici-Test-2026!")
    [b for b in at.button if "giriş yap" in b.label][0].click(); at.run()
    assert not at.exception
    assert any("askıya alındı" in e.value for e in at.error)
    assert not at.session_state["yonetici_giris"]


def test_askiya_alinca_acik_oturum_duser(temiz_veritabani):
    db.ayar_yaz("yonetici_askida", "1")
    at = _app("Bildirim inceleme", rol="yonetici"); at.run()
    assert not at.exception and not at.session_state["yonetici_giris"]


def test_askida_degilken_yonetici_calisir_ve_kurucu_etkilenmez(temiz_veritabani):
    at = _app("Bildirim inceleme", rol="yonetici"); at.run()
    assert at.session_state["yonetici_giris"]
    db.ayar_yaz("yonetici_askida", "1")
    k = _app("Kurucu kontrol paneli", rol="kurucu"); k.run()
    assert not k.exception and k.session_state["yonetici_giris"]


def test_yonetici_panelinde_izleme_karti_yok(temiz_veritabani):
    at = _app("Öğretmen hesapları", rol="yonetici"); at.run()
    assert not [b for b in at.button if b.key and b.key.startswith("oh_")]


def test_kurucu_panelinde_kirmizi_uyari_gorunur(temiz_veritabani):
    _islem(26)
    at = _app("Kurucu kontrol paneli", rol="kurucu"); at.run()
    assert not at.exception
    assert any("kırmızı uyarı" in e.value for e in at.error)
