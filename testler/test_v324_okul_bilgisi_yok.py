"""v3.24: uygulamada okula özgü ad, logo veya iletişim bilgisi kalmamalı."""
from __future__ import annotations

import io
import re
from pathlib import Path

import pytest

import ek_sayfalar
import onam_formu as o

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


@pytest.mark.parametrize("dil", ["Türkçe", "English"])
def test_onam_pdf_okul_adi_icermez(dil):
    pypdf = pytest.importorskip("pypdf")
    pdf = o.onam_formu_pdf(o.YAS_KUCUK, dil)
    t = " ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(pdf)).pages)
    assert not YASAK.search(t)
