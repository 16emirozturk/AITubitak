"""Kurucu için GEÇİCİ "deneme verilerini sil" aracı (v3.22).

Bu modül ve app.py'deki tek satırlık çağrısı silinirse sistem eski haline döner. Otomatik silme YOKTUR: yalnızca Kurucu,
kategorileri kendisi seçip açık onay verir ve "SIL" yazarsa çalışır. Önce yedek alınır; yedek alınamazsa hiçbir şey silinmez.
Yönetim günlüğü, ayarlar ve oturum kayıtları ASLA silinmez (günlük mührü bozulmasın).
"""
from __future__ import annotations

import db

ONAY_KELIMESI = "SIL"

# kategori -> (açıklama, tablolar: ÇOCUK TABLOLAR ÖNCE; FK sırası korunur)
KATEGORILER: dict[str, tuple[str, tuple[str, ...]]] = {
    "bildirimler": ("Bildirimler ve bağlı kayıtlar (inceleme notları, işlem geçmişi, ek bilgiler, resim ve bağlantılar)",
                    ("bildirim_ekleri", "inceleme_notlari", "islem_gecmisi", "ek_bilgiler", "ek_kilit", "anonim_cihaz",
                     "bildirimler")),
    "onleyici": ("Önleyici çalışma kayıtları ve geçmişi", ("onleyici_calisma_gecmisi", "onleyici_calismalar")),
    "giris": ("Giriş deneme kayıtları", ("giris_denemeleri",)),
}


def _mevcut_tablolar(conn) -> set[str]:
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def sayilar() -> dict[str, int]:
    """Kategori başına satır sayısı (yalnızca mevcut tablolar)."""
    with db.baglanti() as conn:
        var = _mevcut_tablolar(conn)
        return {k: sum(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tablolar if t in var)
                for k, (_, tablolar) in KATEGORILER.items()}


def onay_gecerli(yazi: str) -> bool:
    return (yazi or "").strip() == ONAY_KELIMESI


def sil(secilen: list[str], aktor: str, yedek_alindi: bool) -> dict[str, int]:
    """Seçilen kategorileri siler. Yedek alınmadıysa, kategori seçilmediyse veya bilinmeyen kategori varsa hata verir.
    Tek işlemde (hepsi ya da hiçbiri) çalışır ve yönetim günlüğüne yazar. Silinen satır sayılarını döndürür."""
    if not yedek_alindi:
        raise RuntimeError("Önce yedek alınmalı; yedek olmadan silinmez.")
    if not secilen:
        raise RuntimeError("Silinecek kategori seçilmedi.")
    bilinmeyen = [k for k in secilen if k not in KATEGORILER]
    if bilinmeyen:
        raise RuntimeError("Bilinmeyen kategori: " + ", ".join(bilinmeyen))
    silinen = {}
    with db.baglanti() as conn:
        var = _mevcut_tablolar(conn)
        for k in secilen:
            n = 0
            for t in KATEGORILER[k][1]:
                if t in var:
                    n += conn.execute(f"DELETE FROM {t}").rowcount
            silinen[k] = n
        if "bildirimler" in secilen and "sqlite_sequence" in var:
            conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('bildirimler','inceleme_notlari','islem_gecmisi')")
    db.denetim_ekle(aktor, "Kurucu: Deneme verileri silindi", ", ".join(f"{k}={v}" for k, v in silinen.items()))
    return silinen
