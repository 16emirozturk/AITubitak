"""Gizlilik ve güvenlik mimarisi sayfasının metinleri (TR, EN). Saf veri; yalnızca uygulamada GERÇEKTEN olanları anlatır."""

BASLIK = ("Gizlilik ve güvenlik mimarisi", "Privacy and security architecture")
ALT = ("Hangi verinin toplandığı, nerede durduğu, kime gittiği ve nelerin sınırlı kaldığı bu sayfada açıkça anlatılır.",
       "This page explains what data is collected, where it is kept, who receives it and what the limits are.")

try:      # geçici Kurucu aracı (v3.22) varsa dürüstçe belirtilir; araç kaldırılınca madde kendiliğinden kalkar
    import deneme_verisi as _dv                                                       # noqa: F401
    _DENEME = (("Kurucu, yalnızca deneme verilerini temizlemek için, yedek alıp yazılı onay vererek elle silme yapabilir; her silme yönetim günlüğüne yazılır. Otomatik silme yoktur.",
                "The Founder can delete records manually, only to clear test data, after taking a backup and giving written confirmation; every deletion is written to the administration log. There is no automatic deletion."),)
except ImportError:
    _DENEME = ()

SEKMELER = (
    ("Sıfır profil ilkesi", "Zero-profile principle", (
        ("Öğrenciler için hesap, kullanıcı adı, parola veya profil yoktur; bildirim için ad, sınıf, telefon veya e-posta istenmez.",
         "Students have no account, username, password or profile; no name, class, phone or e-mail is requested to report."),
        ("Bildirimin tek bağlantısı, rastgele üretilen gizli takip kodudur. Kodu yalnızca bildirimi yapan kişi bilir.",
         "The only link to a report is a randomly generated private tracking code known only to the person who reported."),
        ("Anonim bildirimde ad, soyad ve sınıf alanları veritabanına hiç yazılmaz.",
         "In anonymous reports the name, surname and class fields are never written to the database."),
        ("Günlük bildirim sınırı için cihaz jetonu yalnızca tek yönlü özet olarak ve 1 gün tutulur; bildirimle ilişkilendirilmez.",
         "For the daily limit, a device token is kept only as a one-way digest for 1 day and is not linked to any report."),
        ("Öğrenci sorgu ekranı yalnızca durumu gösterir; açıklama, not ve değerlendirme göstermez.",
         "The student status page shows only the status; it never shows the description, notes or assessments."),
    )),
    ("Veri yolculuğu", "Data journey", (
        ("1. Öğrenci metni yazar. Telefon, T.C. kimlik no, e-posta ve IBAN otomatik maskelenir; ham metin saklanmaz.",
         "1. The student writes the text. Phone numbers, national ID numbers, e-mails and IBANs are masked automatically; the raw text is not stored."),
        ("2. Yerel kural motoru risk puanı, özet ve spam değerlendirmesi üretir. Harici yapay zekâ anahtarı tanımlıysa maskelenmiş metin ayrıca analiz için gönderilir (aşağıya bakın).",
         "2. The local rule engine produces a risk score, summary and spam assessment. If an external AI key is configured, the masked text is also sent for analysis (see below)."),
        ("3. Kayıt, uygulamanın SQLite veritabanına yazılır. Her işlem denetim geçmişine eklenir.",
         "3. The record is written to the application's SQLite database. Every action is added to the audit history."),
        ("4. Yalnızca yetkili Yönetici hesabı bildirim içeriğini görür. Kurucu hesabı bireysel bildirimleri göremez; toplu sayılar ve sistem bakımı için ayrıdır.",
         "4. Only an authorised Administrator account sees report content. The Founder account cannot see individual reports; it is separate and covers aggregate figures and system maintenance."),
        ("5. PDF ve istatistik çıktıları yalnızca toplu sayılardır; açıklama ve takip kodu içermez.",
         "5. PDF and statistics outputs contain only aggregate counts, never descriptions or tracking codes."),
    )),
    ("Güvenlik önlemleri", "Security measures", (
        ("Yönetici, öğretmen ve Kurucu parolaları kaynak kodda değil, sunucu gizli ayarlarında (secrets) PBKDF2-SHA256 özeti olarak tutulur.",
         "Administrator, teacher and Founder passwords are not in the source code; they are kept in server secrets as PBKDF2-SHA256 digests."),
        ("Hatalı girişlerde geçici kilit, 30 dakikalık oturum zaman aşımı ve rol bazlı sayfa yetkisi uygulanır.",
         "Failed logins trigger a temporary lockout; sessions expire after 30 minutes and pages are protected by role."),
        ("Tüm veritabanı sorguları parametrelidir; kullanıcı metni arayüzde kaçışlanarak gösterilir.",
         "All database queries are parameterised; user text is escaped when displayed."),
        ("Giriş, dışa aktarım ve yönetim işlemleri denetim günlüğüne yazılır.",
         "Logins, exports and administrative actions are written to the audit log."),
        ("Kayıtlar otomatik silinmez; karantina yalnızca görünüm ayrımıdır ve geri alınabilir.",
         "Records are never deleted automatically; quarantine is only a view separation and can be reversed."),
        ("Güvenli yedek geri yükleme, işlemden önce otomatik kopya alır.",
         "Safe backup restore makes an automatic copy before the operation."),
        ("Kurucu girişi için isteğe bağlı iki adımlı doğrulama (telefondaki doğrulama uygulamasıyla 6 haneli kod) vardır; yönetici hesabı için de açılabilir.",
         "Optional two-step verification (a 6-digit code from an authenticator app) is available for the Founder login and can also be enabled for the administrator account."),
        ("Her öğretmen kendi kullanıcı adı ve parolasıyla girer; faaliyetleri ayrı izlenir ve Kurucu bir hesabı tek tıkla askıya alabilir. Yapay zekâ kimseyi kendiliğinden engellemez, karar Kurucudadır.",
         "Each teacher signs in with their own username and password; activity is monitored per account and the Founder can suspend an account with one click. The AI never blocks anyone by itself; the Founder decides."),
        ("Yönetim günlüğü zincirli bir mühürle korunur: sonradan değiştirilen veya silinen kayıt bütünlük kontrolünde görünür (gizli bir anahtar tanımlıysa kurcalama çok daha zordur).",
         "The administration log is protected by a chained seal: a record that is later altered or removed shows up in the integrity check (tampering is much harder when a secret key is configured)."),
        ("İsteğe bağlı olarak veritabanının şifreli bir kopyası özel bir GitHub deposuna yedeklenir; şifreleme anahtarı yalnızca gizli ayarlarda tutulur.",
         "Optionally, an encrypted copy of the database is backed up to a private GitHub repository; the encryption key is kept only in the secrets."),
    ) + _DENEME),
    ("Yapay zekâ ve veri", "AI and data", (
        ("Harici yapay zekâ (Groq; isteğe bağlı olarak Google Gemini) yalnızca okul yönetimi gizli ayarlara bir API anahtarı eklerse çalışır. Anahtar yoksa hiçbir veri dışarı gönderilmez.",
         "External AI (Groq; optionally Google Gemini) runs only if the school adds an API key to the secrets. Without a key, no data leaves the application."),
        ("Servise yalnızca maskelenmiş bildirim metni ve 4 form cevabı (olay türü, tekrar, devam ediyor mu, acil destek) gider. Takip kodu, saat, ad, sınıf, cihaz bilgisi ve IP gönderilmez.",
         "Only the masked report text and 4 form answers (incident type, repetition, ongoing, urgent support) are sent. Tracking code, time, name, class, device data and IP are not sent."),
        ("Model çıktısı doğrulanır; yüksek riskli yerel işaretler yapay zekâ tarafından düşürülemez. Metinde risk işareti varsa kayıt asla otomatik karantinaya alınmaz; anlamsız metin ise formda ne seçilmiş olursa olsun karantinaya girer ve acil işaretliyse yöneticiye ayrıca uyarı verilir.",
         "Model output is validated; the AI cannot lower high-risk local signals. A report whose text contains a risk signal is never auto-quarantined; meaningless text is quarantined whatever the form answers are, and if it was marked urgent the administrator gets an extra warning."),
        ("Bağlantı koparsa, anahtar geçersizse veya kota dolarsa sistem çökmez; yerel kural motoruna geçilir.",
         "If the connection drops, the key is invalid or the quota is exhausted, the system keeps working with the local rule engine."),
        ("Yapay zekâ puanı ve özeti karar değil, yönlendirmedir; kararı her zaman yetkili kişi verir.",
         "The AI score and summary are guidance, not a decision; an authorised person always decides."),
        ("Yönetici izleme: Kurucu isterse, öğretmen hesaplarının yazdığı notlar ve önleyici çalışma kayıtları (kişisel bilgiler maskelenmiş olarak) aynı servise gönderilip olağandışı davranış için taranır. Öğrenci bildirim metinleri bu taramaya gönderilmez.",
         "Administrator monitoring: if the Founder runs it, the notes written by teacher accounts and preventive-activity records (with personal information masked) are sent to the same service to be checked for unusual behaviour. Student report texts are not sent for this check."),
    )),
    ("Sınırlar ve açık riskler", "Limits and open risks", (
        ("Veritabanı dosyası uygulama tarafından ayrıca şifrelenmez; veri güvenliği barındırma ortamının disk şifrelemesine ve erişim denetimine de bağlıdır. Bağlantı şifrelemesi (HTTPS) barındırma sağlayıcısından gelir.",
         "The database file is not separately encrypted by the application; data security also depends on the hosting environment's disk encryption and access control. Transport encryption (HTTPS) comes from the hosting provider."),
        ("Ücretsiz barındırmada uygulama yeniden başlarsa yerel veritabanı sıfırlanabilir. Şifreli uzak yedek tanımlıysa son yedekten geri yüklenir; tanımlı değilse düzenli yedek indirilmelidir.",
         "On free hosting the local database can be reset when the application restarts. If an encrypted remote backup is configured it is restored from the latest backup; otherwise regular backups must be downloaded."),
        ("Serbest metin kişileri dolaylı olarak tanıtabilir; ‘tam anonim’ yerine ‘kimliksizleştirilmiş’ demek daha doğrudur. Metindeki kişi adları maskelenmez.",
         "Free text can indirectly identify people; ‘de-identified’ is more accurate than ‘fully anonymous’. Personal names inside the text are not masked."),
        ("Harici yapay zekâ kullanılırsa metin, sağlayıcının sunucularında işlenir; sağlayıcının veri saklama ve eğitim koşulları ve yurt dışı aktarım hukuken (KVKK) değerlendirilmelidir.",
         "If external AI is used, the text is processed on the provider's servers; the provider's retention and training terms and cross-border transfer must be assessed legally (KVKK/GDPR)."),
        ("Bu sayfa teknik bir açıklamadır, hukuki görüş değildir.",
         "This page is a technical description, not legal advice."),
    )),
)
