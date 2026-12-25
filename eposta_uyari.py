"""Acil (Kırmızı veya risk puanı 8+) bildirim gelince yetkililere kısa bir e-posta uyarısı gönderir (v3.30).

- Streamlit Secrets'ta [eposta] bölümü yoksa tamamen KAPALI; hiçbir yere bağlanmaz.
- E-postada bildirimin içeriği YOKTUR: metin, takip kodu, isim, resim, puan ve olay türü yazılmaz.
- Her şey arka planda çalışır; gönderim hatası bildirimin kaydını etkilemez ve öğrenciyi bekletmez.
- Karantinaya düşen ama öğrencinin "acil destek" veya "devam ediyor" işaretlediği bildirimler için başlığında
  "Spam şüphesi" yazan ayrı bir uyarı gider (v3.30.1). Kendi sırası ve daha sıkı sınırı vardır: saatte en çok bir toplu
  e-posta. Böylece şaka bildirimler posta kutusunu dolduramaz ve gerçek acil uyarısını geciktiremez.
- Aynı bildirim için uyarı bir kez gider; yalnız YENİ acil bildirim yeni e-posta üretir. Acil uyarısında ARALIK_SN içinde en çok bir uyarı gider; arada gelen acil bildirimler kaybolmaz, süre dolunca tek e-postada haber verilir.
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
ARALIK_SN = 3 * 60                     # iki acil uyarısı arasındaki en kısa süre
YOGUN_ARALIK_SN = 10 * 60              # son bir saatte YOGUN_ESIK acil e-postası gittiyse ara uzar (kötüye kullanım, Gmail günlük sınırı)
YOGUN_ESIK = 5
KARANTINA_ARALIK_SN = 60 * 60         # spam şüpheli bildirimler için toplu uyarı arası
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
_BOS_DURUM = {"son_basari": "", "son_hata": "", "son_hata_zamani": "", "son_deneme": 0.0}
_durum = dict(_BOS_DURUM)
ACIL, KARANTINA = "acil", "karantina"
_haber_verilen: set[tuple[str, str]] = set()   # (tür, takip kodu): ek bilgi ve yapay zekâ sonucu aynı uyarıyı yinelemesin
_kilit = threading.Lock()
_zamanlayici: dict[str, threading.Timer] = {}  # tür -> sıradaki gönderim
_zamani: dict[str, float] = {}                 # tür -> sıradaki gönderimin saati
_son_gonderim: dict[str, float] = {}           # tür -> son gönderim denemesi
_acil_saatleri: list[float] = []              # son bir saatteki acil gönderimleri
_bekleyen_sayi: dict[str, int] = {}            # tür -> henüz haber verilmemiş bildirim sayısı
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
            "son_hata_zamani": _durum["son_hata_zamani"], "bekleyen": bool(_zamanlayici)}


# ------------------------------------------------------------------ gönderim
def _mesaj(c: dict, tur: str = ACIL, deneme: bool = False, sayi: int = 1) -> EmailMessage:
    m = EmailMessage()
    m["From"], m["To"], m["Date"] = c["kullanici"], ", ".join(c["alicilar"]), formatdate(localtime=False)
    if deneme:
        m["Subject"] = "Deneme: e-posta uyarısı çalışıyor"
        govde = "Bu bir denemedir. Acil bir bildirim gelince bu adrese haber verilecek.\n"
    else:
        if tur == KARANTINA:
            m["Subject"] = f"Spam şüphesi: karantinada {sayi} bildirim var"
            ilk = (f"Spam şüphesi olan {sayi} bildirim karantinaya ayrıldı. Yapay zekâ veya site kuralları metni anlamsız buldu, "
                   "ama gönderen acil destek istediğini veya olayın sürdüğünü işaretledi. Büyük olasılıkla şakadır; yine de "
                   "uygun olduğunuzda Bildirim inceleme sayfasındaki Spam / Karantina sekmesinden bakın.")
        else:
            m["Subject"] = "Acil bir bildirim var"
            ilk = "Acil bir bildirim var. Siteye girip Bildirim inceleme sayfasından bakın."
        govde = (f"{ilk}\n\n"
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
def _planla(tur: str, bekle: float, deneme: int = 0) -> None:
    with _kilit:
        hedef = time.time() + bekle
        if tur in _zamanlayici:
            if _zamani[tur] <= hedef:
                return                 # daha erken gidecek bir uyarı zaten sırada; bu bildirimi de o haber verir
            _zamanlayici[tur].cancel()
        t = threading.Timer(bekle, _calistir, args=(tur, deneme))
        t.daemon = True
        _zamanlayici[tur], _zamani[tur] = t, hedef
        t.start()


def _calistir(tur: str, deneme: int = 0) -> None:
    with _kilit:
        _zamanlayici.pop(tur, None)
        _son_gonderim[tur] = time.time()
        if tur == ACIL:
            _acil_saatleri.append(_son_gonderim[tur])
        sayi = max(1, _bekleyen_sayi.get(tur, 0))
    try:
        c = yapilandirma()
        if c:
            _gonder_ve_yaz(c, _mesaj(c, tur, sayi=sayi))
            with _kilit:               # gönderim sürerken gelenler sonraki e-postaya sayılır
                _bekleyen_sayi[tur] = max(0, _bekleyen_sayi.get(tur, 0) - sayi)
    except GonderimHatasi as exc:
        if not exc.kalici and deneme < len(YENIDEN_DENEME_SN):
            _planla(tur, YENIDEN_DENEME_SN[deneme], deneme + 1)
    except Exception:
        _hata_yaz(H_DIGER)


def uyari_turu(k: dict) -> str:
    """Kayıt için gereken uyarı: ACIL, KARANTINA veya "" (uyarı yok). Yetkilinin elle ayırdığı kayıtta uyarı yoktur."""
    if k.get("durum") != "İnceleme bekliyor":
        return ""
    if risk.karantinada_mi(k):
        elle = k.get("spam_nedeni") == risk.SPAM_NEDENI_YETKILI
        return KARANTINA if not elle and risk.acil_isaretli_karantina([k]) else ""
    return ACIL if onc.etkin_oncelik(k) == "Kırmızı" or risk.kayit_risk(k) >= ACIL_PUAN else ""


def _aralik(tur: str) -> float:
    if tur == KARANTINA:
        return KARANTINA_ARALIK_SN
    _acil_saatleri[:] = [t for t in _acil_saatleri if time.time() - t < 3600]
    return YOGUN_ARALIK_SN if len(_acil_saatleri) >= YOGUN_ESIK else ARALIK_SN


def _denetle(takip_no: str) -> None:
    try:
        with db.baglanti() as conn:
            r = conn.execute("SELECT * FROM bildirimler WHERE takip_no = ?", (takip_no,)).fetchone()
        tur = uyari_turu(dict(r)) if r is not None else ""
        if not tur:
            return
        with _kilit:
            if (tur, takip_no) in _haber_verilen or (ACIL, takip_no) in _haber_verilen:
                return                 # acil uyarısı gittikten sonra yapay zekâ karantinaya alırsa ikinci e-posta gitmez
            _haber_verilen.add((tur, takip_no))
            _bekleyen_sayi[tur] = _bekleyen_sayi.get(tur, 0) + 1
            bekle = max(0.0, _aralik(tur) - (time.time() - _son_gonderim.get(tur, 0.0)))
        _planla(tur, bekle)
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
    bekle(5)
    _isler.clear()
    with _kilit:
        for t in _zamanlayici.values():
            t.cancel()
        _zamanlayici.clear(); _zamani.clear(); _son_gonderim.clear(); _bekleyen_sayi.clear(); _acil_saatleri.clear()
        _durum.update(_BOS_DURUM)
        _haber_verilen.clear()
