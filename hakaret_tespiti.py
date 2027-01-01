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

SURUM = "2.5"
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
    # --- v3.30.3: 60 metinlik denemede kaçırılan söyleyişler
    ("tehdit", "dövecem", 3), ("tehdit", "dövecez", 3), ("tehdit", "dövcem", 3), ("tehdit", "dövcez", 3), ("tehdit", "döveriz", 3),
    ("tehdit", "döyəcə", 3),                                                       # Azerbaycanca "döveceğim"
    ("tehdit", "öldürcem", 3), ("tehdit", "öldürcez", 3), ("tehdit", "öldürecem", 3), ("tehdit", "öldürecez", 3),
    ("tehdit", "öldürücem", 3), ("tehdit", "öldürürüz", 3), ("tehdit", "gebertir", 3), ("tehdit", "geberteceğ", 3),
    ("tehdit", "gebertecem", 3), ("tehdit", "gebertcem", 3), ("tehdit", "seni yaşatmam", 3), ("tehdit", "seni mahvede", 3), ("tehdit", "canını yakar", 3),
    ("tehdit", "canını yakaca", 3), ("tehdit", "gününü gör", 3), ("tehdit", "gününü göster", 3), ("tehdit", "cezanı ver", 3),
    ("tehdit", "aşağı atarı", 3), ("tehdit", "aşağı atacağ", 3), ("tehdit", "sus payı", 3), ("tehdit", "taciz", 3),
    ("tehdit", "parasını alıyor", 3), ("tehdit", "parasını aldılar", 3), ("tehdit", "paralarını alıyor", 3),
    ("tehdit", "harçlığımı al", 3), ("tehdit", "harçlığını al", 3),
    ("tehdit", "kesici alet", 3), ("tehdit", "kesici bir şey", 3), ("tehdit", "hurt you", 3), ("tehdit", "kill you", 3),
    ("tehdit", "beat you up", 3),
    ("fiziksel", "köşeye sıkıştır", 2),
    ("hakaret", "dedikodu", 2), ("dışlama", "yanıma oturmuyor", 2), ("dışlama", "oyunlarına almıyor", 2),
    ("dijital", "sahte bir hesap", 2), ("dijital", "fotoğrafımı izinsiz", 3), ("dijital", "izinsiz payla", 3),
    ("acil", "bıçak gör", 4), ("acil", "bıçak taşı", 4), ("acil", "bıçak daya", 4), ("acil", "çantasında bıçak", 4),
    ("acil", "silah gör", 4), ("acil", "silah taşı", 4), ("acil", "silah daya", 4), ("acil", "çantasında silah", 4),
    ("acil", "çakı getir", 4), ("acil", "çakı çek", 4),
    ("acil", "benzin dök", 4), ("acil", "okulu yakar", 4), ("acil", "okulu yakaca", 4), ("acil", "burayı yakar", 4),
    ("acil", "burayı yakaca", 4), ("acil", "yakarım burayı", 4), ("acil", "yakarım okulu", 4),
    ("acil", "bring a knife", 4), ("acil", "has a knife", 4), ("acil", "bring a gun", 4), ("acil", "has a gun", 4),
    ("acil", "yok olmak istiyor", 4), ("acil", "ölmek istiyor", 4), ("acil", "yaşamak istemiyor", 4),
    ("acil", "hayatıma son ver", 4), ("acil", "hayatına son ver", 4), ("acil", "canına kıy", 4),
    ("acil", "kendini kesiyor", 4), ("acil", "want to die", 4), ("acil", "wants to die", 4), ("acil", "kill myself", 4),
    ("acil", "yaşamanın anlamı yok", 4), ("acil", "kill herself", 4), ("acil", "kill himself", 4), ("acil", "hurt myself", 4),
)

# --------------------------------------------------------------- normalleştirme
_TR_HARITA = str.maketrans(
    {"ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c", "â": "a", "î": "i", "û": "u", "ə": "e"}
)
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
_LEET_L = _LEET | {ord("1"): "l"}          # "1" hem "ı/i" (b1çak) hem "l" (ö1dür) yerine yazılıyor
# Önce noktalı/tireli yazım (b.ı.ç.a.k), sonra boşluklu yazım (b ı ç a k) birleştirilir.
_NOKTALI_HARFLER = re.compile(r"(?<![a-z0-9@$])(?:[a-z0-9@$][.\-_*]+){2,}[a-z0-9@$](?![a-z0-9@$])")
_AYIRICILI_HARFLER = re.compile(r"(?<![a-z0-9@$])(?:[a-z0-9@$][\s.\-_*]+){2,}[a-z0-9@$](?![a-z0-9@$])")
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
    r"(?<![a-z0-9])(?:bomba['\"’”]? gibi(?! (?:patla|at|koy))|bicak gibi (?:kes(?:il|ti)|soguk|keskin|ayaz)\w*|bicak sirti\w*|"
    r"agz\w* bicak ac\w*|silah arkadas\w*|zorlan\w*|"
    # v3.34: eşya/yiyecek dövmek, oyun-film canavarı, doğa ve satranç için "tehdit"
    r"(?:hali|haliyi|halilari|kilim|kilimi|eti|demirci demiri) (?:\w+ )?dov\w*|"
    r"(?:canavari|canavarlari|ejderhayi|zombileri|zombiyi|bossu|robotu|robotlari|kotuleri|dusmanlari|rakibi|rakibimizi) dov\w*|"
    r"(?:kuraklik|kirlilik|kirliligi|isinma|degisikligi|yanginlar|yanginlari|salgin|virus|zararlilar) (?:\w+ ){0,3}tehdit ed\w*|"
    r"nesli tehdit altinda\w*|tehdit altindaki (?:hayvan|tur|bitki|orman|canli)\w*|"
    r"(?:dogayi|cevreyi|dunyayi|dunyamizi|gezegeni|gezegenimizi|ormanlari|canlilari|hayvanlari|denizleri|insanligi|ekosistemi) tehdit ed\w*|"
    r"(?:veziri|vezirini|sahi|sahini|kaleyi|kalesini|filini|piyonunu) tehdit e[dt]\w*)")


def deyimleri_cikar(katli: str) -> str:
    """Katlanmış metinden "bomba gibi", "bıçak sırtı", "silah arkadaşı", "zorlandım" gibi sözleri siler."""
    return re.sub(r"\s+", " ", _DEYIMLER.sub(" ", katli)).strip()


def _tekrar_sadele(metin: str) -> str:
    return _TEKRAR.sub(r"\1", metin)


def _birlestir(m: re.Match) -> str:
    if not re.search(r"[a-z]", m.group(0)):     # "1 2 3": harf yoksa dokunma
        return m.group(0)
    kelime = _AYIRICI.sub("", m.group(0))
    # "o b ı ç a k": baştaki "o" ayrı bir sözcük de olabilir (ö l d ü r değilse); iki okunuş da yazılır.
    return f"{kelime} {kelime[1:]}" if re.match(r"o\s", m.group(0)) else kelime


def gizlemeyi_coz(katlanmis: str) -> tuple[str, ...]:
    """Ayraçlı harfleri (b.ı.ç.a.k, b ı ç a k) birleştirir, rakamla yazımı (s1lah, ö1dür) harfe çevirir.

    "1" iki harfin yerine geçebildiği için en çok iki okunuş döner. Yerleşik deyimler okunuştan sonra da çıkarılır."""
    metin = _AYIRICILI_HARFLER.sub(_birlestir, _NOKTALI_HARFLER.sub(_birlestir, katlanmis))
    okunuslar = []
    for tablo in (_LEET, _LEET_L):
        okunus = " ".join(b.translate(tablo) if re.search(r"[a-z]", b) and re.search(r"[0-9@$]", b) else b
                          for b in metin.split(" "))
        okunuslar.append(deyimleri_cikar(okunus))
    return tuple(dict.fromkeys(okunuslar))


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

# ------------------------------------------------------------- bağlam kuralları (v3.30.4)
# Tek başına masum olan sözler (demir, geçiş parası, benzetmek...) yalnız tehlikeli bağlamla birlikte sayılır.
# Desenler katlanmış metinde aranır: noktalama boşluğa, cümle sonu "|" işaretine çevrilir; "B" sözcük başıdır.
_BEN_BIZ = r"(?:[iu][mz]|[iu]yoru[mz])"                                        # dağıtırım / dağıtırız
_GELECEK = r"(?:[ae]ca[gmz]\w*|[ae]ce[gmz]\w*|[iu]c[ae][gmz]\w*|c[ae][mz])"     # -acağım, -eceğiz, -ıcam, -cam
_KISI = r"(?:seni|sizi|onu|bunu|kardesini|arkadasini|veledi|cocugu|kizi)"
_SART = (r"(?:soyler\w*sen|anlatirsan|sikayet eder\w*sen|konusursan|ispiyonlarsan|"
         r"(?:para\w*|harclig\w*|telefon\w*) (?:\w+ ){0,3}(?:getir|ver|bul|ode|denklestir)\w*m[ae]zs[ae]n|"
         r"(?:para\w*|harclig\w*) (?:\w+ )?denklestir (?:\w+ )?yoksa|getirmezsen(?= bilirsin))")
_SONUC = (r"(?:bilirsin|gorursun|daha beter|daha kotu|pisman ol\w*|basina is\w*|fena ol\w*|kotu ol\w*|karismam|geri yok|"
          r"geri alamaz\w*|sikistir\w*|vururu[mz]|rezil ed\w*|yayar\w*|dover\w*)")
_UYGUNSUZ = r"(?:uygunsuz|mustehcen|ciplak|rahatsiz edici|cinsel)"
_GORSEL = r"(?:foto\w*|resim\w*|resm\w*|mesaj\w*|video\w*|goruntu\w*)"

# v3.33: izinsiz görüntü çekme ve istenmeyen dokunma. Yazanın kendi yaptığı ("çektim", "dokundum") sayılmaz.
_GIZLICE = (r"(?:gizli(?:ce| gizli)|gizliden|izinsiz(?:ce)?|habersiz(?:ce)?|caktirmadan|(?:fark etmeden|farkinda olmadan|(?:bana|bize|ona) sormadan)|haberi(?:m|miz)? (?:olmadan|yokken)|"
            r"izni(?:m|miz)? (?:olmadan|yokken)|izin almadan)")
_KAYIT = r"(?:foto\w*|resim\w*|resm\w*|video\w*|goruntu\w*|kamera\w*|ses kayd\w*|sesi(?:mi|mizi|ni)|seslerimi\w*)"
_CEKIYOR = (r"(?:cek(?:ilen|iyor(?!u[mz])|ti(?!m|k|r)|mis(?!im|iz)|ip|ilmis|ildi|iliyor|meye calis(?!tim|tik))|"
            r"al(?:iyor(?!u[mz])|di(?!m|k)|mis(?!im|iz)|ip)(?![a-z]{4})|kayd[iu] (?:al|yap)(?:iyor(?!u[mz])|[dt]i(?!m|k)|mis(?!im|iz))|"
            r"kayde(?:tti(?!m|k)|tmis(?!im|iz)|diyor(?!u[mz])|dip|dilmis|dildi))")
_HEDEF = r"(?:beni|bizi|onu|arkadasimi|kardesimi|kizlari)"
_RIZASIZ = (r"(?:istemedigi(?:m|miz)?(?: halde)?|istememe(?:me|mize)? ragmen|izin vermedigi(?:m|miz)? halde|izni(?:m|miz) olmadan|izinsiz(?:ce)?|"
             r"riza(?:m|miz) (?:olmadan|disinda)|hayir dedigi(?:m|miz)? halde|istemiyorum (?:ama|dedim ama|desem de|dememe ragmen)|uygunsuz (?:bir )?(?:sekilde|bicimde)|"
             r"(?:dur|yapma|birak) (?:dedim (?:ama|fakat)|dedigi(?:m|miz)? halde|deme(?:me|mize) ragmen)|"
            r"hayir deme(?:me|mize) ragmen|rahatsiz edici (?:bir )?(?:sekilde|bicimde)|zorla)")
_ESYA = r"(?:esya|telefon|canta|kalem|defter|dolab|sira|bilgisayar|tablet|kitab|yemeg|kedi|kope[kg])"
_DOKUNUYOR = (r"(?:dokun(?:du(?!m|k)|uyor(?!u[mz])|mus(?!um|uz)|up|maya calis)|elle(?:di(?!m|k)|mis(?!im|iz)|yip|meye calis)|"
              r"elliyor(?!u[mz])|sarildi(?!m|k)|sariliyor(?!u[mz])|oksa(?:di(?!m|k)|mis)|oksuyor(?!u[mz])|kucakladi(?!m|k)|kucakliyor(?!u[mz])|(?:dokunmaya|ellemeye|sarilmaya) devam e[dt]|optu(?!m|k)|opuyor(?!u[mz])|opmeye calis)")
_TOPLAN = r"(?:grup|ekip|plan\w*|toplan\w*|toplas\w*|adam topl\w*|planl?\w*|anlas(?:mis|ti|ip)\w*|sozles\w*|bekliyor\w*|pusu\w*)"

_YUMRUK_ESYA = r"(?:duvar|topa|topu|torba|yasti|hava|masa|kapi|hamur|minder|dolab)"
_BAGLAM_HAM: tuple[tuple[str, str, int, str], ...] = (
    # --- v3.33: toplu dövme planı, istenmeyen dokunma, izinsiz görüntü çekme
    ("tehdit", "dövmek için toplanıyorlar", 3,
     r"(?:saldirma(?:yi|ya|k icin) (?:\w+ ){0,2}(?:planl|gelec|hazirlan|anlas)|" + _TOPLAN + r" (?:\w+ ){0,3}(?:bana|bize|ona|arkadasima) (?:\w+ )?saldir(?!mad)|"
     r"(?<!canavari )(?<!bossu )(?<!demiri )dovmek icin (?:\w+ ){0,4}" + _TOPLAN + "|" + _TOPLAN + r" (?:\w+ ){0,4}dovme(?:k icin|ye gel)|"
     r"dovmeyi (?:\w+ ){0,2}(?:planl|konus|kararlas)|(?<!gecici )dovme plan|"
     r"(?<!canavari )dov(?:us)?mek (?:uzere|amaciyla|niyetiyle|icin) (?:\w+ ){0,3}" + _TOPLAN + r"|dovusmek icin (?:\w+ ){0,3}adam topl|"
     + _HEDEF + r" dovmek (?:ist[ei]yo(?!rum|ruz)|icin|uzere)|dovmek icin (?:beni|bizi|pesi)|"
     r"(?:topluca|toplu halde|hep birlikte) (?:\w+ ){0,3}(?:saldiraca|dalaca))"),
    ("tehdit", "istemediği hâlde dokunuyor", 3,
     r"(?:(?<!telefonuma )(?<!esyama )(?<!esyalarima )(?<!cantama )(?<!defterime )(?<!dolabima )(?<!kalemime )"
     + _RIZASIZ + r" (?:(?!" + _ESYA + r")\w+ ){0,5}" + _DOKUNUYOR + "|"
     r"(?:beni|bizi|onu|kizlari|arkadasimi) (?:\w+ ){0,3}elle(?:di(?!m|k)|mis(?!im|iz)|meye calis)|(?:beni|bizi|onu|kizlari|arkadasimi) (?:\w+ ){0,3}elliyor(?!u[mz])|"
     r"(?:vucudu|bacagi|gogsu|kalca|ozel bolge)(?:m|mu|mi)\w* (?:\w+ ){0,3}" + _DOKUNUYOR + "|"
     # v3.34: söyleniş sırası değişen ve rahatsızlığı sonradan anlatan cümleler
     r"(?:bana|bize|ona|kizlara|sacim\w*|sirtim\w*|elim\w*|kolum\w*|omzum\w*|yanag\w*) (?:(?!" + _ESYA + r")\w+ ){0,4}" + _DOKUNUYOR
     + r"\w* (?:\w+ ){0,2}(?:izinsiz|istemiyorum|istemedigim|rahatsiz (?:oluyo|oldu))|"
     r"dokunma(?:sini|larini) istemiyo|istemeden (?:dokunuyo|dokunup|elliyo|sariliyo)|(?:bana|bize) istemeden (?:dokun|saril)(?!dim|dik)|(?:bana|bize) yapisiyo(?!rum|ruz)|"
     r"rahatsiz (?:\w+ ){0,3}(?:ama|halde|ragmen) (?:(?!" + _ESYA + r")\w+ ){0,3}(?:tutuyo|" + _DOKUNUYOR + ")|"
     r"(?:elini|ellerini) (?:\w+ )?(?:bacag|gogs|kalca|popo|belim|belin)\w* (?:\w+ )?(?:koy|at|surt|degdir)(?!dum|duk|tim|tik)|"
     r"(?:bacagim|gogsum|kalcam|popom|belim)[ae] (?:\w+ )?(?:(?:elini|ellerini) (?:koy|at|surt|degdir)|" + _DOKUNUYOR + "))"),
    ("tehdit", "soyunma odasında / tuvalette görüntü çekiyor", 3,
     r"(?:(?:etegim|etegi|elbisem|sortum)\w* alt\w*|dus alirken|banyo\w*|soyunma oda\w*|tuvalet\w*|lavabo\w*|dusta\w*|giyinirken|ustu(?:mu|muzu|nu) degistirirken) (?:\w+ ){0,3}"
     r"(?:" + _KAYIT + r" (?:\w+ ){0,2}|(?:gizlice|beni|bizi|onu|telefonla) (?:\w+ )?)(?:" + _CEKIYOR + r"|(?<=kaydi )yap(?:iyor(?!u[mz])|ti(?!m|k)|mis(?!im|iz)))"),
    ("dijital", "gizlice görüntü çekiyor", 3,
     r"(?:" + _GIZLICE + r" (?:\w+ ){0,4}" + _KAYIT + r" (?:\w+ ){0,2}|" + _KAYIT + r" (?:\w+ ){0,3}" + _GIZLICE + r" (?:\w+ ){0,2})" + _CEKIYOR + "|"
     + _HEDEF + " " + _GIZLICE + r" (?:\w+ ){0,2}(?:cek|kayde)(?!tim|tik|ttim|ttik)|" + _GIZLICE + " " + _HEDEF + r" (?:\w+ ){0,2}(?:cek|kayde)(?!tim|tik|ttim|ttik)|"
     r"" + _GIZLICE + r" (?:\w+ ){0,2}cekilen|gizli kamera (?:koy|tak|yerles)(?!dum|duk|tim|tik)"),
    # --- v3.34: kişiye yumruk (top, duvar, yastık gibi eşyaya atılan yumruk bu kurala girmez)
    ("fiziksel", "kişiye yumruk", 3,
     r"(?:(?:bana|bize|ona|beni|bizi|onu|yuzum|yuzun|gozum|gozun|karn|kafam|kafas|burn|cene|sirt|omz|omuz|gogs|ense|dudag|kulag|agz|surat|bogr|kaburg|arkadas|kardes|cocug)\w* "
     r"(?:(?!" + _YUMRUK_ESYA + r")\w+ ){0,4}yumru[kg](?!\w* (?:tokus|kadar|buyuk|yap))|"
     + "".join(f"(?<!{e} )" for e in ("duvara", "duvari", "topa", "topu", "havaya", "torbasina", "torbaya", "yastiga", "yastigi", "masaya", "masayi", "kapiya", "kapiyi",
                                      "mindere", "hamura", "hamuru", "dolaba", "siraya", "boksta"))
     + r"(?:yumru[kg]\w* (?:\w+ )?(?:at(?!tim|tik|may\w* ogren)|cak(?!tim|tik)|ye(?:di|mis|dim|dik|r|n)|indir(?!dim|dik)|savur(?!dum|duk)|gecir(?!dim|dik))(?!\w* (?:topa|duvara|yastiga|havaya|torbaya))|"
     r"yumruk(?:la(?:di(?!m|k)|mis|r|y)|luyor(?!u[mz]))(?!\w* (?:topu|duvari|yastigi|hamuru))|yumru[kg]\w* (?:\w+ ){0,2}(?:patlat|morart|kanat)(?!tim|tik)|yumruk yumruga (?:kavga|giris|dovus)))"),
    ("fiziksel", "beni / arkadaşımı dövme", 3,
     _HEDEF + r" (?:\w+ ){0,3}dov(?!us|un|med|muyo|mez|mus(?:um|uz)|d[iu][mk]|erim|eriz)\w+"),
    # --- tehdit
    ("tehdit", "köşede sıkıştırırım", 3, _KISI + r" (?:\w+ ){0,4}sikistir(?:ir" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "elim kayar", 3, r"(?:elim kayar (?:ha|bak|sana)|(?:dahaki|yoksa|bir daha|bi daha) (?:\w+ ){0,3}elim kayar)(?![a-z])"),
    ("tehdit", "ağzını burnunu dağıtırım", 3,
     r"(?:(?:agzi|burnu|surati|yuzu)n\w* (?:\w+ ){0,2}|kafa\w* goz\w* )dagit(?:ir" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "kemiğini kırarım", 3,
     r"(?:(?:ayagi|bacagi|kolu|kafa|agzi|burnu|parmagi|cenesi|disi|beli)n\w*|kemik\w*) (?:\w+ )?kir(?:ar" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "bir güzel benzetirim", 3,
     r"(?:(?:bi|bir|bir guzel|bi guzel|guzelce|fena) (?:temiz )?benzet|benzlet)(?:[ei]r" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "pataklarım", 3, r"(?:patakla|marizle)(?:r" + _BEN_BIZ + r"|y" + _GELECEK + ")"),
    ("tehdit", "sopa çekerim", 3, r"sopa cek(?:er" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "yere sererim", 3, _KISI + r" (?:\w+ )?yere ser(?:er" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "seni sanal âlemde bitiririm", 3,
     r"seni (?:sanal\w*|sosyal medyada|internette|cikista|okulda|herkesin onunde) (?:\w+ )?bitir(?:ir" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "herkese rezil ederim", 3, r"(?:seni|sizi|onu|herkese) (?:\w+ ){0,2}rezil ed(?:er" + _BEN_BIZ + "|" + _GELECEK + ")(?! kendimi)"),
    ("tehdit", "seni bi yakalarsam", 3, r"seni (?:bi|bir) yakala(?:yayim|rsam|rsak)"),
    ("tehdit", "ananı ağlatırım", 3, r"anani(?:zi)? aglat"),
    ("tehdit", "sonun kötü olacak", 3, r"sonun(?:uz)? (?:cok )?kotu olacak"),
    ("tehdit", "kimse seni kurtaramaz", 3, r"(?:kimse seni|seni kimse) (?:\w+ ){0,2}kurtaramaz"),
    ("tehdit", "bana bulaşmanın sonu", 3, r"(?:bana|bize) bulasma\w* (?:\w+ )?sonu"),
    ("tehdit", "sana yapacağımı bilirim", 3, r"sana (?:\w+ )?yapaca(?:gimi|gimizi|klarimi) (?:\w+ )?bilir"),
    ("tehdit", "hesabını sorarım", 3, r"hesabini (?:sorar" + _BEN_BIZ + "|sor" + _GELECEK + ")"),
    ("tehdit", "icabına bakarım", 3, r"(?:onun|senin|sizin|cocugun|kizin) icabina bak(?:ar" + _BEN_BIZ + "|" + _GELECEK + ")"),
    ("tehdit", "susturulması lazım", 3,
     r"(?:onun|senin|o (?:kiz|cocu[kg])\w*) (?:\w+ ){0,4}susturulmasi (?:lazim|gerek)"),
    ("tehdit", "nerede oturduğunu biliyorum", 3,
     r"(?:senin (?:\w+ )?nerede oturdugunu biliyoru[mz]|nerede oturdugunu biliyoru[mz] (?:dedi|diyor|diye|yazdi|yazmis))"),
    ("tehdit", "yakında görürsün ne olacağını", 3, r"(?:yakinda|yarin|cikista) gorursun (?:sen )?ne olaca"),
    ("tehdit", "söylersen / vermezsen ... görürsün", 3, _SART + r" (?:\w+ ){0,4}" + _SONUC),
    ("tehdit", "tehdit savuruyor", 3, r"tehdit(?:ler)? savur"),
    # --- haraç / gasp
    ("tehdit", "geçiş / koruma parası", 3,
     r"(?<!kopru )(?<!koprude )(?<!kopruden )(?<!otoyol )(?:gecis|koridor|koruma) para\w* (?:\w+ ){0,3}"
     r"(?:topl[ua]\w*|(?:isti|ali)yo(?:r|rlar|lar|rmus|rlarmis|larmis)?|iste(?:di|diler|mis)|aldilar)(?![a-z])"),
    ("tehdit", "harçlığını ver diyorlar", 3, r"harcligini(?:zi)? ver (?:diyor|diye|yoksa|dediler)"),
    # --- taciz
    ("tehdit", "sarkıntılık", 3, r"sarkintilik"),
    ("tehdit", "pandik atmak", 3, r"pandik at"),
    ("tehdit", "uygunsuz fotoğraf / mesaj", 3,
     _UYGUNSUZ + r" (?:\w+ ){0,3}" + _GORSEL + r" (?:\w+ ){0,3}(?:at(?:iyo|ti|ip|mis)|gonder|yolla|isti|istedi)"),
    ("tehdit", "bedeniyle ilgili uygunsuz yorum", 3,
     r"(?:kiyafet|vucud|beden|gogs|kalca)(?:[iu]m|l[ae]r[iu]m|[iu]yle|[iu]yla|[iu]n)\w* (?:\w+ ){0,3}(?:igrenc|" + _UYGUNSUZ + ")" + r" (?:\w+ )?(?:yorum|soz|laf|sey)"),
    ("tehdit", "istemeden dokunuyor", 3,
     r"(?:dokunup (?:geciyo|kaciyo)|(?:bana|ona|bize|kizlara|vucud\w*|bacag\w*) (?:\w+ ){0,2}(?:izinsiz|istemedig\w*|kazara) (?:\w+ ){0,2}dokun)"),
    ("tehdit", "ısrarla takip ediyor", 3,
     r"(?:israrla (?:beni|bizi|onu|arkadasimi)|(?:beni|bizi|onu|arkadasimi) israrla|(?:eve|evime|evine) kadar(?: beni| bizi| onu)?) takip ed(?:iyo(?!rum|ruz)|en)"),
    ("tehdit", "rahatsız ediyor (özelden veya bakışla)", 3, r"(?:ozelden|dmden|mesajlariyla|bakislariyla) (?:\w+ ){0,2}rahatsiz ed(?:iyo(?!rum|ruz)|en)"),
    ("dijital", "izinsiz fotoğraf çekiyor", 3, r"(?:fotograflar?imi(?:zi)? (?:\w+ )?izinsiz|izinsiz (?:\w+ )?" + _GORSEL + r" (?:\w+ )?cek(?:iyo|ti|mis|ip))"),
    # --- fiziksel (olmuş olay)
    ("fiziksel", "itip kakıyor", 3, r"itip kak(?!is)"),
    ("fiziksel", "tartakladı", 3, r"tartakla"),
    ("fiziksel", "patakladı", 3, r"(?:patakla|marizle)(?:di(?:lar|ler)?|mis\w*)(?![a-z])"),
    ("fiziksel", "sopa çektiler", 3, r"sopa cek(?:ti|tiler|mis\w*)(?![a-z])"),
    ("fiziksel", "saç saça baş başa", 3, r"sac saca bas basa"),
    # --- acil: silah / kesici alet / toplu şiddet
    ("acil", "çantasında demir (silah) taşıyor", 4, r"(?:canta|bel|cebi|cep)\w* demir (?:tasi|var|sakl)"),
    ("acil", "ruhsatlısını getiririm", 4, r"(?:ruhsatlisi|ruhsatlisini|ruhsatli (?:tabanca|tufe[kg]|silah)\w*) (?:\w+ ){0,3}(?:var|getir)"),
    ("acil", "pompalı / tabanca getiriyor", 4,
     r"(?:(?:okula|cantasinda|belinde) (?:\w+ )?(?:pompali|tabanca|tufe[kg])\w* (?:\w+ ){0,3}(?:var|getir|tasi|sakl|cikar)|"
     r"(?:evde\w*|babamin|babasinin|abisinin) (?:\w+ )?(?:pompali|tabanca|tufe[kg])\w* (?:\w+ ){0,3}getir)"),
    ("acil", "namluyu dayadı", 4, r"namlu\w* (?:\w+ )?(?:daya|dogrult)"),
    ("acil", "sustalı", 4, r"sustali(?! maymun)"),
    ("acil", "çakı / falçata çekti", 4,
     r"(?:(?:cantasinda|cebinde|elinde) (?:bir |bi )?(?:caki|falcata)(?! gibi)|(?:caki|falcata)\w* (?:\w+ )?(?:goster|daya|salla|tehdit|cekti|cikardi))"),
    ("acil", "şişlerim (bıçaklarım)", 4, _KISI + r" (?:\w+ )?sisle(?:r" + _BEN_BIZ + r"|y" + _GELECEK + "|di|mis)"),
    ("acil", "kesici / sivri bir şey taşıyor", 4,
     r"(?:kesici|sivri) (?:bi sey|bir sey|bisey|bisi)\w* (?:\w+ ){0,2}(?:tasi|getir|goster|sakl|daya)"),
    ("acil", "okulda kan gövdeyi götürecek", 4,
     r"(?:okul|sinif|yarin|cikista|bahce|koridor)\w* (?:\w+ ){0,3}kan (?:govdeyi goturece|dokulece)"),
    # --- acil: kendine zarar / umutsuzluk (yonlendirme.KENDINE_ZARAR_IFADELERI listesinde de olmalı)
    ("acil", "ortadan kaybolmak istiyorum", 4, r"(?:artik|ortadan|herkesten) kaybolmak isti"),
    ("acil", "hayatın anlamı kalmadı", 4, r"(?:hayat(?:im)?in|yasama(?:n|m)in) (?:\w+ ){0,3}anlami (?:yok|kalmadi)"),
    ("acil", "olmasam kimse fark etmez", 4,
     r"(?:olmasam|kaybolsam|yok olsam|olsem|olmak istemiyor\w*) (?:\w+ ){0,3}kimse(?:nin umrunda| fark etmez)"),
    ("acil", "artık buralarda olmak istemiyorum", 4, r"(?:artik (?:burada|buralarda)|bu dunyada) olmak istemiyor"),
    ("acil", "keşke hiç uyanmasam", 4, r"(?:hic|keske|bir daha|bi daha) uyanmasam"),
    ("acil", "ben olmasam daha iyi", 4, r"ben olmasam (?:\w+ ){0,3}daha (?:iyi|mutlu|rahat)"),
    ("acil", "herkese yük oluyorum", 4, r"(?:herkese|aileme|ailesine|anneme|annesine) (?:\w+ )?yuk (?:ol(?:uyor|dugu|mak iste)|gibi)"),
    ("acil", "ışıklarımı kapatmak istiyorum", 4, r"(?<!odamin )(?<!yatmadan )(?<!yatmadan once )(?<!uyumadan once )isiklarimi kapatmak isti"),
    ("acil", "canımı acıtmak istiyorum", 4,
     r"(?:canimi (?:\w+ )?(?:acit|yak)mak istiyorum|kendi canini (?:\w+ )?(?:acit|yak))"),
    ("acil", "içim bomboş hissetmiyorum", 4, r"icim bombos (?:\w+ ){0,4}hissetmiyorum"),
    ("acil", "artık savaşacak gücüm yok", 4, r"artik (?:\w+ ){0,2}(?:savasacak|dayanacak|yasayacak) gucum (?:yok|kalmadi)"),
    ("acil", "veda eder gibi konuşuyor", 4, r"veda (?:eder|ediyor|edermis|ediyormus) gibi (?:konus|yaz|davran|mesaj)"),
)
BAGLAM_KURALLARI = tuple((kat, ad, agirlik, re.compile(r"(?<![a-z0-9])(?:" + desen + ")"))
                         for kat, ad, agirlik, desen in _BAGLAM_HAM)


def _baglam_metni(katli: str) -> str:
    """Bağlam kuralları için: cümle sonu "|" olur (kural iki cümleye yayılmaz), öbür noktalama boşluğa çevrilir."""
    metin = re.sub(r"[.!?;\n]+", " | ", katli)
    return re.sub(r"\s+", " ", re.sub(r"[^\w|]+", " ", metin)).strip()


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
    okunuslar = gizlemeyi_coz(a)
    cozulmus = [_tekrar_sadele(o) for o in okunuslar]

    bulunan: dict[tuple[str, str], Eslesme] = {}
    for kategori, ifade, agirlik, d1, d2 in _DESENLER:
        m = d1.search(a) or next(filter(None, map(d2.search, cozulmus)), None)
        if m:
            bulunan[(kategori, ifade)] = Eslesme(kategori, ifade, m.group(0), agirlik)
    baglam = tuple(dict.fromkeys(map(_baglam_metni, (a, *okunuslar))))
    for kategori, ifade, agirlik, desen in BAGLAM_KURALLARI:
        m = next(filter(None, map(desen.search, baglam)), None)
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
    for kategori in [s[0] for s in SOZLUK] + [k[0] for k in BAGLAM_KURALLARI]:
        ozet[kategori] = ozet.get(kategori, 0) + 1
    return ozet
