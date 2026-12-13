"""Gönüllü katılım ve veli onam formu (A4 PDF). Yalnızca boş form üretir: hiçbir veri toplamaz/kaydetmez.

Yasal dayanağı belirsiz her ifade [köşeli parantezle] boş bırakılır; resmî kullanım için MEB izni ve okul yönetimi/hukuk
danışmanı onayı gerekir. Türkçe ve İngilizce sürüm vardır (diğer arayüz dilleri İngilizce formu indirir).
"""
from __future__ import annotations

from html import escape
from io import BytesIO

LACIVERT = "#1b3554"
MAVI = "#315f96"
GRI = "#5b6b7e"

YAS_KUCUK = "18 yaşından küçük"
YAS_BUYUK = "18 yaş ve üzeri"

_PROJE_TR = "Akran Zorbalığına Karşı Anonim Bildirim, Yapay Zekâ Destekli Risk Önceliklendirme ve Okul Yönetimi Paneli: Güvenli Okul"
_PROJE_EN = "Anonymous Reporting Against Peer Bullying, AI-Assisted Risk Prioritisation and a School Management Panel: Güvenli Okul"

METIN = {
    "Türkçe": {
        "okul": "BOZÜYÜK FEN LİSESİ",
        "baslik": "GÖNÜLLÜ KATILIM VE VELİ ONAM FORMU",
        "alt": "Araştırma katılımcı bilgilendirme ve onam formu",
        "bilgi": [
            ("Proje adı", _PROJE_TR),
            ("Proje yürütücüleri (öğrenciler)", "[Ad Soyad]   [Ad Soyad]"),
            ("Danışman öğretmen", "[Ad Soyad]"),
            ("Uygulama yeri", "Bozüyük Fen Lisesi"),
            ("Uygulama tarihleri", "[__ / __ / ____ – __ / __ / ____]"),
            ("MEB Araştırma Uygulama İzni", "Tarih: [__ / __ / ____]   Sayı: [__________]"),
        ],
        "giris": "Değerli katılımcı ve sayın veli/yasal temsilci, aşağıdaki bilgileri dikkatle okuyunuz. Sorularınız için bu formun "
                 "sonunda yazılı danışman öğretmenle iletişime geçebilirsiniz. Katılım için imzanızı yalnızca tüm maddeleri "
                 "okuyup anladıktan sonra atınız.",
        "maddeler": [
            ("Araştırmanın amacı ve kapsamı",
             "Bu çalışmada, akran zorbalığına karşı geliştirilen anonim bildirim platformunun (Güvenli Okul) kullanılabilirliği ve "
             "kural tabanlı risk sinyalinin bildirimleri önceliklendirmedeki yararı değerlendirilmektedir. Çalışma bir TÜBİTAK 2204-A "
             "lise öğrencileri araştırma projesi kapsamında yürütülmektedir."),
            ("Katılımdan beklenenler",
             "Platformu kurgusal deneme senaryolarıyla kullanmanız ve yaklaşık [__] dakika süren kısa bir anketi yanıtlamanız "
             "istenecektir. Gerçek bir zorbalık olayını bildirmeniz beklenmez; denemede gerçek kişi veya olay içermeyen senaryolar kullanılır."),
            ("Gönüllülük ve ayrılma hakkı",
             "Katılım tamamen gönüllüdür. Katılmamak ya da istediğiniz zaman, gerekçe göstermeden çalışmadan ayrılmak size herhangi bir "
             "olumsuz sonuç doğurmaz; ders notlarınızı veya okulla ilişkinizi etkilemez."),
            ("Toplanan veriler ve gizlilik",
             "Anket ve platform kullanımı sırasında ad, soyad, T.C. kimlik numarası, telefon, e-posta veya IP adresi toplanmaz. "
             "Yanıtlar kimliksiz olarak ve toplu istatistik biçiminde değerlendirilir. Lütfen formlara gerçek kişileri tanıtan bilgi yazmayınız. "
             "Bu onam formu, anket yanıtlarından ayrı saklanır; imzanız yanıtlarınızla eşleştirilmez."),
            ("Verilerin saklanması ve paylaşımı",
             "Veriler yalnızca araştırma ekibi ve yetkili okul personeli tarafından görülür. Sonuçlar proje raporunda yalnızca toplu "
             "sayılarla paylaşılır. Saklama süresi: [okul yönetimi ve hukuk danışmanı tarafından belirlenecek süre yazılacaktır]."),
            ("Olası riskler ve destek",
             "Zorbalık konusu bazı öğrencileri üzebilir. Rahatsızlık hissederseniz çalışmayı bırakabilir ve okul rehberlik servisinden "
             "destek isteyebilirsiniz. Acil bir tehlike durumunda 112 Acil Çağrı Merkezi aranmalıdır. Bu çalışma rehberlik hizmetinin yerini almaz."),
            ("Kişisel verilerin korunması (aydınlatma)",
             "Bu form üzerinde yer alan ad-soyad, sınıf ve imza bilgileri yalnızca gönüllü katılımın ve velinin bilgilendirilmesinin "
             "belgelenmesi amacıyla, 6698 sayılı Kişisel Verilerin Korunması Kanunu kapsamında işlenir. Veri sorumlusu: Bozüyük Fen Lisesi "
             "[yetkili kişi/birim]. Hukuki sebep: [hukuk danışmanı tarafından belirlenecektir]. Saklama süresi: [süre]. Kanunun 11. maddesinde "
             "sayılan haklarınız için şu adrese başvurabilirsiniz: [KVKK iletişim adresi]."),
            ("İletişim",
             "Danışman öğretmen: [Ad Soyad]   Telefon / e-posta: [__________________]"),
        ],
        "onam_baslik": "ONAM BEYANI",
        "ogrenci_baslik_kucuk": "A. Öğrenci (katılımcı) beyanı",
        "ogrenci_baslik_buyuk": "Katılımcının kendi onamı (18 yaş ve üzeri)",
        "ogrenci_maddeler": [
            "Yukarıdaki bilgileri okudum ve anladım; sorularıma yanıt aldım.",
            "Katılımın gönüllü olduğunu, istediğim zaman gerekçe göstermeden ayrılabileceğimi biliyorum.",
            "Bu çalışmaya gönüllü olarak katılmayı kabul ediyorum.",
        ],
        "veli_baslik": "B. Veli / yasal temsilci izni (18 yaşından küçük katılımcılar için)",
        "veli_maddeler": [
            "Yukarıdaki bilgileri okudum ve anladım; çocuğumun katılımının gönüllü olduğunu biliyorum.",
            "Çocuğumun bu çalışmaya katılmasına izin veriyorum.",
            "Çocuğumun istediği zaman ve gerekçe göstermeden çalışmadan ayrılabileceğini biliyorum.",
        ],
        "alanlar_ogr": ("Ad Soyad", "Sınıf / Şube", "Tarih", "İmza"),
        "alanlar_veli": ("Veli / yasal temsilci Ad Soyad", "Yakınlık derecesi", "Tarih", "İmza"),
        "yas_notu_kucuk": "Katılımcı 18 yaşından küçüktür: bölüm A ve B birlikte doldurulmalıdır.",
        "yas_notu_buyuk": "Katılımcı 18 yaşını doldurmuştur: veli izni gerekmez; yalnızca kendi onamı yeterlidir.",
        "not": "Köşeli parantezli alanlar okul/danışman öğretmen tarafından doldurulmalıdır. Bu formun resmî olarak kullanılabilmesi için MEB "
               "Araştırma Uygulama İzni ve okul yönetiminin onayı gerekir. İmzalı form okulda, anket yanıtlarından ayrı saklanır; "
               "Güvenli Okul uygulamasına yüklenmez.",
        "sayfa": "Sayfa",
        "alt_bilgi": "Güvenli Okul · Gönüllü Katılım ve Veli Onam Formu",
    },
    "English": {
        "okul": "BOZÜYÜK SCIENCE HIGH SCHOOL",
        "baslik": "VOLUNTARY PARTICIPATION AND PARENTAL CONSENT FORM",
        "alt": "Research participant information and consent form",
        "bilgi": [
            ("Project title", _PROJE_EN),
            ("Project team (students)", "[Full name]   [Full name]"),
            ("Advisor teacher", "[Full name]"),
            ("Place of study", "Bozüyük Science High School"),
            ("Study dates", "[__ / __ / ____ – __ / __ / ____]"),
            ("Ministry research permit", "Date: [__ / __ / ____]   Number: [__________]"),
        ],
        "giris": "Dear participant and parent/legal guardian, please read the information below carefully. You may contact the advisor "
                 "teacher named at the end of this form with any question. Sign only after you have read and understood every item.",
        "maddeler": [
            ("Purpose and scope of the study",
             "This study evaluates the usability of an anonymous reporting platform built against peer bullying (Güvenli Okul) and how "
             "useful its rule-based risk signal is for prioritising reports. It is carried out within a TÜBİTAK 2204-A high school "
             "student research project."),
            ("What participation involves",
             "You will be asked to use the platform with fictional test scenarios and to answer a short questionnaire of about [__] minutes. "
             "You are not expected to report a real bullying incident; the test uses scenarios that contain no real person or event."),
            ("Voluntariness and the right to withdraw",
             "Participation is entirely voluntary. Declining, or withdrawing at any time without giving a reason, has no negative "
             "consequence for you; it does not affect your grades or your relationship with the school."),
            ("Data collected and confidentiality",
             "No first name, surname, national ID number, phone number, e-mail or IP address is collected during the questionnaire or the "
             "platform use. Responses are evaluated without identity and as aggregate statistics. Please do not write information that "
             "identifies real people. This consent form is stored separately from the questionnaire responses; your signature is not "
             "matched to your answers."),
            ("Storage and sharing of data",
             "Data is seen only by the research team and authorised school staff. Results are shared in the project report only as aggregate "
             "figures. Retention period: [to be set by the school administration and legal counsel]."),
            ("Possible risks and support",
             "The topic of bullying may upset some students. If you feel uncomfortable you may stop and ask the school guidance service for "
             "support. In an emergency call 112. This study does not replace guidance services."),
            ("Protection of personal data (privacy notice)",
             "The name, class and signature on this form are processed only to document voluntary participation and the parent's information, "
             "under Law No. 6698 on the Protection of Personal Data. Data controller: Bozüyük Science High School [responsible person/unit]. "
             "Legal basis: [to be determined by legal counsel]. Retention period: [period]. For the rights listed in Article 11 of the Law you "
             "may apply to: [data protection contact address]."),
            ("Contact", "Advisor teacher: [Full name]   Phone / e-mail: [__________________]"),
        ],
        "onam_baslik": "CONSENT STATEMENT",
        "ogrenci_baslik_kucuk": "A. Student (participant) statement",
        "ogrenci_baslik_buyuk": "Participant's own consent (aged 18 or over)",
        "ogrenci_maddeler": [
            "I have read and understood the information above and my questions have been answered.",
            "I know that participation is voluntary and that I may withdraw at any time without giving a reason.",
            "I agree to take part in this study voluntarily.",
        ],
        "veli_baslik": "B. Parent / legal guardian permission (for participants under 18)",
        "veli_maddeler": [
            "I have read and understood the information above and I know that my child's participation is voluntary.",
            "I give permission for my child to take part in this study.",
            "I know that my child may withdraw at any time without giving a reason.",
        ],
        "alanlar_ogr": ("Full name", "Class / Section", "Date", "Signature"),
        "alanlar_veli": ("Parent / legal guardian full name", "Relationship", "Date", "Signature"),
        "yas_notu_kucuk": "The participant is under 18: sections A and B must be completed together.",
        "yas_notu_buyuk": "The participant is 18 or over: parental permission is not required; their own consent is sufficient.",
        "not": "Fields in square brackets must be completed by the school/advisor teacher. For official use the Ministry research permit and "
               "the school administration's approval are required. The signed form is kept at school, separately from questionnaire "
               "responses; it is not uploaded to the Güvenli Okul application.",
        "sayfa": "Page",
        "alt_bilgi": "Güvenli Okul · Voluntary Participation and Parental Consent Form",
    },
}


def dil_sec(arayuz_dili: str) -> str:
    """Arayüz dili Türkçe ise Türkçe form, aksi halde İngilizce form (diğer diller için İngilizce yedek)."""
    return "Türkçe" if arayuz_dili == "Türkçe" else "English"


def dosya_adi(form_dili: str, yas_grubu: str) -> str:
    ek = "18_alti" if yas_grubu == YAS_KUCUK else "18_ustu"
    return (f"onam_formu_{ek}.pdf" if form_dili == "Türkçe" else f"consent_form_{ek.replace('alti', 'under').replace('ustu', 'over')}.pdf")


def onam_formu_pdf(yas_grubu: str = YAS_KUCUK, arayuz_dili: str = "Türkçe", font_dizinleri=None) -> bytes:
    """Boş, doldurulup imzalanacak A4 onam formu PDF'i. yas_grubu: YAS_KUCUK (öğrenci + veli) | YAS_BUYUK (yalnızca öğrenci)."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas as _canvas
    from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    import gelistirmeler

    if yas_grubu not in (YAS_KUCUK, YAS_BUYUK):
        raise ValueError("Geçersiz yaş grubu.")
    dil = dil_sec(arayuz_dili)
    font, kalin, sekil, _uyari, etkin = gelistirmeler._pdf_yazitiplerini_hazirla(dil, font_dizinleri)
    m = METIN[dil]
    kucuk = yas_grubu == YAS_KUCUK

    def P(t: str) -> str:
        return escape(sekil(t))

    s_govde = ParagraphStyle("g", fontName=font, fontSize=9.6, leading=13.4, alignment=TA_JUSTIFY, textColor=colors.HexColor("#1d2b3d"))
    s_baslik = ParagraphStyle("b", fontName=kalin, fontSize=15.5, leading=19, alignment=TA_CENTER, textColor=colors.HexColor(LACIVERT))
    s_alt = ParagraphStyle("a", fontName=font, fontSize=9.5, leading=12.5, alignment=TA_CENTER, textColor=colors.HexColor(GRI))
    s_madde = ParagraphStyle("m", fontName=kalin, fontSize=10.4, leading=13.5, textColor=colors.HexColor(LACIVERT), spaceBefore=7, spaceAfter=2)
    s_etiket = ParagraphStyle("e", fontName=kalin, fontSize=8.6, leading=11, textColor=colors.HexColor(GRI))
    s_deger = ParagraphStyle("d", fontName=font, fontSize=9.2, leading=12, textColor=colors.HexColor("#1d2b3d"))
    s_kucuk = ParagraphStyle("k", fontName=font, fontSize=8.2, leading=11, alignment=TA_JUSTIFY, textColor=colors.HexColor(GRI))
    s_bolum = ParagraphStyle("bo", fontName=kalin, fontSize=11, leading=14, textColor=colors.white)

    class Kutu(Flowable):
        """Çizilmiş boş onay kutusu (yazı tipine bağlı değil)."""
        def __init__(self, boyut=4.2 * mm):
            super().__init__(); self.boyut = boyut; self.width = boyut; self.height = boyut
        def draw(self):
            self.canv.setStrokeColor(colors.HexColor(LACIVERT)); self.canv.setLineWidth(1)
            self.canv.rect(0, 0, self.boyut, self.boyut, stroke=1, fill=0)

    govde = []
    govde.append(Spacer(1, 4 * mm))
    govde.append(Paragraph(P(m["baslik"]), s_baslik))
    govde.append(Paragraph(P(m["alt"]), s_alt))
    govde.append(Spacer(1, 4 * mm))

    bilgi = [[Paragraph(P(e), s_etiket), Paragraph(P(d), s_deger)] for e, d in m["bilgi"]]
    t = Table(bilgi, colWidths=[52 * mm, 118 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2f7")),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#b9c4d2")), ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d5dce6")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
    govde.append(t)
    govde.append(Spacer(1, 4 * mm))
    govde.append(Paragraph(P(m["giris"]), s_govde))
    for i, (bas, metin) in enumerate(m["maddeler"], 1):
        govde.append(KeepTogether([Paragraph(f"{i}. {P(bas)}", s_madde), Paragraph(P(metin), s_govde)]))

    # ---- imza sayfası
    def bolum_baslik(metin):
        tb = Table([[Paragraph(P(metin), s_bolum)]], colWidths=[170 * mm])
        tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(LACIVERT)), ("TOPPADDING", (0, 0), (-1, -1), 5),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
        return tb

    def onay_satirlari(maddeler):
        satir = [[Kutu(), Paragraph(P(x), s_govde)] for x in maddeler]
        tb = Table(satir, colWidths=[9 * mm, 161 * mm])
        tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                                ("LEFTPADDING", (0, 0), (0, -1), 2)]))
        return tb

    def imza_tablosu(alanlar):
        ad, sinif, tarih, imza = alanlar
        veri = [[Paragraph(P(ad), s_etiket), Paragraph(P(sinif), s_etiket), Paragraph(P(tarih), s_etiket), Paragraph(P(imza), s_etiket)],
                ["", "", "", ""]]
        tb = Table(veri, colWidths=[62 * mm, 38 * mm, 28 * mm, 42 * mm], rowHeights=[8 * mm, 17 * mm])
        tb.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#8fa0b5")), ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#b9c4d2")),
                                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")), ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
        return tb

    blok = [Spacer(1, 5 * mm), Paragraph(P(m["onam_baslik"]), s_baslik), Spacer(1, 2 * mm),
            Paragraph(P(m["yas_notu_kucuk"] if kucuk else m["yas_notu_buyuk"]), s_alt), Spacer(1, 4 * mm)]
    ogr = [bolum_baslik(m["ogrenci_baslik_kucuk"] if kucuk else m["ogrenci_baslik_buyuk"]), Spacer(1, 2 * mm),
           onay_satirlari(m["ogrenci_maddeler"]), Spacer(1, 3 * mm), imza_tablosu(m["alanlar_ogr"])]
    govde.append(KeepTogether(blok + ogr))
    if kucuk:
        govde.append(Spacer(1, 7 * mm))
        govde.append(KeepTogether([bolum_baslik(m["veli_baslik"]), Spacer(1, 2 * mm), onay_satirlari(m["veli_maddeler"]),
                                   Spacer(1, 3 * mm), imza_tablosu(m["alanlar_veli"])]))
    govde.append(Spacer(1, 7 * mm))
    govde.append(Paragraph(P(m["not"]), s_kucuk))

    class NumaraliTuval(_canvas.Canvas):
        def __init__(self, *a, **k):
            super().__init__(*a, **k); self._sayfalar = []
        def showPage(self):
            self._sayfalar.append(dict(self.__dict__)); self._startPage()
        def save(self):
            toplam = len(self._sayfalar)
            for durum in self._sayfalar:
                self.__dict__.update(durum); self._cerceve(toplam); super().showPage()
            super().save()
        def _cerceve(self, toplam):
            w, h = A4
            self.setFillColor(colors.HexColor(LACIVERT)); self.rect(0, h - 17 * mm, w, 17 * mm, stroke=0, fill=1)
            self.setFillColor(colors.HexColor("#f2b134")); self.rect(0, h - 18.2 * mm, w, 1.2 * mm, stroke=0, fill=1)
            self.setFillColor(colors.white); self.setFont(kalin, 11.5); self.drawString(20 * mm, h - 10.8 * mm, sekil(m["okul"]))
            self.setFont(font, 8.4); self.drawRightString(w - 20 * mm, h - 10.8 * mm, sekil("Güvenli Okul"))
            self.setStrokeColor(colors.HexColor("#b9c4d2")); self.setLineWidth(0.6); self.line(20 * mm, 14 * mm, w - 20 * mm, 14 * mm)
            self.setFillColor(colors.HexColor(GRI)); self.setFont(font, 8)
            self.drawString(20 * mm, 9.5 * mm, sekil(m["alt_bilgi"]))
            self.drawRightString(w - 20 * mm, 9.5 * mm, f"{sekil(m['sayfa'])} {self._pageNumber} / {toplam}")

    tampon = BytesIO()
    doc = SimpleDocTemplate(tampon, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=24 * mm, bottomMargin=19 * mm,
                            title=m["baslik"].title() if etkin != "Türkçe" else m["baslik"], author="Güvenli Okul",
                            subject=m["alt"])
    doc.build(govde, canvasmaker=NumaraliTuval)
    return tampon.getvalue()
