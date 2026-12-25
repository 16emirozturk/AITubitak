"""v3.26.2: eşzamanlı kullanım (yalnızca sentetik veri)."""
from __future__ import annotations

import io
import threading
import time

from PIL import Image

import db
import ekler


def _foto(boyut=(4000, 3000), yon=None) -> bytes:
    r = Image.new("RGB", boyut, (200, 30, 30))
    r.paste((30, 30, 200), (0, 0, boyut[0] // 2, boyut[1]))   # sol yarı mavi
    ex = Image.Exif()
    if yon:
        ex[0x0112] = yon
    b = io.BytesIO()
    r.save(b, format="JPEG", exif=ex)
    return b.getvalue()


def test_buyuk_foto_olculeri_ve_yonu_korunur():
    a = Image.open(io.BytesIO(ekler.resim_isle(_foto())))
    assert a.size == (1280, 960)
    b = Image.open(io.BytesIO(ekler.resim_isle(_foto(yon=6))))   # telefon dik çekim
    assert b.size == (960, 1280)
    ust, alt = b.getpixel((480, 100)), b.getpixel((480, 1180))
    assert ust[2] > ust[0] and alt[0] > alt[2]


def test_resimler_ayni_anda_acilmaz(monkeypatch):
    icerde, en_cok, asil = [0], [0], ekler.ImageOps.exif_transpose

    def yavas(r):
        icerde[0] += 1
        en_cok[0] = max(en_cok[0], icerde[0])
        time.sleep(0.02)
        icerde[0] -= 1
        return asil(r)

    monkeypatch.setattr(ekler.ImageOps, "exif_transpose", yavas)
    veri, sonuc = _foto((800, 600)), []
    isler = [threading.Thread(target=lambda: sonuc.append(ekler.resim_isle(veri))) for _ in range(8)]
    [t.start() for t in isler]
    [t.join() for t in isler]
    assert len(sonuc) == 8 and en_cok[0] == 1


def test_bozuk_resim_kilidi_acik_birakmaz():
    for _ in range(2):
        try:
            ekler.resim_isle(b"bozuk")
        except ekler.EkHata:
            pass
    assert not ekler._RESIM_KILIDI.locked()


def test_veritabani_mesgulken_30_sn_beklenir(temiz_veritabani):
    with db.baglanti() as c:
        assert c.execute("PRAGMA busy_timeout").fetchone()[0] == 30000
