"""v3.26.1: tema betiği iframe içinde (üst belge başka kaynak) kendi belgesine düşer."""
import stil


def test_betik_ust_belge_okunamazsa_kendi_belgesini_kullanir():
    b = stil._TEMA_BETIGI
    assert "window.parent.document.querySelector" in b      # üst belge yalnızca okunabiliyorsa
    assert "catch (e) { d = null; }" in b                     # başka kaynak hatası yutulur
    assert "if (!d) d = document;" in b                       # kendi belgesine düşer
    assert "return;\n  }" not in b.split("var d = null;")[0]  # eski "okunamazsa çık" kalmadı


def test_koyu_etiket_kurallari_var():
    for sinif in (".status-active", ".status-done", ".prio-high", ".pri-orange"):
        assert "html.go-koyu " + sinif in stil.CSS


def test_isi_haritasi_opak_renk():
    import ek_sayfalar, inspect
    kaynak = inspect.getsource(ek_sayfalar)
    assert "rgba(49,95,150" not in kaynak
