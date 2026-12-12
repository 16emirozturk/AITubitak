"""Modern, çok sayfalı Kurucu raporu (PDF). Yalnızca toplu sayılar; kişisel bilgi, açıklama metni ve takip kodu YOK.

reportlab ile doğrudan çizim yapılır (grafikler ek paket gerektirmez). Yazı tipi seçimi mevcut PDF raporuyla aynıdır
(gelistirmeler._pdf_yazitiplerini_hazirla): Unicode yazı tipi yoksa seçilen dil korunur, karakterler sadeleşir."""
from __future__ import annotations

import math
from datetime import datetime
from io import BytesIO

import db
import gelistirmeler as gel

# Renk paleti (tek sistem): lacivert ana renk, mavi vurgu, öncelik renkleri
LACIVERT = "#17345B"; MAVI = "#2A5DA8"; ACIK_MAVI = "#3F8CCB"; ZEMIN = "#F3F6FB"; CIZGI = "#E3E8F0"
METIN = "#26354C"; SOLUK = "#6B7A90"
SEVIYE_RENK = {"Kırmızı": "#D64545", "Turuncu": "#F0883E", "Sarı": "#E9C46A", "Mavi": "#4C8DD6"}
RISK_RENK = ["#4CAF8E", "#F0B33E", "#D64545"]

TR = {
    "baslik": "Güvenli Okul", "alt": "Bildirim ve Takip Raporu", "okul": "Bozüyük Fen Lisesi",
    "uretim": "Oluşturulma", "donem": "Veri aralığı", "yok": "Henüz kayıt yok",
    "k_toplam": "Toplam bildirim", "k_acik": "Açık bildirim", "k_yuksek": "Açık yüksek riskli", "k_karantina": "Karantinada",
    "s2": "Genel görünüm", "s2_alt": "Bildirimlerin türü, önceliği ve risk dağılımı",
    "tur": "Olay türüne göre", "risk": "Risk dağılımı", "seviye": "Öncelik seviyesi", "ortam": "Ortama göre",
    "s3": "Zaman ve süreç", "s3_alt": "Bildirimlerin zaman içindeki seyri ve inceleme hızı",
    "gunluk": "Son 30 gün: günlük bildirim", "aylik": "Son 12 ay: aylık bildirim", "durum": "Durum dağılımı",
    "sure": "İnceleme süreleri", "ilk": "İlk incelemeye kadar (ortalama)", "bitis": "Sonuçlanmaya kadar (ortalama)",
    "saat": "saat", "olcum": "ölçüm", "veri_yok": "Henüz yeterli ölçüm yok",
    "s4": "Yöntem ve sınırlar", "s4_alt": "Bu rapor nasıl okunmalı",
    "ai": "Analiz yöntemi", "ai_y": "Yapay zekâ ile analiz", "ai_k": "Kural tabanlı analiz", "onleyici": "Önleyici çalışma sayısı",
    "notlar": [
        "Bu rapor yalnızca toplu sayılardan oluşur. Kişisel bilgi, olay açıklaması metni ve takip kodu rapora girmez.",
        "Risk puanı ve öncelik, karar verici değil <b>karar destek</b> sinyalidir. Her kaydı insan (rehber öğretmen/yönetici) değerlendirir.",
        "Bildirim sayısındaki artış zorbalığın arttığını değil, bildirme cesaretinin ve sistemin kullanımının arttığını da gösterebilir.",
        "Karantinaya alınan (spam sayılan) kayıtlar silinmez; yöneticiler tarafından geri alınabilir.",
        "Küçük sayılarda (çok az bildirim) yüzdeler yanıltıcı olabilir; yorum yaparken toplam sayıya birlikte bakın.",
    ],
    "gizli": "Gizlilik: yalnızca toplu veri", "sayfa": "Sayfa",
}
EN = {
    "baslik": "Güvenli Okul", "alt": "Reporting and Follow-up Report", "okul": "Bozüyük Science High School",
    "uretim": "Generated", "donem": "Data range", "yok": "No records yet",
    "k_toplam": "Total reports", "k_acik": "Open reports", "k_yuksek": "Open high-risk", "k_karantina": "In quarantine",
    "s2": "Overview", "s2_alt": "Report type, priority and risk distribution",
    "tur": "By incident type", "risk": "Risk distribution", "seviye": "Priority level", "ortam": "By location",
    "s3": "Time and process", "s3_alt": "How reports evolve over time and how fast they are reviewed",
    "gunluk": "Last 30 days: daily reports", "aylik": "Last 12 months: monthly reports", "durum": "Status distribution",
    "sure": "Review times", "ilk": "Time to first review (average)", "bitis": "Time to resolution (average)",
    "saat": "hours", "olcum": "measurements", "veri_yok": "Not enough measurements yet",
    "s4": "Method and limits", "s4_alt": "How to read this report",
    "ai": "Analysis method", "ai_y": "Analysed with AI", "ai_k": "Rule-based analysis", "onleyici": "Preventive activities",
    "notlar": [
        "This report contains aggregate counts only. No personal data, incident description text or tracking codes are included.",
        "Risk score and priority are <b>decision-support</b> signals, not decisions. A person (counsellor/administrator) reviews every record.",
        "A rise in report counts may mean greater willingness to report and use of the system, not necessarily more bullying.",
        "Quarantined (spam-flagged) records are never deleted; administrators can restore them.",
        "With very small numbers percentages can mislead; read them together with the totals.",
    ],
    "gizli": "Privacy: aggregate data only", "sayfa": "Page",
}


def _hex(c):
    from reportlab.lib.colors import HexColor
    return HexColor(c)


def modern_rapor(dil: str = "Türkçe", font_dizinleri=None) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import ParagraphStyle
    from i18n import translate as _ceviri

    dil = "English" if dil == "English" else "Türkçe"
    font, bold, shape, _uyari, etkin = gel._pdf_yazitiplerini_hazirla(dil, font_dizinleri)
    T = TR if etkin == "Türkçe" else EN
    ing = etkin != "Türkçe"

    def L(metin: str) -> str:
        return shape(_ceviri(metin, "English") if ing else metin)

    def S(metin: str) -> str:
        return shape(metin)

    st = db.istatistik_ozeti()
    ek = db.rapor_ek_ozet()
    onl = db.onleyici_ozeti().get("Toplam", 0)
    toplam = int(st.get("toplam", 0))
    sonuc = int(st.get("durum", {}).get("Sonuçlandırıldı", 0))
    acik = max(0, toplam - sonuc)
    W, H = A4
    M = 40
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(S(T["alt"])); c.setAuthor("Guvenli Okul"); c.setSubject("Aggregate report")
    sayfa_no = [0]

    def txt(x, y, t, size=10, f=None, col=METIN, align="l"):
        c.setFont(f or font, size); c.setFillColor(_hex(col))
        t = S(t)
        (c.drawString if align == "l" else c.drawRightString if align == "r" else c.drawCentredString)(x, y, t)

    def kart(x, y, w, h, r=12, dolgu="#FFFFFF", kenar=CIZGI):
        c.setFillColor(_hex(dolgu)); c.setStrokeColor(_hex(kenar)); c.setLineWidth(0.8)
        c.roundRect(x, y, w, h, r, stroke=1, fill=1)

    def ust_serit(baslik, alt):
        c.setFillColor(_hex(LACIVERT)); c.rect(0, H - 92, W, 92, stroke=0, fill=1)
        c.setFillColor(_hex(MAVI)); c.rect(W * 0.55, H - 92, W * 0.45, 92, stroke=0, fill=1)
        c.setFillColor(_hex(ACIK_MAVI)); c.rect(W * 0.82, H - 92, W * 0.18, 92, stroke=0, fill=1)
        txt(M, H - 50, baslik, 22, bold, "#FFFFFF")
        txt(M, H - 72, alt, 10, font, "#D5E3F5")

    def alt_bilgi():
        sayfa_no[0] += 1
        c.setStrokeColor(_hex(CIZGI)); c.setLineWidth(0.6); c.line(M, 36, W - M, 36)
        txt(M, 22, f"{T['baslik']} · {T['okul']}", 8, font, SOLUK)
        txt(W / 2, 22, T["gizli"], 8, font, SOLUK, "c")
        txt(W - M, 22, f"{T['sayfa']} {sayfa_no[0]}", 8, font, SOLUK, "r")

    def kpi(x, y, w, h, etiket, deger, renk=MAVI):
        kart(x, y, w, h)
        c.setFillColor(_hex(renk)); c.roundRect(x, y + 10, 4, h - 20, 2, stroke=0, fill=1)
        txt(x + 16, y + h - 24, etiket, 8.5, font, SOLUK)
        txt(x + 16, y + 16, str(deger), 24, bold, LACIVERT)

    def hbar(x, y, w, satirlar, renkler=None, satir_h=22, etiket_w=128):
        """Yatay çubuk grafik. satirlar: [(etiket, sayı)]. Dönüş: kullanılan yükseklik."""
        mx = max([v for _, v in satirlar] + [1])
        bar_w = w - etiket_w - 34
        for i, (e, v) in enumerate(satirlar):
            yy = y - i * satir_h
            txt(x, yy - 3, e if len(e) < 24 else e[:23] + "…", 8.5, font, METIN)
            c.setFillColor(_hex(ZEMIN)); c.roundRect(x + etiket_w, yy - 8, bar_w, 12, 6, stroke=0, fill=1)
            if v:
                c.setFillColor(_hex((renkler[i] if renkler else MAVI)))
                c.roundRect(x + etiket_w, yy - 8, max(12, bar_w * v / mx), 12, 6, stroke=0, fill=1)
            txt(x + w, yy - 3, str(v), 9, bold, LACIVERT, "r")
        return len(satirlar) * satir_h

    def donut(cx, cy, r, dilimler, renkler):
        top = sum(v for _, v in dilimler)
        if not top:
            c.setFillColor(_hex(ZEMIN)); c.circle(cx, cy, r, stroke=0, fill=1)
        else:
            aci = 90.0
            for (_, v), col in zip(dilimler, renkler):
                if not v:
                    continue
                ext = -360.0 * v / top
                c.setFillColor(_hex(col)); c.wedge(cx - r, cy - r, cx + r, cy + r, aci, ext, stroke=0, fill=1)
                aci += ext
        c.setFillColor(_hex("#FFFFFF")); c.circle(cx, cy, r * 0.6, stroke=0, fill=1)
        txt(cx, cy - 4, str(top), 17, bold, LACIVERT, "c")

    def sutun(x, y, w, h, seri, renk=MAVI, etiket_her=5):
        """Sütun grafik. seri: [(etiket, sayı)]."""
        mx = max([v for _, v in seri] + [1])
        n = len(seri)
        c.setStrokeColor(_hex(CIZGI)); c.setLineWidth(0.5)
        for k in range(0, 4):
            yy = y + h * k / 3
            c.line(x, yy, x + w, yy)
        txt(x - 4, y + h - 3, str(mx), 7, font, SOLUK, "r"); txt(x - 4, y - 3, "0", 7, font, SOLUK, "r")
        gap = 3
        bw = max(2, (w - gap * (n - 1)) / n)
        for i, (e, v) in enumerate(seri):
            bx = x + i * (bw + gap)
            bh = h * v / mx if mx else 0
            c.setFillColor(_hex(renk))
            if v:
                c.roundRect(bx, y, bw, max(2, bh), min(3, bw / 2), stroke=0, fill=1)
            if i % etiket_her == 0 or i == n - 1:
                txt(bx + bw / 2, y - 12, e, 6.5, font, SOLUK, "c")

    def lejant(x, y, ogeler):
        for i, (e, col) in enumerate(ogeler):
            yy = y - i * 15
            c.setFillColor(_hex(col)); c.roundRect(x, yy - 3, 9, 9, 3, stroke=0, fill=1)
            txt(x + 14, yy - 1, e, 8.5, font, METIN)

    # ---------------------------------------------------------------- sayfa 1: kapak
    c.setFillColor(_hex(LACIVERT)); c.rect(0, H * 0.38, W, H * 0.62, stroke=0, fill=1)
    for i, (frac, col) in enumerate(((0.52, MAVI), (0.74, ACIK_MAVI), (0.9, "#5FA8DC"))):
        c.setFillColor(_hex(col)); c.circle(W * frac, H * 0.9 - i * 40, 150 - i * 35, stroke=0, fill=1)
    c.setFillColor(_hex(LACIVERT))
    c.rect(0, H * 0.38, W, 6, stroke=0, fill=1)
    c.setFillColor(_hex("#FFFFFF")); c.roundRect(M, H * 0.66, 56, 56, 14, stroke=0, fill=1)
    # kalkan simgesi
    c.setFillColor(_hex(MAVI)); p = c.beginPath()
    sx, sy = M + 28, H * 0.66 + 28
    p.moveTo(sx, sy + 20); p.lineTo(sx + 16, sy + 13); p.lineTo(sx + 14, sy - 6); p.curveTo(sx + 11, sy - 15, sx + 4, sy - 19, sx, sy - 22)
    p.curveTo(sx - 4, sy - 19, sx - 11, sy - 15, sx - 14, sy - 6); p.lineTo(sx - 16, sy + 13); p.close()
    c.drawPath(p, stroke=0, fill=1)
    txt(M, H * 0.57, T["baslik"], 40, bold, "#FFFFFF")
    txt(M, H * 0.57 - 34, T["alt"], 20, font, "#D5E3F5")
    txt(M, H * 0.57 - 62, T["okul"], 12, font, "#9DBBE0")
    simdi = datetime.now(db.TZ).strftime("%d.%m.%Y %H:%M")
    aralik = (f"{ek['ilk_tarih']} – {ek['son_tarih']}" if ek["ilk_tarih"] else T["yok"])
    kart(M, H * 0.38 - 120, W - 2 * M, 96, 16)
    txt(M + 20, H * 0.38 - 52, T["donem"], 8.5, font, SOLUK); txt(M + 20, H * 0.38 - 70, aralik, 12, bold, LACIVERT)
    txt(W / 2 + 10, H * 0.38 - 52, T["uretim"], 8.5, font, SOLUK); txt(W / 2 + 10, H * 0.38 - 70, simdi, 12, bold, LACIVERT)
    w4 = (W - 2 * M - 3 * 10) / 4
    for i, (e, v, col) in enumerate(((T["k_toplam"], toplam, MAVI), (T["k_acik"], acik, "#F0883E"),
                                      (T["k_yuksek"], int(st.get("yuksek_risk_acik", 0)), "#D64545"),
                                      (T["k_karantina"], int(st.get("filtrelenen", 0)), SOLUK))):
        kpi(M + i * (w4 + 10), 150, w4, 70, e, v, col)
    txt(M, 100, T["notlar"][0].replace("<b>", "").replace("</b>", ""), 8.5, font, SOLUK)
    alt_bilgi(); c.showPage()

    # ---------------------------------------------------------------- sayfa 2: genel görünüm
    ust_serit(T["s2"], T["s2_alt"])
    y0 = H - 92 - 28
    kart(M, y0 - 210, W - 2 * M, 210)
    txt(M + 18, y0 - 24, T["tur"], 12, bold, LACIVERT)
    turler = [(L(k), int(v)) for k, v in st.get("tur", {}).items()]
    hbar(M + 18, y0 - 50, W - 2 * M - 36, turler, [MAVI] * len(turler), 24, 150)
    y1 = y0 - 210 - 16
    half = (W - 2 * M - 14) / 2
    kart(M, y1 - 200, half, 200)
    txt(M + 16, y1 - 24, T["risk"], 12, bold, LACIVERT)
    rd = [(L(k), int(v)) for k, v in st.get("risk_dagilimi", {}).items()]
    donut(M + 70, y1 - 112, 48, rd, RISK_RENK)
    lejant(M + 135, y1 - 82, [(f"{k}: {v}", col) for (k, v), col in zip(rd, RISK_RENK)])
    kart(M + half + 14, y1 - 200, half, 200)
    txt(M + half + 30, y1 - 24, T["seviye"], 12, bold, LACIVERT)
    sv = [(L(k), int(st.get("oncelik_seviyesi", {}).get(k, 0))) for k in ("Kırmızı", "Turuncu", "Sarı", "Mavi")]
    hbar(M + half + 30, y1 - 56, half - 32, sv, [SEVIYE_RENK[k] for k in ("Kırmızı", "Turuncu", "Sarı", "Mavi")], 30, 62)
    y2 = y1 - 200 - 16
    kart(M, y2 - 190, W - 2 * M, 190)
    txt(M + 18, y2 - 24, T["ortam"], 12, bold, LACIVERT)
    ort = [(L(k), v) for k, v in ek["ortam"].items()]
    hbar(M + 18, y2 - 50, W - 2 * M - 36, ort, [ACIK_MAVI] * len(ort), 22, 150)
    alt_bilgi(); c.showPage()

    # ---------------------------------------------------------------- sayfa 3: zaman ve süreç
    ust_serit(T["s3"], T["s3_alt"])
    y0 = H - 92 - 28
    kart(M, y0 - 200, W - 2 * M, 200)
    txt(M + 18, y0 - 24, T["gunluk"], 12, bold, LACIVERT)
    gun = {g: n for g, n in st.get("gunluk", [])}
    from datetime import timedelta
    bugun = datetime.now(db.TZ).date()
    seri = []
    for i in range(29, -1, -1):
        d = bugun - timedelta(days=i)
        seri.append((d.strftime("%d.%m"), int(gun.get(d.strftime("%Y-%m-%d"), 0))))
    sutun(M + 40, y0 - 168, W - 2 * M - 62, 110, seri, MAVI, 5)
    y1 = y0 - 200 - 16
    kart(M, y1 - 200, W - 2 * M, 200)
    txt(M + 18, y1 - 24, T["aylik"], 12, bold, LACIVERT)
    sutun(M + 40, y1 - 168, W - 2 * M - 62, 110, [(a[2:], v) for a, v in ek["aylik"]], ACIK_MAVI, 1)
    y2 = y1 - 200 - 16
    kart(M, y2 - 190, half, 190)
    txt(M + 16, y2 - 24, T["durum"], 12, bold, LACIVERT)
    dr = [(L(k), int(v)) for k, v in st.get("durum", {}).items()]
    hbar(M + 16, y2 - 54, half - 32, dr, [MAVI, ACIK_MAVI, "#F0883E", "#4CAF8E"], 28, 92)
    kart(M + half + 14, y2 - 190, half, 190)
    txt(M + half + 30, y2 - 24, T["sure"], 12, bold, LACIVERT)
    for i, (anahtar, e) in enumerate((("ilk_inceleme_saat", T["ilk"]), ("sonuclanma_saat", T["bitis"]))):
        o = st.get(anahtar, {})
        yy = y2 - 62 - i * 62
        txt(M + half + 30, yy, e, 8.5, font, SOLUK)
        if o.get("n") and o.get("ortalama") is not None:
            txt(M + half + 30, yy - 28, f"{o['ortalama']:.1f} {T['saat']}", 22, bold, LACIVERT)
            txt(M + half + 30, yy - 42, f"n = {o['n']} {T['olcum']}", 8, font, SOLUK)
        else:
            txt(M + half + 30, yy - 24, T["veri_yok"], 10, font, SOLUK)
    alt_bilgi(); c.showPage()

    # ---------------------------------------------------------------- sayfa 4: yöntem ve sınırlar
    ust_serit(T["s4"], T["s4_alt"])
    y0 = H - 92 - 28
    ai = int(st.get("ai_analizli", 0))
    w3 = (W - 2 * M - 20) / 3
    kpi(M, y0 - 70, w3, 70, T["ai_y"], ai, MAVI)
    kpi(M + w3 + 10, y0 - 70, w3, 70, T["ai_k"], max(0, toplam - ai), ACIK_MAVI)
    kpi(M + 2 * (w3 + 10), y0 - 70, w3, 70, T["onleyici"], int(onl), "#4CAF8E")
    stil = ParagraphStyle("n", fontName=font, fontSize=10, leading=15, textColor=_hex(METIN))
    yy = y0 - 70 - 28
    for nota in T["notlar"]:
        par = Paragraph("•&nbsp;&nbsp;" + S(nota), stil)
        _w, h = par.wrap(W - 2 * M - 36, 200)
        kart(M, yy - h - 18, W - 2 * M, h + 18, 10, ZEMIN, ZEMIN)
        par.drawOn(c, M + 18, yy - h - 9)
        yy -= h + 30
    alt_bilgi(); c.showPage()
    c.save()
    return buf.getvalue()
