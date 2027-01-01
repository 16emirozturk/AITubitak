"""v3.32.2: sade İstatistikler ve Trend sayfaları. Yalnız gösterim değişti; sayılar db özetleriyle aynı olmalı (SENTETİK veri)."""
from __future__ import annotations

import re

import pytest

pytest.importorskip("streamlit.testing.v1")

import app  # noqa: E402
import db  # noqa: E402
import ek_sayfalar  # noqa: E402
import i18n_v3322  # noqa: E402
from test_v32_uygulama import _app, _metin  # noqa: E402

DILLER = ("Türkçe",) + i18n_v3322.DILLER


def _doldur(n: int) -> None:
    turler, ortamlar = list(ek_sayfalar.OLAY_TURLERI), list(ek_sayfalar.ORTAMLAR)
    for i in range(n):
        no = db.bildirim_ekle(anonim=True, olay_turu=turler[i % 3], ortam=ortamlar[i % 2], zaman_bilgisi="Bugün",
                              tekrar_durumu="Bir kez oldu", aciklama="Sınıfta benimle alay ediyorlar.",
                              devam_durumu="Hayır", acil_destek="Hayır")["takip_no"]
        if i % 3 == 0:
            db.durum_ve_birim_guncelle(no, "İnceleniyor" if i % 2 else "Sonuçlandırıldı", "Rehberlik birimi", "test")


def _cubuklar(at) -> dict:
    """Sayfadaki çubuk listelerinin (ad, sayı) çiftleri, göründükleri sırayla."""
    return [re.findall(r"<span>([^<]*)</span><b>(\d+)</b>", str(m.value)) for m in at.markdown if "height:10px" in str(m.value)]


@pytest.mark.parametrize("dil", DILLER)
@pytest.mark.parametrize("sayfa", ("İstatistikler", "Trend ve ortam"))
def test_sayfa_her_dilde_acilir_ve_turkce_kalmaz(temiz_veritabani, sayfa, dil):
    _doldur(12)
    at = _app(sayfa, "kurucu", dil).run()
    assert not at.exception
    if dil != "Türkçe":
        metin = _metin(at)
        kalan = [k for k, v in i18n_v3322.METINLER.items() if len(k) > 12 and k not in v and k in metin]
        assert not kalan


@pytest.mark.parametrize("sayfa", ("İstatistikler", "Trend ve ortam"))
def test_kayit_yokken_hata_vermez(temiz_veritabani, sayfa):
    at = _app(sayfa, "kurucu").run()
    assert not at.exception and at.info and not at.metric


def test_istatistik_sayilari_ozetle_ayni(temiz_veritabani):
    _doldur(12)
    at, s = _app("İstatistikler", "kurucu").run(), db.istatistik_ozeti()
    deger = {m.label: m.value for m in at.metric}
    d = s["durum"]
    assert deger["Gelen bildirim"] == "12"
    assert [int(deger[k]) for k in ("Henüz incelenmedi", "Üzerinde çalışılıyor", "Kapandı")] == [
        d["İnceleme bekliyor"], d["İnceleniyor"] + d["Takip gerekiyor"], d["Sonuçlandırıldı"]] == [8, 2, 2]
    oncelik, tur = _cubuklar(at)[:2]
    assert [a.split(":")[0] for a, _ in oncelik] == ["Kırmızı", "Turuncu", "Sarı", "Mavi"]
    assert {a.split(":")[0]: int(n) for a, n in oncelik} == s["oncelik_seviyesi"]
    assert {a: int(n) for a, n in tur} == s["tur"]
    assert [int(n) for _, n in tur] == sorted(s["tur"].values(), reverse=True)


def test_durum_adlari_dort_karta_tam_dagilir():
    """Yeni bir durum eklenirse kartların toplamı eksik kalmasın."""
    assert set(db.DURUMLAR) == {"İnceleme bekliyor", "İnceleniyor", "Takip gerekiyor", "Sonuçlandırıldı"}


def test_trend_sayilari_ve_gun_sirasi(temiz_veritabani):
    _doldur(12)
    at, o = _app("Trend ve ortam", "kurucu").run(), db.trend_ozeti(90, 5)
    yer, gun = _cubuklar(at)[:2]
    assert {a: int(n) for a, n in yer} == o["ortam"]
    assert [a for a, _ in gun] == ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
    assert [int(n) for _, n in gun] == list(o["haftanin_gunu"].values())


def test_gizleme_siniri_degisince_tablo_degisir(temiz_veritabani):
    _doldur(18)                         # tür × yer hücrelerinin her biri 3 kayıt
    at = _app("Trend ve ortam", "kurucu").run()
    assert "Gizlenen kayıt: 18" in _metin(at)
    at.number_input(key="trend_k").set_value(3).run()
    assert not at.exception and "Gizlenen kayıt" not in _metin(at)


def test_sure_ve_hafta_yazimi(monkeypatch):
    monkeypatch.setattr(app, "_tr", lambda m: m)
    yaz = lambda saat, n=3: app._sure_metni({"n": n, "medyan": saat})  # noqa: E731
    assert [yaz(0, 0), yaz(0.4), yaz(5), yaz(47), yaz(48), yaz(360)] == ["Veri yok", "1 saatten az", "5 saat", "47 saat", "2 gün", "15 gün"]
    assert ek_sayfalar._hafta_basi("2026-H49") == "30.11.2026" and ek_sayfalar._hafta_basi("2026-H53") == "28.12.2026"


def test_cubuk_adi_html_olarak_calismaz(monkeypatch):
    yazilan = []
    monkeypatch.setattr(ek_sayfalar.st, "markdown", lambda m, **_: yazilan.append(m))
    ek_sayfalar.cubuklar({"<script>x</script>": 1})
    assert "<script>" not in yazilan[0]
