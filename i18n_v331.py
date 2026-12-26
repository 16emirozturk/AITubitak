"""v3.31: yönlendirme basamağında yetkili kararının çevirileri (İngilizce + DE/FR/ES/AR/AZ). i18n.py dosyanın sonunda yükler.

Her satır: Türkçe metin -> (English, Deutsch, Français, Español, العربية, Azərbaycan dili)
"""

DILLER = ("English", "Deutsch", "Français", "Español", "العربية", "Azərbaycan dili")

METINLER = {
    "Yetkili kararı": ("Staff decision", "Entscheidung des Personals", "Décision du personnel autorisé", "Decisión del personal autorizado",
                       "قرار الموظف المخوّل", "Səlahiyyətli şəxsin qərarı"),
    "Henüz karar verilmedi": ("No decision yet", "Noch keine Entscheidung", "Aucune décision pour l’instant", "Aún no hay decisión",
                              "لم يُتخذ قرار بعد", "Hələ qərar verilməyib"),
    "Son kararı aşağıdaki “İnceleme ve yönlendirme” bölümünden yetkili kişi verir.": (
        "Authorised staff make the final decision in the “Review and assignment” section below.",
        "Die endgültige Entscheidung trifft das befugte Personal unten im Bereich „Prüfung und Weiterleitung“.",
        "La décision finale est prise par le personnel autorisé dans la section « Examen et orientation » ci-dessous.",
        "El personal autorizado toma la decisión final en la sección «Revisión y derivación», más abajo.",
        "يتخذ الموظف المخوّل القرار النهائي في قسم «المراجعة والإحالة» أدناه.",
        "Son qərarı aşağıdakı “Yoxlama və yönləndirmə” bölməsində səlahiyyətli şəxs verir."),
    "Öneriyle aynı.": ("Same as the suggestion.", "Entspricht dem Vorschlag.", "Identique à la suggestion.", "Igual que la sugerencia.",
                       "مطابق للاقتراح.", "Təkliflə eynidir."),
    "Öneriden farklı.": ("Different from the suggestion.", "Weicht vom Vorschlag ab.", "Différente de la suggestion.",
                         "Distinta de la sugerencia.", "مختلف عن الاقتراح.", "Təklifdən fərqlidir."),
    "Karar anındaki öneri:": ("Suggestion at the time of the decision:", "Vorschlag zum Zeitpunkt der Entscheidung:",
                              "Suggestion au moment de la décision :", "Sugerencia en el momento de la decisión:",
                              "الاقتراح وقت اتخاذ القرار:", "Qərar anındakı təklif:"),
    "Karar veren:": ("Decided by:", "Entschieden von:", "Décidé par :", "Decidido por:", "متخذ القرار:", "Qərarı verən:"),
    "Gerekçe:": ("Reason:", "Begründung:", "Motif :", "Motivo:", "السبب:", "Əsaslandırma:"),
    "Öneri:": ("Suggestion:", "Vorschlag:", "Suggestion :", "Sugerencia:", "الاقتراح:", "Təklif:"),
    "Yönlendirme basamağı (yetkili kararı)": (
        "Referral step (staff decision)", "Weiterleitungsstufe (Entscheidung des Personals)", "Étape d’orientation (décision du personnel)",
        "Paso de derivación (decisión del personal)", "خطوة الإحالة (قرار الموظف المخوّل)", "Yönləndirmə pilləsi (səlahiyyətlinin qərarı)"),
    "Kararı veren yetkili kişi (isteğe bağlı)": (
        "Staff member making the decision (optional)", "Entscheidende befugte Person (optional)", "Personne autorisée qui décide (facultatif)",
        "Persona autorizada que decide (opcional)", "الموظف المخوّل متخذ القرار (اختياري)", "Qərarı verən səlahiyyətli şəxs (istəyə bağlı)"),
    "Boş bırakılırsa hesap adınız yazılır": (
        "If left blank, your account name is used", "Wenn leer, wird Ihr Kontoname eingetragen", "Si vide, le nom de votre compte est utilisé",
        "Si se deja vacío, se usa el nombre de su cuenta", "إذا تُرك فارغًا يُكتب اسم حسابك", "Boş qalsa, hesab adınız yazılır"),
    "Karar gerekçesi (öneriden farklıysa zorunlu)": (
        "Reason for the decision (required if it differs from the suggestion)", "Begründung (Pflicht, wenn sie vom Vorschlag abweicht)",
        "Motif de la décision (obligatoire si elle diffère de la suggestion)", "Motivo de la decisión (obligatorio si difiere de la sugerencia)",
        "سبب القرار (إلزامي إذا اختلف عن الاقتراح)", "Qərarın əsaslandırması (təklifdən fərqlidirsə məcburidir)"),
    "Öneri yalnız yol gösterir; son karar sizindir. Karar yalnız kayda geçer: aileye, polise veya başka birine otomatik haber gitmez.": (
        "The suggestion is only a guide; the final decision is yours. The decision is only recorded: no one, including the family or police, is notified automatically.",
        "Der Vorschlag ist nur eine Orientierung; die endgültige Entscheidung treffen Sie. Sie wird nur gespeichert: Weder Familie noch Polizei noch andere werden automatisch benachrichtigt.",
        "La suggestion n’est qu’un repère ; la décision finale vous revient. Elle est seulement enregistrée : ni la famille, ni la police, ni personne d’autre n’est prévenu automatiquement.",
        "La sugerencia es solo una guía; la decisión final es suya. Solo queda registrada: no se avisa automáticamente a la familia, a la policía ni a nadie más.",
        "الاقتراح للإرشاد فقط والقرار النهائي لك. يُسجَّل القرار فقط: لا يُرسل إشعار تلقائي إلى الأسرة أو الشرطة أو أي جهة أخرى.",
        "Təklif yalnız yol göstərir; son qərar sizindir. Qərar yalnız qeydə alınır: ailəyə, polisə və ya başqasına avtomatik xəbər getmir."),
    "Kararınız öneriden farklı. Lütfen karar gerekçesini yazın.": (
        "Your decision differs from the suggestion. Please enter the reason for the decision.",
        "Ihre Entscheidung weicht vom Vorschlag ab. Bitte geben Sie die Begründung ein.",
        "Votre décision diffère de la suggestion. Veuillez en indiquer le motif.",
        "Su decisión difiere de la sugerencia. Escriba el motivo de la decisión.",
        "قرارك مختلف عن الاقتراح. يرجى كتابة سبب القرار.",
        "Qərarınız təklifdən fərqlidir. Zəhmət olmasa qərarın əsaslandırmasını yazın."),
    "Karar veren kişi veya gerekçe yazdınız ama yönlendirme basamağı seçmediniz.": (
        "You entered a decision-maker or a reason but did not choose a referral step.",
        "Sie haben eine entscheidende Person oder eine Begründung eingetragen, aber keine Weiterleitungsstufe gewählt.",
        "Vous avez indiqué un décideur ou un motif, mais pas choisi d’étape d’orientation.",
        "Ha escrito quién decide o un motivo, pero no ha elegido un paso de derivación.",
        "كتبت متخذ القرار أو السبب لكنك لم تختر خطوة الإحالة.",
        "Qərarı verən şəxsi və ya əsaslandırmanı yazdınız, amma yönləndirmə pilləsini seçmədiniz."),
    "Geçersiz yönlendirme basamağı.": ("Invalid referral step.", "Ungültige Weiterleitungsstufe.", "Étape d’orientation non valide.",
                                       "Paso de derivación no válido.", "خطوة إحالة غير صالحة.", "Yanlış yönləndirmə pilləsi."),
    "Karar veren kişi veya gerekçe çok uzun.": (
        "The decision-maker or the reason is too long.", "Die entscheidende Person oder die Begründung ist zu lang.",
        "Le nom du décideur ou le motif est trop long.", "El nombre de quien decide o el motivo es demasiado largo.",
        "اسم متخذ القرار أو السبب طويل جدًا.", "Qərarı verən şəxs və ya əsaslandırma çox uzundur."),
    "Formdaki değişiklikler henüz kaydedilmedi.": (
        "The changes in the form have not been saved yet.", "Die Änderungen im Formular wurden noch nicht gespeichert.",
        "Les modifications du formulaire ne sont pas encore enregistrées.", "Los cambios del formulario aún no se han guardado.",
        "لم تُحفظ تغييرات النموذج بعد.", "Formadakı dəyişikliklər hələ yadda saxlanılmayıb."),
    "Yönlendirme kararı (yetkili)": ("Referral decision (staff)", "Weiterleitungsentscheidung (Personal)", "Décision d’orientation (personnel)",
                                     "Decisión de derivación (personal)", "قرار الإحالة (الموظف المخوّل)", "Yönləndirmə qərarı (səlahiyyətli)"),
}
