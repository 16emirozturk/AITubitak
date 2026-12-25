"""Acil (Kırmızı veya risk puanı 8+) bildirim gelince yetkililere kısa bir e-posta uyarısı gönderir (v3.30).

- Streamlit Secrets'ta [eposta] bölümü yoksa tamamen KAPALI; hiçbir yere bağlanmaz.
- E-postada bildirimin içeriği YOKTUR: metin, takip kodu, isim, resim, puan ve olay türü yazılmaz.
- Her şey arka planda çalışır; gönderim hatası bildirimin kaydını etkilemez ve öğrenciyi bekletmez.
- ARALIK_SN içinde en çok bir uyarı gider; arada gelen acil bildirimler kaybolmaz, süre dolunca tek e-postada haber verilir.
- Uygulama şifresi günlüğe, ekrana ve hata metnine asla yazılmaz.
"""
from __future__ import annotations

import re
import smtplib
import ssl
import threading
import time
from email.message import EmailMessage
from email.utils import formatdate

import db
import oncelik as onc
import risk_analizi as risk

ACIL_PUAN = 8                          # app.KIRMIZI_ALARM_ESIGI ile aynı
ARALIK_SN = 10 * 60                    # iki uyarı arasındaki en kısa süre
YENIDEN_DENEME_SN = (60, 300, 900)     # geçici hatada (ağ, sunucu) yeniden deneme araları
ZAMAN_ASIMI_SN = 10
DENEME_ARALIK_SN = 30                  # "Deneme e-postası gönder" düğmesi
MAKS_ALICI = 5
VARSAYILAN_SUNUCU, VARSAYILAN_PORT = "smtp.gmail.com", 587
VARSAYILAN_ADRES = "https://yanindayim.streamlit.app/"

H_GIRIS = "E-posta hesabı veya uygulama şifresi kabul edilmedi. Secrets içindeki kullanici ve uygulama_sifresi satırlarını kontrol edin."
H_ALICI = "Alıcı adreslerinden en az biri kabul edilmedi. Secrets içindeki alicilar satırını kontrol edin."
H_BAGLANTI = "E-posta sunucusuna bağlanılamadı."
H_DIGER = "E-posta gönderilemedi."
H_AYAR = "E-posta ayarı eksik veya hatalı."
H_BEKLE = "Yeni deneme için yarım dakika bekleyin."

_EPOSTA = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
_BOS_DURUM = {"son_basari": "", "son_hata": "", "son_hata_zamani": "", "son_gonderim": 0.0, "son_deneme": 0.0}
_durum = dict(_BOS_DURUM)
_haber_verilen: set[str] = set()       # aynı bildirim (ek bilgi, yapay zekâ sonucu) ikinci kez uyarı üretmesin
_kilit = threading.Lock()
_zamanlayici: threading.Timer | None = None
_zamani = 0.0
_isler: list[threading.Thread] = []


class GonderimHatasi(Exception):
    """Mesajı arayüzde gösterilebilir (gizli bilgi içermez). kalici=True: yeniden denemek işe yaramaz."""

    def __init__(self, mesaj: str, kalici: bool = False):
        super().__init__(mesaj)
        self.kalici = kalici


# ------------------------------------------------------------------ yapılandırma
def _bolum() -> dict:
    try:
        import streamlit as st
        return dict(st.secrets.get("eposta", {}))
    except Exception:
        return {}


def _oku() -> tuple[dict | None, str]:
    """(ayar, hatalı satırın adı). Bölüm yoksa (None, "")."""
    b = _bolum()
    if not b:
        return None, ""
    kullanici = str(b.get("kullanici", "")).strip()
    if not _EPOSTA.fullmatch(kullanici):
        return None, "kullanici"
    # Google şifreyi "abcd efgh ijkl mnop" diye boşluklu gösterir; boşluklar şifrenin parçası değildir.
    sifre = str(b.get("uygulama_sifresi", "")).strip()
    if len("".join(sifre.split())) == 16:
        sifre = "".join(sifre.split())
    if not sifre or not sifre.isascii() or "BURAYA" in sifre.upper():
        return None, "uygulama_sifresi"
    ham = b.get("alicilar", "")
    ham = re.split(r"[,;\s]+", ham) if isinstance(ham, str) else [str(a).strip() for a in ham]
    alicilar = list(dict.fromkeys(a for a in ham if a))
    if not alicilar or len(alicilar) > MAKS_ALICI or not all(_EPOSTA.fullmatch(a) for a in alicilar):
        return None, "alicilar"
    try:
        port = int(b.get("port", VARSAYILAN_PORT))
    except (TypeError, ValueError):
        return None, "port"
    if port not in (465, 587):
        return None, "port"
    adres = str(b.get("site_adresi", "") or VARSAYILAN_ADRES).strip()
    if not re.fullmatch(r"https://[^\s<>\"]+", adres):
        return None, "site_adresi"
    return {"sunucu": str(b.get("smtp_sunucu", "") or VARSAYILAN_SUNUCU).strip(), "port": port, "kullanici": kullanici,
            "sifre": sifre, "alicilar": alicilar, "adres": adres}, ""


def yapilandirma() -> dict | None:
    try:
        return _oku()[0]
    except Exception:
        return None


def durum_ozeti() -> dict:
    """Kurucu paneli için. Şifre ve adres içermez."""
    try:
        c, hatali = _oku()
    except Exception:
        c, hatali = None, "eposta"
    return {"etkin": bool(c), "hatali_satir": hatali, "alici_sayisi": len(c["alicilar"]) if c else 0,
            "son_basari": _durum["son_basari"], "son_hata": _durum["son_hata"],
            "son_hata_zamani": _durum["son_hata_zamani"], "bekleyen": _zamanlayici is not None}


# ------------------------------------------------------------------ gönderim
def _mesaj(c: dict, deneme: bool = False) -> EmailMessage:
    m = EmailMessage()
    m["From"], m["To"], m["Date"] = c["kullanici"], ", ".join(c["alicilar"]), formatdate(localtime=False)
    if deneme:
        m["Subject"] = "Deneme: e-posta uyarısı çalışıyor"
        govde = "Bu bir denemedir. Acil bir bildirim gelince bu adrese haber verilecek.\n"
    else:
        m["Subject"] = "Acil bir bildirim var"
        govde = ("Acil bir bildirim var. Siteye girip Bildirim inceleme sayfasından bakın.\n\n"
                 f"Site: {c['adres']}\nSaat: {db.simdi(saate_yuvarla=True)[11:16]} civarı\n\n"
                 "Gizlilik için bildirimin içeriği bu e-postaya yazılmaz.\n")
    m.set_content(govde + "Bu e-posta otomatik gönderildi.\n")
    return m


def _gonder(c: dict, mesaj: EmailMessage) -> None:
    """Yalnız şifreli bağlantıyla gönderir. Hata metinleri sabittir; sunucu yanıtı ve şifre dışarı çıkmaz."""
    try:
        tls = ssl.create_default_context()
        if c["port"] == 465:
            baglanti = smtplib.SMTP_SSL(c["sunucu"], c["port"], timeout=ZAMAN_ASIMI_SN, context=tls)
        else:
            baglanti = smtplib.SMTP(c["sunucu"], c["port"], timeout=ZAMAN_ASIMI_SN)
        with baglanti as s:
            if c["port"] != 465:
                s.starttls(context=tls)
            s.login(c["kullanici"], c["sifre"])
            reddedilen = s.send_message(mesaj)
    except smtplib.SMTPAuthenticationError as exc:
        # 4xx: sunucu geçici olarak reddetti; 5xx: şifre/hesap yanlış
        raise GonderimHatasi(H_GIRIS, kalici=exc.smtp_code >= 500) from None
    except smtplib.SMTPRecipientsRefused:
        raise GonderimHatasi(H_ALICI, kalici=True) from None
    except smtplib.SMTPResponseException as exc:
        raise GonderimHatasi(f"{H_DIGER} (SMTP {exc.smtp_code})", kalici=exc.smtp_code >= 500) from None
    except (OSError, smtplib.SMTPException):
        raise GonderimHatasi(H_BAGLANTI) from None
    except Exception:
        raise GonderimHatasi(H_DIGER, kalici=True) from None
    if reddedilen:                     # en az bir alıcıya gitti, yeniden denenmez; Kurucu panelinde görünür
        _hata_yaz(H_ALICI)


def _hata_yaz(mesaj: str) -> None:
    _durum["son_hata"], _durum["son_hata_zamani"] = mesaj, db.simdi()


def _gonder_ve_yaz(c: dict, mesaj: EmailMessage) -> None:
    _durum["son_hata"] = _durum["son_hata_zamani"] = ""
    try:
        _gonder(c, mesaj)
    except GonderimHatasi as exc:
        _hata_yaz(str(exc))
        raise
    _durum["son_basari"] = db.simdi()


def dene() -> tuple[bool, str]:
    """Kurucu düğmesi: hemen bir deneme e-postası gönderir."""
    c = yapilandirma()
    if not c:
        return False, H_AYAR
    with _kilit:
        if time.time() - _durum["son_deneme"] < DENEME_ARALIK_SN:
            return False, H_BEKLE
        _durum["son_deneme"] = time.time()
    try:
        _gonder_ve_yaz(c, _mesaj(c, deneme=True))
    except GonderimHatasi as exc:
        return False, str(exc)
    if _durum["son_hata"]:
        return False, _durum["son_hata"]
    return True, "Deneme e-postası gönderildi. Gelen kutusuna ve spam klasörüne bakın."


# ------------------------------------------------------------------ zamanlama
def _planla(bekle: float, deneme: int = 0) -> None:
    global _zamanlayici, _zamani
    with _kilit:
        hedef = time.time() + bekle
        if _zamanlayici is not None:
            if _zamani <= hedef:
                return                 # daha erken gidecek bir uyarı zaten sırada; bu bildirimi de o haber verir
            _zamanlayici.cancel()
        t = threading.Timer(bekle, _calistir, args=(deneme,))
        t.daemon = True
        _zamanlayici, _zamani = t, hedef
        t.start()


def _calistir(deneme: int = 0) -> None:
    global _zamanlayici
    with _kilit:
        _zamanlayici = None
        _durum["son_gonderim"] = time.time()
    try:
        c = yapilandirma()
        if c:
            _gonder_ve_yaz(c, _mesaj(c))
    except GonderimHatasi as exc:
        if not exc.kalici and deneme < len(YENIDEN_DENEME_SN):
            _planla(YENIDEN_DENEME_SN[deneme], deneme + 1)
    except Exception:
        _hata_yaz(H_DIGER)


def acil_mi(k: dict) -> bool:
    return (k.get("durum") == "İnceleme bekliyor" and not risk.karantinada_mi(k)
            and (onc.etkin_oncelik(k) == "Kırmızı" or risk.kayit_risk(k) >= ACIL_PUAN))


def _denetle(takip_no: str) -> None:
    try:
        with db.baglanti() as conn:
            r = conn.execute("SELECT * FROM bildirimler WHERE takip_no = ?", (takip_no,)).fetchone()
        if r is None or not acil_mi(dict(r)):
            return
        with _kilit:
            if takip_no in _haber_verilen:
                return
            _haber_verilen.add(takip_no)
            bekle = max(0.0, ARALIK_SN - (time.time() - _durum["son_gonderim"]))
        _planla(bekle)
    except Exception:
        _hata_yaz(H_DIGER)


def kontrol_et(takip_no: str) -> None:
    """db.ACIL_KANCASI: kayıt yazıldıktan sonra çağrılır, hemen döner ve asla hata yaymaz."""
    try:
        if yapilandirma() is None:
            return
        t = threading.Thread(target=_denetle, args=(takip_no,), daemon=True, name="eposta-uyari")
        _isler[:] = [x for x in _isler if x.is_alive()]
        _isler.append(t)
        t.start()
    except Exception:
        pass


# ------------------------------------------------------------------ testler
def bekle(zaman_asimi: float = 10) -> None:
    for t in list(_isler):
        if t.ident:
            t.join(zaman_asimi)


def sifirla() -> None:
    global _zamanlayici
    bekle(5)
    _isler.clear()
    with _kilit:
        if _zamanlayici is not None:
            _zamanlayici.cancel()
        _zamanlayici = None
        _durum.update(_BOS_DURUM)
        _haber_verilen.clear()
