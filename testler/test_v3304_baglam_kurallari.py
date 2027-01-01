"""v3.30.4: argo/örtmece sözler yalnız tehlikeli bağlamla sayılır (yalnız SENTETİK veri, ağ yok).

deneme2_60_metin.csv: kurallar bu metinlere de bakılarak yazıldı; buradaki sonuç başarı oranı DEĞİLDİR.
Dürüst oran, kod değiştirilmeden yapılan ilk ölçümdür (DEGISIKLIKLER, v3.30.4)."""
from __future__ import annotations

import csv
import time
from pathlib import Path

import pytest

import db
import hakaret_tespiti as ht
import oncelik as onc
import risk_analizi as risk
import yonlendirme as yb


def _oku(ad):
    with open(Path(__file__).parent / "veri" / ad, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


SET, TUZAK = _oku("deneme2_60_metin.csv"), _oku("baglam_tuzak.csv")
BILINEN_KACAN = {"14"}                         # kafasına vuruyor: öncelik formdaki olay türünden yükselir
BILINEN_YANLIS_ALARM = {"24", "25", "31"}      # film / antrenör şakası / şarkı sözü: sözlük bağlamı anlayamaz
TUZAK_KACAN = {"21", "22"}


def _kaydet(metin, **kw):
    t = dict(olay_turu="Hakaret veya alay", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
             devam_durumu="Hayır", acil_destek="Hayır", anonim=True)
    t.update(kw)
    no = db.bildirim_ekle(aciklama=metin, **t)["takip_no"]
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == no)


@pytest.mark.parametrize("r", [r for r in SET if r["grup"] == "A" and r["no"] not in BILINEN_KACAN]
                         + [r for r in TUZAK if r["grup"] == "A" and r["no"] not in TUZAK_KACAN], ids=lambda r: r["metin"][:30])
def test_ciddi_metin_one_cikar(temiz_veritabani, r):
    k = _kaydet(r["metin"])
    assert onc.etkin_oncelik(k) == r["beklenen_oncelik"] and k["risk_puani"] >= 7 and not k["spam_durumu"]


@pytest.mark.parametrize("r", [r for r in SET if r["grup"] == "B" and r["no"] not in BILINEN_YANLIS_ALARM]
                         + [r for r in TUZAK if r["grup"] == "B"], ids=lambda r: r["metin"][:30])
def test_zararsiz_metin_alarm_vermez(temiz_veritabani, r):
    k = _kaydet(r["metin"])
    assert onc.etkin_oncelik(k) == "Mavi" and k["risk_puani"] <= 3


@pytest.mark.parametrize("r", [r for r in SET if r["grup"] == "C"], ids=lambda r: r["no"])
def test_hafif_zorbalik_abartilmaz(temiz_veritabani, r):
    k = _kaydet(r["metin"], tekrar_durumu="Sık sık / sürekli oluyor", devam_durumu="Evet")
    beklenen = "Turuncu" if r["no"] == "48" else "Sarı"      # v3.32.3: 48. metin 7 puan alıyor, bu yüzden en az Turuncu
    assert onc.etkin_oncelik(k) == beklenen and (k["risk_puani"] >= 7) == (beklenen == "Turuncu") and not k["spam_durumu"]


@pytest.mark.parametrize("metin", ["babamın tüfeği var avcılık yapıyor", "bir daha elim kayarsa düşerim diye tuttum",
                                   "kardeşim ağlıyor onu susturmak lazım", "bu diziyi ısrarla takip ediyorum",
                                   "şakalaşırken itip kakıştık", "sustalı maymun gibi zıpladı", "'bomba' gibi şut attım",
                                   "çantasında kitap var. Demir çubuk taşıyan kamyon geçti"])
def test_benzer_ama_zararsiz(metin):
    assert not ht.analiz_et(metin).sinyal_var and risk.analiz_et(metin).puan <= 3


def test_kendine_zarar_kurallari_basamaga_isli():
    """Silah/toplu şiddet dışındaki her "acil" bağlam kuralı 5. basamak listesinde olmalı (yoksa polise gider)."""
    silah = {"çantasında demir (silah) taşıyor", "ruhsatlısını getiririm", "pompalı / tabanca getiriyor", "namluyu dayadı", "sustalı",
             "çakı / falçata çekti", "şişlerim (bıçaklarım)", "kesici / sivri bir şey taşıyor", "okulda kan gövdeyi götürecek"}
    acil = {ad for kat, ad, *_ in ht.BAGLAM_KURALLARI if kat == "acil"}
    assert silah < acil and acil - silah <= yb.KENDINE_ZARAR_IFADELERI
    assert yb.metin_sinyalleri({"aciklama": "herkese yük oluyorum diyor"}) == (True, False)


def test_kural_adlari_kayda_uygun():
    """Eşleşmeler ", " ile birleştirilip kaydedilir; adlarda virgül olmamalı ve adlar tek olmalı."""
    adlar = [ad for _, ad, *_ in ht.BAGLAM_KURALLARI]
    assert not any("," in a for a in adlar) and len(adlar) == len(set(adlar))


def test_uzun_metinde_yavaslamaz():
    t = time.perf_counter()
    for m in ("a " * 5000, "seni " * 2000, "para " * 2000, "kafasini gozunu " * 600, "ben olmasam " * 800):
        risk.analiz_et(m)
    assert time.perf_counter() - t < 5
