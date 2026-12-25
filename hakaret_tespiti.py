"""Kural tabanlı ifade işaretleme yardımcısı (sürüm 2).

ÖNEMLİ SINIRLAR
- Makine öğrenmesi KULLANMAZ; sözlük + düzenli ifade eşleştirmesidir.
- Niyeti, bağlamı, ironiyi ve kişiler arası ilişkiyi anlayamaz.
- Çıktı yalnızca "insan incelemesi için öncelik sinyali"dir; kanıt veya karar değildir.
- Sözlük küçük ve örnek niteliğindedir; gerçek kullanım için uzman (okul psikolojik
  danışmanı / dilbilimci) denetiminde genişletilip yeniden değerlendirilmelidir.

v1'e göre iyileştirmeler
- Türkçe'ye özgü küçük harf dönüşümü (İ/I, ı/i) ve ASCII katlama: "GERİZEKALI",
  "gerizekalı" ve "gerizekali" aynı biçime iner (v1'de "gerizekalı" kaçırılıyordu).
- Kelime başı sınırı + ek toleransı: "aptallık" yakalanır, kelime ortasındaki
  rastlantısal eşleşmeler yakalanmaz.
- Gizlemeye karşı dayanıklılık: harf tekrarı (aptaaal), ayraç (a.p.t.a.l), rakamla
  yazım (4ptal, ger1zekal1).
- Kategori (hakaret / fiziksel / tehdit / dışlama / dijital / acil) ve öncelik sinyali.
- Bağlam uyarıları (aktarma, olumsuzlama, şaka) — eşleşmeyi silmez, insana not düşer.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

SURUM = "2.1"
MAKS_METIN_UZUNLUGU = 10_000

ONCELIKLER = ("Sinyal yok", "Düşük", "Orta", "Yüksek", "Acil")

# (kategori, ifade, ağırlık 1-4). İfadeler doğru Türkçe yazımla tutulur; eşleştirme
# sırasında katlanır. Sondaki kısım ek alabilir ("seni öldür" -> "seni öldüreceğim").
SOZLUK: tuple[tuple[str, str, int], ...] = (
    # --- hakaret / alay
    ("hakaret", "aptal", 1), ("hakaret", "salak", 1), ("hakaret", "gerizekalı", 1),
    ("hakaret", "geri zekalı", 1), ("hakaret", "ahmak", 1), ("hakaret", "beyinsiz", 1),
    ("hakaret", "dangalak", 1), ("hakaret", "budala", 1), ("hakaret", "mankafa", 1),
    ("hakaret", "ezik", 1), ("hakaret", "pislik", 1), ("hakaret", "defol", 1),
    ("hakaret", "şişko", 1), ("hakaret", "çirkin", 1),
    ("hakaret", "şerefsiz", 2), ("hakaret", "aşağılık", 2), ("hakaret", "iğrenç", 2),
    ("hakaret", "değersizsin", 2), ("hakaret", "hiçbir işe yaramazsın", 2),
    # v3.29: olmuş olayı anlatan (geçmiş/şimdiki zamanlı) ifadeler
    ("hakaret", "lakap tak", 2), ("hakaret", "isim tak", 1), ("hakaret", "alay ed", 2), ("hakaret", "alay et", 2),
    ("hakaret", "dalga geç", 2), ("hakaret", "küfür ed", 2), ("hakaret", "küfür et", 2), ("hakaret", "küfret", 2),
    # --- fiziksel şiddet (olmuş olay; tehdit değildir)
    ("fiziksel", "dövdü", 3), ("fiziksel", "dövüyor", 3), ("fiziksel", "dövmüş", 3), ("fiziksel", "dövüldü", 3),
    ("fiziksel", "döverler", 3), ("fiziksel", "dayak at", 3), ("fiziksel", "dayak ye", 3),
    ("fiziksel", "bana vurdu", 3), ("fiziksel", "bana vuruyor", 3), ("fiziksel", "bize vurdu", 3),
    ("fiziksel", "bize vuruyor", 3), ("fiziksel", "ona vurdu", 3), ("fiziksel", "ona vuruyor", 3), ("fiziksel", "vurdular", 3),
    ("fiziksel", "vuruyorlar", 3), ("fiziksel", "tekme at", 3), ("fiziksel", "tekmele", 3),
    ("fiziksel", "tokat at", 3), ("fiziksel", "tokatla", 3), ("fiziksel", "yumruk at", 3), ("fiziksel", "yumrukla", 3),
    ("fiziksel", "itekle", 2), ("fiziksel", "ittiler", 2), ("fiziksel", "itiyorlar", 2), ("fiziksel", "beni itti", 2),
    ("fiziksel", "saçımı çek", 3), ("fiziksel", "tükürdü", 2), ("fiziksel", "tükürüyor", 2),
    ("fiziksel", "boğazımı sık", 3), ("fiziksel", "üstüme yürü", 2), ("fiziksel", "üzerime yürü", 2),
    # --- dışlama
    ("dışlama", "dışladı", 2), ("dışlama", "dışlıyor", 2), ("dışlama", "dışlan", 2), ("dışlama", "yalnız bırak", 2),
    ("dışlama", "kimse benimle", 2), ("dışlama", "benimle konuşmuyor", 2), ("dışlama", "oyuna almıyor", 2),
    ("dışlama", "kimse seninle", 2), ("dışlama", "kimse onunla", 2),
    ("dışlama", "seninle oynamayız", 2), ("dışlama", "seninle oynamayacağız", 2),
    ("dışlama", "onunla konuşma", 2), ("dışlama", "grubumuza alma", 2),
    ("dışlama", "gruba almay", 2), ("dışlama", "aramıza alma", 2),
    ("dışlama", "kimse seni sevmiyor", 2), ("dışlama", "kimse seni istemiyor", 2),
    # --- tehdit
    ("tehdit", "seni döv", 3), ("tehdit", "döverim", 3), ("tehdit", "döveceğ", 3), ("tehdit", "dövecek", 3),
    ("tehdit", "öldürürüm", 3), ("tehdit", "öldüreceğ", 3), ("tehdit", "öldürecek", 3),
    ("tehdit", "seni öldür", 3), ("tehdit", "seni bitir", 3), ("tehdit", "seni mahvet", 3),
    ("tehdit", "seni pişman ed", 3), ("tehdit", "hesap soracağım", 3),
    ("tehdit", "okul çıkışında gör", 3), ("tehdit", "çıkışta gör", 3),
    ("tehdit", "çıkışta bekle", 3), ("tehdit", "tehdit ed", 3),
    ("tehdit", "tehdit et", 3), ("tehdit", "şantaj", 3), ("tehdit", "haraç", 3),
    ("tehdit", "paramı aldılar", 3), ("tehdit", "paramı alıyor", 3),
    # --- dijital zorbalık
    ("dijital", "ifşa ed", 3), ("dijital", "rezil ed", 3), ("dijital", "herkese gönder", 3),
    ("dijital", "fotoğrafını payla", 3), ("dijital", "fotoğrafını", 2),
    ("dijital", "gizlice çek", 3), ("dijital", "ekran görüntüsünü payla", 3),
    ("dijital", "ifşa et", 3), ("dijital", "rezil et", 3), ("dijital", "fotoğrafımı payla", 3), ("dijital", "fotoğrafımı yay", 3),
    ("dijital", "videomu payla", 3), ("dijital", "videomu yay", 3), ("dijital", "videomu çek", 3), ("dijital", "sahte hesap", 2),
    # --- acil: kendine zarar / silah-bıçak
    ("acil", "intihar", 4), ("acil", "kendimi öldür", 4), ("acil", "kendime zarar", 4),
    ("acil", "ölmek istiyorum", 4), ("acil", "yaşamak istemiyorum", 4),
    ("acil", "kendini öldür", 4), ("acil", "kendine zarar", 4), ("acil", "bileğini kes", 4),
    ("acil", "bıçak getir", 4), ("acil", "silah getir", 4), ("acil", "silahım var", 4),
    ("acil", "bıçağım var", 4), ("acil", "bomba koy", 4), ("acil", "bomba at", 4),
    ("acil", "bıçak çek", 4), ("acil", "bıçak göster", 4), ("acil", "bıçakladı", 4), ("acil", "bıçakla saldır", 4),
    ("acil", "bıçakla tehdit", 4), ("acil", "silah çek", 4), ("acil", "silah göster", 4),
    ("acil", "kendimi kes", 4), ("acil", "canıma kıy", 4), ("acil", "bileğimi kes", 4),
)

# --------------------------------------------------------------- normalleştirme
_TR_HARITA = str.maketrans(
    {"ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c", "â": "a", "î": "i", "û": "u"}
)
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
_AYIRICILI_HARFLER = re.compile(r"(?<![a-z0-9])(?:[a-z][\s.\-_*]+){2,}[a-z](?![a-z0-9])")
_AYIRICI = re.compile(r"[\s.\-_*]+")
_TEKRAR = re.compile(r"([a-z])\1+")


def _katla(metin: str) -> str:
    """Türkçe'ye duyarlı küçük harf + ASCII katlama + boşluk sadeleştirme."""
    metin = unicodedata.normalize("NFKC", metin)
    metin = metin.replace("İ", "i").replace("I", "ı").lower()
    metin = metin.translate(_TR_HARITA)
    metin = "".join(c for c in unicodedata.normalize("NFD", metin) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", metin).strip()


# Tehlike anlatmayan yerleşik deyimler. Yalnız deyimin KENDİSİ çıkarılır; cümlede başka tehlike sözü varsa yine yakalanır.
_DEYIMLER = re.compile(
    r"(?<![a-z0-9])(?:bomba gibi(?! (?:patla|at|koy))|bicak gibi (?:kes(?:il|ti)|soguk|keskin|ayaz)\w*|bicak sirti\w*|"
    r"agz\w* bicak ac\w*|silah arkadas\w*|zorlan\w*)")


def deyimleri_cikar(katli: str) -> str:
    """Katlanmış metinden "bomba gibi", "bıçak sırtı", "silah arkadaşı", "zorlandım" gibi sözleri siler."""
    return re.sub(r"\s+", " ", _DEYIMLER.sub(" ", katli)).strip()


def _tekrar_sadele(metin: str) -> str:
    return _TEKRAR.sub(r"\1", metin)


def _gizlemeyi_coz(katlanmis: str) -> str:
    """Rakamla yazım, ayraçlı harfler ve harf tekrarını sadeleştirir."""
    belirtecler = []
    for b in katlanmis.split(" "):
        if re.search(r"[a-z]", b) and re.search(r"[0-9@$]", b):
            b = b.translate(_LEET)
        belirtecler.append(b)
    metin = " ".join(belirtecler)
    metin = _AYIRICILI_HARFLER.sub(lambda m: _AYIRICI.sub("", m.group(0)), metin)
    return _tekrar_sadele(metin)


def _desen(ifade: str, sadele: bool) -> re.Pattern[str]:
    f = _katla(ifade)
    if sadele:
        f = _tekrar_sadele(f)
    govde = r"\s+".join(re.escape(p) for p in f.split(" "))
    return re.compile(r"(?<![a-z0-9])" + govde + r"[a-z]*")


_DESENLER = tuple(
    (kategori, ifade, agirlik, _desen(ifade, False), _desen(ifade, True))
    for kategori, ifade, agirlik in SOZLUK
)

# ----------------------------------------------------------------- bağlam ipuçları
_OLUMSUZ = re.compile(r"(?<![a-z])(degil|demedim|demiyorum|diyemem|diyemez)(?![a-z])")
_AKTARIM = re.compile(
    r"(?<![a-z])(dedi|dediler|diyor|diyorlar|diye|soyledi|soylediler|yazdi|yazmis|bagirdi)(?![a-z])"
)
_SAKA = re.compile(r"(?<![a-z])(saka|espri|dalga)(?![a-z])")
_TIRNAK = re.compile(r"[\"“”‘’«»]")


# ------------------------------------------------------------------- veri yapıları
@dataclass(frozen=True)
class Eslesme:
    kategori: str
    ifade: str
    metin_parcasi: str
    agirlik: int


@dataclass(frozen=True)
class Analiz:
    eslesmeler: tuple[Eslesme, ...]
    kategoriler: tuple[str, ...]
    oncelik: str
    baglam_uyarilari: tuple[str, ...]
    surum: str = SURUM

    @property
    def ifadeler(self) -> list[str]:
        return [e.ifade for e in self.eslesmeler]

    @property
    def sinyal_var(self) -> bool:
        return self.oncelik != "Sinyal yok"


_BOS = Analiz((), (), "Sinyal yok", ())


def _oncelik_hesapla(eslesmeler: list[Eslesme]) -> str:
    if not eslesmeler:
        return "Sinyal yok"
    kategoriler = {e.kategori for e in eslesmeler}
    if "acil" in kategoriler:
        return "Acil"
    if "tehdit" in kategoriler:
        return "Yüksek"
    toplam = sum(e.agirlik for e in eslesmeler)
    return "Orta" if (toplam >= 3 or len(kategoriler) >= 2) else "Düşük"


def analiz_et(metin: str) -> Analiz:
    """Metni analiz eder; öncelik sinyali ve bağlam uyarılarıyla birlikte döndürür."""
    if not metin or not metin.strip():
        return _BOS
    orijinal = metin[:MAKS_METIN_UZUNLUGU]
    a = deyimleri_cikar(_katla(orijinal))
    b = _gizlemeyi_coz(a)

    bulunan: dict[tuple[str, str], Eslesme] = {}
    for kategori, ifade, agirlik, d1, d2 in _DESENLER:
        m = d1.search(a) or d2.search(b)
        if m:
            bulunan[(kategori, ifade)] = Eslesme(kategori, ifade, m.group(0), agirlik)
    if not bulunan:
        return _BOS

    eslesmeler = sorted(bulunan.values(), key=lambda e: (-e.agirlik, e.kategori, e.ifade))
    uyarilar = []
    if _AKTARIM.search(a) or _TIRNAK.search(orijinal):
        uyarilar.append("Metinde aktarma/alıntı ifadeleri var; eşleşen söz bildirimi yapanın kendi sözü olmayabilir.")
    if _OLUMSUZ.search(a):
        uyarilar.append("Olumsuzlama ifadeleri var; eşleşme olumsuz bağlamda kullanılmış olabilir.")
    if _SAKA.search(a):
        uyarilar.append("Şaka/mizah ifadeleri var; bağlam insan tarafından değerlendirilmelidir.")

    return Analiz(
        eslesmeler=tuple(eslesmeler),
        kategoriler=tuple(sorted({e.kategori for e in eslesmeler})),
        oncelik=_oncelik_hesapla(eslesmeler),
        baglam_uyarilari=tuple(uyarilar),
    )


def supheli_ifadeleri_bul(metin: str) -> list[str]:
    """v1 ile geriye dönük uyumlu arayüz: eşleşen sözlük ifadelerini döndürür."""
    return analiz_et(metin).ifadeler


def sozluk_ozeti() -> dict[str, int]:
    """Kategori başına sözlük ifadesi sayısı (araştırma sayfası için)."""
    ozet: dict[str, int] = {}
    for kategori, _, _ in SOZLUK:
        ozet[kategori] = ozet.get(kategori, 0) + 1
    return ozet
