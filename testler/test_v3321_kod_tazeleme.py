"""v3.32.1: Site çalışırken yeni kod yüklenirse eski modüller bellekte kalmamalı (gerçek Streamlit çalıştırıcısı, ayrı süreç)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
KOK = Path(__file__).resolve().parents[1]

BETIK = r'''
import os, sys, time
from pathlib import Path
K = Path(sys.argv[1]); sys.path.insert(0, str(K)); os.chdir(K)
from streamlit.testing.v1 import AppTest

def ac():
    at = AppTest.from_file(str(K / "app.py"), default_timeout=60); at.run(); assert not at.exception, at.exception
    return at

def degistir(ad, ek):
    p = K / ad; p.write_text(p.read_text(encoding="utf-8") + ek, encoding="utf-8")

durum = sys.argv[2]
if durum == "eski_surumden":            # yüklemeden önceki sürümün modülleri zaten bellekte, izi tutulmamış
    import db, llm_analiz
    eski = db, llm_analiz
    time.sleep(3); degistir("llm_analiz.py", "\nYENI_ISLEV = 1\n")
    ac()
else:
    ac(); import db, llm_analiz
    eski = db, llm_analiz
    ac(); import db, llm_analiz
    assert eski == (db, llm_analiz), "kod değişmeden modüller yenilenmemeli"
    db.DEGISIKLIK_KANCASI = None
    degistir("llm_analiz.py", "\nYENI_ISLEV = 1\n")
    ac()
yeni = sys.modules["db"], sys.modules["llm_analiz"]
assert yeni[1].YENI_ISLEV == 1 and yeni[0] is not eski[0] and yeni[1] is not eski[1]
assert yeni[0].DEGISIKLIK_KANCASI is sys.modules["uzak_yedek"].gonder_zamanla, "uzak yedek yeni modülde de bağlı olmalı"
ac(); assert sys.modules["db"] is yeni[0], "bir yüklemede yalnız bir kez yenilenmeli"
print("TAMAM")
'''


@pytest.mark.parametrize("durum", ["eski_surumden", "calisirken"])
def test_yeni_kod_yuklenince_moduller_yenilenir(tmp_path, durum):
    kopya = tmp_path / "site"
    kopya.mkdir()
    for p in KOK.iterdir():
        if p.suffix == ".py":
            shutil.copy2(p, kopya / p.name)
        elif p.is_dir() and p.name not in ("testler", ".git", "__pycache__", ".pytest_cache"):
            shutil.copytree(p, kopya / p.name, ignore=shutil.ignore_patterns("secrets.toml"))
    for p in kopya.glob("*.py"):         # dosyalar süreçten eski görünsün
        os.utime(p, (1_700_000_000, 1_700_000_000))
    betik = tmp_path / "betik.py"
    betik.write_text(BETIK, encoding="utf-8")
    s = subprocess.run([sys.executable, str(betik), str(kopya), durum], capture_output=True, text=True, timeout=180,
                       env={**os.environ, "GUVENLI_OKUL_DB": str(tmp_path / "t.db")})
    assert s.returncode == 0 and "TAMAM" in s.stdout, s.stderr[-2500:]
