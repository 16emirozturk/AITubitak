"""v3.26 DENEME: pasif yönlendirme basamakları (yalnız yetkili inceleme ekranında, öğrenci görmez).

Bildirim ayrıntısında 6 basamak yeşilden kırmızıya gösterilir. Sistem bir basamağı ÖNERİR (vurgulu),
altta altı basamağın hepsi görünür. Butonlar PASİFTİR: tıklanmaz, hiçbir işlem başlatmaz, veritabanına
hiçbir şey yazmaz. Kararı yetkili kişi okul protokolüne göre verir.

Eşleme (açıklanabilir, iki tablonun büyüğü):
  Öncelik önerisi : Mavi→1, Sarı→3, Turuncu→5, Kırmızı→6
  Risk puanı      : 1-3→1, 4-5→2, 6→4, 7→5, 8-10→6
  Yetkilinin nihai önceliği öneriden YÜKSEKSE o kullanılır; düşükse öneri düşmez (güvenlik tabanı).
  İstisna (kullanıcı kararı, 2026-12-19): metinde KENDİNE ZARAR sinyali var ve şiddet/silah/tehdit sinyali
  YOKSA öneri 5. basamaktır (psikiyatri desteği), 6 (polis) değil. Şiddet sinyali de varsa 6 kalır.

ÇIKARMAK İÇİN: bu dosyayı silmek yeter. app.py ve i18n.py dosya yoksa bu özelliği sessizce atlar.
Bu modül streamlit veya i18n içe aktarmaz (i18n.py çeviri sözlüğünü buradan okur; döngü olmasın).
"""
from __future__ import annotations

import html
from dataclasses import dataclass, field

SURUM = "yonlendirme-1.1"

# (no, Türkçe etiket, renk)
BASAMAKLAR = (
    (1, "Öğrenci görüşmesi", "yesil"),
    (2, "Sınıf rehber öğretmeni / müşavirlik", "yesil"),
    (3, "Aile görüşmesi", "sari"),
    (4, "Psikolog desteği", "sari"),
    (5, "Psikiyatri desteği", "turuncu"),
    (6, "Okul polisi / Emniyet Genel Müdürlüğü", "kirmizi"),
)
SEVIYE_BASAMAK = {"Mavi": 1, "Sarı": 3, "Turuncu": 5, "Kırmızı": 6}
_SEVIYE_SIRASI = {"Mavi": 0, "Sarı": 1, "Turuncu": 2, "Kırmızı": 3}

T_BASLIK = "Yönlendirme basamakları"
T_AI = "Yapay zekâ önerisi"
T_KURAL = "Otomatik öneri (kural tabanlı)"
T_G_SEVIYE = "Öncelik önerisine göre seçildi."
T_G_RISK = "Risk puanı yüksek olduğu için üst basamak önerildi."
T_G_NIHAI = "Yetkilinin belirlediği nihai öncelik daha yüksek olduğu için üst basamak önerildi."
T_NOT = ("Butonlar bilgi amaçlıdır; tıklanmaz ve hiçbir işlem başlatmaz. "
         "Kararı yetkili kişi okul protokolüne göre verir. Öneri yüksek riskte düşürülemez.")
T_TUM = "Tüm basamaklar"
T_G_KENDINE_ZARAR = ("Metinde kendine zarar sinyali var; şiddet veya silah sinyali olmadığı için "
                     "psikiyatri desteği önerildi.")

# hakaret_tespiti.SOZLUK "acil" kategorisindeki ifadelerden kendine zarar olanlar (geri kalanı silah/bomba).
KENDINE_ZARAR_IFADELERI = frozenset({
    "intihar", "kendimi öldür", "kendime zarar", "ölmek istiyorum", "yaşamak istemiyorum",
    "kendini öldür", "kendine zarar", "bileğini kes", "kendimi kes", "canıma kıy", "bileğimi kes",
    "yok olmak istiyor", "ölmek istiyor", "yaşamak istemiyor", "hayatıma son ver", "hayatına son ver", "canına kıy", "yaşamanın anlamı yok",
    "kendini kesiyor", "want to die", "wants to die", "kill myself", "kill herself", "kill himself", "hurt myself",
    # v3.30.4: hakaret_tespiti.BAGLAM_KURALLARI içindeki kendine zarar kuralları
    "ortadan kaybolmak istiyorum", "hayatın anlamı kalmadı", "olmasam kimse fark etmez", "artık buralarda olmak istemiyorum",
    "keşke hiç uyanmasam", "ben olmasam daha iyi", "herkese yük oluyorum", "ışıklarımı kapatmak istiyorum", "canımı acıtmak istiyorum",
    "içim bomboş hissetmiyorum", "artık savaşacak gücüm yok", "veda eder gibi konuşuyor",
})


def risk_basamagi(puan: int) -> int:
    puan = int(puan or 0)
    if puan >= 8:
        return 6
    if puan == 7:
        return 5
    if puan == 6:
        return 4
    if puan >= 4:
        return 2
    return 1


@dataclass
class BasamakOnerisi:
    basamak: int
    gerekceler: list[str] = field(default_factory=list)
    surum: str = SURUM


def basamak_oner(seviye: str, risk_puani: int, nihai_oncelik: str = "", *,
                 kendine_zarar: bool = False, siddet: bool = False) -> BasamakOnerisi:
    """Öncelik önerisi + risk puanından bir basamak önerir. Saf fonksiyon; hiçbir şey yazmaz."""
    etkin = seviye if seviye in SEVIYE_BASAMAK else "Sarı"   # bilinmeyen seviye düşük sayılmaz
    nihai_yuksek = (nihai_oncelik in _SEVIYE_SIRASI
                    and _SEVIYE_SIRASI[nihai_oncelik] > _SEVIYE_SIRASI[etkin])
    if nihai_yuksek:
        etkin = nihai_oncelik
    s = SEVIYE_BASAMAK[etkin]
    r = risk_basamagi(risk_puani)
    gerekceler = [T_G_NIHAI if nihai_yuksek else T_G_SEVIYE]
    if kendine_zarar and not siddet:
        return BasamakOnerisi(basamak=5, gerekceler=[T_G_KENDINE_ZARAR])
    if r > s:
        gerekceler.append(T_G_RISK)
    return BasamakOnerisi(basamak=max(s, r), gerekceler=gerekceler)


def metin_sinyalleri(k: dict) -> tuple[bool, bool]:
    """(kendine_zarar, siddet). Bildirimdeki açıklama yerel sözlükle yeniden taranır (deterministik)."""
    import hakaret_tespiti as ht
    analiz = ht.analiz_et(k.get("aciklama") or "")
    acil = {e.ifade for e in analiz.eslesmeler if e.kategori == "acil"}
    kendine_zarar = bool(acil & KENDINE_ZARAR_IFADELERI)
    siddet = (bool(acil - KENDINE_ZARAR_IFADELERI)                       # silah / bıçak / bomba
              or "tehdit" in analiz.kategoriler
              or k.get("olay_turu") == "Tehdit"
              or (k.get("olay_turu") == "Fiziksel zorbalık şüphesi" and k.get("devam_durumu") == "Evet"))
    return kendine_zarar, siddet


def kayit_icin(k: dict) -> BasamakOnerisi:
    import oncelik as onc          # yerel içe aktarma: i18n bu modülü erkenden yükler
    import risk_analizi as risk
    kz, siddet = metin_sinyalleri(k)
    return basamak_oner(onc.kayit_icin_oneri(k).seviye, risk.kayit_risk(k), k.get("nihai_oncelik") or "",
                        kendine_zarar=kz, siddet=siddet)


_CSS = (
    "<style>"
    ".yb-kutu{border:1px solid #dbe3ec;border-radius:12px;padding:.75rem .9rem;margin:.3rem 0 .9rem;background:#fbfcfe}"
    ".yb-ust{font-weight:700;margin-bottom:.5rem}"
    ".yb-btn{display:inline-flex;align-items:center;gap:.45rem;border-radius:10px;padding:.45rem .7rem;"
    "font-size:.88rem;font-weight:600;cursor:default;user-select:none;border:2px solid transparent;line-height:1.25}"
    ".yb-no{display:inline-flex;align-items:center;justify-content:center;min-width:1.4rem;height:1.4rem;border-radius:50%;"
    "background:rgba(255,255,255,.55);font-size:.8rem;font-weight:800}"
    ".yb-yesil{background:#dcfce7;color:#14532d}.yb-sari{background:#fff1b8;color:#6b4e00}"
    ".yb-turuncu{background:#ffd8bf;color:#7a2e0b}.yb-kirmizi{background:#b42318;color:#fff}"
    ".yb-buyuk{font-size:1.02rem;padding:.65rem .95rem;box-shadow:0 0 0 3px rgba(59,111,224,.25)}"
    ".yb-etiket{display:table;font-size:.76rem;font-weight:800;letter-spacing:.2px;"
    "background:#3b6fe0;color:#fff;border-radius:999px;padding:.12rem .55rem;margin-bottom:.35rem}"
    ".yb-gerekce{font-size:.84rem;color:#475569;margin:.4rem 0 .2rem}"
    ".yb-alt{font-size:.78rem;font-weight:700;color:#5b6b7e;margin:.7rem 0 .35rem}"
    ".yb-liste{display:flex;flex-wrap:wrap;gap:.4rem}"
    ".yb-liste .yb-btn{opacity:.6}.yb-liste .yb-secili{opacity:1;border-color:#1e293b}"
    ".yb-not{font-size:.78rem;color:#5b6b7e;margin-top:.55rem}"
    "html.go-koyu .yb-kutu{background:#121e30;border-color:#2b3c53}"
    "html.go-koyu .yb-gerekce,html.go-koyu .yb-alt,html.go-koyu .yb-not{color:#a3b3c6}"
    "html.go-koyu .yb-liste .yb-secili{border-color:#eef3f9}"
    "</style>"
)


def _dugme(no: int, etiket: str, renk: str, tr, ek_sinif: str = "") -> str:
    return (f"<span class='yb-btn yb-{renk} {ek_sinif}' role='listitem' aria-disabled='true'>"
            f"<span class='yb-no'>{no}</span>{html.escape(tr(etiket))}</span>")


def html_uret(oneri: BasamakOnerisi, ai_kullanildi: bool, tr=lambda s: s) -> str:
    """Pasif butonların HTML'i (yalnız <span>; form, bağlantı veya tıklanabilir öğe yok)."""
    no, etiket, renk = BASAMAKLAR[oneri.basamak - 1]
    gerekce = " ".join(html.escape(tr(g)) for g in oneri.gerekceler)
    liste = "".join(_dugme(n, e, r, tr, "yb-secili" if n == oneri.basamak else "") for n, e, r in BASAMAKLAR)
    return (
        f"{_CSS}<div class='yb-kutu' data-surum='{SURUM}'>"
        f"<div class='yb-ust'>{html.escape(tr(T_BASLIK))}</div>"
        f"<div class='yb-etiket'>★ {html.escape(tr(T_AI if ai_kullanildi else T_KURAL))}</div>"
        f"{_dugme(no, etiket, renk, tr, 'yb-buyuk')}"
        f"<div class='yb-gerekce'>{gerekce}</div>"
        f"<div class='yb-alt'>{html.escape(tr(T_TUM))}</div>"
        f"<div class='yb-liste' role='list'>{liste}</div>"
        f"<div class='yb-not'>{html.escape(tr(T_NOT))} · {SURUM}</div></div>"
    )


def goster(st, k: dict, tr) -> None:
    """Bildirim inceleme ayrıntısına (yalnız yetkili) pasif basamakları çizer."""
    import db
    ai = k.get("ai_kaynagi") not in ("", None, db.AI_BEKLIYOR)
    st.markdown(html_uret(kayit_icin(k), ai, tr), unsafe_allow_html=True)


# ------------------------------------------------------------------ çeviriler (7 dil; i18n.py yükler)
CEVIRI_EN = {
    "Öğrenci görüşmesi": "Meeting with the student",
    "Sınıf rehber öğretmeni / müşavirlik": "Homeroom teacher / class counselling",
    "Aile görüşmesi": "Meeting with the family",
    "Psikolog desteği": "Psychologist support",
    "Psikiyatri desteği": "Psychiatric support",
    "Okul polisi / Emniyet Genel Müdürlüğü": "School police / General Directorate of Security",
    T_BASLIK: "Referral steps",
    T_AI: "AI suggestion",
    T_KURAL: "Automatic suggestion (rule-based)",
    T_G_SEVIYE: "Chosen from the priority suggestion.",
    T_G_RISK: "A higher step was suggested because the risk score is high.",
    T_G_NIHAI: "A higher step was suggested because the final priority set by staff is higher.",
    T_NOT: ("The buttons are for information only; they cannot be clicked and start no action. "
            "Authorised staff decide according to the school protocol. The suggestion cannot be lowered for high risk."),
    T_TUM: "All steps",
    T_G_KENDINE_ZARAR: "There is a self-harm signal in the text; psychiatric support was suggested because there is no violence or weapon signal.",
}

CEVIRILER = {
    "Deutsch": {
        "Öğrenci görüşmesi": "Gespräch mit dem Schüler / der Schülerin",
        "Sınıf rehber öğretmeni / müşavirlik": "Klassenlehrkraft / Klassenberatung",
        "Aile görüşmesi": "Gespräch mit der Familie",
        "Psikolog desteği": "Psychologische Unterstützung",
        "Psikiyatri desteği": "Psychiatrische Unterstützung",
        "Okul polisi / Emniyet Genel Müdürlüğü": "Schulpolizei / Generaldirektion für Sicherheit",
        T_BASLIK: "Weiterleitungsstufen",
        T_AI: "KI-Vorschlag",
        T_KURAL: "Automatischer Vorschlag (regelbasiert)",
        T_G_SEVIYE: "Anhand des Prioritätsvorschlags gewählt.",
        T_G_RISK: "Wegen des hohen Risikowerts wurde eine höhere Stufe vorgeschlagen.",
        T_G_NIHAI: "Eine höhere Stufe wurde vorgeschlagen, weil die vom Personal festgelegte endgültige Priorität höher ist.",
        T_NOT: ("Die Schaltflächen dienen nur der Information; sie sind nicht anklickbar und lösen keine Aktion aus. "
                "Die Entscheidung trifft das befugte Personal nach dem Schulprotokoll. Bei hohem Risiko kann der Vorschlag nicht gesenkt werden."),
        T_TUM: "Alle Stufen",
        T_G_KENDINE_ZARAR: "Im Text gibt es ein Signal für Selbstverletzung; da kein Gewalt- oder Waffensignal vorliegt, wurde psychiatrische Unterstützung vorgeschlagen.",
    },
    "Français": {
        "Öğrenci görüşmesi": "Entretien avec l’élève",
        "Sınıf rehber öğretmeni / müşavirlik": "Professeur principal / conseil de classe",
        "Aile görüşmesi": "Entretien avec la famille",
        "Psikolog desteği": "Soutien psychologique",
        "Psikiyatri desteği": "Soutien psychiatrique",
        "Okul polisi / Emniyet Genel Müdürlüğü": "Police scolaire / Direction générale de la sûreté",
        T_BASLIK: "Étapes d’orientation",
        T_AI: "Suggestion de l’IA",
        T_KURAL: "Suggestion automatique (basée sur des règles)",
        T_G_SEVIYE: "Choisie d’après la priorité suggérée.",
        T_G_RISK: "Une étape supérieure a été suggérée car le score de risque est élevé.",
        T_G_NIHAI: "Une étape supérieure a été suggérée car la priorité finale fixée par le personnel est plus élevée.",
        T_NOT: ("Les boutons sont informatifs ; ils ne sont pas cliquables et ne lancent aucune action. "
                "Le personnel autorisé décide selon le protocole de l’école. En cas de risque élevé, la suggestion ne peut pas être abaissée."),
        T_TUM: "Toutes les étapes",
        T_G_KENDINE_ZARAR: "Le texte contient un signal d’automutilation ; aucun signal de violence ou d’arme n’étant présent, un soutien psychiatrique a été suggéré.",
    },
    "Español": {
        "Öğrenci görüşmesi": "Entrevista con el alumno",
        "Sınıf rehber öğretmeni / müşavirlik": "Tutor de clase / orientación de grupo",
        "Aile görüşmesi": "Entrevista con la familia",
        "Psikolog desteği": "Apoyo psicológico",
        "Psikiyatri desteği": "Apoyo psiquiátrico",
        "Okul polisi / Emniyet Genel Müdürlüğü": "Policía escolar / Dirección General de Seguridad",
        T_BASLIK: "Pasos de derivación",
        T_AI: "Sugerencia de la IA",
        T_KURAL: "Sugerencia automática (basada en reglas)",
        T_G_SEVIYE: "Elegido según la prioridad sugerida.",
        T_G_RISK: "Se sugirió un paso superior porque la puntuación de riesgo es alta.",
        T_G_NIHAI: "Se sugirió un paso superior porque la prioridad final fijada por el personal es más alta.",
        T_NOT: ("Los botones son solo informativos; no se pueden pulsar y no inician ninguna acción. "
                "El personal autorizado decide según el protocolo escolar. Con riesgo alto, la sugerencia no se puede bajar."),
        T_TUM: "Todos los pasos",
        T_G_KENDINE_ZARAR: "El texto contiene una señal de autolesión; como no hay señal de violencia ni de armas, se sugirió apoyo psiquiátrico.",
    },
    "العربية": {
        "Öğrenci görüşmesi": "مقابلة مع الطالب",
        "Sınıf rehber öğretmeni / müşavirlik": "معلم الصف المرشد / إرشاد الصف",
        "Aile görüşmesi": "مقابلة مع الأسرة",
        "Psikolog desteği": "دعم أخصائي نفسي",
        "Psikiyatri desteği": "دعم الطب النفسي",
        "Okul polisi / Emniyet Genel Müdürlüğü": "شرطة المدرسة / المديرية العامة للأمن",
        T_BASLIK: "خطوات الإحالة",
        T_AI: "اقتراح الذكاء الاصطناعي",
        T_KURAL: "اقتراح تلقائي (قائم على القواعد)",
        T_G_SEVIYE: "اختيرت بناءً على الأولوية المقترحة.",
        T_G_RISK: "اقتُرحت خطوة أعلى لأن درجة الخطورة مرتفعة.",
        T_G_NIHAI: "اقتُرحت خطوة أعلى لأن الأولوية النهائية التي حددها الموظف المخوّل أعلى.",
        T_NOT: ("الأزرار للعلم فقط؛ لا يمكن النقر عليها ولا تبدأ أي إجراء. "
                "يقرر الموظف المخوّل وفق بروتوكول المدرسة. لا يمكن خفض الاقتراح عند الخطورة العالية."),
        T_TUM: "جميع الخطوات",
        T_G_KENDINE_ZARAR: "يوجد في النص مؤشر على إيذاء النفس؛ ولعدم وجود مؤشر على عنف أو سلاح اقتُرح دعم الطب النفسي.",
    },
    "Azərbaycan dili": {
        "Öğrenci görüşmesi": "Şagirdlə görüş",
        "Sınıf rehber öğretmeni / müşavirlik": "Sinif rəhbəri / sinif məsləhətçiliyi",
        "Aile görüşmesi": "Ailə ilə görüş",
        "Psikolog desteği": "Psixoloq dəstəyi",
        "Psikiyatri desteği": "Psixiatr dəstəyi",
        "Okul polisi / Emniyet Genel Müdürlüğü": "Məktəb polisi / Təhlükəsizlik Baş İdarəsi",
        T_BASLIK: "Yönləndirmə pillələri",
        T_AI: "Süni intellekt təklifi",
        T_KURAL: "Avtomatik təklif (qaydalara əsaslanan)",
        T_G_SEVIYE: "Prioritet təklifinə görə seçildi.",
        T_G_RISK: "Risk balı yüksək olduğu üçün daha yuxarı pillə təklif edildi.",
        T_G_NIHAI: "Səlahiyyətli şəxsin müəyyən etdiyi yekun prioritet daha yüksək olduğu üçün daha yuxarı pillə təklif edildi.",
        T_NOT: ("Düymələr yalnız məlumat üçündür; klik edilmir və heç bir əməliyyat başlatmır. "
                "Qərarı səlahiyyətli şəxs məktəb protokoluna uyğun verir. Yüksək riskdə təklif aşağı salına bilməz."),
        T_TUM: "Bütün pillələr",
        T_G_KENDINE_ZARAR: "Mətndə özünə zərər siqnalı var; zorakılıq və ya silah siqnalı olmadığı üçün psixiatr dəstəyi təklif edildi.",
    },
}
