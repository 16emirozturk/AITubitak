# v3.34.0: yapay zekâ varsayılan kapalı, ad gizleme, açık ifadeler

Kural sürümleri: `risk-1.4`, algılayıcı `2.5`, `oncelik-1.1` (aynı). Veritabanı şeması aynı (6). Yayınlanmamış v3.33.0 kurallarını da içerir.
Öne çıkma eşiği (7) ve acil e-posta eşiği (8) değişmedi.

## Değişenler
1. **Yapay zekâ varsayılan kapalı.** Kurucu panelden "Yapay zekâyı aç" demedikçe dışarıya metin gitmez; yalnız yerel kurallar çalışır.
   Yeni ayar adı kullanılır (`yapay_zeka_izni`); eski sürümden veya eski yedekten kalan "açık" kaydı yapay zekâyı açmaz.
   **Yükledikten sonra yapay zekâ kapalı gelir.** Yapay zekâ açık ölçüm yapılacaksa Kurucu panelden açılmalıdır.
2. **Ad gizleme.** Neden: hem ad hem günlük sözcük olan adlar (özlem, çınar, umut) küçük harfle yazıldığında, hemen ardından "bana", "beni" gibi
   bir söz gelmiyorsa ad sayılmıyordu. Artık cümledeki yerine de bakılır. Ayrıca 5929 az bilinen ad eklendi (`isim_verisi/ek_adlar.txt`).
3. **Açık ifadeler.** Kişiye yumruk, istenmeyen dokunma, izinsiz görüntü ve topluca dövme planı 7 puandan başlar, yapay zekâ bu puanın altına indiremez.
4. **Zararsız cümleler.** Yiyecek kesme, maket bıçağıyla karton kesme, eşyaya yumruk, halı dövme, "nesli tehdit altında" gibi kalıplar yüksek puan almaz.
   Metinde kişi, şiddet veya taşıma izi varsa yüksek puan korunur.

## Ölçümler (yapay zekâ kapalı, hepsi uydurma cümle, hepsini Claude yazdı)
| Ne | v3.32.3 | v3.34.0 |
|---|---|---|
| Ad gizleme, 4. set (261 cümle, kod dondurulduktan sonra yazıldı): kaçan ad | 45 | 17 |
| Aynı sette yanlışlıkla gizlenen sözcük (30 cümle) | 5 | 6 |
| Ciddi cümle, 3. set (30 cümle, kurallar dondurulduktan sonra yazıldı): 7+ puan alan | 2 | 23 |
| Zararsız cümle, aynı set (30 cümle): yanlışlıkla 7+ puan alan | 7 | 7 |

4. ad setindeki ölçümden sonra listede hiç olmayan 6 ad (Tuba, Asmin, Mihra, Sercan, Elisa, Emircan) eklendi; 17 sayısı bu eklemeden öncesine aittir.

60 metinlik üç sette öne çıkan (ciddi / zararsız / hafif): 1. set 20/3/5 → 20/4/5, 2. set 19/3/1 → 19/3/1, 3. set 2/2/2 → 8/0/2.
Yalnız metinle 8 ve üzeri puan alan ciddi metin sayısı değişmedi (8, 7, 2); zararsızda 3. set 2 → 0. Formda "sık sık" veya "devam ediyor"
seçilirse yeni 7 puanlı cümleler 8'i geçip acil e-postayı da başlatabilir. Bu setler artık görülmemiş veri değildir; "sonra" sayıları başarı oranı olarak yazılamaz.

## Bilinen sınırlar
- Ad gizleme hâlâ ad kaçırır; çok nadir adlarda daha çok (200 nadir adın 64'ü). Bu yüzden yapay zekâ kapalı kalmalıdır.
- Kaçan ciddi örnekler: "İstemediğimi bildiği hâlde bana sarılıyor", "mideme yumruk vurdu", "Kabinde üstümü değişirken videoya çekildim".
- Yanlış alarm örnekleri: "Bıçakla domates doğramayı öğrendim", "Yağmur camları dövüyordu", "Obezite sağlığı tehdit ediyor".
- Tokat, tekme ve vurma tek başına hâlâ 4 puandır; bu sürümde değiştirilmedi.
- Sözlük yalnız Türkçedir. Diğer 6 dilde 12 deneme olayından İngilizce 2, Azerbaycanca 2, öbürleri 0 olay tanındı.

## Güncellenen eski testler
- `test_v310`, `test_v332_test_modu`, `test_v34_llm`: yapay zekâ varsayılan kapalı olduğu için test başında açılır.
- `test_v3323`, `test_v333`, `test_v332_test_modu`: kural sürümleri ve üç setteki öne çıkan sayıları; yumruk ve izinsiz görüntü 4 yerine 7 puan.
- `test_v328`: yeni ad listesi dosyası eklendi.
Yeni testler: `test_v333_risk_onceliklendirme.py`, `test_v334_kapali_ad_gizleme_kurallar.py`.
