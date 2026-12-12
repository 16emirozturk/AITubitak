"""v3.21: yönetici izleme anlamsız not/önleyici çalışma kaydını yakalar (SENTETİK veri; sahte yapay zekâ)."""
from __future__ import annotations

import pytest

import db
import llm_analiz
import yonetici_izleme as yi
from testler.test_v312_uzak_yedek import _kayit

YON = "ogretmen1"


def _calisma(baslik, sorumlu, birim, aciklama="", olusturan=YON):
    z = db.simdi()
    with db.baglanti() as c:
        c.execute("INSERT INTO onleyici_calismalar (baslik, aciklama, sorumlu_kisi, sorumlu_birim, planlanan_tarih, durum, "
                  "olusturan, olusturma_zamani, guncelleme_zamani) VALUES (?,?,?,?,?,?,?,?,?)",
                  (baslik, aciklama, sorumlu, birim, z[:10], "Planlandı", olusturan, z, z))


@pytest.mark.parametrize("metin", ["Hdshhaa", "Dhhshha", "Fjcjcjcj", "asdasdasd", "qwerty kjhgf", "kjhgfdsa"])
def test_anlamsiz_metinler_yakalanir(metin):
    assert yi.anlamsiz_mi(metin)


@pytest.mark.parametrize("metin", [
    "Siber zorbalık farkındalık semineri", "Rehberlik servisi", "Ayşe Yılmaz", "MEB", "Schmidt", "Müdür yardımcısı",
    "Öğrenci ile görüşüldü, rehberliğe yönlendirildi.", "Eğitimcilerinden", "9. sınıflar", "Psikolojik danışman", "", "ab",
])
def test_normal_metinler_yanlis_alarm_vermez(metin):
    assert not yi.anlamsiz_mi(metin)


def test_anlamsiz_calisma_kaydi_uyari_uretir(temiz_veritabani):
    _calisma("Hdshhaa", "Dhhshha", "Fjcjcjcj")
    uy = [u for u in yi.tara(YON) if u["kod"] == "anlamsiz_calisma"]
    assert len(uy) == 1 and uy[0]["seviye"] == "kirmizi" and "çalışma no" in uy[0]["ayrinti"]


def test_gercek_calisma_kaydi_uyari_uretmez(temiz_veritabani):
    _calisma("Siber zorbalık semineri", "Ayşe Yılmaz", "Rehberlik servisi", "9. sınıflara yönelik farkındalık çalışması.")
    assert not [u for u in yi.tara(YON) if u["kod"] == "anlamsiz_calisma"]


def test_baska_hesabin_calismasi_sayilmaz(temiz_veritabani):
    _calisma("Hdshhaa", "Dhhshha", "Fjcjcjcj", olusturan="ogretmen2")
    assert not [u for u in yi.tara(YON) if u["kod"] == "anlamsiz_calisma"]
    assert [u for u in yi.tara("ogretmen2") if u["kod"] == "anlamsiz_calisma"]


def test_anlamsiz_not_uyari_uretir(temiz_veritabani):
    _kayit()
    with db.baglanti() as c:
        no = c.execute("SELECT takip_no FROM bildirimler LIMIT 1").fetchone()[0]
    db.not_ekle(no, "asdasd hdshhaa jkljkl", YON)
    assert [u for u in yi.tara(YON) if u["kod"] == "anlamsiz_not"]


def test_yapay_zeka_taramasi_calisma_kaydini_da_gonderir(temiz_veritabani, monkeypatch):
    _calisma("Hdshhaa", "Dhhshha", "Fjcjcjcj")
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: {"saglayici": "groq", "api_anahtari": "gsk_SENTETIK_1234567", "model": "m"})
    gonderilen = {}

    def sahte(cfg, model, kullanici, sistem=None):
        gonderilen["k"] = kullanici
        return '{"sonuclar": [{"no": 1, "uygunsuz": true, "neden": "Anlamsız karakter yığını"}]}'
    monkeypatch.setattr(llm_analiz, "_groq_cagri", sahte)
    ok, uy, bilgi = yi.yapay_zeka_not_taramasi(YON)
    assert ok and len(uy) == 1 and "çalışma no" in uy[0]["ayrinti"] and "Anlamsız karakter" in uy[0]["ayrinti"]
    assert "Önleyici çalışma kaydı" in gonderilen["k"] and "Hdshhaa" in gonderilen["k"]


def test_ogrenci_bildirimi_yapay_zekaya_gonderilmez(temiz_veritabani, monkeypatch):
    _kayit()                          # öğrenci bildirimi var, yönetici notu/çalışması yok
    monkeypatch.setattr(llm_analiz, "yapilandirma", lambda: {"saglayici": "groq", "api_anahtari": "gsk_SENTETIK_1234567", "model": "m"})
    cagri = []
    monkeypatch.setattr(llm_analiz, "_groq_cagri", lambda *a, **k: cagri.append(1) or "{}")
    ok, uy, bilgi = yi.yapay_zeka_not_taramasi(YON)
    assert ok and uy == [] and cagri == []
