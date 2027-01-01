"""Güvenli Okul — bildirim ve takip platformu (Streamlit, sürüm 3.2).

Mimari: app.py (arayüz) · db.py (veri) · guvenlik.py (kimlik/maskeleme) ·
hakaret_tespiti.py (kural tabanlı sinyal) · oncelik.py (akıllı öncelik önerisi) ·
degerlendirme.py (ölçüm) · stil.py (CSS).
"""
from __future__ import annotations

import base64
import hashlib
import html
import inspect
import json
import os
import re
import secrets
import sqlite3
import sys
import tempfile
import threading
import time
import types
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


def _surec_baslangici() -> float:
    """Bu Python sürecinin başladığı an (epoch). Okunamazsa sonsuz döner; o zaman ilk çalıştırmada yenileme yapılmaz."""
    try:
        acilis = next(int(s.split()[1]) for s in open("/proc/stat", encoding="ascii") if s.startswith("btime"))
        tik = int(open("/proc/self/stat", encoding="utf-8").read().rsplit(")", 1)[1].split()[19])
        return acilis + tik / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError, StopIteration, AttributeError):
        return float("inf")


def _kodu_tazele() -> str:
    """v3.32.1: Siteye yeni kod yüklenince eski modüller bellekte kalmasın.

    Streamlit, yükleme anında açık sekme yoksa değişen modülleri bellekten atmaz: yeni app.py eski modüllerle çalışır
    (v3.32.0'da Test modu bu yüzden durdu). Kod dosyaları değiştiyse sitenin modülleri bir kez bellekten çıkarılır ve
    aşağıdaki import satırları yenilerini yükler. Dönüş: kodun izi (değişince veritabanı hazırlığı da yeniden çalışır)."""
    klasor = Path(__file__).resolve().parent
    kayit = sys.modules.setdefault("_guvenli_okul_kod_izi", types.ModuleType("_guvenli_okul_kod_izi"))
    kilit = kayit.__dict__.setdefault("kilit", threading.Lock())
    with kilit:
        onceki = getattr(kayit, "iz", None)
        try:
            dosyalar = [(d.name, d.stat().st_mtime_ns, d.stat().st_size) for d in sorted(klasor.glob("*.py"))]
        except OSError:      # dosyalar tam bu anda değişiyor: sonraki yenilemede bakılır
            return onceki or ""
        iz = hashlib.sha256(repr(dosyalar).encode()).hexdigest()[:16]
        if iz != onceki:
            # Süreçteki ilk çalıştırmada yalnız süreç başladıktan sonra dosya değiştiyse yenilenir (2 sn: saat yuvarlaması).
            if onceki or max(z for _, z, _ in dosyalar) / 1e9 > _surec_baslangici() + 2:
                for ad, modul in list(sys.modules.items()):
                    yol = getattr(modul, "__file__", None)
                    if ad != "__main__" and yol and Path(yol).parent == klasor:
                        sys.modules.pop(ad, None)
            kayit.iz = iz
        return iz


_KOD_IZI = _kodu_tazele()      # sitenin kendi modüllerinden ÖNCE çalışmalı

import db
import ek_sayfalar
import gelistirmeler
import degerlendirme
import guvenlik
import hakaret_tespiti as ht
import oncelik as onc
import llm_analiz
import kurucu_araclari
import yonetici_izleme
import sifreli_yedek
import uzak_yedek
import eposta_uyari
import test_modu
import ekler as ek_mod
import rapor_modern
import risk_analizi as risk
import stil
try:  # v3.26 DENEME: pasif yönlendirme basamakları; çıkarmak için yonlendirme.py dosyasını silmek yeter
    import yonlendirme
except ImportError:
    yonlendirme = None

db.AI_ARKA_PLAN = True   # yapay zekâ çağrısı bildirim gönderimini bekletmez
db.ACIL_KANCASI = eposta_uyari.kontrol_et   # acil bildirimde e-posta uyarısı; Secrets'ta [eposta] yoksa hiçbir şey yapmaz
from sabitler import (ACIL_HATLAR, BIRIMLER, DURUMLAR, ONCELIK_SIRASI, ONCELIKLER, OLAY_TURLERI,
                      ORTAMLAR, SINIFLAR, TEKRARLAR, ZAMANLAR)

st.set_page_config(page_title="Güvenli Okul", page_icon="🛡️", layout="wide", initial_sidebar_state="auto")   # telefonda menü kapalı başlar
stil.uygula()

# ------------------------------------------------------------------ ayarlar
OTURUM_ZAMAN_ASIMI_SN = 30 * 60      # hareketsizlikte yönetici oturumu kapanır
OTURUM_HATALI_ESIK = 5               # bir tarayıcı oturumunda ardışık hatalı giriş sınırı
OTURUM_KILIT_SN = 5 * 60
HESAP_HATALI_ESIK = 10               # bir hesap için 15 dakikadaki hatalı giriş sınırı (yalnızca o hesabı kilitler)
FORM_PENCERE_SN, FORM_PENCERE_MAKS = 600, 5   # bildirim spamına karşı oturum başına sınır
SORGU_PENCERE_SN, SORGU_MAKS = 300, 10        # takip kodu tahminine karşı sınır
ISTATISTIKLER_HERKESE_ACIK = False
SLA_SAAT = 24                        # ilk incelemeye alınmayan kayıt bu süreden sonra "gecikmiş" sayılır

APP_SURUMU = "3.34.0"
ss = st.session_state


def _secret(bolum: str, anahtar: str, varsayilan: str = "") -> str:
    try:
        return str(st.secrets[bolum][anahtar])
    except Exception:  # secrets.toml yok / anahtar yok
        return varsayilan


ROL_HESAPLARI, ROL_HESAP_HATASI = guvenlik.rol_hesaplarini_yukle(st.secrets)
OGRETMEN_HESAPLARI, OGRETMEN_HATALARI = guvenlik.ogretmen_hesaplarini_yukle(
    st.secrets, {str(h.get("username", "")) for h in ROL_HESAPLARI.values()})
try:   # isteğe bağlı: Secrets [guvenlik] muhur_anahtari → günlük mührü HMAC anahtarı
    db.muhur_anahtari_ayarla(st.secrets.get("guvenlik", {}).get("muhur_anahtari", ""))
except Exception:
    db.muhur_anahtari_ayarla("")
DEMO_MODU = _secret("uygulama", "demo_modu", "false").lower() == "true"


@st.cache_resource
def _veritabanini_hazirla(kod_izi: str) -> bool:      # kod_izi: yeni kod yüklenince bir kez daha çalışsın
    db.hazirla()
    db.anonim_hazirla()   # v2.1: tam anonim akış tabloları (mevcut veriye dokunmaz)
    uzak_yedek.acilista_geri_yukle()   # veritabanı boşsa (site yeniden başladıysa) son şifreli yedeği geri yükler
    db.DEGISIKLIK_KANCASI = uzak_yedek.gonder_zamanla   # geri yüklemeden SONRA: boş veritabanı yedeğin üzerine yazılmasın
    return True


_veritabanini_hazirla(_KOD_IZI)

# ------------------------------------------------------------ oturum durumu

from i18n import (translate as _tr, format_timestamp, translate_structure, set_language, LANGUAGES, text_direction)

for _k,_v in {"yonetici_giris":False,"yonetici_adi":"","yonetici_rol":"","son_etkinlik":0.0,"giris_zamani":0.0,"hatali_giris":0,"kilit_bitis":0.0,
              "form_surumu":0,"son_bildirim":None,"ana_menu":"Genel bakış","dil":"Türkçe"}.items():
    ss.setdefault(_k,_v)
set_language(ss.get("dil", "Türkçe"))


def flash(tur: str, mesaj: str) -> None:
    """st.rerun() sonrasında da görünen bildirim (v1'de rerun mesajı yutuyordu)."""
    ss["_flash"] = (tur, mesaj)


def flash_goster() -> None:
    f = ss.pop("_flash", None)
    if f:
        getattr(st, f[0])(f[1])


def sayfaya_git(ad: str) -> None:
    # Düğme geri çağrısı (callback): widget anahtarı yalnızca burada güvenle değiştirilebilir.
    ss["ana_menu"] = ad
    ss.pop("sorgu_aktif_kod", None)      # ortak cihaz: sorgulanan kod sayfadan çıkınca ekranda kalmasın


_KURUCU_GIZLI = ("_oh_cikti", "sifreli_yedek_hazir", "modern_rapor")


def oturumu_kapat(neden: str = "Oturum kapatıldı") -> None:
    if ss.yonetici_giris:
        db.denetim_ekle(ss.yonetici_adi, neden)
        if ss.get("oturum_id"):
            try:
                db.oturum_kapat(ss.oturum_id, ss.yonetici_adi)
            except Exception:
                pass
    for anahtar in [a for a in ss if a in _KURUCU_GIZLI or str(a).startswith(("_totp_kurulum", "_totp_dogrulandi"))]:
        ss.pop(anahtar, None)            # üretilen parola, kurulum anahtarı, hazır yedek oturumla birlikte silinir
    ss.yonetici_giris = False
    ss.yonetici_adi = ""
    ss.yonetici_rol = ""
    ss.ana_menu = "Genel bakış"


def oturumu_kapat_ve_giris_ac(ad: str) -> None:
    """Rol değiştirirken önce mevcut oturumu kapatır, sonra doğru giriş ekranını açar."""
    oturumu_kapat("Farklı rol ile giriş için oturum kapatıldı")
    ss.ana_menu = ad


def _oturum_epoch() -> float:
    try:
        return float(db.ayar_getir("oturum_epoch", "0") or 0)
    except ValueError:
        return 0.0


def _ana_yonetici_adi() -> str:
    return "" if ROL_HESAP_HATASI else str(ROL_HESAPLARI.get("yonetici", {}).get("username", ""))


def _hesap_askida(ad: str) -> bool:
    """Ana Yönetici hesabı eski anahtarı, öğretmen hesapları kendi anahtarını kullanır."""
    ana = _ana_yonetici_adi()
    return db.yonetici_askida() if ana and ad.casefold() == ana.casefold() else db.hesap_askida(ad)


def _hesap_askisi_yaz(ad: str, askida: bool) -> None:
    ana = _ana_yonetici_adi()
    if ana and ad.casefold() == ana.casefold():
        db.ayar_yaz("yonetici_askida", "1" if askida else "0")
    else:
        db.hesap_askisi_yaz(ad, askida)


def oturum_denetle() -> None:
    if ss.yonetici_giris:
        rol = str(ss.get("yonetici_rol", ""))
        hesap = ROL_HESAPLARI.get(rol, {}) if not ROL_HESAP_HATASI else {}
        etkin = (
            bool(hesap)
            and str(hesap.get("username", "")).casefold() == ss.yonetici_adi.casefold()
        ) or (rol == "yonetici" and ss.yonetici_adi.casefold() in OGRETMEN_HESAPLARI)
        if not etkin:
            oturumu_kapat("Yönetici hesabı devre dışı bırakıldı")
            flash("warning", "Hesap yapılandırması değiştiği için oturum kapatıldı.")
        elif rol == "yonetici" and _hesap_askida(ss.yonetici_adi):
            oturumu_kapat("Hesap Kurucu tarafından askıya alındı")
            flash("warning", "Hesabınız Kurucu tarafından askıya alındı. Oturum kapatıldı.")
        elif _oturum_epoch() > float(ss.get("giris_zamani", 0.0)):
            oturumu_kapat("Kurucu tüm oturumları kapattı")
            flash("warning", "Güvenlik nedeniyle oturum kapatıldı. Yeniden giriş yapın.")
        elif time.time() - ss.son_etkinlik > OTURUM_ZAMAN_ASIMI_SN:
            oturumu_kapat("Oturum zaman aşımı")
            flash("warning", "Hareketsizlik nedeniyle oturum kapatıldı.")
        elif ss.get("oturum_id") and not db.oturum_dokun(ss.oturum_id):
            oturumu_kapat("Oturum Kurucu tarafından kapatıldı")
            flash("warning", "Oturumunuz Kurucu tarafından kapatıldı. Yeniden giriş yapın.")
        else:
            ss.son_etkinlik = time.time()


GENEL_YUKLEME_MB, YEDEK_YUKLEME_MB, YEDEK_YUKLEME_SN = 5, 150, 15 * 60


def _yukleme_siniri(yedek: bool = False) -> None:
    """v3.28: sunucu 5 MB'den büyük dosyayı reddeder; fotoğraflı bir yedek bunu aşar ve geri yüklenemezdi.
    Sınır yalnız Kurucu geri yükleme ekranındayken ve en çok 15 dakika yükselir, sonra herkes için 5 MB'ye döner."""
    try:
        from streamlit import config
        if yedek:
            st._guvenli_okul_yedek_bitis = time.time() + YEDEK_YUKLEME_SN
        hedef = YEDEK_YUKLEME_MB if time.time() < getattr(st, "_guvenli_okul_yedek_bitis", 0) else GENEL_YUKLEME_MB
        if config.get_option("server.maxUploadSize") != hedef:
            config.set_option("server.maxUploadSize", hedef)
    except Exception:
        pass


def _dosya_siniri(mb: int) -> dict:
    """Yükleme kutusunun kendi sınırı (eski Streamlit sürümünde bu seçenek yoktur)."""
    asil = getattr(st, "_guvenli_okul_originals", {}).get("file_uploader", st.file_uploader)
    return {"max_upload_size": mb} if "max_upload_size" in inspect.signature(asil).parameters else {}


def hiz_siniri(anahtar: str, pencere_sn: int, maks: int) -> tuple[bool, int]:
    simdi = time.time()
    liste = [t for t in ss.get(anahtar, []) if simdi - t < pencere_sn]
    if len(liste) >= maks:
        ss[anahtar] = liste
        return False, int(pencere_sn - (simdi - liste[0])) + 1
    liste.append(simdi)
    ss[anahtar] = liste
    return True, 0


def acil_hat_html() -> str:
    parca = " · ".join(f"<b><bdi dir='ltr'>{html.escape(n)}</bdi></b> {html.escape(_tr(a))}" for n, a in ACIL_HATLAR)
    return f"<div class='emergency'>{html.escape(_tr('Acil bir tehlike varsa beklemeyin:'))} {parca}</div>"


def yonetici_gerekli(sayfa_adi: str) -> None:
    """Sayfayı rol tabanlı olarak korur; yetki kontrolü arayüz menüsünden bağımsızdır."""
    if ss.yonetici_giris and guvenlik.sayfaya_erisim_var_mi(ss.yonetici_rol, sayfa_adi):
        return

    izinli_roller = guvenlik.SAYFA_YETKILERI.get(sayfa_adi, frozenset())
    kurucu_gerekli = izinli_roller == frozenset({"kurucu"})
    hedef = "Kurucu girişi" if kurucu_gerekli else "Yönetici girişi"

    if ss.yonetici_giris:
        gereken = "Kurucu" if "kurucu" in izinli_roller and "yonetici" not in izinli_roller else "Yönetici"
        st.warning(_tr(
            "Bu sayfa mevcut oturum rolünüz için açık değil. Kurucu hesabıyla giriş yapın."
            if gereken == "Kurucu" else
            "Bu sayfa mevcut oturum rolünüz için açık değil. Yönetici hesabıyla giriş yapın."
        ))
        dugme_metni = "Oturumu kapat ve Kurucu girişine geç" if kurucu_gerekli else "Oturumu kapat ve Yönetici girişine geç"
        st.button(
            _tr(dugme_metni), type="primary",
            on_click=oturumu_kapat_ve_giris_ac, args=(hedef,),
        )
    else:
        st.markdown(
            f"<div class='access-panel'><strong>{html.escape(_tr('Yetkili giriş gerekli'))}</strong><br>"
            f"<span style='color:#5b6b7e'>{html.escape(_tr('Bu bölüme erişmek için uygun yetkiyle giriş yapın.'))}</span></div>",
            unsafe_allow_html=True,
        )
        dugme_metni = "Kurucu girişine git" if kurucu_gerekli else "Yönetici girişine git"
        st.button(_tr(dugme_metni), type="primary", on_click=sayfaya_git, args=(hedef,))
    altbilgi()
    st.stop()


def bakim_ekrani(ozel_mesaj: str = "", donus: str = "") -> None:
    """Modern, tam ekran 'bakımdayız' sayfası. Acil durum numaraları HER ZAMAN görünür."""
    mesaj = html.escape(ozel_mesaj.strip()) if ozel_mesaj.strip() else html.escape(_tr("Sistemi daha iyi hale getirmek için kısa bir bakım yapıyoruz. Birazdan tekrar burada olacağız."))
    donus_html = (f'<span class="bk-chip bk-chip-time">🕒 {html.escape(_tr("Tahmini dönüş:"))} <b>{html.escape(donus.strip())}</b></span>'
                  if donus.strip() else "")
    hatlar = "".join(f'<div class="bk-sos"><b dir="ltr">{html.escape(n)}</b><span>{html.escape(_tr(a.split(" (")[0]))}</span></div>' for n, a in ACIL_HATLAR)
    st.markdown(f"""
<style>
[data-testid="stSidebar"], [data-testid="stHeader"], header, footer, [data-testid="stToolbar"], .topbar, .notice-bar{{display:none !important}}
.st-key-bakim_yetkili button, .st-key-bakim_yetkili button p{{color:rgba(255,255,255,.75) !important}}
.stApp{{background:radial-gradient(1200px 700px at 15% -10%,#2f6fcf 0%,transparent 60%),
 radial-gradient(900px 600px at 95% 10%,#3fb6d8 0%,transparent 55%),
 linear-gradient(160deg,#0d2347 0%,#17345B 55%,#1d4a85 100%) !important}}
.block-container{{max-width:760px !important;padding-top:6vh !important}}
.bk-blob{{position:fixed;border-radius:50%;filter:blur(60px);opacity:.35;z-index:0;pointer-events:none;animation:bk-float 14s ease-in-out infinite}}
.bk-b1{{width:340px;height:340px;background:#4aa3ff;top:8%;left:-80px}}
.bk-b2{{width:300px;height:300px;background:#35d0c0;bottom:6%;right:-60px;animation-delay:-6s}}
@keyframes bk-float{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(30px,-26px)}}}}
.bk-card{{position:relative;z-index:1;text-align:center;color:#fff;background:rgba(255,255,255,.10);
 border:1px solid rgba(255,255,255,.22);border-radius:32px;padding:46px 30px 36px;
 box-shadow:0 30px 80px rgba(3,12,35,.45);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}}
.bk-gear{{width:132px;height:132px;margin:0 auto 20px;position:relative}}
.bk-gear svg{{width:100%;height:100%;overflow:visible}}
.bk-spin{{transform-origin:66px 66px;animation:bk-rot 14s linear infinite}}
.bk-spin2{{transform-origin:66px 66px;animation:bk-rot 9s linear infinite reverse}}
@keyframes bk-rot{{to{{transform:rotate(360deg)}}}}
.bk-title{{font-size:2.5rem;font-weight:800;letter-spacing:-.03em;margin:0 0 10px;color:#fff !important}}
.bk-text{{font-size:1.08rem;line-height:1.65;color:rgba(255,255,255,.88) !important;margin:0 auto;max-width:520px}}
.bk-bar{{height:7px;border-radius:7px;background:rgba(255,255,255,.18);margin:30px auto 0;max-width:300px;overflow:hidden}}
.bk-bar i{{display:block;height:100%;width:38%;border-radius:7px;background:linear-gradient(90deg,#fff,#9fd4ff);animation:bk-slide 1.7s ease-in-out infinite}}
@keyframes bk-slide{{0%{{margin-left:-38%}}100%{{margin-left:100%}}}}
.bk-chips{{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:26px}}
.bk-chip{{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);color:#fff;border-radius:999px;padding:7px 15px;font-size:.88rem}}
.bk-chip-time{{background:rgba(255,255,255,.95);color:#17345B;border-color:transparent}}
.bk-help{{position:relative;z-index:1;margin-top:18px;background:rgba(255,255,255,.96);border-radius:24px;padding:22px 24px;text-align:left;box-shadow:0 18px 50px rgba(3,12,35,.30)}}
.bk-help h4{{margin:0 0 4px;color:#17345B !important;font-size:1.05rem}}
.bk-help p{{margin:0 0 12px;color:#34445A !important;font-size:.95rem;line-height:1.5}}
.bk-soss{{display:flex;gap:10px;flex-wrap:wrap}}
.bk-sos{{flex:1 1 170px;background:#FDECEC;border-radius:16px;padding:10px 14px}}
.bk-sos b{{display:block;color:#B42323;font-size:1.25rem;letter-spacing:.01em}}
.bk-sos span{{color:#7A1F1F;font-size:.8rem}}
.bk-foot{{position:relative;z-index:1;margin:18px 0 6px;text-align:center;color:rgba(255,255,255,.65);font-size:.84rem}}
@media(max-width:600px){{.bk-card{{padding:34px 18px 28px;border-radius:24px}}.bk-title{{font-size:1.85rem}}.bk-gear{{width:104px;height:104px}}}}
@media(prefers-reduced-motion:reduce){{.bk-spin,.bk-spin2,.bk-blob,.bk-bar i{{animation:none}}}}
</style>
<div class="bk-blob bk-b1"></div><div class="bk-blob bk-b2"></div>
<div class="bk-card">
 <div class="bk-gear" role="img" aria-label="{html.escape(_tr("Bakım"))}">
  <svg viewBox="0 0 132 132">
   <g class="bk-spin"><circle cx="66" cy="66" r="58" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="3" stroke-dasharray="6 9" stroke-linecap="round"/></g>
   <g class="bk-spin2"><circle cx="66" cy="66" r="44" fill="none" stroke="#9fd4ff" stroke-width="4" stroke-dasharray="20 14" stroke-linecap="round"/></g>
   <circle cx="66" cy="66" r="30" fill="rgba(255,255,255,.95)"/>
   <path d="M66 46 L82 52 V68 C82 78 74 85 66 89 C58 85 50 78 50 68 V52 Z" fill="#2A5DA8"/>
   <path d="M58 67 l6 6 l11 -12" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>
 </div>
 <div class="bk-title">{html.escape(_tr("Bakımdayız"))}</div>
 <p class="bk-text">{mesaj}</p>
 <div class="bk-bar"><i></i></div>
 <div class="bk-chips">{donus_html}
  <span class="bk-chip">🔒 {html.escape(_tr("Kimliğin kaydedilmez"))}</span>
  <span class="bk-chip">🆘 {html.escape(_tr("Acil durumda 112 her zaman açık"))}</span>
 </div>
</div>
<div class="bk-help">
 <h4>{html.escape(_tr("Acil bir durumdaysan beklemeyin"))}</h4>
 <p>{html.escape(_tr("Kendini veya bir arkadaşını tehlikede hissediyorsan hemen 112'yi ara ya da okuldaki rehberlik servisine git."))}</p>
 <div class="bk-soss">{hatlar}</div>
</div>
<div class="bk-foot">Güvenli Okul</div>""", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1, 1])
    if c2.button(_tr("Yeniden dene"), key="bakim_yeniden", icon=":material/refresh:", width="stretch"):
        st.rerun()
    c2.button(_tr("Yetkili girişi"), key="bakim_yetkili", type="tertiary", on_click=sayfaya_git, args=("Kurucu girişi",), width="stretch")


def altbilgi() -> None:
    st.divider()
    st.caption("Güvenli Okul · Bildirim ve takip sistemi · Kural tabanlı sinyaller karar değildir.")


def pill(metin: str, sinif: str) -> str:
    if metin.startswith("Sinyal: "):
        metin = _tr("Sinyal:") + " " + _tr(metin.split(": ", 1)[1])
    else:
        metin = _tr(metin)
    return f"<span class='pill {sinif}'>{html.escape(metin)}</span>"



def _yukleyici_metinlerini_cevir() -> None:
    """Streamlit'in dosya yükleyicisindeki sabit İngilizce yazıları ("Upload", "5MB per file …") seçili dile çevirir.
    Streamlit bu metinler için dil ayarı sunmadığından yalnızca görünüm (CSS) değiştirilir."""
    dugme = json.dumps(_tr("Resim seç"), ensure_ascii=False)
    bilgi = json.dumps(_tr("Dosya başına en çok 5 MB · PNG, JPEG, WEBP"), ensure_ascii=False)
    st.markdown(
        "<style>"
        "[data-testid='stFileUploaderDropzone'] button [data-testid='stMarkdownContainer'] p{font-size:0 !important}"
        f"[data-testid='stFileUploaderDropzone'] button [data-testid='stMarkdownContainer'] p::after{{content:{dugme};font-size:.95rem}}"
        "[data-testid='stFileUploaderDropzoneInstructions'] span{font-size:0 !important}"
        f"[data-testid='stFileUploaderDropzoneInstructions'] span::after{{content:{bilgi};font-size:.85rem}}"
        "</style>",
        unsafe_allow_html=True,
    )

def _bildirim_eklerini_goster(takip_no: str) -> None:
    """Yetkili inceleme ekranı: resimler (üst verisi temizlenmiş) ve bağlantılar (tıklanamaz düz metin)."""
    ekler = db.bildirim_eklerini_getir(takip_no)
    if not ekler:
        return
    resimler = [e for e in ekler if e["tur"] == "resim" and e["veri"]]
    baglantilar = [e for e in ekler if e["tur"] == "baglanti" and e["url"]]
    if resimler:
        st.markdown(f"**{_tr('Eklenen resimler')} ({len(resimler)})**")
        sutunlar = st.columns(min(3, len(resimler)))
        for i, e in enumerate(resimler):
            with sutunlar[i % len(sutunlar)]:
                st.image(e["veri"], width="stretch")
                st.caption(f"{e['boyut'] // 1024} KB · {_tr('Konum gibi üst veriler silindi.')}")
    if baglantilar:
        st.markdown(f"**{_tr('Eklenen bağlantılar')} ({len(baglantilar)})**")
        for e in baglantilar:
            st.code(e["url"], language=None, wrap_lines=True)
        st.caption("Bağlantılar güvenlik için tıklanamaz. Açmadan önce adresi kontrol edin; bilinmeyen sitelere giriş bilgisi girmeyin.")


def guvenli_metin(metin: str) -> None:
    """Kullanıcı kaynaklı metni Markdown/HTML olarak yorumlamadan gösterir (görsel/bağlantı enjeksiyonunu önler)."""
    # Report descriptions and reviewer notes are user-authored data. Bypass the
    # UI translation wrapper so their original wording is never altered.
    original_markdown = getattr(st, "_guvenli_okul_originals", {}).get("markdown", st.markdown)
    original_markdown("<div style='white-space:pre-wrap;word-break:break-word'>" + html.escape(metin or "") + "</div>",
                      unsafe_allow_html=True)


_IKON_YOLLARI = {
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 016.5 17H20V3H6.5A2.5 2.5 0 004 5.5z"/><path d="M8 7h8M8 11h6"/>',
    "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    "users": '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.5"/><path d="M17 14c2.5 0 4.5 2 4.5 5"/>',
    "heart": '<path d="M12 20s-7-4.5-7-10a4 4 0 017-2.5A4 4 0 0119 10c0 5.5-7 10-7 10z"/>',
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
}


def ikon_rozeti(ad: str, renk: str) -> str:
    """Pastel arka planlı, satır içi (harici dosya yok) SVG ikon rozeti."""
    return (f"<div class='icon-badge ib-{renk}'><svg viewBox='0 0 24 24' fill='none' stroke='currentColor' "
            f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>"
            f"{_IKON_YOLLARI[ad]}</svg></div>")


def kart(ikon: str, renk: str, baslik: str, metin: str) -> str:
    return (f"<div class='soft-card'>{ikon_rozeti(ikon, renk)}<h3>{html.escape(_tr(baslik))}</h3>"
            f"<p>{html.escape(_tr(metin))}</p></div>")


HERO_SVG = (
    "<svg viewBox='0 0 320 260' xmlns='http://www.w3.org/2000/svg' role='img' aria-label='Kalkan ve kilit'>"
    "<defs><linearGradient id='gsh' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#9bd8ff'/>"
    "<stop offset='1' stop-color='#4f8cff'/></linearGradient></defs>"
    "<circle cx='160' cy='130' r='112' fill='#fff' fill-opacity='.08'/>"
    "<circle cx='160' cy='130' r='78' fill='#fff' fill-opacity='.1'/>"
    "<path d='M160 42l70 26v52c0 46-30 76-70 90-40-14-70-44-70-90V68z' fill='url(#gsh)'/>"
    "<path d='M160 42l70 26v52c0 46-30 76-70 90z' fill='#fff' fill-opacity='.16'/>"
    "<rect x='136' y='120' width='48' height='40' rx='9' fill='#fff'/>"
    "<path d='M146 120v-12a14 14 0 0128 0v12' fill='none' stroke='#fff' stroke-width='8' stroke-linecap='round'/>"
    "<circle cx='160' cy='138' r='6' fill='#4f8cff'/><rect x='157' y='140' width='6' height='12' rx='3' fill='#4f8cff'/>"
    "<g fill='#fff' fill-opacity='.9'><circle cx='58' cy='196' r='12'/><path d='M38 236c0-12 9-20 20-20s20 8 20 20z'/>"
    "<circle cx='262' cy='196' r='12'/><path d='M242 236c0-12 9-20 20-20s20 8 20 20z'/></g>"
    "<circle cx='268' cy='62' r='7' fill='#ffd166'/><circle cx='46' cy='92' r='5' fill='#7ee0c3'/>"
    "<circle cx='286' cy='130' r='4' fill='#fff' fill-opacity='.7'/></svg>"
)


DURUM_SINIF = {"İnceleme bekliyor": "status-waiting", "İnceleniyor": "status-active",
               "Takip gerekiyor": "status-followup", "Sonuçlandırıldı": "status-done"}
ONCELIK_SINIF = {"Sinyal yok": "prio-none", "Düşük": "prio-low", "Orta": "prio-mid",
                 "Yüksek": "prio-high", "Acil": "prio-urgent"}


def seviye_pill(seviye: str) -> str:
    """Öncelik seviyesi rozeti: 'Turuncu · Yüksek öncelik' (çevrilmiş)."""
    metin = f"{_tr(seviye)} · {_tr(onc.SEVIYE_ACIKLAMA.get(seviye, ''))}"
    return f"<span class='pill {onc.SEVIYE_SINIF.get(seviye, 'prio-none')}'>{html.escape(metin)}</span>"


def gecmis_ayrinti_cevir(ayrinti: str) -> str:
    """İşlem geçmişindeki 'A → B · not' biçimli denetim metinlerinde yalnızca bilinen etiketleri çevirir."""
    if not ayrinti:
        return ""
    ana, ayrac, not_kismi = ayrinti.partition(" · ")
    parcalar = [_tr(x) for x in ana.split(" → ")]
    if yonlendirme is not None:
        not_kismi = yonlendirme.karar_notu_cevir(not_kismi, _tr)
    return " → ".join(parcalar) + (ayrac + not_kismi if ayrac else "")



def _gunluk_ozet(kayitlar: list[dict]) -> None:
    bugun = datetime.now(db.TZ).date().isoformat()
    yeni = sum((k.get("olusturma_zamani") or "")[:10] == bugun for k in kayitlar)
    kritik = risk.sekme_ayir(kayitlar)[0]      # "Acil / Öncelikli" sekmesiyle aynı liste: Kırmızı/Turuncu veya risk puanı 7+
    bekleyen = sum(k.get("durum") == "İnceleme bekliyor" for k in kayitlar)
    geciken = sum(db.sla_gecikmis_mi(k, SLA_SAAT) for k in kayitlar)
    st.subheader(_tr("Günlük Durum Özeti"))
    c1,c2,c3,c4=st.columns(4)
    c1.metric(_tr("Bugünkü yeni bildirim"), yeni)
    c2.metric(_tr("Açık acil/öncelikli"), len(kritik))
    c3.metric(_tr("İnceleme bekleyen"), bekleyen)
    c4.metric(_tr(f"{SLA_SAAT} saati aşan bekleyen"), geciken)
    if kritik:
        acil_var=any(onc.etkin_oncelik(k)=="Kırmızı" or risk.kayit_risk(k) >= KIRMIZI_ALARM_ESIGI for k in kritik)
        baslik="Acil öncelikli bildirim" if acil_var else "Yüksek öncelikli bildirim"
        st.markdown("<div class='emergency'><b>⚠ "+html.escape(_tr(baslik))+"</b> · "+
                    str(len(kritik))+" "+html.escape(_tr("açık kayıt acil veya öncelikli (Kırmızı/Turuncu ya da risk puanı 7 ve üzeri). Yetkili personel tarafından insan incelemesi gerekir."))+"</div>",
                    unsafe_allow_html=True)
    if geciken:
        st.warning(_tr("İlk inceleme süresi 24 saati aşan kayıtlar var. Bu yalnızca takip uyarısıdır; acil müdahale hizmeti değildir."))
    filtre_say = sum(risk.karantinada_mi(k) for k in kayitlar)
    if filtre_say:
        st.caption(f"{_tr('Filtrelenen veri (karantina)')}: {filtre_say} · "
                   + _tr("Silinmedi; Spam / Karantina sekmesinde incelenebilir."))
    demo_sayi = sum(bool(k.get("demo")) for k in kayitlar)
    if demo_sayi:
        st.caption(_tr("Demo kayıtları dahil:") + f" {demo_sayi}/{len(kayitlar)}. "
                   + _tr("Demo kayıtları gerçek olay olarak yorumlanmamalıdır."))

# ============================================================ 1. GENEL BAKIŞ
def sayfa_genel_bakis() -> None:
    st.markdown(
        "<div class='hero'><div class='hero-text'><div class='eyebrow'>GÜVENLİ OKUL</div>"
        f"<h1>{html.escape(_tr('Güvenli bir okul, herkesin hakkı.'))}</h1>"
        f"<p>{html.escape(_tr('Zorbalığı kimliğini vermeden bildir, gizli kodunla durumu takip et.'))}</p>"
        f"<div class='hero-pills'><span class='hero-pill'>{html.escape(_tr('Anonim'))}</span>"
        f"<span class='hero-pill'>{html.escape(_tr('Gizli takip kodu'))}</span>"
        f"<span class='hero-pill'>{html.escape(_tr('İnsan incelemesi'))}</span></div></div>"
        f"<div class='hero-art'>{HERO_SVG}</div></div>",
        unsafe_allow_html=True,
    )
    if ss.yonetici_giris:
        kay = db.kayitlari_getir()
        _gunluk_ozet(kay)
        st.button("İnceleme kuyruğunu aç", type="primary", on_click=sayfaya_git, args=("Bildirim inceleme",), key="g_kuyruk")
    st.markdown(acil_hat_html(), unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Nasıl kullanılır?</div>", unsafe_allow_html=True)
    a, b, c = st.columns(3, gap="medium")
    with a:
        st.markdown(kart("edit", "blue", "1 · Bildir", "Formu doldur. Ad ve sınıf istenmez; sana gizli bir kod verilir."),
                    unsafe_allow_html=True)
        st.button("Yeni bildirim", type="primary", on_click=sayfaya_git, args=("Yeni bildirim",), key="g_yeni")
    with b:
        st.markdown(kart("search", "green", "2 · Takip et", "Kodunla durumu gör, aynı gün ek bilgi ekle."),
                    unsafe_allow_html=True)
        st.button("Bildirim sorgula", on_click=sayfaya_git, args=("Bildirim sorgula",), key="g_sorgu")
    with c:
        st.markdown(kart("shield", "violet", "3 · İnsan inceler", "Yetkili kişiler kaydı inceler. Kararı makine vermez."),
                    unsafe_allow_html=True)
        st.button("Güvenli kullanım", on_click=sayfaya_git, args=("Güvenli kullanım",), key="g_guv")

    st.markdown("<div class='section-title'>Rehberlik bilgi bankası</div>", unsafe_allow_html=True)
    r1, r2, r3 = st.columns(3, gap="medium")
    with r1:
        st.markdown(kart("heart", "rose", "Yaşıyorsan", "Kime anlatabileceğini ve neler yapabileceğini öğren."),
                    unsafe_allow_html=True)
    with r2:
        st.markdown(kart("users", "amber", "Tanık olduysan", "Sessiz kalmadan, güvenli şekilde nasıl destek olursun?"),
                    unsafe_allow_html=True)
    with r3:
        st.markdown(kart("book", "blue", "Veli ve öğretmenler", "İşaretleri tanı, çocuğu dinle, doğru adımı at."),
                    unsafe_allow_html=True)
    st.button("Destek rehberini aç", on_click=sayfaya_git, args=("Destek rehberi",), key="g_destek")

    st.markdown("<div class='section-title'>Güvenlik ilkeleri</div>", unsafe_allow_html=True)
    g1, g2, g3 = st.columns(3, gap="medium")
    g1.markdown(kart("lock", "blue", "Gizlilik", "Telefon, T.C. no, e-posta ve IBAN otomatik gizlenir."), unsafe_allow_html=True)
    g2.markdown(kart("eye", "green", "Sinyal, karar değil", "Otomatik eşleşme yalnızca inceleme sırasına yardım eder."),
                unsafe_allow_html=True)
    g3.markdown(kart("shield", "violet", "Hesap verebilirlik", "Yönetici işlemleri kim yaptığıyla kayda geçer."),
                unsafe_allow_html=True)


# =========================================================== 2. YENİ BİLDİRİM
def baslik_blogu(ust: str, baslik: str, aciklama: str = "") -> None:
    st.markdown(f"<div class='page-heading'><div class='eyebrow-dark'>{html.escape(_tr(ust))}</div>"
                f"<h1>{html.escape(_tr(baslik))}</h1>" + (f"<p>{html.escape(_tr(aciklama))}</p>" if aciklama else "")
                + "</div>", unsafe_allow_html=True)


def sorguya_git(kod: str = "") -> None:
    """Geri çağrı: sorgu sayfasını açar; kod biliniyorsa durumu doğrudan gösterir."""
    if kod:
        ss["sorgu_aktif_kod"] = kod
    ss["ana_menu"] = "Bildirim sorgula"


def _bildirim_basari_karti(son: dict) -> None:
    with st.container(border=True):
        st.success("Bildirimin kaydedildi. Teşekkür ederiz.")
        st.info("Bunu paylaşman cesaret ister, doğru olanı yaptın. Yaşadığın şey senin hatan değil. "
                "Bildirimin yetkili kişiler tarafından incelenecek. Konuşmak istersen güvendiğin bir yetişkine "
                "veya okul rehber öğretmenine gidebilirsin; acil bir tehlikede 112'yi ara.")
        st.write("**Gizli takip kodun.** Durumu ve ek bilgi eklemeyi bu kodla yaparsın. "
                 "Not al ya da ekran görüntüsü al; kod kaybolursa yeniden oluşturulamaz:")
        st.code(son["takip_no"])
        st.download_button("Kodu dosya olarak kaydet (.txt)", f"{_tr('Güvenli Okul takip kodum:')} {son['takip_no']}\n",
                           file_name="guvenli_okul_takip_kodu.txt", mime="text/plain", key="kod_indir")
        st.caption("Sayfayı yenilersen bu kod yeniden gösterilemez. Kodu şimdi not al veya dosya olarak kaydet.")
        if son["maskelenen"]:
            st.info("Açıklamandaki şu bilgiler gizlilik için otomatik gizlendi: " + ", ".join(_maske_adi(x) for x in son["maskelenen"]) + ".")
        if son["oncelik"] in ("Acil", "Yüksek") or son.get("acil_destek") == "Evet":
            st.error("Yazdıkların için endişeleniyoruz. Şu an güvende değilsen ya da kendini veya başkasını "
                     "tehlikede hissediyorsan lütfen hemen güvendiğin bir yetişkine, okul rehber öğretmenine "
                     "ya da yukarıdaki acil hatlara ulaş.")
        st.caption("Bu takip kodu yalnızca uygulamadaki kaydı tanımlar. Rehberlikle mesajlaşma yoktur; "
                   "yalnızca bildirimin durumunu görürsün."
                   + (" Herhangi bir kuruma otomatik bildirim gönderilmez." if DEMO_MODU else ""))
        c1, c2 = st.columns(2)
        c1.button("Durumu sorgula", type="primary", on_click=sorguya_git, args=(son["takip_no"],), key="son_sorgu")
        c2.button("Kodumu not aldım", on_click=lambda: ss.update(son_bildirim=None), key="son_kapat")


UYARI_7_24 = ("Bu site 7/24 izlenmez; bildirimin hemen görülmeyebilir. Şu an tehlikedeysen beklemeden 112'yi ara "
              "veya bir yetişkine haber ver.")


def sayfa_yeni_bildirim() -> None:
    baslik_blogu("BİLDİRİM", "Yeni bildirim",
                 "Kimliğini vermeden bildir. Ad, sınıf veya telefon istenmez.")
    st.markdown(acil_hat_html(), unsafe_allow_html=True)
    if llm_analiz.etkin_mi():
        st.info("Bildirim metni, kişisel bilgileri (telefon, T.C. no, e-posta, IBAN) otomatik maskelendikten sonra risk analizi için harici bir yapay zekâ servisine gönderilir. Takip kodun, saatin ve cihaz bilgin gönderilmez. Metne kimliğini ele verecek bilgi yazma.")
        st.caption("Yazdığın kişi adları yapay zekâya giden kopyada gizlenir, ama bazıları kaçabilir. Okul görevlisi yazını aynen görür.")

    st.warning(UYARI_7_24)

    jeton = _cihaz_jetonu()          # her çalışmada çağrılır (bileşen sayfada kalmalı)
    son = ss.get("son_bildirim")
    if son:
        _bildirim_basari_karti(son)
        return
    if db.ayar_getir("bildirim_alimi", "acik") == "kapali" or db.ayar_getir("bakim_modu", "0") == "1":
        st.warning("Yeni bildirim alımı geçici olarak durduruldu. Lütfen daha sonra tekrar dene.")
        st.info("Acil bir tehlike varsa beklemeyin: 112'yi arayın veya rehberlik servisine gidin.")
        return
    if not jeton:
        st.caption("Hazırlanıyor…")
        return
    if db.anonim_kota_dolu_mu(jeton):
        st.warning("Günlük bildirim hakkınız dolmuştur. Yarın yeniden bildirim yapabilirsin. "
                   "Bugünkü bildirimine takip koduyla ek bilgi ekleyebilirsin.")
        st.caption("Kodunu kaybettiysen yeniden oluşturulamaz; bu, anonimliğin bir sonucudur.")
        st.button("Bildirimime ek bilgi ekle", on_click=sorguya_git, key="kota_sorgu")
        return
    st.caption("Günde bir bildirim hakkın var. Bu hak, tarayıcında saklanan rastgele bir kodla uygulanır; "
               "kimliğinle ilişkili değildir."
               + ("" if DEMO_MODU else " Telefon, adres gibi bilgileri yazmana gerek yok; yalnızca olayı anlat."))

    no = ss.form_surumu
    with st.form(f"bildirim_formu_{no}", clear_on_submit=False):
        olay_turu = st.selectbox("Ne oldu?", OLAY_TURLERI, key=f"tur_{no}")
        ortam = st.selectbox("Nerede oldu?", ORTAMLAR, key=f"ortam_{no}")
        zaman_bilgisi = st.selectbox("Ne zaman oldu?", ZAMANLAR, key=f"zaman_{no}")
        tekrar = st.radio("Bu olay kaç kez yaşandı?", TEKRARLAR, key=f"tekrar_{no}")
        devam = st.radio("Olay hâlâ devam ediyor mu?", onc.EVET_HAYIR, key=f"devam_{no}", horizontal=True)
        acil_destek = st.radio("Şu anda bir yetişkinin acil desteğine ihtiyaç var mı?", onc.EVET_HAYIR,
                               key=f"acil_destek_{no}", horizontal=True,
                               help="Bu soru yalnızca yetkililerin inceleme sırasını belirlemesine yardım eder. "
                                    "Acil tehlikede uygulamayı beklemeden 112'yi ara veya bir yetişkine haber ver.")
        aciklama = st.text_area("Olayı kendi cümlelerinle anlat", max_chars=3000, height=150, key=f"aciklama_{no}",
                                placeholder="Ne oldu, nerede ve ne zaman oldu? Ad, telefon gibi bilgileri yazma.")
        _yukleyici_metinlerini_cevir()
        resimler = st.file_uploader("Resim ekle (isteğe bağlı)", type=list(ek_mod.IZINLI_UZANTILAR),
                                    accept_multiple_files=True, key=f"resim_{no}", **_dosya_siniri(GENEL_YUKLEME_MB),
                                    help="En çok 3 resim, her biri en çok 5 MB (PNG, JPEG, WEBP). Konum gibi gizli bilgiler otomatik silinir.")
        baglanti_metni = st.text_area("Bağlantı ekle (isteğe bağlı)", max_chars=1600, height=80, key=f"baglanti_{no}",
                                      placeholder="https://... (her satıra bir bağlantı, en çok 3)")
        st.caption("Ekran görüntüsünde kendi adın veya profil fotoğrafın görünüyorsa kimliğin anlaşılabilir. "
                   "Resimler ve bağlantılar yalnızca yetkili kişilerce görülür.")
        onay = st.checkbox(
            "Gerçek kişisel bilgi içermeyen örnek bir açıklama girdiğimi onaylıyorum." if DEMO_MODU
            else "Bilgilendirme metnini okudum; verdiğim bilgilerin bildirim sürecinde işlenmesini kabul ediyorum.",
            key=f"onay_{no}")
        gonder = st.form_submit_button("Bildirimi gönder", type="primary")

    if not gonder:
        return
    if db.ayar_getir("bildirim_alimi", "acik") == "kapali" or db.ayar_getir("bakim_modu", "0") == "1":
        st.error("Yeni bildirim alımı geçici olarak durduruldu. Lütfen daha sonra tekrar dene.")
        return
    if not aciklama.strip():
        st.error("Lütfen olayı anlat.")
    elif not any(ch.isalnum() for ch in aciklama):
        st.error("Açıklama yalnızca boşluk veya noktalama işaretlerinden oluşamaz. Kısaca ne olduğunu yaz.")
    elif not onay:
        st.error("Lütfen onay kutusunu işaretle.")
    else:
        try:
            ek_listesi = ek_mod.resimleri_isle(resimler) + ek_mod.baglantilari_ayikla(baglanti_metni)
        except ek_mod.EkHata as e:
            st.error(_tr(str(e)))
            return
        izin, bekle = hiz_siniri("gonderim_zamanlari", FORM_PENCERE_SN, FORM_PENCERE_MAKS)
        if not izin:
            st.error(f"Kısa sürede çok fazla bildirim gönderildi. Lütfen yaklaşık {bekle} saniye sonra tekrar dene.")
            return
        try:
            sonuc = db.anonim_bildirim_ekle(jeton, olay_turu=olay_turu, ortam=ortam, zaman_bilgisi=zaman_bilgisi,
                                            tekrar_durumu=tekrar, aciklama=aciklama.strip(), demo=DEMO_MODU,
                                            devam_durumu=devam, acil_destek=acil_destek, ekler=ek_listesi)
        except db.AnonimHata as e:
            st.warning(e.mesaj)
            return
        except (sqlite3.Error, RuntimeError):
            st.error("Kayıt oluşturulamadı. Lütfen daha sonra tekrar dene.")
            return
        ss.son_bildirim = {"takip_no": sonuc["takip_no"], "maskelenen": sonuc["maskelenen"],
                           "oncelik": sonuc["analiz"].oncelik, "acil_destek": acil_destek}
        ss.form_surumu += 1   # formu (yalnızca BAŞARIDA) temizler
        st.rerun()


# ========================================================= 3. BİLDİRİM SORGULA
DURUM_ACIKLAMA = {
    "İnceleme bekliyor": "Bildirimin alındı. Yetkili kişi henüz incelemeye başlamadı.",
    "İnceleniyor": "Bildirimin yetkili kişiler tarafından inceleniyor.",
    "Takip gerekiyor": "İnceleme sürüyor; konu takip edilmeye devam ediyor.",
    "Sonuçlandırıldı": "Bildirimin değerlendirildi ve süreç tamamlandı.",
}


def sayfa_sorgula() -> None:
    baslik_blogu("TAKİP", "Bildirim sorgula",
                 "Takip koduyla durumu gör, aynı gün ek bilgi ekle. Mesajlaşma yoktur.")
    with st.form("sorgu_formu"):
        kod = st.text_input("Gizli takip kodu", placeholder="GO-XXXXXXXXXX", max_chars=20)
        ara = st.form_submit_button("Durumu göster", type="primary")
    if ara:
        izin, bekle = hiz_siniri("sorgu_zamanlari", SORGU_PENCERE_SN, SORGU_MAKS)
        if not izin:
            st.error(f"Çok fazla sorgu yapıldı. Lütfen yaklaşık {bekle} saniye sonra tekrar dene.")
            return
        ozet = db.anonim_takip_ozeti(kod)
        if not ozet:
            ss.pop("sorgu_aktif_kod", None)
            st.error("Bu kodla eşleşen bir kayıt bulunamadı. Kodu kontrol edip tekrar dene.")
            return
        ss["sorgu_aktif_kod"] = ozet["takip_no"]
    aktif = ss.get("sorgu_aktif_kod")
    if not aktif:
        return
    ozet = db.anonim_takip_ozeti(aktif)
    if not ozet:
        ss.pop("sorgu_aktif_kod", None)
        return
    st.markdown(
        f"<div class='record-banner'><div><div class='record-kicker'>TAKİP KODU</div>"
        f"<div class='record-id'>{html.escape(ozet['takip_no'])}</div></div>"
        f"{pill(ozet['durum'], DURUM_SINIF.get(ozet['durum'], 'status-waiting'))}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='durum-not'>{html.escape(_tr(DURUM_ACIKLAMA.get(ozet['durum'], '')))}</div>",
                unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.metric("Oluşturulma", format_timestamp(ozet["olusturma_zamani"], ss.get("dil", "Türkçe")))
    c2.metric("Son güncelleme", format_timestamp(ozet["son_guncelleme"], ss.get("dil", "Türkçe")))

    st.markdown("#### Ek bilgi ekle")
    if not ozet["ek_uygun"]:
        st.info("Ek bilgi yalnızca anonim bildirimlerde, bildirimin yapıldığı gün ve bildirim sonuçlanmadan önce "
                "eklenebilir.")
        return
    st.caption(f"Eklenen ek bilgi: {ozet['ek_adet']} / {db.MAKS_EK_SAYISI}. Ek bilgiler aynı bildirimin altına "
               f"eklenir; her ek arasında {db.EK_BEKLEME_SN} saniye beklenir.")
    if ozet["ek_kalan_hak"] == 0:
        st.info("Bugün için ek bilgi sınırına ulaştın.")
        return
    if ozet["bekle_sn"] > 0:
        st.warning(f"Yeni ek bilgi için yaklaşık {ozet['bekle_sn']} saniye beklemen gerekiyor.")
    if llm_analiz.etkin_mi():
        st.caption("Yazdığın ek bilgi de bildirimin gibi kişisel bilgileri maskelenip yapay zekâ servisine gönderilir.")
    ss.setdefault("anon_ek_surumu", 0)
    with st.form("anon_ek_formu"):
        ek = st.text_area("Eklemek istediğin bilgi", max_chars=db.MAKS_EK_UZUNLUGU, height=110,
                          key=f"anon_ek_{ss.anon_ek_surumu}",
                          placeholder="Ad, telefon gibi bilgileri yazma.")
        gonder = st.form_submit_button("Ek bilgiyi gönder", type="primary")
    if not gonder:
        return
    try:
        sonuc = db.ek_bilgi_ekle(aktif, ek)
    except db.AnonimHata as e:
        st.error(e.mesaj)
        return
    except (sqlite3.Error, RuntimeError):
        st.error("Ek bilgi kaydedilemedi. Lütfen daha sonra tekrar dene.")
        return
    ss.anon_ek_surumu += 1
    flash("success", f"Ek bilgin eklendi. Bugün {sonuc['kalan_hak']} ek bilgi hakkın kaldı.")
    st.rerun()


# ======================================================== 4. YÖNETİCİ GİRİŞİ
def _rol_giris_sayfasi(rol: str) -> None:
    etiket_kaynak = guvenlik.ROL_ETIKETLERI[rol]
    etiket = _tr(etiket_kaynak)
    sayfa_adi = "Yönetici girişi" if rol == "yonetici" else "Kurucu girişi"
    sayfa = _tr(sayfa_adi)
    aciklama = (
        _tr("Bildirim inceleme, rehberlik yönlendirmeleri ve önleyici çalışmalar için yetkili giriş.")
        if rol == "yonetici" else
        _tr("Proje raporlama, yönetim günlüğü ve yedekleme alanı.") + " "
        + _tr("Kurucu ekranlarında bildirim metni gösterilmez; ancak Kurucu'nun aldığı yedek dosyası bildirimleri de içerir.")
    )
    st.markdown(
        f"<div class='hero'><h1>{html.escape(sayfa)}</h1>"
        f"<p>{html.escape(aciklama)}</p></div>", unsafe_allow_html=True
    )

    if ss.yonetici_giris:
        aktif_rol = ss.yonetici_rol
        if aktif_rol == rol:
            st.success(_tr("Yönetici oturumu açık." if rol == "yonetici" else "Kurucu oturumu açık."))
            st.caption(f"{_tr('Aktif hesap:')} {ss.yonetici_adi}")
            hedef = "Bildirim inceleme" if rol == "yonetici" else "Kurucu kontrol paneli"
            st.button(_tr("Yetkili alanına git"), type="primary", on_click=sayfaya_git, args=(hedef,))
        else:
            mesaj = ("Şu anda Kurucu hesabı açık. Bu giriş türüne geçmek için önce mevcut oturumu kapatın."
                     if aktif_rol == "kurucu" else
                     "Şu anda Yönetici hesabı açık. Bu giriş türüne geçmek için önce mevcut oturumu kapatın.")
            st.warning(_tr(mesaj))
            dugme = "Mevcut oturumu kapat ve Kurucu girişine geç" if rol == "kurucu" else "Mevcut oturumu kapat ve Yönetici girişine geç"
            st.button(_tr(dugme), type="primary", on_click=oturumu_kapat_ve_giris_ac, args=(sayfa_adi,))
        return

    if ROL_HESAP_HATASI:
        if "password_hash geçersiz" in ROL_HESAP_HATASI:
            ayrinti = _tr("Parola özeti geçersiz veya örnek değer olarak bırakılmış. olustur_secrets.py aracını çalıştırıp üretilen tam PBKDF2 değerini Streamlit Secrets alanına yapıştırın.")
        elif "username ve password_hash zorunludur" in ROL_HESAP_HATASI:
            ayrinti = _tr("Yönetici ve kurucu için ayrı username ve password_hash alanları tanımlanmalıdır.")
        else:
            ayrinti = _tr("Hesap yapılandırmasını kontrol edin. Yönetici ve kurucu için ayrı hesaplar tanımlanmalıdır.")
        st.error(_tr("Hesap ayarı geçersiz:") + " " + ayrinti)
        _bolum = re.match(r"\[hesaplar\.(\w+)\]", ROL_HESAP_HATASI)
        _neden = re.search(r"Neden: (.*?)\. ", ROL_HESAP_HATASI)
        if _bolum or _neden:   # gizli bilgi içermez; yalnızca hangi bölümde ve neden
            st.info("Ayrıntı: " + (f"[hesaplar.{_bolum.group(1)}] bölümü. " if _bolum else "")
                    + (f"Neden: {_neden.group(1)}." if _neden else ""))
        return

    hesap = ROL_HESAPLARI.get(rol)
    if not hesap and not (rol == "yonetici" and OGRETMEN_HESAPLARI):
        st.error(_tr("Kurucu hesabı yapılandırılmamış. Streamlit Secrets içindeki [hesaplar.kurucu] bölümünü kontrol edin.") if rol == "kurucu"
                 else _tr("Yönetici veya öğretmen hesabı yapılandırılmamış. Streamlit Secrets içinde [hesaplar.yonetici] veya [hesaplar.ogretmenler.ogretmen1] bölümü tanımlanmalıdır."))
        return
    hesap = hesap or {}

    ogretmen_var = rol == "yonetici" and bool(OGRETMEN_HESAPLARI)
    if hesap.get("totp_hatasi") and not ogretmen_var:      # öğretmenler varken sayfa açık kalır, yalnızca bu hesap giremez
        st.error(_tr("Bu hesabın iki adımlı doğrulama anahtarı geçersiz, bu yüzden giriş kapatıldı.") + " " + _tr(hesap["totp_hatasi"]))
        return
    kalan = int(ss.kilit_bitis - time.time())
    if kalan > 0:
        st.error(f"Çok fazla hatalı deneme. Lütfen {kalan} saniye sonra tekrar deneyin.")
        return
    _cihaz_jetonu()          # tarayıcı jetonu: kilit sayacında hesabın kendi cihazını ayırmak için

    with st.form(f"{rol}_giris_formu"):
        kullanici = st.text_input("Kullanıcı adı")
        parola = st.text_input("Parola", type="password")
        iki_adim = bool(hesap.get("totp_secret")) or (
            ogretmen_var and any(h.get("totp_secret") for h in OGRETMEN_HESAPLARI.values()))
        kod = ""
        if iki_adim:
            kod = st.text_input("Doğrulama kodu (6 hane)", max_chars=7, key=f"{rol}_totp_kodu",
                                placeholder=_tr("Hesabında telefon kodu açık değilse boş bırak.") if ogretmen_var else None,
                                help=_tr("Telefonundaki doğrulama uygulamasında (Google/Microsoft Authenticator) görünen 6 haneli kod."))
        form_etiketi = "Yönetici olarak giriş yap" if rol == "yonetici" else "Kurucu olarak giriş yap"
        giris = st.form_submit_button(_tr(form_etiketi), type="primary")
    if not giris:
        return

    hesap_anahtari = db.giris_hesap_anahtari(rol, kullanici)
    cihaz = db.giris_cihaz_anahtari(ss.get("cihaz_jetonu_deger"))
    sayac_cihazi = cihaz if db.cihaz_guvenilir_mi(hesap_anahtari, cihaz) else ""
    if db.hesap_basarisiz_sayisi(hesap_anahtari, sayac_cihazi) >= HESAP_HATALI_ESIK:
        # Var olmayan kullanıcı adında da aynı yanıt verilir (hesabın var olup olmadığı anlaşılmaz).
        st.error("Bu hesap için çok fazla hatalı deneme yapıldı. Lütfen 15 dakika sonra tekrar deneyin.")
        return

    hesap_giris = hesap
    if rol == "yonetici":       # öğretmen hesapları da Yönetici girişinden, kendi kullanıcı adı ve parolasıyla girer
        hesap_giris = OGRETMEN_HESAPLARI.get(str(kullanici or "").strip().casefold(), hesap)
    giris_tamam = guvenlik.kimlik_dogrula_rol(kullanici, parola, hesap_giris)
    if giris_tamam and rol == "yonetici" and _hesap_askida(hesap_giris["username"]):
        st.error(_tr("Bu hesap Kurucu tarafından askıya alındı. Giriş yapılamaz; Kurucu ile görüşün."))
        return
    if giris_tamam and hesap_giris.get("totp_hatasi"):
        st.error(_tr("Bu hesabın iki adımlı doğrulama anahtarı geçersiz, bu yüzden giriş kapatıldı.") + " " + _tr(hesap_giris["totp_hatasi"]))
        return
    if giris_tamam and hesap_giris.get("totp_secret"):
        # Son kullanılan kod hesap başına tutulur: bir öğretmenin girişi diğerinin kodunu geçersiz kılmaz.
        son_anahtar = f"totp_son_{rol}" if hesap_giris is hesap else f"totp_son_ogretmen:{hesap_giris['username'].casefold()}"
        adim = guvenlik.totp_dogrula(hesap_giris["totp_secret"], kod)
        son = db.ayar_getir(son_anahtar, "0")
        son = int(son) if str(son).isdigit() else 0
        if adim is None or adim <= son:        # yanlış kod ya da aynı kodun yeniden kullanımı
            giris_tamam = False
        else:
            db.ayar_yaz(son_anahtar, str(adim))
    if giris_tamam:
        db.giris_denemesi_kaydet(True, hesap_anahtari, sayac_cihazi)
        db.cihaz_guven(hesap_anahtari, cihaz)
        _oturum_id = secrets.token_hex(8)
        try:
            db.oturum_ac(_oturum_id, rol, hesap_giris["username"])
        except Exception:
            _oturum_id = ""
        ss.update(
            oturum_id=_oturum_id,
            yonetici_giris=True,
            yonetici_adi=hesap_giris["username"],
            yonetici_rol=rol,
            son_etkinlik=time.time(),
            giris_zamani=time.time(),
            hatali_giris=0,
        )
        db.denetim_ekle(hesap_giris["username"], f"{guvenlik.ROL_ETIKETLERI[rol]} girişi")
        flash("success", _tr("Yönetici girişi başarılı." if rol == "yonetici" else "Kurucu girişi başarılı."))
        st.rerun()
    else:
        db.giris_denemesi_kaydet(False, hesap_anahtari, sayac_cihazi)
        ss.hatali_giris += 1
        db.denetim_ekle("(bilinmiyor)", f"Başarısız {etiket.lower()} giriş denemesi")
        if ss.hatali_giris >= OTURUM_HATALI_ESIK:
            ss.kilit_bitis = time.time() + OTURUM_KILIT_SN
            ss.hatali_giris = 0
        st.error("Kullanıcı adı, parola veya doğrulama kodu yanlış ya da bu giriş türü için yetkiniz yok." if iki_adim else "Kullanıcı adı veya parola yanlış ya da bu giriş türü için yetkiniz yok.")


def sayfa_yonetici_girisi() -> None:
    _rol_giris_sayfasi("yonetici")


def sayfa_kurucu_girisi() -> None:
    _rol_giris_sayfasi("kurucu")


# ===================================================== 5. BİLDİRİM İNCELEME
def _oncelik_karti(k: dict) -> None:
    """Açıklanabilir öncelik önerisi + yetkilinin nihai kararı (ayrı gösterilir)."""
    oneri = onc.kayit_icin_oneri(k)
    nihai = k.get("nihai_oncelik") or ""
    maddeler = "".join(f"<li>{html.escape(_tr(g))}</li>" for g in oneri.gerekceler)
    st.markdown(
        f"<div class='oneri-kutu {onc.SEVIYE_SINIF[oneri.seviye]}-b'>"
        f"<b>{html.escape(_tr('Önerilen öncelik'))}:</b> {seviye_pill(oneri.seviye)}"
        f"<div style='margin-top:.35rem'><b>{html.escape(_tr('Gerekçe'))}</b><ul>{maddeler}</ul></div>"
        f"<div style='margin-top:.35rem'><b>{html.escape(_tr('Yetkilinin nihai önceliği'))}:</b> "
        + (seviye_pill(nihai) if nihai else html.escape(_tr("Henüz belirlenmedi (öneri geçerli)")))
        + f"</div><div style='color:#5b6b7e;font-size:.82rem;margin-top:.35rem'>"
        f"{html.escape(_tr('Kural tabanlı öneridir; karar, suçlama veya olay doğrulaması değildir. Hiçbir kayıt bu öneri nedeniyle silinmez, gizlenmez veya kapatılmaz.'))}"
        f" · {html.escape(oneri.surum)}</div></div>", unsafe_allow_html=True)


def _kayit_detayi(k: dict) -> None:
    st.markdown("#### Bildirim ayrıntıları")
    a, b = st.columns(2)
    a.markdown(f"**Olay türü**  \n{_tr(k['olay_turu'])}\n\n**Ortam**  \n{_tr(k['ortam'])}\n\n**Yaklaşık zaman**  \n{_tr(k['zaman_bilgisi'])}")
    b.markdown(f"**Tekrarlanma**  \n{_tr(k['tekrar_durumu'])}\n\n**Oluşturulma**  \n{format_timestamp(k['olusturma_zamani'], ss.get('dil', 'Türkçe'))}\n\n"
               f"**{_tr('Kimlik durumu')}**  \n{_tr('Anonim' if k['anonim'] else 'Kimlik bilgisi belirtilmiş')}")
    a2, b2 = st.columns(2)
    a2.markdown(f"**{_tr('Olay devam ediyor mu?')}**  \n{_tr(k.get('devam_durumu') or 'Belirtilmedi')}")
    b2.markdown(f"**{_tr('Acil yetişkin desteği')}**  \n{_tr(k.get('acil_destek') or 'Belirtilmedi')}")
    _oncelik_karti(k)
    if yonlendirme is not None:
        yonlendirme.goster(st, k, _tr)
    if not k["anonim"]:
        with st.expander("Bildirimde belirtilen kişi bilgileri"):
            guvenli_metin(f"{_tr('Ad soyad:')} {(k['ad'] or _tr('Belirtilmedi'))} {k['soyad'] or ''}")
            guvenli_metin(f"{_tr('Sınıf:')} {_tr(k['sinif'] or 'Belirtilmedi')}")

    kategori_metin = ((k.get("olay_turu") or "") + " " + (k.get("kategoriler") or "")).casefold()
    tavsiyeler = None
    if "dijital" in kategori_metin or "siber" in kategori_metin:
        tavsiyeler = ["Varsa ilgili mesaj, bağlantı ve ekran görüntülerini güvenli biçimde muhafaza edin; gereksiz kişilerle paylaşmayın.",
                      "Öğrenciyle ayrı ve gizliliği koruyan bireysel görüşme yapın.",
                      "Okul prosedürüne uygun platform bildirim adımlarını ve güvenlik riskini değerlendirin.",
                      "Gerekirse veli ve okul yönetimiyle yetkili süreç üzerinden koordinasyon sağlayın."]
    elif "dışlama" in kategori_metin or "akran" in kategori_metin:
        tavsiyeler = ["Öğrenciyi suçlamadan, yönlendirici olmayan sorularla bireysel olarak dinleyin.",
                      "Olayın tekrarı, güç dengesi ve farklı ortamlardaki etkisini değerlendirin.",
                      "Sınıf ortamını ve akran ilişkilerini gözlemleyin; öğrencileri topluluk önünde etiketlemeyin.",
                      "Destek planını rehberlik servisi ve okulun ilgili ekibiyle birlikte belirleyin."]
    elif "tehdit" in kategori_metin or "fiziksel" in kategori_metin:
        tavsiyeler = ["Önce öğrencilerin o anki güvenliğini değerlendirin; yakın tehlikede okulun acil durum protokolünü uygulayın.",
                      "Tarafları tek başına yüzleştirmeyin; ilgili yetişkinleri ve okul yönetimini bilgilendirin.",
                      "Görüşmeleri ayrı ve gizli yürütün; beyanları yorum eklemeden kaydedin."]
    elif "hakaret" in kategori_metin or "alay" in kategori_metin:
        tavsiyeler = ["Öğrenciyi bireysel ve yargılamadan dinleyin; olayın sıklığını, bağlamını ve etkisini netleştirin.",
                      "Tanık beyanlarını ayrı alın; otomatik sinyali tek başına kanıt kabul etmeyin.",
                      "Güvenli sınıf iklimi ve davranış değişikliği için takip planı oluşturun."]
    if tavsiyeler:
        st.markdown("#### " + _tr("Rehberlik için önerilen adımlar"))
        with st.container(border=True):
            st.info("Genel kontrol listesidir; okul psikolojik danışmanı ve kurum protokolü tarafından uyarlanmalıdır.")
            for madde in tavsiyeler: st.markdown("- " + _tr(madde))

    st.markdown("**Açıklama**")
    with st.container(border=True):
        guvenli_metin(k["aciklama"] or "Açıklama bulunmuyor.")
    ekler = db.ek_bilgileri_getir(k["takip_no"])
    if ekler:
        st.markdown(f"**Anonim gönderenin ek bilgileri ({len(ekler)})**")
        for e in ekler:
            with st.container(border=True):
                st.caption(format_timestamp(e["zaman"], ss.get("dil", "Türkçe")))
                guvenli_metin(e["metin"])
    _bildirim_eklerini_goster(k["takip_no"])
    with st.expander("Otomatik sinyal ve değerlendirme notu", expanded=k["oncelik"] in ("Acil", "Yüksek")):
        st.write(f"**{_tr('Öncelik sinyali')}:** {_tr(k['oncelik'])}")
        kategori_goster = ", ".join(_tr(x) for x in (k["kategoriler"] or "").split(", ") if x)
        st.write(f"**Kategoriler:** {kategori_goster or '—'}")
        st.markdown(f"**{_tr('Eşleşen ifadeler:')}**")
        guvenli_metin(_tr("Belirgin eşleşme yok") if k["eslesmeler"] in ("", "Belirgin eşleşme yok") else k["eslesmeler"])
        for u in filter(None, (k["baglam_uyarilari"] or "").split(" | ")):
            st.warning(_tr(u))
        if k["maskelenen"]:
            maskeli_turler = ", ".join(_maske_adi(x) for x in (k["maskelenen"] or "").split(", ") if x)
            st.caption(f"Açıklamada otomatik maskelenen bilgi türleri: {maskeli_turler}")
        # Basit kalite kontrolü: kayıt silmez; yalnızca incelemeciye dikkat notu verir.
        aciklama_kontrol = (k.get("aciklama") or "").strip()
        kelimeler = [parca for parca in aciklama_kontrol.split() if any(ch.isalnum() for ch in parca)]
        yalniz_tekrar = len(aciklama_kontrol) >= 4 and len(set(aciklama_kontrol.lower().replace(" ", ""))) <= 2
        if len(aciklama_kontrol) < 8 or len(kelimeler) < 2 or yalniz_tekrar:
            st.warning("**Açıklama kalitesi kontrolü:** Metin çok kısa, yeterince açıklayıcı olmayabilir veya tekrar eden karakterler içeriyor. "
                       "Bu bir spam/asılsız bildirim kanıtı değildir; otomatik silinmez, yetkili kişi bağlamı kontrol etmelidir.")
        else:
            st.info("**Açıklama kalitesi kontrolü:** Metin temel uzunluk kontrolünü geçti. Bu, bildirimin doğru olduğu anlamına gelmez.")
        st.caption(f"Algılayıcı sürümü: {k['analiz_surumu'] or 'v1 (eski kayıt)'}. Bu sürüm gerçek bir yapay zekâ modeli değil, kural tabanlı sinyal ve basit metin kalite kontrolü kullanır. "
                   "Sinyal kanıt veya karar değildir; bağlamı anlayamaz. Eşleşme olmaması da sorun olmadığı anlamına gelmez.")


def _inceleme_formlari(k: dict) -> None:
    no = k["takip_no"]
    st.markdown("#### İnceleme ve yönlendirme")
    with st.form(f"inceleme_{no}"):
        c1, c2 = st.columns(2)
        durum = c1.selectbox("İnceleme durumu", DURUMLAR, key=f"durum_{no}",
                             index=DURUMLAR.index(k["durum"]) if k["durum"] in DURUMLAR else 0)
        birim = c2.selectbox("Sorumlu birim", BIRIMLER, key=f"birim_{no}",
                             index=BIRIMLER.index(k["birim"]) if k["birim"] in BIRIMLER else 0)
        sorumlu = st.text_input("Sorumlu öğretmen / yetkili kişi", value=k.get("sorumlu_kisi") or "",
                                max_chars=db.MAKS_SORUMLU_UZUNLUGU, key=f"sorumlu_{no}",
                                placeholder="Örn. Rehber öğretmen (öğrenci adı yazmayın)")
        oneri = onc.kayit_icin_oneri(k)
        secenekler = [""] + list(reversed(onc.SEVIYELER))
        mevcut = k.get("nihai_oncelik") or ""
        d1, d2 = st.columns(2)
        nihai = d1.selectbox("Nihai öncelik", secenekler, key=f"nihai_{no}",
                             index=secenekler.index(mevcut) if mevcut in secenekler else 0,
                             format_func=lambda v, _o=oneri.seviye: (f"{_tr('Öneriyi kullan')} ({_tr(_o)})" if v == ""
                                                                     else f"{_tr(v)} · {_tr(onc.SEVIYE_ACIKLAMA[v])}"))
        oncelik_notu = d2.text_input("Öncelik değişikliği gerekçesi (isteğe bağlı)", max_chars=300,
                                     key=f"oncelik_notu_{no}")
        karar = {} if yonlendirme is None else yonlendirme.karar_alanlari(st, k, _tr)
        kaydet = st.form_submit_button("Değişiklikleri kaydet", type="primary")
    if kaydet:
        try:
            degisen = db.durum_ve_birim_guncelle(no, durum, birim, ss.yonetici_adi, sorumlu_kisi=sorumlu,
                                                 nihai_oncelik=nihai, oncelik_notu=oncelik_notu, **karar)
        except db.KararEksik as e:
            st.error(_tr(str(e)) + " " + _tr("Formdaki değişiklikler henüz kaydedilmedi."))
        except (sqlite3.Error, ValueError, LookupError):
            st.error(_tr("Değişiklik kaydedilemedi. Lütfen yeniden deneyin."))
        else:
            flash("success" if degisen else "info",
                  "İnceleme bilgileri kaydedildi." if degisen else "Değişiklik yapılmadı; bilgiler zaten güncel.")
            st.rerun()

    notlar_k, gecmis_k = st.columns(2, gap="large")
    with notlar_k:
        st.markdown("#### İnceleme notları")
        with st.form(f"not_{no}"):
            metin = st.text_area("Yeni not", max_chars=db.MAKS_NOT_UZUNLUGU, key=f"not_metni_{no}",
                                 placeholder="İncelemeyle ilgili kısa not ekleyin.")
            gonder = st.form_submit_button("Notu kaydet")
        if gonder:
            try:
                db.not_ekle(no, metin, ss.yonetici_adi)
            except ValueError:
                st.error("Boş not eklenemez.")
            except (sqlite3.Error, LookupError):
                st.error("Not kaydedilemedi.")
            else:
                flash("success", "Not eklendi.")
                st.rerun()
        notlar = db.notlari_getir(no)
        if not notlar:
            st.caption("Henüz not eklenmemiş.")
        for n in notlar:
            with st.container(border=True):
                st.caption(f"{format_timestamp(n['zaman'], ss.get('dil', 'Türkçe'))} · {n['yazar'] or '—'}")
                guvenli_metin(n["not_metni"])
    with gecmis_k:
        st.markdown("#### İşlem geçmişi")
        gecmis = db.gecmisi_getir(no)
        if not gecmis:
            st.caption("Henüz işlem geçmişi yok.")
        for g in gecmis:
            with st.container(border=True):
                st.markdown(f"**{_tr(g['islem'])}**")
                st.caption(f"{format_timestamp(g['zaman'], ss.get('dil', 'Türkçe'))} · {_tr(g['aktor'] or '—')}")
                if g["ayrinti"]:
                    guvenli_metin(gecmis_ayrinti_cevir(g["ayrinti"]))


def _kayit_metrikleri(kayitlar: list[dict]) -> None:
    sayac = {d: sum(k["durum"] == d for k in kayitlar) for d in DURUMLAR}
    acil = len(risk.sekme_ayir(kayitlar)[0])
    gecikmis = sum(db.sla_gecikmis_mi(k, SLA_SAAT) for k in kayitlar)
    m1, m2, m3, m4, m5, m6, m7 = st.columns(7)
    m1.metric("Toplam kayıt", len(kayitlar))
    m2.metric("İlk inceleme", sayac["İnceleme bekliyor"])
    m3.metric("Aktif takip", sayac["İnceleniyor"] + sayac["Takip gerekiyor"])
    m4.metric("Sonuçlandırıldı", sayac["Sonuçlandırıldı"])
    m5.metric("Açık acil/öncelikli", acil)
    m6.metric(f"{SLA_SAAT} saati aşan bekleyen", gecikmis)
    m7.metric("Filtrelenen veri (karantina)", sum(risk.karantinada_mi(k) for k in kayitlar))


def _risk_karti(k: dict) -> None:
    """Risk puanı, otomatik özet ve karantina işlemleri (yalnızca yönetici sayfasında çağrılır)."""
    puan = risk.kayit_risk(k)
    analiz = risk.analiz_et(k.get("aciklama", ""), olay_turu=k.get("olay_turu", ""),
                            tekrar_durumu=k.get("tekrar_durumu", ""), devam_durumu=k.get("devam_durumu", "") or "",
                            acil_destek=k.get("acil_destek", "") or "")
    etiket = risk.risk_seviyesi_etiketi(puan)
    st.markdown("#### " + _tr("Risk puanı ve özet"))
    with st.container(border=True):
        c1, c2 = st.columns([1, 3])
        c1.metric("Risk puanı", f"{puan}/10", help=_tr(etiket))
        with c2:
            _bekliyor = k.get("ai_kaynagi") == db.AI_BEKLIYOR and db.gecen_saat(k["olusturma_zamani"]) < 0.2
            _ai = k.get("ai_kaynagi") not in ("", None, db.AI_BEKLIYOR)
            st.markdown(f"**{_tr('AI Kısa Özeti') if _ai else _tr('Otomatik özet (kural tabanlı)')}**")
            guvenli_metin(k.get("ai_ozet") or analiz.ozet)
        if analiz.nedenler and not analiz.spam:
            st.caption(_tr("Puan nedenleri:") + " " + "; ".join(_neden_cevir(n) for n in analiz.nedenler))
        if _ai:
            st.caption(_tr("Risk puanı ve özet harici bir yapay zekâ modeliyle (kişisel bilgileri maskelenmiş metin üzerinden) üretildi ve yerel güvenlik kurallarıyla sınırlandı.")
                       + f" ({k.get('ai_kaynagi')}) " + _tr("Karar veya kanıt sayılmaz; kararı yetkili kişi verir."))
        else:
            st.caption(_tr("Risk puanı ve özet yerel anahtar kelime kurallarıyla üretilir; yapay zekâ modeli değildir, karar veya kanıt sayılmaz."))
            if _bekliyor:
                st.info(_tr("Yapay zekâ analizi sürüyor (birkaç saniye ile 1-2 dakika). Sonuç gelince risk puanı ve özet güncellenir; sayfayı yenileyip kaydı tekrar seçin."))
            elif llm_analiz.etkin_mi():
                st.warning(_tr("Yapay zekâ açık ama bu kayıtta kullanılamadı; yerel kurallara dönüldü. Son hata:") + " "
                           + (guvenlik.duz_metin(llm_analiz.durum_ozeti()["son_hata"]) or _tr("kayıt yok (eski kayıt olabilir)")))
        no = k["takip_no"]
        if risk.karantinada_mi(k):
            st.warning(_tr("Bu kayıt karantinada: anlamsız/test/şaka olabileceği düşünülerek ana listeden ayrıldı. Silinmedi; istatistiklerde filtrelenen veri olarak sayılır.")
                       + " " + _tr("Neden:") + " " + (guvenlik.duz_metin(_tr(k.get("spam_nedeni"))) if k.get("spam_nedeni") else "—"))
            if st.button("Genel bildirimlere taşı", key=f"spam_cikar_{no}", type="primary"):
                db.spam_durumu_degistir(no, "serbest", ss.yonetici_adi, "Yetkili inceledi; gerçek bildirim.")
                flash("success", "Kayıt genel bildirimlere taşındı.")
                st.rerun()
        else:
            if st.button("Karantinaya al (spam/test)", key=f"spam_al_{no}"):
                db.spam_durumu_degistir(no, "karantina", ss.yonetici_adi)
                flash("info", "Kayıt karantinaya alındı; silinmedi.")
                st.rerun()


def _neden_cevir(n: str) -> str:
    """'Etiket: değer' biçimli puan nedenlerinde yalnızca bilinen etiket/değerleri çevirir (anahtar kelimelere dokunmaz)."""
    etiket, ayrac, deger = n.partition(": ")
    if not ayrac:
        return _tr(n)
    bilinen = set(ONCELIKLER) | set(OLAY_TURLERI)
    return f"{_tr(etiket)}: " + (_tr(deger) if deger in bilinen else deger)


def _goruntuleme_yaz(k: dict, secerek: bool) -> None:
    """v3.28: hangi hesabın hangi kaydı açtığını mühürlü günlüğe yazar (oturumda kayıt başına bir kez).
    Kurucu bu günlüğü gördüğü için takip kodu değil kayıt numarası yazılır. Hata sayfayı bozmaz."""
    yazilan = ss.setdefault("_goruntulenen", set())
    anahtar = (ss.yonetici_adi, k["id"], secerek)
    if anahtar in yazilan:
        return
    try:
        db.denetim_ekle(ss.yonetici_adi, "Kayıt görüntülendi",
                        f"kayıt no {k['id']} · " + ("seçerek açtı" if secerek else "listede kendiliğinden açıldı"))
        yazilan.add(anahtar)
    except sqlite3.Error:
        pass


def _kayitlar_sekmesi(tum_kayitlar: list[dict], havuz: list[dict], onek: str, varsayilan_sira: str,
                      bos_mesaj: str) -> None:
    kayitlar = havuz
    seviye = {k["takip_no"]: onc.etkin_oncelik(k) for k in kayitlar}
    if not kayitlar:
        st.info(bos_mesaj)
        return

    filtre_k, detay_k = st.columns([0.9, 1.7], gap="large")
    with filtre_k:
        st.markdown("#### Kayıt kuyruğu")
        arama = st.text_input("Kayıt ara", placeholder="Takip kodu, olay türü, ortam veya birim", key=f"{onek}_arama")
        durum_f = st.selectbox("İnceleme durumu", ["Tüm durumlar"] + DURUMLAR, key=f"{onek}_durum")
        seviye_f = st.selectbox("Öncelik seviyesi", ["Tümü"] + list(reversed(onc.SEVIYELER)), key=f"{onek}_seviye")
        olay_f = st.selectbox("Bildirim türü", ["Tümü"] + OLAY_TURLERI, key=f"{onek}_olay_turu")
        oncelik_f = st.selectbox("Öncelik sinyali", ["Tümü"] + list(ONCELIKLER[::-1]), key=f"{onek}_oncelik")
        tur_f = st.selectbox("Kimlik durumu", ["Tümü", "Anonim", "Kimlik bilgisi belirtilmiş"], key=f"{onek}_anonim")
        sla_f = st.checkbox(f"Yalnızca {SLA_SAAT} saati aşan bekleyenler", key=f"{onek}_sla")
        birim_f = st.selectbox("Sorumlu birim", ["Tüm birimler"] + BIRIMLER, key=f"{onek}_birim")
        st.markdown("**Tarih aralığı**")
        tarih_bugun = datetime.now(db.TZ).date()
        tarih_siniri = min((datetime.strptime(k["olusturma_zamani"][:10], "%Y-%m-%d").date()
                            for k in tum_kayitlar), default=tarih_bugun)
        t1, t2 = st.columns(2)
        # Varsayılan aralık TÜM kayıtlardır: eski kayıtlar filtre yüzünden gizli kalmaz.
        tarih_bas = t1.date_input("Başlangıç tarihi", value=tarih_siniri,
                                  min_value=tarih_siniri, max_value=tarih_bugun, key=f"{onek}_tarih_bas")
        tarih_son = t2.date_input("Bitiş tarihi", value=tarih_bugun, min_value=tarih_siniri,
                                  max_value=tarih_bugun, key=f"{onek}_tarih_son")
        siralar = ["Risk puanı (yüksekten)", "Öncelik (yüksekten)", "En yeni önce", "En eski önce"]
        sirala = st.selectbox("Sıralama", siralar, index=siralar.index(varsayilan_sira), key=f"{onek}_sira")

        gorunen = []
        a = arama.strip().casefold()
        for k in kayitlar:
            try:
                kayit_tarihi = datetime.strptime(k["olusturma_zamani"][:10], "%Y-%m-%d").date()
            except (TypeError, ValueError):
                continue
            if tarih_bas > tarih_son or not (tarih_bas <= kayit_tarihi <= tarih_son): continue
            if durum_f != "Tüm durumlar" and k["durum"] != durum_f: continue
            if seviye_f != "Tümü" and seviye[k["takip_no"]] != seviye_f: continue
            if olay_f != "Tümü" and k["olay_turu"] != olay_f: continue
            if sla_f and not db.sla_gecikmis_mi(k, SLA_SAAT): continue
            if oncelik_f != "Tümü" and k["oncelik"] != oncelik_f: continue
            if tur_f == "Anonim" and not k["anonim"]: continue
            if tur_f == "Kimlik bilgisi belirtilmiş" and k["anonim"]: continue
            if birim_f != "Tüm birimler" and k["birim"] != birim_f: continue
            if a and a not in " ".join(str(k.get(x, "")) for x in ("takip_no", "olay_turu", "ortam", "birim",
                                                                   "sorumlu_kisi")).casefold():
                continue
            gorunen.append(k)
        gorunen.sort(key=lambda x: x["olusturma_zamani"], reverse=(sirala != "En eski önce"))
        if sirala.startswith("Risk"):
            gorunen.sort(key=lambda x: (risk.kayit_risk(x), onc.SEVIYE_SIRASI.get(seviye[x["takip_no"]], 0)),
                         reverse=True)
        elif sirala.startswith("Öncelik"):
            gorunen.sort(key=lambda x: (onc.SEVIYE_SIRASI.get(seviye[x["takip_no"]], 0),
                                        ONCELIK_SIRASI.get(x["oncelik"], 0)), reverse=True)  # kararlı sıralama

        st.caption(f"{len(gorunen)} kayıt")
        if not gorunen:
            st.info("Bu filtrelerle eşleşen kayıt bulunamadı.")
            return
        secenekler = [k["takip_no"] for k in gorunen]
        ek_say = db.ek_sayilari()
        etiket = {k["takip_no"]: f"{k['takip_no']} · {_tr(seviye[k['takip_no']])} · {_tr(k['olay_turu'])} · {_tr(k['durum'])}"
                  + (f" · {db.gecen_saat(k['olusturma_zamani']):.1f} {_tr('saat bekliyor')}" if k["durum"] == "İnceleme bekliyor" else "")
                  + (f" · +{ek_say[k['takip_no']]} {_tr('ek bilgi')}" if k["takip_no"] in ek_say else "")
                  + (" · " + _tr("GECİKMİŞ") if db.sla_gecikmis_mi(k, SLA_SAAT) else "")
                  + (" · " + _tr("DEMO") if k.get("demo") else "")
                  for k in gorunen}
        for _no in etiket:
            etiket[_no] = f"{risk.kayit_risk(next(x for x in gorunen if x['takip_no'] == _no))}/10 · " + etiket[_no]
        _sk = f"{onek}_secili"
        if ss.get(_sk) not in secenekler:
            ss[_sk] = secenekler[0]   # widget oluşturulmadan ÖNCE atama güvenlidir
            ss[f"{onek}_oto"] = secenekler[0]
        secili_no = st.selectbox("Kayıt seç", secenekler, key=_sk, format_func=etiket.get)
        k = next(x for x in gorunen if x["takip_no"] == secili_no)
        if ss.get(f"{onek}_oto") != secili_no:
            ss[f"{onek}_oto"] = None
        _goruntuleme_yaz(k, secerek=ss[f"{onek}_oto"] is None)
        st.caption("Açtığınız kayıtlar yönetim günlüğüne yazılır (kayıt numarasıyla; metin ve takip kodu yazılmaz).")
        st.markdown(
            f"<div class='record-banner'><div><div class='record-kicker'>SEÇİLİ KAYIT</div>"
            f"<div class='record-id'>{html.escape(k['takip_no'])}</div></div><div class='pills'>"
            f"{pill(k['durum'], DURUM_SINIF.get(k['durum'], 'status-waiting'))}"
            f"{seviye_pill(seviye[k['takip_no']])}"
            f"{pill('Sinyal: ' + k['oncelik'], ONCELIK_SINIF.get(k['oncelik'], 'prio-none'))}"
            f"<span class='pill prio-none'>{html.escape(_tr('Risk puanı'))}: {risk.kayit_risk(k)}/10</span>"
            + (pill("DEMO", "demo-tag") if k.get("demo") else "") + "</div></div>",
            unsafe_allow_html=True)
    with detay_k:
        _risk_karti(k)
        _kayit_detayi(k)
        _inceleme_formlari(k)


KIRMIZI_ALARM_ESIGI = 8


def _kirmizi_alarm(kayitlar: list[dict]) -> None:
    """Risk puanı >= 8 olan AÇIK ve karantinada olmayan kayıtlar için panelin en üstünde dikkat çekici uyarı."""
    kritik = [k for k in kayitlar if k["durum"] != "Sonuçlandırıldı" and not risk.karantinada_mi(k)
              and risk.kayit_risk(k) >= KIRMIZI_ALARM_ESIGI]
    _acil_kar = risk.acil_isaretli_karantina(kayitlar)
    if _acil_kar:
        st.warning(f"⚠️ {len(_acil_kar)} " + _tr("karantina kaydında öğrenci 'acil destek' veya 'devam ediyor' işaretlemiş. Metin anlamsız görünse de bu kayıtları gözden geçirin:")
                   + " " + ", ".join(k["takip_no"] for k in _acil_kar[:5]))
    if not kritik:
        return
    kritik.sort(key=lambda k: (-risk.kayit_risk(k), k["olusturma_zamani"]))
    kodlar = ", ".join(f"{html.escape(k['takip_no'])} ({risk.kayit_risk(k)}/10)" for k in kritik[:5])
    ek = f" +{len(kritik) - 5}" if len(kritik) > 5 else ""
    st.markdown(
        "<style>@keyframes go-nabiz{0%{box-shadow:0 0 0 0 rgba(200,16,46,.55)}70%{box-shadow:0 0 0 14px rgba(200,16,46,0)}"
        "100%{box-shadow:0 0 0 0 rgba(200,16,46,0)}}</style>"
        "<div role='alert' style='background:#B00020;color:#fff;border-radius:10px;padding:14px 18px;margin:0 0 14px;"
        "animation:go-nabiz 2s infinite;border:2px solid #7A0016'>"
        f"<div style='font-weight:800;font-size:1.05rem;letter-spacing:.3px'>🚨 {html.escape(_tr('KIRMIZI ALARM'))}: "
        f"{len(kritik)} {html.escape(_tr('açık kritik vaka (risk puanı 8 ve üzeri)'))}</div>"
        f"<div style='margin-top:4px;font-size:.92rem'>{kodlar}{ek}</div>"
        f"<div style='margin-top:4px;font-size:.85rem;opacity:.95'>{html.escape(_tr('Önce bu kayıtları insan değerlendirmesiyle inceleyin; gerekirse okul yönetimi ve acil yardım hatlarını devreye alın.'))}</div>"
        "</div>", unsafe_allow_html=True)


@st.fragment(run_every=60)
def _yeni_acil_seridi() -> None:
    """v3.29: Yönetici/öğretmen hangi sayfada olursa olsun, henüz incelenmemiş acil bildirimi dakikada bir denetleyip gösterir.

    Yalnız adet gösterir (metin ve takip kodu yok). Kendi kendine yenilenmesi oturum süresini UZATMAZ."""
    if not ss.get("yonetici_giris") or ss.get("yonetici_rol") != "yonetici":
        return
    if time.time() - ss.son_etkinlik > OTURUM_ZAMAN_ASIMI_SN:
        st.info(_tr("Uzun süredir işlem yapılmadı; yeni bildirimler artık burada gösterilmiyor. Sayfayı yenileyip yeniden giriş yapın."))
        return
    bekleyen = [k for k in risk.sekme_ayir(db.kayitlari_getir())[0] if k["durum"] == "İnceleme bekliyor"]
    if not bekleyen:
        return
    st.error(f"🚨 {len(bekleyen)} " + _tr("acil veya öncelikli bildirim henüz incelenmedi."))
    if ss.get("ana_menu") != "Bildirim inceleme" and st.button(_tr("İncelemeye git"), key="acil_serit_git", type="primary"):
        sayfaya_git("Bildirim inceleme")
        st.rerun()


def sayfa_inceleme() -> None:
    st.markdown("<div class='page-heading'><div class='eyebrow-dark'>KAYIT YÖNETİMİ</div><h1>Bildirim inceleme</h1>"
                "<p>Kayıtları tek bir çalışma alanında görüntüleyin, yönlendirin ve işlem geçmişini takip edin.</p></div>",
                unsafe_allow_html=True)
    yonetici_gerekli("Bildirim inceleme")
    kayitlar = db.kayitlari_getir()
    _kirmizi_alarm(kayitlar)
    _gunluk_ozet(kayitlar)
    _kayit_metrikleri(kayitlar)
    acil_l, genel_l, karantina_l = risk.sekme_ayir(kayitlar)
    sk_acil, sk_genel, sk_spam, sekme2, sekme3 = st.tabs([
        f"{_tr('Acil / Öncelikli')} ({len(acil_l)})", f"{_tr('Genel Bildirimler')} ({len(genel_l)})",
        f"{_tr('Spam / Karantina')} ({len(karantina_l)})", "Denetim kaydı", "Dışa aktarım ve saklama"])
    with sk_acil:
        st.caption(_tr("Risk puanı yüksek (7+) veya Kırmızı/Turuncu önerilen açık kayıtlar; en yüksek risk en üstte."))
        _kayitlar_sekmesi(kayitlar, acil_l, "acil", "Risk puanı (yüksekten)",
                          "Şu anda acil veya öncelikli açık kayıt yok.")
    with sk_genel:
        st.caption(_tr("Standart destek talepleri ve sonuçlandırılmış kayıtlar."))
        _kayitlar_sekmesi(kayitlar, genel_l, "genel", "Öncelik (yüksekten)",
                          "Genel bildirim listesi boş. Yeni bir bildirim oluşturulduğunda burada görünür.")
    with sk_spam:
        st.info(_tr("Anlamsız, test veya şaka olduğu düşünülen metinler ana listeyi kirletmemesi için buraya ayrılır. Kayıtlar silinmez, istatistiklerde filtrelenen veri olarak sayılır; yetkili tek tıkla genel listeye taşıyabilir. Yapay zekâ açıksa ayrımı model, kapalıysa basit kurallar yapar; yanılabilir, bu yüzden kayıtlar silinmez."))
        _acil_kar = risk.acil_isaretli_karantina(kayitlar)
        if _acil_kar:
            st.warning(f"{len(_acil_kar)} " + _tr("karantina kaydında öğrenci 'acil destek' veya 'devam ediyor' işaretlemiş. Metin anlamsız görünse de bu kayıtları gözden geçirin:")
                       + " " + ", ".join(k["takip_no"] for k in _acil_kar[:8]))
        _kayitlar_sekmesi(kayitlar, karantina_l, "spam", "En yeni önce", "Karantinada kayıt yok.")
    with sekme2:
        st.caption("Girişler, başarısız denemeler, dışa aktarımlar ve silme işlemleri burada izlenir.")
        satirlar = db.denetim_getir()
        if satirlar:
            st.dataframe([{"Zaman": format_timestamp(r["zaman"], ss.get("dil", "Türkçe")), "Kullanıcı": r["aktor"], "İşlem": _tr(r["islem"]),
                           "Ayrıntı": r["ayrinti"]} for r in satirlar], hide_index=True)
        else:
            st.info("Henüz denetim kaydı yok.")
    with sekme3:
        st.subheader("Dışa aktarım")
        kimlik = st.checkbox("Kimlik bilgilerini (ad, soyad, sınıf) dahil et", value=False,
                             help="Varsayılan olarak kapalıdır (veri minimizasyonu).")
        st.download_button("CSV indir", data=db.csv_aktar(kayitlar, kimlik),
                           file_name=f"guvenli_okul_{datetime.now(db.TZ):%Y%m%d_%H%M}.csv", mime="text/csv",
                           on_click=db.denetim_ekle,
                           args=(ss.yonetici_adi, "CSV dışa aktarım", "kimlik dahil" if kimlik else "kimlik hariç"))
        st.subheader("Kalıcı veri saklama")
        st.success("Bildirimler, inceleme notları, ek bilgiler, önleyici çalışmalar ve işlem geçmişi için 180/360 günlük otomatik silme yoktur. Süre dolduğu için kayıt silinmez.")
        st.caption("Kayıt silme arayüzü devre dışıdır. Veri kaybı riskine karşı Yönetim → Yedekleme ve geri yükleme bölümünden düzenli yedek alın.")
    altbilgi()


# ========================================================== 6. İSTATİSTİKLER
SEVIYE_KISA = {"Kırmızı": "acil", "Turuncu": "yüksek öncelikli", "Sarı": "öncelikli", "Mavi": "standart"}


def _sure_metni(o: dict) -> str:
    """Ortadaki süreyi (medyan) okunur yazar: 2 günden kısaysa saat, uzunsa gün."""
    if not o["n"]:
        return _tr("Veri yok")
    saat = o["medyan"]
    if saat < 1:
        return _tr("1 saatten az")
    return f"{saat:.0f} {_tr('saat')}" if saat < 48 else f"{saat / 24:.0f} {_tr('gün')}"


def sayfa_istatistikler() -> None:
    """v3.32.2: önce en gerekli dört sayı ve iki grafik; kalan her şey "Ayrıntılı bilgiler" bölümünde. Hesaplar değişmedi."""
    st.title("İstatistikler")
    if not ISTATISTIKLER_HERKESE_ACIK:
        yonetici_gerekli("İstatistikler")
    s = db.istatistik_ozeti()
    st.caption("Kaç bildirim geldi, kaçı incelendi ve ne kadar aciller? Yalnız bu sitedeki bildirimler sayılır.")
    if not s["toplam"]:
        st.info("Henüz kayıt yok. Yeni kayıtlar eklendikçe istatistikler burada görüntülenir.")
        return
    if s["toplam"] < 10:
        st.warning("Bildirim sayısı çok az. Bu sayılardan okul hakkında sonuç çıkarmayın.")
    if s.get("demo"):
        st.info(_tr("Demo kayıtları dahil:") + f" {s['demo']}/{s['toplam']}. "
                + _tr("Demo kayıtları gerçek olay olarak yorumlanmamalıdır."))
    d = s["durum"]
    m = st.columns(4)
    m[0].metric("Gelen bildirim", s["toplam"])
    m[1].metric("Henüz incelenmedi", d["İnceleme bekliyor"])
    m[2].metric("Üzerinde çalışılıyor", d["İnceleniyor"] + d["Takip gerekiyor"])
    m[3].metric("Kapandı", d["Sonuçlandırıldı"])
    if s["yuksek_risk_acik"]:
        st.warning(f"{_tr('Kapanmamış yüksek riskli bildirim sayısı:')} {s['yuksek_risk_acik']}. "
                   + _tr("Önce bunlar incelenmeli."))
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.subheader("Ne kadar acil?")
        ek_sayfalar.cubuklar({f"{sv}: {SEVIYE_KISA[sv]}": adet for sv, adet in s["oncelik_seviyesi"].items()},
                             renkler=list(ek_sayfalar.SEVIYE_RENK.values()))
    with c2:
        st.subheader("Ne tür olaylar bildirildi?")
        ek_sayfalar.cubuklar(dict(sorted(s["tur"].items(), key=lambda x: -x[1])))
    with st.expander("Ayrıntılı bilgiler"):
        x = st.columns(2)
        x[0].metric("İncelemeye başlanana kadar geçen süre", _sure_metni(s["ilk_inceleme_saat"]))
        x[1].metric("Kapanana kadar geçen süre", _sure_metni(s["sonuclanma_saat"]))
        st.caption("Süreler küçükten büyüğe dizilir, tam ortadaki değer yazılır. Böylece çok geç kalmış tek bir bildirim sonucu bozmaz.")
        st.caption(f"{_tr('Hesaba katılan bildirim sayısı (inceleme / kapanma):')} {s['ilk_inceleme_saat']['n']} / {s['sonuclanma_saat']['n']}")
        y = st.columns(3)
        y[0].metric("İsimsiz bildirim", f"{s['anonim']}/{s['toplam']}")
        y[1].metric("Şaka veya anlamsız sayılan", s["filtrelenen"])
        y[2].metric("Gerçek (demo olmayan) bildirim", s["gercek"])
        st.caption("Şaka veya anlamsız sayılan bildirimler karantinada durur, silinmez. Yukarıdaki sayılara dahildir; yalnız yüksek riskli sayısına ve risk puanı grafiğine girmez.")
        z1, z2 = st.columns(2, gap="large")
        with z1:
            st.markdown("**" + _tr("Risk puanı (1 ile 10 arası)") + "**")
            ek_sayfalar.cubuklar(s["risk_dagilimi"])
        with z2:
            st.markdown("**" + _tr("Yalnız metindeki sözlere göre sinyal") + "**")
            ek_sayfalar.cubuklar(dict(reversed(s["oncelik"].items())))
        st.caption(f"{_tr('Önceliğini yetkilinin belirlediği bildirim:')} {s['nihai_belirlenen']}. "
                   + _tr("Diğerlerinde sitenin önerisi sayılır."))
        st.markdown("**" + _tr("Son 30 günde gelen bildirimler") + "**")
        if s["gunluk"]:
            bugun, sayi = datetime.now(db.TZ).date(), dict(s["gunluk"])
            gunler = [bugun - timedelta(days=i) for i in range(30, -1, -1)]
            st.bar_chart({g.strftime("%d.%m"): sayi.get(g.isoformat(), 0) for g in gunler}, sort=False, height=240)
        else:
            st.caption("Bu dönemde kayıt yok.")


# ================================================== 7. ARAŞTIRMA VE TEST
KONTROL_LISTESI = (
    ("T01", "Anonim bildirim", "Formda ad/soyad/sınıf istenmemeli ve kaydedilmemeli."),
    ("T02", "Sınıf seçenekleri", "9/A … 12/B seçenekleri görünmeli."),
    ("T03", "Takip kodu", "Her kayıt benzersiz ve tahmin edilmesi zor bir kod üretmeli."),
    ("T04", "Yetkisiz erişim", "Girişsiz, inceleme/istatistik/denetim kayıtları görünmemeli."),
    ("T05", "Durum güncelleme", "Değişiklik kaydedilmeli, geçmişe işlemi yapanla birlikte eklenmeli."),
    ("T06", "Not geçmişi", "Not kaydedilmeli; yazar bilgisiyle ilgili kayıtta görünmeli."),
    ("T07", "Boş form", "Açıklama veya onay yoksa kayıt oluşturulmamalı; yazılan metin silinmemeli."),
    ("T08", "Temiz başlangıç", "Yeni kurulumda örnek kayıt olmamalı; yeniden başlatmada kayıt silinmemeli."),
    ("T09", "İstatistikler", "Grafik toplamları kayıt sayılarıyla uyumlu olmalı."),
    ("T10", "Güvenli metin", "Arayüz gerçek kişisel veri girilmemesi gerektiğini açıkça belirtmeli."),
    ("T11", "Hatalı giriş sınırı", "5 hatalı denemeden sonra giriş geçici olarak kilitlenmeli."),
    ("T12", "Oturum zaman aşımı", "30 dakika hareketsizlikte yönetici oturumu kapanmalı."),
    ("T13", "Kişisel veri maskeleme", "Açıklamaya yazılan telefon/T.C. no/e-posta/IBAN kayıtta maskeli olmalı."),
    ("T14", "Takip kodu sorgusu", "Sorgu yalnızca durum ve tarih göstermeli; açıklama/not göstermemeli."),
    ("T15", "CSV dışa aktarım", "Kimlik alanları varsayılan olarak dışarıda olmalı; işlem denetim kaydına yazılmalı."),
    ("T16", "Günlük kota", "Anonim bildirimden sonra aynı cihazdan ikinci anonim bildirim engellenmeli."),
    ("T17", "Ek bilgi", "Takip koduyla aynı gün ek bilgi eklenebilmeli; 60 sn bekleme ve günde 3 sınırı uygulanmalı."),
)


def _degerlendirme_sekmesi() -> None:
    st.write("Algılayıcının sentetik (elle yazılmış, gerçek veri içermeyen) örnek kümesindeki performansını ölçer. "
             "Aynı ölçüm komut satırından `python -m unittest discover -s testler` ile de çalışır.")
    st.caption(f"{_tr('Algılayıcı sürümü')}: {ht.SURUM} · {_tr('Sözlük')}: {sum(ht.sozluk_ozeti().values())} {_tr('ifade')}, "
               + ", ".join(f"{_tr(k)}: {v}" for k, v in ht.sozluk_ozeti().items()))
    if st.button("Değerlendirmeyi çalıştır", type="primary"):
        ss["degerlendirme_sonucu"] = degerlendirme.degerlendir()
    r = ss.get("degerlendirme_sonucu")
    if not r:
        return
    m = st.columns(5)
    m[0].metric("Örnek sayısı", r["toplam"])
    m[1].metric("Kesinlik (precision)", f"{r['precision']:.2f}")
    m[2].metric("Duyarlılık (recall)", f"{r['recall']:.2f}")
    m[3].metric("F1", f"{r['f1']:.2f}")
    m[4].metric("Doğruluk", f"{r['accuracy']:.2f}")
    st.markdown("**Karışıklık matrisi**")
    st.table({"": ["Gerçekte sinyal var", "Gerçekte sinyal yok"],
              "Sinyal verildi": [r["tp"], r["fp"]], "Sinyal verilmedi": [r["fn"], r["tn"]]})
    st.markdown("**Örnek türüne göre doğruluk**")
    st.dataframe([{"Tür": t, "Örnek": o["n"], "Doğru": o["dogru"], "Oran": round(o["dogru"] / o["n"], 2)}
                  for t, o in r["tur_ozeti"].items()], hide_index=True)
    st.markdown("**Kategoriye göre yakalama (duyarlılık)**")
    st.dataframe([{"Kategori": t, "Örnek": o["n"], "Yakalanan": o["bulunan"], "Oran": round(o["bulunan"] / o["n"], 2)}
                  for t, o in r["kategori_ozeti"].items()], hide_index=True)
    with st.expander(f"Yanlış alarmlar ({len(r['yanlis_pozitifler'])}) ve kaçırılanlar ({len(r['kacirilanlar'])})"):
        st.write("**Yanlış alarm:**", r["yanlis_pozitifler"] or "—")
        st.write("**Kaçırılan:**", r["kacirilanlar"] or "—")
    st.warning("Küme küçüktür, araştırmacılar tarafından yazılmıştır ve sözlük bu kümeye bakılarak iyileştirilmiştir; "
               "sonuçlar iyimserdir ve genellenemez. Bilimsel geçerlik için bağımsız, etik onaylı ve en az iki "
               "değerlendiricinin etiketlediği bir veri kümesi gerekir.")
    st.download_button("Sonucu JSON olarak indir", json.dumps(r, ensure_ascii=False, indent=2),
                       file_name="degerlendirme_sonucu.json", mime="application/json")


def sayfa_arastirma() -> None:
    st.title("Araştırma ve kalite kontrol")
    s1, s2, s3 = st.tabs(["Otomatik değerlendirme", "Elle kontrol listesi", "Yöntem ve sınırlılıklar"])
    with s1:
        _degerlendirme_sekmesi()
    with s2:
        for kod, baslik, aciklama in KONTROL_LISTESI:
            with st.expander(f"{kod} · {_tr(baslik)}"):
                st.write(aciklama)
                st.checkbox("Bu senaryoyu test ettim", key=f"test_{kod}")
        bitti = sum(bool(ss.get(f"test_{kod}")) for kod, _, _ in KONTROL_LISTESI)
        st.progress(bitti / len(KONTROL_LISTESI), text=f"İşaretlenen test: {bitti}/{len(KONTROL_LISTESI)}")
        st.warning("İşaretler yalnızca bu oturumda tutulur; resmi test raporu veya bilimsel doğrulama yerine geçmez.")
    with s3:
        st.markdown("""
1. **Amaç:** Bildirim sürecinin anlaşılırlığını, temel işlevlerin doğruluğunu ve kural tabanlı sinyalin ölçülebilir
   başarımını raporlamak.
2. **Algılayıcı:** Makine öğrenmesi içermez; Türkçe'ye duyarlı normalleştirme (İ/ı, ASCII katlama), kelime başı sınırı,
   harf tekrarı/ayraç/rakamla yazım çözümü ve kategori+ağırlık tabanlı öncelik kuralı kullanır.
3. **Ölçüt:** Kesinlik, duyarlılık, F1 ve kategori bazlı yakalama; ayrıca "zor örnek" kümesiyle bilinen sınırlılıklar.
4. **Sınırlılıklar:** Bağlam, ironi, imâ ve ima yoluyla dışlama yakalanmaz; deyimsel abartı ("babam beni öldürecek")
   yanlış alarm üretir; yazım hataları ("apdal") kaçar; sözlük küçüktür.
5. **Yol haritası:** (a) etik kurul/okul izniyle, kimliksizleştirilmiş ve en az iki uzmanca etiketlenmiş veri kümesi,
   (b) değerlendiriciler arası uyum (Cohen kappa), (c) eğitim/doğrulama/test ayrımı, (d) kural tabanlı yöntemin bir
   dil modeli veya sınıflandırıcı ile karşılaştırılması, (e) kullanılabilirlik testi (SUS ölçeği).
6. **Etik:** Gerçek öğrenci verisi için önceden okul/veli onayı, gönüllülük, veri minimizasyonu ve güvenli saklama planı
   gerekir. Araştırma ve testlerde gerçek öğrenci verisi kullanmayın.""")


# ======================================================= 8. GÜVENLİ KULLANIM
SINIRLAR = (
    "Acil yardım hattı değildir, 7/24 izlenmez. Acil tehlikede 112'yi ara.",
    "Bildirimleri yetkili okul görevlileri inceler. Polise, MEB'e veya başka bir kuruma otomatik bildirim gitmez.",
    "Sistem kesin karar vermez. Yanlış uyarı verebilir veya bir olayı kaçırabilir.",
    "Ad sorulmaz. Yazıdaki isimleri okul görevlisi görür; yapay zekâya giden kopyada gizlenir, ama bazıları kaçabilir. Resimdeki isimler gizlenmez.",
    "Kayıtlar ABD'deki bir sunucuda tutulur. Site yeniden başlarsa silinebilir, bu yüzden düzenli yedek gerekir.",
    "Parola, geçici kilit ve telefon kodu gibi korumalar vardır. Bağımsız bir güvenlik testinden geçmemiştir.",
)


def sayfa_guvenli_kullanim() -> None:
    st.title("Güvenli kullanım")
    st.markdown(acil_hat_html(), unsafe_allow_html=True)
    st.subheader("Platformun işlevleri")
    st.markdown("""
- Kimlik sormadan bildirim alır (ad, sınıf, telefon istenmez; bildirim zamanı kaydedilir); günde bir bildirim hakkı vardır.
- Açıklamadaki telefon, T.C. kimlik numarası, e-posta ve IBAN'ı otomatik maskeler.
- Takip koduyla durum sorgulamaya ve (anonim kayıtlarda, aynı gün) ek bilgi eklemeye izin verir.
- Yönetici girişinden sonra kayıtları listeler; durum/birim günceller; not ve işlem geçmişi tutar.
- Girişleri ve yönetici işlemlerini denetim kaydında saklar; CSV dışa aktarım ve veritabanı yedekleme/geri yükleme sunar. Kayıtlar süre dolduğu için otomatik silinmez.
- İfade eşleşmelerini yalnızca insan incelemesi için öncelik sinyali olarak gösterir.""")
    st.subheader("Sınırlar")
    for madde in SINIRLAR:
        st.markdown(f"- {madde}")
    altbilgi()


_CIHAZ_HTML = r"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"></head><body>
<script>
/* Cihaz jetonu bileşeni: jeton bu bileşenin KENDİ localStorage'ında (yedek: çerez) saklanır ve
   Streamlit'e geri gönderilir. Kimlikle ilişkisi yoktur; yalnızca günlük kotayı uygulamak içindir. */
(function () {
  var HEX = /^[a-f0-9]{48}$/;
  function uret() {
    var a = new Uint8Array(24); crypto.getRandomValues(a);
    return Array.from(a, function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
  }
  function cerezOku() {
    var m = document.cookie.match(/(?:^|; )gb_cihaz=([a-f0-9]{48})/); return m ? m[1] : null;
  }
  var t = null;
  try { t = localStorage.getItem("gb_cihaz"); } catch (e) {}
  if (!t || !HEX.test(t)) t = cerezOku();
  if (!t || !HEX.test(t)) t = uret();
  try { localStorage.setItem("gb_cihaz", t); } catch (e) {}
  try { document.cookie = "gb_cihaz=" + t + ";max-age=31536000;path=/;SameSite=Lax"; } catch (e) {}

  function gonder(tip, ek) {
    window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: tip }, ek), "*");
  }
  var gonderildi = false;
  window.addEventListener("message", function (e) {
    if (e.data && e.data.type === "streamlit:render" && !gonderildi) {
      gonderildi = true;
      gonder("streamlit:setComponentValue", { value: t, dataType: "json" });
    }
  });
  gonder("streamlit:componentReady", { apiVersion: 1 });
  gonder("streamlit:setFrameHeight", { height: 0 });
})();
</script></body></html>
"""


def _cihaz_bileseni_hazirla():
    """Bileşen dosyasını çalışma anında geçici klasöre yazar (depoda ayrı klasör gerekmez).
    Başarısız olursa None döner; uygulama çökmez, kota yalnızca oturum düzeyinde çalışır."""
    try:
        klasor = Path(tempfile.gettempdir()) / "guvenli_okul_cihaz_bileseni"
        klasor.mkdir(parents=True, exist_ok=True)
        dosya = klasor / "index.html"
        if not dosya.exists() or dosya.read_text(encoding="utf-8") != _CIHAZ_HTML:
            dosya.write_text(_CIHAZ_HTML, encoding="utf-8")
        return components.declare_component("cihaz_jetonu", path=str(klasor))
    except Exception:
        return None


_CIHAZ_BILESENI = _cihaz_bileseni_hazirla()


def _cihaz_jetonu() -> str | None:
    """Tarayıcıda kalıcı (localStorage + çerez yedeği) rastgele cihaz jetonu. Küçük bir yerel bileşen
    jetonu tarayıcıdan okuyup Streamlit'e gönderir; ilk çalışmada henüz gelmemiş olabilir (None).
    Kimlikle ilişkisi yoktur; veritabanında yalnızca SHA-256 özeti ve gün saklanır."""
    if _CIHAZ_BILESENI is None:  # yedek: yalnızca bu oturum için jeton (yenilemede sıfırlanır)
        ss.setdefault("cihaz_jetonu_deger", secrets.token_hex(24))
        return ss["cihaz_jetonu_deger"]
    deger = _CIHAZ_BILESENI(key="cihaz_jetonu", default=None)
    if isinstance(deger, str) and re.fullmatch(r"[a-f0-9]{48}", deger):
        ss["cihaz_jetonu_deger"] = deger
    return ss.get("cihaz_jetonu_deger")


def sayfa_destek() -> None:
    ek_sayfalar.destek()
    altbilgi()


def sayfa_trend() -> None:
    yonetici_gerekli("Trend ve ortam")
    ek_sayfalar.trend()
    altbilgi()


def sayfa_kvkk() -> None:
    ek_sayfalar.kvkk(bool(ss.yonetici_giris))
    altbilgi()


def sayfa_mimari() -> None:
    ek_sayfalar.mimari(llm_analiz.durum_ozeti())
    if ss.get("yonetici_giris") and ss.get("yonetici_rol") == "yonetici":
        st.markdown("#### " + _tr("Yapay zekâ bağlantı testi (yönetici)"))
        st.caption(_tr("Sentetik bir cümleyle servisi dener; gerçek bildirim göndermez, anahtarı göstermez."))
        if st.button("Yapay zekâ bağlantısını test et", key="ai_test"):
            with st.spinner(_tr("Modeller deneniyor, bu bir dakika sürebilir…")):
                tamam, mesaj = llm_analiz.baglanti_testi()
            (st.success if tamam else st.error)("Bağlantı başarılı. " + mesaj if tamam else mesaj)
    altbilgi()


def sayfa_etki_merkezi() -> None:
    yonetici_gerekli("Etki Merkezi")
    st.title("Etki Merkezi")
    st.caption("Anonim ve toplu bildirim eğilimlerinden hareketle önleyici çalışmalar planlayın ve takip edin.")
    st.info("Sorumlu öğretmen/yetkili kişi bilgisini yönetici kendisi girer. Öğrenci adı, telefon gibi kişisel bilgileri bu alanlara yazmayın.")
    ozet = db.onleyici_ozeti()
    kartlar = st.columns(4)
    for kolon, etiket in zip(kartlar, ("Planlandı", "Devam ediyor", "Tamamlandı", "Toplam")):
        kolon.metric(etiket, ozet.get(etiket, 0))

    with st.expander("+ Yeni önleyici çalışma oluştur", expanded=not bool(db.onleyici_calismalari_getir())):
        with st.form("etki_yeni_calisma_form"):
            baslik = st.text_input("Çalışma başlığı", max_chars=120, placeholder="Örn. Dijital güvenlik farkındalık çalışması")
            aciklama = st.text_area("Açıklama ve hedef", max_chars=2000, placeholder="Çalışmanın amacı ve planlanan adımlar...")
            c1, c2 = st.columns(2)
            with c1:
                konu = st.selectbox("İlişkili konu", ["Genel"] + OLAY_TURLERI)
                hedef = st.selectbox("Hedef ortam", ["Tümü"] + ORTAMLAR)
                plan_tarih = st.date_input("Planlanan tarih", value=datetime.now(db.TZ).date())
            with c2:
                sorumlu = st.text_input("Sorumlu öğretmen / yetkili kişi", max_chars=100, placeholder="Yönetici kendisi yazar")
                birim = st.text_input("Sorumlu birim", max_chars=100, placeholder="Örn. Rehberlik servisi")
            olustur = st.form_submit_button("Çalışmayı kaydet", type="primary", width="stretch")
        if olustur:
            try:
                yeni_id = db.onleyici_calisma_ekle(
                    baslik=baslik, aciklama=aciklama, konu=konu, hedef_ortam=hedef,
                    sorumlu_kisi=sorumlu, sorumlu_birim=birim,
                    planlanan_tarih=plan_tarih.isoformat(), aktor=ss.yonetici_adi or "Yönetici")
                db.denetim_ekle(ss.yonetici_adi or "Yönetici", "Önleyici çalışma oluşturuldu", f"Çalışma no: {yeni_id}")
                flash("success", "Önleyici çalışma kaydedildi.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    st.subheader("Önleyici çalışmalar")
    calismalar = db.onleyici_calismalari_getir()
    if not calismalar:
        st.info("Henüz çalışma oluşturulmadı. İlk çalışmayı yukarıdaki formdan ekleyebilirsiniz.")
        altbilgi()
        return
    for calisma in calismalar:
        # Başlık, açıklama ve sorumlu bilgisi yönetici tarafından yazılan serbest metindir; otomatik çevrilmez.
        _orijinal_expander = getattr(st, "_guvenli_okul_originals", {}).get("expander", st.expander)
        with _orijinal_expander(f"{calisma['baslik']} · {_tr(calisma['durum'])}"):
            if calisma["aciklama"]:
                guvenli_metin(calisma["aciklama"])
            else:
                st.caption("Açıklama eklenmedi.")
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**{_tr('Konu:')}** {_tr(calisma['konu'])}")
            c2.markdown(f"**{_tr('Hedef ortam:')}** {_tr(calisma['hedef_ortam'])}")
            c3.markdown(f"**{_tr('Planlanan tarih:')}** {calisma['planlanan_tarih']}")
            st.markdown(f"**{_tr('Sorumlu:')}**")
            guvenli_metin(calisma["sorumlu_kisi"])
            st.markdown(f"**{_tr('Sorumlu birim:')}**")
            guvenli_metin(calisma["sorumlu_birim"] or _tr("Belirtilmedi"))
            with st.form(f"etki_guncelle_{calisma['id']}"):
                yeni_durum = st.selectbox("Çalışma durumu", db.ONLEYICI_DURUMLAR,
                                          index=db.ONLEYICI_DURUMLAR.index(calisma['durum']), key=f"etki_durum_{calisma['id']}")
                yeni_sorumlu = st.text_input("Sorumlu öğretmen / yetkili kişi", value=calisma["sorumlu_kisi"], max_chars=100, key=f"etki_sorumlu_{calisma['id']}")
                yeni_birim = st.text_input("Sorumlu birim", value=calisma["sorumlu_birim"], max_chars=100, key=f"etki_birim_{calisma['id']}")
                degerlendirme = st.text_area("Değerlendirme / işlem notu", max_chars=1000, key=f"etki_not_{calisma['id']}")
                guncelle = st.form_submit_button("Değişiklikleri kaydet")
            if guncelle:
                try:
                    db.onleyici_calisma_guncelle(calisma["id"], durum=yeni_durum, sorumlu_kisi=yeni_sorumlu,
                                                 sorumlu_birim=yeni_birim, aktor=ss.yonetici_adi or "Yönetici", not_metni=degerlendirme)
                    db.denetim_ekle(ss.yonetici_adi or "Yönetici", "Önleyici çalışma güncellendi", f"Çalışma no: {calisma['id']}")
                    flash("success", "Çalışma bilgileri güncellendi.")
                    st.rerun()
                except (ValueError, LookupError) as exc:
                    st.error(str(exc))
            gecmis = db.onleyici_calisma_gecmisi_getir(calisma["id"])
            st.markdown("**İşlem geçmişi**")
            if gecmis:
                _orijinal_dataframe = getattr(st, "_guvenli_okul_originals", {}).get("dataframe", st.dataframe)
                _orijinal_dataframe([{_tr("Zaman"): format_timestamp(g["zaman"], ss.get("dil", "Türkçe")),
                                      _tr("İşlemi yapan"): g["aktor"], _tr("İşlem"): _tr(g["islem"]),
                                      _tr("Ayrıntı"): g["ayrinti"]}
                                     for g in gecmis], hide_index=True, width="stretch")
            else:
                st.caption("Henüz işlem geçmişi yok.")
            if calisma["durum"] == "Tamamlandı":
                etki = db.onleyici_etki_karsilastir(calisma["id"])
                st.markdown("**Öncesi / sonrası gözlemsel karşılaştırma**")
                if not etki:
                    st.caption("Karşılaştırma için yeterli tarih bilgisi bulunmuyor.")
                elif etki.get("bekleniyor"):
                    st.caption("Sonraki 30 günlük dönem henüz tamamlanmadı. Karşılaştırma için 30 günün geçmesi bekleniyor.")
                elif etki["gizli"]:
                    st.caption("Her iki 30 günlük dönemde de en az 5 kayıt gerekir. Daha azsa sayılar gizlilik için gösterilmez.")
                else:
                    a, b, c = st.columns(3)
                    a.metric("Önceki 30 gün", etki["once"])
                    b.metric("Sonraki 30 gün", etki["sonra"])
                    c.metric("Fark", f"{etki['degisim']:+d}")
                st.caption("Bu karşılaştırma yalnızca bildirim sayısındaki gözlemsel değişimi gösterir; olayların gerçek sıklığını veya çalışmanın nedensel etkisini kanıtlamaz.")
    altbilgi()


# ============================================================== YÖNLENDİRME
# ======================================================= 10. YENİ YARDIMCI MERKEZLER

def sayfa_farkindalik() -> None:
    st.title("Farkındalık ve eğitim merkezi")
    st.caption("Öğrenciler, veliler ve okul topluluğu için güvenli, yargılayıcı olmayan bilgilendirme.")
    for kart in gelistirmeler.EGITIM_KARTLARI:
        with st.expander(_tr(kart["title"]), expanded=False):
            st.write(_tr(kart["summary"]))
            for adim in kart["steps"]:
                st.markdown(f"- {_tr(adim)}")
    st.info("Bu içerikler genel bilgilendirmedir; profesyonel destek veya okulun resmî prosedürlerinin yerine geçmez.")
    altbilgi()


def sayfa_yardim() -> None:
    st.title("Yardım merkezi")
    st.caption("Platformu güvenli biçimde kullanmak için kısa adımlar.")
    for baslik, aciklama in gelistirmeler.HELP_STEPS:
        st.markdown(f"### {_tr(baslik)}")
        st.write(_tr(aciklama))
    st.warning("Güvenli Okul, anonim bildirim ve takip sistemidir. Acil yardım hattı değildir; acil bir tehlike varsa hemen 112'yi arayın veya rehberlik servisine gidin.")
    altbilgi()


def sayfa_dil_erisim() -> None:
    st.title("Dil ve erişilebilirlik merkezi")
    st.caption("Arayüz dilini sol menüden değiştirebilirsiniz. Kullanıcı tarafından yazılan bildirimler ve yönetici notları özgün dilinde korunur.")
    st.markdown("**Desteklenen arayüz dilleri**")
    # Dil adları kendi dilinde kalır (çeviri katmanı atlanır); <bdi> Arapçada sıralamanın karışmasını önler.
    getattr(st, "_guvenli_okul_originals", {}).get("markdown", st.markdown)(
        " · ".join(f"<bdi>{_dil}</bdi>" for _dil in LANGUAGES), unsafe_allow_html=True)
    buyuk = st.checkbox("Yazıları büyüt", key="eris_buyuk")
    kontrast = st.checkbox("Yüksek kontrastı aç", key="eris_kontrast")
    if buyuk or kontrast:
        css = "<style>" + (".stApp {font-size:1.12rem!important} p,li,label {font-size:1.12rem!important}" if buyuk else "") + (".stApp {filter:contrast(1.18)}" if kontrast else "") + "</style>"
        st.markdown(css, unsafe_allow_html=True)
    st.info("Arapça seçildiğinde sağdan sola yazım yönü etkinleştirilir. Takip kodları soldan sağa korunur.")
    st.caption("Okulun ve projenin özel adları çevrilmez. Otomatik çeviri kullanıcı metinlerine uygulanmaz.")
    altbilgi()


def sayfa_takvim() -> None:
    yonetici_gerekli("Önleyici çalışma takvimi")
    st.title("Önleyici çalışma takvimi")
    st.caption("Etki Merkezi'nde oluşturulan çalışmaların yaklaşan tarihleri ve gecikme durumları.")
    uyarilar = gelistirmeler.takvim_uyarilari()
    if not uyarilar:
        st.success("Yaklaşan veya gecikmiş çalışma görünmüyor.")
    for u in uyarilar:
        item = u["item"]
        if u["type"] == "overdue":
            st.warning(f"{_tr('Gecikmiş:')} {item['baslik']} · {u['days']} {_tr('gün')}")
        else:
            st.info(f"{_tr('Yaklaşıyor:')} {item['baslik']} · {u['days']} {_tr('gün kaldı')}")
    calismalar = db.onleyici_calismalari_getir()
    if calismalar:
        st.dataframe([{"Çalışma":x["baslik"],"Tarih":x["planlanan_tarih"],"Durum":_tr(x["durum"]),"Sorumlu":x["sorumlu_kisi"],"Birim":x["sorumlu_birim"]} for x in calismalar], hide_index=True, width="stretch")
    st.caption("Takvim, Etki Merkezi'ndeki kayıtları kullanır; burada ikinci bir çalışma kaydı oluşturulmaz.")
    altbilgi()


def sayfa_bildirim_merkezi() -> None:
    yonetici_gerekli("Yönetici bildirim merkezi")
    st.title("Yönetici bildirim merkezi")
    st.caption("Bekleyen bildirimler, SLA uyarıları ve yaklaşan önleyici çalışmalar için yönetim özeti.")
    kayitlar = db.kayitlari_getir(limit=10000)
    bekleyen = [k for k in kayitlar if k.get("durum") == "İnceleme bekliyor"]
    geciken = [k for k in bekleyen if db.sla_gecikmis_mi(k, SLA_SAAT)]
    c1,c2,c3=st.columns(3); c1.metric("Bekleyen bildirim",len(bekleyen)); c2.metric("24 saati aşan",len(geciken)); c3.metric("Yaklaşan çalışma",sum(1 for a in gelistirmeler.takvim_uyarilari() if a["type"]=="upcoming"))
    if geciken:
        st.warning("İlk inceleme süresi 24 saati aşan kayıtlar var. Bu yalnızca takip uyarısıdır; acil müdahale hizmeti değildir.")
        st.dataframe([{"Takip kodu":k["takip_no"],"Öncelik seviyesi":onc.etkin_oncelik(k),"Sorumlu":k.get("sorumlu_kisi") or "—",
                       "Oluşturulma":format_timestamp(k["olusturma_zamani"],ss.get("dil")),"Bekleme (saat)":round(db.gecen_saat(k["olusturma_zamani"]),1),
                       "Demo":"✓" if k.get("demo") else ""} for k in geciken],hide_index=True)
    else:
        st.success("24 saati aşan bekleyen kayıt görünmüyor.")
    altbilgi()


def _gunluk_muhru_gostergesi() -> None:
    b = db.gunluk_butunlugu()
    if b["durum"] == "saglam":
        st.success(f"{_tr('Günlük bütünlüğü: sağlam.')} {b['muhurlu']} {_tr('kayıt mühürlü')}" + (f", {b['eski']} {_tr('eski kayıt mühürsüz')}." if b["eski"] else "."))
    elif b["durum"] == "bos":
        st.info(_tr("Günlükte henüz kayıt yok."))
    elif b["durum"] == "anahtar_degisti":
        st.warning(_tr(b["ayrinti"]))
    else:
        st.error(f"{_tr('Günlük bütünlüğü BOZULMUŞ: ')}{_tr(b['ayrinti'])}" + (f" ({_tr('ilk sorunlu satır no')}: {b['bozuk_id']})" if b["bozuk_id"] else ""))
    st.caption(_tr("Mühür, değişikliği engellemez; sonradan yapılan bir değişikliğin fark edilmesini sağlar. Mühürden önceki eski kayıtlar korunmaz."))


def sayfa_yonetim_gunlugu() -> None:
    yonetici_gerekli("Yönetim günlüğü")
    st.title("Gelişmiş yönetim işlem günlüğü")
    st.caption("Yönetici girişleri, kayıt değişiklikleri, dışa aktarımlar ve sistem işlemleri. Günlük kayıtları otomatik temizlenmez.")
    _gunluk_muhru_gostergesi()
    arama=st.text_input("İşlem veya kullanıcı ara",key="gunluk_ara")
    satirlar=db.denetim_getir(limit=5000)
    if arama:
        satirlar=[r for r in satirlar if arama.casefold() in " ".join(str(v) for v in r.values()).casefold()]
    st.metric("Gösterilen işlem",len(satirlar))
    if satirlar:
        st.dataframe([{"Zaman":format_timestamp(r["zaman"],ss.get("dil")),"Kullanıcı":r["aktor"],"İşlem":_tr(r["islem"]),"Ayrıntı":r["ayrinti"]} for r in satirlar],hide_index=True,width="stretch")
    else: st.info("Aramayla eşleşen işlem bulunamadı.")
    altbilgi()


_MASKE_TURLERI = {"telefon": "phone number", "e-posta": "e-mail address", "kart no": "card number",
                  "T.C. kimlik no": "national ID number", "IBAN": "IBAN"}


def _maske_adi(tur: str) -> str:
    """Maskelenen bilgi türünün adı (Türkçe dışında İngilizce; diğer dillerde İngilizce yedek)."""
    return tur if ss.get("dil", "Türkçe") == "Türkçe" else _MASKE_TURLERI.get(tur, tur)


def _kurucu_islem(islem: str, ayrinti: str = "") -> None:
    db.denetim_ekle(ss.yonetici_adi, "Kurucu: " + islem, ayrinti)


def _aktif_oturumlar_karti() -> None:
    """Açık yönetici/kurucu oturumları; Kurucu tek tek kapatabilir. Kendi oturumunu buradan kapatamaz."""
    with st.container(border=True):
        st.markdown("**" + _tr("Aktif oturumlar") + "**")
        st.caption(_tr("Son 30 dakikada etkinlik gösteren yönetici ve kurucu oturumları. Bir oturumu kapatınca o kişi bir sonraki işleminde çıkış yapılır."))
        liste = db.aktif_oturumlar(OTURUM_ZAMAN_ASIMI_SN)
        if not liste:
            st.info(_tr("Şu an kayıtlı aktif oturum yok."))
            return
        for o in liste:
            benim = o["id"] == ss.get("oturum_id", "")
            c1, c2, c3, c4 = st.columns([2.2, 2.4, 2.4, 1.4])
            c1.write(f"**{guvenlik.ROL_ETIKETLERI.get(o['rol'], o['rol'])}** · {o['kullanici']}" + (f" ({_tr('bu oturum')})" if benim else ""))
            c2.caption(f"{_tr('Giriş')}: {format_timestamp(o['baslangic'], ss.get('dil'))}")
            c3.caption(f"{_tr('Son etkinlik')}: {format_timestamp(o['son_etkinlik'], ss.get('dil'))}")
            if not benim and c4.button(_tr("Kapat"), key=f"oturum_kapat_{o['id']}"):
                db.oturum_kapat(o["id"], ss.yonetici_adi)
                _kurucu_islem("Oturum kapatıldı", f"{o['rol']}: {o['kullanici']}")
                ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Oturum kapatıldı."; st.rerun()


def _eposta_uyarisi_karti() -> None:
    """v3.30: acil bildirim e-postasının durumu ve deneme düğmesi. Adres ve şifre gösterilmez."""
    d = eposta_uyari.durum_ozeti()
    with st.container(border=True):
        st.markdown("**" + _tr("Acil bildirimde e-posta uyarısı") + "**")
        if d["hatali_satir"]:
            st.error(f"{_tr('E-posta uyarısı kapalı: Secrets içindeki [eposta] bölümünde şu satır eksik veya hatalı:')} `{d['hatali_satir']}`")
            return
        if not d["etkin"]:
            st.write(_tr("Şu an: ") + _tr("KAPALI"))
            st.caption("Açmak için Streamlit Secrets'a [eposta] bölümü eklenir. Bildirimler e-posta olmadan da kaydedilir.")
            return
        st.write(f"{_tr('Şu an: ')}{_tr('AÇIK')} · {_tr('alıcı sayısı:')} {d['alici_sayisi']}")
        st.caption("Acil bildirim gelince yalnızca \"siteye girip bakın\" uyarısı gider; bildirimin içeriği yazılmaz. Aynı bildirim için bir kez gider; yeni acil bildirimlerin uyarıları en az 3 dakika arayla gönderilir.")
        st.caption("Karantinaya düşen ama acil destek veya devam ediyor işaretli bildirimler için başlığında \"Spam şüphesi\" yazan toplu bir e-posta gider; saatte en çok bir kez.")
        # Düğme önce çalışır ki aşağıdaki durum satırları denemenin sonucunu göstersin.
        denendi = st.button("Deneme e-postası gönder", key="kp_eposta_dene")
        if denendi:
            with st.spinner(_tr("Gönderiliyor…")):
                ok, mesaj = eposta_uyari.dene()
            _kurucu_islem("Deneme e-postası gönderildi" if ok else "Deneme e-postası gönderilemedi")
            (st.success if ok else st.error)(mesaj)
            d = eposta_uyari.durum_ozeti()
        st.write(f"{_tr('Son gönderilen e-posta:')} {format_timestamp(d['son_basari'], ss.get('dil', 'Türkçe'))}" if d["son_basari"]
                 else _tr("Site son açıldığından beri e-posta gönderilmedi."))
        if d["bekleyen"]:
            st.caption("Sırada bekleyen bir uyarı var; birkaç dakika içinde gönderilecek.")
        if d["son_hata"] and not denendi:
            st.error(f"{_tr('Son gönderim başarısız:')} {_tr(d['son_hata'])} ({format_timestamp(d['son_hata_zamani'], ss.get('dil', 'Türkçe'))})")


@st.fragment(run_every=3)
def _test_ilerlemesi() -> None:
    """Çalışan partinin ilerlemesi. Kendi kendine yenilenmesi oturum süresini uzatmaz; parti bitince sayfa bir kez yenilenir."""
    if not ss.get("yonetici_giris") or ss.get("yonetici_rol") != "kurucu" or time.time() - ss.son_etkinlik > OTURUM_ZAMAN_ASIMI_SN:
        return
    i = test_modu.ilerleme()
    if not i["calisiyor"]:
        st.rerun()
    st.progress(i["biten"] / max(1, i["toplam"]))
    st.write(f"{_tr('Gönderilen metin:')} {i['biten']}/{i['toplam']}")
    if st.button("Testi durdur", key="tm_durdur"):
        test_modu.durdur()
        _kurucu_islem("Test partisi durduruldu", f"TEST · tur {i['tur']}")


def _test_modu_karti() -> None:
    """v3.32: uydurma metinlerle analiz denemesi. Kapalıyken yalnız açma düğmesi görünür; gerçek kayıtlara dokunmaz."""
    with st.container(border=True):
        st.markdown("**" + _tr("Test modu") + "**")
        acik = test_modu.acik_mi()
        st.write(_tr("Şu an: ") + (_tr("AÇIK") if acik else _tr("KAPALI")))
        st.caption("60 uydurma metni 10'ar 10'ar gerçek analizden geçirir. Sonuçlar \"TEST\" işaretiyle ayrı durur; bildirim listelerine, istatistiklere, raporlara ve e-posta uyarısına karışmaz.")
        if not acik:
            if st.button("Test modunu aç", key="tm_ac"):
                test_modu.ac(); _kurucu_islem("Test modu açıldı")
                ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Test modu açıldı."; st.rerun()
            return
        if st.button("Test modunu kapat", key="tm_kapat"):
            test_modu.kapat(); _kurucu_islem("Test modu kapatıldı")
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Test modu kapatıldı."; st.rerun()
        st.warning("Anketten önceki akşam ve anket günü test göndermeyin. Yapay zekânın günlük ücretsiz hakkı gerçek bildirimlerle ortaktır.")
        test_modu.hazirla()      # test tabloları olmayan bir yedek geri yüklenmiş olabilir
        arsivli = st.checkbox("Arşivlenen testleri de göster", key="tm_arsiv_goster")
        liste = test_modu.turlar(arsivli)
        calisiyor = test_modu.calisiyor_mu()
        c1, c2 = st.columns(2)
        set_no = c1.selectbox("Metin seti", list(test_modu.SETLER), key="tm_set", format_func=lambda n: f"Set {n}" + (f" · {_tr('rapor için')}" if n in test_modu.GORULMEMIS else ""))
        c2.write("")
        if c2.button("Yeni test turu oluştur", key="tm_yeni", disabled=calisiyor):
            no = test_modu.tur_olustur(set_no, ss.yonetici_adi)
            _kurucu_islem("Test turu oluşturuldu", f"TEST · tur {no} · set {set_no}")
            ss.pop("tm_tur", None); st.rerun()
        if not liste:
            st.info("Henüz test turu yok. Önce bir tur oluşturun, sonra ilk 10 metni gönderin.")
            return
        turlar = {t["id"]: t for t in liste}
        if ss.get("tm_tur") not in turlar:
            ss.pop("tm_tur", None)
        tur = turlar[st.selectbox("Test turu", list(turlar), key="tm_tur", format_func=lambda n: test_modu.tur_etiketi(turlar[n]))]
        if calisiyor:
            _test_ilerlemesi()
        else:
            _test_parti_dugmesi(tur)
        _test_sonuclari(tur)


def _test_parti_dugmesi(tur: dict) -> None:
    son = test_modu.ilerleme()
    if son["neden"] and son["tur"] == tur["id"]:
        if son["ayrinti"]:
            st.warning(f"{_tr(son['neden'])}\n\n{_tr('Hata türü:')} **{_tr(son['ayrinti'])}**" + (f" ({son['kod']})" if son["kod"] else ""))
        else:
            (st.success if son["neden"] == test_modu.D_BITTI else st.warning)(son["neden"])
    if tur["arsiv"]:
        return
    yz = db.yapay_zeka_izinli() and llm_analiz.etkin_mi()
    if not yz:
        st.warning("Yapay zekâ kapalı veya anahtarı yok; bu parti yalnız sitenin kendi kurallarıyla denenir.")
    try:
        parti = test_modu.siradaki(tur, yz)
    except (OSError, KeyError, ValueError):
        st.error("Uydurma metin dosyası bulunamadı veya bozuk; test gönderilemez.")
        return
    if not parti:
        st.success(test_modu.E_TAMAM)
        return
    if tur["denenen"] >= 60:
        st.info("Tüm metinler denendi. Yapay zekânın yanıt vermediği metinler yeniden gönderilebilir.")
    st.caption(f"{_tr('Sıradaki metinler:')} {', '.join(str(m['no']) for m in parti)} · {_tr('Denenen metin:')} {tur['denenen']}/60 · {_tr('Bu 24 saatte teste kalan yapay zekâ hakkı:')} {test_modu.yz_hakki()}")
    st.caption("Metinler 15 saniye arayla gönderilir; 10 metin yaklaşık 3 dakika sürer. Partiler arasında en az bir dakika beklenir.")
    if st.button("Sıradaki metinleri gönder", type="primary", key="tm_gonder"):
        try:
            test_modu.baslat(tur["id"], ss.yonetici_adi)
        except test_modu.TestHatasi as e:
            st.warning(str(e))
        else:
            st.rerun()


def _test_sonuclari(tur: dict) -> None:
    satirlar = test_modu.sonuclar(tur["id"])
    if satirlar:
        o = test_modu.ozet(satirlar)
        m = st.columns(4)
        m[0].metric("Ciddi metinden yakalanan", f"{o['yakalanan']}/{o['adet']['A']}")
        m[1].metric("Zararsızda yanlış alarm", f"{o['yanlis_alarm']}/{o['adet']['B']}")
        m[2].metric("Hafif zorbalıkta doğru öncelik", f"{o['c_dogru']}/{o['adet']['C']}")
        m[3].metric("Yapay zekâ kullanılan", f"{o['yz_kullanilan']}/{o['denenen']}")
        st.caption(f"{_tr('Yalnız sitenin kuralları olsaydı:')} {_tr('yakalanan')} {o['kural_yakalanan']}/{o['adet']['A']} · {_tr('yanlış alarm')} {o['kural_yanlis_alarm']}/{o['adet']['B']}")
        st.caption(f"{_tr('Yalnız yapay zekânın puanına bakılsaydı:')} {_tr('yakalanan')} {o['yz_yakalanan']}/{o['yz_adet']['A']} · {_tr('yanlış alarm')} {o['yz_yanlis_alarm']}/{o['yz_adet']['B']}")
        st.dataframe([{
            _tr("Metin no"): s["metin_no"], _tr("Grup"): _tr(test_modu.GRUPLAR[s["grup"]]),
            _tr("Beklenen öncelik"): _tr(s["beklenen"]), _tr("Bulunan öncelik"): _tr(s["bulunan"]), _tr("Puan"): s["puan"],
            _tr("Yalnız kurallar"): s["kural_puani"], _tr("Yalnız yapay zekâ"): s["yz_puani"],
            _tr("Acil listesine girer mi"): _tr("Karantina") if s["karantina"] else _tr("Evet") if test_modu.one_cikti(s) else _tr("Hayır"),
            _tr("Yapay zekâ"): s["yz_kaynagi"] or f"— {_tr(s['yz_hatasi'])}", _tr("Sapma"): _tr(s["sapma"])}
            for s in satirlar], hide_index=True, width="stretch")
        st.caption("Öncelik rengini sitenin kuralları belirler. Yapay zekâ puanı ve karantinayı değiştirir; son puan 7 veya üzerindeyse renk en az Turuncu olur. Hafif zorbalık metinlerinde formda \"sık sık\" ve \"devam ediyor\" seçilmiş sayılır.")
        st.caption("Sitenin sözlüğü bu setteki metinlere bakılarak hazırlanmadı; rapora yazılacak ölçüm bu settir." if test_modu.gorulmemis_olcum(tur["set_no"], satirlar) else
                   "Sitenin sözlüğü bu metinlere bakılarak genişletildi. Bu yüzden sonuç, rapora sitenin genel başarı oranı olarak yazılamaz.")
        st.download_button("Test sonuçlarını indir (CSV)", data=test_modu.csv_uret(tur, satirlar), mime="text/csv", key="tm_csv",
                           file_name=f"TEST_sonuclari_tur{tur['id']}_set{tur['set_no']}.csv",
                           on_click=_kurucu_islem, args=("Test sonuçları indirildi", f"TEST · tur {tur['id']}"))
    if test_modu.calisiyor_mu():
        return
    if st.button("Arşivden çıkar" if tur["arsiv"] else "Bu testi arşivle (silinmez)", key="tm_arsivle"):
        test_modu.arsivle(tur["id"], not tur["arsiv"])
        _kurucu_islem("Test turu arşivden çıkarıldı" if tur["arsiv"] else "Test turu arşivlendi", f"TEST · tur {tur['id']}")
        ss.pop("tm_tur", None); st.rerun()


def sayfa_kurucu_paneli() -> None:
    yonetici_gerekli("Kurucu kontrol paneli")
    st.title("Kurucu kontrol paneli")
    st.caption("Sistem durumu ve acil durum anahtarları. Hiçbir anahtar veri silmez; hepsi geri alınabilir ve yönetim günlüğüne yazılır.")
    if ss.pop("_kurucu_not", None):
        st.success(ss.pop("_kurucu_metin", "İşlem tamamlandı."))
    _kirmizi = sum(1 for _h in _tum_yonetim_hesaplari()
                   for u in yonetici_izleme.tara(_h["ad"]) if u["seviye"] == "kirmizi")
    if _kirmizi:
        st.error(f"🔴 {_tr('Öğretmen/yönetici hesaplarında')} {_kirmizi} {_tr('kırmızı uyarı var. Öğretmen hesapları sayfasına bakın.')}")
    _yogun = db.yogunluk_uyarisi()
    if _yogun:
        st.error(f"🔴 {_tr('Olağan dışı bildirim yoğunluğu görüldü:')} {_yogun}. "
                 + _tr("Sahte bildirim gönderiliyor olabilir. Gerekirse Güvenlik merkezinden bildirim alımını durdurun."))
    ozet = db.istatistik_ozeti()
    ai = llm_analiz.durum_ozeti()
    yedek_gun = kurucu_araclari.gun_farki(db.son_denetim_zamani("Veritabanı yedeği alındı"), db.simdi())
    if yedek_gun is None or yedek_gun > 7:
        st.error("Veritabanı yedeği yok." if yedek_gun is None else
                 f"{_tr('Son yedek')} {int(yedek_gun)} {_tr('gün önce alındı. Yedek almanız önerilir.')}")
    else:
        st.success(f"{_tr('Son yedek')} {int(yedek_gun)} {_tr('gün önce alındı.')}")
    st.button("Şifreli yedek al", key="kp_yedek_al", type="primary" if (yedek_gun is None or yedek_gun > 7) else "secondary",
              on_click=sayfaya_git, args=("Yedekleme ve geri yükleme",))
    uy = uzak_yedek.durum_ozeti()
    with st.container(border=True):
        st.markdown("**" + _tr("Kalıcı (uzak) yedek") + "**")
        if not uy["etkin"]:
            st.warning("Tanımlı değil. Site yeniden başlarsa kayıtlar silinebilir; bu yüzden düzenli olarak yedek indirin.")
        else:
            st.write(f"{_tr('Depo:')} `{uy['depo']}` · " + (f"{_tr('son başarılı yedek:')} {uy['son_basari']}" if uy["son_basari"] else _tr("bu çalışmada henüz yedek yazılmadı")))
            if not uy["dogrulandi"]:
                st.warning(_tr("Açılışta yedek deposuna erişilemedi veya henüz doğrulanamadı. İyi yedeğin üzerine yazmamak için erişim doğrulanana kadar yedek yazılmaz. Bir sonraki değişiklikte erişim otomatik yeniden denenir."))
            if uy["bekleyen"]:
                st.caption("Değişiklik var; yedek birkaç dakika içinde yazılacak.")
            if uy["son_hata"]:
                st.error(f"{_tr('Son hata:')} {guvenlik.duz_metin(uy['son_hata'])}")
            if uzak_yedek._durum.get("acilis"):
                st.info(uzak_yedek._durum["acilis"])
            u1, u2 = st.columns(2)
            if u1.button("Şimdi uzak yedekle", key="kp_uzak_yedekle"):
                ok, mesaj = uzak_yedek.simdi_yedekle()
                _kurucu_islem("Uzak yedek alındı" if ok else "Uzak yedek başarısız", mesaj[:100])
                (st.success if ok else st.error)(mesaj)
            if u2.button("Bağlantıyı ve şifre çözmeyi dene", key="kp_uzak_dene"):
                ok, mesaj = uzak_yedek.dene()
                (st.success if ok else st.error)(mesaj)
    _eposta_uyarisi_karti()
    st.subheader("Sistem durumu")
    m = st.columns(4)
    m[0].metric("Toplam bildirim", ozet.get("toplam", 0))
    m[1].metric("Açık yüksek riskli", ozet.get("yuksek_risk_acik", 0))
    m[2].metric("Karantinada", ozet.get("filtrelenen", 0))
    m[3].metric("Yapay zekâ analizli", ozet.get("ai_analizli", 0))
    m2 = st.columns(4)
    m2[0].metric("Veritabanı boyutu", f"{db.veritabani_boyutu() / 1048576:.2f} MB")
    m2[1].metric("Şema sürümü", db.SEMA_SURUMU)
    m2[2].metric("Uygulama sürümü", APP_SURUMU)
    m2[3].metric("Çalışma modu", "DEMO" if DEMO_MODU else _tr("CANLI"))
    if llm_analiz.ZORLA_KAPALI:
        st.warning("Yapay zekâ kapalı; Kurucu açana kadar yalnızca yerel kurallar çalışır.")
    elif ai["etkin"]:
        st.info(f"{_tr('Yapay zekâ açık:')} {ai['saglayici']} · {ai['model'] or '-'}"
                + (" · " + _tr("devre kesici açık (geçici hata)") if ai["devre_kesici"] else ""))
    else:
        st.info("Yapay zekâ anahtarı tanımlı değil; yerel kurallar çalışıyor.")
    if ai.get("son_hata"):
        st.caption(f"{_tr('Son yapay zekâ hatası:')} {guvenlik.duz_metin(ai['son_hata'])}")

    st.subheader("Sistem sağlığı (son 14 gün)")
    saglik = db.ai_saglik(14)
    if any(x["bildirim"] or x["ai_hata"] for x in saglik):
        st.caption("Günlük bildirim sayısı")
        st.bar_chart({x["gun"][5:]: x["bildirim"] for x in saglik}, height=180)
        st.caption("Yapay zekâ: başarılı analiz ve hata sayısı")
        st.bar_chart({_tr("Başarılı analiz"): {x["gun"][5:]: x["ai_basarili"] for x in saglik},
                      _tr("Hata"): {x["gun"][5:]: x["ai_hata"] for x in saglik}}, height=180)
        toplam_ai = sum(x["ai_basarili"] + x["ai_hata"] for x in saglik)
        if toplam_ai:
            st.caption(f"{_tr('Yapay zekâ başarı oranı:')} %{100 * sum(x['ai_basarili'] for x in saglik) / toplam_ai:.0f}")
    else:
        st.info("Son 14 günde bildirim yok; grafikler bildirim geldikçe dolacak.")

    st.divider()
    st.subheader("Raporlar")
    st.caption("Okul yönetimi ve TÜBİTAK raporu için modern, çok sayfalı rapor. Yalnızca toplu sayılar içerir; kişisel bilgi ve takip kodu yoktur.")
    _rd = st.radio("Rapor dili", ["Türkçe", "English"], horizontal=True, key="kp_modern_dil",
                   index=1 if ss.get("dil") == "English" else 0)
    if st.button("Modern raporu oluştur", type="primary", key="kp_modern_uret"):
        try:
            with st.spinner(_tr("Rapor hazırlanıyor…")):
                ss["modern_rapor"] = {"dil": _rd, "veri": rapor_modern.modern_rapor(_rd),
                                      "ad": f"guvenli_okul_{'report' if _rd == 'English' else 'rapor'}_{datetime.now(db.TZ):%Y%m%d_%H%M}.pdf"}
            _kurucu_islem("Modern rapor oluşturuldu", _rd)
        except Exception as exc:
            ss.pop("modern_rapor", None); st.error(f"{_tr('Rapor oluşturulamadı:')} {exc}")
    if ss.get("modern_rapor"):
        st.success(_tr("Rapor hazır. Raporun dili:") + f" {ss['modern_rapor']['dil']}")
        st.download_button("Raporu indir (PDF)", ss["modern_rapor"]["veri"], file_name=ss["modern_rapor"]["ad"],
                           mime="application/pdf", key="kp_modern_indir")

    st.divider()
    st.subheader("Acil durum anahtarları")
    st.caption("Bu anahtarlar anında etki eder ve tek tıkla geri alınır. Her işlem Yönetim günlüğüne yazılır.")

    alim_acik = db.ayar_getir("bildirim_alimi", "acik") != "kapali"
    with st.container(border=True):
        st.markdown("**" + _tr("Yeni bildirim alımı") + "**")
        st.write(_tr("Şu an: ") + (_tr("AÇIK") if alim_acik else _tr("DURDURULDU")))
        st.caption("Durdurulursa öğrenciler yeni bildirim gönderemez; mevcut kayıtlar, takip ve yönetici paneli çalışmaya devam eder. Öğrencilere 112 ve rehberlik servisi hatırlatılır.")
        if alim_acik:
            onay = st.checkbox("Öğrencilerin bildirim gönderemeyeceğini anlıyorum", key="kp_alim_onay")
            if st.button("Bildirim alımını durdur", disabled=not onay, key="kp_alim_dur"):
                db.ayar_yaz("bildirim_alimi", "kapali"); _kurucu_islem("Bildirim alımı durduruldu")
                ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Bildirim alımı durduruldu."; st.rerun()
        elif st.button("Bildirim alımını yeniden aç", type="primary", key="kp_alim_ac"):
            db.ayar_yaz("bildirim_alimi", "acik"); _kurucu_islem("Bildirim alımı yeniden açıldı")
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Bildirim alımı yeniden açıldı."; st.rerun()

    bakim_acik = db.ayar_getir("bakim_modu", "0") == "1"
    with st.container(border=True):
        st.markdown("**" + _tr("Bakım modu") + "**")
        st.write(_tr("Şu an: ") + (_tr("AÇIK") if bakim_acik else _tr("KAPALI")))
        st.caption("Açıkken ziyaretçiler ve yöneticiler modern bir \"Bakımdayız\" ekranı görür (112 ve destek hatları her zaman görünür). Yalnızca Kurucu girişi çalışır. Güncelleme yaparken kullanın; tek tıkla geri alınır.")
        if not bakim_acik:
            _bm = st.text_input("Ekranda görünecek mesaj (isteğe bağlı, en çok 200 karakter)", max_chars=200, key="kp_bakim_mesaj",
                                placeholder=_tr("Örn. 15 dakika içinde döneceğiz."))
            _bd = st.text_input("Tahmini dönüş (isteğe bağlı, örn. 16:30)", max_chars=30, key="kp_bakim_donus")
            _bo = st.checkbox("Siteyi bakım ekranına almak istediğimi anlıyorum", key="kp_bakim_onay")
            if st.button("Bakım modunu aç", disabled=not _bo, key="kp_bakim_ac"):
                db.ayar_yaz("bakim_mesaji", _bm.strip()); db.ayar_yaz("bakim_donus", _bd.strip()); db.ayar_yaz("bakim_modu", "1"); _kurucu_islem("Bakım modu açıldı")
                ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Bakım modu açıldı."; st.rerun()
        elif st.button("Bakım modunu kapat", type="primary", key="kp_bakim_kapat"):
            db.ayar_yaz("bakim_modu", "0"); _kurucu_islem("Bakım modu kapatıldı")
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Bakım modu kapatıldı."; st.rerun()

    ai_kapali = not db.yapay_zeka_izinli()
    with st.container(border=True):
        st.markdown("**" + _tr("Yapay zekâ analizi") + "**")
        st.write(_tr("Şu an: ") + (_tr("KAPALI") if ai_kapali else _tr("Ayara göre")))
        st.caption("Kapatılırsa harici servise hiçbir metin gönderilmez, risk puanı yalnızca yerel kurallarla hesaplanır. Kota, maliyet veya gizlilik endişesinde kullanın.")
        st.caption("Yapay zekâ varsayılan olarak kapalıdır. Açarsanız bildirim metni dışarıdaki bir servise gider; kişi adları gizlenir ama bazıları kaçabilir.")
        if not ai_kapali:
            if st.button("Yapay zekâyı kapat", key="kp_ai_kapat"):
                db.ayar_yaz(db.YAPAY_ZEKA_IZNI, "kapali"); _kurucu_islem("Yapay zekâ kapatıldı")
                ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Yapay zekâ kapatıldı."; st.rerun()
        elif st.button("Yapay zekâyı aç", type="primary", key="kp_ai_ac"):
            db.ayar_yaz(db.YAPAY_ZEKA_IZNI, "acik"); _kurucu_islem("Yapay zekâ açıldı")
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Yapay zekâ açıldı."; st.rerun()

    _test_modu_karti()

    with st.container(border=True):
        st.markdown("**" + _tr("Duyuru") + "**")
        duyuru_acik = db.ayar_getir("duyuru_acik", "0") == "1"
        st.write(_tr("Şu an: ") + (_tr("YAYINDA") if duyuru_acik else _tr("YOK")))
        st.caption("Yayınlanan metin tüm sayfaların üstünde sarı uyarı olarak görünür. Kişisel bilgi yazmayın.")
        metin = st.text_area("Duyuru metni (en çok 300 karakter)", value=db.ayar_getir("duyuru", ""),
                             max_chars=300, key="kp_duyuru_metin")
        d1, d2 = st.columns(2)
        if d1.button("Duyuruyu yayınla", type="primary", disabled=not metin.strip(), key="kp_duyuru_yayin"):
            db.ayar_yaz("duyuru", metin.strip()); db.ayar_yaz("duyuru_acik", "1")
            _kurucu_islem("Duyuru yayınlandı", metin.strip()[:120])
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Duyuru yayınlandı."; st.rerun()
        if d2.button("Duyuruyu kaldır", disabled=not duyuru_acik, key="kp_duyuru_kaldir"):
            db.ayar_yaz("duyuru_acik", "0"); _kurucu_islem("Duyuru kaldırıldı")
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Duyuru kaldırıldı."; st.rerun()

    _aktif_oturumlar_karti()

    with st.container(border=True):
        st.markdown("**" + _tr("Tüm oturumları kapat") + "**")
        st.caption("Tüm Yönetici oturumlarını anında kapatır (hesap ele geçirildi şüphesinde). Sizin oturumunuz açık kalır; sonra parolaları değiştirmeniz önerilir (Güvenlik merkezi).")
        onay2 = st.checkbox("Tüm yönetici oturumlarının kapanacağını anlıyorum", key="kp_oturum_onay")
        if st.button("Tüm yönetici oturumlarını kapat", disabled=not onay2, key="kp_oturum_kapat"):
            t = time.time()
            db.ayar_yaz("oturum_epoch", repr(t)); ss.giris_zamani = t + 0.01
            db.oturum_hepsini_kapat(ss.yonetici_adi, haric=ss.get("oturum_id", ""))
            _kurucu_islem("Tüm yönetici oturumları kapatıldı")
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = "Tüm yönetici oturumları kapatıldı."; st.rerun()

    altbilgi()


def _tum_yonetim_hesaplari() -> list[dict]:
    """Ana Yönetici + Secrets'taki öğretmen hesapları (Kurucu hariç)."""
    liste = []
    ana = _ana_yonetici_adi()
    if ana:
        liste.append({"ad": ana, "tur": "Ana yönetici"})
    liste.extend({"ad": h["username"], "tur": "Öğretmen"} for h in OGRETMEN_HESAPLARI.values())
    return liste


def sayfa_ogretmen_hesaplari() -> None:
    """Kurucu: öğretmen/yönetici hesaplarının faaliyet denetimi, yapay zekâ taraması, askıya alma, parola özeti aracı."""
    yonetici_gerekli("Öğretmen hesapları")
    st.title("Öğretmen hesapları")
    st.caption("Her öğretmen kendi kullanıcı adıyla girer; faaliyetleri ayrı izlenir, gerekirse yalnızca o hesap askıya alınır. "
               "Kimse otomatik engellenmez: yapay zekâ ve kurallar yalnızca uyarı üretir, karar Kurucu'nundur.")
    if ss.pop("_kurucu_not", None):
        st.success(ss.pop("_kurucu_metin", "İşlem tamamlandı."))
    for h in OGRETMEN_HATALARI:
        st.warning(h)
    hesaplar = _tum_yonetim_hesaplari()
    if not hesaplar:
        st.info(_tr("Tanımlı yönetici veya öğretmen hesabı yok."))
        return
    ai = ss.setdefault("izleme_ai", {})
    satirlar, uyari_say = [], {}
    for h in hesaplar:
        uy = yonetici_izleme.tara(h["ad"]) + ai.get(h["ad"], [])
        uyari_say[h["ad"]] = uy
        oz = yonetici_izleme.hesap_ozeti(h["ad"])
        satirlar.append({"Hesap": h["ad"], "Tür": _tr(h["tur"]),
                         "Durum": _tr("Askıda") if _hesap_askida(h["ad"]) else _tr("Aktif"),
                         "Son giriş": oz["son_giris"] or "-", "İşlem (24 saat)": oz["islem_24s"],
                         "Uyarı": len(uy)})
    kirmizi = sum(1 for uy in uyari_say.values() for u in uy if u["seviye"] == "kirmizi")
    if kirmizi:
        st.error(f"🔴 {kirmizi} {_tr('kırmızı uyarı var. Aşağıdan hesabı seçip ayrıntıya bakın.')}")
    else:
        st.success(_tr("Hiçbir hesapta kırmızı uyarı yok."))
    st.dataframe(satirlar, hide_index=True, width="stretch")

    c1, c2 = st.columns(2)
    if c1.button(_tr("Tüm hesapların notlarını yapay zekâ ile tara"), key="oh_ai_hepsi"):
        taranan, sorun = 0, ""
        for h in hesaplar[:30]:
            ok, uy, bilgi = yonetici_izleme.yapay_zeka_not_taramasi(h["ad"])
            if not ok:
                sorun = bilgi
                break
            ai[h["ad"]] = uy
            taranan += 1
        _kurucu_islem("Öğretmen notları yapay zekâ ile tarandı", f"{taranan} hesap" + (f" · {sorun}" if sorun else ""))
        ss["_kurucu_not"] = True
        ss["_kurucu_metin"] = f"{taranan} {_tr('hesap tarandı.')}" + (f" {sorun}" if sorun else "")
        st.rerun()
    c2.caption(_tr("Taramaya yalnızca öğretmenin yazdığı notlar (kişisel bilgi maskelenmiş) gönderilir; öğrenci bildirim metinleri gönderilmez."))

    st.subheader("Hesap ayrıntısı")
    secili = st.selectbox(_tr("Hesap"), [h["ad"] for h in hesaplar], key="oh_hesap")
    askida = _hesap_askida(secili)
    if askida:
        st.error(_tr("Bu hesap ŞU AN ASKIDA: giriş yapamaz, açık oturumu düşer."))
    uy = uyari_say[secili]
    if uy:
        for u in uy:
            st.write(("🔴 " if u["seviye"] == "kirmizi" else "🟡 ") + f"**{_tr(u['baslik'])}**: {guvenlik.duz_metin(_tr(u['ayrinti']))}")
    else:
        st.success(_tr("Bu hesapta şu an olağandışı bir faaliyet görünmüyor."))
    if st.button(_tr("Bu hesabın notlarını yapay zekâ ile tara"), key="oh_ai_tek"):
        ok, yeni, bilgi = yonetici_izleme.yapay_zeka_not_taramasi(secili)
        if ok:
            ai[secili] = yeni
        _kurucu_islem("Öğretmen notları yapay zekâ ile tarandı", f"{secili} · {bilgi}"[:120])
        ss["_kurucu_not"] = True; ss["_kurucu_metin"] = bilgi if ok else bilgi; st.rerun()
    if not askida:
        onay = st.checkbox(_tr("Bu hesabı askıya almak istediğimi anlıyorum"), key="oh_askiya_onay")
        if st.button(_tr("Hesabı askıya al (kick)"), disabled=not onay, key="oh_askiya_al"):
            _hesap_askisi_yaz(secili, True); _kurucu_islem("Hesap askıya alındı", secili)
            ss["_kurucu_not"] = True; ss["_kurucu_metin"] = f"{secili}: " + _tr("hesap askıya alındı."); st.rerun()
    elif st.button(_tr("Askıyı kaldır"), type="primary", key="oh_askiyi_kaldir"):
        _hesap_askisi_yaz(secili, False); _kurucu_islem("Hesap askısı kaldırıldı", secili)
        ss["_kurucu_not"] = True; ss["_kurucu_metin"] = f"{secili}: " + _tr("askı kaldırıldı."); st.rerun()

    st.divider()
    st.subheader("Yeni öğretmen hesabı / parola özeti")
    st.caption("Parolalar Streamlit Secrets'ta yalnızca özet (hash) olarak tutulur. Buradan bir parola üretin veya kendi parolanızı yazın; "
               "çıkan 2 satırı Secrets'a ekleyip uygulamayı yeniden başlatın. Üretilen parola yalnızca bu ekranda bir kez görünür, "
               "kaydedilmez; öğretmene güvenli şekilde iletin.")
    st.caption(f"{_tr('Tanımlı öğretmen hesabı')}: {len(OGRETMEN_HESAPLARI)} / {guvenlik.MAKS_OGRETMEN}")
    if len(OGRETMEN_HESAPLARI) >= guvenlik.MAKS_OGRETMEN:
        st.warning(_tr("Öğretmen hesabı sınırına ulaşıldı. Yeni hesap eklemek için önce Secrets'tan bir hesabı silin; "
                       "fazladan eklenen hesaplar açılmaz."))
    with st.form("oh_parola_formu"):
        p_ad = st.text_input(_tr("Kullanıcı adı"), value=f"ogretmen{len(OGRETMEN_HESAPLARI) + 1}", key="oh_p_ad", max_chars=64)
        p_parola = st.text_input(_tr("Parola (boş bırakırsanız güçlü bir parola üretilir)"), type="password", key="oh_p_parola")
        gonder = st.form_submit_button(_tr("Secrets satırlarını üret"))
    if gonder:
        ad = p_ad.strip().lower()
        if not guvenlik._OGRETMEN_AD.match(ad):
            st.error(_tr("Kullanıcı adı 3-64 karakter olmalı: küçük harf, rakam, nokta, tire veya alt çizgi."))
        elif p_parola and len(p_parola) < 10:
            st.error(_tr("Parola en az 10 karakter olmalıdır."))
        else:
            parola = p_parola or secrets.token_urlsafe(10)
            with st.spinner(_tr("Özet hesaplanıyor…")):
                ozet = guvenlik.parola_hashle(parola)
            ss["_oh_cikti"] = {"ad": ad, "parola": "" if p_parola else parola,
                               "toml": f'[hesaplar.ogretmenler.{ad}]\npassword_hash = "{ozet}"'}
            _kurucu_islem("Öğretmen parola özeti üretildi", ad)
    if ss.get("_oh_cikti"):
        o = ss["_oh_cikti"]
        if o["parola"]:
            st.warning(f"{_tr('Üretilen parola (şimdi kopyalayın, bir daha gösterilmez):')} `{o['parola']}`")
        st.code(o["toml"], language="toml")
        if st.button(_tr("Ekranı temizle"), key="oh_temizle"):
            ss.pop("_oh_cikti", None); st.rerun()
    altbilgi()


def _hesap_2fa(rol: str):
    if rol not in ROL_HESAPLARI:
        return None          # ortak Yönetici hesabı tanımlı değil: kontrol listesinde satır çıkmaz
    h = ROL_HESAPLARI.get(rol, {})
    return "hata" if h.get("totp_hatasi") else bool(h.get("totp_secret"))


def _iki_adimli_dogrulama_bolumu() -> None:
    """Kurucu, Yönetici ve öğretmen girişleri için TOTP kurulumu. Anahtar yalnızca bu oturumda gösterilir; günlüğe/veritabanına yazılmaz."""
    st.subheader("İki adımlı doğrulama")
    _roller = ["Kurucu", "Yönetici"] if "yonetici" in ROL_HESAPLARI else ["Kurucu"]
    _ogretmenler = {h["username"]: h for h in OGRETMEN_HESAPLARI.values()}
    secim = st.radio(_tr("Hesap"), _roller + list(_ogretmenler), horizontal=True, key="totp_rol")
    ogretmen = _ogretmenler.get(secim)
    rol = "kurucu" if secim == "Kurucu" else "yonetici"
    # Kurucu için eski anahtar adları korunur
    son = f"_ogretmen_{secim.casefold()}" if ogretmen else ("" if rol == "kurucu" else "_yonetici")
    k_anahtar, k_dogrulandi = f"_totp_kurulum{son}", f"_totp_dogrulandi{son}"
    hesap = ogretmen or ROL_HESAPLARI.get(rol, {})
    etiket = secim if ogretmen else guvenlik.ROL_ETIKETLERI[rol]
    bolum = f"hesaplar.{rol}"
    if ogretmen:
        b = ogretmen["bolum"]
        bolum = "hesaplar.ogretmenler." + (b if re.fullmatch(r"[A-Za-z0-9_-]+", b) else json.dumps(b, ensure_ascii=False))
    kayitli = hesap.get("totp_secret", "")
    if hesap.get("totp_hatasi"):
        st.error(_tr(hesap["totp_hatasi"]) + " " + _tr("Bu hesabın girişi şu an kapalı."))
        return
    if kayitli:
        st.success(_tr("Açık. Girişte parolaya ek olarak telefondaki 6 haneli kod istenir."))
        st.caption(_tr("Telefon değişirse veya kaybolursa: Streamlit Secrets'taki totp_secret satırını silip uygulamayı yeniden başlatın, sonra kurulumu yeniden yapın."))
        with st.form(f"totp_deneme_formu{son}"):
            deneme = st.text_input("Kodu dene (giriş yapmaz)", max_chars=7, key=f"totp_deneme_alani{son}")
            git = st.form_submit_button(_tr("Kodu kontrol et"))
        if git:
            if guvenlik.totp_dogrula(kayitli, deneme) is not None:
                st.success(_tr("Kod doğru. Telefonun doğru çalışıyor."))
            else:
                st.error(_tr("Kod yanlış veya süresi dolmuş. Telefonun saatinin otomatik olduğundan emin olun."))
        return
    st.caption(_tr("İsteğe bağlı ama önerilir: parola sızsa bile telefondaki kod olmadan giriş yapılamaz. Kurulum 2 dakika sürer.")
               + ("" if rol == "kurucu" else " " + _tr("Telefon, öğretmenin kendi telefonudur; kurulumu onunla birlikte yapın.") if ogretmen
                  else " " + _tr("Yönetici hesabı için telefon, rehber öğretmenin telefonudur; kurulumu onunla birlikte yapın.")))
    anahtar = ss.get(k_anahtar)
    if not anahtar:
        if st.button(_tr("Kurulumu başlat"), key=f"totp_baslat{son}"):
            ss[k_anahtar] = guvenlik.totp_anahtar_uret()
            ss[k_dogrulandi] = False
            st.rerun()
        return
    st.markdown(_tr("**1.** Telefona Google Authenticator veya Microsoft Authenticator uygulamasını kur. **2.** Uygulamada “+” → “QR kodu tara” ile aşağıdaki kodu okut."))
    try:
        import io
        import qrcode
        tamponu = io.BytesIO()
        qrcode.make(guvenlik.totp_uri(anahtar, hesap.get("username", rol))).save(tamponu, format="PNG")
        st.image(tamponu.getvalue(), width=220)
    except Exception:
        st.info(_tr("QR kodu üretilemedi. Uygulamada “Kurulum anahtarı gir” seçip aşağıdaki anahtarı elle yazın."))
    st.caption(_tr("QR okutamazsan anahtarı elle gir:"))
    st.code(anahtar, language=None)
    st.markdown(_tr("**3.** Uygulamanın gösterdiği 6 haneli kodu yazıp doğrula:"))
    with st.form(f"totp_kurulum_formu{son}"):
        kod = st.text_input("Doğrulama kodu (6 hane)", max_chars=7, key=f"totp_kurulum_kodu{son}")
        tamam = st.form_submit_button(_tr("Doğrula"), type="primary")
    if tamam:
        if guvenlik.totp_dogrula(anahtar, kod) is not None:
            ss[k_dogrulandi] = True
            db.denetim_ekle(ss.get("yonetici_adi", "kurucu"), f"İki adımlı doğrulama kurulumu doğrulandı ({etiket}; Secrets'a eklenmeyi bekliyor)")
        else:
            st.error(_tr("Kod yanlış veya süresi dolmuş. Telefonun saatini kontrol edip yeni kodu deneyin."))
    if ss.get(k_dogrulandi):
        st.success(_tr("Doğrulandı. Şimdi bu satırı Streamlit Secrets'ta ilgili hesabın bölümüne ekleyip uygulamayı yeniden başlat:"))
        st.code(f'# [{bolum}] bölümüne ekle\ntotp_secret = "{anahtar}"', language="toml")
        st.warning(_tr("Bu anahtarı sohbete veya GitHub'a yazma; yalnızca Secrets'a koy. Anahtarı kâğıda da yazıp sakla."))
        if st.button(_tr("Kurulumu kapat (anahtarı ekrandan sil)"), key=f"totp_kapat{son}"):
            ss.pop(k_anahtar, None)
            ss.pop(k_dogrulandi, None)
            st.rerun()


def sayfa_guvenlik_merkezi() -> None:
    yonetici_gerekli("Güvenlik merkezi")
    st.title("Güvenlik merkezi")
    st.caption("Güvenlik kontrol listesi, giriş denemeleri ve güvenli parola özeti aracı. Mevcut parolaları göstermez; yalnızca iki adımlı doğrulama kurulumu sırasında yeni anahtar görünür.")
    ai = llm_analiz.durum_ozeti()
    hesap_u = {r: str(h.get("username", "")).casefold() for r, h in ROL_HESAPLARI.items()}
    liste = kurucu_araclari.kontrol_listesi(
        hesap_hatasi=ROL_HESAP_HATASI,
        ayni_kullanici=len(hesap_u) == 2 and len(set(hesap_u.values())) == 1,
        demo_modu=DEMO_MODU, ai_acik=bool(ai["etkin"]), ai_zorla_kapali=llm_analiz.ZORLA_KAPALI,
        son_yedek_gun=kurucu_araclari.gun_farki(db.son_denetim_zamani("Veritabanı yedeği alındı"), db.simdi()),
        basarisiz_24s=db.giris_ozeti(24)["basarisiz"],
        bildirim_alimi_acik=db.ayar_getir("bildirim_alimi", "acik") != "kapali",
        db_boyut_mb=db.veritabani_boyutu() / 1048576,
        uzak_yedek=("yok" if not uzak_yedek.etkin_mi() else "hata" if uzak_yedek.durum_ozeti()["son_hata"] else "ok"),
        kurucu_2fa=_hesap_2fa("kurucu"), yonetici_2fa=_hesap_2fa("yonetici"),
        ogretmen_2fa=(sum(bool(h.get("totp_secret")) for h in OGRETMEN_HESAPLARI.values()), len(OGRETMEN_HESAPLARI)),
        gunluk=db.gunluk_butunlugu()["durum"])
    etiket = {"ok": "Tamam", "oneri": "Öneri", "uyari": "Uyarı", "hata": "Sorun"}
    st.subheader("Güvenlik kontrol listesi")
    st.dataframe([{"Durum": etiket[x["durum"]], "Kontrol": x["baslik"], "Açıklama": x["ayrinti"]} for x in liste],
                 hide_index=True, width="stretch")
    st.subheader("Canlı kullanım için tamamlanması gerekenler")
    st.caption("Bu maddeleri site kendisi denetleyemez; okul yönetimiyle birlikte tamamlanır.")
    for madde in kurucu_araclari.CANLI_KULLANIM_MADDELERI:
        if madde == kurucu_araclari.VERI_SORUMLUSU_MADDESI and ek_sayfalar.veri_sorumlusu_tanimli_mi():
            continue
        st.markdown(f"- {madde}")
    st.subheader("Giriş denemeleri")
    g24 = db.giris_ozeti(24)
    c1, c2 = st.columns(2)
    c1.metric("Başarılı giriş (24 saat)", g24["basarili"])
    c2.metric("Başarısız giriş (24 saat)", g24["basarisiz"])
    deneme = db.giris_denemeleri_getir(30)
    if deneme:
        st.dataframe([{"Zaman": format_timestamp(r["zaman"], ss.get("dil")),
                       "Sonuç": "Başarılı" if r["basarili"] else "Başarısız"} for r in deneme],
                     hide_index=True, width="stretch")
    _iki_adimli_dogrulama_bolumu()
    st.subheader("Güvenli parola özeti aracı")
    st.caption("Yeni bir parola belirlemek için: parolayı yazın, üretilen özeti Streamlit Secrets içindeki ilgili hesabın password_hash alanına yapıştırıp uygulamayı yeniden başlatın. Parola kaydedilmez; yalnızca özeti ekranda görünür.")
    with st.form("parola_ozeti_formu"):
        yeni = st.text_input("Yeni parola", type="password", key="yeni_parola_alani")
        uret = st.form_submit_button("Özet üret")
    if uret:
        eksik = kurucu_araclari.parola_gucu(yeni)
        if eksik:
            st.error(_tr("Parola yeterince güçlü değil:") + " " + "; ".join(_tr(e) for e in eksik) + ".")
        else:
            st.code(guvenlik.parola_hashle(yeni), language="text")
            _kurucu_islem("Parola özeti üretildi")
            st.success("Özet hazır. Sadece Secrets'a yapıştırın, başka yere yazmayın.")
    altbilgi()


def sayfa_pdf_rapor() -> None:
    # PDF proje raporu hem Yönetici hem Kurucu rolüne açıktır;
    # bireysel bildirim açıklamaları ve takip kodları rapora alınmaz.
    yonetici_gerekli("PDF proje raporu")
    st.title("Otomatik proje raporu")
    st.caption("Kişisel bildirim açıklamaları ve takip kodları rapora eklenmez; yalnızca toplu sayılar kullanılır.")
    _varsayilan = 1 if ss.get("dil") == "English" else 0
    pdf_dili = st.radio("Rapor dili", ["Türkçe", "English"], index=_varsayilan, horizontal=True, key="pdf_rapor_dili")
    if st.button("PDF raporunu oluştur", type="primary"):
        try:
            with st.spinner(_tr("PDF hazırlanıyor…")):
                ss.pdf_hazir = {"dil": pdf_dili, "veri": gelistirmeler.pdf_proje_raporu(pdf_dili)}
            db.denetim_ekle(ss.yonetici_adi, "PDF proje raporu oluşturuldu")
        except Exception as exc:
            ss.pop("pdf_hazir", None)
            st.error(f"{_tr('PDF oluşturulamadı:')} {exc}")
    _yazi = gelistirmeler.pdf_yazi_uyarisi(pdf_dili)
    if _yazi:
        st.warning(_tr("PDF yazı tipi uyarısı: Unicode yazı tipi (fonts/ klasörü) bulunamadı. Rapor seçtiğin dilde üretilir ama özel karakterler sadeleştirilir (ç→c, ş→s). Düzeltmek için fonts/ klasörünü GitHub'a yüklediğinden emin ol.") + f" ({_yazi})")
    hazir = ss.get("pdf_hazir")
    if hazir:   # indirme düğmesi oturumda kalır: tıklayınca sayfa yenilense de kaybolmaz
        _ing = hazir["dil"] == "English"
        st.success(_tr("PDF hazır. Raporun dili:") + f" {hazir['dil']}")
        st.download_button("PDF dosyasını indir", hazir["veri"], key="pdf_indir",
                           file_name=("safe_school_project_report.pdf" if _ing else "guvenli_okul_proje_raporu.pdf"),
                           mime="application/pdf")
    st.info("Rapor, bildirim sayısındaki değişimin tek başına zorbalık sıklığını veya önleyici çalışmanın nedensel etkisini kanıtlamadığını açıkça belirtir.")
    altbilgi()


def sayfa_yedekleme() -> None:
    yonetici_gerekli("Yedekleme ve geri yükleme")
    st.title("Yedekleme ve geri yükleme")
    st.caption("Veri kaybına karşı veritabanının tutarlı yedeğini alın. Geri yükleme mevcut veritabanının üzerine yazar.")
    durum=db.veritabani_durumunu_kontrol_et()
    c1,c2,c3=st.columns(3); c1.metric("Bildirim",durum["bildirim"]); c2.metric("Önleyici çalışma",durum["onleyici"]); c3.metric("Veritabanı",f"{durum['boyut']/1024:.1f} KB")
    st.write("Bütünlük kontrolü:",durum["durum"])
    st.divider(); st.subheader("Şifreli yedek")
    st.info("Yedekler yalnızca şifreli indirilir. Parolayı bilen herkes yedekteki bildirimleri açabilir; parolayı yalnızca yetkili kişilerle paylaşın.")
    st.caption(_tr("Yedeği parolayla şifreler; dosya kaybolsa veya biri eline geçirse içindeki bildirimler okunamaz. Parola kaydedilmez, unutulursa yedek açılamaz. Parolayı yedekten ayrı bir yerde (kâğıt, parola yöneticisi) saklayın."))
    with st.form("sifreli_yedek_formu"):
        p1 = st.text_input("Yedek parolası (en az 10 karakter)", type="password", key="sy_parola1")
        p2 = st.text_input("Yedek parolası (tekrar)", type="password", key="sy_parola2")
        olustur = st.form_submit_button(_tr("Şifreli yedek oluştur"))
    if olustur:
        sorun = sifreli_yedek.parola_sorunu(p1) or ("" if p1 == p2 else "Parolalar aynı değil.")
        if sorun:
            ss.pop("sifreli_yedek_hazir", None); st.error(_tr(sorun))
        else:
            try:
                ham = db.veritabani_yedegi_uret()
                ss.sifreli_yedek_hazir = {"veri": sifreli_yedek.sifrele(ham, p1),
                                          "ad": f"guvenli_okul_sifreli_yedek_{datetime.now(db.TZ):%Y%m%d_%H%M}.goyedek"}
                db.denetim_ekle(ss.yonetici_adi, "Veritabanı yedeği alındı", f"şifreli, {len(ham)} bayt")
            except Exception as exc:
                ss.pop("sifreli_yedek_hazir", None); st.error(f"Şifreli yedek alınamadı: {exc}")
    if ss.get("sifreli_yedek_hazir"):
        st.download_button(_tr("Şifreli yedeği indir"), ss.sifreli_yedek_hazir["veri"], file_name=ss.sifreli_yedek_hazir["ad"],
                           mime="application/octet-stream", key="sifreli_yedek_indir")

    st.divider(); st.subheader("Yedekten geri yükle")
    _yukleme_siniri(yedek=True)
    yuklenen=st.file_uploader("Güvenli Okul yedek dosyası (.db veya şifreli .goyedek)",type=["db","sqlite","sqlite3","goyedek"],key="yedek_yukle",**_dosya_siniri(YEDEK_YUKLEME_MB))   # 100 MB veri + şifreleme payı
    geri_parola = st.text_input("Şifreli yedeğin parolası", type="password", key="sy_geri_parola") if (
        yuklenen and sifreli_yedek.sifreli_mi(yuklenen.getvalue())) else ""
    onay=st.checkbox("Mevcut veritabanının seçtiğim yedekle değiştirileceğini anlıyorum",key="yedek_onay")
    if st.button("Yedeği geri yükle",disabled=not (yuklenen and onay)):
        try:
            veri = yuklenen.getvalue()
            if sifreli_yedek.sifreli_mi(veri):
                veri = sifreli_yedek.coz(veri, geri_parola)
            onceki = db.veritabani_yedegini_yukle(veri)
            db.denetim_ekle(ss.yonetici_adi,"Veritabanı yedeği geri yüklendi",
                            yuklenen.name + (f" · önceki kopya: {onceki.name}" if onceki else ""))
            flash("success", _tr("Yedek doğrulandı ve geri yüklendi.") + (
                " " + _tr("Geri yükleme öncesi veritabanının kopyası sunucuda saklandı:") + f" {onceki.name}" if onceki else ""))
            st._guvenli_okul_yedek_bitis = 0
            st.rerun()
        except Exception as exc: st.error(f"Geri yükleme yapılmadı: {exc}")
    st.warning("Geri yükleme sonrasında yedekte bulunmayan yeni kayıtlar görünmez. İşlemden önce mevcut veritabanının da yedeğini indirin.")
    st.caption(_tr("Geri yüklemeden önce mevcut veritabanının tam kopyası otomatik olarak .pre-restore.bak dosyasına alınır. Bulut ortamında bu dosya kalıcı olmayabilir; bu yüzden indirilebilir yedeği de saklayın."))
    st.info(_tr("Veritabanı yedeği bildirim açıklamalarını da içerir. Yedek dosyasını yalnızca yetkili kişilerle ve güvenli ortamda saklayın."))
    altbilgi()


SAYFALAR = {
    "Genel bakış": sayfa_genel_bakis,
    "Yeni bildirim": sayfa_yeni_bildirim,
    "Bildirim sorgula": sayfa_sorgula,
    "Destek rehberi": sayfa_destek,
    "Yönetici girişi": sayfa_yonetici_girisi,
    "Kurucu girişi": sayfa_kurucu_girisi,
    "Bildirim inceleme": sayfa_inceleme,
    "İstatistikler": sayfa_istatistikler,
    "Trend ve ortam": sayfa_trend,
    "Etki Merkezi": sayfa_etki_merkezi,
    "Önleyici çalışma takvimi": sayfa_takvim,
    "Farkındalık ve eğitim": sayfa_farkindalik,
    "Yardım merkezi": sayfa_yardim,
    "Dil ve erişilebilirlik": sayfa_dil_erisim,
    "Yönetici bildirim merkezi": sayfa_bildirim_merkezi,
    "Kurucu kontrol paneli": sayfa_kurucu_paneli,
    "Güvenlik merkezi": sayfa_guvenlik_merkezi,
    "Öğretmen hesapları": sayfa_ogretmen_hesaplari,
    "Yönetim günlüğü": sayfa_yonetim_gunlugu,
    "PDF proje raporu": sayfa_pdf_rapor,
    "Yedekleme ve geri yükleme": sayfa_yedekleme,
    "Gizlilik ve KVKK": sayfa_kvkk,
    "Gizlilik ve güvenlik mimarisi": sayfa_mimari,
    "Araştırma ve test": sayfa_arastirma,
    "Güvenli kullanım": sayfa_guvenli_kullanim,
}

llm_analiz.ZORLA_KAPALI = not db.yapay_zeka_izinli()
oturum_denetle()
_yukleme_siniri()

NAV = (
    ("KULLANICI", (("Genel bakış", "dashboard"), ("Yeni bildirim", "edit_note"), ("Bildirim sorgula", "search"),
                  ("Destek rehberi", "menu_book"), ("Yardım merkezi", "help"),
                  ("Farkındalık ve eğitim", "school"), ("Dil ve erişilebilirlik", "language"))),
    ("YÖNETİCİ", (("Yönetici girişi", "login"), ("Bildirim inceleme", "inbox"),
                 ("Etki Merkezi", "track_changes"), ("Önleyici çalışma takvimi", "calendar_month"),
                 ("Yönetici bildirim merkezi", "notifications"))),
    ("ORTAK RAPORLAMA", (("İstatistikler", "bar_chart"), ("Trend ve ortam", "monitoring"),
                         ("PDF proje raporu", "picture_as_pdf"))),
    ("KURUCU", (("Kurucu girişi", "key"), ("Kurucu kontrol paneli", "monitor_heart"),
                 ("Güvenlik merkezi", "security"), ("Öğretmen hesapları", "group"),
                 ("Yönetim günlüğü", "history"),
                 ("Yedekleme ve geri yükleme", "backup"))),
    ("KURUMSAL", (("Araştırma ve test", "science"), ("Güvenli kullanım", "verified_user"),
                  ("Gizlilik ve KVKK", "policy"),
                  ("Gizlilik ve güvenlik mimarisi", "lock"))),
)
KORUMALI = set(guvenlik.KORUMALI_SAYFALAR)


if ss.get("ana_menu") not in SAYFALAR:
    ss["ana_menu"] = "Genel bakış"
secili_sayfa = ss["ana_menu"]

with st.sidebar:
    # Dil adları her zaman kendi dilinde gösterilir (çeviri katmanı atlanır).
    getattr(st, "_guvenli_okul_originals", {}).get("selectbox", st.selectbox)(
        "Dil / Language", list(LANGUAGES.keys()), key="dil")
    set_language(ss.get("dil", "Türkçe"))
    # Arabic uses right-to-left reading order while preserving the Latin tracking codes.
    if text_direction(ss.get("dil")) == "rtl":
        st.markdown("""<style>
        /* Yalnız içerik sağdan sola akar. Sayfa iskeleti (menünün yeri, açılıp kapanması) Streamlit'in beklediği yönde
           kalır; yoksa kapalı menü telefonda yazıların üstüne biniyordu. */
        [data-testid="stMainBlockContainer"], [data-testid="stSidebarUserContent"], [data-baseweb="popover"] [role="listbox"],
        [role="listbox"], [role="dialog"] { direction: rtl; }
        [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] :is(p,li,h1,h2,h3,h4),
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, [data-testid="stWidgetLabel"],
        [data-testid="stHeadingWithActionElements"], [role="option"] { text-align: right; }
        [data-testid="stMarkdownContainer"] :is(ul,ol) { padding-right: 1.4rem; padding-left: 0; }
        .stButton p, .stDownloadButton p, .stFormSubmitButton p { text-align: center !important; }
        input, textarea { direction: rtl; text-align: right; }
        code, .stCode, input[placeholder^="GO-"] { direction: ltr !important; text-align: left !important; }
        [data-testid="stMetric"] { text-align: right; }
        </style>""", unsafe_allow_html=True)
    else:
        st.markdown("<style>[data-testid='stMainBlockContainer'],[data-testid='stSidebarUserContent']{direction:ltr}</style>", unsafe_allow_html=True)
    if not getattr(st, "_guvenli_okul_i18n_wrapped", False):
        # Arayüz metinleri çeviri katmanından geçer. v3.2: yalnızca st.* değil, sütun/form/kapsayıcı
        # içindeki çağrılar (c1.metric, c2.selectbox ...) da çevrilir (DeltaGenerator sınıfı sarılır).
        from streamlit.delta_generator import DeltaGenerator as _DG
        _BILESENLER = ("markdown","write","caption","title","header","subheader","info","warning","error","success",
                       "button","text_input","text_area","checkbox","form_submit_button","metric","tabs",
                       "selectbox","radio","date_input","number_input","download_button","expander","slider",
                       "dataframe","table","bar_chart","progress","file_uploader","toggle","multiselect")

        def _cevirici(__fn, __name, yontem: bool):
            def _translated(*args, **kwargs):
                if st.session_state.get("dil", "Türkçe") == "Türkçe":
                    return __fn(*args, **kwargs)
                onek, args = (args[:1], args[1:]) if yontem else ((), args)
                if args:
                    first = args[0]
                    if isinstance(first, str):
                        args = (_tr(first),) + args[1:]
                    elif isinstance(first, (list,tuple)) and __name in ("tabs",):
                        args = ([_tr(x) for x in first],) + args[1:]
                    elif __name in ("dataframe", "table", "bar_chart"):
                        args = (translate_structure(first, ss.get("dil", "Türkçe")),) + args[1:]
                for _key in ("label","help","placeholder","text","body"):
                    if isinstance(kwargs.get(_key), str):
                        kwargs[_key] = _tr(kwargs[_key])
                if __name in ("selectbox","radio","multiselect") and len(args) > 1 and isinstance(args[1], (list,tuple)):
                    _onceki_format = kwargs.get("format_func", str)
                    kwargs["format_func"] = lambda value, _f=_onceki_format: _tr(str(_f(value)))
                return __fn(*onek, *args, **kwargs)
            _translated._go_ceviri = True
            return _translated

        _originals = {}
        for _component in _BILESENLER:
            _original = getattr(st, _component, None)
            if _original is None:
                continue
            _originals[_component] = _original
            setattr(st, _component, _cevirici(_original, _component, False))
            _sinif_yontemi = getattr(_DG, _component, None)
            if _sinif_yontemi is not None and not getattr(_sinif_yontemi, "_go_ceviri", False):
                setattr(_DG, _component, _cevirici(_sinif_yontemi, _component, True))
        st._guvenli_okul_originals = _originals
        st._guvenli_okul_i18n_wrapped = True
    # Logo yeri: şimdilik bilerek boş bırakılır (okula özgü logo yok).
    st.markdown("<div class='sb-logo' aria-hidden='true'><div class='sb-logo-yer'></div></div>", unsafe_allow_html=True)
    for baslik, ogeler in NAV:
        if not ss.yonetici_giris:      # ziyaretçi yalnız açabileceği sayfaları görür (giriş sayfaları görünür kalır)
            ogeler = [o for o in ogeler if o[0] not in KORUMALI or o[0] == secili_sayfa]
        if not ogeler:
            continue
        st.markdown(f"<div class='nav-title'>{_tr(baslik)}</div>", unsafe_allow_html=True)
        for ad, ikon in ogeler:
            kilit = ad in KORUMALI and not guvenlik.sayfaya_erisim_var_mi(ss.get("yonetici_rol", ""), ad)
            st.button(_tr(ad), key=f"nav_{ad}", icon=":material/lock:" if kilit else f":material/{ikon}:",
                      type="primary" if ad == secili_sayfa else "secondary", on_click=sayfaya_git, args=(ad,))
    st.markdown(f"<div class='nav-title'>{_tr('OTURUM')}</div>", unsafe_allow_html=True)
    if ss.yonetici_giris:
        rol_etiketi = guvenlik.ROL_ETIKETLERI.get(ss.yonetici_rol, "Yetkili")
        st.caption(f"{rol_etiketi}: {ss.yonetici_adi}")
        st.button("Oturumu kapat", on_click=oturumu_kapat, key="oturum_kapat", icon=":material/logout:")
    else:
        st.caption("Ziyaretçi (giriş yapılmadı)")
    st.caption(_tr("Acil:") + " " + " · ".join(f"<bdi dir='ltr'>{n}</bdi>" for n, _ in ACIL_HATLAR), unsafe_allow_html=True)
    st.caption(f"{_tr('Sürüm')} {APP_SURUMU} · {_tr('Algılayıcı')} {ht.SURUM} · {onc.KURAL_SURUMU} · {risk.KURAL_SURUMU}")

st.markdown(
    f"<div class='topbar'><div class='crumb'>Güvenli Okul <span>/</span> <b>{html.escape(_tr(secili_sayfa))}</b></div>"
    f"<div class='pills'>{pill('DEMO' if DEMO_MODU else 'CANLI', 'prio-mid' if DEMO_MODU else 'status-active')}"
    f"{pill(guvenlik.ROL_ETIKETLERI.get(ss.yonetici_rol, 'Ziyaretçi') if ss.yonetici_giris else 'Ziyaretçi', 'status-active' if ss.yonetici_giris else 'prio-none')}</div></div>",
    unsafe_allow_html=True)
if DEMO_MODU:
    st.markdown("<div class='notice-bar'><span class='notice-dot'></span><span>Bağımsız çalışma alanı · Gerçek okul "
                "sistemine bağlı değildir. Gerçek kişisel verileri girmeyin.</span></div>", unsafe_allow_html=True)
_duyuru_metni = db.ayar_getir("duyuru", "") if db.ayar_getir("duyuru_acik", "0") == "1" else ""
if _duyuru_metni:
    st.warning(_duyuru_metni)
flash_goster()

if db.ayar_getir("bakim_modu", "0") == "1":
    _kurucu_mu = bool(ss.get("yonetici_giris")) and ss.get("yonetici_rol") == "kurucu"
    if _kurucu_mu:
        st.info(_tr("Bakım modu AÇIK: ziyaretçiler ve yöneticiler bakım ekranını görüyor. Kapatmak için Kurucu kontrol paneline gidin."))
    elif secili_sayfa != "Kurucu girişi":
        bakim_ekrani(db.ayar_getir("bakim_mesaji", ""), db.ayar_getir("bakim_donus", ""))
        st.stop()

if ss.yonetici_giris and ss.get("yonetici_rol") == "yonetici":
    _yeni_acil_seridi()
SAYFALAR[secili_sayfa]()
if secili_sayfa in ("Genel bakış", "Yeni bildirim", "Bildirim sorgula", "Yönetici girişi", "Kurucu girişi",
                    "İstatistikler", "Araştırma ve test"):
    altbilgi()
