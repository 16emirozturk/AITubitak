"""v3.30: acil bildirimde e-posta uyarısının çevirileri (İngilizce + DE/FR/ES/AR/AZ). i18n.py dosyanın sonunda yükler.

Her satır: Türkçe metin -> (English, Deutsch, Français, Español, العربية, Azərbaycan dili)
"""

DILLER = ("English", "Deutsch", "Français", "Español", "العربية", "Azərbaycan dili")

METINLER = {
    "Acil bildirimde e-posta uyarısı": (
        "Email alert for urgent reports", "E-Mail-Warnung bei dringenden Meldungen", "Alerte e-mail pour les signalements urgents",
        "Alerta por correo para avisos urgentes", "تنبيه بالبريد الإلكتروني عند البلاغات العاجلة", "Təcili bildirişdə e-poçt xəbərdarlığı"),
    "E-posta uyarısı kapalı: Secrets içindeki [eposta] bölümünde şu satır eksik veya hatalı:": (
        "Email alerts are off: this line in the [eposta] section of Secrets is missing or incorrect:",
        "E-Mail-Warnungen sind aus: Diese Zeile im Abschnitt [eposta] der Secrets fehlt oder ist falsch:",
        "Les alertes e-mail sont désactivées : cette ligne de la section [eposta] des Secrets est absente ou incorrecte :",
        "Las alertas por correo están desactivadas: falta o es incorrecta esta línea de la sección [eposta] de Secrets:",
        "تنبيهات البريد متوقفة: هذا السطر في قسم [eposta] ضمن Secrets ناقص أو غير صحيح:",
        "E-poçt xəbərdarlığı bağlıdır: Secrets daxilindəki [eposta] bölməsində bu sətir çatışmır və ya səhvdir:"),
    "Açmak için Streamlit Secrets'a [eposta] bölümü eklenir. Bildirimler e-posta olmadan da kaydedilir.": (
        "To turn it on, add an [eposta] section to Streamlit Secrets. Reports are saved even without email.",
        "Zum Einschalten einen Abschnitt [eposta] in den Streamlit Secrets ergänzen. Meldungen werden auch ohne E-Mail gespeichert.",
        "Pour l'activer, ajoutez une section [eposta] dans Streamlit Secrets. Les signalements sont enregistrés même sans e-mail.",
        "Para activarla, añada una sección [eposta] en Streamlit Secrets. Los avisos se guardan aunque no haya correo.",
        "للتفعيل أضف قسم [eposta] إلى Streamlit Secrets. تُحفظ البلاغات حتى من دون بريد إلكتروني.",
        "Açmaq üçün Streamlit Secrets-ə [eposta] bölməsi əlavə olunur. Bildirişlər e-poçt olmadan da saxlanılır."),
    "alıcı sayısı:": ("recipients:", "Empfänger:", "destinataires :", "destinatarios:", "عدد المستلمين:", "alıcı sayı:"),
    "Acil bildirim gelince yalnızca \"siteye girip bakın\" uyarısı gider; bildirimin içeriği yazılmaz. Aynı bildirim için bir kez gider; yeni acil bildirimlerin uyarıları en az 3 dakika arayla gönderilir.": (
        "When an urgent report arrives, only a \"please check the site\" alert is sent; the report's content is not included. Each report triggers one alert; alerts for new urgent reports are at least 3 minutes apart.",
        "Bei einer dringenden Meldung geht nur der Hinweis \"bitte auf der Seite nachsehen\" hinaus; der Inhalt der Meldung steht nicht darin. Pro Meldung geht eine Warnung hinaus; Warnungen für neue dringende Meldungen liegen mindestens 3 Minuten auseinander.",
        "Quand un signalement urgent arrive, seule l'alerte « consultez le site » est envoyée ; le contenu du signalement n'y figure pas. Une seule alerte par signalement ; les alertes pour de nouveaux signalements urgents sont espacées d'au moins 3 minutes.",
        "Cuando llega un aviso urgente solo se envía la alerta \"entre en el sitio\"; no se incluye el contenido del aviso. Cada aviso genera una sola alerta; las alertas de nuevos avisos urgentes se envían con al menos 3 minutos de diferencia.",
        "عند وصول بلاغ عاجل يُرسل تنبيه \"ادخل إلى الموقع\" فقط، دون محتوى البلاغ. يُرسل تنبيه واحد لكل بلاغ، ويفصل بين تنبيهات البلاغات العاجلة الجديدة 3 دقائق على الأقل.",
        "Təcili bildiriş gələndə yalnız \"sayta daxil olub baxın\" xəbərdarlığı gedir; bildirişin məzmunu yazılmır. Eyni bildiriş üçün bir dəfə gedir; yeni təcili bildirişlərin xəbərdarlıqları ən azı 3 dəqiqə fasilə ilə göndərilir."),
    "Karantinaya düşen ama acil destek veya devam ediyor işaretli bildirimler için başlığında \"Spam şüphesi\" yazan toplu bir e-posta gider; saatte en çok bir kez.": (
        "For quarantined reports marked as urgent or ongoing, one combined email with \"Spam şüphesi\" (suspected spam) in the subject is sent, at most once an hour.",
        "Für Meldungen in Quarantäne, die als dringend oder andauernd markiert sind, geht höchstens einmal pro Stunde eine Sammel-E-Mail mit \"Spam şüphesi\" (Spamverdacht) im Betreff hinaus.",
        "Pour les signalements en quarantaine marqués comme urgents ou en cours, un e-mail groupé dont l'objet indique « Spam şüphesi » (spam présumé) est envoyé, au plus une fois par heure.",
        "Para los avisos en cuarentena marcados como urgentes o en curso se envía un correo conjunto con \"Spam şüphesi\" (posible spam) en el asunto, como máximo una vez por hora.",
        "للبلاغات الموجودة في الحجر والمشار إليها كعاجلة أو مستمرة تُرسل رسالة مجمّعة عنوانها \"Spam şüphesi\" (اشتباه رسائل مزعجة)، مرة واحدة على الأكثر كل ساعة.",
        "Karantinə düşən, amma təcili dəstək və ya davam edir kimi işarələnmiş bildirişlər üçün başlığında \"Spam şüphesi\" (spam şübhəsi) yazılan toplu e-poçt gedir; saatda ən çox bir dəfə."),
    "Deneme e-postası gönder": ("Send a test email", "Test-E-Mail senden", "Envoyer un e-mail de test", "Enviar un correo de prueba",
                                "إرسال رسالة تجريبية", "Sınaq e-poçtu göndər"),
    "Gönderiliyor…": ("Sending…", "Wird gesendet…", "Envoi en cours…", "Enviando…", "جارٍ الإرسال…", "Göndərilir…"),
    "Son gönderilen e-posta:": ("Last email sent:", "Zuletzt gesendete E-Mail:", "Dernier e-mail envoyé :", "Último correo enviado:",
                                "آخر رسالة أُرسلت:", "Son göndərilən e-poçt:"),
    "Site son açıldığından beri e-posta gönderilmedi.": (
        "No email has been sent since the site last started.", "Seit dem letzten Start der Seite wurde keine E-Mail gesendet.",
        "Aucun e-mail n'a été envoyé depuis le dernier démarrage du site.", "No se ha enviado ningún correo desde el último arranque del sitio.",
        "لم تُرسل أي رسالة منذ آخر تشغيل للموقع.", "Sayt son dəfə açılandan bəri e-poçt göndərilməyib."),
    "Sırada bekleyen bir uyarı var; birkaç dakika içinde gönderilecek.": (
        "An alert is waiting and will be sent within a few minutes.", "Eine Warnung wartet und wird in wenigen Minuten gesendet.",
        "Une alerte est en attente et sera envoyée dans quelques minutes.", "Hay una alerta en espera; se enviará en unos minutos.",
        "هناك تنبيه في الانتظار وسيُرسل خلال بضع دقائق.", "Növbədə gözləyən xəbərdarlıq var; bir neçə dəqiqəyə göndəriləcək."),
    "Son gönderim başarısız:": ("The last email failed:", "Letzter Versand fehlgeschlagen:", "Échec du dernier envoi :", "El último envío falló:",
                                "فشل آخر إرسال:", "Son göndərmə uğursuz oldu:"),
    "Deneme e-postası gönderildi. Gelen kutusuna ve spam klasörüne bakın.": (
        "The test email was sent. Check the inbox and the spam folder.", "Die Test-E-Mail wurde gesendet. Prüfen Sie Posteingang und Spam-Ordner.",
        "L'e-mail de test a été envoyé. Vérifiez la boîte de réception et les spams.", "Se envió el correo de prueba. Revise la bandeja de entrada y el spam.",
        "أُرسلت الرسالة التجريبية. تحقق من البريد الوارد ومجلد الرسائل غير المرغوبة.", "Sınaq e-poçtu göndərildi. Gələnlər və spam qovluğuna baxın."),
    "E-posta hesabı veya uygulama şifresi kabul edilmedi. Secrets içindeki kullanici ve uygulama_sifresi satırlarını kontrol edin.": (
        "The email account or app password was not accepted. Check the kullanici and uygulama_sifresi lines in Secrets.",
        "E-Mail-Konto oder App-Passwort wurde nicht akzeptiert. Prüfen Sie die Zeilen kullanici und uygulama_sifresi in den Secrets.",
        "Le compte e-mail ou le mot de passe d'application a été refusé. Vérifiez les lignes kullanici et uygulama_sifresi dans Secrets.",
        "No se aceptó la cuenta de correo o la contraseña de aplicación. Revise las líneas kullanici y uygulama_sifresi en Secrets.",
        "لم يُقبل حساب البريد أو كلمة مرور التطبيق. تحقق من سطري kullanici وuygulama_sifresi في Secrets.",
        "E-poçt hesabı və ya tətbiq şifrəsi qəbul edilmədi. Secrets daxilindəki kullanici və uygulama_sifresi sətirlərini yoxlayın."),
    "Alıcı adreslerinden en az biri kabul edilmedi. Secrets içindeki alicilar satırını kontrol edin.": (
        "At least one recipient address was not accepted. Check the alicilar line in Secrets.",
        "Mindestens eine Empfängeradresse wurde nicht akzeptiert. Prüfen Sie die Zeile alicilar in den Secrets.",
        "Au moins une adresse de destinataire a été refusée. Vérifiez la ligne alicilar dans Secrets.",
        "No se aceptó al menos una dirección de destino. Revise la línea alicilar en Secrets.",
        "لم يُقبل عنوان مستلم واحد على الأقل. تحقق من سطر alicilar في Secrets.",
        "Ən azı bir alıcı ünvanı qəbul edilmədi. Secrets daxilindəki alicilar sətrini yoxlayın."),
    "E-posta sunucusuna bağlanılamadı.": (
        "Could not connect to the email server.", "Keine Verbindung zum E-Mail-Server.", "Connexion au serveur de messagerie impossible.",
        "No se pudo conectar con el servidor de correo.", "تعذّر الاتصال بخادم البريد.", "E-poçt serverinə qoşulmaq olmadı."),
    "E-posta gönderilemedi.": ("The email could not be sent.", "Die E-Mail konnte nicht gesendet werden.", "L'e-mail n'a pas pu être envoyé.",
                               "No se pudo enviar el correo.", "تعذّر إرسال الرسالة.", "E-poçt göndərilə bilmədi."),
    "E-posta ayarı eksik veya hatalı.": (
        "The email setting is missing or incorrect.", "Die E-Mail-Einstellung fehlt oder ist falsch.", "Le réglage e-mail est absent ou incorrect.",
        "El ajuste de correo falta o es incorrecto.", "إعداد البريد ناقص أو غير صحيح.", "E-poçt ayarı çatışmır və ya səhvdir."),
    "Yeni deneme için yarım dakika bekleyin.": (
        "Wait half a minute before trying again.", "Warten Sie eine halbe Minute bis zum nächsten Versuch.", "Attendez une demi-minute avant de réessayer.",
        "Espere medio minuto antes de volver a probar.", "انتظر نصف دقيقة قبل المحاولة من جديد.", "Yeni sınaq üçün yarım dəqiqə gözləyin."),
}
