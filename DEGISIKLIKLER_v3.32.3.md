# v3.32.3: risk puanı 7 ve üzerindeyse renk en az Turuncu

Yalnız renk hatası düzeltildi. Kural sürümü: `oncelik-1.1` (önceki `oncelik-1.0`). Veritabanı şeması aynı (6).

## Değişenler
- `oncelik.py`, `db.py`: hazir-v3.33.0 dalındaki hâlleriyle birebir aynı. Son risk puanı 7 veya üzerindeyse öncelik önerisi en az Turuncu olur ve
  gerekçesi yazılır. Yapay zekâ puanı sonradan yükseltirse kayıtlı öneri de yenilenir, işlem geçmişine yazılır.
- `test_modu.py`: renk hesabına son puan verilir; "yalnız sitenin kuralları olsaydı" sayımı yalnız kural puanına bakar. `GORULMEMIS = {3}` aynı.
- `i18n_v3323.py`: yeni gerekçenin 6 dile çevirisi.
- `app.py`: sürüm numarası ve Test modundaki açıklama cümlesi. Eski cümle "yapay zekâ yalnız puanı ve karantinayı değiştirir" diyordu; artık yanlış olurdu.

## Değişmeyenler
- `risk_analizi.py`, `hakaret_tespiti.py`, `llm_analiz.py`, `eposta_uyari.py` dosyalarına dokunulmadı. Puanlar, sözlük ve e-posta eşiği (8) aynı.
- Yetkilinin elle verdiği öncelik.
- 180 deneme metni 6 form cevabıyla (1080 durum, yapay zekâ kapalı) v3.32.2 ile karşılaştırıldı: puan, karantina, yönlendirme basamağı, e-posta uyarısı ve
  liste yeri hiçbirinde değişmedi; 32 durumda renk Turuncuya yükseldi.

## Bilinen etkiler
- "Beni dövdüler." tek başına hâlâ 6 puan alır, bu yüzden rengi bu sürümde değişmez (taban 7 yalnız v3.33.0'dadır).
- Yanlışlıkla 7+ puan alan zararsız metinler de artık Turuncu görünür (2. sette 24, 3. sette 29 ve 37 numaralı metin). Bu metinler önceden de acil listesine giriyordu.
- Hafif zorbalık grubunda rengi beklenenle aynı çıkan metin sayısı azalır (yapay zekâ kapalı): 1. set 20 → 17, 2. set 16 → 15, 3. set 19 → 18.
  Yakalanan ciddi metin ve yanlış alarm sayıları aynıdır.
- Test modundaki eski turların kayıtlı renkleri değişmez.

## Güncellenen eski testler
Beklenen renk Sarı yerine Turuncu oldu, çünkü bu metinler zaten 7 veya üzeri puan alıyordu:
- `test_v3303_gizlenmis_yazim.py`, `test_hafif_zorbalik_abartilmaz_ve_karantinaya_girmez`: 43, 44, 47 ve 55 numaralı metinler.
- `test_v3304_baglam_kurallari.py`, `test_hafif_zorbalik_abartilmaz`: 48 numaralı metin.

Diğer metinlerde Sarı beklentisi aynen duruyor. Yeni testler: `test_v3323_renk_puan.py` (20 test).
