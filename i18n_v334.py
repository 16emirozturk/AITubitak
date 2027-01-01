"""v3.34: yapay zekânın varsayılan kapalı olması ve zararsız bağlam metinlerinin çevirileri (İngilizce + DE/FR/ES/AR/AZ).
i18n.py dosyanın sonunda yükler. Her satır: Türkçe metin -> (English, Deutsch, Français, Español, العربية, Azərbaycan dili)
"""

DILLER = ("English", "Deutsch", "Français", "Español", "العربية", "Azərbaycan dili")

METINLER = {
    "Zararsız görünen bağlam": (
        "Context that appears harmless", "Harmlos wirkender Zusammenhang", "Contexte apparemment sans danger",
        "Contexto aparentemente inofensivo", "سياق يبدو غير ضار", "Zərərsiz görünən kontekst"),
    "Yapay zekâyı aç": ("Turn on AI", "KI einschalten", "Activer l'IA", "Activar la IA", "تشغيل الذكاء الاصطناعي", "Süni intellekti aç"),
    "Yapay zekâ açıldı.": ("AI turned on.", "KI eingeschaltet.", "IA activée.", "IA activada.", "تم تشغيل الذكاء الاصطناعي.", "Süni intellekt açıldı."),
    "KAPALI": ("OFF", "AUS", "DÉSACTIVÉE", "APAGADA", "متوقف", "BAĞLI"),
    "Yapay zekâ varsayılan olarak kapalıdır. Açarsanız bildirim metni dışarıdaki bir servise gider; kişi adları gizlenir ama bazıları kaçabilir.": (
        "AI is off by default. If you turn it on, the report text goes to an outside service; people's names are hidden, but some may slip through.",
        "Die KI ist standardmäßig ausgeschaltet. Wenn Sie sie einschalten, geht der Meldungstext an einen externen Dienst; Personennamen werden verborgen, einzelne können aber übersehen werden.",
        "L'IA est désactivée par défaut. Si vous l'activez, le texte du signalement est envoyé à un service externe ; les noms de personnes sont masqués, mais certains peuvent échapper au masquage.",
        "La IA está apagada de forma predeterminada. Si la activa, el texto del aviso se envía a un servicio externo; los nombres de personas se ocultan, pero alguno puede escaparse.",
        "الذكاء الاصطناعي متوقف افتراضيًا. إذا شغّلته يُرسل نص البلاغ إلى خدمة خارجية؛ تُخفى أسماء الأشخاص لكن قد يفلت بعضها.",
        "Süni intellekt ilkin olaraq bağlıdır. Açsanız, bildiriş mətni kənar xidmətə göndərilir; şəxs adları gizlədilir, amma bəziləri gözdən qaça bilər."),
    "Yapay zekâ kapalı; Kurucu açana kadar yalnızca yerel kurallar çalışır.": (
        "AI is off; only local rules run until the Founder turns it on.",
        "Die KI ist aus; bis der Gründer sie einschaltet, laufen nur lokale Regeln.",
        "L'IA est désactivée ; seules les règles locales fonctionnent tant que le Fondateur ne l'active pas.",
        "La IA está apagada; solo funcionan las reglas locales hasta que el Fundador la active.",
        "الذكاء الاصطناعي متوقف؛ تعمل القواعد المحلية فقط حتى يشغّله المؤسس.",
        "Süni intellekt bağlıdır; Təsisçi açana qədər yalnız yerli qaydalar işləyir."),
    "Kapalı; Kurucu açana kadar yalnızca yerel kurallar çalışır, dışarıya metin gitmez.": (
        "Off; only local rules run until the Founder turns it on, and no text leaves the site.",
        "Aus; bis der Gründer sie einschaltet, laufen nur lokale Regeln und kein Text verlässt die Seite.",
        "Désactivée ; seules les règles locales fonctionnent tant que le Fondateur ne l'active pas, et aucun texte ne sort du site.",
        "Apagada; solo funcionan las reglas locales hasta que el Fundador la active y ningún texto sale del sitio.",
        "متوقف؛ تعمل القواعد المحلية فقط حتى يشغّله المؤسس ولا يخرج أي نص من الموقع.",
        "Bağlıdır; Təsisçi açana qədər yalnız yerli qaydalar işləyir, kənara mətn getmir."),
    "2. Yerel kural motoru risk puanı, özet ve spam değerlendirmesi üretir. Harici yapay zekâ açıksa maskelenmiş metin ayrıca analiz için gönderilir (aşağıya bakın).": (
        "2. The local rule engine produces a risk score, summary and spam assessment. If the external AI is switched on, the masked text is also sent for analysis (see below).",
        "2. Die lokale Regel-Engine erzeugt Risikowert, Zusammenfassung und Spam-Bewertung. Ist die externe KI eingeschaltet, wird der maskierte Text zusätzlich zur Analyse gesendet (siehe unten).",
        "2. Le moteur de règles local produit un score de risque, un résumé et une évaluation du spam. Si l'IA externe est activée, le texte masqué est aussi envoyé pour analyse (voir ci-dessous).",
        "2. El motor de reglas local genera una puntuación de riesgo, un resumen y una evaluación de spam. Si la IA externa está activada, el texto enmascarado también se envía para su análisis (véase abajo).",
        "2. ينتج محرك القواعد المحلي درجة الخطورة والملخص وتقييم الرسائل المزعجة. وإذا كان الذكاء الاصطناعي الخارجي مشغّلًا يُرسل النص المُخفى أيضًا للتحليل (انظر أدناه).",
        "2. Yerli qayda mühərriki risk balı, xülasə və spam qiymətləndirməsi yaradır. Xarici süni intellekt açıqdırsa, maskalanmış mətn əlavə olaraq təhlil üçün göndərilir (aşağıya baxın)."),
    "Harici yapay zekâ (Groq; isteğe bağlı olarak Google Gemini) varsayılan olarak kapalıdır. Yalnızca okul yönetimi gizli ayarlara bir API anahtarı ekler ve Kurucu panelden açarsa çalışır. Kapalıyken hiçbir veri dışarı gönderilmez.": (
        "External AI (Groq; optionally Google Gemini) is off by default. It runs only if the school adds an API key to the secrets and the Founder switches it on. While it is off, no data leaves the application.",
        "Die externe KI (Groq; optional Google Gemini) ist standardmäßig ausgeschaltet. Sie läuft nur, wenn die Schulleitung einen API-Schlüssel in den geheimen Einstellungen hinterlegt und der Gründer sie einschaltet. Solange sie aus ist, verlassen keine Daten die Anwendung.",
        "L'IA externe (Groq ; Google Gemini en option) est désactivée par défaut. Elle ne fonctionne que si l'école ajoute une clé API aux paramètres secrets et si le Fondateur l'active. Tant qu'elle est désactivée, aucune donnée ne sort de l'application.",
        "La IA externa (Groq; opcionalmente Google Gemini) está apagada de forma predeterminada. Solo funciona si el centro añade una clave API a los ajustes secretos y el Fundador la activa. Mientras está apagada, ningún dato sale de la aplicación.",
        "الذكاء الاصطناعي الخارجي (Groq، واختياريًا Google Gemini) متوقف افتراضيًا. ولا يعمل إلا إذا أضافت إدارة المدرسة مفتاح API إلى الإعدادات السرية وشغّله المؤسس. وأثناء توقفه لا تخرج أي بيانات من التطبيق.",
        "Xarici süni intellekt (Groq; istəyə görə Google Gemini) ilkin olaraq bağlıdır. Yalnız məktəb rəhbərliyi gizli ayarlara API açarı əlavə etdikdə və Təsisçi onu açdıqda işləyir. Bağlı olanda heç bir məlumat kənara göndərilmir."),
}
