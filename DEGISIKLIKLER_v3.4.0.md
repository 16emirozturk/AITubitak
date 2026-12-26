# v3.4.0 — LLM entegrasyonu, kırmızı alarm, PDF dili, gizlilik mimarisi

## Harici yapay zekâ (isteğe bağlı)
- `llm_analiz.py`: Google Gemini veya Groq (yalnızca standart kütüphane `urllib`; yeni bağımlılık yok).
- Secrets `[ai]` bölümü ve geçerli anahtar yoksa **kapalı**; hiçbir veri dışarı gitmez.
- Servise yalnızca **maskelenmiş** metin + 4 form cevabı gider. Takip kodu, saat, ad, sınıf, cihaz/IP gitmez. Anahtar yalnızca istek başlığındadır; arayüzde ve günlükte gösterilmez.
- Üretilenler: risk puanı (1-10), 1-2 cümlelik özet, spam/şaka/test etiketi. Çıktı doğrulanır (puan sınırlanır, uzunluk sınırı, özet tekrar maskelenir).
- **Yumuşak geçiş:** anahtar yok / ağ kopuk / kota / bozuk yanıt → yerel kural motoru. 3 ardışık hatadan sonra 2 dk istek atılmaz (devre kesici). Zaman aşımı 8 sn.
- **Güvenlik tabanı:** yerel puan ≥7 ise yapay zekâ puanı bunun altına indiremez. Risk kelimesi, acil destek, "devam ediyor", Tehdit/Fiziksel zorbalık türü veya sık tekrar varsa kayıt, model "spam" dese de karantinaya girmez (komut enjeksiyonuna karşı da).
- Şema v5: `ai_kaynagi` sütunu (boş = yerel). Kayıt kartı ve geçmiş hangi motorun kullandığını gösterir.
- Yeni bildirim sayfası, yapay zekâ açıkken öğrenciyi bilgilendirir.

## Panel
- **Kırmızı alarm banner'ı:** açık, karantinada olmayan, risk puanı ≥8 kayıt varsa Bildirim inceleme sayfasının en üstünde yanıp sönen uyarı (en yüksek 5 kod). Sonuçlandırılınca kalkar.
- 3 sekme (Acil / Genel / Spam-Karantina) v3.3'teki gibi; karantina sayacı istatistiğe "filtrelenen veri" olarak girer.

## PDF
- PDF proje raporu sayfasında **Rapor dili (Türkçe / English)** seçimi; dosya adı dile göre.

## Gizlilik ve güvenlik mimarisi sayfası
- Herkese açık yeni sayfa: sıfır profil ilkesi, veri yolculuğu, güvenlik önlemleri, yapay zekâ ve veri, sınırlar. Yapay zekânın o an açık/kapalı olduğunu gösterir.
- Yalnızca gerçekte uygulananlar yazıldı. **"Veriler şifreli saklanıyor" ifadesi KULLANILMADI**: SQLite dosyası uygulama tarafından şifrelenmiyor; sayfa bunu açıkça belirtir.

## Testler
164 otomatik test geçti (32 yeni). LLM testleri **sahte ağ çağrısıyla** yapıldı: Gemini/Groq'a gerçek istek atılmadı, gerçek anahtarla denenmedi, model adları ve yanıt biçimi canlı doğrulanmadı. Yapılmayanlar: canlı API testi, gerçek tarayıcı/mobil görsel test, PDF'in İngilizce görsel kontrolü.

## v3.4.1
- "Gizlilik ve güvenlik mimarisi" sayfasına yöneticiye özel **Yapay zekâ bağlantısını test et** düğmesi: sentetik cümleyle servisi dener, başarısızsa nedeni (HTTP kodu/Google mesajı; anahtar gizli) gösterir. Çağrı hatalarının nedeni artık görülebilir.

## v3.4.2
- Yapay zekâ açıkken çağrı başarısız olursa kayıt kartı "Son hata" nedenini gösterir ve işlem geçmişine "Yapay zekâ çağrısı başarısız" yazılır.
- Gemini 2.5 Flash için düşünme kapatıldı (hızlı yanıt), zaman aşımı 8 sn'den 20 sn'ye çıkarıldı, çıktı sınırı eklendi.
- Model "spam" dese de form cevapları (Tehdit türü, acil destek vb.) nedeniyle karantinaya alınmayan kayıtlarda neden puan nedenlerinde yazılır.

## v3.5.0
- **Spam kararı artık forma değil METNE bağlı:** formda Tehdit / acil destek / devam seçilse bile anlamsız metin karantinaya girer (kötü niyetli kullanıcı formu rastgele işaretleyebilir). Metinde risk işareti varsa kayıt asla karantinaya girmez. Karantinada "acil/devam" işaretli kayıt varsa panelin üstünde ve karantina sekmesinde uyarı çıkar.
- Gemini: güvenlik filtresi sınıflandırma için kapatıldı (tehdit içeren metin boş dönmesin), model yoksa (404) yedek modele geçiş, boş/engellenen yanıtın nedeni görünür. Model komutu spam tanımını netleştirdi ve form cevaplarının spam kararını değiştirmediğini söylüyor.
- **PDF:** risk dağılımı, yüksek riskli açık kayıt, analiz yöntemi (yapay zekâ / kural) tabloları; başlık-tablo sayfa bölünmesi düzeltildi; alt bilgi "Güvenli Okul"; İndirme düğmesi artık oturumda kalıyor (tıklayınca kaybolmuyor). Bütün diller için üretim ve görsel kontrol yapıldı (TR, EN, AR).
- Tarama: 7 dil x 3 rol x 21 sayfa = 441 sayfa yüklemesi, 0 hata.
- 171 otomatik test.

## v3.5.1
- Gerçek hata ("read operation timed out") üzerine: tek deneme 12 sn, bildirim başına toplam 32 sn bütçe; zaman aşımı/404/429/5xx durumunda sıradaki modele geçilir (2.5-flash → 2.5-flash-lite → 2.0-flash → flash-latest). Çalışan model hatırlanır. Yetki hatasında (403/400 anahtar) diğer modeller denenmez.
- "Yapay zekâ bağlantısını test et" artık zincirdeki her modeli sırayla dener ve süreyle birlikte satır satır raporlar.

## v3.6.0
- **Bildirim gönderimi artık yapay zekâyı beklemez.** Kayıt önce yerel analizle anında yazılır ve takip kodu hemen gösterilir; yapay zekâ çağrısı arka plan iş parçacığında çalışır, bitince risk puanı/özet/spam durumu güncellenir. (Önceki sürümde Gemini zaman aşımına uğrayınca form 30+ sn donuyor, kullanıcı tekrar basınca takip kodu görünmeden "günlük hak doldu" mesajı çıkıyordu.)
- Arka plan işi, yetkilinin elle verdiği karantina kararına dokunmaz; başarısızlıkta yerel analiz kalır ve geçmişe neden yazılır. Kayıt kartı "yapay zekâ analizi sürüyor" bilgisini gösterir.
- Gemini tek deneme 25 sn, toplam 90 sn; bağlantı testi önce anahtarı ve erişilebilir modelleri listeler (ListModels), sonra modelleri süreleriyle dener.
- 177 otomatik test.

## v3.6.1
- Yerel spam kuralına "spam" kelimesi eklendi; anahtar kelimeli kısa metin sınırı 6 yerine 8 sözcük. ("şaka" bilinçli olarak eklenmedi: zorbalık anlatımlarında geçer.)

## v3.7.0
- **Varsayılan yapay zekâ sağlayıcısı Groq** (`llama-3.3-70b-versatile`; yedek: `llama-3.1-8b-instant`, `openai/gpt-oss-20b`, `gemma2-9b-it`). `saglayici` boşsa groq kullanılır. Gemini isteğe bağlı olarak desteklenmeye devam eder.
- Tüm isteklere açık bir `User-Agent` eklendi (Cloudflare arkasındaki servisler `Python-urllib` kullanıcı aracısını engelleyebilir).
- Groq bağlantı testi, anahtarın erişebildiği modelleri listeler ve çalışan modeli süreyle gösterir.
- Gizlilik sayfası, örnek secrets ve README Groq'a göre güncellendi.
- Testler: 180 geçti. Groq'a GERÇEK istek atılmadı (test ortamı api.groq.com'a erişemiyor); istek biçimi Groq'un OpenAI uyumlu belgelerine göre yazıldı ve sahte yanıtla test edildi.

## v3.8.0 — Tam denetim
Kod tabanı statik tarama (pyflakes, bandit), kapsam ölçümü (%74), 176 uç durum metniyle fuzz testi ve 7 dil x rol x sayfa tüm-düğme tıklama taramasıyla denetlendi. Bulunan ve düzeltilenler:
- **Performans (ciddi):** Türkçe dışındaki her dilde çeviri, her metin için ~1000 regex'i yeniden derliyordu; bir sayfa 3 sn'den uzun sürüyordu. Desenler artık bir kez derlenip önbelleğe alınıyor: sayfa yükü 2,8 sn → 0,14 sn, test süresi 100 sn → 15 sn.
- **Kişisel veri maskeleme:** boşluk/nokta ile yazılan T.C. no ("TC: 100 000 001 46"), "kimlik no ..." gibi anahtar kelimeli 11 haneli sayılar (sağlama geçmese de) ve 16 haneli kart numaraları (Luhn) artık maskeleniyor. Bu metin harici yapay zekâya gittiği için önemliydi.
- **Streamlit uyumu:** kaldırılan `use_container_width` yerine `width="stretch"`; requirements `streamlit>=1.50`.
- **İndirme düğmeleri:** SQLite yedeği indirme düğmesi, tıklayınca kayboluyordu; PDF'teki gibi oturumda kalıcı yapıldı.
- **Takip kodu:** başarı kartında "Kodu dosya olarak kaydet" düğmesi ve "yenilersen gösterilemez" uyarısı; kota ekranında "kod kaybolursa yeniden oluşturulamaz" notu.
- **Yapay zekâ:** saatlik çağrı sınırı (300; kota/kötüye kullanım koruması); uygulama kapanınca "bekliyor" kalan kayıtlar açılışta yerel analize döner.
- 200 otomatik test.

## Bilinen eksikler (dürüst liste)
- DE/FR/ES/AR/AZ dillerinde ~490 metnin çevirisi yok; İngilizce yedekle görünüyor. Türkçe ve İngilizce tam.
- Gerçek tarayıcıda ve mobilde görsel test yapılmadı; yalnızca AppTest.
- Groq/Gemini ile canlı çağrı test edilemedi.
- Veritabanı dosyası uygulama tarafından şifrelenmez (barındırma ortamına bağlı).
- Bildirim listesi en yeni 5000 kaydı gösterir.

## v3.8.1
- **PDF dili hatası:** `fonts/` klasörü sunucuya yüklenmediyse (GitHub yüklemesinde atlanmışsa) seçilen dil ne olursa olsun PDF İngilizce üretiliyordu. Artık seçilen dil korunur (Türkçe seçilirse Türkçe, ç/ş/ğ sadeleştirilerek), sayfada yazı tipi uyarısı çıkar. `packages.txt` (fonts-dejavu-core) eklendi: Streamlit Cloud sistem yazı tipini kendisi kurar.

## v3.9.0
- Form radyo seçenekleri telefonda ve bilgisayarda aynı hizada (yatay seçenekler basamaklı kayıyordu).
- Artık prototip/demo değil: `demo_modu` varsayılanı kapalı (yalnızca secrets'ta "true" ise DEMO etiketi çıkar); üst çubukta "CANLI" etiketi, "bağımsız çalışma alanı / gerçek okul sistemine bağlı değildir" uyarısı kalktı; Yardım merkezi notu yeniden yazıldı (7 dil), acil durumda 112 yönlendirmesi korundu.
- 205 test geçti.

## v3.10.0 — Kurucu paneli
- Yeni sayfa **Kurucu kontrol paneli**: sistem durumu (kayıt sayıları, veritabanı boyutu, şema/uygulama sürümü, yapay zekâ durumu) ve geri alınabilir acil durum anahtarları: yeni bildirim alımını durdur/aç, yapay zekâyı kapat/aç, duyuru yayınla/kaldır, tüm yönetici oturumlarını kapat. Hiçbiri veri silmez; hepsi Yönetim günlüğüne yazılır.
- Yeni sayfa **Güvenlik merkezi**: güvenlik kontrol listesi, son 24 saat giriş denemeleri, güvenli parola özeti (PBKDF2) üretme aracı (parola kaydedilmez), güvenlik notları. Yalnızca Kurucu rolü erişir.
- Ayarlar `sistem_ayar` tablosunda (yeni tablo, mevcut veriye dokunmaz). 221 test geçti.


## v3.10.0 – v3.12.0
- v3.10: Kurucu kontrol paneli (bildirim alımını durdur, yapay zekâyı kapat, duyuru, tüm yönetici oturumlarını kapat) ve Güvenlik merkezi (kontrol listesi, giriş denemeleri, parola özeti aracı).
- v3.11: Yedek hatırlatma uyarısı + tek tıkla yedek, sistem sağlığı grafikleri (14 gün), öğrenciye destek mesajı (takip kodu ekranı).
- v3.12: Şifreli uzak yedek (uzak_yedek.py): veritabanı Fernet ile şifrelenip ÖZEL GitHub deposuna yazılır; site yeniden başlar ve veritabanı boşsa açılışta otomatik geri yüklenir. Token ve anahtar yalnızca Streamlit Secrets [yedek] bölümünde. Boş veritabanı yedeğin üzerine yazılmaz. Otomatik SİLME yok. Sahte GitHub API ile test edildi; gerçek GitHub ile denenmedi.
- Testler: 232 geçti (pytest, sentetik veri).

## v3.13.0
- Bakım modu (Kurucu kontrol paneli): açıkken ziyaretçi ve yöneticiler modern "Bakımdayız" ekranını görür (isteğe bağlı mesaj; 112/183/MEBİM her zaman görünür), yeni bildirim gönderilemez; yalnızca Kurucu girişi çalışır. Tek tıkla kapanır, yönetim günlüğüne yazılır.
- Modern PDF rapor (rapor_modern.py, Kurucu kontrol paneli > Raporlar): 4 sayfa; kapak, genel görünüm (tür, risk, öncelik, ortam), zaman ve süreç (30 gün/12 ay grafikleri, durum, inceleme süreleri), yöntem ve sınırlar. TR/EN. Yalnızca toplu sayılar.
- Güvenlik merkezi sadeleşti: "Kalıcı yedek kurulumu" ve "Güvenlik notları" kaldırıldı; parola özeti aracı kaldı (parolayı kendisi DEĞİŞTİRMEZ, yalnızca Secrets'a yapıştırılacak özet üretir). Uzak yedek kodu (uzak_yedek.py) pasif durur, Secrets'ta [yedek] yoksa hiçbir şey yapmaz.
- Testler: 246 geçti (sentetik veri). Gerçek tarayıcıda bakım ekranı (masaüstü + 390 px) görsel olarak kontrol edildi; PDF 4 sayfa görsel kontrol edildi.

## v3.14.0
- Bakım ekranı yeniden tasarlandı: tam ekran gradyan arka plan, cam efektli kart, dönen kalkan simgesi, kayan ilerleme çubuğu, "Tahmini dönüş" (Kurucu panelinden isteğe bağlı), 112/183/MEBİM kartları, "Yeniden dene" ve "Yetkili girişi" düğmeleri (Kurucu bakım sırasında giriş yapabilir). Kenar çubuğu ve üst şerit yalnızca bu ekranda gizlenir. Hareket azaltma tercihi (prefers-reduced-motion) desteklenir.
- Testler: 248 test (bakım modu testleri 2 yeni).

## v3.15.0
- **Kurucu girişi için isteğe bağlı iki adımlı doğrulama (TOTP, Google/Microsoft Authenticator).** Yalnızca standart kütüphane (RFC 6238). Streamlit Secrets'ta `[hesaplar.kurucu]` altına `totp_secret` eklenirse açılır; eklenmezse giriş eskisi gibi çalışır. Geçersiz `totp_secret` girişi kapatır (güvenli tarafta kalır) ve hata nedeni gösterilir.
- Aynı kod ikinci kez kullanılamaz (yeniden oynatma koruması); yanlış kod, başarısız giriş denemesi olarak sayılır ve aynı genel hata mesajı gösterilir.
- Kurucu > Güvenlik merkezi: QR'lı kurulum, elle anahtar girişi, kodla doğrulama, Secrets satırı; kurulu iken "kodu dene". Anahtar veritabanına/günlüğe yazılmaz, yalnızca oturumda gösterilir.
- Güvenlik kontrol listesine "Kurucu iki adımlı doğrulama" maddesi. requirements.txt: qrcode.
- Telefon kaybolursa: Secrets'taki `totp_secret` satırı silinip uygulama yeniden başlatılır.
- Testler: 265 geçti (17 yeni: RFC 6238 vektörleri, giriş, yeniden kullanım, kurulum ekranı). Gerçek bir Authenticator uygulamasıyla ve canlı sitede DENENMEDİ; QR, standart otpauth adresine çözülüyor.

## v3.16.0
- **Hesap bazlı kilit:** Secrets'ta geçersiz `totp_secret` artık yalnızca o hesabın girişini kapatır (hata nedeni ekranda); diğer rol etkilenmez.
- **Yönetici için de 2FA:** Güvenlik merkezi'nde Kurucu/Yönetici seçimi; aynı kod doğrulaması ve yeniden kullanım koruması.
- **Yönetim günlüğü mührü:** her satır, önceki satırın imzasına bağlı HMAC-SHA256 ile mühürlenir (`denetim_kaydi.muhur`, şema v6). Değiştirme/silme/araya ekleme ve son kayıtların silinmesi tespit edilir; Yönetim günlüğü sayfasında ve güvenlik kontrol listesinde durum görünür. Engellemez, fark ettirir. Mühürden önceki eski kayıtlar korunmaz. İsteğe bağlı Secrets `[guvenlik] muhur_anahtari` ile anahtarlı HMAC (anahtar değişirse "doğrulanamıyor" uyarısı, alarm değil).
- **Şifreli yedek:** parolayla (PBKDF2-600k + Fernet) şifreli `.goyedek` indirme ve geri yükleme (`sifreli_yedek.py`). Parola kaydedilmez; unutulursa açılamaz.
- **Aktif oturumlar:** `oturum_kaydi` tablosu; Kurucu paneli'nde son 30 dk açık oturumlar listelenir, tek tek kapatılabilir (kapatılan kişi sonraki işleminde çıkar); "Tüm oturumları kapat" bu tabloyu da günceller.
- `hazirla()` artık `sistem_ayar` tablosunu da oluşturur. Otomatik veri silme eklenmedi.
- Testler: 287 geçti (22 yeni). Canlı sitede ve gerçek Authenticator ile DENENMEDİ.

## v3.16.1
- Şifreli GitHub yedeği (`[yedek]` Secrets bölümü) için `anahtar` artık hazır Fernet anahtarı yerine en az 16 karakterlik herhangi bir uzun yazı olabilir (PBKDF2 ile türetilir). Aynı yazı = aynı anahtar; yazı kaybolursa yedek açılamaz. Kurulum: özel GitHub deposu + tek depoya `Contents: Read and write` izni olan token + Secrets.
- Gerçek GitHub ile DENENMEDİ (yalnızca sahte API ile test edildi).

## v3.17.1
- v3.17.0'daki tek seferlik sıfırlama özelliği, iş bittiği için tamamen kaldırıldı (arayüz ve silme kodu). Veri silme politikası eskisi gibi: sistemde silme düğmesi yok.

## v3.18.0
- **Yönetici izleme** (Kurucu paneli): yönetici hesabının faaliyeti kurallarla izlenir (kısa sürede çok işlem, toplu durum/karantina değişikliği, çok giriş, tekrarlı yedek/rapor, gece girişi, art arda başarısız giriş, notlarda uygunsuz dil). Kırmızı uyarı panelin üstünde görünür. Hiçbir kural kimseyi kendi başına engellemez.
- **Yapay zekâ not taraması** (düğmeyle): yöneticinin YAZDIĞI notlar (hassas veri maskelenmiş) tek çağrıda Groq/Gemini'ye tonu için gönderilir; öğrenci bildirim metinleri gönderilmez. Sonuç yalnızca bilgi/uyarıdır.
- **Yöneticiyi askıya al (kick)**: onay kutusuyla; Yönetici girişi kapanır, açık oturumlar bir sonraki işlemde düşer; Kurucu "Askıyı kaldır" ile geri açar. İşlemler yönetim günlüğüne yazılır. (Hesap Secrets'ta kalır; kalıcı silmek için Secrets'tan kaldırın.)
- Güvenlik kontrol listesinde "Yönetici iki adımlı doğrulama: Kapalı" artık **Öneri** (uyarı rengi değil).
- Sınırlar: tek Yönetici hesabı vardır (kişi başına ayrı hesap yok); uyarılar yalnızca panelde görünür (e-posta/telefon bildirimi yok); yapay zekâ taraması canlı Groq ile denenmedi, sahte yanıtla test edildi.

## v3.19.0
- **Öğretmen hesapları** (Secrets): `[hesaplar.ogretmenler.ogretmen1]` + `password_hash` biçiminde en çok 100 hesap (v3.25.0'dan itibaren en çok 5). Öğretmenler Yönetici girişinden KENDİ kullanıcı adı ve parolasıyla girer (Yönetici yetkisi); yönetim günlüğünde/işlemlerde kendi adları görünür. Geçersiz bir hesap diğerlerini etkilemez (atlanır, Kurucu sayfasında uyarı çıkar). Öğretmen Kurucu sayfalarına giremez.
- Kurucu menüsünde **Öğretmen hesapları** sayfası: hesap tablosu (durum, son giriş, 24 saatlik işlem, uyarı sayısı), hesap bazlı faaliyet uyarıları (kurallar), yapay zekâ ile tek hesap/tüm hesap not taraması, **hesap bazlı askıya alma** ve parola özeti/Secrets satırı üretme aracı (üretilen parola kaydedilmez).
- Ana Yönetici hesabı (`[hesaplar.yonetici]`) acil giriş olarak kalır; askıya alma anahtarı eskisi gibidir.
- Askıya alınmış hesap, doğru parolayı girse bile giremez (parola doğrulandıktan sonra bildirilir; hesap varlığı sızmaz). Açık oturum bir sonraki işlemde düşer.
- Sınırlar: öğretmen hesaplarında 2FA yok (yalnızca ana Yönetici ve Kurucu'da); hesap eklemek/silmek Secrets'ı düzenleyip yeniden başlatmayı gerektirir (uygulama içi hesap yönetimi çok okullu sürüme bırakıldı).

## v3.20.0
- **Ortak Yönetici hesabı artık isteğe bağlı**: Secrets'ta `[hesaplar.yonetici]` bölümü hiç yoksa (veya tamamen boşsa) yalnızca öğretmen hesapları + Kurucu ile çalışır. Kurucu hesabı hâlâ zorunludur (acil durum girişi). Yarım tanımlı Yönetici bölümü (yalnızca username veya yalnızca password_hash) eskisi gibi hata verir.
- Yönetici bölümü yokken: güvenlik kontrol listesinde "Yönetici iki adımlı doğrulama" satırı çıkmaz, iki adımlı kurulum ekranında yalnızca Kurucu seçilir, hiç Yönetici/öğretmen tanımlı değilse Yönetici girişi açıklayıcı hata verir.

## v3.21.0
- Yönetici/öğretmen izleme artık **önleyici çalışma kayıtlarını** (başlık, sorumlu, birim, açıklama) da kapsar. Yerel sezgi (ücretsiz, anında) anlamsız harf yığınlarını (klavye vuruşu, "Hdshhaa", "Fjcjcjcj") yakalar; kayıt kırmızı uyarı olarak Öğretmen hesapları sayfasında ve Kurucu panelinin üstünde görünür. Anlamsız **inceleme notları** da yakalanır.
- Yapay zekâ taraması notlara ek olarak bu çalışma kayıtlarını da (maskelenmiş) değerlendirir; yönerge anlamsız/deneme metnini de uygunsuz sayar. Öğrenci bildirim metinleri yine gönderilmez.
- Sınırlar: sezgi Türkçe için ayarlıdır; 5+ ardışık ünsüzlü yabancı kelimeler (ör. "Strengths") yanlış alarm verebilir. Kayıtlar silinmez, yalnızca Kurucu'ya uyarı çıkar.

## v3.21.1
- **Uzak yedek kapsamı genişledi.** Önceki sürümlerde yedek yalnızca en az 1 *bildirim* varsa yazılıyordu; bildirim yokken önleyici çalışma kayıtları, ayarlar (askıya alma, duyuru, bakım modu), yönetim günlüğü ve mühür durumu site yeniden başlayınca kayboluyordu. Artık bildirim, önleyici çalışma **veya** yönetim günlüğü kaydı varsa veritabanı yedeklenir; tamamen boş veritabanı yine yedeğin üzerine yazılmaz.
- **Açılışta GitHub'a erişilemezse** (geçici ağ/GitHub hatası) mevcut iyi yedeğin üzerine yazılmaz: erişim doğrulanana kadar yedek yazılmaz, doğrulanınca yedek gecikmeli geri yüklenir. Kurucu panelinde uyarı çıkar.
- Hâlâ: yedek en sık 3 dakikada bir yazılır (son 3 dakikalık değişiklik çökmede kaybolabilir); gerçek GitHub ile yeniden başlatma testi yapılmadı, sahte API ile test edildi.

## v3.22.0
- **Yedek hatası teşhisi:** "HTTP 404" artık nedenine ayrılır: depo yok / token o depoya erişemiyor, token geçersiz (401), yazma izni yok, dal yok (boş depo), depo ve dal tamam ama dosya yazılamadı. Her hata mesajına yapılan isteğin adresi (sorgu dizesi ve token olmadan) ve GitHub'ın yanıt mesajı eklenir. "Bağlantıyı ve şifre çözmeyi dene" 404'te önce depoyu/dalı teşhis eder.
- **Deneme verilerini sil (GEÇİCİ, yalnız Kurucu):** Kurucu kontrol paneli. Kategoriler (bildirimler ve bağlı kayıtlar, önleyici çalışmalar, giriş denemeleri) tek tek seçilir; "anlıyorum" kutusu + "SIL" yazmak gerekir; silmeden önce yerel yedek alınır (alınamazsa silinmez, indirilebilir) ve uzak yedek de denenir; işlem tek hamlede yapılır ve yönetim günlüğüne yazılır. Yönetim günlüğü, ayarlar, oturumlar ve hesaplar silinemez (mühür bozulmaz). Otomatik silme YOKTUR. Kaldırmak için: app.py'deki `_deneme_verisi_karti()` çağrısı + fonksiyonu ve `deneme_verisi.py` silinir.
- Testler: test_v322_yedek_teshis.py (10), test_v322_deneme_verisi.py (9).

## v3.23.0 (son denetim)
- **Canlı modda "demo" metinleri temizlendi:** KVKK/saklama sayfası, Etki Merkezi uyarısı ve PDF özet cümlesi artık "demo" demez (PDF'te demo kaydı varsa eski cümle korunur).
- **KVKK aydınlatma metni:** köşeli yer tutucular kalktı; veri sorumlusu alanı, barındırma/yurt dışı aktarım gerçeğe uygun yazıldı. İsteğe bağlı Secrets `[kvkk]` (veri_sorumlusu, iletisim, hukuki_sebep) ile okulun kendi bilgisi yazılabilir. "Resmî metin için okul müdürlüğü ve hukuk danışmanı onayı gerekir" notu eklendi.
- **Gizlilik ve güvenlik mimarisi sayfası güncellendi:** iki adımlı doğrulama, öğretmen hesapları ve askıya alma, günlük mührü, şifreli uzak yedek, yönetici izleme taramasının neleri gönderdiği, yeniden başlatma sınırlaması. Geçici "deneme verisi silme" aracı varsa sayfa bunu dürüstçe belirtir; araç silinince madde kendiliğinden kalkar.
- **İngilizce çeviri:** maskelenen bilgi türleri (telefon, e-posta, kart no, T.C. kimlik no) ve "Öncelik sinyali" değeri artık çevriliyor.
- **Streamlit ayarı (.streamlit/config.toml):** beklenmeyen hatada ziyaretçiye yığın izi gösterilmez, geliştirici menüsü gizlenir, telemetri kapalı, XSRF koruması açık.
- requirements-dev.txt'e pypdf eklendi (PDF testleri için).
- Testler: test_v323_denetim.py (12).
- **Onam formu PDF (v3.23.0):** Gizlilik ve KVKK > Onam akışı sekmesindeki .txt indirme kaldırıldı; yerine resmî görünümlü A4 PDF geldi (okul başlığı, numaralı maddeler, KVKK aydınlatma maddesi, onay kutuları, imza kutuları, doldurulacak boş alanlar). "Form türü": 18 yaşından küçük (öğrenci beyanı + veli/yasal temsilci izni) veya 18 yaş ve üzeri (yalnızca kendi onamı). Türkçe ve İngilizce (diğer diller İngilizce). Yasal dayanağı belirsiz alanlar [köşeli parantezle] boş bırakıldı. Uygulama hiçbir veri toplamaz. Testler: test_v323_onam_formu.py (9). Toplam 400 test.

## v3.24.0
- **Okula özgü bilgiler kaldırıldı:** uygulama artık belirli bir okula bağlı değil. Kenar çubuğundaki okul logosu ve okul adı kaldırıldı (yerine başlık konmadı; menü doğrudan başlar), logo dosyası silindi.
- Bakım ekranı alt bilgisi yalnızca "Güvenli Okul"; Yardım merkezi uyarısı okul adı olmadan (7 dilde).
- **KVKK aydınlatma metni:** "Veri sorumlusu" ve "İletişim" alanları varsayılan olarak boş. İstenirse Secrets `[kvkk]` (veri_sorumlusu, iletisim) ile doldurulabilir.
- **Onam formu PDF:** üst banttaki okul adı kaldırıldı; "Uygulama yeri" ve "Veri sorumlusu" doldurulacak boş alan.
- **Modern PDF rapor:** kapak ve alt bilgideki okul adı kaldırıldı.
- Test: test_v324_okul_bilgisi_yok.py (kaynak kodda, metinlerde ve PDF'lerde okul adı/logo kalmadığını denetler).

## v3.25.0 (gerçek kullanıma hazırlık)
- **Öğretmen hesabı sınırı 5:** `guvenlik.MAKS_OGRETMEN = 5`. Secrets'ta 5'ten fazla öğretmen hesabı varsa fazlası açılmaz ve hata listesinde görünür. Öğretmen hesapları sayfasında "Tanımlı öğretmen hesabı: n / 5" ve sınır uyarısı.
- **Bildirime resim ve bağlantı ekleme (isteğe bağlı):** yeni `ekler.py`. En çok 3 resim (PNG/JPEG/WEBP, her biri en çok 5 MB) ve 3 bağlantı. Resim Pillow ile doğrulanır ve JPEG olarak yeniden kodlanır: konum, cihaz ve tarih gibi üst veriler (EXIF) silinir, en uzun kenar 1280 piksele indirilir, uzantısı değiştirilmiş dosya ve aşırı büyük çözünürlük reddedilir. Bağlantılar yalnızca http/https; kullanıcı adı/parola içeren ve boşluklu adresler reddedilir. Yeni tablo `bildirim_ekleri` (bildirimle aynı işlemde yazılır; mevcut veriye dokunmaz). Bildirim inceleme ekranında resimler gösterilir, bağlantılar tıklanamaz düz metin olarak gösterilir. Ekler yapay zekâya gönderilmez. KVKK metnine ve veri envanterine eklendi; "Deneme verilerini sil" aracı ekleri de kapsar. `.streamlit/config.toml`: `maxUploadSize = 5`. requirements.txt: `pillow`.
- **Onam akışı kaldırıldı:** `onam_formu.py`, onam PDF'i ve Gizlilik ve KVKK sayfasındaki "Onam akışı" sekmesi silindi (onam süreci uygulama dışında yürütülüyor).
- **Logo yeri:** kenar çubuğunda boş, yuvarlak bir logo alanı (şimdilik içi boş).
- **Dil seçici:** kenar çubuğunda şeffaf görünen dil kutusu artık koyu zeminde okunur; açılan liste opak.
- **Koyu tema:** Streamlit menüsünden "Dark" seçilince uygulama tümüyle koyu renklere geçer (kartlar, form, uyarılar, düğmeler, giriş alanları). `[theme.dark]` ayarı eklendi.
- **Çeviriler tamamlandı:** Almanca, Fransızca, İspanyolca, Arapça ve Azerbaycancada İngilizceye düşen ~630 metin çevrildi (`i18n_v325.py`). Dosya yükleyicinin İngilizce yazıları ("Upload", "5MB per file") da seçili dilde gösterilir.
- Testler: test_v325_ekler.py, test_v325_ceviri_tam.py (kullanılan her metnin 5 dilde karşılığı olmalı), öğretmen sınırı testi.
- **Bilinen sınırlar:** Streamlit'in kendi menüsü (Settings, Rerun vb.) ve nadir görülen yükleme hata mesajları İngilizcedir. Çeviriler makine desteğiyle yazıldı; anadili konuşan biri tarafından okunmadı. Telefonda görsel test yapılmadı.

## v3.26.0 (DENEME: pasif yönlendirme basamakları)
- **Yeni `yonlendirme.py` (tek, izole modül):** Bildirim inceleme ekranında (yalnız yetkili; öğrenci görmez) "Önerilen öncelik" kutusunun altında 6 basamak, yeşilden kırmızıya: 1 Öğrenci görüşmesi, 2 Sınıf rehber öğretmeni / müşavirlik (yeşil); 3 Aile görüşmesi, 4 Psikolog desteği (sarı); 5 Psikiyatri desteği (turuncu); 6 Okul polisi / Emniyet Genel Müdürlüğü (kırmızı).
- Sistem bir basamağı **önerir** (büyük, vurgulu). Etiket: yapay zekâ bu kayıtta kullanıldıysa "Yapay zekâ önerisi", kullanılmadıysa "Otomatik öneri (kural tabanlı)". Altta 6 basamağın hepsi görünür, önerilen çerçeveli.
- **Butonlar pasif:** yalnız `<span>`; tıklanmaz, işlem başlatmaz, veritabanına hiçbir şey yazmaz. Şema değişmedi.
- **Eşleme (iki tablonun büyüğü):** öncelik önerisi Mavi→1, Sarı→3, Turuncu→5, Kırmızı→6; risk puanı 1-3→1, 4-5→2, 6→4, 7→5, 8-10→6. Yetkilinin nihai önceliği daha yüksekse o kullanılır; düşükse öneri düşmez (güvenlik tabanı).
- 7 dil çevirisi modülün içinde; `i18n.py` sonunda yüklenir.
- **Çıkarmak için:** `yonlendirme.py` dosyasını silmek yeter (app.py ve i18n.py dosya yoksa özelliği sessizce atlar; testi `testler/test_v326_yonlendirme.py` de silinmeli).
- Test: testler/test_v326_yonlendirme.py (eşleme, taban, pasiflik, 7 dil, öğrenci ekranında görünmeme, modül silinince uygulamanın çalışması).
- **Kendine zarar istisnası:** açıklamada kendine zarar sinyali (intihar, kendime zarar, ölmek/yaşamak istemiyorum vb.) varsa ve şiddet sinyali (silah/bıçak/bomba, tehdit ifadesi, olay türü Tehdit veya devam eden fiziksel olay) yoksa öneri 5. basamak (psikiyatri desteği) olur, 6 (polis) değil. Şiddet sinyali de varsa 6 kalır.
- **Bilinen sınırlar:** Streamlit AppTest ve ayrı HTML ekran görüntüsüyle denendi; canlı sitede ve telefonda denenmedi. Kendine zarar tespiti yerel sözlükle yapılır; sözlükte olmayan ifadeleri yakalamaz.

## v3.26.1
- **Koyu tema, canlı sitede çalışmıyordu:** Streamlit Community Cloud uygulamayı bir iframe içinde açar; tema betiği üst sayfanın belgesini okumaya çalışıp (başka kaynak olduğu için) sessizce duruyordu. Bu yüzden menüden "Dark" seçilince üst şerit koyulaşıyor ama sayfa açık kalıyordu. Betik artık üst belge okunamazsa kendi belgesini kullanır. Başka kaynaktan iframe içinde açılan sayfada (canlıdakine benzer) önce hata yeniden üretildi, sonra düzeltme doğrulandı.
- Koyu temada durum/öncelik etiketleri (CANLI, Bekliyor, Turuncu vb.) koyu zeminde okunur.
- Isı haritası hücreleri opak renkle çizilir.

## v3.26.2
- **Aynı anda çok fotoğraf:** resimler artık sırayla açılır ve JPEG'ler doğrudan küçük boyutta okunur (`ekler.py`). Öncesinde 60 eşzamanlı gönderimin 20'sinde 12 MP fotoğraf varken, belleği 1 GB ile sınırlı test kopyası çöküyordu.
- **"Kayıt oluşturulamadı" hatası:** aynı anda çok bildirim gelince veritabanı sırası için bekleme süresi 10 saniyeden 30 saniyeye çıkarıldı (`db.py`).
- Arayüz, metinler ve veritabanı şeması değişmedi. Test: testler/test_v3262_yuk.py.

## v3.27.0
v3.26.2'deki yük düzeltmelerini de içerir.
- **Günlük bildirim hakkı:** bir kez bildirim yapan tarayıcı sonraki günlerde de "hakkınız doldu" uyarısı alıyordu; hak artık her gün yenilenir.
- **Giriş kilidi:** sistem genelindeki 20 hatalı deneme sınırı herkesin girişini kapatıyordu. Kilit artık hesap başınadır (15 dakikada 10 hatalı deneme). Hesabın daha önce giriş yaptığı cihaz ayrı sayılır; başkasının denemeleri o cihazdan girişi engellemez. Sayfayı yenilemek hesap sayacını sıfırlamaz.
- **Öğretmenlere iki adımlı doğrulama:** `[hesaplar.ogretmenler.<ad>]` bölümüne isteğe bağlı `totp_secret`. Kurulum: Güvenlik merkezi.
- **Yedek:** şifresiz `.db` indirme kaldırıldı; yalnızca şifreli `.goyedek` indirilir. Eski `.db` yedekleri geri yüklenebilir.
- **"Deneme verilerini sil" aracı kaldırıldı** (`deneme_verisi.py`).
- **Metinler:** "Sınırlar" yenilendi; kontrol listesi herkese açık sayfadan Güvenlik merkezine taşındı; gizlilik sayfalarında sunucu yeri, cihaz jetonu ve yedek açıklamaları düzeltildi (7 dil, `i18n_v327.py`).
- **requirements.txt:** test edilen sürümler üst sınır oldu.
- Veritabanı şema numarası değişmedi (6): v3.26.x'e geri dönülürse aynı yedekler açılır.

## v3.28.0
- **İsim maskeleme (yalnız yapay zekâya giden kopya):** metindeki kişi adları gönderilmeden önce `[kişi 1]` gibi etiketlerle değişir; özet gelince gerçek ad geri konur. Saklanan metin ve rehber öğretmenin gördüğü ekran değişmez. Yönetici notlarının yapay zekâ taramasında da uygulanır. Ad listesi okunamazsa metin hiç gönderilmez, yerel kurallar çalışır (`isim_maskeleme.py`, `isim_verisi/`).
- **Sınırı:** bütün adları yakalayamaz. Önceden görülmemiş 40 uydurma cümlede 36 adın 34'ünü gizledi (geliştirici denemesi; gerçek öğrenci metniyle ölçülmedi). Küçük harfle yazılan ve günlük kelime de olan adlar (özlem, çınar) kaçabilir.
- **Site geneli bildirim sınırı:** 10 dakikada 120 bildirimden sonra bildirim alınmaya devam eder, yapay zekâ atlanır ve Kurucu paneli kırmızı uyarı gösterir; 400'den sonra yeni bildirim birkaç dakika alınmaz (günlük hak yanmaz, yazılan metin silinmez, 112 hatırlatılır). Resimler için ayrıca toplam boyut sınırı vardır.
- **Kayıt görüntüleme günlüğü:** hangi hesabın hangi kaydı açtığı mühürlü yönetim günlüğüne yazılır (kayıt numarasıyla; metin ve takip kodu yazılmaz).
- **Yapay zekâ metni düz yazı gösterilir:** neden ve hata metinlerindeki bağlantı, resim ve biçim işaretleri çalışmaz.
- Veritabanı şema numarası değişmedi (6): v3.27.0'a geri dönülürse aynı yedekler açılır.
- Test: testler/test_v328_guvenlik_paketi.py.

### v3.28.0: tüm site denetimi (25 sayfa, 7 dil, bilgisayar ve telefon boyutu)
- **Dil karışması:** seçilen dil bütün ziyaretçiler için ortaktı; biri Arapça seçince aynı anda sayfası açılan başkası da Arapça metin görebiliyordu. Dil artık ziyaretçiye özeldir.
- **Yedeği geri yükleme:** 5 MB'den büyük (fotoğraflı) yedek geri yüklenemiyordu. Sınır yalnız Kurucu geri yükleme ekranındayken 150 MB olur, en geç 15 dakika sonra 5 MB'ye döner.
- **Arapça düzen:** açıklamalar, listeler, tablolar ve grafikler düzeltildi; kapalı menü telefonda yazıların üstüne binmiyor; acil hat numaraları ters sırada görünmüyor; dil adları kendi dilinde.
- **Telefon:** menü kapalı başlar ve sayfa seçilince kapanır; sayfa yolu üst şeridin altında kalmaz.
- **Kurucu ekranı:** öğretmen uyarılarında takip kodu yerine kayıt numarası yazar.
- **Ortak cihaz:** sorgulanan takip kodu sayfadan çıkınca silinir; çıkışta üretilen parola, kurulum anahtarı ve hazır yedek de silinir.
- Bildirim metni uzunluğu (3000) sunucuda da denetlenir; olmayan hesapla giriş denemesi aynı sürede yanıtlanır; ölçüm kutularında yazı kesilmez; tablolardaki eksik çeviriler tamamlandı.
- **Dil:** yalnız bir hata veya uyarı çıkınca görünen yaklaşık 100 mesaj da 6 dile çevrildi (oturum kapanması, telefon kodu, hesap uyarıları, yedek hataları, takip kodu notu). Yeni bir test, çevrilmemiş ekran mesajı eklenirse hata verir. Secrets/GitHub kurulum hataları Türkçe kalır; bunları yalnız siteyi kuran görür.

## v3.29.0
Dış denetim listesindeki 26 madde koda karşı doğrulandı; düşük riskli olanlar düzeltildi.
- **Yapay zekâ modeli:** Groq, `llama-3.3-70b-versatile` ve `llama-3.1-8b-instant` modellerini 16.08.2026'da ücretsiz hesaplara kapattı. Varsayılan artık `openai/gpt-oss-120b`; yedekler `openai/gpt-oss-20b` ve `qwen/qwen3.8-27b`. Secrets'ta kapanmış bir model yazılı kalsa da kullanılmaz. "Model kapatıldı" (HTTP 400) hatası eskiden denemeyi durduruyordu; artık sıradaki model denenir.
- **Kota:** ücretsiz hesapta model başına dakikada 10, günde 100 istek sınırı var. Sınır geçici dolarsa istek arka planda 65, 130 ve 260 saniye sonra yeniden denenir. Kota dolması yedek modeli kalıcı yapmaz ve devre kesiciyi tetiklemez.
- **Kısa bildirim:** kısa olmak artık tek başına karantina nedeni değil. Latin harfli olmayan metin "rastgele tuş" sayılmaz.
- **Sözlük (2.1):** olmuş olayı anlatan ifadeler (dövdüler, vurdular, lakap taktılar, dışladılar, tehdit etti...) ve yeni "fiziksel" kategorisi.
- **Deyimler:** "bomba gibi", "bıçak gibi soğuk", "bıçak sırtı", "silah arkadaşı", "zorlanıyorum" alarm vermez; cümlede başka tehlike sözü varsa yine yakalanır.
- **Yabancı dil:** Türkçe görünmeyen metin en az 4 puan alır ve "insan incelemesi gerekir" notu düşer. Tahmin kabadır.
- **Ek bilgi yapay zekâya da gider;** puanı yalnız yükseltebilir. Geç gelen ilk analiz, ek bilginin yükselttiği puanı artık düşüremez.
- **Acil bildirim:** Yönetici/öğretmen hangi sayfada olursa olsun incelenmemiş acil bildirimi görür (dakikada bir yenilenir, yalnız adet; oturum süresini uzatmaz). Siteye giriş yapılmamışsa yine kimse uyarılmaz. Bildirim formu sitenin 7/24 izlenmediğini söyler.
- **Özet sayacı:** Kırmızı/Turuncu yanında risk puanı 7+ kayıtları da sayar ("Acil / Öncelikli" sekmesiyle aynı liste).
- **Metinler:** Kurucu girişindeki "ayrıntılarını göremez" cümlesi düzeltildi; aydınlatma metni ek bilgiyi ve (açıksa) şifreli GitHub yedeğini yazar.
- **Menü:** giriş yapmamış ziyaretçi kilitli sayfaları görmez.
- Veritabanı şema numarası değişmedi (6): v3.28.0'a geri dönülürse aynı yedekler açılır.
- Gerçek Groq servisiyle denenmedi (testlerde ağ sahtedir). Yükledikten sonra "Yapay zekâ bağlantısını test et" düğmesiyle bakılmalı.
- Test: testler/test_v329_dis_denetim.py.

## v3.30.3
60 uydurma metinle yapılan denemede kaçırılan ciddi metinler için düzeltme (yalnız yerel kurallar; veritabanı ve ekranlar değişmedi).
- **Gizlenmiş yazım:** `b.ı.ç.a.k`, `b ı ç a k`, `s1lah`, `ö1dürcem` gibi yazımlar çözülüp aranır. Eskiden sözlük bunu kısmen yapıyordu, risk puanı hiç yapmıyordu.
- **Sözlük (2.2):** konuşma dilindeki tehditler (öldürcem, dövecez, gebertirim, gününü görürsün), silah/bıçak görme ve taşıma, yakma tehdidi, haraç, taciz, "yok olmak istiyorum" gibi kendine zarar sözleri, az sayıda İngilizce ve Azerbaycanca söz.
- **Ölçüm** (öncelik yalnız metinden; yapay zekâ servisi kapalı): gizlenmiş 20 ciddi metinde Turuncu/Kırmızı çıkan 6'dan 20'ye çıktı. Sözlük bu metinlere bakılarak genişletildiği için bu sayı başarı oranı değildir. Geliştiricinin ayrıca yazdığı 24 ciddi cümlede öne çıkan 7'den 19'a çıktı; kaçan 5 cümleden 2'sinin sözü sonradan eklendi.
- **Bilinen yanlış alarmlar:** zararsız 20 metinden 3'ü Turuncu/Kırmızı çıkar (dizi, film, "gebertirim" şakası); önceki sürümde 2'ydi. Bilerek bırakıldı: "filmde", "şakayla" gibi sözlerle alarmı susturmak gerçek bir olayı gizleyebilir.
- Test: testler/test_v3303_gizlenmis_yazim.py, testler/veri/deneme_60_metin.csv.

## v3.30.4
Başka bir yapay zekâdan alınan ikinci 60 metin ve argo sözlüğü (yalnız yerel kurallar; veritabanı ve ekranlar değişmedi).
- **İlk ölçüm (kod değiştirilmeden, rapora yazılacak oran):** 20 gizli ciddi metnin 1'i öne çıktı; 20 zararsız metnin 4'ü yanlış alarm verdi. v3.30.2 ve v3.30.3 aynı sonucu verdi. Yapay zekâ servisi (Groq) kapalıydı. Aşağıdaki kurallar bu oranı değiştirmez.
- **Bağlam kuralları (algılayıcı 2.3):** "demir", "geçiş parası", "benzetmek" gibi sözler tek başına sayılmaz; yanında taşıma, tehdit veya zorla para isteme anlatan söz varsa sayılır. Tehdit, dövme, haraç, taciz, silah ve kendine zarar için.
- **Kendine zarar kuralları** 5. basamağa (psikiyatri desteği) yönlendirir.
- **Yanlış alarm:** tırnaklı 'bomba' gibi artık alarm vermez.
- **Kurallardan sonra aynı metinler:** 19/20 öne çıkar, 3/20 yanlış alarm. Kurallar bu metinlere bakılarak yazıldığı için başarı oranı değildir.
- Test: testler/test_v3304_baglam_kurallari.py.

## v3.31.0
Yönlendirme basamağında son kararı yetkili verir.
- **Form:** "İnceleme ve yönlendirme" bölümüne "Yönlendirme basamağı (yetkili kararı)", "Kararı veren yetkili kişi" ve "Karar gerekçesi" eklendi. Varsayılan "Henüz karar verilmedi"dir; öneri kendiliğinden karar sayılmaz.
- **Gerekçe:** öneriden farklı kararda zorunludur. Eksikse formdaki hiçbir değişiklik kaydedilmez, yazılanlar kaybolmaz.
- **Kart:** öneri ile yetkili kararı ayrı gösterilir (karar, tarih, karar veren, gerekçe). Öneri karardan sonra değiştiyse karar anındaki öneri de yazar. Butonlar pasif kalır.
- **Geçmiş:** her karar, değişiklik ve geri alma işlem geçmişine yazılır. CSV'ye dört karar sütunu eklendi.
- **Karar hiçbir işlem başlatmaz:** öncelik, risk puanı ve acil listesi değişmez; kimseye otomatik haber gitmez.
- **Yetki:** kararı Kurucu ve öğrenci görmez.
- **Veritabanı:** `bildirimler` tablosuna 5 sütun eklenir, şema numarası 6 kalır. v3.30.4 koduyla denendi: aynı veritabanını ve yeni yedeği açar.
- Çeviriler: i18n_v331.py (7 dil). Test: testler/test_v331_yetkili_karari.py.

## v3.32.0
Kurucu panelinde Test modu: 60 uydurma metin, 10'ar 10'ar gerçek analizden (yapay zekâ dahil) geçirilir.
- **Kapalıyken** panelde yalnız "Test modunu aç" düğmesi görünür; sitenin geri kalanı v3.31.0 ile aynıdır.
- **Ayrı kayıt:** sonuçlar `bildirimler` tablosuna hiç yazılmaz; `test_turlari` ve `test_sonuclari` tablolarında TEST işaretiyle durur. Listelerde, istatistikte, CSV/PDF'te, e-posta uyarısında, acil şeridinde ve yetkili kararında yoktur.
- **Denenmeyen:** form gönderme, kayıt yazma ve e-posta adımları test modunda çalışmaz; yalnız analiz (öncelik, puan, karantina) denenir.
- **Metinler:** Set 3 (sözlük bu sete bakılarak değiştirilmedi, rapor için), Set 2 ve Set 1. Sözlük değişmedi.
- **Yavaş gönderim:** 15 saniyede bir metin, partiler arasında en az 60 saniye, 24 saatte en çok 60 metin. Son 5 dakikada gerçek bildirim geldiyse test başlamaz, sürüyorsa durur.
- **Hata:** yapay zekâ yanıt vermezse parti durur, yazılanlar kalır, yanıtsız metinler sonra yeniden denenir. Test hataları gerçek bildirimlerin analizini etkilemez (`llm_analiz.analiz_et(durum=...)`).
- **Silme yok:** test turu yalnız arşivlenir. Her işlem yönetim günlüğüne yazılır.
- **Veritabanı:** iki tablo Test modu ilk açılınca oluşur, şema numarası 6 kalır. v3.31.0 koduyla denendi: aynı veritabanını ve yeni yedeği açar.
- Gerçek Groq servisiyle denenmedi (testlerde ağ sahtedir).
- Çeviriler: i18n_v332.py (7 dil). Test: testler/test_v332_test_modu.py.

## v3.32.1
Test modunun ilk canlı denemede "Beklenmeyen bir hata" ile durması düzeltildi.
- **Neden:** Streamlit, yeni kod yüklenirken açık sekme yoksa değişen modülleri bellekten atmıyor. Yeni `app.py` ve `test_modu.py`, bellekte kalan eski `llm_analiz.py` ile çalıştı. Aynı ekran yerelde gerçek sunucuyla yeniden üretildi (v3.31.0 açıkken, tarayıcı kapalıyken v3.32.0 yüklendi). Canlı günlük görülmedi.
- **Düzeltme:** kod dosyaları değiştiyse site kendi modüllerini bir kez bellekten çıkarıp yeniden yükler (`app._kodu_tazele`). Veritabanı hazırlığı ve uzak yedek bağlantısı da yeni kodla bir kez daha kurulur. Kayıtlara dokunulmaz.
- **Hata türü ekranda:** parti durunca neden yazar (kota, anahtar, bağlantı, süre, yanıt biçimi; site içi hatada tür ve kısa teknik kod). Hatanın iletisi hiçbir yere yazılmaz.
- Veritabanı, sözlük, metinler ve hız aynı. Gerçek Groq servisiyle denenmedi.
- Test: testler/test_v3321_kod_tazeleme.py, testler/test_v332_test_modu.py.
