from __future__ import annotations

import sys
from pathlib import Path

# pytest'i depo kökünden veya testler/ klasöründen başlatınca modüller bulunabilsin.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest
import db


@pytest.fixture
def temiz_veritabani(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_YOLU", tmp_path / "test.db")
    db.hazirla()
    db.anonim_hazirla()
    yield


@pytest.fixture(autouse=True)
def _ai_arka_plan_sifirla():
    """app.py içe aktarılınca db.AI_ARKA_PLAN=True olur; testler varsayılan olarak eşzamanlı çalışsın."""
    db.AI_ARKA_PLAN = False
    yield
    db.ai_bekle(5)
    db.AI_ARKA_PLAN = False


@pytest.fixture(autouse=True)
def _yapay_zeka_anahtari(monkeypatch):
    """v3.34'te yapay zekâ varsayılan kapalıdır. Yapay zekâyı sahte servisle deneyen testler için modül anahtarı açılır;
    app.py çalıştıran testlerde anahtarı yine veritabanındaki izin belirler (test_v334 varsayılanı ayrı denetler)."""
    import llm_analiz
    monkeypatch.setattr(llm_analiz, "ZORLA_KAPALI", False)


@pytest.fixture(autouse=True)
def _uzak_yedek_sifirla():
    """Uzak yedek kancası ve zamanlayıcısı testler arasında sızmasın."""
    import uzak_yedek
    db.DEGISIKLIK_KANCASI = None
    uzak_yedek._durum.update({"acilis": "", "son_basari": "", "son_hata": "", "son_gonderim": 0.0, "gun": "", "gun_sayi": 0, "bekleyen": False})
    yield
    t = uzak_yedek._zamanlayici
    if t is not None:
        t.cancel()
        uzak_yedek._zamanlayici = None
    db.DEGISIKLIK_KANCASI = None


@pytest.fixture(autouse=True)
def _eposta_uyari_sifirla():
    """E-posta kancası ve zamanlayıcısı testler arasında sızmasın; hiçbir test gerçek sunucuya bağlanmasın."""
    import eposta_uyari
    db.ACIL_KANCASI = None
    eposta_uyari.sifirla()
    yield
    db.ACIL_KANCASI = None
    eposta_uyari.sifirla()
