"""v3.31: yönlendirme basamağında son kararı yetkili verir (yalnızca SENTETİK veri, ağ yok)."""
from __future__ import annotations

import csv
import io
import re
import sqlite3
import time
from pathlib import Path

import pytest

import db
import guvenlik
import i18n
import i18n_v331
import yonlendirme as yb

APP = str(Path(__file__).resolve().parents[1] / "app.py")
HESAPLAR = {
    "yonetici": {"username": "okul_yonetici", "password_hash": guvenlik.parola_hashle("Yonetici-Test-2026!", 100_000)},
    "kurucu": {"username": "kurucu_test", "password_hash": guvenlik.parola_hashle("Kurucu-Test-2026!", 100_000)},
}
KARAR_SUTUNLARI = ("yonlendirme_karari", "yonlendirme_onerisi", "yonlendirme_karar_veren", "yonlendirme_gerekcesi",
                   "yonlendirme_karar_zamani")
DILLER = [d for d in i18n.LANGUAGES if d != i18n.TR]


def _bildirim(**kw):
    """Varsayılan kayıtta öneri 3. basamaktır (Sarı)."""
    temel = dict(olay_turu="Dışlama", ortam="Sınıfta", zaman_bilgisi="Bugün", tekrar_durumu="Birkaç kez oldu",
                 aciklama="Teneffüste beni oyuna almıyorlar", anonim=True, devam_durumu="Hayır", acil_destek="Hayır")
    temel.update(kw)
    return db.bildirim_ekle(**temel)["takip_no"]


def _kayit(no):
    return next(k for k in db.kayitlari_getir() if k["takip_no"] == no)


def _kaydet(no, karar, oneri=3, veren="", gerekce="", durum="İnceleme bekliyor", birim="Henüz atanmadı"):
    return db.durum_ve_birim_guncelle(no, durum, birim, "okul_yonetici", karar=karar, karar_onerisi=oneri,
                                      karar_veren=veren, karar_gerekcesi=gerekce)


def _karar_gecmisi(no):
    return [g for g in db.gecmisi_getir(no) if g["islem"] == "Yönlendirme kararı (yetkili)"]


# ------------------------------------------------------------------ veritabanı
def test_yeni_kayitta_karar_yok(temiz_veritabani):
    k = _kayit(_bildirim())
    assert yb.kayit_icin(k).basamak == 3                  # öneri var, ama kendiliğinden karar sayılmaz
    assert [k[s] for s in KARAR_SUTUNLARI] == [0, 0, "", "", ""]


def test_oneri_kabul_gerekcesiz_kaydedilir(temiz_veritabani):
    no = _bildirim()
    assert _kaydet(no, 3, veren="  Rehber   öğretmen ") == ["karar"]
    k = _kayit(no)
    assert (k["yonlendirme_karari"], k["yonlendirme_onerisi"], k["yonlendirme_karar_veren"]) == (3, 3, "Rehber öğretmen")
    assert k["yonlendirme_karar_zamani"] and k["son_guncelleme"]
    g, = _karar_gecmisi(no)
    assert g["ayrinti"] == "Henüz karar verilmedi → Aile görüşmesi · Karar veren: Rehber öğretmen · Öneri: Aile görüşmesi"
    assert g["aktor"] == "okul_yonetici"


def test_karar_veren_bos_ise_hesap_adi(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 3)
    assert _kayit(no)["yonlendirme_karar_veren"] == "okul_yonetici"


@pytest.mark.parametrize("karar", [1, 2, 4, 5, 6])
def test_farkli_karar_gerekce_ister(temiz_veritabani, karar):
    no = _bildirim()
    once, gecmis = _kayit(no), db.gecmisi_getir(no)
    with pytest.raises(db.KararEksik):
        _kaydet(no, karar, gerekce="   ", durum="İnceleniyor", birim=db.BIRIMLER[1])
    assert _kayit(no) == once and db.gecmisi_getir(no) == gecmis      # durum/birim dahil hiçbir şey yazılmadı
    assert _kaydet(no, karar, gerekce="Öğrenciyle görüşüldü") == ["karar"]
    assert _kayit(no)["yonlendirme_karari"] == karar
    assert _karar_gecmisi(no)[0]["ayrinti"].endswith("Gerekçe: Öğrenciyle görüşüldü")


def test_ayni_karar_yeniden_yazilmaz_ve_oneri_degisse_de_gerekce_istemez(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 3)
    assert _kaydet(no, 3, oneri=6) == []                               # öneri sonradan yükseldi, karar aynı
    assert _kaydet(no, 3, oneri=6, durum="İnceleniyor") == ["durum"]   # başka alan rahatça kaydedilir
    assert len(_karar_gecmisi(no)) == 1 and _kayit(no)["yonlendirme_onerisi"] == 3


def test_karar_degisir_eski_gerekce_tasinmaz(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 4, veren="A kişisi", gerekce="ilk gerekçe")
    with pytest.raises(db.KararEksik):
        _kaydet(no, 5)
    _kaydet(no, 3, veren="B kişisi")
    k = _kayit(no)
    assert (k["yonlendirme_karari"], k["yonlendirme_karar_veren"], k["yonlendirme_gerekcesi"]) == (3, "B kişisi", "")
    assert len(_karar_gecmisi(no)) == 2                                # eski karar geçmişte durur
    assert "ilk gerekçe" in _karar_gecmisi(no)[1]["ayrinti"]


def test_ayni_kararda_gerekce_eklenebilir(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 3, veren="A kişisi")
    assert _kaydet(no, 3, gerekce="Aile arandı") == ["karar"]
    k = _kayit(no)
    assert (k["yonlendirme_karar_veren"], k["yonlendirme_gerekcesi"]) == ("A kişisi", "Aile arandı")


def test_karar_geri_alinir(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 3)
    assert _kaydet(no, 0) == ["karar"]
    assert [_kayit(no)[s] for s in KARAR_SUTUNLARI] == [0, 0, "", "", ""]
    assert _karar_gecmisi(no)[0]["ayrinti"].startswith("Aile görüşmesi → Henüz karar verilmedi")


def test_basamaksiz_gerekce_sessizce_kaybolmaz(temiz_veritabani):
    no = _bildirim()
    for ek in ({"gerekce": "yazdım"}, {"veren": "A kişisi"}):
        with pytest.raises(db.KararEksik):
            _kaydet(no, 0, **ek)


@pytest.mark.parametrize("karar, oneri", [(7, 3), (-1, 3), (3, 0), (3, 9)])
def test_gecersiz_basamak_reddedilir(temiz_veritabani, karar, oneri):
    no = _bildirim()
    with pytest.raises(ValueError):
        _kaydet(no, karar, oneri=oneri, gerekce="x")
    assert _kayit(no)["yonlendirme_karari"] == 0


def test_karar_verilmezse_eski_cagri_degismez(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 3)
    db.durum_ve_birim_guncelle(no, "İnceleniyor", "Henüz atanmadı", "okul_yonetici")
    assert _kayit(no)["yonlendirme_karari"] == 3


def test_karar_oneriyi_ve_onceligi_degistirmez(temiz_veritabani):
    import oncelik as onc
    no = _bildirim(olay_turu="Tehdit", devam_durumu="Evet")
    once = _kayit(no)
    assert yb.kayit_icin(once).basamak == 6
    _kaydet(no, 1, oneri=6, gerekce="Görüşüldü")
    k = _kayit(no)
    assert yb.kayit_icin(k).basamak == 6 and onc.etkin_oncelik(k) == onc.etkin_oncelik(once) == "Kırmızı"
    assert k["risk_puani"] == once["risk_puani"] and k["durum"] == once["durum"]


def test_csv_karari_icerir_formul_temizlenir(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 4, gerekce="=1+1")
    satir, = csv.DictReader(io.StringIO(db.csv_aktar(db.kayitlari_getir()).decode("utf-8-sig")), delimiter=";")
    assert satir["yonlendirme_karari"] == "4" and not satir["yonlendirme_gerekcesi"].startswith("=")


# ------------------------------------------------------------------ şema: küçük ve geri dönülebilir
def _kararsiz_semaya_dondur():
    """v3.30.4 veritabanının aynısı: karar sütunları yok, şema numarası 6."""
    with sqlite3.connect(db.DB_YOLU) as c:
        for s in KARAR_SUTUNLARI:
            c.execute(f"ALTER TABLE bildirimler DROP COLUMN {s}")


def test_v3304_veritabani_yukselir_kayit_kaybolmaz(temiz_veritabani):
    no = _bildirim()
    once = _kayit(no)
    _kararsiz_semaya_dondur()
    assert not set(KARAR_SUTUNLARI) & set(_kayit(no))
    db.hazirla()
    db.hazirla()                                        # iki kez çalışması zararsız
    assert _kayit(no) == once
    assert _kaydet(no, 3) == ["karar"]


def test_sema_numarasi_ayni_kalir(temiz_veritabani):
    with sqlite3.connect(db.DB_YOLU) as c:
        assert c.execute("PRAGMA user_version").fetchone()[0] == db.SEMA_SURUMU == 6


def test_eski_ve_yeni_yedek_geri_yuklenir(temiz_veritabani):
    no = _bildirim()
    _kararsiz_semaya_dondur()
    eski_yedek = db.veritabani_yedegi_uret()
    db.hazirla()
    _kaydet(no, 4, veren="A kişisi", gerekce="Aileye ulaşılamadı")
    dolu, yeni_yedek = _kayit(no), db.veritabani_yedegi_uret()
    db.veritabani_yedegini_yukle(eski_yedek)            # karar sütunu olmayan yedek
    assert _kayit(no)["yonlendirme_karari"] == 0
    db.veritabani_yedegini_yukle(yeni_yedek)            # karar içeren yedek
    assert _kayit(no) == dolu and len(_karar_gecmisi(no)) == 1


# ------------------------------------------------------------------ kart
def _html(k, tr=lambda s: s):
    h = yb.html_uret(yb.kayit_icin(k), True, tr, k, i18n.format_timestamp)
    return h.split("</style>", 1)[1]


def test_kart_oneri_ve_karari_ayri_gosterir(temiz_veritabani):
    no = _bildirim()
    h = _html(_kayit(no))
    assert yb.T_AI in h and yb.T_KARAR in h and yb.T_KARAR_YOK in h and h.count("yb-buyuk") == 1
    _kaydet(no, 4, veren="A kişisi", gerekce="Aileye ulaşılamadı")
    h = _html(_kayit(no))
    oneri, karar = h.split(yb.T_KARAR)
    assert "<span class='yb-no'>3</span>Aile görüşmesi" in oneri and yb.T_AI in oneri
    assert "<span class='yb-no'>4</span>Psikolog desteği" in karar
    assert "A kişisi" in karar and "Aileye ulaşılamadı" in karar and yb.T_FARKLI in karar
    assert i18n.format_timestamp(_kayit(no)["yonlendirme_karar_zamani"]) in karar
    assert h.count("yb-secili") == 1 and yb.T_KARAR_YOK not in h
    for yasak in ("<button", "<a ", "<form", "<input", "onclick", "href="):
        assert yasak not in h                                          # butonlar pasif kalır


def test_kart_oneri_sonradan_degisirse_o_anki_oneriyi_yazar(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 3)
    assert yb.T_AYNI in _html(_kayit(no)) and yb.T_O_ANKI not in _html(_kayit(no))
    db.durum_ve_birim_guncelle(no, "İnceleniyor", "Henüz atanmadı", "x", nihai_oncelik="Kırmızı")
    h = _html(_kayit(no))
    assert yb.T_FARKLI in h and f"{yb.T_O_ANKI} 3 · Aile görüşmesi" in h


def test_kartta_yazilan_metin_kacisli_ve_cevrilmez(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 4, veren="<b>x</b>", gerekce="<script>alert(1)</script> Aile görüşmesi")
    h = _html(_kayit(no), lambda s: i18n.translate(s, "English"))
    assert "<script>" not in h and "<b>x</b>" not in h
    assert "&lt;script&gt;alert(1)&lt;/script&gt; Aile görüşmesi" in h and "Psychologist support" in h


# ------------------------------------------------------------------ 7 dil
@pytest.mark.parametrize("dil", DILLER)
def test_yeni_metinler_yedi_dilde(dil):
    metinler = {v for ad, v in vars(yb).items() if ad.startswith("T_") and isinstance(v, str)}
    metinler |= {db.KARAR_GEREKCE_GEREK, db.KARAR_BASAMAK_GEREK, db.KARAR_YOK, "Yönlendirme kararı (yetkili)",
                 "Formdaki değişiklikler henüz kaydedilmedi."}
    for m in metinler | set(i18n_v331.METINLER):
        c = i18n.translate(m, dil)
        assert c != m, (dil, m)
        if dil != i18n.EN:
            assert m in i18n.MULTI_CATALOG[dil], (dil, m)
            assert not re.search("[ğşıİ]", c) or dil == "Azərbaycan dili", (dil, c)


def test_ceviri_satirlari_tam():
    for m, satir in i18n_v331.METINLER.items():
        assert len(satir) == 6 and all(s.strip() for s in satir), m


@pytest.mark.parametrize("dil", DILLER)
def test_gecmis_satiri_cevrilir_gerekce_cevrilmez(dil):
    def tr(s): return i18n.translate(s, dil)
    s = yb.karar_notu_cevir("Karar veren: Aile görüşmesi · Öneri: Psikolog desteği · Gerekçe: Aile görüşmesi · Öneri: yok", tr)
    assert s == f"{tr('Karar veren:')} Aile görüşmesi · {tr('Öneri:')} {tr('Psikolog desteği')} · {tr('Gerekçe:')} Aile görüşmesi · Öneri: yok"
    assert yb.karar_notu_cevir("serbest not", tr) == "serbest not"


# ------------------------------------------------------------------ uygulama (AppTest, gerçek tarayıcı değil)
def _app(sayfa="Bildirim inceleme", rol="yonetici", dil="Türkçe"):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["hesaplar"] = HESAPLAR
    at.session_state["ana_menu"] = sayfa
    at.session_state["dil"] = dil
    if rol:
        for a, d in dict(yonetici_giris=True, yonetici_rol=rol, yonetici_adi=HESAPLAR[rol]["username"],
                         son_etkinlik=time.time()).items():
            at.session_state[a] = d
    return at.run()


def _alan(liste, on_ek):
    return next(x for x in liste if (x.key or "").startswith(on_ek))


def _kaydet_dugmesi(at):
    next(b for b in at.button if b.label == "Değişiklikleri kaydet").click()
    return at.run()


def _md(at) -> str:
    return "\n".join(str(x.value) for x in at.markdown)


def test_formda_karar_verilir(temiz_veritabani):
    no = _bildirim()
    at = _app()
    assert not at.exception
    secim = _alan(at.selectbox, "karar_GO-")
    assert secim.label == yb.T_F_BASAMAK and secim.value == 0                   # varsayılan: karar yok
    assert len(secim.options) == 7
    assert any("3 · Aile görüşmesi" in c.value and yb.T_F_NOT in c.value for c in at.caption)
    secim.select(5)
    _alan(at.text_input, "karar_veren_").input("A kişisi")
    _kaydet_dugmesi(at)
    assert any(db.KARAR_GEREKCE_GEREK in e.value for e in at.error)
    assert _kayit(no)["yonlendirme_karari"] == 0
    assert _alan(at.selectbox, "karar_GO-").value == 5                          # seçim kaybolmadı
    assert _alan(at.text_input, "karar_veren_").value == "A kişisi"
    _alan(at.text_input, "karar_gerekce_").input("Öğrenciyle görüşüldü")
    _kaydet_dugmesi(at)
    assert not at.exception and not [e for e in at.error if "gerekçe" in e.value]
    assert _kayit(no)["yonlendirme_karari"] == 5
    md = _md(at)
    assert "Yönlendirme kararı (yetkili)" in md and "A kişisi" in md and "Öğrenciyle görüşüldü" in md
    assert _alan(at.selectbox, "karar_GO-").value == 5 and _alan(at.text_input, "karar_gerekce_").value == ""


def test_baska_alan_kaydedilince_karar_uydurulmaz(temiz_veritabani):
    no = _bildirim()
    at = _app()
    _alan(at.selectbox, "durum_GO-").select("İnceleniyor")
    _kaydet_dugmesi(at)
    k = _kayit(no)
    assert k["durum"] == "İnceleniyor" and k["yonlendirme_karari"] == 0 and not _karar_gecmisi(no)


def test_eski_ekran_baskasinin_kararini_ezmez(temiz_veritabani):
    no = _bildirim()
    at = _app()                                         # ekran açıkken başka bir yetkili karar veriyor
    _kaydet(no, 4, veren="B kişisi", gerekce="Aileye ulaşılamadı")
    _alan(at.selectbox, "durum_GO-").select("İnceleniyor")
    _kaydet_dugmesi(at)
    k = _kayit(no)
    assert k["durum"] == "İnceleniyor" and k["yonlendirme_karari"] == 4 and k["yonlendirme_karar_veren"] == "B kişisi"


@pytest.mark.parametrize("dil", DILLER)
def test_inceleme_ekrani_diger_dillerde(temiz_veritabani, dil):
    no = _bildirim()
    _kaydet(no, 4, veren="A kişisi", gerekce="Aile görüşmesi sonraya kaldı")
    at = _app(dil=dil)
    assert not at.exception
    md = _md(at)
    assert _alan(at.selectbox, "karar_GO-").label == i18n.translate(yb.T_F_BASAMAK, dil)
    assert i18n.translate(yb.T_KARAR, dil) in md and yb.T_KARAR not in md
    assert md.count("Aile görüşmesi sonraya kaldı") == 2                         # kart + geçmiş, çevrilmeden


def test_kurucu_ve_ogrenci_karari_gormez(temiz_veritabani):
    no = _bildirim()
    _kaydet(no, 4, veren="GIZLIKISI", gerekce="GIZLIGEREKCE")
    assert not {"yonlendirme_karari", "yonlendirme_gerekcesi"} & set(db.takip_durumu_getir(no))
    for sayfa in ("Bildirim inceleme", "Kurucu kontrol paneli", "Yönetim günlüğü", "Güvenlik merkezi", "İstatistikler"):
        at = _app(sayfa, rol="kurucu")
        gorunen = _md(at) + " ".join(str(d.value) for d in at.dataframe) + " ".join(c.value for c in at.caption)
        assert "GIZLI" not in gorunen and not [s for s in at.selectbox if (s.key or "").startswith("karar_")], sayfa
    at = _app("Bildirim sorgula", rol="")
    at.text_input[0].input(no)
    next(b for b in at.button if b.label == "Durumu göster").click()
    at.run()
    assert not at.exception and "GIZLI" not in _md(at) and yb.T_KARAR not in _md(at)
