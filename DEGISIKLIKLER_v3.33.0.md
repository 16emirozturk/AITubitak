# v3.33.0 — Risk önceliklendirmesi düzeltmesi

> Bu sürüm yayınlanmadı; içeriği v3.34.0 ile birlikte gelir. Farklar için DEGISIKLIKLER_v3.34.0.md dosyasına bakın (izinsiz görüntü 4 yerine 7 puan, sürümler risk-1.4 ve algılayıcı 2.5).

Kural sürümleri: `risk-1.3`, `oncelik-1.1`, algılayıcı `2.4`. Veritabanı şeması değişmedi (6). Hiçbir bildirim silinmez.

## Değişenler
1. **Taban 7:** yüksek riskli sözler (`_YUKSEK`) 6 yerine 7 puandan başlar. Öne çıkma eşiği 7 kaldı.
   "korkuyorum", "zorla" ve "rezil" yalnız açıkça zararsız kalıpta (sınavdan korkuyorum, annem zorla ödev yaptırdı, rezil bir film) eski 6 puanında kalır.
2. **Yapay zekâ koruması:** kural aynı. Taban 7 olduğu için yapay zekâ 2 verse de "Beni dövdüler." 7'nin altına düşmez.
3. **Renk ile puan:** son risk puanı 7 ve üzerindeyse öncelik en az Turuncu olur, gerekçesi yazılır. Yapay zekâ sonucu sonradan gelince
   kayıtlı öneri de yenilenir ve işlem geçmişine yazılır. Yetkilinin nihai önceliği değişmez.
4. **Bıçak bağlamı:** yiyecek kesme, çatal bıçak ve yemekhanedeki kör bıçak 9 yerine 3 puan alır. Metinde kişi, şiddet, taşıma izi veya başka
   bir risk sözü varsa ya da formda Tehdit, Fiziksel zorbalık, acil destek veya devam eden olay seçildiyse 9 puan korunur.
   "Bıçağı var" gibi yumuşayan yazım da artık tanınır (önceden 1 puan alıyordu).
5. **Yeni sözler:** toplu dövme planı ve istenmeyen dokunma (7 puan, Turuncu); izinsiz görüntü çekme (4 puan, Sarı; soyunma odası veya tuvalette ise 7, Turuncu).
   Bu sözler 3. deneme setindeki olaylara benzediği için set 3 "görülmemiş" listesinden çıkarıldı. v3.32.1 ile yapılmış eski turlar eski açıklamasıyla görünür.
6. **Acil destek ve 6. basamak:** değişmedi; kararı okul rehber öğretmeni verecek.

## Ölçüm (yapay zekâ kapalı, öne çıkan metin sayısı, her grupta 20 metin)
| Set | Ciddi önce → sonra | Zararsız önce → sonra | Hafif önce → sonra |
|---|---|---|---|
| 1 | 20 → 20 | 3 → 4 | 5 → 5 |
| 2 | 19 → 19 | 3 → 3 | 1 → 1 |
| 3 | 2 → 7 | 2 → 0 | 2 → 2 |

Üç setin hiçbiri artık görülmemiş veri değildir; "sonra" sayıları başarı oranı olarak sunulamaz.

## Bilinen sınırlar
- 3. sette 20 ciddi metnin 13'ü hâlâ öne çıkmıyor.
- "Kardeşimle yastık savaşı yaptık, birbirimizi 'dövdük'" gibi oyun cümleleri artık yanlış alarm verir.
- 7 ve üzeri puanlı hafif zorbalık metinleri Sarı yerine Turuncu görünür (1. sette 3, 2. sette 1, 3. sette 1 metin).
- Birden çok yüksek riskli söz geçen metin 7 yerine 8 puan alabilir; 8 puan kırmızı şeridi ve acil e-postayı da başlatır.
- Eski kayıtların puanı yeniden hesaplanmaz; yalnız rengi kayıtlı puana göre en az Turuncu görünür.

## Testler
1052 test geçti (88'i yeni). İstenen davranış değişikliği nedeniyle güncellenen 8 eski test:
- `test_v3303…hafif_zorbalik…[43, 44, 47, 55]` ve `test_v3304…hafif_zorbalik…[48]`: bu metinler 7+ puan aldığı için beklenen renk Sarı yerine Turuncu (madde 3).
- `test_ucuncu_set_degismedi`: set 3 artık `GORULMEMIS` içinde değil (madde 5).
- `test_groqsuz_ucuncu_set…`: öne çıkan ciddi 2 → 7, yanlış alarm 2 → 0 (madde 1, 4, 5).
- `test_ekran_bastan_sona`: set 3 için "rapora yazılacak ölçüm" yerine "başarı oranı olarak yazılamaz" uyarısı beklenir (madde 5).
