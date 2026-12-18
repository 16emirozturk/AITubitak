"""v3.24: uygulamada okula özgü ad, logo veya iletişim bilgisi kalmamalı."""
from __future__ import annotations

import re
from pathlib import Path

import ek_sayfalar

KOK = Path(__file__).resolve().parent.parent
YASAK = re.compile(r"boz[uü]y[uü]k|fen lises|science high|بوزويوك", re.IGNORECASE)


def test_kaynak_dosyalarda_okul_adi_yok():
    bulunan = []
    for yol in KOK.rglob("*"):
        if not yol.is_file() or "fonts" in yol.parts or "__pycache__" in yol.parts or yol.name == Path(__file__).name:
            continue
        if yol.suffix.lower() not in {".py", ".md", ".txt", ".toml", ".example", ".bat"}:
            continue
        if YASAK.search(yol.read_text(encoding="utf-8", errors="ignore")):
            bulunan.append(yol.name)
    assert not bulunan, bulunan


def test_logo_dosyasi_yok():
    assert not list(KOK.glob("*logo*.png"))


def test_kvkk_veri_sorumlusu_ve_iletisim_bos():
    metin, _ = ek_sayfalar.aydinlatma_metni()
    assert "**Veri sorumlusu:** \n" in metin and "**İletişim:** \n" in metin
