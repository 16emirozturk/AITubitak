"""Ek sayfalar (v2.2): Destek rehberi (B), Trend ve ortam analizi (D), Gizlilik ve KVKK paneli (E).

Metinler TASLAKTIR; yayımlanmadan önce okul psikolojik danışmanı (içerik) ve hukuk danışmanı (KVKK)
tarafından incelenmelidir.
"""
from __future__ import annotations

import html
from datetime import date

import streamlit as st
from i18n import translate as _tr  # v3.2: modül genelinde arayüz çevirisi

import db
from sabitler import ACIL_HATLAR, OLAY_TURLERI, ORTAMLAR

ss = st.session_state


def _acil() -> None:
    from i18n import translate as _tr
    parca = " · ".join(f"<b><bdi dir='ltr'>{html.escape(n)}</bdi></b> {html.escape(_tr(a))}" for n, a in ACIL_HATLAR)
    st.markdown(f"<div class='emergency'>{html.escape(_tr('Acil bir tehlike varsa beklemeyin:'))} {parca}</div>", unsafe_allow_html=True)


def _baslik(ust: str, baslik: str, aciklama: str) -> None:
    from i18n import translate as _tr
    st.markdown(f"<div class='page-heading'><div class='eyebrow-dark'>{html.escape(_tr(ust))}</div>"
                f"<h1>{html.escape(_tr(baslik))}</h1><p>{html.escape(_tr(aciklama))}</p></div>", unsafe_allow_html=True)


# ============================================================ B) DESTEK REHBERİ
ICERIK = {
    "Öğrenciler": (
        ("Zorbalık nedir, ne değildir?",
         ("Zorbalık; bilerek yapılan, tekrar eden ve güç dengesizliği olan davranıştır (alay, tehdit, dışlama, fiziksel "
          "saldırı, internette aşağılama).",
          "Arkadaşlar arasındaki tek seferlik tartışma genellikle zorbalık sayılmaz; ama seni korkutuyor ya da "
          "üzüyorsa yine de anlatmaya değer.",
          "Olanlar senin suçun değildir.")),
        ("Yaşıyorsan ne yapabilirsin?",
         ("Güvendiğin bir yetişkine (rehber öğretmen, sınıf öğretmeni, aile) olanı anlat.",
          "Cevap vermek zorunda değilsin; güvenli bir yere git, yanında birileriyle ol.",
          "Mesaj ve ekran görüntülerini sakla, silme; yetişkine gösterirsin.",
          "Bu sitedeki anonim formu kullanabilirsin; ama form acil durum hattı değildir.")),
        ("Kendine zarar verme düşüncen varsa",
         ("Bu düşünceleri tek başına taşımak zorunda değilsin. Hemen güvendiğin bir yetişkine söyle.",
          "Acil tehlikede 112'yi, destek için 183'ü arayabilirsin.")),
    ),
    "Tanık olanlar": (
        ("Gördüysen sessiz kalma",
         ("Zorbalığa gülmek ya da paylaşmak onu büyütür. Katılmamak bile bir destektir.",
          "Güvenliysen mağdurun yanına git, yalnız olmadığını hissettir.",
          "Müdahale etmek tehlikeliyse bir yetişkine haber ver. Bu ‘çaksıl’ değil, arkadaşını korumaktır.",
          "Anonim form ile adını vermeden bildirebilirsin.")),
    ),
    "Siber zorbalık": (
        ("İnternette aşağılanıyor ya da tehdit ediliyorsan",
         ("Cevap verme, kişiyi engelle, platformda şikâyet et.",
          "Kanıtları (ekran görüntüsü, tarih, hesap adı) sakla.",
          "Özel fotoğrafın izinsiz paylaşılıyorsa ya da paylaşılmakla tehdit ediliyorsan hemen bir yetişkine söyle; "
          "bu ciddi bir durumdur ve suç oluşturabilir.",
          "Şifrelerini kimseyle paylaşma, gizlilik ayarlarını gözden geçir.")),
    ),
    "Veliler": (
        ("Çocuğunuz zorbalığa uğruyor olabilir",
         ("Sık görülen işaretler: okula gitmek istememe, uyku/iştah değişikliği, eşya kaybı, çekingenlik, "
          "telefona karşı aşırı tedirginlik. Bunlar tek başına kanıt değildir.",
          "Önce sakin kalın, dinleyin; suçlamayın, ‘sen de karşılık ver’ demeyin.",
          "Olayı tarih ve ayrıntılarıyla yazın; okul rehberlik servisiyle görüşün.",
          "Çocuğunuzun kendine zarar verme düşüncesi olabileceğinden endişeleniyorsanız 112'yi arayın.")),
        ("Çocuğunuzun zorbalık yaptığı söyleniyorsa",
         ("Savunmaya geçmeden dinleyin; davranışın başkasına verdiği zararı konuşun.",
          "Okul rehberlik servisiyle birlikte çalışın; cezadan çok davranış değişikliğini hedefleyin.")),
    ),
    "Öğretmenler": (
        ("Bildirim geldiğinde",
         ("Kaydı yalnızca insan olarak değerlendirin; otomatik sinyal kanıt veya karar değildir.",
          "Kaynağı belirlemeye çalışmayın; bildirimin anonimliğini koruyun.",
          "Şüpheli öğrencinin yanlış suçlanma riskini gözetin; süreci rehberlik servisi ve okul yönetimiyle yürütün.",
          "Acil sinyal veya doğrudan zarar riski varsa okulun acil durum protokolünü uygulayın.")),
    ),
}

AKIS = ("Formu gönderirsin ve gizli takip kodunu alırsın.",
        "Kayıt, yetkili kişiler (rehberlik / okul yönetimi) tarafından incelenir; bunu bir insan yapar.",
        "Takip koduyla durumu görürsün. Sistemde mesajlaşma yoktur; bu yüzden acil durumlarda bir yetişkine ulaş.")


def destek() -> None:
    _baslik("DESTEK", "Destek rehberi",
            "Zorbalıkla baş etme yolları ve kime nasıl ulaşabileceğin. Bu içerik bilgilendirme amaçlıdır.")
    _acil()
    sekmeler = st.tabs(list(ICERIK) + ["Bildirimden sonra ne olur?"])
    for sekme, (ad, bolumler) in zip(sekmeler, ICERIK.items()):
        with sekme:
            for baslik, maddeler in bolumler:
                with st.expander(baslik, expanded=baslik == bolumler[0][0]):
                    st.markdown("\n".join(f"- {m}" for m in maddeler))
    with sekmeler[-1]:
        st.markdown("\n".join(f"{i}. {a}" for i, a in enumerate(AKIS, 1)))
        st.caption("Rehberlik içerikleri taslaktır; okul psikolojik danışmanı tarafından onaylanmalıdır.")


# ======================================================= D) TREND VE ORTAM ANALİZİ
def _isi_tablosu(matris: dict, satirlar: list[str], sutunlar: list[str]) -> str:
    """Ortam × olay türü ısı tablosu (bağımlılıksız HTML). Gizlenen hücreler '·' ile gösterilir."""
    from i18n import translate as _tr
    en_buyuk = max(matris.values(), default=1)
    bas = "".join(f"<th style='padding:.4rem;font-size:.75rem'>{html.escape(_tr(c))}</th>" for c in sutunlar)
    govde = []
    for r in satirlar:
        hucre = []
        for c in sutunlar:
            v = matris.get((r, c))
            if v is None:
                hucre.append("<td style='text-align:center;color:#9aa8b8'>·</td>")
            else:
                a = 0.15 + 0.75 * v / en_buyuk
                # Opak renk (beyaza karışmış mavi): açık ve koyu temada metin okunur kalır.
                zemin = "#%02x%02x%02x" % tuple(round(255 - (255 - k) * a) for k in (49, 95, 150))
                hucre.append(f"<td style='text-align:center;font-weight:700;background:{zemin};"
                             f"color:{'#fff' if a > .55 else '#1d2b3d'}'>{v}</td>")
        govde.append(f"<tr><th style='text-align:start;padding:.4rem;font-size:.8rem'>{html.escape(_tr(r))}</th>"
                     + "".join(hucre) + "</tr>")
    return ("<div style='overflow-x:auto'><table style='border-collapse:collapse;width:100%'>"
            f"<tr><th></th>{bas}</tr>{''.join(govde)}</table></div>")


GUN_TAM = dict(zip(db.GUN_ADLARI, ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")))
SEVIYE_RENK = {"Kırmızı": "#c0322b", "Turuncu": "#e0762b", "Sarı": "#d4a106", "Mavi": "#3b6fe0"}


def cubuklar(veri: dict, renkler: list[str] | None = None) -> None:
    """Yatay çubuk listesi: ad, çubuk ve sayı yan yana. Sıra verilen sıradır (st.bar_chart alfabetik dizer, adları keser)."""
    en_buyuk = max(veri.values(), default=0) or 1
    satir = []
    for i, (ad, adet) in enumerate(veri.items()):
        bas, ayrac, son = str(ad).partition(": ")
        ad_metni = _tr(bas) + (ayrac + _tr(son) if ayrac else "")
        renk = renkler[i] if renkler else "#3b6fe0"
        satir.append(
            "<div style='margin:0 0 .7rem'><div style='display:flex;justify-content:space-between;gap:1rem;font-size:.95rem'>"
            f"<span>{html.escape(ad_metni)}</span><b>{int(adet)}</b></div>"
            "<div style='height:10px;border-radius:5px;background:rgba(125,145,175,.25);margin-top:.2rem'>"
            f"<div style='height:10px;border-radius:5px;width:{100 * adet / en_buyuk:.0f}%;background:{renk}'></div></div></div>")
    st.markdown("<div>" + "".join(satir) + "</div>", unsafe_allow_html=True)


def trend() -> None:
    """v3.32.2: önce yer ve gün; saat, hafta ve tablo "Ayrıntılı bilgiler" bölümünde. Hesaplar değişmedi."""
    _baslik("ANALİTİK", "Trend ve ortam",
            "Bildirimler en çok nerede ve ne zaman yapılıyor? Yalnız bu sitedeki bildirimler sayılır.")
    gun = st.selectbox("Hangi dönem?", [30, 90, 180, 365], index=1, format_func=lambda g: f"Son {g} gün", key="trend_gun")
    k = int(ss.get("trend_k", 5))        # kutusu aşağıda, ayrıntıların içinde
    o = db.trend_ozeti(int(gun), k)
    if not o["toplam"]:
        st.info("Bu dönemde kayıt yok.")
        return
    if o["toplam"] < 20:
        st.warning("Bildirim sayısı çok az. Bu sayılardan okul hakkında sonuç çıkarmayın.")
    m = st.columns(3)
    m[0].metric("Gelen bildirim", o["toplam"])
    m[1].metric("En çok nerede?", _tr(next(iter(o["ortam"]), "—")))
    m[2].metric("En çok hangi olay?", _tr(next(iter(o["tur"]), "—")))

    a, b = st.columns(2, gap="large")
    with a:
        st.subheader("Olaylar nerede oluyor?")
        cubuklar(o["ortam"])
    with b:
        st.subheader("Hangi gün bildiriliyor?")
        cubuklar({GUN_TAM[g]: v for g, v in o["haftanin_gunu"].items()})
    st.caption("Gün ve saat, olayın değil bildirimin yazıldığı zamandır. Bildirimlerin artması zorbalığın arttığını kanıtlamaz; "
               "öğrenciler daha çok bildirmeye başlamış da olabilir.")

    with st.expander("Ayrıntılı bilgiler"):
        st.markdown("**" + _tr("Saat kaçta bildiriliyor?") + "**")
        st.bar_chart({f"{h:02d}": v for h, v in o["saat"].items()}, sort=False, height=240)
        st.markdown("**" + _tr("Hafta hafta bildirim sayısı") + "**")
        st.bar_chart({_hafta_basi(h): v for h, v in o["hafta"].items()}, sort=False, height=240)
        st.caption("Grafikte her haftanın pazartesi günü yazar. Bildirim gelmeyen haftalar görünmez.")
        st.markdown("**" + _tr("Nerede, hangi olay?") + "**")
        st.markdown(_isi_tablosu(o["matris"], ORTAMLAR, list(OLAY_TURLERI)), unsafe_allow_html=True)
        st.caption(f"{_tr('Koyu kutu daha çok bildirim demektir. Nokta (·), hiç bildirim olmadığını veya sayının gizlendiğini gösterir. Gizleme sınırı:')} {k}")
        if o["gizlenen_hucre"]:
            st.caption(f"{_tr('Gizlenen hücre (‘·’)')}: {o['gizlenen_hucre']} · {_tr('Gizlenen kayıt')}: {o['gizlenen_kayit']}")
        st.number_input("Kaçtan az bildirim gizlensin?", min_value=3, max_value=20, value=5, key="trend_k",
                        help="Az sayıda bildirim varsa kimin yazdığı tahmin edilebilir. Bu yüzden küçük sayılar tabloda gösterilmez.")


def _hafta_basi(hafta: str) -> str:
    """'2026-H49' -> '30.11.2026' (haftanın pazartesi günü)."""
    yil, no = hafta.split("-H")
    return date.fromisocalendar(int(yil), int(no), 1).strftime("%d.%m.%Y")


# ================================================ E) GİZLİLİK VE KVKK PANELİ
_AYDINLATMA_SABLON = """\
**Veri sorumlusu:** {sorumlu}

**İletişim:** {iletisim}

**İşlenen veriler:** Bildirim formunda yazdığınız olay bilgisi (tür, ortam, zaman, açıklama). Ad, soyad, sınıf,
telefon istenmez. Açıklamadaki telefon, T.C. kimlik no, e-posta ve IBAN otomatik maskelenir.

**Ekler:** Bildirime isteğe bağlı resim ve bağlantı eklenebilir. Resimlerdeki konum gibi gizli bilgiler (EXIF) otomatik silinir; resimler ve bağlantılar yalnızca yetkili kişilerce görülür ve yapay zekâ servisine gönderilmez.

**Amaç:** Akran zorbalığı bildirimlerinin yetkili kişilerce incelenmesi ve öğrencinin korunması. Veriler başka
amaçla kullanılmaz. Otomatik sinyal yalnızca inceleme sırasına yardımcıdır; hiçbir karar otomatik verilmez.

**Hukuki sebep:** {hukuki}

**Aktarım:** Veriler yetkili okul personeli dışında paylaşılmaz. Uygulama Streamlit Community Cloud üzerinde barındırılır; sunucular ABD'dedir. Yapay zekâ analizi açıksa yalnızca maskelenmiş metin (sonradan eklenen bilgi dahil) ve dört form cevabı yurt dışındaki yapay zekâ servisinde (Groq) işlenir.{github_yedegi}

**Saklama ve imha:** Bildirimler, inceleme notları, ek bilgiler, önleyici çalışmalar ve denetim geçmişi için 180/360 gün sonunda otomatik silme uygulanmaz. Veriler süre dolduğu için silinmez. Mevzuata uygun saklama-imha politikası, veri sorumlusu ve hukuk danışmanı tarafından ayrıca belirlenmelidir.

**Haklarınız:** KVKK m.11 kapsamındaki haklar için yukarıdaki adrese başvurabilirsiniz. Anonim bildirimlerde bildirimi
size bağlamak mümkün olmadığından bazı haklar (erişim, düzeltme) teknik olarak kullanılamayabilir.
"""

# Yalnız şifreli uzak yedek gerçekten açıksa (Secrets [yedek]) metne eklenir.
GITHUB_YEDEGI = (" Kayıtların şifreli bir yedeği, proje ekibinin GitHub'daki özel deposunda saklanır; GitHub sunucuları "
                 "yurt dışındadır.")

_VARSAYILAN_KVKK = {
    "sorumlu": "",
    "iletisim": "",
    "hukuki": "Okul yönetimi ve veri sorumlusu tarafından, hukuk danışmanıyla belirlenir ve okul tarafından duyurulur.",
}


def _kvkk_ayarlari() -> tuple[dict, bool]:
    """Streamlit Secrets [kvkk] bölümü: veri_sorumlusu, iletisim, hukuki_sebep. Yoksa güvenli varsayılan; (ayarlar, tamam_mi)."""
    try:
        ham = dict(st.secrets.get("kvkk", {}))
    except Exception:
        ham = {}
    harita = {"sorumlu": "veri_sorumlusu", "iletisim": "iletisim", "hukuki": "hukuki_sebep"}
    sonuc, tamam = {}, True
    for k, anahtar in harita.items():
        v = str(ham.get(anahtar, "")).strip()
        if v:
            sonuc[k] = v[:300]
        else:
            sonuc[k] = _VARSAYILAN_KVKK[k]
            tamam = tamam and k == "sorumlu"
    return sonuc, tamam


def veri_sorumlusu_tanimli_mi() -> bool:
    return bool(_kvkk_ayarlari()[0]["sorumlu"])


def aydinlatma_metni() -> tuple[str, bool]:
    import uzak_yedek
    ayar, tamam = _kvkk_ayarlari()
    return _AYDINLATMA_SABLON.format(**ayar, github_yedegi=GITHUB_YEDEGI if uzak_yedek.etkin_mi() else ""), tamam


AYDINLATMA = _AYDINLATMA_SABLON.format(**_VARSAYILAN_KVKK, github_yedegi="")     # geriye dönük uyumluluk (testler/içe aktarma)

ENVANTER = (
    ("Olay açıklaması (maskelenmiş)", "Bildirimi incelemek", "Bildirim gönderildiğinde", "Süre dolumuyla otomatik silinmez",
     "Serbest metin; üçüncü kişilerin adı geçebilir, maskeleme adları yakalamaz."),
    ("Olay türü, ortam, zaman, tekrar", "İstatistik ve önceliklendirme", "Bildirim gönderildiğinde", "Süre dolumuyla otomatik silinmez",
     "Seçmeli alanlar."),
    ("Resim ve bağlantı ekleri (isteğe bağlı)", "Bildirimi incelemek", "Bildirim gönderildiğinde", "Süre dolumuyla otomatik silinmez",
     "Resim üst verisi (EXIF) silinir; yapay zekâya gönderilmez."),
    ("Takip kodu", "Durum sorgulama, ek bilgi", "Bildirim gönderildiğinde", "Kayıtla birlikte",
     "Rastgele; kimlikle ilişkisiz."),
    ("Cihaz jetonu özeti (SHA-256)", "Günlük bildirim hakkı", "Bildirim gönderildiğinde", "Otomatik süreli silme yok",
     "Rapora bağlanmaz."),
    ("Ek bilgiler", "Aynı bildirimi tamamlamak", "Takip koduyla, aynı gün", "Kayıtla birlikte", "En çok 3 ek."),
    ("Öncelik sinyali / kategoriler", "İnceleme sırası", "Kayıt anında (otomatik)", "Kayıtla birlikte",
     "Kural tabanlı; karar değildir."),
    ("İnceleme notları, işlem geçmişi", "Hesap verebilirlik", "Yönetici işlemlerinde", "Kayıtla birlikte",
     "Kim yaptı bilgisi içerir."),
    ("Denetim kaydı, giriş denemeleri", "Güvenlik", "Yönetici girişlerinde", "Otomatik süreli silme yok",
     "Denetim kaydı için saklama süresi karar verilmeli."),
    ("Ad, soyad, sınıf (yalnızca eski kayıtlar)", "—", "Formda artık istenmiyor", "Eski kayıtlarla birlikte",
     "Eski kimlikli kayıtlar varsa erişim kısıtlanmalı ve yetkili kişilerce gözden geçirilmelidir."),
)

def mimari(ai: dict) -> None:
    """Gizlilik ve güvenlik mimarisi (herkese açık, yalnızca gerçekte uygulananlar)."""
    import mimari_metinleri as mm
    _baslik("GİZLİLİK", mm.BASLIK[0], mm.ALT[0])
    if ai.get("etkin"):
        st.warning(f"{_tr('Harici yapay zekâ ŞU AN AÇIK:')} {ai['saglayici']} ({ai['model']}). {_tr('Bildirim metni, kişisel bilgileri maskelendikten sonra analiz için gönderilir.')}")
    else:
        st.success("Harici yapay zekâ şu an kapalı: hiçbir bildirim metni dışarı gönderilmez; yerel kural motoru çalışır.")
    sekmeler = st.tabs([t[0] for t in mm.SEKMELER])
    for sekme, (ad, _en, maddeler) in zip(sekmeler, mm.SEKMELER):
        with sekme:
            st.markdown("\n".join(f"- {tr}" for tr, _ in maddeler))


def kvkk(yonetici: bool) -> None:
    _baslik("GİZLİLİK", "Gizlilik ve KVKK paneli",
            "Hangi verinin neden toplandığını ve saklama yaklaşımını açıklar. Metinler taslaktır.")
    s1, s2, s3 = st.tabs(["Aydınlatma metni", "Veri envanteri", "Saklama politikası"])
    with s1:
        _metin, _tamam = aydinlatma_metni()
        st.markdown(_metin)
        st.info("Bu metin teknik bir taslaktır; resmî aydınlatma metni için okul müdürlüğü ve hukuk danışmanı onayı gerekir.")
    with s2:
        st.dataframe([dict(zip(("Veri", "Amaç", "Ne zaman", "Saklama", "Not"), r)) for r in ENVANTER],
                     hide_index=True)
        st.markdown("**Veri minimizasyonu (sistemde uygulananlar)**")
        st.markdown("- Formda ad, sınıf, telefon istenmez.\n"
                    "- Açıklamadaki T.C. no, telefon, e-posta, IBAN maskelenir; ham metin saklanmaz.\n"
                    "- Anonim kayıt ve ek bilgi zamanı dakika ve saniye hassasiyetinde kaydedilir.\n"
                    "- Cihaz jetonu yalnızca özet olarak saklanır; rapora bağlanmaz.\n"
                    "- Öğrenci sorgusunda açıklama, not ve değerlendirme gösterilmez.")
        st.markdown("**Açık riskler (raporda belirtilmeli)**")
        st.markdown("- Serbest metin kişileri dolaylı tanıtabilir; ‘tam anonim’ yerine ‘kimliksizleştirilmiş’ "
                    "demek daha doğrudur.\n"
                    "- Üçüncü kişilerin (şüpheli öğrenci) adı metinde geçebilir; maskeleme adları yakalamaz.\n"
                    "- Barındırma yeri ve olası yurt dışı aktarım hukuken değerlendirilmelidir.")
    with s3:
        st.markdown("**Veri saklama politikası**")
        st.success("Bu sürümde bildirimler, ek bilgiler, inceleme notları, önleyici çalışma kayıtları ve denetim günlüğü 180/360 gün gibi bir süre sonunda otomatik silinmez.")
        st.markdown("- Otomatik veri temizliği ve süreye bağlı kayıt silme kapalıdır.\n- Yönetici ve öğretmen ekranlarında kayıt silme düğmesi yoktur.\n"
                    "- Verileri korumak için düzenli SQLite yedeği alınmalıdır.\n- Bu ayar, mevzuata uygun saklama-imha yükümlülüklerinin yerine geçmez.")
