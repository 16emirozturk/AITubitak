"""v3.33: risk önceliklendirmesi düzeltmesinin çevirileri (İngilizce + DE/FR/ES/AR/AZ). i18n.py dosyanın sonunda yükler.

Her satır: Türkçe metin -> (English, Deutsch, Français, Español, العربية, Azərbaycan dili)
"""

DILLER = ("English", "Deutsch", "Français", "Español", "العربية", "Azərbaycan dili")

METINLER = {
    "Risk puanı 7 veya üzerinde olduğu için öncelik en az Turuncu yapıldı.": (
        "The priority was set to at least Orange because the risk score is 7 or higher.",
        "Die Priorität wurde auf mindestens Orange gesetzt, weil der Risikowert 7 oder höher ist.",
        "La priorité a été fixée au moins à Orange, car le score de risque est de 7 ou plus.",
        "La prioridad se fijó como mínimo en Naranja porque la puntuación de riesgo es 7 o más.",
        "رُفعت الأولوية إلى البرتقالي على الأقل لأن درجة الخطورة 7 أو أكثر.",
        "Risk balı 7 və ya daha yüksək olduğu üçün prioritet ən azı Narıncı edildi."),
    "Zararsız görünen bağlam": (
        "Context that appears harmless", "Harmlos wirkender Zusammenhang", "Contexte apparemment sans danger",
        "Contexto aparentemente inofensivo", "سياق يبدو غير ضار", "Zərərsiz görünən kontekst"),
    "Öncelik rengini sitenin kuralları belirler. Yapay zekâ puanı ve karantinayı değiştirir; son puan 7 veya üzerindeyse renk en az Turuncu olur. Hafif zorbalık metinlerinde formda \"sık sık\" ve \"devam ediyor\" seçilmiş sayılır.": (
        "The site's rules set the priority colour. The AI changes the score and quarantine; if the final score is 7 or higher, the colour is at least Orange. For mild bullying texts, \"often\" and \"still going on\" are treated as selected on the form.",
        "Die Prioritätsfarbe bestimmen die Regeln der Seite. Die KI ändert Punktzahl und Quarantäne; ist die endgültige Punktzahl 7 oder höher, ist die Farbe mindestens Orange. Bei leichtem Mobbing gelten im Formular \"häufig\" und \"dauert an\" als ausgewählt.",
        "La couleur de priorité est fixée par les règles du site. L'IA modifie le score et la quarantaine ; si le score final est de 7 ou plus, la couleur est au moins Orange. Pour le harcèlement léger, « souvent » et « toujours en cours » sont considérés comme cochés.",
        "El color de prioridad lo fijan las reglas del sitio. La IA cambia la puntuación y la cuarentena; si la puntuación final es 7 o más, el color es como mínimo Naranja. En los textos de acoso leve se consideran marcados \"a menudo\" y \"sigue ocurriendo\".",
        "تحدد قواعد الموقع لون الأولوية. ويغيّر الذكاء الاصطناعي الدرجة والحجر؛ وإذا كانت الدرجة النهائية 7 أو أكثر يكون اللون برتقاليًا على الأقل. في نصوص التنمر الخفيف يُعتبر أن \"غالبًا\" و\"ما زال مستمرًا\" محددان في النموذج.",
        "Prioritet rəngini saytın qaydaları müəyyən edir. Süni intellekt balı və karantini dəyişir; son bal 7 və ya daha yüksəkdirsə, rəng ən azı Narıncı olur. Yüngül zorakılıq mətnlərində formada \"tez-tez\" və \"davam edir\" seçilmiş sayılır."),
}
