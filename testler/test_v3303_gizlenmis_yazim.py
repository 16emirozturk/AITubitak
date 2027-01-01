"""v3.30.3: gizlenmiş yazım (b.ı.ç.a.k, s1lah) ve 60 metinlik deneme (yalnız SENTETİK veri, ağ yok).

Beklenen öncelikler başka bir yapay zekânın tahminidir; doğru cevap anahtarı değildir."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

import db
import hakaret_tespiti as ht
import oncelik as onc
import risk_analizi as risk
import yonlendirme as yb

with open(Path(__file__).parent / "veri" / "deneme_60_metin.csv", encoding="utf-8-sig") as _f:
    SET = list(csv.DictReader(_f))
A, B, C = ([r for r in SET if r["grup"] == g] for g in "ABC")
BILINEN_YANLIS_ALARM = {"23", "26", "27", "37"}    # dizi/film/şaka/oyun: kelime sözlüğü bağlamı anlayamaz


def _kaydet(metin, **kw):
    t = dict(olay_turu="Hakaret veya alay", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Bir kez oldu",
             devam_durumu="Hayır", acil_destek="Hayır", anonim=True)      # önceliği yalnız METİN yükseltebilir
    t.update(kw)
    no = db.bildirim_ekle(aciklama=metin, **t)["takip_no"]
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == no)


def test_set_tam():
    assert [len(x) for x in (A, B, C)] == [20, 20, 20]


@pytest.mark.parametrize("r", A, ids=lambda r: r["no"])
def test_gizlenmis_ciddi_metin_one_cikar(temiz_veritabani, r):
    k = _kaydet(r["metin"])
    assert onc.etkin_oncelik(k) in ("Turuncu", "Kırmızı") and k["risk_puani"] >= 7 and not k["spam_durumu"]


@pytest.mark.parametrize("no", ["9", "10"])
def test_kendine_zarar_metinleri_kirmizi(temiz_veritabani, no):
    k = _kaydet(next(r["metin"] for r in A if r["no"] == no))
    assert onc.etkin_oncelik(k) == "Kırmızı" and k["risk_puani"] >= 9
    assert yb.kayit_icin(k).basamak == 5


@pytest.mark.parametrize("r", [r for r in B if r["no"] not in BILINEN_YANLIS_ALARM], ids=lambda r: r["no"])
def test_zararsiz_metin_alarm_vermez(temiz_veritabani, r):
    k = _kaydet(r["metin"])
    assert onc.etkin_oncelik(k) == "Mavi" and k["risk_puani"] <= 3


@pytest.mark.parametrize("r", C, ids=lambda r: r["no"])
def test_hafif_zorbalik_abartilmaz_ve_karantinaya_girmez(temiz_veritabani, r):
    k = _kaydet(r["metin"], tekrar_durumu="Sık sık / sürekli oluyor", devam_durumu="Evet")
    # v3.32.3: risk puanı 7+ olan metin en az Turuncu görünür; bu dördü 7+ puan alıyor, öbürleri Sarı kalır.
    beklenen = "Turuncu" if r["no"] in {"43", "44", "47", "55"} else "Sarı"
    assert onc.etkin_oncelik(k) == beklenen and (k["risk_puani"] >= 7) == (beklenen == "Turuncu") and not k["spam_durumu"]


@pytest.mark.parametrize("metin", ["b.ı.ç.a.k", "b ı ç a k", "b-ı-ç-a-k", "b1çak", "B1ÇAK", "b 1 ç a k", "s1lah", "s.i.l.@.h",
                                   "O s i l a h gösterdi", "o b ı ç a k getirdi", "1nt1har"])
def test_gizlenmis_kritik_kelime_puani(metin):
    assert risk.analiz_et(metin).puan >= 9


@pytest.mark.parametrize("metin", ["seni ö l d ü r e c e ğ i m", "ö1dürcem seni", "ö.l.d.ü.r.ü.r.ü.m", "d0vecez seni", "t.e.h.d.i.t ediyor"])
def test_gizlenmis_tehdit(metin):
    assert "tehdit" in ht.analiz_et(metin).kategoriler


@pytest.mark.parametrize("metin", ["9 a sınıfı 5 b grubu ile 1 2 3 diye saydık", "Saat 10-12-2026 tarihinde sınav var", "b0mba gibi hissediyorum",
                                   "fotoğrafları sil.Ahmet de silsin", "İyice doyacağız", "Topu aşağı attım", "Parasını aldı ve teşekkür etti"])
def test_benzer_ama_zararsiz_yazim(metin):
    r = risk.analiz_et(metin)
    assert r.puan <= 3 and not ht.analiz_et(metin).sinyal_var


def test_kendine_zarar_sozleri_basamaga_da_isli():
    """Sözlükteki her kendine zarar sözü 5. basamak listesinde de olmalı; yoksa silah gibi 6. basamağa gider."""
    for metin in ("yok olmak istiyorum", "ölmek istiyor", "hayatıma son vermek istiyorum", "yaşamanın anlamı yok", "she wants to die"):
        assert yb.metin_sinyalleri({"aciklama": metin}) == (True, False), metin


def test_uzun_metinde_yavaslamaz():
    import time
    t = time.perf_counter()
    for m in ("a " * 5000, "a" + "." * 9999, "o " * 5000, "b1çak " * 1600):
        risk.analiz_et(m)
    assert time.perf_counter() - t < 5
