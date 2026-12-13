"""Şifreli uzak yedek: veritabanının şifreli kopyasını özel bir GitHub deposuna yazar ve gerekirse geri yükler.

- Yapılandırma yoksa tamamen KAPALI; hiçbir şey dışarı gönderilmez.
- Veritabanı dosyası Fernet (AES-128-CBC + HMAC) ile şifrelenir; şifre anahtarı yalnızca Streamlit Secrets'tadır.
- Anahtar, GitHub erişim anahtarı (token) ve veritabanı içeriği asla günlüğe/arayüze yazılmaz.
- Hiçbir şey silinmez: her yedek depoda yeni bir commit olur (geçmiş saklanır).
"""
from __future__ import annotations

import base64
import functools
import hashlib
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from cryptography.fernet import Fernet, InvalidToken

import db

MIN_ARALIK_SN = 180        # arka arkaya yazmalarda en sık bu aralıkla yedekle
GUNLUK_SINIR = 150         # bir günde en çok bu kadar yükleme (depo şişmesin)
VARSAYILAN_YOL = "yedek/guvenli_okul.db.enc"
UA = "GuvenliOkul-Yedek/1.0"

_durum = {"dogrulandi": False, "acilis": "", "son_basari": "", "son_hata": "", "son_gonderim": 0.0, "gun": "", "gun_sayi": 0, "bekleyen": False}
_kilit = threading.Lock()
_zamanlayici: threading.Timer | None = None


# ------------------------------------------------------------------ yapılandırma
@functools.lru_cache(maxsize=4)
def _fernet_anahtari(anahtar: str) -> bytes:
    """Secrets'taki `anahtar` ya hazır bir Fernet anahtarıdır ya da en az 16 karakterlik herhangi bir uzun yazıdır
    (parola gibi); yazıdan PBKDF2 ile Fernet anahtarı türetilir. Aynı yazı = aynı anahtar (geri yükleme için şart)."""
    try:
        Fernet(anahtar.encode())
        return anahtar.encode()
    except Exception:
        pass
    if len(anahtar) < 16:
        raise ValueError("Yedek anahtarı en az 16 karakter olmalı.")
    ham = hashlib.pbkdf2_hmac("sha256", anahtar.encode("utf-8"), b"guvenli-okul-yedek-v1", 200_000, dklen=32)
    return base64.urlsafe_b64encode(ham)


def yapilandirma() -> dict | None:
    ayar: dict = {}
    try:
        import streamlit as st
        b = st.secrets.get("yedek", {})
        ayar = {k: str(b[k]).strip() for k in ("github_token", "depo", "anahtar", "dal", "yol") if k in b}
    except Exception:
        ayar = {}
    import os
    for k, env in (("github_token", "GUVENLI_OKUL_YEDEK_TOKEN"), ("depo", "GUVENLI_OKUL_YEDEK_DEPO"),
                   ("anahtar", "GUVENLI_OKUL_YEDEK_ANAHTAR")):
        if not ayar.get(k) and os.environ.get(env):
            ayar[k] = os.environ[env].strip()
    if not (ayar.get("github_token") and ayar.get("depo") and ayar.get("anahtar")):
        return None
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", ayar["depo"]):
        return None
    try:
        _fernet_anahtari(ayar["anahtar"])
    except Exception:
        return None
    ayar.setdefault("dal", "main")
    ayar.setdefault("yol", VARSAYILAN_YOL)
    ayar["dal"] = ayar["dal"] or "main"
    ayar["yol"] = (ayar["yol"] or VARSAYILAN_YOL).lstrip("/")
    return ayar


def etkin_mi() -> bool:
    return yapilandirma() is not None


def anahtar_uret() -> str:
    return Fernet.generate_key().decode()


def durum_ozeti() -> dict:
    c = yapilandirma()
    return {"etkin": bool(c), "depo": c["depo"] if c else "", "son_basari": _durum["son_basari"],
            "son_hata": _durum["son_hata"], "bekleyen": _durum["bekleyen"], "dogrulandi": _durum["dogrulandi"]}


# ------------------------------------------------------------------ şifreleme
def sifrele(veri: bytes, anahtar: str) -> bytes:
    return Fernet(_fernet_anahtari(anahtar)).encrypt(veri)


def coz(sifreli: bytes, anahtar: str) -> bytes:
    try:
        return Fernet(_fernet_anahtari(anahtar)).decrypt(sifreli)
    except InvalidToken as exc:
        raise ValueError("Yedek çözülemedi: şifre anahtarı yanlış veya dosya bozuk.") from exc


# ------------------------------------------------------------------ GitHub
def _http(yontem: str, url: str, token: str, govde: bytes | None = None,
          kabul: str = "application/vnd.github+json", timeout: int = 25) -> tuple[int, bytes]:
    istek = urllib.request.Request(url, data=govde, method=yontem, headers={
        "Authorization": f"Bearer {token}", "Accept": kabul, "User-Agent": UA,
        "X-GitHub-Api-Version": "2022-11-28", **({"Content-Type": "application/json"} if govde else {})})
    try:
        with urllib.request.urlopen(istek, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def _url(c: dict) -> str:
    yol = "/".join(urllib.parse.quote(p) for p in c["yol"].split("/"))
    return f"https://api.github.com/repos/{c['depo']}/contents/{yol}"


def _temizle(metin: str, c: dict | None) -> str:
    for gizli in ((c or {}).get("github_token", ""), (c or {}).get("anahtar", "")):
        if gizli:
            metin = metin.replace(gizli, "***")
    return metin[:200]


def _dolu_mu(sayilar: dict) -> bool:
    """Bildirim, önleyici çalışma veya yönetim günlüğü kaydı varsa veritabanı 'dolu' sayılır (ayarlar ve günlük de korunur)."""
    return bool(sayilar["bildirim"] or sayilar["onleyici"] or sayilar["denetim"])


def _depoyu_dogrula(c: dict) -> None:
    """Açılış kontrolü başarısızsa (ağ/GitHub hatası) yazmadan önce yedeğe erişimi doğrular; erişilemezse YAZMAZ.

    Böylece geçici bir hatadan sonra boş/yeni veritabanı depodaki iyi yedeğin üzerine yazılmaz.
    """
    if _durum["dogrulandi"]:
        return
    try:
        veri = indir(c)
    except Exception as exc:
        raise RuntimeError("Yedek deposuna erişilemedi; mevcut yedeğin üzerine yazılmadı (koruma). "
                           + _temizle(f"{type(exc).__name__}: {exc}", c)) from None
    sayilar = db.veri_sayilari()
    if veri and not (sayilar["bildirim"] or sayilar["onleyici"]):     # yalnızca birkaç günlük satırı var: yedeği geri yükle
        db.veritabani_yedegini_yukle(veri)
        db.denetim_ekle("(sistem)", "Uzak yedekten otomatik geri yükleme", f"{len(veri) // 1024} KB (gecikmeli)")
        _durum["acilis"] = "Açılışta depoya erişilemediği için yedek sonradan geri yüklendi."
    _durum["dogrulandi"] = True


def yukle(c: dict | None = None) -> str:
    """Şifreli yedeği depoya yazar. Başarıda kısa bir bilgi, hatada RuntimeError döner."""
    c = c or yapilandirma()
    if not c:
        raise RuntimeError("Uzak yedek yapılandırılmamış.")
    if not _dolu_mu(db.veri_sayilari()):
        return "Veritabanı boş olduğu için yedeğin üzerine yazılmadı (koruma)."
    _depoyu_dogrula(c)      # açılışta depoya erişilemediyse, mevcut yedeğin üzerine yazmadan önce bir kez daha dener
    sifreli = sifrele(db.veritabani_yedegi_uret(), c["anahtar"])
    url = _url(c)
    durum, govde = _http("GET", f"{url}?ref={urllib.parse.quote(c['dal'])}", c["github_token"])
    sha = None
    if durum == 200:
        try:
            sha = json.loads(govde)["sha"]
        except Exception:
            sha = None
    elif durum not in (404,):
        raise RuntimeError(f"Depo okunamadı (HTTP {durum}). Depo adı ve erişim izni kontrol edilmeli.")
    istek = {"message": "yedek " + datetime.now(db.TZ).strftime("%Y-%m-%d %H:%M:%S"),
             "content": base64.b64encode(sifreli).decode(), "branch": c["dal"]}
    if sha:
        istek["sha"] = sha
    durum, govde = _http("PUT", url, c["github_token"], json.dumps(istek).encode())
    if durum not in (200, 201):
        raise RuntimeError(f"Yedek yazılamadı (HTTP {durum}). Token'ın bu depoya 'Contents: Read and write' izni olmalı.")
    return f"{len(sifreli) // 1024} KB şifreli yedek yazıldı."


def indir(c: dict | None = None) -> bytes | None:
    """Depodaki yedeği indirir ve çözer; yedek yoksa None."""
    c = c or yapilandirma()
    if not c:
        return None
    durum, govde = _http("GET", f"{_url(c)}?ref={urllib.parse.quote(c['dal'])}", c["github_token"],
                         kabul="application/vnd.github.raw+json", timeout=40)
    if durum == 404:
        return None
    if durum != 200:
        raise RuntimeError(f"Yedek indirilemedi (HTTP {durum}).")
    return coz(govde, c["anahtar"])


# ------------------------------------------------------------------ zamanlama
def _calistir() -> None:
    global _zamanlayici
    c = yapilandirma()
    with _kilit:
        _zamanlayici = None
        _durum["bekleyen"] = False
        bugun = datetime.now(db.TZ).strftime("%Y-%m-%d")
        if _durum["gun"] != bugun:
            _durum["gun"], _durum["gun_sayi"] = bugun, 0
        if _durum["gun_sayi"] >= GUNLUK_SINIR:
            return
        _durum["gun_sayi"] += 1
        _durum["son_gonderim"] = time.time()
    if not c:
        return
    try:
        yukle(c)
        _durum["son_basari"] = datetime.now(db.TZ).strftime("%Y-%m-%d %H:%M:%S")
        _durum["son_hata"] = ""
    except Exception as exc:
        _durum["son_hata"] = _temizle(f"{type(exc).__name__}: {exc}", c)


def simdi_yedekle() -> tuple[bool, str]:
    """Kurucu düğmesi: hemen (zamanlama beklemeden) yedekler."""
    c = yapilandirma()
    if not c:
        return False, "Uzak yedek yapılandırılmamış (Secrets içinde [yedek] bölümü yok)."
    try:
        ozet = yukle(c)
        _durum["son_basari"] = datetime.now(db.TZ).strftime("%Y-%m-%d %H:%M:%S")
        _durum["son_hata"] = ""
        return True, ozet
    except Exception as exc:
        _durum["son_hata"] = _temizle(f"{type(exc).__name__}: {exc}", c)
        return False, _durum["son_hata"]


def dene() -> tuple[bool, str]:
    """Bağlantıyı ve şifre çözmeyi dener (geri yüklemez)."""
    c = yapilandirma()
    if not c:
        return False, "Uzak yedek yapılandırılmamış."
    try:
        veri = indir(c)
    except Exception as exc:
        return False, _temizle(f"{type(exc).__name__}: {exc}", c)
    if veri is None:
        return True, "Depoya erişildi, henüz yedek yok. 'Şimdi yedekle' ile ilk yedeği yazın."
    if not veri.startswith(b"SQLite format 3"):
        return False, "Yedek çözüldü ama geçerli bir veritabanı değil."
    return True, f"Erişim ve şifre çözme başarılı ({len(veri) // 1024} KB)."


def gonder_zamanla() -> None:
    """Veritabanı değişince çağrılır: yapılandırma varsa, en sık MIN_ARALIK_SN'de bir arka planda yedekler."""
    global _zamanlayici
    try:
        if not yapilandirma():
            return
        with _kilit:
            if _zamanlayici is not None:
                return
            bekle = max(0.0, MIN_ARALIK_SN - (time.time() - _durum["son_gonderim"]))
            _durum["bekleyen"] = True
            _zamanlayici = threading.Timer(bekle, _calistir)
            _zamanlayici.daemon = True
            _zamanlayici.start()
    except Exception:
        pass


def acilista_geri_yukle() -> str:
    """Veritabanı tamamen boşsa (site yeniden başladıysa) ve depoda yedek varsa geri yükler.
    Dönüş: durum metni (boş = bir şey yapılmadı). Depoya erişilemezse ileride yedek yazılmaz (bkz. _depoyu_dogrula)."""
    c = yapilandirma()
    if not c:
        return ""
    try:
        if _dolu_mu(db.veri_sayilari()):
            _durum["dogrulandi"] = True      # çalışan veritabanı zaten dolu: geri yüklemeye gerek yok
            return ""
        veri = indir(c)
        _durum["dogrulandi"] = True          # depoya erişildi (yedek yoksa da güvenlidir)
        if not veri:
            return ""
        db.veritabani_yedegini_yukle(veri)
        db.denetim_ekle("(sistem)", "Uzak yedekten otomatik geri yükleme", f"{len(veri) // 1024} KB")
        _durum["acilis"] = "Veritabanı boştu; son uzak yedekten geri yüklendi."
        return _durum["acilis"]
    except Exception as exc:
        _durum["dogrulandi"] = False
        _durum["son_hata"] = _temizle(f"{type(exc).__name__}: {exc}", c)
        return ""
