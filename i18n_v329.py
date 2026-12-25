"""v3.29: dış denetim düzeltmelerinin çevirileri (İngilizce + DE/FR/ES/AR/AZ). i18n.py dosyanın sonunda yükler.

Her satır: Türkçe metin -> (English, Deutsch, Français, Español, العربية, Azərbaycan dili)
"""

DILLER = ("English", "Deutsch", "Français", "Español", "العربية", "Azərbaycan dili")

METINLER = {
    "fiziksel": ("physical", "körperlich", "physique", "físico", "جسدي", "fiziki"),
    "Bu site 7/24 izlenmez; bildirimin hemen görülmeyebilir. Şu an tehlikedeysen beklemeden 112'yi ara veya bir yetişkine haber ver.": (
        "This site is not monitored around the clock, so your report may not be seen right away. If you are in danger now, call 112 or tell an adult without waiting.",
        "Diese Seite wird nicht rund um die Uhr überwacht; deine Meldung wird vielleicht nicht sofort gesehen. Wenn du jetzt in Gefahr bist, ruf sofort die 112 an oder sag einem Erwachsenen Bescheid.",
        "Ce site n'est pas surveillé 24 h/24 ; ton signalement ne sera peut-être pas vu tout de suite. Si tu es en danger maintenant, appelle le 112 ou préviens un adulte sans attendre.",
        "Este sitio no se supervisa las 24 horas; puede que tu aviso no se vea enseguida. Si estás en peligro ahora, llama al 112 o avisa a un adulto sin esperar.",
        "لا تتم مراقبة هذا الموقع على مدار الساعة، وقد لا يُرى بلاغك فورًا. إذا كنت في خطر الآن فاتصل بالرقم 112 أو أخبر شخصًا بالغًا دون انتظار.",
        "Bu sayt 7/24 izlənmir; bildirişin dərhal görülməyə bilər. İndi təhlükədəsənsə, gözləmədən 112-yə zəng et və ya bir böyüyə xəbər ver."),
    "Yazdığın ek bilgi de bildirimin gibi kişisel bilgileri maskelenip yapay zekâ servisine gönderilir.": (
        "Like your report, the information you add is sent to the AI service after personal details are masked.",
        "Wie deine Meldung wird auch die Ergänzung nach dem Verbergen persönlicher Angaben an den KI-Dienst gesendet.",
        "Comme ton signalement, le complément est envoyé au service d'IA après masquage des données personnelles.",
        "Igual que tu aviso, la información que añadas se envía al servicio de IA tras ocultar los datos personales.",
        "كما في بلاغك، تُرسل المعلومات الإضافية إلى خدمة الذكاء الاصطناعي بعد إخفاء البيانات الشخصية.",
        "Bildirişin kimi, yazdığın əlavə məlumat da şəxsi məlumatlar gizlədildikdən sonra süni intellekt xidmətinə göndərilir."),
    "Kurucu ekranlarında bildirim metni gösterilmez; ancak Kurucu'nun aldığı yedek dosyası bildirimleri de içerir.": (
        "The Founder's screens do not show report texts; however, the backup file the Founder downloads also contains the reports.",
        "In den Ansichten der Projektleitung werden keine Meldungstexte angezeigt; die von ihr erstellte Sicherungsdatei enthält jedoch auch die Meldungen.",
        "Les écrans du fondateur n'affichent pas le texte des signalements ; toutefois, le fichier de sauvegarde qu'il télécharge contient aussi les signalements.",
        "Las pantallas del fundador no muestran el texto de los avisos; sin embargo, la copia de seguridad que descarga también contiene los avisos.",
        "لا تعرض شاشات المؤسس نص البلاغات؛ لكن ملف النسخة الاحتياطية الذي ينزّله المؤسس يحتوي على البلاغات أيضًا.",
        "Təsisçi ekranlarında bildiriş mətni göstərilmir; lakin təsisçinin götürdüyü ehtiyat nüsxə faylında bildirişlər də var."),
    "Proje raporlama, yönetim günlüğü ve yedekleme alanı.": (
        "Area for project reporting, the management log and backups.", "Bereich für Projektberichte, Verwaltungsprotokoll und Sicherungen.",
        "Espace pour les rapports du projet, le journal de gestion et les sauvegardes.", "Área de informes del proyecto, registro de gestión y copias de seguridad.",
        "قسم تقارير المشروع وسجل الإدارة والنسخ الاحتياطي.", "Layihə hesabatları, idarəetmə jurnalı və ehtiyat nüsxə bölməsi."),
    "Açık acil/öncelikli": ("Open urgent/priority", "Offen dringend/vorrangig", "Urgents/prioritaires ouverts", "Urgentes/prioritarios abiertos",
                            "عاجل/ذو أولوية مفتوح", "Açıq təcili/prioritet"),
    "açık kayıt acil veya öncelikli (Kırmızı/Turuncu ya da risk puanı 7 ve üzeri). Yetkili personel tarafından insan incelemesi gerekir.": (
        "open records are urgent or priority (Red/Orange, or a risk score of 7 or higher). They need review by authorised staff.",
        "offene Einträge sind dringend oder vorrangig (Rot/Orange oder Risikowert ab 7). Eine Prüfung durch befugtes Personal ist nötig.",
        "dossiers ouverts sont urgents ou prioritaires (Rouge/Orange, ou score de risque de 7 ou plus). Un examen par le personnel autorisé est nécessaire.",
        "registros abiertos son urgentes o prioritarios (Rojo/Naranja o puntuación de riesgo de 7 o más). Deben ser revisados por personal autorizado.",
        "سجلات مفتوحة عاجلة أو ذات أولوية (أحمر/برتقالي أو درجة خطورة 7 فأكثر). يلزم أن يراجعها موظفون مخوّلون.",
        "açıq qeyd təcili və ya prioritetdir (Qırmızı/Narıncı və ya risk balı 7 və yuxarı). Səlahiyyətli şəxs tərəfindən yoxlanmalıdır."),
    "acil veya öncelikli bildirim henüz incelenmedi.": (
        "urgent or priority reports have not been reviewed yet.", "dringende oder vorrangige Meldungen wurden noch nicht geprüft.",
        "signalements urgents ou prioritaires n'ont pas encore été examinés.", "avisos urgentes o prioritarios aún no se han revisado.",
        "بلاغات عاجلة أو ذات أولوية لم تُراجع بعد.", "təcili və ya prioritet bildiriş hələ yoxlanmayıb."),
    "İncelemeye git": ("Go to review", "Zur Prüfung", "Aller à l'examen", "Ir a la revisión", "الانتقال إلى المراجعة", "Yoxlamaya keç"),
    "Uzun süredir işlem yapılmadı; yeni bildirimler artık burada gösterilmiyor. Sayfayı yenileyip yeniden giriş yapın.": (
        "There has been no activity for a while; new reports are no longer shown here. Reload the page and sign in again.",
        "Längere Zeit keine Aktivität; neue Meldungen werden hier nicht mehr angezeigt. Laden Sie die Seite neu und melden Sie sich erneut an.",
        "Aucune activité depuis un moment ; les nouveaux signalements ne s'affichent plus ici. Rechargez la page et reconnectez-vous.",
        "No ha habido actividad durante un tiempo; los avisos nuevos ya no se muestran aquí. Recargue la página e inicie sesión de nuevo.",
        "لا يوجد نشاط منذ مدة؛ ولم تعد البلاغات الجديدة تظهر هنا. أعد تحميل الصفحة وسجّل الدخول من جديد.",
        "Uzun müddətdir fəaliyyət yoxdur; yeni bildirişlər artıq burada göstərilmir. Səhifəni yeniləyib yenidən daxil olun."),
    "Metin Türkçe görünmüyor; sözlük yalnızca Türkçedir, insan incelemesi gerekir": (
        "The text does not appear to be Turkish; the dictionary is Turkish only, so a person must review it",
        "Der Text scheint nicht türkisch zu sein; das Wörterbuch ist nur türkisch, daher muss ein Mensch prüfen",
        "Le texte ne semble pas être en turc ; le dictionnaire est uniquement en turc, un examen humain est nécessaire",
        "El texto no parece estar en turco; el diccionario es solo turco, por lo que debe revisarlo una persona",
        "لا يبدو النص باللغة التركية؛ القاموس بالتركية فقط، لذا يلزم أن يراجعه شخص",
        "Mətn türkcə görünmür; lüğət yalnız türkcədir, insan yoxlaması lazımdır"),
    "Yapay zekâ analizi açıksa yalnızca maskelenmiş metin (sonradan eklenen bilgi dahil) ve dört form cevabı yurt dışındaki yapay zekâ servisinde (Groq) işlenir.": (
        "If AI analysis is on, only the masked text (including information added later) and four form answers are processed by the AI service abroad (Groq).",
        "Ist die KI-Analyse aktiv, werden nur der maskierte Text (auch spätere Ergänzungen) und die vier Formularantworten beim KI-Dienst im Ausland (Groq) verarbeitet.",
        "Si l'analyse IA est active, seuls le texte masqué (y compris les compléments ajoutés ensuite) et les quatre réponses du formulaire sont traités par le service d'IA à l'étranger (Groq).",
        "Si el análisis con IA está activo, solo el texto enmascarado (incluida la información añadida después) y las cuatro respuestas del formulario se procesan en el servicio de IA en el extranjero (Groq).",
        "إذا كان تحليل الذكاء الاصطناعي مفعّلًا فلا يُعالَج في خدمة الذكاء الاصطناعي خارج البلاد (Groq) إلا النص المقنّع (بما فيه المعلومات المضافة لاحقًا) وإجابات النموذج الأربع.",
        "Süni intellekt təhlili açıqdırsa, yalnız maskalanmış mətn (sonradan əlavə olunan məlumat daxil) və dörd forma cavabı xaricdəki süni intellekt xidmətində (Groq) işlənir."),
    "Kayıtların şifreli bir yedeği, proje ekibinin GitHub'daki özel deposunda saklanır; GitHub sunucuları yurt dışındadır.": (
        "An encrypted backup of the records is kept in the project team's private GitHub repository; GitHub's servers are abroad.",
        "Eine verschlüsselte Sicherung der Einträge liegt im privaten GitHub-Repository des Projektteams; die GitHub-Server stehen im Ausland.",
        "Une sauvegarde chiffrée des dossiers est conservée dans le dépôt GitHub privé de l'équipe du projet ; les serveurs de GitHub sont à l'étranger.",
        "Una copia cifrada de los registros se guarda en el repositorio privado de GitHub del equipo del proyecto; los servidores de GitHub están en el extranjero.",
        "تُحفظ نسخة احتياطية مشفّرة من السجلات في مستودع GitHub الخاص بفريق المشروع؛ وخوادم GitHub خارج البلاد.",
        "Qeydlərin şifrəli ehtiyat nüsxəsi layihə komandasının GitHub-dakı özəl deposunda saxlanılır; GitHub serverləri xaricdədir."),
}
