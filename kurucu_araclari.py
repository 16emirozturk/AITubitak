"""Kurucu paneli yardımcıları: güvenlik kontrol listesi ve parola gücü (saf Python, test edilebilir)."""
from __future__ import annotations

from datetime import datetime

_ZAMAN = "%Y-%m-%d %H:%M:%S"

VERI_SORUMLUSU_MADDESI = "Veri sorumlusunun adı ve iletişim bilgisi belirlenmeli; sitedeki aydınlatma metninde şu an boş görünüyor."
CANLI_KULLANIM_MADDELERI = (
    VERI_SORUMLUSU_MADDESI,
    "Kayıtların ne kadar saklanacağı ve ne zaman silineceği yazılı olarak belirlenmeli.",
    "Kayıtlar ABD'deki sunucularda tutulur; yurt dışına veri aktarımı KVKK açısından hukuken değerlendirilmeli.",
    "Bildirimlere kimin, kaç saat içinde bakacağı belirlenmeli.",
    "Acil durumda izlenecek adımlar ve rehberlik servisiyle iş akışı yazılı olmalı.",
    "İstismar veya şiddet şüphesinde yasal bildirim yükümlülüğü bu siteden bağımsızdır; yetkili makamlara bildirim geciktirilmemeli.",
    "Site bağımsız bir güvenlik testinden geçirilmeli.",
)


def parola_gucu(parola: str) -> list[str]:
    """Eksiklerin listesini döndürür; boş liste = yeterince güçlü."""
    eksik = []
    if len(parola) < 12:
        eksik.append("en az 12 karakter olmalı")
    if parola.lower() == parola:
        eksik.append("en az bir büyük harf içermeli")
    if parola.upper() == parola:
        eksik.append("en az bir küçük harf içermeli")
    if not any(c.isdigit() for c in parola):
        eksik.append("en az bir rakam içermeli")
    return eksik


def gun_farki(zaman: str | None, simdi: str) -> float | None:
    if not zaman:
        return None
    try:
        return (datetime.strptime(simdi, _ZAMAN) - datetime.strptime(zaman, _ZAMAN)).total_seconds() / 86400
    except ValueError:
        return None


def kontrol_listesi(*, hesap_hatasi: str, ayni_kullanici: bool, demo_modu: bool, ai_acik: bool,
                    ai_zorla_kapali: bool, son_yedek_gun: float | None, basarisiz_24s: int,
                    bildirim_alimi_acik: bool, db_boyut_mb: float, uzak_yedek: str = "yok",
                    kurucu_2fa=None, yonetici_2fa=None, ogretmen_2fa: tuple[int, int] | None = None, gunluk: str | None = None) -> list[dict]:
    """Her madde: {"durum": "ok"|"oneri"|"uyari"|"hata", "baslik": ..., "ayrinti": ...}. Gizli bilgi içermez."""
    L = []

    def ekle(durum, baslik, ayrinti):
        L.append({"durum": durum, "baslik": baslik, "ayrinti": ayrinti})

    if hesap_hatasi:
        ekle("hata", "Hesap yapılandırması", "Secrets içindeki yönetici/kurucu hesabı geçersiz.")
    else:
        ekle("ok", "Hesap yapılandırması", "Yönetici ve kurucu hesapları tanımlı, parolalar PBKDF2 özetiyle saklanıyor.")
    if ayni_kullanici:
        ekle("hata", "Ayrı hesaplar", "Yönetici ve kurucu aynı kullanıcı adını kullanıyor.")
    else:
        ekle("ok", "Ayrı hesaplar", "Yönetici ve kurucu ayrı hesaplar.")
    for _ad, _d in (("Kurucu", kurucu_2fa), ("Yönetici", yonetici_2fa)):
        if _d == "hata":
            ekle("hata", f"{_ad} iki adımlı doğrulama", "Secrets'taki totp_secret geçersiz; bu hesabın girişi kapalı. Satırı düzeltin veya silin.")
        elif _d is True:
            ekle("ok", f"{_ad} iki adımlı doğrulama", "Açık; parola sızsa bile telefondaki kod olmadan girilemez.")
        elif _d is False:
            ekle("oneri" if _ad == "Yönetici" else "uyari", f"{_ad} iki adımlı doğrulama",
                 "Kapalı. Aşağıdaki bölümden kurabilirsiniz (isteğe bağlı, önerilir).")
    if ogretmen_2fa and ogretmen_2fa[1]:
        if ogretmen_2fa[0] == ogretmen_2fa[1]:
            ekle("ok", "Öğretmen iki adımlı doğrulama", "Tüm öğretmen hesaplarında açık.")
        else:
            ekle("oneri", "Öğretmen iki adımlı doğrulama", "Bazı öğretmen hesaplarında kapalı. Aşağıdaki bölümden kurabilirsiniz.")
    if gunluk == "saglam":
        ekle("ok", "Günlük mührü", "Yönetim günlüğünün zincirli imzası tutarlı.")
    elif gunluk == "bozuk":
        ekle("hata", "Günlük mührü", "Yönetim günlüğünde değişiklik tespit edildi. Yönetim günlüğü sayfasına bakın.")
    elif gunluk == "anahtar_degisti":
        ekle("uyari", "Günlük mührü", "Mühür anahtarı değişmiş; eski kayıtlar doğrulanamıyor.")
    if demo_modu:
        ekle("uyari", "Demo modu", "Secrets'ta demo_modu açık. Gerçek kullanımda kapatın (\"false\").")
    else:
        ekle("ok", "Demo modu", "Kapalı.")
    if ai_zorla_kapali:
        ekle("uyari", "Yapay zekâ", "Kurucu tarafından kapatıldı; yalnızca yerel kurallar çalışıyor.")
    elif ai_acik:
        ekle("ok", "Yapay zekâ", "Açık; servise yalnızca maskelenmiş metin gidiyor.")
    else:
        ekle("uyari", "Yapay zekâ", "Anahtar tanımlı değil; yerel kurallar çalışıyor.")
    if son_yedek_gun is None:
        ekle("uyari", "Veritabanı yedeği", "Yedek alındığına dair kayıt yok. Yedekleme sayfasından yedek alın.")
    elif son_yedek_gun > 7:
        ekle("uyari", "Veritabanı yedeği", f"Son yedek {int(son_yedek_gun)} gün önce alındı.")
    else:
        ekle("ok", "Veritabanı yedeği", "Son 7 gün içinde yedek alındı.")
    if basarisiz_24s >= 20:
        ekle("hata", "Giriş denemeleri", f"Son 24 saatte {basarisiz_24s} başarısız giriş denemesi var.")
    elif basarisiz_24s >= 5:
        ekle("uyari", "Giriş denemeleri", f"Son 24 saatte {basarisiz_24s} başarısız giriş denemesi var.")
    else:
        ekle("ok", "Giriş denemeleri", f"Son 24 saatte {basarisiz_24s} başarısız deneme.")
    if not bildirim_alimi_acik:
        ekle("uyari", "Bildirim alımı", "Yeni bildirim alımı durdurulmuş durumda.")
    else:
        ekle("ok", "Bildirim alımı", "Açık.")
    if uzak_yedek == "ok":
        ekle("ok", "Kalıcı (uzak) yedek", "Şifreli yedek özel depoya yazılıyor.")
    elif uzak_yedek == "hata":
        ekle("hata", "Kalıcı (uzak) yedek", "Son uzak yedekleme başarısız oldu; Kurucu panelindeki hata mesajına bakın.")
    else:
        ekle("uyari", "Kalıcı (uzak) yedek", "Tanımlı değil. Site yeniden başlarsa kayıtlar silinebilir.")
    ekle("ok", "Veritabanı boyutu", f"{db_boyut_mb:.2f} MB")
    return L
