"""v3.28: kişi adlarını YALNIZCA yapay zekâya giden kopyada takma adla değiştirir ("Ali" -> "[kişi 1]").

- Veritabanındaki metin ve yetkilinin gördüğü bildirim DEĞİŞMEZ.
- maskele(metin) -> (maskeli_metin, {"[kişi 1]": "Ali", ...}). Eşleme tablosu yalnızca bellektedir; gönderilmez, kaydedilmez.
- geri_koy(metin, tablo): yapay zekânın özetindeki takma adları yeniden gerçek adlara çevirir.
- Kural ve ad listesiyle çalışır: her adı yakalayacağı GARANTİ EDİLEMEZ (günlük kelimeye benzeyen küçük harfli adlar, lakaplar).
- Liste dosyaları (isim_verisi/) okunamazsa istisna fırlatır; çağıran bu durumda metni HİÇ göndermez.
"""
from __future__ import annotations

import functools
import re
from pathlib import Path

VERI = Path(__file__).with_name("isim_verisi")

# Hem ad hem günlük kelime olan yaygın adlar: küçük harfle yazılmışsa yalnızca kişiye işaret eden bağlamda maskelenir.
_KARISIK = frozenset("""ada anıl asil ateş aydın aya ayaz bahar barış başak bayan bilge bulut cesur ceylan coşkun can çağ çağrı çiçek çınar
damla demet demir deniz derin devrim dilek doğa doğan doğuş duru duygu ege engin erdem evin eylem eylül ezel fidan gonca gurbet
gül güler güneş güney gönül hanım hasret hava hayat hazar ışık iklim ilke inci ipek irmak ırmak kader kaplan kardelen kasım kaya kumsal
kurt kutlu kuzey lale maya mavi mazlum melek mert metin mine nadir narin naz nazlı nefes nehir neşe nida nisan nur onur ozan ömür önder
özge özgür özlem öykü parla peri petek pınar pırıl polat ramazan rüya rüzgar rüzgâr saadet sadık savaş sevda sevgi sevim simge sultan
şahin şirin tan taş toprak tunç tutku tuna ufuk umut uygar uzay ülkü ümit yalın yağmur yaman yaprak yaşar yazan yıldız veli edip ulaş rıza emin kerim sabri nazım berat miraç yiğit yüksel zafer zeki""".split())
# Kişi adı olmayan, büyük harfle ya da kesme işaretiyle yazılabilen sözcükler
_AD_DEGIL = frozenset("""instagram whatsapp tiktok snapchat discord youtube twitter facebook google telegram roblox minecraft valorant pubg
fortnite netflix spotify zoom twitch reddit steam cs counter strike brawl stars eba meb lgs yks tyt ayt cimer tübitak tubitak groq
türkiye türk türkçe kürt kürtçe arap arapça suriye suriyeli alevi sünni roman müslüman hristiyan atatürk allah kuran ingilizce almanca
matematik fizik kimya biyoloji tarih coğrafya edebiyat felsefe beden fen din müzik resim teneffüs istanbul ankara izmir bursa antalya adana
konya mersin gaziantep diyarbakır van kayseri samsun trabzon eskişehir
okul lise ortaokul ilkokul sınıf müdür öğretmen hoca hocam öğrenci arkadaş abi abla anne baba annem babam kardeşim kuzenim
pazartesi salı çarşamba perşembe cuma cumartesi pazar ocak şubat mart mayıs haziran temmuz ağustos eylülde ekim aralık
ben sen o biz siz onlar bana beni benim benimle bende benden sana seni senin seninle sende ona onu onun onunla onda ondan bize bizi bizim bizimle
bizde bizden size sizi sizin onları onların onlara onlardan bu şu bunu şunu buna bunun bunlar şunlar bir biri birisi birkaç bazı bazıları hiç hiçbir
hiçkimse kimse kimseye kimsenin herkes herkese herkesin hepsi her hep çok az daha en ve veya ya ile ama fakat çünkü eğer ki de da mi mı mu mü
ne neden niye nasıl niçin kim kime kimi hangi nerede nereye zaman bugün dün yarın sabah akşam gece şimdi sonra önce artık yine gene eve evde evden sürekli bazen internet internette sosyal medya mesaj örn örneğin varsa
evet hayır lütfen merhaba selam yani zaten sadece gibi kadar için diye değil var yok olan olarak dedi diyor diyorlar sayın iyi kötü ayrıca hatta""".split())
_YER = r"(?:lise\w*|ortaokul\w*|ilkokul\w*|okulu\w*|mahalle\w*|sokağ\w*|cadde\w*|park[ıi]\w*|kolej\w*|dershane\w*|kurs[u]\w*)"
_UNVAN = r"(?:hoca(?:m|ya|yı|nın|dan|yla)?|öğretmen(?:e|i|in|im|den|le)?|abi\w{0,4}|abla\w{0,4}|bey\w{0,4}|hanım\w{0,4}|amca\w{0,4}|teyze\w{0,4})"
_KISI_SONRA = re.compile(r"\s+(?:(?:hep|sürekli|yine|gene|dün|bugün|her\s+gün|çok|da|de)\s+)?(?:bana|beni|benimle|benim|bize|bizi|bizimle|(?:ve|ile)\s+(?:arkadaş|onun)|isimli|adlı|adında|isminde|lakaplı|denen|diye\s+bir[iı]?)\b")
_ADI_ONCE = re.compile(r"\b(?:adı|ismi|adım|ismim|soyadı|lakabı)\s*[:=]?\s*$")
_ADLI_SONRA = re.compile(r"\s+(?:isimli|adlı|adında|isminde|lakaplı)\b")
# Klavye vuruşu ad sayılmaz (Hdshhaa, asdfgh): saklansaydı yapay zekâ anlamsız metni ayırt edemezdi.
_ANLAMSIZ = re.compile(r"[bcçdfgğhjklmnprsştvyzqwx]{4}|^[^aeıioöuüâîû]+$|(.{2})\1\1|asd|qwe|zxc|jkl")
_EMIN_SONRA = re.compile(r"\s*(?:değil|mi|ol)")
_AY_SONRA = re.compile(r"\s*(?:\d|ay[ıi]|ayl)")
# Adlara gelen çekim ekleri (kesme işareti kullanılmadan): alinin, mehmete, zeyneple, burakla...
_EK = re.compile(r"(?:n?[ıiuü]n|s?y?l[ae]|[yn]?[ıiuü]|[yn]?[ae]|[dt][ae](?:n|ki\w*)?|g[ıiuü]l\w*|l[ae]r\w*|[yn]?l[ae]|[ıiuü]m|c[ıiuü][mğ]\w*)")
_BILESIK = re.compile(r"(\w{3,})(?:can|nur|naz|su|han|gül|ali|cem)")
_SOZCUK = re.compile(r"[^\W\d_]+(?:['’`´][^\W\d_]+)?")
_ASCII = str.maketrans("çğıöşüâîû", "cgiosuaiu")
_ETIKET = re.compile(r"\[(?:kişi|yer) (\d+)\]", re.I)


def kucuk(s: str) -> str:
    """Türkçe küçük harf: İ->i, I->ı."""
    return s.replace("İ", "i").replace("I", "ı").lower().replace("i̇", "i")


@functools.lru_cache(maxsize=1)
def _listeler() -> tuple[frozenset[str], frozenset[str], frozenset[str], frozenset[str]]:
    """(kesin adlar, büyük harfle yazılınca ad sayılanlar, günlük kelime kökleri, hem ad hem kelime olanlar)."""
    adlar = frozenset((VERI / "adlar.txt").read_text(encoding="utf-8").split())
    kelimeler = frozenset((VERI / "kelimeler.txt").read_text(encoding="utf-8").split())
    yaygin = frozenset((VERI / "yaygin_adlar.txt").read_text(encoding="utf-8").split())
    if len(adlar) < 1000 or len(kelimeler) < 10000 or len(yaygin) < 300:
        raise RuntimeError("Ad listesi eksik.")
    kesin = {a for a in adlar if a in yaygin or not _bilinen(a, kelimeler)} - _KARISIK - _AD_DEGIL
    kesin |= {a.translate(_ASCII) for a in kesin if len(a) >= 4 and a.translate(_ASCII) not in kelimeler}   # ayse, cagan
    karisik_ascii = {a.translate(_ASCII) for a in _KARISIK if len(a) >= 5 and a.translate(_ASCII) not in kelimeler}
    return (frozenset(kesin - _AD_DEGIL), frozenset((adlar | _KARISIK | karisik_ascii) - _AD_DEGIL), kelimeler,
            _KARISIK | karisik_ascii)


def _bilinen(k: str, kelimeler: frozenset[str], en_az: int = 4) -> bool:
    return k in kelimeler or any(k[:n] in kelimeler for n in range(en_az, len(k)))


def _kok(k: str, kume: frozenset[str], kelimeler: frozenset[str], cekimli: bool = True) -> str:
    """k bir ad ya da ek almış bir adsa adın kendisi, değilse boş. 3 harfli adlarda (ali, can) yalnız belirgin ekler sayılır."""
    if k in kume:
        return k
    b = _BILESIK.fullmatch(k)                               # Kerimcan, Elifnaz
    if b and b.group(1) in kume and k not in kelimeler:
        return k
    if cekimli:
        for n in range(len(k) - 1, 2, -1):
            if k[:n] in kume and _EK.fullmatch(k[n:]) and not (k in kelimeler) and not (n == 3 and len(k) - n < 2):
                return k[:n]
    return ""


def _isaretle(metin: str) -> list[tuple[int, int, str]]:
    """Kişi/yer adı sayılan parçalar: (başlangıç, bitiş, 'kişi'|'yer'). Ad + soyad tek parçadır."""
    kesin, adlar, kelimeler, karisik = _listeler()
    parcalar = list(_SOZCUK.finditer(metin))
    harf = [c for c in metin if c.isalpha()]
    hepsi_buyuk = len(harf) > 3 and sum(c.isupper() for c in harf) / len(harf) > 0.6
    sonuc: list[list] = []
    onceki_bitis = -1            # önceki işaretli adın bitişi (eksizse soyadı aranır)
    for m in parcalar:
        ham = re.sub("[’`´]", "'", m.group(0))
        yazim, ayrac, _ = ham.partition("'")
        k = kucuk(yazim)
        tek = re.sub(r"(.)\1{2,}", r"\1", k)              # aliii -> ali
        uzatilmis, k = tek != k, tek
        b, s = m.start(), m.start() + len(yazim)
        sonra, once = kucuk(metin[m.end():m.end() + 24]), kucuk(metin[max(0, b - 20):b])
        buyuk = yazim[0].isupper() and not hepsi_buyuk
        kisaltma = len(yazim) > 1 and yazim.isupper() and not hepsi_buyuk and len(yazim) <= 5 and k not in adlar
        bitisik = onceki_bitis >= 0 and metin[onceki_bitis:b].strip(" ") == "" and b > onceki_bitis
        okul_yer = buyuk and bool(re.match(rf"(?:\s+[^\W\d_]+)?\s+{_YER}", sonra))      # "Cumhuriyet Lisesi", "Yunus Emre Anadolu Lisesi"
        if (k in _AD_DEGIL or yazim.lower() in _AD_DEGIL or kisaltma) and not okul_yer:
            if not (_ADLI_SONRA.match(sonra) and buyuk):
                onceki_bitis = -1
                continue
        basta = not (t := metin[:b].rstrip(" \t\"'“”‘’(-•*")) or t[-1] in ".!?:;\n…"
        kok = k if okul_yer else ""
        if kok:
            pass
        elif k == "emin" and _EMIN_SONRA.match(sonra):
            pass
        elif ayrac:
            if k in kesin or (k in adlar and (buyuk or k in karisik)) or (buyuk and not _bilinen(k, kelimeler)) or (
                    hepsi_buyuk and k in adlar):
                kok = k
        else:
            kok = _kok(k, kesin, kelimeler)
            if not kok and buyuk and len(k) > 1:
                if _kok(k, karisik, kelimeler):
                    kok = "" if (k in ("eylül", "nisan", "kasım", "ocak") and _AY_SONRA.match(sonra)) else _kok(k, karisik, kelimeler)
                elif not basta and (g := _kok(k, adlar, kelimeler)):
                    kok = g
                elif len(k) > 2 and not _bilinen(k, kelimeler, 3 if basta else 4) and not _ANLAMSIZ.search(k):
                    kok = k                                 # sözlükte olmayan, büyük harfli sözcük (Welat, Hiranur)
            if not kok and k in karisik and _KISI_SONRA.match(sonra):
                kok = k                                     # "deniz bana vurdu"
            if not kok and hepsi_buyuk and k in karisik and _KISI_SONRA.match(sonra):
                kok = k
        if not kok and len(k) > 1 and (buyuk or k in adlar) and re.match(rf"\s+{_UNVAN}\b", sonra) and not (
                basta and _bilinen(k, kelimeler) and k not in adlar):
            kok = k                                         # "tuğçe hanım", "Şenol hoca"
        if not kok and len(k) > 1 and (_ADLI_SONRA.match(sonra) or (_ADI_ONCE.search(once) and (buyuk or k in adlar))):
            kok = k                                         # "memo lakaplı", "adı Rojda"
        if not kok and bitisik and buyuk and len(k) > 1:
            kok = _kok(k, adlar, kelimeler) or k            # soyadı: "Ahmet Yılmaz"
        if not kok:
            onceki_bitis = -1
            continue
        s = b + (len(yazim) if uzatilmis or ayrac else len(kok))
        yer = okul_yer
        if bitisik and sonuc and yazim[0].isupper():
            sonuc[-1][1] = s
            sonuc[-1][2] = "yer" if yer else sonuc[-1][2]
        else:
            sonuc.append([b, s, "yer" if yer else "kişi"])
        onceki_bitis = s if s == m.end() else -1
    return [tuple(x) for x in sonuc]


def maskele(metin: str) -> tuple[str, dict[str, str]]:
    metin = metin or ""
    tablo: dict[str, str] = {}
    anahtarlar: dict[str, str] = {}      # küçük harfli ad ya da "ad soyad" -> etiket
    no = max((int(x) for x in _ETIKET.findall(metin)), default=0)      # öğrenci "[kişi 1]" yazdıysa çakışma olmasın
    cikti, son = [], 0
    for b, s, tur in _isaretle(metin):
        gorunen = metin[b:s]
        anahtar = " ".join(re.sub(r"(.)\1{2,}", r"\1", kucuk(gorunen)).split())
        etiket = anahtarlar.get(anahtar)
        if etiket is None and " " not in anahtar:         # daha önce "Ahmet Yılmaz" geçtiyse "Ahmet" aynı kişidir
            uyan = {e for a, e in anahtarlar.items() if anahtar in a.split()}
            etiket = uyan.pop() if len(uyan) == 1 else None
        if etiket is None:
            no += 1
            etiket = f"[{tur} {no}]"
            tablo[etiket] = gorunen
        anahtarlar.setdefault(anahtar, etiket)
        cikti += [metin[son:b], etiket]
        son = s
    cikti.append(metin[son:])
    return "".join(cikti), tablo


def geri_koy(metin: str, tablo: dict[str, str]) -> str:
    """Takma adları gerçek adlara çevirir; tek geçişte yapar (yerine konan metin yeniden taranmaz)."""
    if not metin or not tablo:
        return metin or ""
    ters = {(kucuk(e[1:-1].split()[0]), e[1:-1].split()[1]): ad for e, ad in tablo.items()}
    return re.sub(r"\[\s*(kişi|yer)\s*(\d+)\s*\]|\b(kişi|yer)\s(\d+)\b",
                  lambda m: ters.get((kucuk(m.group(1) or m.group(3)), m.group(2) or m.group(4)), m.group(0)), metin, flags=re.I)
