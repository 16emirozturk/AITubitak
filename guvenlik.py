"""Kimlik doğrulama yardımcıları ve kişisel veri maskeleme.

Streamlit'e bağımlı değildir; bağımsız test edilebilir.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import struct
import time
import urllib.parse

_PBKDF2_ONEK = "pbkdf2_sha256"
_PBKDF2_ITERASYON = 600_000


# ---------------------------------------------------------------- parola
def _b(metin: str) -> bytes:
    return metin.encode("utf-8")


def sabit_zamanli_esit(a: str, b: str) -> bool:
    """hmac.compare_digest str ile yalnızca ASCII kabul eder (ş, ğ, ı TypeError verir);
    bu yüzden UTF-8 bayta çevrilir."""
    return hmac.compare_digest(_b(a), _b(b))


def parola_hashle(parola: str, iterasyon: int = _PBKDF2_ITERASYON) -> str:
    tuz = secrets.token_bytes(16)
    ozet = hashlib.pbkdf2_hmac("sha256", _b(parola), tuz, iterasyon)
    return f"{_PBKDF2_ONEK}${iterasyon}${tuz.hex()}${ozet.hex()}"


def parola_dogru_mu(parola: str, kayit: str) -> bool:
    """`kayit` PBKDF2 özeti ya da (yalnızca geliştirme için) düz metin olabilir."""
    if not kayit:
        return False
    if kayit.startswith(_PBKDF2_ONEK + "$"):
        try:
            _, it, tuz, ozet = kayit.split("$")
            hesap = hashlib.pbkdf2_hmac("sha256", _b(parola), bytes.fromhex(tuz), int(it))
            return hmac.compare_digest(hesap, bytes.fromhex(ozet))
        except (ValueError, TypeError):
            return False
    return sabit_zamanli_esit(parola, kayit)


def kimlik_dogrula(kullanici: str, parola: str, beklenen_kullanici: str, beklenen_parola: str) -> bool:
    """İki kontrol de her zaman çalışır (hangisinin hatalı olduğu zamanlamadan sızmaz)."""
    k = sabit_zamanli_esit(kullanici, beklenen_kullanici) if beklenen_kullanici else False
    p = parola_dogru_mu(parola, beklenen_parola)
    return k and p

_GORUNMEZ = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00a0"), None)
_TIRNAKLAR = "\"'\u201c\u201d\u2018\u2019`"


def ozet_temizle(kayit) -> str:
    """Secrets'a yapıştırırken oluşabilen bozulmaları düzeltir (özetin içeriğini değiştirmez):
    görünmez karakterler, satır sonu/boşluk, akıllı tırnaklar, 'password_hash =' öneki, sondaki virgül."""
    metin = str(kayit if kayit is not None else "").translate(_GORUNMEZ)
    metin = "".join(metin.split())          # özet boşluk içermez; satır bölünmesi de temizlenir
    if "=" in metin and metin.lower().startswith("password_hash"):
        metin = metin.split("=", 1)[1]
    return metin.strip(_TIRNAKLAR + ",;")


def pbkdf2_sorunu(kayit) -> str:
    """Özet geçersizse nedenini (gizli bilgi içermeden) açıklar; geçerliyse boş döndürür."""
    k = ozet_temizle(kayit)
    if not k:
        return "değer boş"
    if k.startswith("BURAYA") or "BURAYA_" in k:
        return "örnek yer tutucu (BURAYA_...) değiştirilmemiş"
    if not k.startswith(_PBKDF2_ONEK + "$"):
        return "değer 'pbkdf2_sha256$' ile başlamıyor (parola yazılmış olabilir; özet gerekir)"
    parcalar = k.split("$")
    if len(parcalar) != 4:
        return f"özet 4 parçadan oluşmalı ($ ile ayrılmış), {len(parcalar)} parça bulundu (eksik/fazla kopyalanmış olabilir)"
    _, iterasyon, tuz_hex, ozet_hex = parcalar
    try:
        n = int(iterasyon)
    except ValueError:
        return "yineleme sayısı sayı değil"
    if not 100_000 <= n <= 1_000_000:
        return f"yineleme sayısı desteklenen aralıkta değil ({n})"
    try:
        tuz = bytes.fromhex(tuz_hex)
        ozet = bytes.fromhex(ozet_hex)
    except ValueError:
        return "tuz/özet onaltılık (0-9, a-f) değil; '...' veya başka karakter karışmış olabilir"
    if len(tuz) < 16:
        return f"tuz kısa ({len(tuz)} bayt; en az 16 gerekir) — özet kesilmiş olabilir"
    if len(ozet) != 32:
        return f"özet kısmı {len(ozet) * 2} karakter, 64 olmalı — özet kesilmiş olabilir"
    return ""


def _pbkdf2_kaydi_gecerli_mi(kayit: str) -> bool:
    """PBKDF2 kayıt biçimini doğrular."""
    return pbkdf2_sorunu(kayit) == ""


def yonetici_hesaplarini_yukle(secret_ayarlari) -> tuple[list[dict[str, str]], str]:
    """Streamlit secrets içinden birden çok yöneticiyi güvenli biçimde yükler.

    Yeni biçim: [admins.mudur] / [admins.rehberlik]. Her hesap PBKDF2 özeti
    kullanmalıdır. Eski [admin] biçimi, geçişi kolaylaştırmak için desteklenir.
    Dönüş: (hesap listesi, hata mesajı).
    """
    try:
        coklu_ayar_var = "admins" in secret_ayarlari
    except Exception:
        coklu_ayar_var = False

    if coklu_ayar_var:
        try:
            coklu_ayar = secret_ayarlari["admins"]
            kayitlar = list(coklu_ayar.items())
        except Exception:
            return [], "[admins] bölümü geçerli bir TOML tablosu olmalıdır."

        if not kayitlar:
            return [], "[admins] altında en az bir yönetici hesabı tanımlanmalıdır."
        if len(kayitlar) > 10:
            return [], "En fazla 10 yönetici hesabı tanımlanabilir."

        hesaplar: list[dict[str, str]] = []
        gorulen_kullanicilar: set[str] = set()
        for hesap_etiketi, ayar in kayitlar:
            if not hasattr(ayar, "get"):
                return [], f"'{hesap_etiketi}' hesabı geçerli bir TOML alt tablosu değil."

            kullanici = str(ayar.get("username", "")).strip()
            parola_hash = ozet_temizle(ayar.get("password_hash", ""))
            if not kullanici or not parola_hash:
                return [], f"'{hesap_etiketi}' hesabında username ve password_hash zorunludur."
            if len(kullanici) > 64:
                return [], "Yönetici kullanıcı adı 64 karakterden uzun olamaz."
            if not _pbkdf2_kaydi_gecerli_mi(parola_hash):
                return [], (
                    f"'{hesap_etiketi}' hesabının password_hash değeri geçersiz. "
                    "guvenlik.parola_hashle() ile yeni PBKDF2 özeti oluşturun."
                )

            anahtar = kullanici.casefold()
            if anahtar in gorulen_kullanicilar:
                return [], "Yönetici kullanıcı adları büyük/küçük harf farkı olmadan benzersiz olmalıdır."
            gorulen_kullanicilar.add(anahtar)
            hesaplar.append({"username": kullanici, "password_hash": parola_hash})

        return hesaplar, ""

    # Eski tek hesap biçimine geçici geriye dönük uyumluluk.
    try:
        eski_ayar = secret_ayarlari.get("admin", {})
    except Exception:
        eski_ayar = {}
    if hasattr(eski_ayar, "get"):
        eski_kullanici = str(eski_ayar.get("username", "")).strip()
        eski_parola = str(eski_ayar.get("password_hash") or eski_ayar.get("password") or "")
        if eski_kullanici and eski_parola:
            return [{"username": eski_kullanici, "password_hash": eski_parola}], ""

    return [], ""


def kimlik_dogrula_hesaplar(kullanici: str, parola: str, hesaplar) -> str | None:
    """Çoklu yönetici doğrulaması; doğruysa hesap kullanıcı adını, değilse None döndürür.

    Her hesap için parola kontrolü yapılır ve tüm hatalarda aynı genel sonuç kullanılır.
    Kullanıcı adları trim + Unicode casefold ile büyük/küçük harfe duyarsızdır.
    """
    girilen_kullanici = str(kullanici or "").strip().casefold()
    girilen_parola = str(parola or "")
    eslesen_yonetici = None

    try:
        hesap_listesi = list(hesaplar)
    except (TypeError, ValueError):
        return None

    for hesap in hesap_listesi:
        if not hasattr(hesap, "get"):
            continue
        beklenen_kullanici = str(hesap.get("username", "")).strip()
        kayitli_parola = str(hesap.get("password_hash") or hesap.get("password") or "")
        kullanici_dogru = (
            sabit_zamanli_esit(girilen_kullanici, beklenen_kullanici.casefold())
            if beklenen_kullanici else False
        )
        parola_dogru = parola_dogru_mu(girilen_parola, kayitli_parola)
        if kullanici_dogru and parola_dogru:
            eslesen_yonetici = beklenen_kullanici

    return eslesen_yonetici


# ------------------------------------------------------ iki ayrı yönetici rolü
ROL_ETIKETLERI = {"yonetici": "Yönetici", "kurucu": "Kurucu"}
_TOTP_HATASI = ("totp_secret geçersiz: Base32 (A-Z, 2-7) ve en az 16 karakter olmalıdır. "
                "Secrets'taki satırı düzeltin veya silin.")

# Veri minimizasyonu ilkesi: Kurucu teknik/araştırma alanlarını görür ancak
# bireysel bildirim açıklamalarına, takip kodlarına veya CSV dışa aktarımına erişemez.
SAYFA_YETKILERI = {
    "Bildirim inceleme": frozenset({"yonetici"}),
    "Etki Merkezi": frozenset({"yonetici"}),
    "Önleyici çalışma takvimi": frozenset({"yonetici"}),
    "Yönetici bildirim merkezi": frozenset({"yonetici"}),
    "İstatistikler": frozenset({"yonetici", "kurucu"}),
    "Trend ve ortam": frozenset({"yonetici", "kurucu"}),
    # Toplu ve kimliksiz PDF raporu iki yönetim rolüne de açıktır.
    "PDF proje raporu": frozenset({"yonetici", "kurucu"}),
    "Yönetim günlüğü": frozenset({"kurucu"}),
    "Kurucu kontrol paneli": frozenset({"kurucu"}),
    "Güvenlik merkezi": frozenset({"kurucu"}),
    "Öğretmen hesapları": frozenset({"kurucu"}),
    "Yedekleme ve geri yükleme": frozenset({"kurucu"}),
}
KORUMALI_SAYFALAR = frozenset(SAYFA_YETKILERI)


def sayfaya_erisim_var_mi(rol: str, sayfa: str) -> bool:
    """Bir rolün ilgili yönetim sayfasına erişip erişemediğini döndürür."""
    return rol in SAYFA_YETKILERI.get(sayfa, frozenset())


def rol_hesaplarini_yukle(secret_ayarlari) -> tuple[dict[str, dict[str, str]], str]:
    """Streamlit Secrets içindeki [hesaplar.yonetici] ve [hesaplar.kurucu] bölümlerini yükler.

    Her rolde tek hesap vardır. Kullanıcı adları benzersiz, parola alanları PBKDF2
    özetli olmalıdır. Eski [admins] listesi roller belirtmediğinden otomatik yetki
    ataması yapılmaz; yapılandırma açıkça güncellenmelidir.
    """
    try:
        tum_hesaplar = secret_ayarlari.get("hesaplar", {})
    except Exception:
        tum_hesaplar = {}
    if not hasattr(tum_hesaplar, "get"):
        return {}, "[hesaplar] bölümü geçerli bir TOML tablosu olmalıdır."

    sonuc: dict[str, dict[str, str]] = {}
    kullanici_adlari: set[str] = set()
    for rol in ("yonetici", "kurucu"):
        try:
            ayar = tum_hesaplar.get(rol, {})
        except Exception:
            ayar = {}
        if not hasattr(ayar, "get"):
            return {}, f"[hesaplar.{rol}] geçerli bir TOML alt tablosu olmalıdır."

        if rol == "yonetici" and not str(ayar.get("username", "")).strip() and not str(ayar.get("password_hash", "")).strip():
            continue   # v3.20: ortak Yönetici hesabı hiç tanımlanmamışsa (yalnızca öğretmen hesapları) sorun değildir
        kullanici = str(ayar.get("username", "")).strip()
        parola_hash = ozet_temizle(ayar.get("password_hash", ""))
        if not kullanici or not parola_hash:
            return {}, (f"[hesaplar.{rol}] bölümünde username ve password_hash zorunludur. "
                        "İki hesap da tanımlanmalıdır.")
        if len(kullanici) < 3 or len(kullanici) > 64:
            return {}, f"{ROL_ETIKETLERI[rol]} kullanıcı adı 3-64 karakter olmalıdır."
        if not _pbkdf2_kaydi_gecerli_mi(parola_hash):
            return {}, (f"[hesaplar.{rol}] password_hash geçersiz veya örnek değer olarak bırakılmış. "
                        f"Neden: {pbkdf2_sorunu(parola_hash)}. "
                        "Streamlit Secrets alanındaki değeri, proje ZIP'indeki olustur_secrets.py "
                        "aracının ürettiği TAM pbkdf2_sha256$... satırıyla değiştirin. "
                        "Tırnakları koruyun; başına/sonuna açıklama veya üç nokta eklemeyin.")
        anahtar = kullanici.casefold()
        if anahtar in kullanici_adlari:
            return {}, "Yönetici ve kurucu kullanıcı adları birbirinden farklı olmalıdır."
        kullanici_adlari.add(anahtar)
        sonuc[rol] = {"role": rol, "username": kullanici, "password_hash": parola_hash}
        totp = str(ayar.get("totp_secret", "") or "").strip()
        if totp:
            if totp_anahtar_gecerli_mi(totp):
                sonuc[rol]["totp_secret"] = re.sub(r"[\s-]", "", totp).upper()
            else:
                # Yalnızca bu hesabın girişi kapanır (parolayla 2. adımsız girilmez); diğer rol etkilenmez.
                sonuc[rol]["totp_hatasi"] = _TOTP_HATASI

    if "kurucu" not in sonuc:
        return {}, "[hesaplar.kurucu] bölümünde username ve password_hash zorunludur. Kurucu hesabı tanımlanmalıdır."
    return sonuc, ""


_OGRETMEN_AD = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
MAKS_OGRETMEN = 5   # v3.25: en çok 5 öğretmen hesabı


def ogretmen_hesaplarini_yukle(secret_ayarlari, yasakli: set[str] | None = None) -> tuple[dict[str, dict[str, str]], list[str]]:
    """[hesaplar.ogretmenler.<ad>] bölümlerini yükler (her biri password_hash zorunlu; username verilmezse <ad>).

    Geçersiz bir hesap diğerlerini ETKİLEMEZ: atlanır ve hata listesine yazılır. Dönüş: ({küçük harfli ad: hesap}, [hata]).
    Öğretmenler Yönetici yetkisiyle girer (rol 'yonetici') ama kendi kullanıcı adlarıyla izlenir ve ayrı askıya alınabilir.
    """
    yasakli = {y.casefold() for y in (yasakli or set())}
    try:
        tablo = secret_ayarlari.get("hesaplar", {}).get("ogretmenler", {})
    except Exception:
        tablo = {}
    if not hasattr(tablo, "items"):
        return {}, ["[hesaplar.ogretmenler] geçerli bir TOML tablosu olmalıdır."]
    sonuc: dict[str, dict[str, str]] = {}
    hatalar: list[str] = []
    for anahtar, ayar in list(tablo.items()):
        if not hasattr(ayar, "get"):
            hatalar.append(f"[hesaplar.ogretmenler.{anahtar}] geçerli bir alt tablo olmalıdır.")
            continue
        ad = str(ayar.get("username", "") or anahtar).strip()
        k = ad.casefold()
        if not _OGRETMEN_AD.match(k):
            hatalar.append(f"{anahtar}: kullanıcı adı 3-64 karakter olmalı (harf, rakam, nokta, tire, alt çizgi).")
        elif k in yasakli:
            hatalar.append(f"{ad}: bu kullanıcı adı Yönetici veya Kurucu hesabıyla aynı.")
        elif k in sonuc:
            hatalar.append(f"{ad}: kullanıcı adı tekrar ediyor.")
        elif len(sonuc) >= MAKS_OGRETMEN:
            hatalar.append(f"{ad}: en çok {MAKS_OGRETMEN} öğretmen hesabı desteklenir.")
        else:
            ozet = ozet_temizle(ayar.get("password_hash", ""))
            if not ozet or not _pbkdf2_kaydi_gecerli_mi(ozet):
                hatalar.append(f"{ad}: password_hash geçersiz veya henüz ayarlanmamış (hesap kapalı).")
            else:
                sonuc[k] = {"role": "yonetici", "username": ad, "password_hash": ozet, "tur": "ogretmen",
                            "bolum": str(anahtar)}
                totp = str(ayar.get("totp_secret", "") or "").strip()      # v3.27: öğretmenler için de isteğe bağlı 2FA
                if totp and totp_anahtar_gecerli_mi(totp):
                    sonuc[k]["totp_secret"] = re.sub(r"[\s-]", "", totp).upper()
                elif totp:      # geçersiz anahtar yalnızca bu hesabı kapatır; parolayla 2. adımsız girilmez
                    sonuc[k]["totp_hatasi"] = _TOTP_HATASI
                    hatalar.append(f"{ad}: {_TOTP_HATASI}")
    return sonuc, hatalar


_BOS_HESAP_OZETI = f"{_PBKDF2_ONEK}${_PBKDF2_ITERASYON}${'00' * 16}${'00' * 32}"


def kimlik_dogrula_rol(kullanici: str, parola: str, hesap) -> bool:
    """Yalnızca kendisine ait giriş ekranındaki tek hesabı doğrular."""
    beklenen_kullanici = str(hesap.get("username", "")) if hasattr(hesap, "get") else ""
    kayitli_parola = ozet_temizle(hesap.get("password_hash", "")) if hasattr(hesap, "get") else ""
    girilen_kullanici = str(kullanici or "").strip().casefold()
    kullanici_dogru = (
        sabit_zamanli_esit(girilen_kullanici, beklenen_kullanici.casefold())
        if beklenen_kullanici else False
    )
    # Hesap yoksa da aynı süre harcanır: yanıt süresinden hesabın var olup olmadığı anlaşılmasın (v3.28).
    parola_dogru = parola_dogru_mu(str(parola or ""), kayitli_parola or _BOS_HESAP_OZETI) and bool(kayitli_parola)
    return kullanici_dogru and parola_dogru


# ------------------------------------------------- iki adımlı doğrulama (TOTP)
# RFC 6238 / RFC 4226; yalnızca standart kütüphane. Google/Microsoft Authenticator ile uyumludur.
TOTP_ADIM_SN = 30
TOTP_HANE = 6


def totp_anahtar_uret() -> str:
    """20 baytlık rastgele anahtar, Base32 (dolgusuz). Yalnızca Streamlit Secrets'a yazılmalıdır."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def totp_anahtar_gecerli_mi(anahtar: str) -> bool:
    a = re.sub(r"[\s-]", "", str(anahtar or "")).upper()
    if not re.fullmatch(r"[A-Z2-7]{16,64}", a):
        return False
    try:
        base64.b32decode(a + "=" * (-len(a) % 8))
    except Exception:
        return False
    return True


def _totp_ham(anahtar: str, sayac: int) -> str:
    a = re.sub(r"[\s-]", "", str(anahtar)).upper()
    ham = base64.b32decode(a + "=" * (-len(a) % 8))
    mac = hmac.new(ham, struct.pack(">Q", sayac), hashlib.sha1).digest()
    ofs = mac[-1] & 0x0F
    kod = (struct.unpack(">I", mac[ofs:ofs + 4])[0] & 0x7FFFFFFF) % (10 ** TOTP_HANE)
    return str(kod).zfill(TOTP_HANE)


def totp_kod(anahtar: str, simdi: float | None = None) -> str:
    return _totp_ham(anahtar, int((time.time() if simdi is None else simdi) // TOTP_ADIM_SN))


def totp_dogrula(anahtar: str, kod: str, simdi: float | None = None, pencere: int = 1) -> int | None:
    """Kod doğruysa eşleşen 30 sn'lik adım numarasını, değilse None döndürür (±pencere adım saat sapması)."""
    kod = re.sub(r"\s", "", str(kod or ""))
    if not re.fullmatch(r"\d{6}", kod) or not totp_anahtar_gecerli_mi(anahtar):
        return None
    sayac = int((time.time() if simdi is None else simdi) // TOTP_ADIM_SN)
    bulunan = None
    for k in range(sayac - pencere, sayac + pencere + 1):   # tüm pencere taranır (zamanlama sabit)
        if hmac.compare_digest(_totp_ham(anahtar, k), kod):
            bulunan = k
    return bulunan


def totp_uri(anahtar: str, hesap_adi: str, yayinci: str = "GuvenliOkul") -> str:
    etiket = urllib.parse.quote(f"{yayinci}:{hesap_adi}")
    a = re.sub(r"[\s-]", "", str(anahtar)).upper()
    return (f"otpauth://totp/{etiket}?secret={a}&issuer={urllib.parse.quote(yayinci)}"
            f"&algorithm=SHA1&digits={TOTP_HANE}&period={TOTP_ADIM_SN}")


# ------------------------------------------------------ kişisel veri maskeleme
def tc_kimlik_gecerli_mi(deger: str) -> bool:
    if not re.fullmatch(r"[1-9]\d{10}", deger):
        return False
    d = [int(c) for c in deger]
    if (sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10 != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


_IBAN = re.compile(r"(?<![A-Za-z0-9])TR\d{2}(?:\s?\d{4}){5}\s?\d{2}(?!\d)", re.I)
_EPOSTA = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
_TC = re.compile(r"(?<!\d)\d{11}(?!\d)")
_TC_ANAHTAR = re.compile(r"(?i)((?<![\w])(?:t\.?\s?c\.?|kimlik)(?:\s+kimlik)?(?:\s+(?:no|numarası|numaram|num))?\.?\s*[:\-]?\s*)"
                         r"(\d(?:[\s.\-]?\d){10})(?!\d)")
_TC_BOSLUKLU = re.compile(r"(?<!\d)\d(?:[\s.\-]\d){10}(?!\d)|(?<!\d)\d{3}[\s.\-]\d{3}[\s.\-]\d{3}[\s.\-]\d{2}(?!\d)")
_KART = re.compile(r"(?<!\d)(?:\d[ \-]?){15}\d(?!\d)")
_TELEFON = re.compile(
    r"(?<!\d)(?:\+?90[\s\-]*|0[\s\-]*)?\(?5\d{2}\)?[\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}(?!\d)"
)


def _luhn(deger: str) -> bool:
    r = [int(c) for c in re.sub(r"\D", "", deger)]
    if len(r) != 16:
        return False
    r.reverse()
    return sum(x if i % 2 == 0 else (x * 2 - 9 if x * 2 > 9 else x * 2) for i, x in enumerate(r)) % 10 == 0


def hassas_veri_maskele(metin: str) -> tuple[str, list[str]]:
    """Serbest metindeki T.C. kimlik no, telefon, e-posta ve IBAN'ı maskeler.

    Dönüş: (maskeli_metin, bulunan_türler). Ad-soyad, adres, okul numarası gibi
    yapısız bilgileri yakalayamaz; bu yüzden kullanıcı uyarısı ayrıca gereklidir.
    """
    bulunan: set[str] = set()

    def degistir(etiket, tur, kosul=None):
        def _f(m):
            if kosul and not kosul(m.group(0)):
                return m.group(0)
            bulunan.add(tur)
            return etiket
        return _f

    metin = _IBAN.sub(degistir("[IBAN]", "IBAN"), metin)
    metin = _EPOSTA.sub(degistir("[E-POSTA]", "e-posta"), metin)
    # 'T.C. 123...' / 'kimlik no: 123...' gibi anahtar kelimeli 11 haneli sayı, sağlama geçmese de maskelenir
    def _tc_anahtar(m):
        bulunan.add("T.C. kimlik no")
        return m.group(1) + "[T.C. KİMLİK NO]"
    metin = _TC_ANAHTAR.sub(_tc_anahtar, metin)
    metin = _KART.sub(degistir("[KART NO]", "kart no", _luhn), metin)
    metin = _TC_BOSLUKLU.sub(degistir("[T.C. KİMLİK NO]", "T.C. kimlik no",
                                      lambda x: tc_kimlik_gecerli_mi(re.sub(r"\D", "", x))), metin)
    metin = _TC.sub(degistir("[T.C. KİMLİK NO]", "T.C. kimlik no", tc_kimlik_gecerli_mi), metin)
    metin = _TELEFON.sub(degistir("[TELEFON]", "telefon"), metin)
    return metin, sorted(bulunan)


# ------------------------------------------------------------- düz yazı gösterimi
_MD_OZEL = re.compile(r"([\\`*_\[\]<>!$~|:#])")


def duz_metin(metin) -> str:
    """v3.28: yapay zekâdan veya kullanıcıdan gelen metni Markdown içinde DÜZ YAZI yapar (resim, bağlantı, biçim çalışmaz)."""
    tek_satir = " ".join(str(metin if metin is not None else "").split())
    # Adres ve e-postalar kaçışa rağmen kendiliğinden bağlantı olur; görünmez birleştirici (U+2060) bunu önler.
    tek_satir = re.sub(r"(?i)(https?:|www)(?=//|\.)", "\\1\u2060", tek_satir).replace("@", "\u2060@")
    return _MD_OZEL.sub(r"\\\1", tek_satir)


# ------------------------------------------------------------- dışa aktarım
def csv_hucre_temizle(deger) -> str:
    """CSV/Excel formül enjeksiyonunu (=, +, -, @ ile başlayan hücreler) etkisizleştirir."""
    s = "" if deger is None else str(deger)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s
