"""Bildirim ekleri (v3.25): isteğe bağlı resim ve bağlantı.

Güvenlik kuralları:
- Resimler yalnızca PNG/JPEG/WEBP olabilir, en çok 3 tane ve her biri en çok 5 MB. Dosya Pillow ile açılıp doğrulanır,
  JPEG olarak YENİDEN kodlanır: EXIF (konum, cihaz, tarih) dahil tüm üst veri silinir, en uzun kenar 1280 piksele indirilir.
  Uzantısı değiştirilmiş dosya veya "sıkıştırma bombası" reddedilir.
- Bağlantılar yalnızca http/https olabilir, en çok 3 tane. Kullanıcı adı/parola içeren (kullanici:parola@site) ve
  boşluk/kontrol karakteri içeren adresler reddedilir. Bağlantılar yönetici panelinde tıklanabilir değildir, düz metin
  olarak gösterilir.
- Ekler yapay zekâ servisine GÖNDERİLMEZ.
"""
from __future__ import annotations

import io
import threading
import warnings
from urllib.parse import urlsplit

from PIL import Image, ImageOps

IZINLI_UZANTILAR = ("png", "jpg", "jpeg", "webp")
_IZINLI_BICIMLER = {"PNG", "JPEG", "WEBP", "MPO"}
MAKS_RESIM = 3
MAKS_RESIM_BAYT = 5 * 1024 * 1024
MAKS_KENAR = 1280
MAKS_PIKSEL = 40_000_000
MAKS_BAGLANTI = 3
MAKS_URL = 500


class EkHata(ValueError):
    """Kullanıcıya gösterilebilir ek hatası (Türkçe mesaj; arayüzde çevrilir)."""


_RESIM_KILIDI = threading.Lock()   # v3.26.2: aynı anda tek resim açılır (çok kişi birden yüklerse bellek taşmasın)


def resim_isle(veri: bytes) -> bytes:
    """Resmi doğrular ve üst verisi temizlenmiş, küçültülmüş JPEG olarak döndürür."""
    if not veri:
        raise EkHata("Resim dosyası boş.")
    if len(veri) > MAKS_RESIM_BAYT:
        raise EkHata("Her resim en çok 5 MB olabilir.")
    try:
        with _RESIM_KILIDI, warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(veri)) as kontrol:
                if kontrol.format not in _IZINLI_BICIMLER:
                    raise EkHata("Yalnızca PNG, JPEG veya WEBP resim eklenebilir.")
                if kontrol.width * kontrol.height > MAKS_PIKSEL:
                    raise EkHata("Resim çözünürlüğü çok yüksek.")
                kontrol.verify()
            with Image.open(io.BytesIO(veri)) as resim:
                resim.draft("RGB", (MAKS_KENAR, MAKS_KENAR))   # JPEG küçültülerek açılır; diğer biçimlerde etkisiz
                resim.load()
                resim = ImageOps.exif_transpose(resim)
                if resim.mode in ("RGBA", "LA", "P"):
                    resim = resim.convert("RGBA")
                    zemin = Image.new("RGB", resim.size, (255, 255, 255))
                    zemin.paste(resim, mask=resim.getchannel("A"))
                    resim = zemin
                elif resim.mode != "RGB":
                    resim = resim.convert("RGB")
                resim.thumbnail((MAKS_KENAR, MAKS_KENAR))
                cikti = io.BytesIO()
                resim.save(cikti, format="JPEG", quality=80, optimize=True)   # exif/icc verilmez: üst veri yazılmaz
                return cikti.getvalue()
    except EkHata:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise EkHata("Resim çözünürlüğü çok yüksek.") from None
    except Exception:
        raise EkHata("Resim açılamadı. Dosya bozuk olabilir veya desteklenmeyen bir türde.") from None


def resimleri_isle(dosyalar) -> list[dict]:
    """Streamlit UploadedFile listesi (veya .getvalue() sağlayan nesneler) -> [{mime, veri, boyut}]."""
    dosyalar = [d for d in (dosyalar or []) if d is not None]
    if len(dosyalar) > MAKS_RESIM:
        raise EkHata("En çok 3 resim eklenebilir.")
    sonuc = []
    for d in dosyalar:
        ad = str(getattr(d, "name", "") or "")
        if ad and ad.rsplit(".", 1)[-1].lower() not in IZINLI_UZANTILAR:
            raise EkHata("Yalnızca PNG, JPEG veya WEBP resim eklenebilir.")
        temiz = resim_isle(d.getvalue())
        sonuc.append({"tur": "resim", "mime": "image/jpeg", "veri": temiz, "boyut": len(temiz), "url": ""})
    return sonuc


def baglanti_dogrula(adres: str) -> str:
    """Tek bir bağlantıyı doğrular; temizlenmiş adresi döndürür."""
    adres = (adres or "").strip()
    if not adres:
        raise EkHata("Bağlantı boş.")
    if len(adres) > MAKS_URL:
        raise EkHata("Bağlantı en çok 500 karakter olabilir.")
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in adres):
        raise EkHata("Bağlantıda boşluk veya görünmeyen karakter olamaz.")
    try:
        parca = urlsplit(adres)
        _ = parca.port            # geçersiz port burada hata verir
    except ValueError:
        raise EkHata("Bağlantı geçerli değil.") from None
    if parca.scheme.lower() not in ("http", "https"):
        raise EkHata("Bağlantı http:// veya https:// ile başlamalıdır.")
    if not parca.hostname or "." not in parca.hostname.strip("."):
        raise EkHata("Bağlantı geçerli değil.")
    if parca.username or parca.password or "@" in parca.netloc:
        raise EkHata("Bağlantıda kullanıcı adı veya parola olamaz.")
    return adres


def baglantilari_ayikla(metin: str) -> list[dict]:
    """Her satırda (veya boşlukla ayrılmış) bir bağlantı. Yinelenenler bir kez sayılır."""
    adresler: list[str] = []
    for parca in (metin or "").split():
        temiz = baglanti_dogrula(parca)
        if temiz not in adresler:
            adresler.append(temiz)
    if len(adresler) > MAKS_BAGLANTI:
        raise EkHata("En çok 3 bağlantı eklenebilir.")
    return [{"tur": "baglanti", "mime": "", "veri": None, "boyut": 0, "url": a} for a in adresler]
