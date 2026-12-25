"""v3.28: güvenlik paketi metinlerinin çevirileri (İngilizce + DE/FR/ES/AR/AZ). i18n.py dosyanın sonunda yükler.

Her satır: Türkçe metin -> (English, Deutsch, Français, Español, العربية, Azərbaycan dili)
"""

DILLER = ("English", "Deutsch", "Français", "Español", "العربية", "Azərbaycan dili")

METINLER = {
    "Ad sorulmaz. Yazıdaki isimleri okul görevlisi görür; yapay zekâya giden kopyada gizlenir, ama bazıları kaçabilir. Resimdeki isimler gizlenmez.": (
        "No name is asked for. School staff see names in the text; they are hidden in the copy sent to the AI, but some may slip through. Names in images are not hidden.",
        "Es wird kein Name abgefragt. Das Schulpersonal sieht Namen im Text; in der Kopie für die KI werden sie verborgen, einzelne können aber durchrutschen. Namen auf Bildern werden nicht verborgen.",
        "Aucun nom n'est demandé. Le personnel scolaire voit les noms dans le texte ; ils sont masqués dans la copie envoyée à l'IA, mais certains peuvent échapper au masquage. Les noms sur les images ne sont pas masqués.",
        "No se pide el nombre. El personal escolar ve los nombres del texto; se ocultan en la copia que se envía a la IA, pero alguno puede escaparse. Los nombres en las imágenes no se ocultan.",
        "لا يُطلب الاسم. يرى موظفو المدرسة الأسماء في النص؛ وتُخفى في النسخة المرسلة إلى الذكاء الاصطناعي، لكن قد يفلت بعضها. أما الأسماء في الصور فلا تُخفى.",
        "Ad soruşulmur. Mətndəki adları məktəb əməkdaşı görür; süni intellektə gedən nüsxədə gizlədilir, amma bəziləri gözdən qaça bilər. Şəkildəki adlar gizlədilmir."),
    "Yazdığın kişi adları yapay zekâya giden kopyada gizlenir, ama bazıları kaçabilir. Okul görevlisi yazını aynen görür.": (
        "Names you write are hidden in the copy sent to the AI, but some may slip through. School staff see your text as you wrote it.",
        "Namen, die du schreibst, werden in der Kopie für die KI verborgen, einzelne können aber durchrutschen. Das Schulpersonal sieht deinen Text unverändert.",
        "Les noms que tu écris sont masqués dans la copie envoyée à l'IA, mais certains peuvent échapper au masquage. Le personnel scolaire voit ton texte tel quel.",
        "Los nombres que escribas se ocultan en la copia que se envía a la IA, pero alguno puede escaparse. El personal escolar ve tu texto tal cual.",
        "تُخفى الأسماء التي تكتبها في النسخة المرسلة إلى الذكاء الاصطناعي، لكن قد يفلت بعضها. ويرى موظفو المدرسة نصك كما كتبته.",
        "Yazdığın adlar süni intellektə gedən nüsxədə gizlədilir, amma bəziləri gözdən qaça bilər. Məktəb əməkdaşı yazını olduğu kimi görür."),
    "Metindeki kişi adları yapay zekâya giden kopyada takma etiketle değiştirilir ([kişi 1] gibi); özet gelince gerçek ad geri konur. Bazı adlar kaçabilir. Yetkili kişi metni aynen görür.": (
        "Personal names in the text are replaced with labels (such as [kişi 1]) in the copy sent to the AI; the real name is put back when the summary returns. Some names may slip through. Authorised staff see the text unchanged.",
        "Personennamen im Text werden in der Kopie für die KI durch Platzhalter (z. B. [kişi 1]) ersetzt; in der Zusammenfassung wird der echte Name wieder eingesetzt. Einzelne Namen können durchrutschen. Befugte sehen den Text unverändert.",
        "Les noms de personnes sont remplacés par des étiquettes (comme [kişi 1]) dans la copie envoyée à l'IA ; le vrai nom est rétabli au retour du résumé. Certains noms peuvent échapper au masquage. Le personnel autorisé voit le texte tel quel.",
        "Los nombres de personas se sustituyen por etiquetas (como [kişi 1]) en la copia que se envía a la IA; al volver el resumen se repone el nombre real. Algún nombre puede escaparse. El personal autorizado ve el texto sin cambios.",
        "تُستبدل أسماء الأشخاص في النص برموز (مثل [kişi 1]) في النسخة المرسلة إلى الذكاء الاصطناعي، ويُعاد الاسم الحقيقي عند عودة الملخص. قد تفلت بعض الأسماء. ويرى الشخص المخوّل النص كما هو.",
        "Mətndəki şəxs adları süni intellektə gedən nüsxədə etiketlə ([kişi 1] kimi) əvəz olunur; xülasə qayıdanda əsl ad geri qoyulur. Bəzi adlar gözdən qaça bilər. Səlahiyyətli şəxs mətni olduğu kimi görür."),
    "Serbest metin kişileri dolaylı olarak tanıtabilir; ‘tam anonim’ yerine ‘kimliksizleştirilmiş’ demek daha doğrudur. Saklanan metindeki kişi adları maskelenmez.": (
        "Free text can indirectly identify people; ‘de-identified’ is more accurate than ‘fully anonymous’. Personal names in the stored text are not masked.",
        "Freitext kann Personen indirekt erkennbar machen; „pseudonymisiert“ ist genauer als „vollständig anonym“. Personennamen im gespeicherten Text werden nicht maskiert.",
        "Le texte libre peut identifier indirectement des personnes ; « dé-identifié » est plus exact que « entièrement anonyme ». Les noms de personnes dans le texte enregistré ne sont pas masqués.",
        "El texto libre puede identificar indirectamente a personas; «desidentificado» es más exacto que «totalmente anónimo». Los nombres de personas en el texto guardado no se ocultan.",
        "قد يكشف النص الحر هوية الأشخاص بشكل غير مباشر؛ ووصف «منزوع الهوية» أدق من «مجهول تمامًا». ولا تُخفى أسماء الأشخاص في النص المحفوظ.",
        "Sərbəst mətn insanları dolayısı ilə tanıda bilər; «tam anonim» əvəzinə «kimliksizləşdirilmiş» demək daha dəqiqdir. Saxlanan mətndəki şəxs adları gizlədilmir."),
    "Site şu anda olağan dışı yoğun, bildirim alınamadı. Yazdıkların duruyor; birkaç dakika sonra tekrar gönder. Acil tehlikede 112'yi ara veya hemen bir yetişkine haber ver.": (
        "The site is unusually busy and your report was not received. Your text is still here; send it again in a few minutes. In an emergency, call 112 or tell an adult right away.",
        "Die Seite ist ungewöhnlich stark ausgelastet, deine Meldung wurde nicht angenommen. Dein Text ist noch da; sende ihn in ein paar Minuten erneut. Ruf bei akuter Gefahr die 112 an oder sag sofort einem Erwachsenen Bescheid.",
        "Le site est exceptionnellement chargé et ton signalement n'a pas été reçu. Ton texte est toujours là ; renvoie-le dans quelques minutes. En cas de danger immédiat, appelle le 112 ou préviens tout de suite un adulte.",
        "El sitio está inusualmente saturado y tu aviso no se ha recibido. Tu texto sigue aquí; vuelve a enviarlo en unos minutos. En caso de peligro inmediato, llama al 112 o avisa enseguida a un adulto.",
        "الموقع مزدحم بشكل غير معتاد ولم يُستلم بلاغك. ما كتبته ما زال موجودًا؛ أرسله مرة أخرى بعد بضع دقائق. في حالة الخطر العاجل اتصل بالرقم 112 أو أخبر شخصًا بالغًا فورًا.",
        "Sayt hazırda qeyri-adi dərəcədə yüklüdür, bildiriş qəbul olunmadı. Yazdıqların qalır; bir neçə dəqiqə sonra yenidən göndər. Təcili təhlükədə 112-yə zəng et və ya dərhal bir böyüyə xəbər ver."),
    "Şu anda çok fazla resim gönderiliyor. Bildirimini resim eklemeden gönderebilirsin; yazdıkların duruyor.": (
        "Too many images are being sent right now. You can send your report without images; your text is still here.",
        "Im Moment werden zu viele Bilder gesendet. Du kannst deine Meldung ohne Bilder senden; dein Text ist noch da.",
        "Trop d'images sont envoyées en ce moment. Tu peux envoyer ton signalement sans image ; ton texte est toujours là.",
        "Ahora mismo se están enviando demasiadas imágenes. Puedes enviar tu aviso sin imágenes; tu texto sigue aquí.",
        "يُرسل الآن عدد كبير جدًا من الصور. يمكنك إرسال بلاغك من دون صور؛ ما كتبته ما زال موجودًا.",
        "Hazırda həddindən çox şəkil göndərilir. Bildirişini şəkilsiz göndərə bilərsən; yazdıqların qalır."),
    "Açtığınız kayıtlar yönetim günlüğüne yazılır (kayıt numarasıyla; metin ve takip kodu yazılmaz).": (
        "Records you open are written to the management log (by record number; the text and tracking code are not written).",
        "Geöffnete Einträge werden im Verwaltungsprotokoll vermerkt (mit Eintragsnummer; Text und Verfolgungscode werden nicht notiert).",
        "Les dossiers que vous ouvrez sont inscrits au journal de gestion (par numéro ; ni le texte ni le code de suivi n'y figurent).",
        "Los registros que abra se anotan en el registro de gestión (por número; no se anotan el texto ni el código de seguimiento).",
        "تُسجَّل السجلات التي تفتحها في سجل الإدارة (برقم السجل فقط؛ ولا يُكتب النص ولا رمز المتابعة).",
        "Açdığınız qeydlər idarəetmə jurnalına yazılır (qeyd nömrəsi ilə; mətn və izləmə kodu yazılmır)."),
    "Kayıt görüntülendi": ("Record viewed", "Eintrag angesehen", "Dossier consulté", "Registro consultado", "تم عرض السجل", "Qeydə baxıldı"),
    "Olağan dışı bildirim yoğunluğu": (
        "Unusual report volume", "Ungewöhnlich viele Meldungen", "Volume inhabituel de signalements",
        "Volumen inusual de avisos", "عدد غير معتاد من البلاغات", "Qeyri-adi bildiriş sıxlığı"),
    "Yapay zekâ atlandı": ("AI skipped", "KI übersprungen", "IA ignorée", "IA omitida", "تم تخطي الذكاء الاصطناعي", "Süni intellekt ötürüldü"),
    "Olağan dışı bildirim yoğunluğu görüldü:": (
        "Unusual report volume detected:", "Ungewöhnlich viele Meldungen festgestellt:", "Volume inhabituel de signalements détecté :",
        "Se detectó un volumen inusual de avisos:", "رُصد عدد غير معتاد من البلاغات:", "Qeyri-adi bildiriş sıxlığı müşahidə edildi:"),
    "Sahte bildirim gönderiliyor olabilir. Gerekirse Güvenlik merkezinden bildirim alımını durdurun.": (
        "Fake reports may be being sent. If necessary, stop accepting reports in the Security centre.",
        "Möglicherweise werden falsche Meldungen gesendet. Stoppen Sie bei Bedarf die Annahme im Sicherheitszentrum.",
        "De faux signalements sont peut-être envoyés. Si nécessaire, suspendez la réception dans le centre de sécurité.",
        "Puede que se estén enviando avisos falsos. Si es necesario, detenga la recepción en el centro de seguridad.",
        "ربما تُرسل بلاغات كاذبة. أوقف استقبال البلاغات من مركز الأمان إذا لزم الأمر.",
        "Saxta bildirişlər göndərilə bilər. Lazım gələrsə, Təhlükəsizlik mərkəzindən bildiriş qəbulunu dayandırın."),
    # tablolar: güvenlik kontrol listesi, takvim, öğretmen hesapları, yönetim günlüğü
    "Son yedekten bu yana geçen gün:": (
        "Days since last backup:", "Tage seit der letzten Sicherung:", "Jours depuis la dernière sauvegarde :", "Días desde la última copia:", "الأيام منذ آخر نسخة احتياطية:", "Son ehtiyat nüsxədən keçən gün:"),
    "Başarısız giriş (24 saat):": (
        "Failed logins (24 h):", "Fehlgeschlagene Anmeldungen (24 Std.):", "Connexions échouées (24 h) :", "Accesos fallidos (24 h):", "محاولات دخول فاشلة (24 ساعة):", "Uğursuz giriş (24 saat):"),
    "listede kendiliğinden açıldı": (
        "opened automatically in the list", "automatisch in der Liste geöffnet", "ouvert automatiquement dans la liste", "abierto automáticamente en la lista", "فُتح تلقائيًا في القائمة", "siyahıda öz-özünə açıldı"),
    "seçerek açtı": (
        "opened by selection", "durch Auswahl geöffnet", "ouvert par sélection", "abierto por selección", "فُتح بالاختيار", "seçərək açdı"),
    "kayıt no": (
        "record no.", "Eintrag Nr.", "dossier n°", "registro n.º", "سجل رقم", "qeyd №"),
    "Çalışma": (
        "Activity", "Maßnahme", "Action", "Actividad", "النشاط", "Fəaliyyət"),
    "Tarih": (
        "Date", "Datum", "Date", "Fecha", "التاريخ", "Tarix"),
    "Son giriş": (
        "Last login", "Letzte Anmeldung", "Dernière connexion", "Último acceso", "آخر دخول", "Son giriş"),
    "İşlem (24 saat)": (
        "Actions (24 h)", "Aktionen (24 Std.)", "Opérations (24 h)", "Acciones (24 h)", "الإجراءات (24 ساعة)", "Əməliyyat (24 saat)"),
    "Hesap yapılandırması": (
        "Account setup", "Kontokonfiguration", "Configuration des comptes", "Configuración de cuentas", "إعداد الحسابات", "Hesab quruluşu"),
    "Secrets içindeki yönetici/kurucu hesabı geçersiz.": (
        "The administrator/founder account in Secrets is invalid.", "Das Administrator-/Gründerkonto in den Secrets ist ungültig.", "Le compte administrateur/fondateur dans Secrets n'est pas valide.", "La cuenta de administrador/fundador en Secrets no es válida.", "حساب المسؤول/المؤسس في Secrets غير صالح.", "Secrets-dəki yönetici/kurucu hesabı etibarsızdır."),
    "Yönetici ve kurucu hesapları tanımlı, parolalar PBKDF2 özetiyle saklanıyor.": (
        "Administrator and founder accounts are set; passwords are stored as PBKDF2 hashes.", "Administrator- und Gründerkonto sind eingerichtet; Passwörter werden als PBKDF2-Hash gespeichert.", "Les comptes administrateur et fondateur sont définis ; les mots de passe sont stockés sous forme de hachage PBKDF2.", "Las cuentas de administrador y fundador están definidas; las contraseñas se guardan como hash PBKDF2.", "حسابا المسؤول والمؤسس معرّفان، وتُحفظ كلمات المرور كبصمة PBKDF2.", "Yönetici və kurucu hesabları təyin olunub, parollar PBKDF2 xülasəsi ilə saxlanılır."),
    "Ayrı hesaplar": (
        "Separate accounts", "Getrennte Konten", "Comptes séparés", "Cuentas separadas", "حسابات منفصلة", "Ayrı hesablar"),
    "Yönetici ve kurucu aynı kullanıcı adını kullanıyor.": (
        "The administrator and founder use the same username.", "Administrator und Gründer verwenden denselben Benutzernamen.", "L'administrateur et le fondateur utilisent le même nom d'utilisateur.", "El administrador y el fundador usan el mismo nombre de usuario.", "يستخدم المسؤول والمؤسس اسم المستخدم نفسه.", "Yönetici və kurucu eyni istifadəçi adından istifadə edir."),
    "Yönetici ve kurucu ayrı hesaplar.": (
        "The administrator and founder have separate accounts.", "Administrator und Gründer haben getrennte Konten.", "L'administrateur et le fondateur ont des comptes séparés.", "El administrador y el fundador tienen cuentas separadas.", "للمسؤول والمؤسس حسابان منفصلان.", "Yönetici və kurucu ayrı hesablardır."),
    "Secrets'taki totp_secret geçersiz; bu hesabın girişi kapalı. Satırı düzeltin veya silin.": (
        "The totp_secret in Secrets is invalid; this account cannot log in. Fix or delete the line.", "Das totp_secret in den Secrets ist ungültig; dieses Konto ist gesperrt. Korrigieren oder löschen Sie die Zeile.", "Le totp_secret dans Secrets n'est pas valide ; ce compte ne peut pas se connecter. Corrigez ou supprimez la ligne.", "El totp_secret en Secrets no es válido; esta cuenta no puede acceder. Corrija o borre la línea.", "قيمة totp_secret في Secrets غير صالحة؛ دخول هذا الحساب مغلق. صحّح السطر أو احذفه.", "Secrets-dəki totp_secret etibarsızdır; bu hesabın girişi bağlıdır. Sətri düzəldin və ya silin."),
    "Açık; parola sızsa bile telefondaki kod olmadan girilemez.": (
        "On; even if the password leaks, no one can log in without the code on the phone.", "Aktiv; selbst bei bekanntem Passwort ist ohne den Code vom Telefon keine Anmeldung möglich.", "Activé ; même si le mot de passe fuit, impossible d'entrer sans le code du téléphone.", "Activado; aunque se filtre la contraseña, no se puede entrar sin el código del teléfono.", "مفعّل؛ حتى لو تسربت كلمة المرور لا يمكن الدخول دون رمز الهاتف.", "Açıqdır; parol sızsa belə telefondakı kod olmadan girmək olmaz."),
    "Kapalı. Aşağıdaki bölümden kurabilirsiniz (isteğe bağlı, önerilir).": (
        "Off. You can set it up in the section below (optional, recommended).", "Aus. Sie können es im Abschnitt unten einrichten (optional, empfohlen).", "Désactivé. Vous pouvez l'installer dans la section ci-dessous (facultatif, recommandé).", "Desactivado. Puede configurarlo en la sección de abajo (opcional, recomendado).", "غير مفعّل. يمكنك إعداده من القسم أدناه (اختياري، موصى به).", "Bağlıdır. Aşağıdakı bölmədən qura bilərsiniz (istəyə bağlı, tövsiyə olunur)."),
    "Tüm öğretmen hesaplarında açık.": (
        "On for all teacher accounts.", "Für alle Lehrerkonten aktiv.", "Activé pour tous les comptes enseignants.", "Activado en todas las cuentas de docentes.", "مفعّل في جميع حسابات المعلمين.", "Bütün müəllim hesablarında açıqdır."),
    "Günlük mührü": (
        "Log seal", "Protokollsiegel", "Sceau du journal", "Sello del registro", "ختم السجل", "Jurnal möhürü"),
    "Yönetim günlüğünün zincirli imzası tutarlı.": (
        "The chained signature of the management log is consistent.", "Die verkettete Signatur des Verwaltungsprotokolls ist konsistent.", "La signature chaînée du journal de gestion est cohérente.", "La firma encadenada del registro de gestión es coherente.", "التوقيع المتسلسل لسجل الإدارة متسق.", "İdarəetmə jurnalının zəncirli imzası uyğundur."),
    "Yönetim günlüğünde değişiklik tespit edildi. Yönetim günlüğü sayfasına bakın.": (
        "A change was detected in the management log. See the management log page.", "Im Verwaltungsprotokoll wurde eine Änderung festgestellt. Siehe Seite Verwaltungsprotokoll.", "Une modification a été détectée dans le journal de gestion. Voir la page du journal.", "Se detectó un cambio en el registro de gestión. Consulte la página del registro.", "رُصد تغيير في سجل الإدارة. راجع صفحة سجل الإدارة.", "İdarəetmə jurnalında dəyişiklik aşkarlandı. Jurnal səhifəsinə baxın."),
    "Mühür anahtarı değişmiş; eski kayıtlar doğrulanamıyor.": (
        "The seal key has changed; old entries cannot be verified.", "Der Siegelschlüssel wurde geändert; alte Einträge können nicht geprüft werden.", "La clé du sceau a changé ; les anciennes entrées ne peuvent pas être vérifiées.", "La clave del sello ha cambiado; no se pueden verificar las entradas antiguas.", "تغيّر مفتاح الختم؛ لا يمكن التحقق من السجلات القديمة.", "Möhür açarı dəyişib; köhnə qeydlər yoxlanıla bilmir."),
    "Demo modu": (
        "Demo mode", "Demomodus", "Mode démo", "Modo demo", "الوضع التجريبي", "Demo rejimi"),
    "Secrets'ta demo_modu açık. Gerçek kullanımda kapatın (\"false\").": (
        "demo_modu is on in Secrets. Turn it off for real use (\"false\").", "demo_modu ist in den Secrets aktiv. Für den echten Einsatz ausschalten (\"false\").", "demo_modu est activé dans Secrets. Désactivez-le en usage réel (\"false\").", "demo_modu está activado en Secrets. Desactívelo para el uso real (\"false\").", "demo_modu مفعّل في Secrets. أوقفه عند الاستخدام الفعلي (\"false\").", "Secrets-də demo_modu açıqdır. Real istifadədə bağlayın (\"false\")."),
    "Kapalı.": (
        "Off.", "Aus.", "Désactivé.", "Desactivado.", "مغلق.", "Bağlıdır."),
    "Açık.": (
        "On.", "An.", "Activé.", "Activado.", "مفتوح.", "Açıqdır."),
    "Yapay zekâ": (
        "AI", "KI", "IA", "IA", "الذكاء الاصطناعي", "Süni intellekt"),
    "Kurucu tarafından kapatıldı; yalnızca yerel kurallar çalışıyor.": (
        "Turned off by the founder; only local rules are running.", "Vom Gründer ausgeschaltet; nur lokale Regeln sind aktiv.", "Désactivée par le fondateur ; seules les règles locales fonctionnent.", "Desactivada por el fundador; solo funcionan las reglas locales.", "أوقفه المؤسس؛ تعمل القواعد المحلية فقط.", "Kurucu tərəfindən bağlanıb; yalnız yerli qaydalar işləyir."),
    "Açık; servise yalnızca maskelenmiş metin gidiyor.": (
        "On; only masked text is sent to the service.", "An; es wird nur maskierter Text an den Dienst gesendet.", "Activée ; seul le texte masqué est envoyé au service.", "Activada; solo se envía texto ocultado al servicio.", "مفعّل؛ لا يُرسل إلى الخدمة إلا النص المُخفى.", "Açıqdır; xidmətə yalnız gizlədilmiş mətn gedir."),
    "Anahtar tanımlı değil; yerel kurallar çalışıyor.": (
        "No key is set; local rules are running.", "Kein Schlüssel hinterlegt; lokale Regeln sind aktiv.", "Aucune clé définie ; les règles locales fonctionnent.", "No hay clave definida; funcionan las reglas locales.", "لم يُحدَّد مفتاح؛ تعمل القواعد المحلية.", "Açar təyin edilməyib; yerli qaydalar işləyir."),
    "Veritabanı yedeği": (
        "Database backup", "Datenbanksicherung", "Sauvegarde de la base", "Copia de la base de datos", "نسخة قاعدة البيانات", "Verilənlər bazasının nüsxəsi"),
    "Yedek alındığına dair kayıt yok. Yedekleme sayfasından yedek alın.": (
        "There is no record of a backup. Take one on the backup page.", "Es ist keine Sicherung vermerkt. Erstellen Sie eine auf der Seite Sicherung.", "Aucune sauvegarde enregistrée. Faites-en une sur la page de sauvegarde.", "No consta ninguna copia. Haga una en la página de copias.", "لا يوجد ما يدل على أخذ نسخة احتياطية. خذ نسخة من صفحة النسخ الاحتياطي.", "Ehtiyat nüsxə barədə qeyd yoxdur. Ehtiyat nüsxə səhifəsindən nüsxə alın."),
    "Son 7 gün içinde yedek alındı.": (
        "A backup was taken in the last 7 days.", "In den letzten 7 Tagen wurde gesichert.", "Une sauvegarde a été faite ces 7 derniers jours.", "Se hizo una copia en los últimos 7 días.", "أُخذت نسخة احتياطية خلال آخر 7 أيام.", "Son 7 gündə ehtiyat nüsxə alınıb."),
    "Bildirim alımı": (
        "Accepting reports", "Annahme von Meldungen", "Réception des signalements", "Recepción de avisos", "استقبال البلاغات", "Bildiriş qəbulu"),
    "Yeni bildirim alımı durdurulmuş durumda.": (
        "Accepting new reports is stopped.", "Die Annahme neuer Meldungen ist gestoppt.", "La réception de nouveaux signalements est suspendue.", "La recepción de nuevos avisos está detenida.", "استقبال البلاغات الجديدة متوقف.", "Yeni bildiriş qəbulu dayandırılıb."),
    "Şifreli yedek özel depoya yazılıyor.": (
        "The encrypted backup is being written to a private repository.", "Die verschlüsselte Sicherung wird in ein privates Repository geschrieben.", "La sauvegarde chiffrée est écrite dans un dépôt privé.", "La copia cifrada se guarda en un repositorio privado.", "تُكتب النسخة المشفّرة في مستودع خاص.", "Şifrəli nüsxə özəl depoya yazılır."),
    "Son uzak yedekleme başarısız oldu; Kurucu panelindeki hata mesajına bakın.": (
        "The last remote backup failed; see the error message in the founder panel.", "Die letzte externe Sicherung ist fehlgeschlagen; siehe Fehlermeldung im Gründer-Panel.", "La dernière sauvegarde distante a échoué ; voir le message d'erreur dans le panneau du fondateur.", "La última copia remota falló; vea el mensaje de error en el panel del fundador.", "فشل آخر نسخ احتياطي بعيد؛ راجع رسالة الخطأ في لوحة المؤسس.", "Son uzaq nüsxələmə alınmadı; Kurucu panelindəki xəta mesajına baxın."),
    "Tanımlı değil. Site yeniden başlarsa kayıtlar silinebilir.": (
        "Not set up. Records may be lost if the site restarts.", "Nicht eingerichtet. Bei einem Neustart der Seite können Einträge verloren gehen.", "Non configurée. Les dossiers peuvent être perdus si le site redémarre.", "No configurada. Los registros pueden perderse si el sitio se reinicia.", "غير معرّف. قد تُحذف السجلات إذا أُعيد تشغيل الموقع.", "Təyin edilməyib. Sayt yenidən başlasa, qeydlər silinə bilər."),
    "Açıklama en fazla 3000 karakter olabilir.": (
        "The description can be at most 3000 characters.", "Die Beschreibung darf höchstens 3000 Zeichen lang sein.", "La description peut contenir au maximum 3000 caractères.", "La descripción puede tener como máximo 3000 caracteres.", "يمكن أن يكون الوصف 3000 حرف كحد أقصى.", "Təsvir ən çox 3000 simvol ola bilər."),
    "Yönetici iki adımlı doğrulama": (
        "Administrator two-step verification", "Zwei-Schritt-Verifizierung des Administrators", "Vérification en deux étapes de l'administrateur",
        "Verificación en dos pasos del administrador", "التحقق بخطوتين للمسؤول", "Yönetici iki addımlı doğrulama"),
    "Kurucu iki adımlı doğrulama": (
        "Founder two-step verification", "Zwei-Schritt-Verifizierung des Gründers", "Vérification en deux étapes du fondateur",
        "Verificación en dos pasos del fundador", "التحقق بخطوتين للمؤسس", "Kurucu iki addımlı doğrulama"),
    "Yönetici hesabı devre dışı bırakıldı": (
        "Administrator account disabled", "Administratorkonto deaktiviert", "Compte administrateur désactivé", "Cuenta de administrador desactivada", "تم تعطيل حساب المسؤول", "Yönetici hesabı deaktiv edildi"),
    "Hesap Kurucu tarafından askıya alındı": (
        "Account suspended by the Founder", "Konto vom Gründer gesperrt", "Compte suspendu par le fondateur", "Cuenta suspendida por el fundador", "أوقف المؤسس الحساب مؤقتًا", "Hesab Kurucu tərəfindən dayandırıldı"),
    "Kurucu tüm oturumları kapattı": (
        "The Founder ended all sessions", "Der Gründer hat alle Sitzungen beendet", "Le fondateur a fermé toutes les sessions", "El fundador cerró todas las sesiones", "أنهى المؤسس جميع الجلسات", "Kurucu bütün sessiyaları bağladı"),
    "Hareketsizlik nedeniyle oturum kapatıldı.": (
        "You were signed out because of inactivity.", "Sie wurden wegen Inaktivität abgemeldet.", "Vous avez été déconnecté pour cause d'inactivité.", "La sesión se cerró por inactividad.", "تم تسجيل الخروج بسبب عدم النشاط.", "Hərəkətsizlik səbəbindən sessiya bağlandı."),
    "Oturum Kurucu tarafından kapatıldı": (
        "Session ended by the Founder", "Sitzung vom Gründer beendet", "Session fermée par le fondateur", "Sesión cerrada por el fundador", "أنهى المؤسس الجلسة", "Sessiya Kurucu tərəfindən bağlandı"),
    "Oturumunuz Kurucu tarafından kapatıldı. Yeniden giriş yapın.": (
        "The Founder ended your session. Please sign in again.", "Der Gründer hat Ihre Sitzung beendet. Bitte melden Sie sich erneut an.", "Le fondateur a fermé votre session. Reconnectez-vous.", "El fundador cerró su sesión. Vuelva a iniciar sesión.", "أنهى المؤسس جلستك. سجّل الدخول من جديد.", "Sessiyanız Kurucu tərəfindən bağlandı. Yenidən daxil olun."),
    "Kodu dosya olarak kaydet (.txt)": (
        "Save the code as a file (.txt)", "Code als Datei speichern (.txt)", "Enregistrer le code dans un fichier (.txt)", "Guardar el código como archivo (.txt)", "احفظ الرمز كملف (.txt)", "Kodu fayl kimi saxla (.txt)"),
    "Güvenli Okul takip kodum:": (
        "My Güvenli Okul tracking code:", "Mein Güvenli-Okul-Verfolgungscode:", "Mon code de suivi Güvenli Okul :", "Mi código de seguimiento de Güvenli Okul:", "رمز المتابعة الخاص بي في Güvenli Okul:", "Güvenli Okul izləmə kodum:"),
    "Sayfayı yenilersen bu kod yeniden gösterilemez. Kodu şimdi not al veya dosya olarak kaydet.": (
        "If you refresh the page, this code cannot be shown again. Write it down now or save it as a file.", "Wenn du die Seite neu lädst, kann dieser Code nicht noch einmal angezeigt werden. Schreib ihn jetzt auf oder speichere ihn als Datei.", "Si tu actualises la page, ce code ne pourra plus être affiché. Note-le maintenant ou enregistre-le dans un fichier.", "Si actualizas la página, este código no podrá mostrarse de nuevo. Anótalo ahora o guárdalo como archivo.", "إذا حدّثت الصفحة فلن يمكن عرض هذا الرمز مرة أخرى. دوّنه الآن أو احفظه كملف.", "Səhifəni yeniləsən, bu kod yenidən göstərilə bilməz. Kodu indi qeyd et və ya fayl kimi saxla."),
    "Kodunu kaybettiysen yeniden oluşturulamaz; bu, anonimliğin bir sonucudur.": (
        "If you have lost your code, it cannot be created again; this is a consequence of anonymity.", "Wenn du deinen Code verloren hast, kann er nicht neu erstellt werden; das ist eine Folge der Anonymität.", "Si tu as perdu ton code, il ne peut pas être recréé ; c'est une conséquence de l'anonymat.", "Si has perdido tu código, no se puede volver a crear; es una consecuencia del anonimato.", "إذا فقدت رمزك فلا يمكن إنشاؤه من جديد؛ وهذه نتيجة لإخفاء الهوية.", "Kodunu itirmisənsə, yenidən yaradıla bilməz; bu, anonimliyin nəticəsidir."),
    "Hesap ayarı geçersiz:": (
        "Invalid account setting:", "Ungültige Kontoeinstellung:", "Paramètre de compte non valide :", "Configuración de cuenta no válida:", "إعداد الحساب غير صالح:", "Hesab ayarı yanlışdır:"),
    "Telefonundaki doğrulama uygulamasında (Google/Microsoft Authenticator) görünen 6 haneli kod.": (
        "The 6-digit code shown in the authenticator app on your phone (Google/Microsoft Authenticator).", "Der 6-stellige Code aus der Authenticator-App auf deinem Handy (Google/Microsoft Authenticator).", "Le code à 6 chiffres affiché dans l'application d'authentification de ton téléphone (Google/Microsoft Authenticator).", "El código de 6 dígitos que aparece en la aplicación de autenticación de tu teléfono (Google/Microsoft Authenticator).", "الرمز المكوّن من 6 أرقام الظاهر في تطبيق المصادقة على هاتفك (Google/Microsoft Authenticator).", "Telefonundakı doğrulama tətbiqində (Google/Microsoft Authenticator) görünən 6 rəqəmli kod."),
    "Bağlantı başarılı.": (
        "Connection successful.", "Verbindung erfolgreich.", "Connexion réussie.", "Conexión correcta.", "نجح الاتصال.", "Bağlantı uğurludur."),
    "Uzak yedek alındı": (
        "Remote backup taken", "Externe Sicherung erstellt", "Sauvegarde distante effectuée", "Copia remota realizada", "أُخذت نسخة احتياطية بعيدة", "Uzaq nüsxə alındı"),
    "Uzak yedek başarısız": (
        "Remote backup failed", "Externe Sicherung fehlgeschlagen", "Échec de la sauvegarde distante", "La copia remota falló", "فشل النسخ الاحتياطي البعيد", "Uzaq nüsxə alınmadı"),
    "Modern rapor oluşturuldu": (
        "Modern report created", "Moderner Bericht erstellt", "Rapport moderne créé", "Informe moderno creado", "أُنشئ التقرير الحديث", "Müasir hesabat yaradıldı"),
    "Rapor hazır. Raporun dili:": (
        "The report is ready. Report language:", "Der Bericht ist fertig. Sprache des Berichts:", "Le rapport est prêt. Langue du rapport :", "El informe está listo. Idioma del informe:", "التقرير جاهز. لغة التقرير:", "Hesabat hazırdır. Hesabatın dili:"),
    "Duyuru yayınlandı": (
        "Announcement published", "Ankündigung veröffentlicht", "Annonce publiée", "Anuncio publicado", "نُشر الإعلان", "Elan yayımlandı"),
    "Duyuru kaldırıldı": (
        "Announcement removed", "Ankündigung entfernt", "Annonce retirée", "Anuncio retirado", "أُزيل الإعلان", "Elan silindi"),
    "Tüm yönetici oturumları kapatıldı": (
        "All administrator sessions were ended", "Alle Administratorsitzungen wurden beendet", "Toutes les sessions administrateur ont été fermées", "Se cerraron todas las sesiones de administrador", "أُنهيت جميع جلسات المسؤولين", "Bütün yönetici sessiyaları bağlandı"),
    "Öğretmen notları yapay zekâ ile tarandı": (
        "Teacher notes were scanned with AI", "Lehrernotizen wurden mit KI geprüft", "Les notes des enseignants ont été analysées par l'IA", "Las notas de los docentes se revisaron con IA", "فُحصت ملاحظات المعلمين بالذكاء الاصطناعي", "Müəllim qeydləri süni intellektlə yoxlanıldı"),
    "Hesap askıya alındı": (
        "Account suspended", "Konto gesperrt", "Compte suspendu", "Cuenta suspendida", "أُوقف الحساب مؤقتًا", "Hesab dayandırıldı"),
    "Hesap askısı kaldırıldı": (
        "Account suspension lifted", "Kontosperre aufgehoben", "Suspension du compte levée", "Suspensión de la cuenta levantada", "رُفع إيقاف الحساب", "Hesabın dayandırılması ləğv edildi"),
    "Öğretmen parola özeti üretildi": (
        "Teacher password hash generated", "Passwort-Hash für Lehrkraft erzeugt", "Empreinte de mot de passe d'enseignant générée", "Resumen de contraseña de docente generado", "أُنشئت بصمة كلمة مرور لمعلم", "Müəllim parol xülasəsi yaradıldı"),
    "Parola özeti üretildi": (
        "Password hash generated", "Passwort-Hash erzeugt", "Empreinte de mot de passe générée", "Resumen de contraseña generado", "أُنشئت بصمة كلمة المرور", "Parol xülasəsi yaradıldı"),
    "**1.** Telefona Google Authenticator veya Microsoft Authenticator uygulamasını kur. **2.** Uygulamada “+” → “QR kodu tara” ile aşağıdaki kodu okut.": (
        "**1.** Install Google Authenticator or Microsoft Authenticator on the phone. **2.** In the app, choose “+” → “Scan a QR code” and scan the code below.", "**1.** Installieren Sie Google Authenticator oder Microsoft Authenticator auf dem Handy. **2.** Wählen Sie in der App „+“ → „QR-Code scannen“ und scannen Sie den Code unten.", "**1.** Installez Google Authenticator ou Microsoft Authenticator sur le téléphone. **2.** Dans l'application, choisissez « + » → « Scanner un code QR » et scannez le code ci-dessous.", "**1.** Instale Google Authenticator o Microsoft Authenticator en el teléfono. **2.** En la aplicación, elija «+» → «Escanear código QR» y escanee el código de abajo.", "**1.** ثبّت تطبيق Google Authenticator أو Microsoft Authenticator على الهاتف. **2.** في التطبيق اختر «+» ← «مسح رمز QR» وامسح الرمز أدناه.", "**1.** Telefona Google Authenticator və ya Microsoft Authenticator tətbiqini qur. **2.** Tətbiqdə “+” → “QR kodu skan et” ilə aşağıdakı kodu oxut."),
    "**3.** Uygulamanın gösterdiği 6 haneli kodu yazıp doğrula:": (
        "**3.** Enter the 6-digit code shown by the app and verify it:", "**3.** Geben Sie den 6-stelligen Code aus der App ein und bestätigen Sie ihn:", "**3.** Saisissez le code à 6 chiffres affiché par l'application et validez :", "**3.** Escriba el código de 6 dígitos que muestra la aplicación y verifíquelo:", "**3.** اكتب الرمز المكوّن من 6 أرقام الذي يعرضه التطبيق وتحقق منه:", "**3.** Tətbiqin göstərdiyi 6 rəqəmli kodu yazıb təsdiqlə:"),
    "PDF dosyasını indir": (
        "Download the PDF file", "PDF-Datei herunterladen", "Télécharger le fichier PDF", "Descargar el archivo PDF", "تنزيل ملف PDF", "PDF faylını endir"),
    "PDF yazı tipi uyarısı: Unicode yazı tipi (fonts/ klasörü) bulunamadı. Rapor seçtiğin dilde üretilir ama özel karakterler sadeleştirilir (ç→c, ş→s). Düzeltmek için fonts/ klasörünü GitHub'a yüklediğinden emin ol.": (
        "PDF font warning: the Unicode font (fonts/ folder) was not found. The report is created in your language, but special characters are simplified (ç→c, ş→s). To fix this, make sure the fonts/ folder is uploaded to GitHub.", "PDF-Schriftwarnung: Die Unicode-Schrift (Ordner fonts/) wurde nicht gefunden. Der Bericht wird in Ihrer Sprache erstellt, Sonderzeichen werden aber vereinfacht (ç→c, ş→s). Laden Sie zur Behebung den Ordner fonts/ auf GitHub hoch.", "Avertissement de police PDF : la police Unicode (dossier fonts/) est introuvable. Le rapport est créé dans votre langue, mais les caractères spéciaux sont simplifiés (ç→c, ş→s). Pour corriger, vérifiez que le dossier fonts/ est bien sur GitHub.", "Aviso de fuente PDF: no se encontró la fuente Unicode (carpeta fonts/). El informe se crea en su idioma, pero los caracteres especiales se simplifican (ç→c, ş→s). Para corregirlo, compruebe que la carpeta fonts/ esté en GitHub.", "تنبيه خط PDF: لم يُعثر على خط Unicode (مجلد fonts/). يُنشأ التقرير بلغتك لكن تُبسَّط الأحرف الخاصة (ç→c وş→s). للإصلاح تأكد من رفع مجلد fonts/ إلى GitHub.", "PDF şrift xəbərdarlığı: Unicode şrifti (fonts/ qovluğu) tapılmadı. Hesabat seçdiyin dildə yaradılır, amma xüsusi simvollar sadələşdirilir (ç→c, ş→s). Düzəltmək üçün fonts/ qovluğunu GitHub-a yüklədiyindən əmin ol."),
    "Geri yükleme yapılmadı:": (
        "Nothing was restored:", "Es wurde nichts wiederhergestellt:", "Aucune restauration effectuée :", "No se restauró nada:", "لم تتم الاستعادة:", "Bərpa edilmədi:"),
    "önceki kopya:": (
        "previous copy:", "vorherige Kopie:", "copie précédente :", "copia anterior:", "النسخة السابقة:", "əvvəlki nüsxə:"),
    "çalışma no": (
        "activity no.", "Aktivität Nr.", "activité n°", "actividad n.º", "نشاط رقم", "fəaliyyət №"),
    "v1 (eski kayıt)": (
        "v1 (old record)", "v1 (alter Eintrag)", "v1 (ancien dossier)", "v1 (registro antiguo)", "v1 (سجل قديم)", "v1 (köhnə qeyd)"),
    "Veritabanı bu uygulamadan daha yeni bir şema sürümüne sahip.": (
        "The database has a newer schema version than this app.", "Die Datenbank hat eine neuere Schemaversion als diese App.", "La base de données a une version de schéma plus récente que cette application.", "La base de datos tiene una versión de esquema más reciente que esta aplicación.", "إصدار مخطط قاعدة البيانات أحدث من هذا التطبيق.", "Verilənlər bazasının sxem versiyası bu tətbiqdən daha yenidir."),
    "Yedek, bu uygulamadan daha yeni bir şema sürümüne ait; geri yükleme iptal edildi.": (
        "The backup belongs to a newer schema version than this app; the restore was cancelled.", "Die Sicherung gehört zu einer neueren Schemaversion als diese App; die Wiederherstellung wurde abgebrochen.", "La sauvegarde provient d'une version de schéma plus récente que cette application ; la restauration a été annulée.", "La copia pertenece a una versión de esquema más reciente que esta aplicación; se canceló la restauración.", "تنتمي النسخة إلى إصدار مخطط أحدث من هذا التطبيق؛ أُلغيت الاستعادة.", "Nüsxə bu tətbiqdən daha yeni sxem versiyasına aiddir; bərpa ləğv edildi."),
    "Yerel analiz (yapay zekâ sonucu bekleniyor)": (
        "Local analysis (waiting for the AI result)", "Lokale Analyse (KI-Ergebnis steht aus)", "Analyse locale (résultat de l'IA en attente)", "Análisis local (en espera del resultado de la IA)", "تحليل محلي (بانتظار نتيجة الذكاء الاصطناعي)", "Yerli təhlil (süni intellekt nəticəsi gözlənilir)"),
    "Devre kesici açık veya yanıt alınamadı": (
        "AI paused after repeated errors, or no answer received", "KI nach wiederholten Fehlern pausiert oder keine Antwort erhalten", "IA en pause après des erreurs répétées, ou aucune réponse reçue", "IA en pausa tras errores repetidos o sin respuesta", "أُوقف الذكاء الاصطناعي مؤقتًا بعد أخطاء متكررة أو لم يصل رد", "Təkrarlanan xətalardan sonra süni intellekt dayandırılıb və ya cavab alınmadı"),
    "Olağan dışı yoğunluk; yalnız yerel kurallar kullanıldı": (
        "Unusual load; only local rules were used", "Ungewöhnlich hohe Last; nur lokale Regeln wurden verwendet", "Charge inhabituelle ; seules les règles locales ont été utilisées", "Carga inusual; solo se usaron las reglas locales", "ضغط غير معتاد؛ استُخدمت القواعد المحلية فقط", "Qeyri-adi sıxlıq; yalnız yerli qaydalar istifadə edildi"),
    "Yanıt alınamadı; yerel analiz geçerli": (
        "No answer received; the local analysis applies", "Keine Antwort erhalten; die lokale Analyse gilt", "Aucune réponse reçue ; l'analyse locale s'applique", "No hubo respuesta; vale el análisis local", "لم يصل رد؛ يُعتمد التحليل المحلي", "Cavab alınmadı; yerli təhlil etibarlıdır"),
    "Benzersiz takip kodu üretilemedi.": (
        "A unique tracking code could not be created.", "Es konnte kein eindeutiger Verfolgungscode erstellt werden.", "Impossible de créer un code de suivi unique.", "No se pudo crear un código de seguimiento único.", "تعذّر إنشاء رمز متابعة فريد.", "Unikal izləmə kodu yaradıla bilmədi."),
    "Geçersiz durum veya birim.": (
        "Invalid status or unit.", "Ungültiger Status oder ungültige Stelle.", "Statut ou service non valide.", "Estado o unidad no válidos.", "حالة أو وحدة غير صالحة.", "Yanlış status və ya bölmə."),
    "Sorumlu kişi en fazla 100 karakter olabilir.": (
        "The responsible person can be at most 100 characters.", "Die zuständige Person darf höchstens 100 Zeichen lang sein.", "La personne responsable peut contenir au maximum 100 caractères.", "La persona responsable puede tener como máximo 100 caracteres.", "يمكن أن يكون اسم الشخص المسؤول 100 حرف كحد أقصى.", "Məsul şəxs ən çox 100 simvol ola bilər."),
    "Geçersiz öncelik seviyesi.": (
        "Invalid priority level.", "Ungültige Prioritätsstufe.", "Niveau de priorité non valide.", "Nivel de prioridad no válido.", "مستوى أولوية غير صالح.", "Yanlış prioritet səviyyəsi."),
    "Geçersiz karantina durumu.": (
        "Invalid quarantine status.", "Ungültiger Quarantänestatus.", "Statut de quarantaine non valide.", "Estado de cuarentena no válido.", "حالة حجر غير صالحة.", "Yanlış karantin statusu."),
    "Not boş olamaz ve en fazla 1000 karakter olabilir.": (
        "The note cannot be empty and can be at most 1000 characters.", "Die Notiz darf nicht leer sein und höchstens 1000 Zeichen haben.", "La note ne peut pas être vide et peut contenir au maximum 1000 caractères.", "La nota no puede estar vacía y puede tener como máximo 1000 caracteres.", "لا يمكن أن تكون الملاحظة فارغة، وحدّها الأقصى 1000 حرف.", "Qeyd boş ola bilməz və ən çox 1000 simvol ola bilər."),
    "Veri saklama politikası gereği kayıt silme devre dışıdır. Kayıtlar süre dolunca silinmez.": (
        "Under the data retention policy, deleting records is disabled. Records are not deleted when a period ends.", "Gemäß der Aufbewahrungsrichtlinie ist das Löschen von Einträgen deaktiviert. Einträge werden nach Ablauf einer Frist nicht gelöscht.", "Selon la politique de conservation, la suppression des dossiers est désactivée. Les dossiers ne sont pas supprimés à l'expiration d'un délai.", "Según la política de conservación, la eliminación de registros está desactivada. Los registros no se eliminan al vencer un plazo.", "وفق سياسة الاحتفاظ بالبيانات، حذف السجلات معطّل. ولا تُحذف السجلات بانتهاء المدة.", "Məlumat saxlama siyasətinə görə qeydlərin silinməsi bağlıdır. Müddət bitəndə qeydlər silinmir."),
    "Resim boyutu sınırına ulaşıldı": (
        "Image size limit reached", "Grenze für Bildgrößen erreicht", "Limite de taille des images atteinte", "Se alcanzó el límite de tamaño de imágenes", "بُلغ حد حجم الصور", "Şəkil ölçüsü limitinə çatıldı"),
    "Sorumlu kişi/birim bilgisi 1-100 karakter olmalıdır.": (
        "The responsible person or unit must be 1-100 characters.", "Zuständige Person oder Stelle muss 1-100 Zeichen lang sein.", "La personne ou le service responsable doit contenir de 1 à 100 caractères.", "La persona o unidad responsable debe tener entre 1 y 100 caracteres.", "يجب أن يكون اسم الشخص أو الوحدة المسؤولة من 1 إلى 100 حرف.", "Məsul şəxs/bölmə məlumatı 1-100 simvol olmalıdır."),
    "Açıklama en fazla 2000 karakter olabilir.": (
        "The description can be at most 2000 characters.", "Die Beschreibung darf höchstens 2000 Zeichen lang sein.", "La description peut contenir au maximum 2000 caractères.", "La descripción puede tener como máximo 2000 caracteres.", "يمكن أن يكون الوصف 2000 حرف كحد أقصى.", "Təsvir ən çox 2000 simvol ola bilər."),
    "Geçerli bir planlanan tarih girilmelidir.": (
        "Enter a valid planned date.", "Geben Sie ein gültiges geplantes Datum ein.", "Saisissez une date prévue valide.", "Introduzca una fecha prevista válida.", "أدخل تاريخًا مخططًا صالحًا.", "Düzgün planlaşdırılan tarix daxil edilməlidir."),
    "Geçersiz çalışma durumu.": (
        "Invalid activity status.", "Ungültiger Aktivitätsstatus.", "Statut d'activité non valide.", "Estado de actividad no válido.", "حالة نشاط غير صالحة.", "Yanlış fəaliyyət statusu."),
    "Değerlendirme notu en fazla 1000 karakter olabilir.": (
        "The evaluation note can be at most 1000 characters.", "Die Bewertungsnotiz darf höchstens 1000 Zeichen lang sein.", "La note d'évaluation peut contenir au maximum 1000 caractères.", "La nota de evaluación puede tener como máximo 1000 caracteres.", "يمكن أن تكون ملاحظة التقييم 1000 حرف كحد أقصى.", "Qiymətləndirmə qeydi ən çox 1000 simvol ola bilər."),
    "Önleyici çalışma bulunamadı.": (
        "Preventive activity not found.", "Präventionsaktivität nicht gefunden.", "Action de prévention introuvable.", "No se encontró la actividad preventiva.", "لم يُعثر على النشاط الوقائي.", "Profilaktik fəaliyyət tapılmadı."),
    "Bu dosya Güvenli Okul şifreli yedeği değil.": (
        "This file is not an encrypted Güvenli Okul backup.", "Diese Datei ist keine verschlüsselte Güvenli-Okul-Sicherung.", "Ce fichier n'est pas une sauvegarde chiffrée de Güvenli Okul.", "Este archivo no es una copia cifrada de Güvenli Okul.", "هذا الملف ليس نسخة احتياطية مشفّرة من Güvenli Okul.", "Bu fayl Güvenli Okul şifrəli nüsxəsi deyil."),
    "Yedek dosyası bozuk.": (
        "The backup file is damaged.", "Die Sicherungsdatei ist beschädigt.", "Le fichier de sauvegarde est endommagé.", "El archivo de copia está dañado.", "ملف النسخة الاحتياطية تالف.", "Nüsxə faylı zədəlidir."),
    "Parola yanlış veya dosya değiştirilmiş/bozuk.": (
        "Wrong password, or the file was changed or damaged.", "Falsches Passwort, oder die Datei wurde verändert oder beschädigt.", "Mot de passe incorrect, ou fichier modifié ou endommagé.", "Contraseña incorrecta o archivo modificado o dañado.", "كلمة المرور خاطئة أو الملف معدَّل أو تالف.", "Parol yanlışdır və ya fayl dəyişdirilib/zədələnib."),
    "Otomatik süreli silme yok": (
        "No automatic timed deletion", "Keine automatische Löschung nach Frist", "Pas de suppression automatique après un délai", "Sin eliminación automática por plazo", "لا حذف تلقائي بعد مدة", "Avtomatik müddətli silmə yoxdur"),
    "Eski kimlikli kayıtlar varsa erişim kısıtlanmalı ve yetkili kişilerce gözden geçirilmelidir.": (
        "If old records with identities exist, access should be restricted and authorised staff should review them.", "Falls alte Einträge mit Namen vorhanden sind, sollte der Zugriff beschränkt und von Befugten geprüft werden.", "S'il existe d'anciens dossiers nominatifs, l'accès doit être limité et ils doivent être revus par des personnes autorisées.", "Si hay registros antiguos con identidad, el acceso debe restringirse y deben revisarlos personas autorizadas.", "إذا وُجدت سجلات قديمة تتضمن الهوية فيجب تقييد الوصول إليها ومراجعتها من قِبل مخوّلين.", "Köhnə kimlikli qeydlər varsa, giriş məhdudlaşdırılmalı və səlahiyyətli şəxslər tərəfindən nəzərdən keçirilməlidir."),
    "Anlamsız görünen önleyici çalışma kaydı": (
        "Preventive activity record that looks meaningless", "Sinnlos wirkender Eintrag zur Präventionsaktivität", "Fiche d'action de prévention qui semble dénuée de sens", "Registro de actividad preventiva que parece sin sentido", "سجل نشاط وقائي يبدو بلا معنى", "Mənasız görünən profilaktik fəaliyyət qeydi"),
    "Anlamsız görünen inceleme notu": (
        "Review note that looks meaningless", "Sinnlos wirkende Prüfnotiz", "Note d'examen qui semble dénuée de sens", "Nota de revisión que parece sin sentido", "ملاحظة مراجعة تبدو بلا معنى", "Mənasız görünən yoxlama qeydi"),
    "alanı anlamsız karakterlerden oluşuyor.": (
        "field consists of meaningless characters.", "besteht aus sinnlosen Zeichen.", "contient des caractères dénués de sens.", "contiene caracteres sin sentido.", "يتكوّن من أحرف بلا معنى.", "sahəsi mənasız simvollardan ibarətdir."),
    "not anlamsız karakterlerden oluşuyor.": (
        "the note consists of meaningless characters.", "die Notiz besteht aus sinnlosen Zeichen.", "la note contient des caractères dénués de sens.", "la nota contiene caracteres sin sentido.", "تتكوّن الملاحظة من أحرف بلا معنى.", "qeyd mənasız simvollardan ibarətdir."),
    "not metninde uygunsuz ifade algılandı.": (
        "inappropriate wording was detected in the note.", "in der Notiz wurde eine unangemessene Formulierung erkannt.", "une expression inappropriée a été détectée dans la note.", "se detectó una expresión inapropiada en la nota.", "رُصدت عبارة غير لائقة في الملاحظة.", "qeyd mətnində uyğunsuz ifadə aşkarlandı."),
    "Son 24 saatte hesabın yazdığı not veya çalışma kaydı yok.": (
        "The account wrote no notes or activity records in the last 24 hours.", "Das Konto hat in den letzten 24 Stunden keine Notizen oder Aktivitäten eingetragen.", "Le compte n'a écrit aucune note ni fiche d'action ces dernières 24 heures.", "La cuenta no escribió notas ni registros de actividad en las últimas 24 horas.", "لم يكتب الحساب أي ملاحظة أو سجل نشاط خلال آخر 24 ساعة.", "Son 24 saatda hesabın yazdığı qeyd və ya fəaliyyət qeydi yoxdur."),
    "bilinmeyen hata": (
        "unknown error", "unbekannter Fehler", "erreur inconnue", "error desconocido", "خطأ غير معروف", "naməlum xəta"),
    "gerekçe yok": (
        "no reason given", "keine Begründung", "aucune justification", "sin justificación", "بلا مبرر", "əsaslandırma yoxdur"),
    "Anahtar kelimeler:": (
        "Keywords:", "Schlüsselwörter:", "Mots-clés :", "Palabras clave:", "الكلمات المفتاحية:", "Açar sözlər:"),
    "Açıklama anlaşılır bir metin içermiyor.": (
        "The description contains no understandable text.", "Die Beschreibung enthält keinen verständlichen Text.", "La description ne contient pas de texte compréhensible.", "La descripción no contiene un texto comprensible.", "لا يتضمن الوصف نصًا مفهومًا.", "Təsvirdə anlaşılan mətn yoxdur."),
    "Kritik anahtar kelime:": (
        "Critical keyword:", "Kritisches Schlüsselwort:", "Mot-clé critique :", "Palabra clave crítica:", "كلمة مفتاحية حرجة:", "Kritik açar söz:"),
    "Yüksek riskli anahtar kelime:": (
        "High-risk keyword:", "Schlüsselwort mit hohem Risiko:", "Mot-clé à haut risque :", "Palabra clave de alto riesgo:", "كلمة مفتاحية عالية الخطورة:", "Yüksək riskli açar söz:"),
    "Zorbalık/destek anahtar kelimesi:": (
        "Bullying/support keyword:", "Schlüsselwort zu Mobbing/Hilfe:", "Mot-clé harcèlement/soutien :", "Palabra clave de acoso/apoyo:", "كلمة مفتاحية عن التنمر/الدعم:", "Zorakılıq/dəstək açar sözü:"),
    "Metin sinyali:": (
        "Text signal:", "Textsignal:", "Signal du texte :", "Señal del texto:", "إشارة النص:", "Mətn siqnalı:"),
    "Yerel kural spam dedi; yapay zekâ anlamlı buldu, karantinaya alınmadı": (
        "The local rule flagged spam; the AI found it meaningful, so it was not quarantined", "Die lokale Regel meldete Spam; die KI hielt den Text für sinnvoll, daher keine Quarantäne", "La règle locale a signalé un spam ; l'IA l'a jugé pertinent, il n'a pas été mis en quarantaine", "La regla local lo marcó como spam; la IA lo consideró con sentido y no se puso en cuarentena", "صنّفته القاعدة المحلية كرسالة مزعجة؛ ووجده الذكاء الاصطناعي ذا معنى فلم يُحجر", "Yerli qayda spam dedi; süni intellekt mənalı saydı, karantinə alınmadı"),
    "Anlamsız, test veya alakasız içerik.": (
        "Meaningless, test or irrelevant content.", "Sinnloser, Test- oder irrelevanter Inhalt.", "Contenu dénué de sens, de test ou hors sujet.", "Contenido sin sentido, de prueba o irrelevante.", "محتوى بلا معنى أو تجريبي أو غير ذي صلة.", "Mənasız, test və ya aidiyyəti olmayan məzmun."),
    "Yanıt beklenen JSON biçiminde değil.": (
        "The AI answer was not in the expected format.", "Die KI-Antwort hatte nicht das erwartete Format.", "La réponse de l'IA n'était pas au format attendu.", "La respuesta de la IA no tenía el formato esperado.", "لم يكن رد الذكاء الاصطناعي بالصيغة المتوقعة.", "Süni intellektin cavabı gözlənilən formatda deyil."),
    "PDF oluşturma tamamlanamadı; çıktı geçerli bir PDF değil.": (
        "The PDF could not be completed; the output is not a valid PDF.", "Die PDF konnte nicht fertiggestellt werden; die Ausgabe ist keine gültige PDF.", "La création du PDF a échoué ; le résultat n'est pas un PDF valide.", "No se pudo completar el PDF; el resultado no es un PDF válido.", "تعذّر إكمال ملف PDF؛ الناتج ليس ملف PDF صالحًا.", "PDF yaradılması tamamlanmadı; nəticə düzgün PDF deyil."),
    "Saat, olayın değil bildirimin saatidir; anonim kayıtlarda zaman dakika ve saniye hassasiyetinde kaydedilir.": (
        "The time is that of the report, not of the incident; anonymous records are time-stamped to the second.", "Die Uhrzeit ist die der Meldung, nicht des Vorfalls; anonyme Einträge werden sekundengenau gespeichert.", "L'heure est celle du signalement, pas de l'incident ; les dossiers anonymes sont horodatés à la seconde.", "La hora es la del aviso, no la del incidente; los registros anónimos se guardan con precisión de segundos.", "الوقت هو وقت البلاغ لا وقت الحادثة؛ وتُسجَّل البلاغات المجهولة بدقة الثانية.", "Saat hadisənin deyil, bildirişin saatıdır; anonim qeydlərdə vaxt saniyə dəqiqliyi ilə yazılır."),
    "İsim maskeleme çalışmadı, metin gönderilmedi": (
        "Name masking failed, the text was not sent", "Die Namensmaskierung ist fehlgeschlagen, der Text wurde nicht gesendet", "Le masquage des noms a échoué, le texte n'a pas été envoyé", "Falló la ocultación de nombres; el texto no se envió", "تعذّر إخفاء الأسماء فلم يُرسل النص", "Adların gizlədilməsi alınmadı, mətn göndərilmədi"),
    "yanıt beklenen JSON biçiminde değil": (
        "the answer was not in the expected format", "die Antwort hatte nicht das erwartete Format", "la réponse n'était pas au format attendu", "la respuesta no tenía el formato esperado", "لم يكن الرد بالصيغة المتوقعة", "cavab gözlənilən formatda deyil"),
    "yanıt JSON değil": (
        "the answer was not in the expected format", "die Antwort hatte nicht das erwartete Format", "la réponse n'était pas au format attendu", "la respuesta no tenía el formato esperado", "لم يكن الرد بالصيغة المتوقعة", "cavab gözlənilən formatda deyil"),
    "içerik döndürmedi": (
        "returned no content", "lieferte keinen Inhalt", "n'a renvoyé aucun contenu", "no devolvió contenido", "لم يُرجع أي محتوى", "məzmun qaytarmadı"),
    "Anahtar tanımlı değil ([ai] bölümü, saglayici veya api_anahtari eksik/geçersiz).": (
        "No key is set (the [ai] section, saglayici or api_anahtari is missing or invalid).", "Kein Schlüssel hinterlegt (Abschnitt [ai], saglayici oder api_anahtari fehlt oder ist ungültig).", "Aucune clé définie (section [ai], saglayici ou api_anahtari absent ou non valide).", "No hay clave definida (falta o no es válida la sección [ai], saglayici o api_anahtari).", "لم يُحدَّد مفتاح (قسم [ai] أو saglayici أو api_anahtari ناقص أو غير صالح).", "Açar təyin edilməyib ([ai] bölməsi, saglayici və ya api_anahtari yoxdur və ya yanlışdır)."),
    "Anahtar geçerli, ağ erişimi var": (
        "The key is valid and the network works", "Schlüssel gültig, Netzwerkzugriff vorhanden", "Clé valide, accès réseau disponible", "Clave válida, hay acceso a la red", "المفتاح صالح والاتصال بالشبكة متاح", "Açar etibarlıdır, şəbəkə əlçatandır"),
    "Erişilebilir modeller:": (
        "Available models:", "Verfügbare Modelle:", "Modèles disponibles :", "Modelos disponibles:", "النماذج المتاحة:", "Əlçatan modellər:"),
    "Model listesi alınamadı:": (
        "Could not get the model list:", "Modelliste konnte nicht abgerufen werden:", "Impossible d'obtenir la liste des modèles :", "No se pudo obtener la lista de modelos:", "تعذّر جلب قائمة النماذج:", "Model siyahısı alına bilmədi:"),
    "Güvenlik": ("Security", "Sicherheit", "Sécurité", "Seguridad", "الأمان", "Təhlükəsizlik"),
}

# İçinde değişen sayı olan metinler: (Türkçe kalıp, 6 dildeki karşılığı)
KALIPLAR = (
    ("\\bkayıt no (\\d+)", (
        "record no. \\1", "Eintrag Nr. \\1", "dossier n° \\1", "registro n.º \\1", "سجل رقم \\1", "qeyd № \\1")),
    ("\\bçalışma no (\\d+)", (
        "activity no. \\1", "Aktivität Nr. \\1", "activité n° \\1", "actividad n.º \\1", "نشاط رقم \\1", "fəaliyyət № \\1")),
    ("Son (\\d+) dakikada (\\d+) işlem yapıldı \\(eşik (\\d+)\\)\\.", (
        "\\2 actions in the last \\1 minutes (threshold \\3).", "\\2 Aktionen in den letzten \\1 Minuten (Schwelle \\3).", "\\2 actions au cours des \\1 dernières minutes (seuil \\3).", "\\2 acciones en los últimos \\1 minutos (umbral \\3).", "\\2 إجراءً خلال آخر \\1 دقيقة (الحد \\3).", "Son \\1 dəqiqədə \\2 əməliyyat edildi (hədd \\3).")),
    ("Son (\\d+) dakikada (\\d+) kaydın durumu değiştirildi veya karantinaya alındı/çıkarıldı\\.", (
        "In the last \\1 minutes, \\2 records changed status or were moved into or out of quarantine.", "In den letzten \\1 Minuten wurden \\2 Einträge im Status geändert oder in die bzw. aus der Quarantäne verschoben.", "Au cours des \\1 dernières minutes, \\2 dossiers ont changé de statut ou sont entrés en quarantaine ou en sont sortis.", "En los últimos \\1 minutos, \\2 registros cambiaron de estado o entraron o salieron de cuarentena.", "خلال آخر \\1 دقيقة تغيّرت حالة \\2 سجلات أو نُقلت إلى الحجر أو أُخرجت منه.", "Son \\1 dəqiqədə \\2 qeydin statusu dəyişdirildi və ya karantinə alındı/çıxarıldı.")),
    ("Son (\\d+) dakikada (\\d+) kez giriş yapıldı\\.", (
        "\\2 sign-ins in the last \\1 minutes.", "\\2 Anmeldungen in den letzten \\1 Minuten.", "\\2 connexions au cours des \\1 dernières minutes.", "\\2 inicios de sesión en los últimos \\1 minutos.", "\\2 عمليات دخول خلال آخر \\1 دقيقة.", "Son \\1 dəqiqədə \\2 dəfə giriş edildi.")),
    ("Son (\\d+) dakikada (\\d+) kez yedek veya rapor alındı\\.", (
        "\\2 backups or reports taken in the last \\1 minutes.", "\\2 Sicherungen oder Berichte in den letzten \\1 Minuten.", "\\2 sauvegardes ou rapports au cours des \\1 dernières minutes.", "\\2 copias o informes en los últimos \\1 minutos.", "\\2 نسخ احتياطية أو تقارير خلال آخر \\1 دقيقة.", "Son \\1 dəqiqədə \\2 dəfə nüsxə və ya hesabat alındı.")),
    ("Son (\\d+) dakikada (\\d+) başarısız giriş denemesi var \\(herkesten gelmiş olabilir\\)\\.", (
        "\\2 failed sign-in attempts in the last \\1 minutes (they may come from anyone).", "\\2 fehlgeschlagene Anmeldungen in den letzten \\1 Minuten (können von jedem stammen).", "\\2 connexions échouées au cours des \\1 dernières minutes (elles peuvent venir de n'importe qui).", "\\2 intentos fallidos en los últimos \\1 minutos (pueden ser de cualquiera).", "\\2 محاولات دخول فاشلة خلال آخر \\1 دقيقة (قد تكون من أي شخص).", "Son \\1 dəqiqədə \\2 uğursuz giriş cəhdi var (hər kəsdən gələ bilər).")),
    ("Son (\\d+) dakikada (\\d+) bildirim\\b", (
        "\\2 reports in the last \\1 minutes", "\\2 Meldungen in den letzten \\1 Minuten", "\\2 signalements au cours des \\1 dernières minutes", "\\2 avisos en los últimos \\1 minutos", "\\2 بلاغات خلال آخر \\1 دقيقة", "Son \\1 dəqiqədə \\2 bildiriş")),
    ("(\\d[\\d.\\-: T]*\\d) tarihinde 00:00-05:00 arasında giriş yapıldı\\.", (
        "Sign-in between 00:00 and 05:00 on \\1.", "Anmeldung zwischen 00:00 und 05:00 Uhr am \\1.", "Connexion entre 00:00 et 05:00 le \\1.", "Inicio de sesión entre las 00:00 y las 05:00 el \\1.", "دخول بين 00:00 و05:00 بتاريخ \\1.", "\\1 tarixində 00:00-05:00 arasında giriş edildi.")),
    ("Açıklama en fazla (\\d+) karakter olabilir\\.", (
        "The description can be at most \\1 characters.", "Die Beschreibung darf höchstens \\1 Zeichen lang sein.", "La description peut contenir au maximum \\1 caractères.", "La descripción puede tener como máximo \\1 caracteres.", "يمكن أن يكون الوصف \\1 حرف كحد أقصى.", "Təsvir ən çox \\1 simvol ola bilər.")),
    ("Ek bilgi en fazla (\\d+) karakter olabilir\\.", (
        "Additional information can be at most \\1 characters.", "Die Zusatzinformation darf höchstens \\1 Zeichen lang sein.", "Le complément peut contenir au maximum \\1 caractères.", "La información adicional puede tener como máximo \\1 caracteres.", "يمكن أن تكون المعلومات الإضافية \\1 حرف كحد أقصى.", "Əlavə məlumat ən çox \\1 simvol ola bilər.")),
    ("Bugün en fazla (\\d+) ek bilgi eklenebilir\\.", (
        "You can add at most \\1 pieces of information today.", "Heute können höchstens \\1 Ergänzungen hinzugefügt werden.", "Vous pouvez ajouter au maximum \\1 compléments aujourd'hui.", "Hoy se pueden añadir como máximo \\1 informaciones adicionales.", "يمكن إضافة \\1 معلومات إضافية كحد أقصى اليوم.", "Bu gün ən çox \\1 əlavə məlumat əlavə edilə bilər.")),
    ("\\b(\\d+)\\. ek bilgi\\b", (
        "additional information no. \\1", "Ergänzung Nr. \\1", "complément n° \\1", "información adicional n.º \\1", "المعلومة الإضافية رقم \\1", "\\1-ci əlavə məlumat")),
    ("Parola en az (\\d+) karakter olmalıdır\\.", (
        "The password must be at least \\1 characters.", "Das Passwort muss mindestens \\1 Zeichen lang sein.", "Le mot de passe doit contenir au moins \\1 caractères.", "La contraseña debe tener al menos \\1 caracteres.", "يجب ألا تقل كلمة المرور عن \\1 أحرف.", "Parol ən azı \\1 simvol olmalıdır.")),
    ("\\b(\\d+) kayıt tarandı\\.", (
        "\\1 records scanned.", "\\1 Einträge geprüft.", "\\1 éléments analysés.", "\\1 registros revisados.", "فُحص \\1 من السجلات.", "\\1 qeyd yoxlanıldı.")),
    ("\\b(\\d+) resim, (\\d+) bağlantı\\b", (
        "\\1 images, \\2 links", "\\1 Bilder, \\2 Links", "\\1 images, \\2 liens", "\\1 imágenes, \\2 enlaces", "\\1 صور، \\2 روابط", "\\1 şəkil, \\2 keçid")),
    ("şifreli, (\\d+) bayt", (
        "encrypted, \\1 bytes", "verschlüsselt, \\1 Byte", "chiffré, \\1 octets", "cifrada, \\1 bytes", "مشفّرة، \\1 بايت", "şifrəli, \\1 bayt")),
    ("Saatlik yapay zekâ çağrı sınırına ulaşıldı \\((\\d+)\\); yerel kurallar kullanıldı\\.", (
        "The hourly AI limit was reached (\\1); local rules were used.", "Das stündliche KI-Limit wurde erreicht (\\1); lokale Regeln wurden verwendet.", "La limite horaire de l'IA est atteinte (\\1) ; les règles locales ont été utilisées.", "Se alcanzó el límite de IA por hora (\\1); se usaron las reglas locales.", "بُلغ الحد الساعي للذكاء الاصطناعي (\\1)؛ استُخدمت القواعد المحلية.", "Saatlıq süni intellekt limitinə çatıldı (\\1); yerli qaydalar istifadə edildi.")),
    (": çalışıyor \\(([\\d.,]+) sn, örnek puan (\\d+(?:[.,]\\d+)?)/10\\)", (
        ": working (\\1 s, sample score \\2/10)", ": funktioniert (\\1 s, Beispielwert \\2/10)", " : fonctionne (\\1 s, score d'exemple \\2/10)", ": funciona (\\1 s, puntuación de ejemplo \\2/10)", ": يعمل (\\1 ث، الدرجة التجريبية \\2/10)", ": işləyir (\\1 san, nümunə bal \\2/10)")),
    ("Bundan sonra '([^']+)' kullanılacak\\.", (
        "'\\1' will be used from now on.", "Ab jetzt wird '\\1' verwendet.", "'\\1' sera utilisé désormais.", "A partir de ahora se usará '\\1'.", "سيُستخدم '\\1' من الآن فصاعدًا.", "Bundan sonra '\\1' istifadə ediləcək.")),
)
