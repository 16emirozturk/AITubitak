"""Parolayla şifrelenmiş veritabanı yedeği (Fernet; anahtar PBKDF2-HMAC-SHA256 ile parolandan türetilir).

Dosya biçimi: b"GOYEDEK1" + yineleme sayısı (4 bayt) + tuz (16 bayt) + Fernet belirteci.
Parola hiçbir yere kaydedilmez; unutulursa yedek AÇILAMAZ (kurtarma yolu yoktur).
"""
from __future__ import annotations

import base64
import hashlib
import os
import struct

from cryptography.fernet import Fernet, InvalidToken

BASLIK = b"GOYEDEK1"
YINELEME = 600_000
ASGARI_PAROLA = 10


class YedekHatasi(ValueError):
    pass


def _anahtar(parola: str, tuz: bytes, yineleme: int) -> bytes:
    ham = hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), tuz, yineleme, dklen=32)
    return base64.urlsafe_b64encode(ham)


def parola_sorunu(parola: str) -> str:
    if len(parola or "") < ASGARI_PAROLA:
        return f"Parola en az {ASGARI_PAROLA} karakter olmalıdır."
    return ""


def sifrele(veri: bytes, parola: str, yineleme: int = YINELEME) -> bytes:
    sorun = parola_sorunu(parola)
    if sorun:
        raise YedekHatasi(sorun)
    tuz = os.urandom(16)
    belirtec = Fernet(_anahtar(parola, tuz, yineleme)).encrypt(veri)
    return BASLIK + struct.pack(">I", yineleme) + tuz + belirtec


def sifreli_mi(blob: bytes) -> bool:
    return bytes(blob[:len(BASLIK)]) == BASLIK


def coz(blob: bytes, parola: str) -> bytes:
    if not sifreli_mi(blob) or len(blob) < len(BASLIK) + 20:
        raise YedekHatasi("Bu dosya Güvenli Okul şifreli yedeği değil.")
    govde = bytes(blob[len(BASLIK):])
    yineleme = struct.unpack(">I", govde[:4])[0]
    if not 1000 <= yineleme <= 5_000_000:
        raise YedekHatasi("Yedek dosyası bozuk.")
    tuz, belirtec = govde[4:20], govde[20:]
    try:
        return Fernet(_anahtar(parola, tuz, yineleme)).decrypt(belirtec)
    except InvalidToken:
        raise YedekHatasi("Parola yanlış veya dosya değiştirilmiş/bozuk.") from None
