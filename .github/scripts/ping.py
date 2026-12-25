"""Yanındayım (Streamlit Cloud) uygulamasını gerçek tarayıcıyla açar; uyuyorsa uyandırır.

- Yalnızca herkese açık ana sayfayı ziyaret eder. Veri göndermez, form doldurmaz, giriş yapmaz.
- Uyku ekranındaki "Yes, get this app back up!" düğmesine basar.
- Uygulama gerçekten açılınca oturumu bir süre açık tutar (WebSocket oturumu = gerçek ziyaret).
- Başarısız olursa ekran görüntüsünü ping_cikti/ klasörüne yazar (Actions'ta indirilebilir).

Ortam değişkenleri:
  APP_URL      Ziyaret edilecek adres(ler), virgülle ayrılabilir.
  CHROME_PATH  (isteğe bağlı) Playwright yerine kurulu bir Chrome kullanmak için.
"""
import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URLS = [u.strip() for u in os.environ.get("APP_URL", "https://yanindayim.streamlit.app/").split(",") if u.strip()]
CIKTI = Path(os.environ.get("PING_CIKTI", "ping_cikti"))

UYANDIR = re.compile(r"get this app back up", re.I)
UYKU_METNI = ("gone to sleep", "zzzz", "wake it back up")
HATA_METNI = ("app not found", "does not exist", "you do not have access", "404")
ACIK_SECICI = '[data-testid="stAppViewContainer"], [data-testid="stApp"], [data-testid="stSidebar"]'
# Yalnız boş Streamlit iskeleti değil, ana sayfanın (veya bakım ekranının) kendi yazısı aranır.
ACIK_METNI = ("kimliğini vermeden bildir", "nasıl kullanılır", "bakımdayız")

BEKLEME_SN = 150      # uygulamanın açılması için en çok bekleme
OTURUM_SN = 20        # açıldıktan sonra oturumu açık tutma süresi
DENEME = 2


def tum_metin(page) -> str:
    parcalar = []
    for frame in page.frames:
        try:
            parcalar.append(frame.inner_text("body", timeout=2000))
        except Exception:
            pass
    return "\n".join(parcalar).lower()


def uygulama_acik(page) -> bool:
    iskelet = False
    for frame in page.frames:
        try:
            iskelet = iskelet or bool(frame.locator(ACIK_SECICI).count())
        except Exception:
            pass
    metin = tum_metin(page)
    return iskelet and any(t in metin for t in ACIK_METNI)


def uyandir_dugmesine_bas(page) -> bool:
    for frame in page.frames:
        try:
            btn = frame.get_by_role("button", name=UYANDIR)
            if not btn.count():
                btn = frame.get_by_text(UYANDIR)
            if btn.count():
                btn.first.click(timeout=10000)
                return True
        except Exception:
            pass
    return False


def ziyaret(browser, url: str, deneme: int) -> bool:
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    try:
        print(f"[{deneme}] Açılıyor: {url}")
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        bitis = time.time() + BEKLEME_SN
        basildi = False
        while time.time() < bitis:
            if uygulama_acik(page):
                print(f"[{deneme}] Uygulama açık. Oturum {OTURUM_SN} sn açık tutuluyor.")
                page.wait_for_timeout(OTURUM_SN * 1000)
                print(f"[{deneme}] Son adres: {page.url}")
                return True
            metin = tum_metin(page)
            if not basildi and (any(t in metin for t in UYKU_METNI) or UYANDIR.search(metin)):
                if uyandir_dugmesine_bas(page):
                    basildi = True
                    print(f"[{deneme}] Uygulama uyuyordu; uyandırma düğmesine basıldı.")
            if any(t in metin for t in HATA_METNI) and not basildi:
                print(f"[{deneme}] Uyarı: sayfada hata metni var (adres yanlış olabilir).")
            page.wait_for_timeout(5000)
        CIKTI.mkdir(parents=True, exist_ok=True)
        resim = CIKTI / f"basarisiz_{deneme}.png"
        page.screenshot(path=str(resim), full_page=True)
        (CIKTI / f"basarisiz_{deneme}.txt").write_text(f"URL: {page.url}\n\n{tum_metin(page)[:4000]}", encoding="utf-8")
        print(f"[{deneme}] Açılmadı. Ekran görüntüsü: {resim}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"[{deneme}] Hata: {e}", file=sys.stderr)
        return False
    finally:
        page.close()


def main() -> int:
    tamam = True
    with sync_playwright() as p:
        secenek = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        browser = p.chromium.launch(**secenek)
        for url in URLS:
            ok = any(ziyaret(browser, url, d) for d in range(1, DENEME + 1))
            print(("BAŞARILI: " if ok else "BAŞARISIZ: ") + url)
            tamam = tamam and ok
        browser.close()
    return 0 if tamam else 1


if __name__ == "__main__":
    sys.exit(main())
