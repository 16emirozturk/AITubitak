"""Streamlit uygulamasını gerçek tarayıcıyla açar; uyuyorsa uyandırır.

Yalnızca herkese açık ana sayfayı ziyaret eder. Hiçbir veri göndermez, form doldurmaz.
"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "https://aitubitak-11.streamlit.app/")
WAKE_TEXTS = ("get this app back up", "Yes, get this app back up")
OK_TEXTS = ("GÜVENLİ OKUL", "Güvenli Okul", "Safe School", "Yeni bildirim", "New report")


def uygulama_acik(page) -> bool:
    for frame in page.frames:
        try:
            govde = frame.inner_text("body", timeout=3000)
        except Exception:
            continue
        if any(t.lower() in govde.lower() for t in OK_TEXTS):
            return True
    return False


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        time.sleep(5)
        # Uyuyorsa "uyandır" düğmesine bas
        for text in WAKE_TEXTS:
            btn = page.get_by_text(text, exact=False)
            if btn.count():
                print("Uygulama uyuyordu, uyandırılıyor...")
                btn.first.click()
                break
        for _ in range(24):  # en çok ~2 dakika bekle
            if uygulama_acik(page):
                print("Uygulama açık.")
                browser.close()
                return 0
            time.sleep(5)
        print("Uygulama açılamadı veya beklenen metin bulunamadı.", file=sys.stderr)
        browser.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
