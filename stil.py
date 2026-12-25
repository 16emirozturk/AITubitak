"""Arayüz stili. Harici yazı tipi/CDN çağrısı YOK (öğrenci IP'si üçüncü taraflara gitmez,
çevrimdışı çalışır). Streamlit'in iç sınıf adlarına bağımlılık en aza indirilmiştir."""
import inspect

import streamlit as st

CSS = """
<style>
:root { --ink:#1d2b3d; --muted:#5b6b7e; --line:#dfe5ec; --navy:#1b3554; --blue:#315f96; }
.stApp { background:#f4f6f8; color:var(--ink);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
.block-container { padding-top:1rem; max-width:1250px; }
h1,h2,h3 { color:#17263c; letter-spacing:-.025em; }
:focus-visible { outline:3px solid #3d78b5 !important; outline-offset:2px; }

/* tüm düğmeler kapsayıcı genişliğinde (use_container_width kullanımdan kalktı) */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button { width:100%; border-radius:10px; font-weight:700; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] { background:var(--blue); border:0; color:#fff; }

.top-brand { display:flex; align-items:center; gap:.8rem; padding:.35rem 0 .6rem; }
.brand-mark { width:40px; height:40px; border-radius:10px; background:#203c5c; color:#fff; font-weight:800;
  display:flex; align-items:center; justify-content:center; }
.top-brand-name { font-weight:800; font-size:1.2rem; color:#172b46; }
.top-brand-sub { color:var(--muted); font-size:.78rem; }

/* radyo seçenekleri: alt alta, dokunması kolay kartlar (telefonda kesilmez) */
div[data-testid="stRadio"] > div[role="radiogroup"] { display:flex; flex-direction:column; align-items:flex-start !important; justify-content:flex-start !important; gap:.45rem; }
div[data-testid="stRadio"] > div[role="radiogroup"] label { width:auto !important; min-width:min(100%, 220px); margin:0 !important; align-self:flex-start !important; background:#fff; border:1px solid var(--line);
  border-radius:10px; padding:.65rem .9rem; color:#31445c; font-weight:600; }
div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) { border-color:var(--blue); background:#eef4fc; color:#1f4a78; }

.notice-bar { display:flex; align-items:center; gap:.55rem; padding:.6rem .85rem; margin:.4rem 0 .8rem;
  border:1px solid #dbe5ef; border-radius:11px; background:#fff; color:#4d5f75; font-size:.82rem; }
.notice-dot { width:8px; height:8px; flex-shrink:0; border-radius:50%; background:#3d78b5; }

.hero { padding:2rem 2rem; border-radius:16px; background:var(--navy); color:#fff; margin:.3rem 0 1.2rem; }
.hero h1 { color:#fff !important; margin:0 0 .5rem; font-size:clamp(1.8rem,4vw,2.5rem); }
.hero p { color:#e4efff; margin:0; max-width:720px; font-size:1.02rem; }
.eyebrow { text-transform:uppercase; letter-spacing:.14em; font-size:.72rem; font-weight:700; color:#bde9f3; margin-bottom:.6rem; }
.eyebrow-dark { color:#2d5f9a; font-size:.72rem; font-weight:800; letter-spacing:.14em; }
.page-heading h1 { margin:.1rem 0 .3rem; font-size:clamp(1.7rem,3vw,2.2rem); }
.page-heading p { margin:0; color:var(--muted); max-width:760px; }
.soft-card { background:#fff; border:1px solid var(--line); border-radius:16px; padding:1.1rem 1.2rem; height:100%; }
.soft-card h3 { margin:.1rem 0 .4rem; font-size:1.1rem; }
.soft-card p { color:var(--muted); margin:0; }
.emergency { border:1px solid #f0c9c4; background:#fff5f3; color:#7a2a20; border-radius:12px; padding:.7rem .9rem; font-size:.9rem; }
.emergency b { color:#a1281b; }

div[data-testid="stMetric"], div[data-testid="stForm"] { background:#fff; border:1px solid var(--line); border-radius:14px; padding:1rem 1.1rem; }
.record-banner { display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:.8rem 1rem;
  margin-bottom:1rem; border:1px solid #e4eaf2; border-radius:14px; background:#f8fbff; }
.record-kicker { color:var(--muted); font-size:.68rem; font-weight:800; letter-spacing:.12em; }
.record-id { color:#17263c; font-size:1.2rem; font-weight:800; direction:ltr; unicode-bidi:isolate; text-align:start; }
.pills { display:flex; gap:.4rem; flex-wrap:wrap; justify-content:flex-end; }
.pill { display:inline-block; border-radius:999px; padding:.3rem .7rem; font-size:.76rem; font-weight:800; white-space:nowrap; }
.status-waiting { color:#8a5700; background:#fff3d6; }
.status-active { color:#1d4ed8; background:#e4edff; }
.status-followup { color:#9a3412; background:#ffeadf; }
.status-done { color:#166534; background:#dcfce7; }
.prio-none { color:#475569; background:#eef2f6; }
.prio-low { color:#1d4ed8; background:#e4edff; }
.prio-mid { color:#8a5700; background:#fff3d6; }
.prio-high { color:#9a3412; background:#ffeadf; }
.prio-urgent { color:#fff; background:#b42318; }
/* v3.2 akıllı öncelik seviyeleri (yeşil öncelik olarak kullanılmaz) */
.pri-red { color:#fff; background:#b42318; }
.pri-orange { color:#7a2e0b; background:#ffd8bf; }
.pri-yellow { color:#6b4e00; background:#fff1b8; }
.pri-blue { color:#1d4ed8; background:#e4edff; }
.demo-tag { color:#475569; background:#eef2f6; border:1px dashed #94a3b8; }
.oneri-kutu { border-left:4px solid #94a3b8; background:#f8fafc; border-radius:10px; padding:.7rem .9rem; margin:.4rem 0 .8rem; }
.oneri-kutu.pri-red-b { border-left-color:#b42318; } .oneri-kutu.pri-orange-b { border-left-color:#ea7a2f; }
.oneri-kutu.pri-yellow-b { border-left-color:#d4a106; } .oneri-kutu.pri-blue-b { border-left-color:#3b6fe0; }
.oneri-kutu ul { margin:.3rem 0 0 1.1rem; padding:0; } .oneri-kutu li { margin:.15rem 0; }
.ltr-kod { direction:ltr; unicode-bidi:isolate; display:inline-block; }
.access-panel { padding:1.1rem; border:1px solid #dbe5f1; border-radius:14px; background:#fff; }
@media (max-width:700px) { .hero { padding:1.4rem 1.1rem; } }
@media (prefers-reduced-motion:reduce) { * { transition:none !important; animation:none !important; } }

/* kurumsal yan panel */
[data-testid="stSidebar"] { background:#12263f; border-right:1px solid #0d1c30; }
[data-testid="stSidebar"] * { color:#dbe6f3; }
[data-testid="stSidebar"] .top-brand-name { color:#fff; font-size:1.05rem; line-height:1.35; }
[data-testid="stSidebar"] [data-testid="stImage"] { margin:.1rem auto .45rem; }
[data-testid="stSidebar"] [data-testid="stImage"] img { display:block; margin-left:auto; margin-right:auto; }
[data-testid="stSidebar"] .top-brand-sub { color:#8fa6c2; }
[data-testid="stSidebar"] .brand-mark { background:#315f96; border:1px solid #4a78ad; }
.nav-title { font-size:.66rem; font-weight:800; letter-spacing:.16em; color:#8fa6c2 !important; margin:1.1rem 0 .3rem; }
[data-testid="stSidebar"] .stButton > button { justify-content:flex-start; background:transparent; border:0; box-shadow:none;
  color:#dbe6f3; font-weight:600; padding:.45rem .7rem; border-radius:8px; margin-bottom:2px; }
[data-testid="stSidebar"] .stButton > button:hover { background:rgba(255,255,255,.09); }
[data-testid="stSidebar"] .stButton > button[kind="primary"] { background:#315f96; color:#fff; box-shadow:inset 3px 0 0 #8fc1ff; }
.topbar { display:flex; justify-content:space-between; align-items:center; padding:.2rem 0 .7rem;
  border-bottom:1px solid var(--line); margin-bottom:.8rem; }
.crumb { color:#5b6b7e; font-size:.88rem; } .crumb span { margin:0 .35rem; color:#a8b4c2; } .crumb b { color:#17263c; }
div[data-testid="stMetric"] { box-shadow:0 1px 2px rgba(23,44,71,.05); }
/* telefon ve dar ekranlar */
@media (max-width:640px) {
  .block-container { padding:.6rem .8rem 3rem; }
  h1 { font-size:1.55rem !important; }
  .hero { padding:1.2rem 1rem; }
  .page-heading p { font-size:.95rem; }
  .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button { min-height:48px; font-size:1rem; }
  input, textarea, [data-baseweb="select"] * { font-size:16px !important; }   /* iOS yakınlaştırmasını önler */
  div[data-testid="stForm"] { padding:.8rem; }
  div[data-testid="stMetric"] { padding:.7rem .9rem; }
  .record-banner { flex-direction:column; align-items:flex-start; }
  .pills { justify-content:flex-start; }
  .topbar { flex-direction:column; align-items:flex-start; gap:.4rem; }
  .notice-bar { align-items:flex-start; }
}
.durum-not { color:var(--muted); font-size:.92rem; margin:.2rem 0 1rem; }
/* ===== v2.3 modern tasarım (yukarıdaki kuralları geçersiz kılar) ===== */
.hero { display:grid; grid-template-columns:1.25fr .75fr; align-items:center; gap:1rem; padding:2rem 2.2rem;
  border-radius:24px; background:linear-gradient(135deg,#14305a 0%,#2b5d99 58%,#3f8fd0 100%);
  box-shadow:0 14px 34px rgba(27,53,84,.22); overflow:hidden; }
.hero h1 { font-size:clamp(1.7rem,3.6vw,2.4rem); line-height:1.15; margin:0 0 .6rem; }
.hero p { font-size:1.02rem; max-width:520px; }
.hero-pills { display:flex; gap:.45rem; flex-wrap:wrap; margin-top:1.1rem; }
.hero-pill { background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.3); color:#fff; border-radius:999px;
  padding:.3rem .8rem; font-size:.78rem; font-weight:700; }
.hero-art svg { width:100%; height:auto; max-height:250px; display:block; }
.soft-card { border-radius:18px; padding:1.2rem 1.25rem; box-shadow:0 6px 18px rgba(23,44,71,.07);
  transition:transform .18s ease, box-shadow .18s ease; margin-bottom:.6rem; }
.soft-card:hover { transform:translateY(-3px); box-shadow:0 12px 26px rgba(23,44,71,.12); }
.soft-card h3 { font-size:1.08rem; margin:.7rem 0 .3rem; }
.soft-card p { font-size:.93rem; line-height:1.5; }
.icon-badge { width:46px; height:46px; border-radius:14px; display:flex; align-items:center; justify-content:center; }
.icon-badge svg { width:24px; height:24px; }
.ib-blue { background:#e3eefc; color:#2b5d99; } .ib-green { background:#dff5ea; color:#1f7a52; }
.ib-violet { background:#ece8fb; color:#5b45b0; } .ib-amber { background:#fff0d4; color:#a8680a; }
.ib-rose { background:#fde6e8; color:#b23a48; }
.section-title { font-size:1.15rem; font-weight:800; color:#17263c; margin:1.6rem 0 .7rem; }
.emergency { border-radius:14px; }
[data-testid="stSidebar"] .top-brand { justify-content:center; text-align:center; padding-top:0; }
@media (max-width:700px) {
  .hero { grid-template-columns:1fr; padding:1.4rem 1.2rem; }
  .hero-art { order:-1; max-width:190px; margin:0 auto; }
}
@media (prefers-reduced-motion:reduce) { .soft-card:hover { transform:none; } }
</style>
"""


# v3.25: Streamlit'in açık/koyu teması. Streamlit sayfaya tema bilgisini işaretlemediği için küçük bir betik
# <body> arka plan rengine bakıp <html> öğesine "go-koyu" sınıfını ekler/kaldırır (tema değişince de izler).
# Betik yalnızca renk okur; veri göndermez, harici istek yapmaz.
_TEMA_BETIGI = """
<script>
(function () {
  if (window.__goTemaIzleyici) return;
  window.__goTemaIzleyici = true;
  // Streamlit Community Cloud uygulamayı bir iframe içinde açar: üst sayfa başka bir kaynaktır ve
  // window.parent.document okunamaz. Bu yüzden önce üst belge denenir (components.html yedeği),
  // olmazsa betiğin çalıştığı belge kullanılır (st.html aynı belgede çalışır).
  var d = null;
  try {
    if (window.parent && window.parent.document && window.parent.document.querySelector(".stApp")) d = window.parent.document;
  } catch (e) { d = null; }
  if (!d) d = document;
  function parlaklik(renk) {
    var m = (renk || "").match(/[0-9.]+/g);
    if (!m || m.length < 3) return 1;
    if (m.length >= 4 && parseFloat(m[3]) === 0) return 1;
    return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255;
  }
  function kontrol() {
    try {
      var koyu = parlaklik(getComputedStyle(d.body).backgroundColor) < 0.45;
      d.documentElement.classList.toggle("go-koyu", koyu);
    } catch (e) {}
  }
  kontrol();
  setInterval(kontrol, 700);
  // v3.28: telefonda menüden sayfa seçilince menü kapanır (Streamlit açık bırakıyor ve sayfayı örtüyordu).
  d.addEventListener("click", function (o) {
    try {
      var g = d.defaultView || window;
      if (g.innerWidth >= 768 || !o.target.closest('[data-testid="stSidebar"] .stButton button')) return;
      setTimeout(function () {
        var k = d.querySelector('[data-testid="stSidebarCollapseButton"] button');
        if (k) k.click();
      }, 250);
    } catch (e) {}
  }, true);
})();
</script>
"""


def uygula() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="go_tema_algilayici"):
        if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:   # yeni Streamlit: iframe gerekmez
            st.html(_TEMA_BETIGI, unsafe_allow_javascript=True)
        else:                                                                  # eski Streamlit (1.50 vb.)
            import streamlit.components.v1 as components
            components.html(_TEMA_BETIGI, height=0)


# Günlük özet / öncelik banner / küçük ekran uyarlamaları (mevcut tema korunur).
CSS += """
<style>
.emergency { border-left:5px solid #b42318; box-shadow:0 4px 16px rgba(140,35,25,.08); }
div[data-testid="stMetric"] { min-width:0; overflow-wrap:anywhere; }
@media (max-width: 900px) {
  .block-container { padding-left:1rem; padding-right:1rem; }
  .record-banner { align-items:flex-start; flex-direction:column; }
  .pills { justify-content:flex-start; }
}
@media (max-width: 600px) {
  .block-container { padding-left:.75rem; padding-right:.75rem; padding-top:4.4rem !important; }   /* üst şerit sayfa yolunu örtmesin */
  div[data-testid="stHorizontalBlock"] { flex-wrap:wrap; gap:.65rem; }
  div[data-testid="stHorizontalBlock"] > div[data-testid="column"] { min-width:min(100%, 240px); }
  .soft-card { padding:.9rem; }
  .record-id { font-size:1rem; overflow-wrap:anywhere; }
}
</style>
"""


# ===== v3.25: boş logo yeri, kenar çubuğu dil seçici ve koyu tema =====
CSS += """
<style>
.st-key-go_tema_algilayici { display:none !important; }
.sb-logo { display:flex; justify-content:center; padding:.35rem 0 .55rem; }
.sb-logo-yer { width:108px; height:108px; border-radius:50%; background:rgba(255,255,255,.05);
  box-shadow:0 0 0 4px rgba(255,255,255,.07); }
/* Kenar çubuğundaki dil seçici: koyu zeminde okunur (önceden beyaz kutuda açık yazı şeffaf görünüyordu) */
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-testid="stSelectbox"] div[role="group"] { background:#1c3656 !important; border:1px solid #3a5d87 !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div:hover,
[data-testid="stSidebar"] [data-testid="stSelectbox"] div[role="group"]:hover { border-color:#6f9bd1 !important; }
[data-testid="stSidebar"] [data-baseweb="select"] div, [data-testid="stSidebar"] [data-baseweb="select"] span,
[data-testid="stSidebar"] [data-testid="stSelectbox"] input { color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
  opacity:1 !important; background:transparent !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg { fill:#cfe0f5 !important; color:#cfe0f5 !important; }
/* açılan dil listesi her iki temada da opak */
[data-baseweb="popover"] ul[role="listbox"], [data-baseweb="popover"] [data-baseweb="menu"] { opacity:1 !important; }

/* ---------- koyu tema ---------- */
html.go-koyu { --ink:#e4ebf4; --muted:#a3b3c6; --line:#2b3c53; color-scheme:dark; }
html.go-koyu .stApp { background:#0d1625 !important; color:var(--ink); }
html.go-koyu .stApp h1, html.go-koyu .stApp h2, html.go-koyu .stApp h3, html.go-koyu .stApp h4 { color:#eef3f9; }
html.go-koyu .soft-card, html.go-koyu div[data-testid="stMetric"], html.go-koyu div[data-testid="stForm"],
html.go-koyu .notice-bar, html.go-koyu .access-panel, html.go-koyu .record-banner, html.go-koyu .oneri-kutu {
  background:#142238; border-color:var(--line); box-shadow:none; }
html.go-koyu .soft-card:hover { box-shadow:0 10px 24px rgba(0,0,0,.35); }
html.go-koyu .soft-card p, html.go-koyu .page-heading p, html.go-koyu .durum-not, html.go-koyu .crumb,
html.go-koyu .record-kicker, html.go-koyu .notice-bar { color:var(--muted); }
html.go-koyu .section-title, html.go-koyu .crumb b, html.go-koyu .record-id, html.go-koyu .top-brand-name { color:#eef3f9; }
html.go-koyu .crumb span { color:#5f7390; }
html.go-koyu .topbar { border-bottom-color:var(--line); }
html.go-koyu .eyebrow-dark { color:#8fc1ff; }
html.go-koyu .emergency { background:#2a1517; border-color:#5d2b2b; color:#f4cdc7; }
html.go-koyu .emergency b { color:#ff9384; }
html.go-koyu div[data-testid="stRadio"] > div[role="radiogroup"] label { background:#142238; border-color:var(--line); color:#d6e1ee; }
html.go-koyu div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) { background:#1c3557; border-color:#5b8fd0; color:#fff; }
html.go-koyu .ib-blue { background:#1b3150; color:#9cc3f5; } html.go-koyu .ib-green { background:#143728; color:#86d9ad; }
html.go-koyu .ib-violet { background:#2a2450; color:#b9a9f5; } html.go-koyu .ib-amber { background:#3a2c10; color:#f1c46e; }
html.go-koyu .ib-rose { background:#3b1a21; color:#f3a3ae; }
html.go-koyu .status-waiting, html.go-koyu .prio-mid { color:#ffd78a; background:#4a3810; }
html.go-koyu .status-active, html.go-koyu .prio-low, html.go-koyu .pri-blue { color:#a9c4ff; background:#1c2d52; }
html.go-koyu .status-followup, html.go-koyu .prio-high { color:#ffb98f; background:#4d2a16; }
html.go-koyu .status-done { color:#8ee0ad; background:#173a26; }
html.go-koyu .pri-orange { color:#ffd0b0; background:#5a2d12; }
html.go-koyu .pri-yellow { color:#ffe58a; background:#4a3f0c; }
html.go-koyu .demo-tag { background:#1e293b; color:#cbd5e1; border-color:#475569; }
html.go-koyu .prio-none { background:#243246; color:#c3cfdd; }
html.go-koyu [style*="color:#5b6b7e"] { color:var(--muted) !important; }
html.go-koyu .stButton > button[kind="secondary"], html.go-koyu .stDownloadButton > button, html.go-koyu .stFormSubmitButton > button[kind="secondary"] {
  background:#18273e; border-color:#33475f; color:#e4ebf4; }
html.go-koyu .stButton > button[kind="secondary"] p, html.go-koyu .stDownloadButton > button p { color:#e4ebf4; }
html.go-koyu [data-testid="stSidebar"] .stButton > button[kind="secondary"] { background:transparent; border:0; }
/* Streamlit sürümü [theme.dark] ayarını desteklemezse giriş alanları da lacivert olsun */
html.go-koyu .stMain [data-testid="stSelectbox"] div[role="group"], html.go-koyu .stMain [data-baseweb="select"] > div,
html.go-koyu .stMain [data-testid="stTextAreaRootElement"], html.go-koyu .stMain [data-baseweb="textarea"],
html.go-koyu .stMain [data-baseweb="input"], html.go-koyu .stMain [data-testid="stFileUploaderDropzone"],
html.go-koyu .stMain [data-testid="stTextInputRootElement"] { background:#17263d !important; border-color:#33475f !important; }
html.go-koyu .stMain textarea, html.go-koyu .stMain input { background:transparent !important; color:#e4ebf4 !important; }
html.go-koyu .stApp [data-testid="stMarkdownContainer"], html.go-koyu .stApp [data-testid="stWidgetLabel"] { color:var(--ink); }
</style>
"""


# v3.28: odak çerçevesi kutunun tamamında görünsün (önceden iç öğede kırpılıp ok/göz simgesinin yanında mavi bir çizgi kalıyordu).
CSS += """
<style>
:is([data-testid="stTextInput"],[data-testid="stTextArea"],[data-testid="stSelectbox"],[data-testid="stDateInput"],[data-testid="stNumberInput"]) :is(input,textarea):focus-visible { outline:none !important; }
[data-testid="stTextInputRootElement"]:focus-within, [data-testid="stTextAreaRootElement"]:focus-within,
[data-testid="stSelectbox"] div[role="group"]:focus-within, [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
[data-testid="stDateInput"] [data-baseweb="input"]:focus-within { outline:2px solid #3d78b5 !important; outline-offset:1px; }
</style>
"""

# v3.28: ölçüm kutularında yazı "…" ile kesilmesin, alt satıra geçsin; grafikler Arapçada da soldan sağa çizilir.
CSS += """
<style>
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] :is(div,p), [data-testid="stMetricValue"], [data-testid="stMetricValue"] :is(div,p) {
  white-space:normal !important; overflow:visible !important; text-overflow:clip !important; overflow-wrap:normal; word-break:normal; }
[data-testid="stMetricValue"] { line-height:1.2; font-size:clamp(1.3rem, 2vw, 1.9rem); }
[data-testid="stVegaLiteChart"], [data-testid="stDataFrame"] { direction:ltr; }
</style>
"""
