"""Yerel (harici servis/API yok) risk puanı, kısa özet ve spam/test tespiti.

Tamamen kural tabanlıdır: anahtar kelime eşleştirme + bağlam. Yapay zekâ modeli DEĞİLDİR.
Streamlit'e bağımlı değildir; bağımsız test edilebilir.

Güvenlik ilkeleri
- Risk puanı yalnızca inceleme SIRASINA yardım eder; karar, suçlama veya doğrulama değildir.
- Spam/karantina yalnızca GÖRÜNÜM ayrımıdır: kayıt silinmez, kapatılmaz; yetkili tek tıkla geri alabilir
  ve kayıt istatistiklerde "filtrelenen veri" olarak sayılır.
- Herhangi bir risk sinyali, acil destek/devam eden olay bilgisi veya ciddi olay türü varsa kayıt ASLA
  spam sayılmaz (şüpheli durumda insan incelemesine bırakılır).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import hakaret_tespiti as ht

KURAL_SURUMU = "risk-1.2"

SPAM_NEDENI_YETKILI = "Yetkili tarafından karantinaya alındı."

# (ifade, puan). Eşleştirme hakaret_tespiti ile aynı katlama (ı→i, ş→s ...) üzerinden yapılır.
_KRITIK = ("intihar", "kendimi old", "kendime zarar", "yasamak istemiyorum", "olmek istiyorum", "bicak", "silah",
           "bomba", "kendini old", "bilegini kes")
_YUKSEK = ("tehdit", "doverim", "dovecek", "doveceg", "dovdu", "dovuyor", "dovmus", "doverler", "dovulu", "dovuldu", "dayak",
           "bogazimi sik", "harac", "taciz", "paramizi ald", "parami aliyor", "parami aldilar", "oldurece", "oldurur", "santaj", "ifsa", "rezil",
           "zorla", "sapik", "korkuyorum", "korkutuyor")
_ORTA = ("zorbalik", "alay", "hakaret", "disla", "asagila", "yardim", "acil", "her gun", "surekli", "israrla",
         "itti", "vurdu", "tekme", "yalniz birak", "kimse konusmuyor", "mesaj atiyor", "paylasti",
         "vuruyor", "itiyor", "itekle", "tokat at", "tokatla", "yumruk at", "yumrukla", "sacimi cek", "tukur", "celme",
         "ustume yuru", "uzerime yuru", "kilitledi", "lakap tak", "isim tak", "dalga gec", "kufur", "kufret", "sovdu", "sovuyor",
         "calmis", "caldilar", "caliyor")

_SPAM_KELIMELER = re.compile(
    r"\b(test(?!\s+(?:kitab|çöz|sınav|sonu))|testtir|deneme(?!\s+sınav)|denemedir|denemesi|asdf\w*|qwer\w*|zxcv\w*|lorem|ipsum|sdfg\w*|abc+|xyz|jj+|haha+|"
    r"ahah+|hehe+|kkk+|spam\w*)\b", re.I)
_SADECE_ANLAMSIZ = re.compile(r"^[\W\d_]*$")
_DIKEY_KLAVYE = ("asdf", "qwer", "zxcv", "sdfg", "dfgh", "wert", "hjkl", "poiu")

_YUKSEK_TURLER = ("Tehdit", "Fiziksel zorbalık şüphesi")


@dataclass
class RiskAnalizi:
    puan: int = 1
    nedenler: list[str] = field(default_factory=list)
    ozet: str = ""
    spam: bool = False
    spam_nedeni: str = ""
    surum: str = KURAL_SURUMU
    kaynak: str = "yerel"   # "yerel" (kural tabanlı) veya "<saglayici>:<model>" (LLM)


NEDEN_YABANCI = "Metin Türkçe görünmüyor; sözlük yalnızca Türkçedir, insan incelemesi gerekir"
_YABANCI_SOZCUK = frozenset((
    "the and they them he she his her me my is are was were you every after school hit with not that this at in has have a knife gun "      # İngilizce
    "ich mich mir und der die das sie er ist nicht mein meine haben hat wird von mit schule jeden "                     # Almanca
    "je moi mon ma les des est il elle ils pas dans avec tous jours une ecole mes sont m'a m'ont "                      # Fransızca
    "yo mi el la los las es en con por que todos dias escuela una muy ellos han "                                       # İspanyolca
    "meni mene menim mənə məni mənim və edir edirler edirlər deyir deyirler deyirlər döyür döyürlər vururlar "         # Azerbaycanca
    "hər gün məktəbdə").split()) - {"gün", "mi", "o"}


def yabanci_metin_mi(metin: str) -> bool:
    """Kaba tahmin: harflerin çoğu Latin değilse, 'ə' geçiyorsa ya da sık kullanılan en az iki yabancı sözcük varsa True."""
    harfler = [c for c in metin if c.isalpha()]
    if not harfler:
        return False
    if sum(ord(c) > 0x24F for c in harfler) * 2 > len(harfler) or "ə" in metin.lower():
        return True
    sozcuk = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", metin.replace("’", "'").lower())
    yabanci = sum(s in _YABANCI_SOZCUK for s in sozcuk)
    return yabanci >= 2 and yabanci * 5 >= len(sozcuk)


def _say(okunuslar, ifadeler) -> list[str]:
    """İfade kelime başında geçiyorsa eşleşir (ek alabilir): 'alay' ≠ 'kalay'.
    okunuslar: metnin kendisi ve gizleme çözülmüş hâlleri (b.ı.ç.a.k → bicak)."""
    return [i for i in ifadeler if any(re.search(r"(?<![a-z0-9])" + re.escape(i), o) for o in okunuslar)]


def ilk_cumleler(metin: str, maks_karakter: int = 180) -> str:
    """Metnin ilk cümlesi (kısaysa ikincisi de), en fazla `maks_karakter` karakter."""
    temiz = " ".join((metin or "").split())
    if not temiz:
        return ""
    cumleler = [c.strip() for c in re.split(r"(?<=[.!?…])\s+", temiz) if c.strip()]
    ozet = cumleler[0] if cumleler else temiz
    if len(ozet) < 60 and len(cumleler) > 1:
        ozet = f"{ozet} {cumleler[1]}"
    if len(ozet) > maks_karakter:
        ozet = ozet[: maks_karakter - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return ozet


def ozet_uret(metin: str, anahtar_kelimeler=(), olay_turu: str = "") -> str:
    """1-2 cümlelik önizleme: ilk cümle; metin anlamsızsa anahtar kelime/olay türünden türetilir."""
    ilk = ilk_cumleler(metin)
    if ilk and re.search(r"[^\W\d_]{3,}", ilk):
        return ilk
    parcalar = []
    if olay_turu:
        parcalar.append(f"Olay türü: {olay_turu}.")
    if anahtar_kelimeler:
        parcalar.append("Anahtar kelimeler: " + ", ".join(list(anahtar_kelimeler)[:5]) + ".")
    return " ".join(parcalar) or "Açıklama anlaşılır bir metin içermiyor."


def _spam_mi(metin: str, katli: str, *, olay_turu: str, tekrar_durumu: str, devam_durumu: str, acil_destek: str,
             risk_var: bool) -> tuple[bool, str]:
    """Muhafazakâr: yalnızca açıkça anlamsız/test/şaka metinleri ve risk işareti yoksa."""
    # v3.5: yalnızca METİNDEKİ risk işareti korur. Form cevapları (tür, acil destek, devam) spam kararını
    # engellemez: anlamsız metin, formda ne seçilmiş olursa olsun karantinaya girer. Acil/devam işaretli
    # karantina kayıtları panelde ayrıca uyarılır (bkz. acil_isaretli_karantina).
    if risk_var:
        return False, ""
    temiz = " ".join((metin or "").split())
    harfler = re.findall(r"[^\W\d_]", temiz)
    sozcukler = re.findall(r"[^\W\d_]+", temiz)
    if _SADECE_ANLAMSIZ.match(temiz):
        return True, "Metin yalnızca rakam, noktalama veya sembollerden oluşuyor."
    if len(harfler) < 4:
        return True, "Metin çok kısa ve anlamsız."
    if len(set("".join(harfler).lower())) <= 2 and len(harfler) >= 4:
        return True, "Metin aynı karakterlerin tekrarından oluşuyor."
    if len(sozcukler) == 1 and len(sozcukler[0]) >= 5:
        s = sozcukler[0].lower()
        if any(k in s for k in _DIKEY_KLAVYE) or (re.fullmatch(r"[a-z]+", ht._katla(s)) and not re.search(r"[aeiou]", ht._katla(s))):
            return True, "Metin rastgele tuş vuruşlarına benziyor."
    eslesen = _SPAM_KELIMELER.findall(temiz)
    if eslesen and len(sozcukler) <= 8:
        return True, "Metin test veya deneme ifadesi içeriyor."
    # v3.29: kısa olmak tek başına spam nedeni DEĞİLDİR ("Beni dövdüler" karantinada kalıyordu).
    return False, ""


def analiz_et(metin: str, *, olay_turu: str = "", tekrar_durumu: str = "", devam_durumu: str = "",
              acil_destek: str = "", ht_analiz: ht.Analiz | None = None, llm=None) -> RiskAnalizi:
    """Metin ve form bilgilerinden risk puanı (1-10), kısa özet ve spam değerlendirmesi üretir."""
    ht_analiz = ht_analiz or ht.analiz_et(metin or "")
    katli = ht.deyimleri_cikar(ht._katla(metin or ""))
    r = RiskAnalizi()
    puan = 1.0

    okunuslar = (katli, *ht.gizlemeyi_coz(katli))
    kritik, yuksek, orta = _say(okunuslar, _KRITIK), _say(okunuslar, _YUKSEK), _say(okunuslar, _ORTA)
    if kritik:
        puan = max(puan, 9)
        r.nedenler.append("Kritik anahtar kelime: " + ", ".join(kritik[:3]))
    if yuksek:
        puan = max(puan, 6) + min(len(yuksek) - 1, 2) * 0.5
        r.nedenler.append("Yüksek riskli anahtar kelime: " + ", ".join(yuksek[:3]))
    if orta:
        puan = max(puan, 3) + min(len(orta) - 1, 3) * 0.5
        r.nedenler.append("Zorbalık/destek anahtar kelimesi: " + ", ".join(orta[:3]))

    # hakaret_tespiti sinyali (kategori ve ağırlık dikkate alınır)
    ht_taban = {"Acil": 9, "Yüksek": 7, "Orta": 4, "Düşük": 3, "Sinyal yok": 1}[ht_analiz.oncelik]
    if ht_taban > 1:
        puan = max(puan, ht_taban)
        r.nedenler.append(f"Metin sinyali: {ht_analiz.oncelik}")

    if olay_turu in _YUKSEK_TURLER:
        puan += 1
        r.nedenler.append(f"Olay türü: {olay_turu}")
    if tekrar_durumu == "Sık sık / sürekli oluyor":
        puan += 1.5
        r.nedenler.append("Sık/sürekli tekrar")
    elif tekrar_durumu == "Birkaç kez oldu":
        puan += 0.5
        r.nedenler.append("Birkaç kez tekrar")
    if devam_durumu == "Evet":
        puan += 1.5
        r.nedenler.append("Olay devam ediyor")
    if acil_destek == "Evet":
        puan = max(puan, 9)
        r.nedenler.append("Acil yetişkin desteği istendi")
    if "Emin değilim" in (devam_durumu, acil_destek) and puan < 4:
        puan = 4   # belirsizlik düşük risk sayılmaz
        r.nedenler.append("Belirsiz bilgi; düşük risk varsayılmadı")

    if yabanci_metin_mi(metin or ""):
        puan = max(puan, 4)   # sözlük neredeyse yalnız Türkçedir: okunamayan metin düşük risk sayılmaz
        r.nedenler.append(NEDEN_YABANCI)

    r.puan = int(max(1, min(10, round(puan + 1e-9))))
    risk_var = bool(kritik or yuksek or orta or ht_analiz.sinyal_var)   # yalnızca METİN işaretleri
    r.spam, r.spam_nedeni = _spam_mi(metin, katli, olay_turu=olay_turu, tekrar_durumu=tekrar_durumu,
                                     devam_durumu=devam_durumu, acil_destek=acil_destek, risk_var=risk_var)
    if r.spam:
        r.puan = 1
        r.nedenler = [r.spam_nedeni]
    anahtar = kritik + yuksek + orta + [e for e in ht_analiz.ifadeler if e not in kritik + yuksek + orta]
    r.ozet = ozet_uret(metin, anahtar, olay_turu)
    if llm is not None:
        _llm_birlestir(r, llm, korumali=risk_var)
    return r


def _llm_birlestir(r: RiskAnalizi, llm, korumali: bool) -> None:
    """LLM sonucunu uygular; yerel güvenlik tabanını korur.

    - Puan: LLM puanı kullanılır; yerel puan >= 7 ise puan bunun altına DÜŞMEZ (model hatasına karşı).
    - Spam: LLM spam derse VE metinde yerel risk işareti yoksa (form cevapları engellemez).
    - Özet: LLM özeti (hassas veri maskelenmiş olarak)."""
    yerel_puan = r.puan
    yerel_spam = r.spam
    spam = bool(llm.spam) and not korumali
    puan = llm.puan if (yerel_puan < 7 or spam) else max(llm.puan, yerel_puan)
    from guvenlik import hassas_veri_maskele
    ozet = hassas_veri_maskele(llm.ozet)[0]
    r.kaynak = llm.kaynak
    r.ozet = ozet or r.ozet
    r.spam = spam
    korunan_spam = bool(llm.spam) and not spam
    r.spam_nedeni = (llm.spam_nedeni or "Yapay zekâ: anlamsız, test veya şaka içeriği.") if spam else ""
    r.puan = 1 if spam else puan
    if spam:
        r.nedenler = [r.spam_nedeni]
    else:
        r.nedenler = [f"Yapay zekâ risk puanı: {llm.puan}/10"] + [n for n in r.nedenler if not n.startswith("Yapay")]
        if korunan_spam:
            r.nedenler.append("Yapay zekâ spam dedi; ancak metindeki risk işareti nedeniyle karantinaya alınmadı")
        if yerel_spam and not spam:
            r.nedenler.append("Yerel kural spam dedi; yapay zekâ anlamlı buldu, karantinaya alınmadı")


def kayit_risk(k: dict) -> int:
    """Kayıtlı puan varsa onu, eski kayıtlarda ekranda hesaplanan puanı döndürür (DB'ye yazılmaz)."""
    try:
        kayitli = int(k.get("risk_puani") or 0)
    except (TypeError, ValueError):
        kayitli = 0
    if kayitli > 0:
        return kayitli
    return analiz_et(k.get("aciklama", ""), olay_turu=k.get("olay_turu", ""),
                     tekrar_durumu=k.get("tekrar_durumu", ""), devam_durumu=k.get("devam_durumu", "") or "",
                     acil_destek=k.get("acil_destek", "") or "").puan


def karantinada_mi(k: dict) -> bool:
    return (k.get("spam_durumu") or "") == "karantina"


def risk_seviyesi_etiketi(puan: int) -> str:
    return "Yüksek" if puan >= 7 else "Orta" if puan >= 4 else "Düşük"


def sekme_ayir(kayitlar: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Kayıtları (acil/öncelikli, genel, karantina) olarak ayırır. Hiçbir kayıt düşürülmez:
    her kayıt tam olarak bir listede yer alır. Acil liste risk puanına göre (yüksekten) sıralanır."""
    import oncelik as onc   # yerel içe aktarma: modüller arası döngüyü önler

    acil, genel, karantina = [], [], []
    for k in kayitlar:
        if karantinada_mi(k):
            karantina.append(k)
        elif (k.get("durum") != "Sonuçlandırıldı"
              and (onc.etkin_oncelik(k) in ("Kırmızı", "Turuncu") or kayit_risk(k) >= 7)):
            acil.append(k)
        else:
            genel.append(k)
    acil.sort(key=lambda k: (kayit_risk(k), onc.SEVIYE_SIRASI.get(onc.etkin_oncelik(k), 0),
                             k.get("olusturma_zamani", "")), reverse=True)
    return acil, genel, karantina


def acil_isaretli_karantina(kayitlar: list[dict]) -> list[dict]:
    """Karantinada olup öğrencinin 'acil destek' veya 'devam ediyor' dediği kayıtlar (gözden geçirilmeli)."""
    return [k for k in kayitlar if karantinada_mi(k) and k.get("durum") != "Sonuçlandırıldı"
            and ((k.get("acil_destek") or "") == "Evet" or (k.get("devam_durumu") or "") == "Evet")]
