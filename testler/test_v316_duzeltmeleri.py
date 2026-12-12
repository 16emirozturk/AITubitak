from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import guvenlik
import i18n


def test_pbkdf2_hash_generator_output_is_accepted_by_role_loader():
    admin_hash = guvenlik.parola_hashle("Admin-Example-2026!", iterasyon=600_000)
    founder_hash = guvenlik.parola_hashle("Founder-Example-2026!", iterasyon=600_000)
    assert guvenlik._pbkdf2_kaydi_gecerli_mi(admin_hash)
    assert guvenlik._pbkdf2_kaydi_gecerli_mi(founder_hash)
    loaded, error = guvenlik.rol_hesaplarini_yukle({"hesaplar": {
        "yonetici": {"username": "school_admin", "password_hash": admin_hash},
        "kurucu": {"username": "project_founder", "password_hash": founder_hash},
    }})
    assert error == ""
    assert set(loaded) == {"yonetici", "kurucu"}


def test_placeholder_hash_is_rejected_with_actionable_error():
    loaded, error = guvenlik.rol_hesaplarini_yukle({"hesaplar": {
        "yonetici": {"username": "school_admin", "password_hash": "BURAYA_YONETICI_PBKDF2_OZETI"},
        "kurucu": {"username": "project_founder", "password_hash": "BURAYA_KURUCU_PBKDF2_OZETI"},
    }})
    assert loaded == {}
    assert "olustur_secrets.py" in error
    assert "TAM" in error


def test_help_center_steps_are_translated_for_all_supported_languages():
    source = [
        "Platformu güvenli biçimde kullanmak için kısa adımlar.",
        "1. Bildirim gönder",
        "2. Takip kodunu sakla",
        "3. Durumu takip et",
        "4. Yetkili incelemesi",
        "Yeni bildirim sayfasında olay türü, ortam ve zaman bilgilerini seçin. Gerçek ad, telefon veya başka kişisel bilgi yazmayın.",
        "Gönderimden sonra oluşan kodu güvenli bir yerde saklayın. Kod, bildirimin durumunu sorgulamak içindir.",
        "Bildirim sorgula alanında takip kodunu girin. Öğrenci ekranında açıklama ve inceleme notları gösterilmez.",
        "Yetkili personel bildirimi insan değerlendirmesiyle inceler. Otomatik sinyaller tek başına karar vermez.",
        "Güvenli Okul, Bozüyük Fen Lisesi'nin anonim bildirim ve takip sistemidir. Acil yardım hattı değildir; acil bir tehlike varsa hemen 112'yi arayın veya rehberlik servisine gidin.",
    ]
    for language in i18n.LANGUAGES:
        if language == "Türkçe":
            continue
        for phrase in source:
            assert i18n.translate(phrase, language) != phrase, (language, phrase)


def test_role_password_hash_error_is_translated_for_all_supported_languages():
    phrase = "Parola özeti geçersiz veya örnek değer olarak bırakılmış. olustur_secrets.py aracını çalıştırıp üretilen tam PBKDF2 değerini Streamlit Secrets alanına yapıştırın."
    for language in i18n.LANGUAGES:
        if language == "Türkçe":
            continue
        assert i18n.translate(phrase, language) != phrase
