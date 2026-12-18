"""v3.25: kullanılan her arayüz metninin 5 ek dilde de karşılığı olmalı (İngilizce yedeğe düşmemeli)."""
import ast
import pathlib

import i18n

KOK = pathlib.Path(__file__).resolve().parent.parent


def _kaynak_havuzu() -> str:
    sabit = []
    for p in KOK.glob("*.py"):
        if p.name.startswith("i18n"):
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                sabit.append(" ".join(n.value.split()))
    return "\n\x00".join(sabit)


def test_kullanilan_metinlerin_tum_dillerde_cevirisi_var():
    havuz = _kaynak_havuzu()
    kullanilan = [k for k in i18n.CATALOG if " ".join(k.split()) and " ".join(k.split()) in havuz]
    for dil, sozluk in i18n.MULTI_CATALOG.items():
        eksik = [k for k in kullanilan if k not in sozluk]
        assert not eksik, f"{dil}: {len(eksik)} eksik çeviri, örn. {eksik[:3]}"


def test_v325_yeni_metinler_cevrilir():
    for dil in i18n.MULTI_CATALOG:
        i18n.set_language(dil)
        assert i18n.translate("Resim ekle (isteğe bağlı)") != "Resim ekle (isteğe bağlı)"
        assert i18n.translate("Bağlantı geçerli değil.") != "Bağlantı geçerli değil."
    i18n.set_language(i18n.TR)
