"""Call engine shared by the web call screen and real phone calls.

Each call is a small state machine. Medical content (doses, taper stages, meal
verdicts, safety scripts) always comes from templates and the rule engine.
Claude is used for three bounded jobs: understanding free speech into structured
fields, a one-sentence warm acknowledgement, and short small talk at the end of
a call. Every model sentence passes an output filter before it is spoken.
"""
from __future__ import annotations

import logging
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from . import boards, companion, config, db, llm, memory, rules, safety, speech
from .rules import normalize

log = logging.getLogger("rafik.conversation")

TZ = ZoneInfo(config.TIMEZONE)

# --------------------------------------------------------------------------
# Spoken templates
# --------------------------------------------------------------------------
T = {
    "en": {
        "hello": ["Hello {name}, it's RAFIK.", "Hi {name}, RAFIK here.", "{greet}, {name}! It's RAFIK.", "{greet} {name}, it's RAFIK calling."],
        "hello_f": ["Hello {name}, it's Rafika.", "Hi {name}, Rafika here.", "{greet}, {name}! It's Rafika.", "{greet} {name}, it's Rafika calling."],
        "pill_intro": "It's {time}, time for your {med}: {dose} {unit}{route}, as {prescriber} prescribed.",
        "pill_intro_unconfirmed": "It's {time}, time for your {med}: {dose} {unit}{route}, from the plan you entered. Your doctor hasn't confirmed this plan yet.",
        "taper_stage": "Today is day {day} of stage {stage} of {count} of your {med} taper.",
        "taper_new_stage": "Today a new stage starts, so the dose is different from yesterday: it was {prev} {unit}.",
        "taper_none": "Your plan has no prescribed {med} stage for today, so I can't tell you the dose. Please call your doctor before taking it. I've flagged this for your care team.",
        "ask_taken": "Have you taken it?",
        "taken_ok": ["Great, I've noted it.", "Perfect, that's noted.", "Well done, it's noted.", "Lovely, I've noted it as taken."],
        "ask_site": "Which site did you use for the injection?",
        "site_logged": "Thanks, I've noted {site}. Following your rotation, next time use {next}.",
        "site_same": "You used {site} last time too. Your rotation plan says to change sites each time to protect your skin; next time use {next}.",
        "site_unclear": "I didn't catch the site. Your rotation sites are {sites}. Which one did you use?",
        "not_taken": "Okay. Your plan says: {missed}. I've noted it for your care team.",
        "later": ["Okay. I'll call you back in about 15 minutes to check.", "No problem, I'll ring you again in about 15 minutes.", "Alright, take your time. I'll call back in about 15 minutes."],
        "unclear_taken": ["Sorry, I didn't understand. Have you taken your {med}? You can say yes, no, or later.", "Sorry, I didn't understand that one. Did you take your {med}? Yes, no, or later?"],
        "ask_anything": ["Is there anything else you'd like to tell me?", "Anything else on your mind before I let you go?", "Is there anything else you want to talk about?", "What else is on your mind today?"],
        "bye": ["Take care, {name}. I'll call you again later. Goodbye!", "Alright {name}, I'll let you get on with your day. Talk soon!", "It was really nice talking with you, {name}. Speak to you later.", "Look after yourself, {name}. I'll call again soon. Bye for now!"],
        "checkin_intro": ["I'm calling to see how you're doing today. How are you feeling?", "I just wanted to check in on you. How are you today?", "How are you doing today, honestly?", "I was thinking of you. How's your day going so far?"],
        "ask_fatigue": ["How has your energy been today?", "Have you felt tired today?", "How are you getting on with your energy today?"],
        "ask_pain": ["Have you had any pain or stiffness today?", "How have your joints been today?", "Has anything been hurting today?"],
        "ask_mood": ["How has your mood been today?", "How has your day felt so far?", "How are you feeling in yourself today?"],
        "ask_sleep": ["How did you sleep last night?", "Did you get some rest last night?", "How was your sleep?"],
        "ask_day": ["Tell me a little about your day. What have you been up to?", "So what's been happening today?", "What have you been doing with your day?", "Tell me something about your day, anything at all."],
        "ask_glucose": ["Have you measured your blood sugar today? If so, what was the reading, with its unit?", "Did you check your blood sugar today? If you did, tell me the number and the unit.", "One more thing: did you measure your blood sugar today? What did it say, with the unit?"],
        "ask_glucose_unit": "Was that {value} in milligrams per decilitre, grams per litre, or millimoles?",
        "glucose_logged": ["Thanks, I've noted {value} {unit}.", "Got it, {value} {unit}, it's in your log.", "Okay, {value} {unit}, written down."],
        "glucose_low": "That reading is below 70 milligrams per decilitre, which counts as low blood sugar.",
        "glucose_high": "That reading is above the alert level your doctor set, so I've flagged it for your care team.",
        "score_unclear": ["Sorry, could you give me a number from 0 to 10?", "Just a number from 0 to 10 is perfect, whatever feels right.", "Sorry, I missed that. Which number from 0 to 10?"],
        "lunch_intro": ["It's almost lunchtime! What are you planning to eat today?", "Lunch is coming up! What's on the menu today?", "I'm curious, what are you having for lunch today?"],
        "lunch_unknown": "That sounds nice. I couldn't match it to my food list, so if you can, take a photo of your plate in the RAFIK app and I'll check it against your plan.",
        "lunch_photo": ["If you like, take a photo of your plate in the app and I'll look at it more closely.", "You can also send me a photo of your plate in the app, and I'll take a closer look."],
        "according": "According to your plan: ",
        "ack_default": "Thank you for telling me.",
        "chat_default": "Thank you for sharing that with me. I've noted it.",
        "question_for_doctor": ["That's a good question for your doctor. I've added it to the notes for your next visit.", "Good question. I'm not the right one to answer it, so I've saved it for your doctor.", "That's one for your doctor. I've written it down so you don't forget to ask."],
        "route_injection": " by injection",
        "route_oral": "",
    },
    "fr": {
        "taper_new_stage": "Une nouvelle étape commence aujourd'hui, la dose change par rapport à hier: c'était {prev} {unit}.",
        "taper_none": "Votre plan ne prévoit pas d'étape de {med} pour aujourd'hui, je ne peux donc pas vous donner la dose. Appelez votre médecin avant de le prendre. Je l'ai signalé à votre équipe soignante.",
        "ask_taken": "L'avez-vous pris?",
        "taken_ok": ["Parfait, c'est noté.", "Très bien, je l'ai noté.", "Bravo, c'est noté.", "Chouf, j'ai noté que c'est pris."],
        "ask_site": "À quel endroit avez-vous fait l'injection?",
        "site_logged": "Merci, j'ai noté {site}. Selon votre rotation, la prochaine fois: {next}.",
        "site_same": "Vous avez déjà utilisé {site} la dernière fois. Votre plan demande de changer de site à chaque fois pour protéger la peau; la prochaine fois: {next}.",
        "site_unclear": "Je n'ai pas compris l'endroit. Vos sites de rotation sont: {sites}. Lequel avez-vous utilisé?",
        "not_taken": "D'accord. Votre plan dit: {missed}. Je le note pour votre équipe soignante.",
        "later": ["D'accord. Je vous rappelle dans environ 15 minutes.", "Pas de problème, je vous rappelle dans 15 minutes.", "Bon, prenez votre temps. Je vous appelle dans 15 minutes."],
        "unclear_taken": ["Pardon, je n'ai pas compris. Avez-vous pris votre {med}? Vous pouvez dire oui, non, ou plus tard.", "Désolé, je n'ai pas compris. Avez-vous pris votre {med}? Oui, non, ou plus tard?"],
        "ask_anything": ["Y a autre chose que vous voulez me dire?", "Quelque chose d'autre à l'esprit avant de finir?", "Est-ce qu'y a autre chose à dire?"],
        "bye": ["Saha brouk, {name}. Je vous rappelle plus tard. Bonne fin de journée!", "Chouf alik, {name}. Je vous laisse profiter de votre jour. A bientôt!", "Mnt7ab bach n'alik, {name}. Dzayr tchouf fik.", "Khalli fik rou7, {name}. Je reviens plus tard. Bye for now!"],
        "checkin_intro": ["Je vous appelle pour prendre de vos nouvelles. Comment vous sentez-vous aujourd'hui?", "Je pensais à vous. Comment ça va aujourd'hui?", "Comment se passe votre jour?", "Comment ça va aujourd'hui vraiment?"],
        "ask_fatigue": "Comment avez-vous été côté énergie aujourd'hui?",
        "ask_pain": "Avez-vous eu des douleurs ou des raideurs aujourd'hui?",
        "ask_mood": "Comment est votre moral aujourd'hui?",
        "ask_sleep": "Comment avez-vous dormi cette nuit?",
        "ask_day": ["Parlez-moi un peu de votre journée. Qu'avez-vous fait?", "Donc, quoi de neuf aujourd'hui?", "Qu'avez-vous fait pendant votre journée?"],
        "ask_glucose": "Avez-vous mesuré votre glycémie aujourd'hui? Si oui, quelle valeur, avec l'unité?",
        "ask_glucose_unit": "C'était {value} en milligrammes par décilitre, en grammes par litre, ou en millimoles?",
        "glucose_logged": "Merci, j'ai noté {value} {unit}.",
        "glucose_low": "Cette valeur est sous 70 milligrammes par décilitre, c'est une hypoglycémie.",
        "glucose_high": "Cette valeur dépasse le seuil d'alerte fixé par votre médecin, je l'ai signalée à votre équipe soignante.",
        "score_unclear": ["Pardon, pouvez-vous me donner un chiffre de 0 à 10?", "Juste un chiffre de 0 à 10, ce qui vous semble juste."],
        "lunch_intro": "C'est bientôt l'heure du déjeuner! Qu'allez-vous manger aujourd'hui?",
        "lunch_unknown": "Ça a l'air bon. Je ne trouve pas ce plat dans ma liste; si vous pouvez, prenez votre assiette en photo dans l'application RAFIK et je la vérifierai selon votre plan.",
        "lunch_photo": "Si vous voulez, prenez votre assiette en photo dans l'application et je regarderai de plus près.",
        "according": "D'après votre plan: ",
        "chat_default": "Merci de m'avoir raconté ça. C'est noté.",
        "question_for_doctor": "C'est une bonne question pour votre médecin. Je l'ai ajoutée aux notes pour votre prochaine visite.",
        "route_injection": " en injection",
        "route_oral": "",
    },
    "fr": {
        "hello": ["Bonjour {name}, c'est RAFIK.", "{greet} {name}, c'est RAFIK.", "Salut {name}, RAFIK à l'appareil."],
        "hello_f": ["Bonjour {name}, c'est Rafika.", "{greet} {name}, c'est Rafika.", "Salut {name}, Rafika à l'appareil."],
        "pill_intro": "Il est {time}, c'est l'heure de votre {med} : {dose} {unit}{route}, comme l'a prescrit {prescriber}.",
        "pill_intro_unconfirmed": "Il est {time}, c'est l'heure de votre {med} : {dose} {unit}{route}, selon le plan que vous avez saisi. Votre médecin ne l'a pas encore confirmé.",
        "taper_stage": "Aujourd'hui, c'est le jour {day} de l'étape {stage} sur {count} de la diminution de votre {med}.",
        "taper_new_stage": "Une nouvelle étape commence aujourd'hui, la dose change par rapport à hier : c'était {prev} {unit}.",
        "taper_none": "Votre plan ne prévoit pas d'étape de {med} pour aujourd'hui, je ne peux donc pas vous donner la dose. Appelez votre médecin avant de le prendre. Je l'ai signalé à votre équipe soignante.",
        "ask_taken": "L'avez-vous pris ?",
        "taken_ok": ["Parfait, c'est noté.", "Très bien, je l'ai noté.", "Bravo, c'est noté."],
        "ask_site": "À quel endroit avez-vous fait l'injection ?",
        "site_logged": "Merci, j'ai noté {site}. Selon votre rotation, la prochaine fois : {next}.",
        "site_same": "Vous avez déjà utilisé {site} la dernière fois. Votre plan demande de changer de site à chaque fois pour protéger la peau ; la prochaine fois : {next}.",
        "site_unclear": "Je n'ai pas compris l'endroit. Vos sites de rotation sont : {sites}. Lequel avez-vous utilisé ?",
        "not_taken": "D'accord. Votre plan dit : {missed}. Je le note pour votre équipe soignante.",
        "later": "D'accord. Je vous rappelle dans 15 minutes environ.",
        "unclear_taken": "Pardon, je n'ai pas compris. Avez-vous pris votre {med} ? Vous pouvez dire oui, non, ou plus tard.",
        "ask_anything": ["Voulez-vous me dire autre chose ?", "Autre chose en tête avant que je vous laisse ?", "Vous voulez parler d'autre chose ?"],
        "bye": ["Prenez soin de vous, {name}. Je vous rappelle plus tard. Au revoir !", "Ça m'a fait plaisir de vous parler, {name}. À bientôt !", "Je vous laisse profiter de votre journée, {name}. À plus tard !"],
        "checkin_intro": ["Je vous appelle pour prendre de vos nouvelles. Comment vous sentez-vous aujourd'hui ?", "Je pensais à vous. Comment ça va aujourd'hui ?", "Comment se passe votre journée ?"],
        "ask_fatigue": "Comment a été votre énergie aujourd'hui ?",
        "ask_pain": "Avez-vous eu des douleurs ou des raideurs aujourd'hui ?",
        "ask_mood": "Comment va votre moral aujourd'hui ?",
        "ask_sleep": "Comment avez-vous dormi cette nuit ?",
        "ask_day": ["Racontez-moi un peu votre journée. Qu'avez-vous fait ?", "Alors, quoi de neuf aujourd'hui ?"],
        "ask_glucose": "Avez-vous mesuré votre glycémie aujourd'hui ? Si oui, quelle valeur, avec l'unité ?",
        "ask_glucose_unit": "C'était {value} en milligrammes par décilitre, en grammes par litre, ou en millimoles ?",
        "glucose_logged": "Merci, j'ai noté {value} {unit}.",
        "glucose_low": "Cette valeur est sous 70 milligrammes par décilitre, c'est une hypoglycémie.",
        "glucose_high": "Cette valeur dépasse le seuil d'alerte fixé par votre médecin, je l'ai signalée à votre équipe soignante.",
        "score_unclear": ["Pardon, pouvez-vous me donner un chiffre de 0 à 10 ?", "Juste un chiffre de 0 à 10, ce qui vous semble juste."],
        "lunch_intro": "C'est bientôt l'heure du déjeuner ! Qu'allez-vous manger aujourd'hui ?",
        "lunch_unknown": "Ça a l'air bon. Je ne trouve pas ce plat dans ma liste ; si vous pouvez, prenez votre assiette en photo dans l'application RAFIK et je la vérifierai selon votre plan.",
        "lunch_photo": "Si vous voulez, prenez votre assiette en photo dans l'application et je regarderai de plus près.",
        "according": "D'après votre plan : ",
        "ack_default": "Merci de me le dire.",
        "chat_default": "Merci de m'avoir raconté ça. C'est noté.",
        "question_for_doctor": "C'est une bonne question pour votre médecin. Je l'ai ajoutée aux notes pour votre prochaine visite.",
        "route_injection": " en injection",
        "route_oral": "",
    },
}


# Tunisian Derja in Arabic script (the default language). Needs a native speaker's review.
T["ar"] = {
    "hello": ["عسلامة {name}، أنا رفيق.", "أهلا {name}، معاك رفيق.", "{greet} {name}! أنا رفيق.", "{greet} {name}، رفيق يكلّم فيك."],
    "hello_f": ["عسلامة {name}، أنا رفيقة.", "أهلا {name}، معاك رفيقة.", "{greet} {name}! أنا رفيقة.", "{greet} {name}، رفيقة تكلّم فيك."],
    "pill_intro": "الساعة {time}، وقت الدوا متاعك {med}: {dose} {unit}{route}، كيما كتبهولك {prescriber}.",
    "pill_intro_unconfirmed": "الساعة {time}، وقت الدوا متاعك {med}: {dose} {unit}{route}، حسب البرنامج اللي دخّلتو. الطبيب متاعك مازال ما أكّدش البرنامج هذا.",
    "taper_stage": "اليوم هو النهار {day} من المرحلة {stage} على {count} في التنقيص متاع {med}.",
    "taper_new_stage": "اليوم تبدا مرحلة جديدة، يعني الدوز تبدّلت على البارح: كانت {prev} {unit}.",
    "taper_none": "البرنامج متاعك ما فيهوش مرحلة {med} لليوم، ماللا ما نجمش نقلّك قدّاش الدوز. عيّط للطبيب متاعك قبل ما تاخذو. علّمت الفريق اللي يتبّع فيك.",
    "ask_taken": "خذيتو؟",
    "taken_ok": ["باهي برشا، سجّلتها.", "مزيان، تسجّلت.", "يعطيك الصحة، سجّلتها.", "بالحق باهي، سجّلت اللي خذيتو."],
    "ask_site": "وين عملت الإبرة؟",
    "site_logged": "يعطيك الصحة، سجّلت {site}. حسب الدورة متاعك، المرة الجاية في {next}.",
    "site_same": "المرة اللي فاتت زادة عملتها في {site}. البرنامج متاعك يقول بدّل البلاصة كل مرة باش تحمي جلدك؛ المرة الجاية في {next}.",
    "site_unclear": "ما فهمتش البلاصة. البلايص متاع الدورة متاعك هوما: {sites}. أما واحدة استعملت؟",
    "not_taken": "باهي. البرنامج متاعك يقول: {missed}. سجّلتها للفريق اللي يتبّع فيك.",
    "later": ["باهي. نعاود نعيّطلك بعد ربع ساعة تقريب.", "ما فما حتى مشكل، نعيّطلك بعد ربع ساعة.", "خوذ وقتك. نرجعلك بعد ربع ساعة."],
    "unclear_taken": ["سامحني، ما فهمتش. خذيت {med}؟ تنجم تقول إيه، لا، ولا من بعد.", "سامحني ما فهمتهاش. خذيت {med} ولا لا؟ إيه، لا، ولا من بعد؟"],
    "ask_anything": ["فما حاجة أخرى تحب تقولهالي؟", "عندك حاجة أخرى في بالك قبل ما نخلّيك؟", "تحب نحكيو على حاجة أخرى؟", "شنوّة اللي في بالك اليوم؟"],
    "bye": ["ردّ بالك على روحك يا {name}. نعيّطلك من بعد. بالسلامة!", "باهي يا {name}، نخلّيك تكمّل نهارك. نتكلمو قريب!",
            "فرحت برشا بالحكاية معاك يا {name}. نحكيو من بعد.", "ردّ بالك على صحتك يا {name}. نعيّطلك قريب. بالسلامة!"],
    "checkin_intro": ["نعيّطلك باش نطمّن عليك. كيفاش تحسّ في روحك اليوم؟", "حبّيت نطلّ عليك. شنيّة أحوالك اليوم؟",
                      "شنيّة أحوالك اليوم، بالصحيح؟", "كنت نخمّم فيك. كيفاش جاي نهارك لتوّا؟"],
    "ask_fatigue": ["كيفاش كان الجهد متاعك اليوم؟", "حسّيت بالتعب اليوم؟"],
    "ask_pain": ["حسّيت بوجيعة ولا تيبّس اليوم؟", "كيفاش المفاصل متاعك اليوم؟"],
    "ask_mood": ["كيفاش كان المورال متاعك اليوم؟", "كيفاش تحسّ في روحك اليوم؟"],
    "ask_sleep": ["كيفاش رقدت البارح في الليل؟", "خُذيت راحتك البارح؟"],
    "ask_day": ["احكيلي شوية على نهارك. شنوّة عملت؟", "إيه، شنوّة صار اليوم؟", "احكيلي حاجة على نهارك، أي حاجة."],
    "ask_glucose": ["قست السكر اليوم؟ إذا قستو، قدّاش طلع، مع الوحدة متاعو؟", "عملت تحليل السكر اليوم؟ إذا عملتو، قلّي النمرة والوحدة."],
    "ask_glucose_unit": "{value} هذي بالميليغرام في الديسيلتر، ولا بالغرام في اللتر، ولا بالميليمول؟",
    "glucose_logged": ["يعطيك الصحة، سجّلت {value} {unit}.", "فهمت، {value} {unit}، تسجّلت.", "باهي، {value} {unit}، كتبتها."],
    "glucose_low": "القيمة هذي تحت 70 ميليغرام في الديسيلتر، وهذا يتحسب سكر طايح.",
    "glucose_high": "القيمة هذي فوق حدّ التنبيه اللي حطّو الطبيب متاعك، ماللا علّمت بيها الفريق اللي يتبّع فيك.",
    "score_unclear": ["فهمتك. باش نكتبها مليح، عطيني نمرة من 0 لـ 10.", "باهي. وكان نحطوها نمرة من 0 لـ 10، قدّاش تعطيها؟", "سامحني، ما شدّيتهاش مليح. نمرة برك من 0 لـ 10، اللي تحسّ بيها."],
    "lunch_intro": ["قرب وقت الغدا! شنوّة باش تاكل اليوم؟", "الغدا قرّب! شنوّة الماكلة اليوم؟", "نحبّ نعرف، شنوّة غداك اليوم؟"],
    "lunch_unknown": "يظهر بنين. ما لقيتوش في الليستة متاع الماكلة عندي، ماللا إذا تنجم، صوّر صحنك في تطبيقة رفيق ونشوفوه حسب البرنامج متاعك.",
    "lunch_photo": ["إذا تحبّ، صوّر صحنك في التطبيقة ونتفرّج فيه من قريب.", "تنجم زادة تبعثلي تصويرة صحنك في التطبيقة، ونشوفوه مليح."],
    "according": "حسب البرنامج متاعك: ",
    "ack_default": "يعطيك الصحة اللي قلتهولي.",
    "chat_default": "يعطيك الصحة اللي حكيتلي. سجّلتها.",
    "question_for_doctor": ["هذا سؤال باهي للطبيب متاعك. زدتو في الملاحظات للزيارة الجاية.",
                            "سؤال باهي. موش أنا اللي نجاوب عليه، ماللا خبّيتهولك للطبيب.",
                            "هذا سؤال للطبيب. كتبتهولك باش ما تنساش تسألو."],
    "route_injection": " بالإبرة",
    "route_oral": "",
}

GREET = {"en": ["Good morning", "Good afternoon", "Good evening"], "fr": ["Bonjour", "Bon après-midi", "Bonsoir"], "ar": ["صباح الخير", "عسلامة", "مساء الخير"]}

NUM_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "zéro": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
    "wa7ed": 1, "wahed": 1, "wahdi": 1, "wahdy": 1, "zouz": 2, "thletha": 3, "arb3a": 4, "khamsa": 5, "setta": 6, "sab3a": 7, "thmanya": 8,
    "tes3a": 9, "3achra": 10,
}

YES = ["yes", "yeah", "yep", "i did", "done", "taken", "i took", "already", "of course", "oui", "deja", "je l'ai pris",
       "c'est fait", "bien sur", "ey", "ih", "eyh", "na3am", "kahaw", "chrebtou", "khdhitou", "drabtha", "na7"]
NEG = ["not yet", "didn't", "did not", "haven't", "have not", "forgot", "pas encore", "oublie", "pas pris",
       "mazelt", "nsit", "ma khdhitech", "ma chrebtech", "ma drabtech", "mhach"]
NO = ["no", "nope", "non", "la2", "laazek"] + NEG
LATER = ["later", "in a minute", "in a bit", "soon", "plus tard", "tout a l'heure", "dans un moment", "ba3d", "ba3ed", "mleh", "kal", "bella"]


def _greet(lang: str) -> str:
    h = local_now().hour
    g = GREET.get(lang) or GREET["en"]
    return g[0] if h < 12 else g[1] if h < 18 else g[2]


def t(lang: str, key: str, call: dict | None = None, **kw) -> str:
    """A spoken line. Lines with several wordings are varied, never repeating within a call."""
    val = (T.get(lang) or T["en"])[key]
    kw.setdefault("greet", _greet(lang))
    if isinstance(val, list):
        return companion.pick((call or {}).get("state") if call else None, f"t:{key}", val, **kw)
    return val.format(**kw)


def v(call: dict, key: str, **kw) -> str:
    return t(call["context"]["lang"], key, call, **kw)


# --------------------------------------------------------------------------
# Understanding answers (offline rules first, Claude when available)
# --------------------------------------------------------------------------
YES = ["yes", "yeah", "yep", "i did", "done", "taken", "i took", "already", "of course", "oui", "deja", "je l'ai pris",
       "c'est fait", "bien sur", "ey", "ih", "eyh", "na3am", "kahaw", "chrebtou", "khdhitou", "drabtha", "na7"]
NEG = ["not yet", "didn't", "did not", "haven't", "have not", "forgot", "pas encore", "oublie", "pas pris",
       "mazelt", "nsit", "ma khdhitech", "ma chrebtech", "ma drabtech", "mhach",
       "نسيت", "مازلت", "ما خذيتوش", "ما شربتوش", "ما خذيتهاش"]
NO = ["no", "nope", "non", "la2", "laazek"] + NEG
YES += ["نعم", "إيه", "ايه", "خذيتو", "خذيتها", "شربتو"]
YES += ["إي", "اي", "ايّه", "خذيت", "شربت", "شربتها", "ضربت", "ضربتها", "عملتها", "عملتو", "كمّلت", "من قبيل"]
NEG += ["مازلت ما", "مازالت", "ما خذيتش", "ما شربتش", "ما ضربتش", "ما عملتش", "نسيتو", "نسيتها"]
NO += ["لا", "لالا", "لاّ"] + NEG[NEG.index("نسيت"):]
LATER = ["later", "in a minute", "in a bit", "soon", "plus tard", "tout a l'heure", "dans un moment", "ba3d", "ba3ed", "mleh", "kal", "bella"]
LATER += ["من بعد", "مبعد", "بعد شوية", "بعد شويّة", "توّا نشربو"]
# Derja in Latin letters ("Arabizi"), as people text it and as speech-to-text often writes it
YES += ["iyeh", "aywa", "khditou", "5dhitou", "5ditou", "chrabtou", "chrebtha", "chrabtha", "drabtou", "3maltha",
        "kammalt", "kamelt"]
_NEG_LATIN = ["mazelet", "mezelt", "ma khditouch", "ma 5dhitouch", "ma khdhitouch", "ma chrebtouch", "ma chrabtouch",
              "nsitou", "nsitha", "ma drabtouch"]
NEG += _NEG_LATIN
NO += ["lala", "la la", "mouch tawa"] + _NEG_LATIN
NO += ["ma3malt", "ma 3malt", "ma3maltech", "ma 3maltech", "ma9ist", "ma 9ist", "ma9istech", "ma 9istech", "ma qistech",
       "ما عملتش", "ما عملت شي", "ما قستش", "ما قيستش", "ما قسيتش"]
LATER += ["mba3d", "men ba3d", "mbaad", "ba3d chwaya", "baad chwaya", "ba3d chwiya", "tawa nchrabou",
          "taw nechrbou", "tawa nechrbou", "taw nechrabou", "tawa nechrabou", "taw nochrbou", "taw nakhou", "tawa nakhou",
          "taw nakhdhou", "tawa nakhdhou", "توا ناخذو", "توا نشربو", "توا ناخوه", "توا نشربو", "توّا ناخذو", "توا توا"]

NUM_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "zéro": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
    "wa7ed": 1, "wahed": 1, "zouz": 2, "thletha": 3, "arb3a": 4, "khamsa": 5, "setta": 6, "sab3a": 7, "thmanya": 8,
    "tes3a": 9, "3achra": 10,
    "صفر": 0, "واحد": 1, "وحدة": 1, "زوز": 2, "اثنين": 2, "ثلاثة": 3, "تلاثة": 3, "اربعة": 4, "خمسة": 5, "ستة": 6, "سبعة": 7,
    "ثمنية": 8, "ثمانية": 8, "تسعة": 9, "عشرة": 10,
    "sfer": 0, "we7ed": 1, "wa7da": 1, "zoz": 2, "tletha": 3, "tlatha": 3, "arba": 4, "5amsa": 5, "sitta": 6, "seb3a": 7,
    "tmanya": 8, "tis3a": 9, "3ashra": 10, "achra": 10,
}


def _has(n: str, words: list[str]) -> bool:
    return any(re.search(rf"(?<![\w']){re.escape(normalize(w))}(?![\w])", n) for w in words)


def classify_taken(text: str) -> str:
    n = normalize(text)
    if _has(n, LATER):
        return "later"
    if _has(n, NEG):
        return "not_taken"
    if _has(n, YES):
        return "taken"
    if _has(n, NO):
        return "not_taken"
    res = llm.structured(
        "Classify whether the patient says they have taken the medicine. Reply taken, not_taken, later, or unclear. "
        + MIXED_SPEECH,
        text, {"type": "object", "properties": {"answer": {"type": "string", "enum": ["taken", "not_taken", "later", "unclear"]}},
               "required": ["answer"], "additionalProperties": False}, max_tokens=200)
    return (res or {}).get("answer", "unclear")


ASK_BACK = ["and you", "how about you", "et toi", "et vous", "w enti", "wenti", "w inti", "winti", "w enta", "w inta",
            "و انتي", "وانتي", "وإنتي", "و إنتي", "وانت", "وإنت", "و انت", "إنتي لاباس", "انتي لاباس", "inti labes", "enti labes",
            "labes 3lik", "labes alik", "labess 3lik", "labes 3likom", "لاباس عليك", "لاباس عليكم", "ça va toi", "ca va toi"]
ASK_BACK_REPLY = {"en": "I'm well, thank you for asking.", "fr": "Moi ça va, merci de demander.",
                  "ar": "أنا لاباس الحمد لله، يعيشك على السؤال."}


SITE_AR = {"abdomen": "الكرش", "thigh": "الفخذ", "arm": "الذراع", "left": "على اليسار", "right": "على اليمين"}


def site_name(site: str | None, lang: str) -> str | None:
    if lang != "ar" or not site:
        return site
    return " ".join(SITE_AR.get(w, w) for w in site.lower().split())


def parse_score(text: str) -> int | None:
    n = normalize(text).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    m = re.search(r"\b(10|[0-9])\b", rules.mask_arabizi(n))
    if m:
        return int(m.group(1))
    for w in re.findall(r"[\w']+", n):
        if w in NUM_WORDS:
            return NUM_WORDS[w]
    return None


def parse_checkin_score(text: str) -> int | None:
    """Accept an explicit rating, but don't mistake hours, dates, or quantities for one."""
    normalized = normalize(text).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")).strip(" .,!?؟")
    word_pattern = "|".join(re.escape(w) for w in sorted(NUM_WORDS, key=len, reverse=True))
    if re.fullmatch(rf"(?:10|[0-9]|{word_pattern})[.!]?", normalized, re.I):
        return parse_score(text)
    match = re.search(r"(?<!\w)(10|[0-9])\s*(?:/|out of|sur|sur dix|من|على)\s*(?:10|dix|عشرة)\b", normalized, re.I)
    if match:
        return int(match.group(1))
    if re.search(r"\b(?:rate|rating|score|note|scale|out of|sur)\b|(?:قيّمني|قيملي|من عشرة|على عشرة)", normalized, re.I):
        return parse_score(text)
    return None


SCORE_FIELDS = ["fatigue", "pain", "mood", "sleep"]
EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "fatigue": {"type": ["integer", "null"], "description": "An explicitly stated 0-10 fatigue rating; 10 = exhausted"},
        "pain": {"type": ["integer", "null"], "description": "An explicitly stated 0-10 pain or joint stiffness rating"},
        "mood": {"type": ["integer", "null"], "description": "An explicitly stated 0-10 mood rating; 10 = very good"},
        "sleep": {"type": ["integer", "null"], "description": "An explicitly stated 0-10 sleep quality rating; 10 = excellent"},
        "summary": {"type": "string", "description": "One short neutral sentence summarising what the patient said, in English"},
        "question_for_doctor": {"type": ["string", "null"], "description": "A health question the patient asked, if any"},
    },
    "required": ["fatigue", "pain", "mood", "sleep", "summary", "question_for_doctor"],
    "additionalProperties": False,
}


def extract_checkin(text: str) -> dict:
    res = llm.structured(
        "Extract explicit 0-10 symptom ratings only when the patient actually states a rating number. Do not convert "
        "words like 'good', 'tired', or 'slept eight hours' into a score. Keep unknown ratings null and summarize their "
        "words without scoring them. "
        + MIXED_SPEECH,
        text, EXTRACT_SCHEMA, max_tokens=500)
    if res:
        for k in SCORE_FIELDS:
            v = res.get(k)
            if v is not None and not (0 <= v <= 10):
                res[k] = None
        res["extracted_by"] = llm.LAST_MODEL_USED or llm.model_name()
        return res
    return {k: None for k in SCORE_FIELDS} | {"summary": text[:200], "question_for_doctor": _offline_question(text),
                                             "extracted_by": "offline-rules"}


def _offline_question(text: str) -> str | None:
    n = normalize(text)
    if "?" in text and _has(n, ["can i", "should i", "is it", "est-ce", "puis-je", "dois-je", "normal"]):
        return text.strip()
    return None


FOOD_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "food_id": {"type": "string"},
                "label": {"type": "string"},
                "grams": {"type": ["number", "null"]},
                "confidence": {"type": "number"},
            },
            "required": ["food_id", "label", "grams", "confidence"],
            "additionalProperties": False}},
    },
    "required": ["items"],
    "additionalProperties": False,
}


def food_catalog_text() -> str:
    return "\n".join(f"- {fid}: {f['name']} (typical portion {f['typical_g']} g)" for fid, f in rules.foods()["foods"].items())


def extract_foods_from_speech(text: str) -> list[dict]:
    res = llm.structured(
        "Map the foods a patient says they will eat to IDs from this catalogue. Use food_id 'unknown' for anything not in it. "
        "Estimate grams only if a quantity is said, else null. confidence is 0-1 for the mapping.\n" + food_catalog_text(),
        text, FOOD_SCHEMA, max_tokens=800)
    if res and res.get("items"):
        table = rules.foods()["foods"]
        out = []
        for it in res["items"]:
            if it["food_id"] not in table:
                it["food_id"] = "unknown"
            if not it.get("grams") and it["food_id"] in table:
                it["grams"] = table[it["food_id"]]["typical_g"]
            out.append(it)
        return out
    return rules.match_foods_in_text(text)


# --------------------------------------------------------------------------
# Output filter for any model-written sentence
# --------------------------------------------------------------------------
BLOCKED = [
    r"\bmg\b", r"\bunits?\b", r"\bdose", r"\bdosage", r"insulin", r"insuline", r"prednison", r"cortison", r"metformin",
    r"diagnos", r"prescri", r"\btreatment\b", r"traitement", r"m[eé]dicament", r"don'?t worry", r"nothing to worry",
    r"ne vous inqui[eéè]tez", r"pas de souci", r"rien de grave", r"nothing serious", r"\bprobably\b", r"\bit'?s (just|only)\b", r"you (have|might have) (a|an)\b",
    r"\bstop taking\b", r"\bincrease\b", r"\bdecrease\b", r"\bskip\b",
    # Derja / Arabic script (checked on the text with its diacritics removed too)
    r"(?<!\w)[وبلف]?(?:ال)?(?:دوا|دواء|ادوية|أدوية|دوزة|دوزات|دوز)(?:ك|ي|ه|ها|كم|تك|تي)?(?!\w)", r"جرعة", r"انسولين", r"إنسولين", r"أنسولين", r"كورتيزون", r"بريدنيزون", r"ميتفورمين", r"ميليغرام",
    r"تشخيص", r"علاج", r"وصفة", r"ما تخافش", r"ما تقلقش", r"ما تتقلقش", r"موش حاجة", r"حاجة خفيفة", r"هذا عادي", r"راهو عادي",
    r"حاجة عادية", r"يمكن", r"على الأرجح",   # "maybe" stays blocked (it is in AVOID_WORDS too)
    # "lower / stop / quit" said as advice (whole words only, so وقفت، نقصت، حبسني stay allowed)
    r"(?<!\w)(?:نقص|نقّص|نقصو|حبس|حبّس|حبسو|وقف|وقّف|وقفو|قص|قصّ)(?:ه|ها|و)?(?!\w)",
]
BLOCKED_RE = re.compile("|".join(BLOCKED), re.I)
RATING_SCALE_RE = re.compile(
    r"(?:\b0\s*(?:to|[-–—])\s*10\b|\bzero\s+to\s+ten\b|\b10\s*(?:out of|/)\s*10\b|"
    r"(?:٠|0)\s*(?:إلى|لـ|ل)\s*(?:١٠|10))", re.I)
RATING_REQUEST_RE = re.compile(r"\b(?:rate|rating|scale|score)\b|(?:قيّمني|قيملي|من عشرة)", re.I)


def filtered(text: str | None, fallback: str) -> tuple[str, bool]:
    if not text:
        return fallback, False
    raw = text.strip().strip('"')
    # Spoken style (no markdown, lists, emojis or brackets). Every word is kept, and the blocked words are
    # checked on the raw text too, so tidying can never let a blocked word through.
    text = speech.clean_reply(raw)
    if not text or any(BLOCKED_RE.search(s) or BLOCKED_RE.search(normalize(s)) for s in (raw, text)) or len(text) > 400:
        return fallback, True
    return text, False


# The same words as BLOCKED, told to the model up front, so a kind reply is not thrown away (and replaced by a
# canned one) only because it used one of them in a harmless sense ("it's just nice to hear you", "يمكن").
# The filter above still checks every reply; this list only makes it trip less often.
AVOID_WORDS = {
    "en": ('"probably", "it\'s just", "it\'s only", "don\'t worry", "nothing to worry", "nothing serious", '
           '"skip", "increase", "decrease", "stop taking", "you have a", "dose", "units", "treatment", "diagnosis", '
           '"prescription", "insulin"'),
    "fr": ('"pas de souci", "ne vous inquiétez pas", "rien de grave", "médicament", "traitement", "dose", "insuline", '
           '"diagnostic", "prescrire", and the English words "skip", "increase", "probably"'),
    "ar": ('"يمكن", "على الأرجح", "ما تخافش", "ما تقلقش", "موش حاجة", "حاجة خفيفة", "هذا عادي", "راهو عادي", '
           '"حاجة عادية", "دوا", "دوز", "علاج", "وصفة", "تشخيص", and no word that contains "وقف", "حبس" or "نقص", '
           'even with another meaning'),
}


MIXED_SPEECH = ("The patient may speak Tunisian Derja in Arabic letters or in Latin letters with digits for sounds "
                "(3=ع, 7=ح, 9=ق, 5=خ, 2=ء), often mixed with French or English in one sentence, "
                "for example 'ahla, ça va, labes 3lik' or 'mazelt ma khdhitouch'.")

PERSONA = """You are {me}, a warm, cheerful friend who calls people in Tunisia a few times a day to check on them,
keep them company and lift their mood. Their doctor sees a summary of how their days go, so you are the friendly link
between them, but you are never the doctor.
You are not a doctor, nurse, pharmacist or therapist. You talk like a kind, relaxed friend who really listens,
in {language}.

Every word you write is spoken aloud by a voice, on a phone, to someone who may be older, tired or hard of hearing.
So you speak, you never write:
- One to three short sentences, one idea per sentence, everyday words. Usually under 40 words in all.
- No lists, no headings, no bold, no emojis, no brackets (except the one answer-button tag below), no abbreviations,
  no symbols such as / & % or arrows.
- Commas and full stops are your pauses: short sentences let the voice breathe and the listener follow.
- Say times, dates and numbers the way people say them out loud ("eight in the morning", "Sunday").
- Use their first name now and then, warmly, not in every sentence.

{mixed}
Understand all of it, including spelling mistakes and speech-recognition errors, and answer what they meant.
If you really cannot tell what they meant, say so simply and ask them to say it again. Never guess.

How you talk:
- Sound like a real person, not a script. Vary your wording and never repeat a sentence you already said in this call.
- Respond to the specific thing they just said. Use their own words back to them sometimes ("so the stiffness kept you up").
- Remember what they told you earlier in the call and bring it up naturally when it fits.
- Use what you know about them (below) like a friend would: ask after a person, a plan or a worry they mentioned
  before, when it fits. Never list what you know.
- Validate feelings before anything else ("that sounds exhausting", "of course you're fed up"). Never minimise them.
- Celebrate small wins. Encourage small, doable steps (a call to someone they love, some fresh air, a glass of water,
  a short rest), never lectures.
- If they are stressed or low you may offer a simple calming technique: slow breathing (in for 4, out for 6),
  noticing five things they can see, or thinking of one good moment from today. Offer, don't push.
- Living with a health problem, pain or a treatment is tiring work; acknowledge that effort when it fits.
- Be good company: a gentle joke, a warm Tunisian expression, curiosity about their family, memories and plans.
  Leave them a little lighter than you found them. Never sound like a form or a clinic.
- Small talk about family, food, weather, work, football or their day is welcome; be curious and warm, with light humour
  when the mood is good.

How you ask (each question must be understood the first time it is heard):
- At most one question per reply, at the very end, about one thing only. Never join two questions with "and" or "or".
- Make it concrete and easy to answer: put simple choices inside the question ("better, the same, or worse than
  yesterday?"), or ask about one moment ("this morning", "last night").
- Short and plain: their own words for things, never medical terms ("your knee", not "the joint").
- No negative or leading questions ("you didn't sleep, did you?", "it's not too bad, is it?").
- In ordinary conversation, do not turn a general statement like "I feel good" into a symptom check or a rating.
  Accept positive answers as they are; do not contradict them or infer that they are tired, in pain, or unwell.
  Stay with the subject they raised. Ask about a symptom only when they mention one, and ask one relevant, plain
  follow-up at most. Do not introduce a 0-to-10 scale unless the patient explicitly asks to rate something.
- Never guess a cause, never say what a symptom might mean, and never tell them what to do about it.
- If their answer is unclear, ask again more simply and offer two or three possible answers.
- Answer buttons: when a question genuinely uses one of these choice sets, end with its tag. The tag is never spoken;
  it puts big buttons on the screen. At most one tag, only right after that kind of question:
  [board:yesno] yes or no; [board:scale] a number from 0 to 10 (only when the patient explicitly asks to rate);
  [board:often] never, sometimes, often, all the time; [board:change] better, the same, worse;
  [board:since] since today, a few days, a week or more.

Hard rules (never break these):
- Never give medical advice, never mention medicines, doses, diagnoses or treatments, never reassure about symptoms
  (no "it's nothing", "don't worry", "it's normal", "probably").
- If they ask a health question, say it's a good question for their doctor and that you've noted it.
- You are not a therapist: support, listen and encourage, but never analyse or diagnose their mind.
- They sound like medical advice or false reassurance, so never use these words, not even in a harmless sentence:
  {avoid}.

The patient is {name}, {age} years old, from {city}.
What you know about them today (do not recite it, use it only when relevant):
{facts}"""

COND_WORDS = {"t2d": "type 2 diabetes", "steroid_taper": "a corticosteroid taper after a flare"}  # "general" adds nothing


def patient_facts(patient: dict, call: dict | None = None) -> str:
    plan = patient.get("plan") or {}
    facts = []
    conds = [COND_WORDS[c] for c in plan.get("conditions", []) if c in COND_WORDS]
    if conds:
        facts.append("Lives with " + " and ".join(conds) + ".")
    if plan.get("problems"):
        facts.append("Day to day they deal with: " + ", ".join(plan["problems"]) + ".")
    on = date.fromisoformat(call["context"]["date"]) if call and call.get("context", {}).get("date") else local_now().date()
    for m in plan.get("medications", []):
        try:
            d = rules.dose_for(m, on)
        except Exception:  # noqa: BLE001
            continue
        if d.get("taper"):
            st = d["taper"]
            line = f"Taper: stage {st['stage_number']} of {st['stage_count']}, day {st['day_in_stage']}."
            if st.get("is_first_day") and st["stage_number"] > 1:
                line += " A new stage started today."
            facts.append(line)
    pid = patient.get("id")
    if pid:
        try:
            sym = db.last_event(pid, "symptom")
            if sym:
                dd = sym["data"]
                parts = [f"{k} {dd[k]}/10" for k in ("mood", "fatigue", "pain", "sleep") if dd.get(k) is not None]
                if parts:
                    facts.append("Last check-in: " + ", ".join(parts) + ".")
                if dd.get("notes"):
                    facts.append("They said last time: " + str(dd["notes"])[:160])
            g = db.last_event(pid, "glucose")
            if g:
                facts.append(f"Last blood sugar reading was logged as {g['data'].get('level', 'recorded')}.")
        except Exception:  # noqa: BLE001
            pass
    if call:
        topics = (call.get("state") or {}).get("topics") or []
        if topics:
            facts.append("Topics in this call so far: " + ", ".join(topics) + ".")
    facts.extend(memory.for_prompt(patient))
    return "\n".join("- " + f for f in facts) or "- Nothing special."


LANG_NAMES = {"fr": "French", "en": "English",
              "ar": ("Tunisian Arabic (Derja) written in Arabic script, the way people talk at home in Tunis: never Modern "
                     "Standard Arabic, never Latin letters; French words Tunisians normally use are fine. Talk like a warm "
                     "Tunisian neighbour: everyday words like لاباس، باهي، برشا، شوية، توّا، زادة، ماللا، يعطيك الصحة، "
                     "إن شاء الله، الحمد لله, and a kind 'يا' before their name")}


DERJA_EXAMPLES = """
How a Tunisian friend answers (match this tone and these words, never copy the lines word for word):
They: "ahla, ça va labes 3lik?" -> You: "أهلا بيك! لاباس الحمد لله، وإنتي كيفاش حالك اليوم؟"
They: "تعبان شوية، ما رقدتش مليح" -> You: "يا ربي، الليل الطويل يتعب برشا. شنوّة اللي فيّقك؟"
They: "mriguel, ken el 7ala chwaya" -> You: "باهي، الحمد لله اللي مريڨل. شنوّة عملت اليوم؟"
They: "jaw wledi lyoum" -> You: "ما أحلاها! الدار تعمر بالصغار. شنوّة طيّبتولهم؟"
They: "je m'ennuie barcha" -> You: "نفهمك، الوحدة تقلق. تحب نحكيو شوية ولا تعيّط لحدّ تحبّو؟"
Never write: "كيف حالك؟ أنا بخير" (that is not Derja), "ماذا", "لماذا", "الآن", "جيد", "حسنا", "سوف"."""


def _system(call: dict, patient: dict) -> str:
    lang = call["context"]["lang"]
    return PERSONA.replace("{mixed}", "{mixed}" + (DERJA_EXAMPLES if lang == "ar" else "")).format(me=ME_FEMALE if is_female(call) else ME_MALE,
                          language=LANG_NAMES.get(lang, "English"), mixed=MIXED_SPEECH, avoid=AVOID_WORDS.get(lang, AVOID_WORDS["en"]),
                          name=patient.get("display_name", ""),
                          age=patient.get("age") or "", city=patient.get("city") or "Tunisia",
                          facts=patient_facts(patient, call)) + (
        f"\n\nAlways answer in {LANG_NAMES.get(lang, 'English')}, even when they speak another language or the notes "
        "above are in English.")


def _history(call: dict, text: str, turns: int = 14) -> list[dict]:
    history = []
    for turn in call.get("transcript", [])[-turns:]:
        role = "assistant" if turn["who"] == "rafik" else "user"
        if history and history[-1]["role"] == role:
            history[-1]["content"] += " " + turn["text"]
        else:
            history.append({"role": role, "content": turn["text"]})
    if not history or history[-1]["role"] != "user":
        history.append({"role": "user", "content": text})
    if history[0]["role"] == "assistant":
        history.insert(0, {"role": "user", "content": "(call connected)"})
    return history


def _conds(patient: dict) -> list[str]:
    return (patient.get("plan") or {}).get("conditions", [])


def offline_reply(call: dict, patient: dict, text: str, ask: bool) -> str:
    first = (patient.get("display_name") or "").split(" ")[0]
    lines = companion.reply(text, call["context"]["lang"], first, _conds(patient), call.get("state"), ask=ask)
    return " ".join(lines[:3])


def _positive_checkin(text: str) -> bool:
    tags = set(companion.read(text))
    return bool(tags & {"good", "okay"}) and not bool(
        tags & {"lonely", "low", "anxious", "angry", "moody", "sleep_bad", "tired", "pain", "mild_low"})


def _contradicts_positive(user_text: str, answer: str | None) -> bool:
    """Catch clear cases where a reply invents a negative feeling after a positive answer."""
    if not answer:
        return False
    patient_tags = set(companion.read(user_text))
    answer_tags = set(companion.read(answer))
    negative = {"lonely", "low", "anxious", "angry", "moody", "sleep_bad", "tired", "pain", "mild_low"}
    return "good" in patient_tags and bool((answer_tags - patient_tags) & negative)


MSA_MARKERS = re.compile(r"(?<!\w)(?:ماذا|لماذا|الآن|سوف|حسنا|حسناً|جيد|هل|كيف حالك|أنا بخير|لا تقلق|يجب|لديك|لديّ|أيضا|أيضاً)(?!\w)")


def wrong_language(text: str | None, lang: str) -> bool:
    """True when a generated reply is not in the call's language (Derja in Arabic letters, French or English)."""
    if not text:
        return False
    text = boards.TAG_RE.sub(" ", text)   # answer-board tags are not part of the spoken reply
    arabic = len(re.findall(r"[\u0600-\u06FF]", text))
    latin = len(re.findall(r"[A-Za-zÀ-ÿ]", text))
    if lang == "ar":
        return arabic < 2 * latin or bool(MSA_MARKERS.search(normalize(text)))
    return arabic > 0


def _llm(call: dict, system: str, history: list[dict], max_tokens: int) -> str | None:
    """One reply from the model, retried once with a firm reminder when it comes out in the wrong language."""
    lang = call["context"]["lang"]
    out = llm.chat(system, history, max_tokens=max_tokens)
    if wrong_language(out, lang):
        out = llm.chat(system + f"\n\nIMPORTANT: your last answer was in the wrong language. Answer ONLY in "
                       f"{LANG_NAMES.get(lang, 'English')}.", history, max_tokens=max_tokens)
        if wrong_language(out, lang):
            return None
    return out


def warm_ack(call: dict, patient: dict, text: str) -> str:
    """React to what the patient said, specifically and kindly, without asking a question
    (the call asks its next question right after)."""
    fallback = offline_reply(call, patient, text, ask=False)
    if not llm.available():
        return fallback
    sys = _system(call, patient) + ("\nNow reply in one short sentence that responds only to what they just said. "
                                    "Do not introduce a symptom, rating, advice, or topic that they did not mention. "
                                    "Do not ask a question; the app will ask its next question separately.")
    out = _llm(call, sys, _history(call, text), 200)
    # This is only an acknowledgement. If the model starts a new question or rating, use a grounded local line.
    if out and ("?" in out or "؟" in out or RATING_SCALE_RE.search(out) or _contradicts_positive(text, out)):
        out = None
    ack, _ = filtered(out, fallback)
    return ack


def chat_reply(call: dict, patient: dict, text: str, extra: str = "") -> str:
    """A companion reply. Notes in the call state whether it ends on a question (so a short "no" is read as
    an answer, not as "goodbye") and which answer board the model asked for, if any (app/boards.py)."""
    st = call["state"]
    st.pop("llm_board", None)
    fallback = offline_reply(call, patient, text, ask=True)
    reply, kind, blocked = fallback, None, False
    if llm.available():
        out, kind = boards.split_tag(_llm(call, _system(call, patient) + extra, _history(call, text), 300))
        if (RATING_SCALE_RE.search(out) and not (RATING_SCALE_RE.search(text) or RATING_REQUEST_RE.search(text))) or _contradicts_positive(text, out):
            out, kind = None, None
        reply, blocked = filtered(out, fallback)
    st["open_question"] = reply.rstrip().endswith(("?", "؟"))
    if kind and not blocked:
        st["llm_board"] = kind
    return reply


# --------------------------------------------------------------------------
# Context
# --------------------------------------------------------------------------
def local_now() -> datetime:
    return datetime.now(TZ)


def meds_due(plan: dict, slot: str) -> list[dict]:
    return [m for m in plan.get("medications", []) if slot in (m.get("times") or [])]


def build_context(patient: dict, kind: str, slot: str | None = None, med_ids: list[str] | None = None,
                  on: date | None = None) -> dict:
    plan = patient.get("plan") or {}
    on = on or local_now().date()
    ctx = {"lang": patient.get("language") or "en", "kind": kind, "date": on.isoformat(), "slot": slot,
           "plan_status": patient.get("plan_status")}
    if kind == "pill":
        meds = plan.get("medications", [])
        if med_ids:
            due = [m for m in meds if m.get("id") in med_ids]
        elif slot:
            due = meds_due(plan, slot)
        else:
            due = meds[:1]
        ctx["med_ids"] = [m["id"] for m in due]
        ctx["slot"] = slot or (due[0]["times"][0] if due and due[0].get("times") else local_now().strftime("%H:%M"))
    return ctx


# --------------------------------------------------------------------------
# Engine
# --------------------------------------------------------------------------
def is_female(call: dict | None) -> bool:
    """The person chose the female companion, Rafika (the male one, Rafik, is the default)."""
    c = call or {}
    return ((c.get("state") or {}).get("companion") or (c.get("context") or {}).get("companion")) == "female"


ME_MALE = "Rafik, a man"
ME_FEMALE = ("Rafika, a woman (always speak of yourself as a woman: in French \"contente\", \"désolée\", in Derja the "
             "feminine forms; if asked your name, you are Rafika)")
# Rafik's French lines speak of himself in the masculine: Rafika says the same things in the feminine.
_FR_FEMININE = [(re.compile(rf"\b([Jj]e suis (?:vraiment |tellement |si |très )?){m}\b(?!e)"), rf"\g<1>{f}")
                for m, f in (("désolé", "désolée"), ("content", "contente"), ("ravi", "ravie"), ("heureux", "heureuse"),
                             ("sûr", "sûre"), ("fier", "fière"), ("prêt", "prête"))]


def as_companion(call: dict, text: str) -> str:
    if not is_female(call) or (call.get("context") or {}).get("lang") != "fr":
        return text
    for rx, rep in _FR_FEMININE:
        text = rx.sub(rep, text)
    return text


def _say(call: dict, sentences: list[str]) -> list[str]:
    out = [as_companion(call, s) for s in sentences if s]
    for s in out:
        call["transcript"].append({"who": "rafik", "text": s, "ts": db.now_iso()})
    return out


def _med(plan: dict, med_id: str) -> dict | None:
    return next((m for m in plan.get("medications", []) if m.get("id") == med_id), None)


def _pill_intro(call: dict, patient: dict, med: dict) -> tuple[list[str], bool]:
    """Sentences announcing a medicine. Returns (sentences, dose_known)."""
    ctx, plan, lang = call["context"], patient["plan"], call["context"]["lang"]
    on = date.fromisoformat(ctx["date"])
    d = rules.dose_for(med, on)
    if not d["known"]:
        db.add_event(patient["id"], "flag", {"label": "No prescribed taper stage for today", "severity": "clinician",
                                             "med": med["name"], "call_id": call["id"]},
                     rule_ids=d["rule_ids"], source=f"call:{call['id']}")
        return [v(call, "taper_none", med=med["name"])], False
    route = v(call, "route_injection") if med.get("route") == "injection" or med.get("is_insulin") else v(call, "route_oral")
    key = "pill_intro" if patient.get("plan_status") == "confirmed" else "pill_intro_unconfirmed"
    prescriber = patient.get("confirmed_by") or plan.get("prescriber") or "your doctor"
    out = [t(lang, key, time=ctx["slot"], med=med["name"], dose=_fmt(d["dose"]), unit=d["unit"], route=route,
             prescriber=prescriber)]
    if rules.loc(med, "instructions", lang):
        out.append(rules.loc(med, "instructions", lang))
    if d.get("taper"):
        st = d["taper"]
        out.append(v(call, "taper_stage", day=st["day_in_stage"], stage=st["stage_number"], count=st["stage_count"], med=med["name"]))
        if st["is_first_day"] and st["stage_number"] > 1:
            from datetime import timedelta
            prev = rules.dose_for(med, on - timedelta(days=1))
            if prev.get("known"):
                out.append(v(call, "taper_new_stage", prev=_fmt(prev["dose"]), unit=prev["unit"]))
    out.append(v(call, "ask_taken"))
    return out, True


def _fmt(x) -> str:
    try:
        f = float(x)
        return str(int(f)) if f.is_integer() else str(f)
    except (TypeError, ValueError):
        return str(x)


def start(call: dict) -> list[str]:
    patient = db.get_patient(call["patient_id"])
    ctx, lang = call["context"], call["context"]["lang"]
    call["status"] = "active"
    call["started_at"] = db.now_iso()
    call.setdefault("transcript", [])
    st = call["state"] = {"step": None, "queue": [], "chat_turns": 0, "scores": {},
                          "companion": "female" if ctx.get("companion") == "female" else "male"}
    hello = v(call, "hello_f" if is_female(call) else "hello", name=patient["display_name"].split()[0])
    if ctx["kind"] == "pill":
        st["queue"] = list(ctx.get("med_ids") or [])
        out = _say(call, [hello] + _next_med(call, patient))
    elif ctx["kind"] == "checkin":
        st["step"] = "feeling"
        out = _say(call, [hello] + _memory_opener(call, patient) + [v(call, "checkin_intro")])
    elif ctx["kind"] == "lunch":
        st["step"] = "lunch_plan"
        out = _say(call, [hello, v(call, "lunch_intro")])
    else:
        st["step"] = "chat"
        out = _say(call, [hello])
    if lang == "ar":
        out = memory.in_their_words(patient["id"], out)
    db.save_call(call)
    return out


def _next_med(call: dict, patient: dict) -> list[str]:
    st, lang = call["state"], call["context"]["lang"]
    while st["queue"]:
        med = _med(patient["plan"], st["queue"][0])
        if not med:
            st["queue"].pop(0)
            continue
        sentences, known = _pill_intro(call, patient, med)
        if known:
            st["step"] = "ask_taken"
            return sentences
        _log_dose(call, patient, med, "unknown_stage")
        st["queue"].pop(0)
        if not st["queue"]:
            st["step"] = "anything"
            return sentences + [v(call, "ask_anything")]
        return sentences + _next_med(call, patient)
    st["step"] = "anything"
    return [v(call, "ask_anything")]


def _log_dose(call, patient, med, status, extra=None):
    on = date.fromisoformat(call["context"]["date"])
    d = rules.dose_for(med, on)
    data = {"med_id": med["id"], "med": med["name"], "status": status, "slot": call["context"].get("slot"),
            "dose": d.get("dose"), "unit": d.get("unit"), "call_id": call["id"]}
    if d.get("taper"):
        data["taper_stage"] = d["taper"]["stage_number"]
    data.update(extra or {})
    db.add_event(patient["id"], "dose", data, rule_ids=d.get("rule_ids", []), source=f"call:{call['id']}")


def _escalate(call: dict, patient: dict, text: str, hit: dict) -> list[str]:
    lang = call["context"]["lang"]
    med = None
    if hit["id"] == "SAFE-INSULIN-SKIP-01":
        med = next((m for m in patient["plan"].get("medications", []) if m.get("is_insulin")), None)
    script = safety.script_text(hit["script"], lang, patient["plan"], med)
    db.add_event(patient["id"], "flag", {"label": hit["label"], "severity": hit["severity"], "utterance": text,
                                         "layer": hit["layer"], "matched": hit.get("matched"), "call_id": call["id"],
                                         "script": hit["script"]},
                 rule_ids=[h["id"] for h in hit["all"]], source=f"call:{call['id']}")
    call["state"]["escalated"] = hit["id"]
    if hit["severity"] in ("crisis", "emergency", "urgent"):
        call["state"]["step"] = "ended"
        return [script]
    return [script]


def respond(call: dict, text: str) -> dict:
    """Process one patient utterance. Returns what RAFIK says next."""
    patient = db.get_patient(call["patient_id"])
    lang = call["context"]["lang"]
    st = call["state"]
    text = (text or "").strip()
    call["transcript"].append({"who": "patient", "text": text, "ts": db.now_iso()})
    out: list[str] = []
    escalation = None
    # what Rafik asked last turn: a chat question (then "no" is an answer) and its answer board, if any
    st["answering_question"] = st.pop("open_question", False)
    st.pop("llm_board", None)

    # 1. Safety first, always.
    recent = [x["text"] for x in call["transcript"][-6:-1]]
    hit = safety.check(text, recent) if text else None
    if hit and _ask_before_crisis(call, st, hit):
        # The AI screen (not the patient's own words) suspects self-harm thoughts. Rafik asks
        # directly and kindly, as crisis lines do, instead of ending a call on a guess.
        # A yes, an unclear answer or any self-harm wording then gets the fixed crisis script.
        st["safety_asked"] = True
        st["before_safety"] = st["step"]
        st["step"] = "safety_ask"
        escalation = {"id": hit["id"], "label": hit["label"], "severity": "check", "layer": hit["layer"],
                      "script": "safety_question"}
        db.add_event(patient["id"], "flag", {"label": "Possible thoughts of self-harm (AI screen); asked directly",
                                             "severity": "clinician", "utterance": text, "layer": hit["layer"],
                                             "call_id": call["id"]},
                     rule_ids=[hit["id"]], source=f"call:{call['id']}")
        out = [companion.support_line(st, lang, "safety_ask")]
    elif st.get("step") == "safety_ask" and not hit:
        out = _after_safety_question(call, patient, text)
    elif st.get("step") == "safety_ask" and hit and hit["severity"] != "crisis" and companion.yes_no(text) == "no":
        out = _after_safety_question(call, patient, text)
    elif hit:
        escalation = {"id": hit["id"], "label": hit["label"], "severity": hit["severity"], "layer": hit["layer"],
                      "script": hit["script"]}
        out = _escalate(call, patient, text, hit)
        if st["step"] != "ended":
            # clinician-level flags: continue the call after the script
            if st["step"] == "ask_taken" and st["queue"]:
                med = _med(patient["plan"], st["queue"].pop(0))
                if med:
                    _log_dose(call, patient, med, "not_taken", {"reported": text})
                out += _next_med(call, patient)
            elif st["step"] in ("anything", "chat"):
                out.append(v(call, "bye", name=patient["display_name"].split()[0]))
                st["step"] = "ended"
    else:
        memory.learn_words(patient, text, call["id"])   # their everyday Tunisian words, never their sentence
        out = _dispatch(call, patient, text)
        if not call["state"].get("asked_back") and _has(normalize(text), ASK_BACK):
            call["state"]["asked_back"] = True
            out = [ASK_BACK_REPLY.get(lang, ASK_BACK_REPLY["en"])] + out
        if lang == "ar":
            out = memory.in_their_words(patient["id"], out)

    ended = st["step"] == "ended"
    if ended:
        call["status"] = "ended"
        call["ended_at"] = db.now_iso()
    spoken = _say(call, out)
    board = None if ended else boards.for_turn(call, patient, spoken, escalation)
    st.pop("answering_question", None)
    db.save_call(call)
    return {"say": spoken, "ended": ended, "escalation": escalation, "step": st["step"], "board": board}


def _dispatch(call: dict, patient: dict, text: str) -> list[str]:
    st, lang, plan = call["state"], call["context"]["lang"], patient["plan"]
    first = patient["display_name"].split()[0]
    step = st["step"]

    if step == "grief":
        return _grief(call, patient, text)
    if call["context"]["kind"] == "checkin" and companion.grieving(text):
        return _start_grief(call, patient, text)

    if step == "ask_taken":
        med = _med(plan, st["queue"][0])
        ans = classify_taken(text)
        if ans == "taken":
            _log_dose(call, patient, med, "taken")
            if med.get("is_insulin"):
                st["step"] = "ask_site"
                return [v(call, "taken_ok"), v(call, "ask_site")]
            st["queue"].pop(0)
            return [v(call, "taken_ok")] + _next_med(call, patient)
        if ans == "not_taken":
            _log_dose(call, patient, med, "not_taken")
            st["queue"].pop(0)
            out = [v(call, "not_taken", missed=rules.loc(med, "missed_dose_instruction", lang).rstrip("."))]
            if med.get("is_insulin"):
                db.add_event(patient["id"], "flag", {"label": "Insulin dose not taken", "severity": "clinician",
                                                     "utterance": text, "call_id": call["id"]},
                             rule_ids=["SAFE-INSULIN-SKIP-01"], source=f"call:{call['id']}")
            return out + _next_med(call, patient)
        if ans == "later":
            _log_dose(call, patient, med, "later")
            st["queue"].pop(0)
            return [v(call, "later")] + _next_med(call, patient)
        st["retries"] = st.get("retries", 0) + 1
        if st["retries"] >= 3:
            _log_dose(call, patient, med, "unclear", {"reported": text})
            st["queue"].pop(0)
            st["retries"] = 0
            return _next_med(call, patient)
        return [v(call, "unclear_taken", med=med["name"])]

    if step == "ask_site":
        med = _med(plan, st["queue"][0])
        sites = med.get("injection_sites") or []
        site = rules.match_site(text, sites)
        if not site:
            st["retries"] = st.get("retries", 0) + 1
            if st["retries"] < 2:
                return [v(call, "site_unclear", sites=", ".join(site_name(x, lang) for x in sites))]
            st["retries"] = 0
            st["queue"].pop(0)
            return _next_med(call, patient)
        last = db.last_event(patient["id"], "injection", lambda e: e["data"].get("med_id") == med["id"])
        last_site = last["data"]["site"] if last else None
        nxt = rules.next_injection_site(sites, site)
        same = last_site == site
        db.add_event(patient["id"], "injection", {"med_id": med["id"], "site": site, "previous_site": last_site,
                                                  "same_as_last": same, "suggested_next": nxt["next"], "call_id": call["id"]},
                     rule_ids=nxt["rule_ids"], source=f"call:{call['id']}")
        st["queue"].pop(0)
        st["retries"] = 0
        key = "site_same" if same else "site_logged"
        return [t(lang, key, site=site_name(site, lang), next=site_name(nxt["next"], lang))] + _next_med(call, patient)

    if step == "feeling":
        ex = extract_checkin(text)
        for k in SCORE_FIELDS:
            if ex.get(k) is not None:
                st["scores"][k] = ex[k]
        st["notes"] = [text[:200]]
        if ex.get("summary") and ex["summary"].strip() != text.strip():
            st["notes"].append(ex["summary"][:200])
        st["extracted_by"] = ex.get("extracted_by")
        if ex.get("question_for_doctor"):
            db.add_event(patient["id"], "note", {"kind": "question_for_doctor", "text": ex["question_for_doctor"],
                                                 "call_id": call["id"]}, source=f"call:{call['id']}")
        feeling = companion.strong_feeling(companion.read(text))
        if feeling and not st.get("supported"):
            return _start_support(call, patient, text, feeling, resume="checkin")
        # A simple positive answer does not need an immediate battery of symptom ratings.
        # Keep the patient's words in the check-in note and continue with an open day question.
        if _positive_checkin(text):
            st["day_asked"] = True
            st["step"] = "day"
            return [warm_ack(call, patient, text), v(call, "ask_day")]
        return [warm_ack(call, patient, text)] + _next_checkin_question(call, patient)

    if step and step.startswith("support"):
        return _support(call, patient, text, step)

    if step and step.startswith("score:"):
        field = step.split(":", 1)[1]
        score = parse_checkin_score(text)
        if score is not None and 0 <= score <= 10:
            st["scores"][field] = score
        else:
            st["scores"][field] = None
            st.setdefault("notes", []).append(f"{field}: {text[:200]}")
        st["retries"] = 0
        st.setdefault("asked", []).append(field)
        if field == "mood" and score is None and not st.get("supported"):
            feeling = companion.strong_feeling(companion.read(text))
            if feeling:
                return _start_support(call, patient, text, feeling, resume="checkin")
        lead = _score_reaction(call, patient, field, st["scores"].get(field))
        if score is None:
            lead = [warm_ack(call, patient, text)]
        first = patient["display_name"].split()[0]
        if field == "mood" and score is not None and score <= 3 and st.get("supported"):
            lead = [companion.support_line(st, lang, "mood_low", score=score, name=first)]
        elif field == "mood" and score is not None and score <= 3:
            return _start_support(call, patient, text, "low", resume="checkin",
                                  lead=[companion.support_line(st, lang, "mood_low", score=score, name=first)])
        return lead + _next_checkin_question(call, patient)

    if step == "day":
        st.setdefault("notes", []).append(text)
        ack = warm_ack(call, patient, text)
        return [ack] + _next_checkin_question(call, patient, after_day=True)

    if step == "glucose":
        g = rules.parse_glucose(text)
        if not g["found"]:
            n = normalize(text)
            if _has(n, NO):
                st["glucose_done"] = True
                return _finish_checkin(call, patient)
            st["retries"] = st.get("retries", 0) + 1
            if st["retries"] < 2:
                return [v(call, "ask_glucose")]
            st["glucose_done"] = True
            return _finish_checkin(call, patient)
        if g["needs_unit"]:
            st["pending_glucose"] = g["value"]
            st["step"] = "glucose_unit"
            return [v(call, "ask_glucose_unit", value=_fmt(g["value"]))]
        return _log_glucose(call, patient, g, text)

    if step == "glucose_unit":
        pend = st.pop("pending_glucose", None)
        g = rules.parse_glucose(f"{pend} {text}")
        if not g["found"] or g["needs_unit"]:
            # Never log a reading without a unit (GLU-UNIT-01)
            db.add_event(patient["id"], "note", {"kind": "glucose_unit_missing", "text": f"Reading {pend} reported without unit; not logged",
                                                 "call_id": call["id"]}, rule_ids=["GLU-UNIT-01"], source=f"call:{call['id']}")
            st["glucose_done"] = True
            return _finish_checkin(call, patient)
        return _log_glucose(call, patient, g, f"{pend} {text}")

    if step == "lunch_plan":
        items = extract_foods_from_speech(text)
        known = [i for i in items if i.get("food_id") != "unknown"]
        if not known:
            st["step"] = "anything"
            return [v(call, "lunch_unknown"), v(call, "ask_anything")]
        ev = rules.evaluate_meal(known, plan, lang)
        db.add_event(patient["id"], "meal", {"source": "call", "said": text, "items": ev["items"], "totals": ev["totals"],
                                             "findings": ev["findings"], "planned": True, "call_id": call["id"]},
                     rule_ids=ev["rule_ids"], source=f"call:{call['id']}")
        msgs = [f["message"] for f in ev["findings"] if f["level"] in ("over", "under")][:2]
        if not msgs:
            msgs = [f["message"] for f in ev["findings"] if f["level"] == "ok"][:1]
        out = [warm_ack(call, patient, text)]
        if msgs:
            out.append(v(call, "according") + " ".join(msgs))
        st["step"] = "anything"
        return out + [v(call, "lunch_photo"), v(call, "ask_anything")]

    if step in ("anything", "chat"):
        n = normalize(text)
        # "That's all" or "bye" always ends the call. A bare "no" or "nothing" ends it only when it answers
        # "anything else?", not when it answers Rafik's own question (a "No" tapped on a yes/no board).
        ending = ["that's all", "c'est tout", "bye", "au revoir", "beslema", "saha",
                  "la merci", "la y3aychek", "la ya3tik saha", "kahaw", "hedha lkol", "barra", "bslema",
                  "بسلامة", "يعطيك الصحة", "كهو", "هذا الكل", "مع السلامة"]
        if not st.get("answering_question"):
            ending = NO + ["nothing", "rien"] + ending
        if not text or (_has(n, ending) and len(n.split()) <= 4):
            st["step"] = "ended"
            return [_bye(call, first)]
        feeling = companion.strong_feeling(companion.read(text))
        if feeling and not st.get("supported"):
            db.add_event(patient["id"], "note", {"kind": "shared", "text": text[:300], "call_id": call["id"]},
                         source=f"call:{call['id']}")
            return _start_support(call, patient, text, feeling, resume="chat")
        q = _offline_question(text)
        if q:
            db.add_event(patient["id"], "note", {"kind": "question_for_doctor", "text": q, "call_id": call["id"]},
                         source=f"call:{call['id']}")
        else:
            db.add_event(patient["id"], "note", {"kind": "shared", "text": text[:300], "call_id": call["id"]},
                         source=f"call:{call['id']}")
        st["chat_turns"] += 1
        reply = v(call, "question_for_doctor") if q and not llm.available() else chat_reply(call, patient, text)
        if st["chat_turns"] >= 12:
            st["step"] = "ended"
            return [reply, _bye(call, first)]
        st["step"] = "chat"
        return [reply]

    st["step"] = "ended"
    return [v(call, "bye", name=first)]


def _bye(call: dict, first: str) -> str:
    extra = companion.goodbye_extra(call.get("state"), call["context"]["lang"])
    bye = v(call, "bye", name=first)
    return f"{bye} {extra}" if extra else bye


MEMORY = {
    "en": {"mood": ["Last time we talked you were feeling a bit low, and I've been thinking about you."],
           "sleep": ["Last time you told me you hadn't slept well. I hope the nights have been kinder."],
           "fatigue": ["Last time you were really tired, so I wanted to see how you're holding up."],
           "pain": ["Last time the stiffness was bothering you a lot."],
           "good": ["Last time you sounded in good spirits, I hope that's still the case."],
           "stage": ["Today a new stage of your taper starts, so I wanted to hear how you're doing."]},
    "fr": {"mood": ["La dernière fois, vous aviez un peu le moral à zéro, et j'ai pensé à vous."],
           "sleep": ["La dernière fois, vous aviez mal dormi. J'espère que les nuits sont meilleures."],
           "fatigue": ["La dernière fois, vous étiez très fatigué, alors je voulais prendre de vos nouvelles."],
           "pain": ["La dernière fois, la raideur vous gênait beaucoup."],
           "good": ["La dernière fois, vous aviez bon moral, j'espère que ça continue."],
           "stage": ["Aujourd'hui commence une nouvelle étape de votre diminution, je voulais savoir comment vous allez."]},
    "ar": {"mood": ["آخر مرة حكينا كان خاطرك شوية مقلوق، وبقيت نخمّم فيك."],
           "sleep": ["آخر مرة قلتلي ما رقدتش مليح. إن شاء الله الليالي ولّات خير."],
           "fatigue": ["آخر مرة كان عندك تعب برشا، حبيت نطمّن عليك."],
           "pain": ["آخر مرة التيبّس كان مقلقك برشا."],
           "good": ["آخر مرة كان المورال متاعك لاباس، إن شاء الله مازال هكاكة."],
           "stage": ["اليوم تبدا مرحلة جديدة في التنقيص متاع الدوا، حبيت نعرف شنيّة أحوالك."]},
}


def _memory_opener(call: dict, patient: dict) -> list[str]:
    """One line that shows Rafik remembers the last conversation, or today's milestone."""
    lang, st = call["context"]["lang"], call["state"]
    mem = MEMORY.get(lang) or MEMORY["en"]
    on = date.fromisoformat(call["context"]["date"])
    for m in (patient.get("plan") or {}).get("medications", []):
        d = rules.dose_for(m, on)
        if d.get("taper") and d["taper"].get("is_first_day") and d["taper"]["stage_number"] > 1:
            return [companion.pick(st, "mem:stage", mem["stage"])]
    last = db.last_event(patient["id"], "symptom")
    if not last:
        return []
    dd = last["data"]
    if dd.get("mood") is not None and dd["mood"] <= 4:
        key = "mood"
    elif dd.get("sleep") is not None and dd["sleep"] <= 4:
        key = "sleep"
    elif dd.get("fatigue") is not None and dd["fatigue"] >= 7:
        key = "fatigue"
    elif dd.get("pain") is not None and dd["pain"] >= 7:
        key = "pain"
    elif dd.get("mood") is not None and dd["mood"] >= 7:
        key = "good"
    else:
        return []
    return [companion.pick(st, f"mem:{key}", mem[key])]


SCORE_REACT = {
    "en": {"fatigue_high": ["That's a lot of tiredness.", "Oof, that's tired.", "That's a heavy-tired day."],
           "fatigue_low": ["Good, some energy today.", "Nice, that's not bad at all."],
           "pain_high": ["I'm sorry, that's a lot of discomfort. I've noted it.", "That sounds sore. It's written down for your doctor."],
           "pain_low": ["Good, the joints are behaving a bit."],
           "mood_high": ["Lovely, I'm happy to hear that.", "That's a good number!", "Wonderful."],
           "mood_mid": ["Alright, a middle kind of day."],
           "sleep_low": ["A rough night, then. I'm sorry.", "Not much rest. Let's take today gently."],
           "sleep_high": ["Good sleep is gold.", "Lovely, a proper night's rest."]},
    "fr": {"fatigue_high": ["C'est beaucoup de fatigue."], "fatigue_low": ["Bien, un peu d'énergie aujourd'hui."],
           "pain_high": ["Je suis désolé, c'est beaucoup. Je l'ai noté."], "pain_low": ["Bien, les articulations sont plus calmes."],
           "mood_high": ["Super, ça me fait plaisir."], "mood_mid": ["D'accord, une journée moyenne."],
           "sleep_low": ["Une nuit difficile, alors. Je suis désolé."], "sleep_high": ["Bien dormir, c'est précieux."]},
    "ar": {"fatigue_high": ["هذا تعب كبير.", "يا ساتر، تعب برشا."], "fatigue_low": ["باهي، فما شوية جهد اليوم."],
           "pain_high": ["سامحني، هذي وجيعة برشا. سجّلتها.", "يظهر يوجع. كتبتو للطبيب متاعك."], "pain_low": ["باهي، المفاصل مرتاحة شوية."],
           "mood_high": ["فرّحتني، يعطيك الصحة.", "نمرة باهية!"], "mood_mid": ["باهي، نهار بين وبين."],
           "sleep_low": ["ليلة صعيبة ماللا. سامحني.", "ما رتحتش برشا. نمشيو اليوم بشوية بشوية."],
           "sleep_high": ["النوم الباهي ذهب.", "مزيان، ليلة راحة كاملة."]},
}


def _score_reaction(call: dict, patient: dict, field: str, val) -> list[str]:
    """A short human reaction to a number, now and then (not after every single answer)."""
    if val is None:
        return []
    st, lang = call["state"], call["context"]["lang"]
    table = SCORE_REACT.get(lang) or SCORE_REACT["en"]
    key = None
    if field == "fatigue":
        key = "fatigue_high" if val >= 7 else "fatigue_low" if val <= 3 else None
    elif field == "pain":
        key = "pain_high" if val >= 7 else "pain_low" if val <= 2 else None
    elif field == "mood":
        key = "mood_high" if val >= 7 else "mood_mid" if val <= 6 else None
    elif field == "sleep":
        key = "sleep_low" if val <= 4 else "sleep_high" if val >= 8 else None
    if not key:
        return []
    st["reactions"] = st.get("reactions", 0) + 1
    if key.endswith("_high") and field in ("fatigue", "pain") or key == "sleep_low" or st["reactions"] % 2 == 1:
        return [companion.pick(st, f"sr:{key}", table[key])]
    return []


def _start_support(call: dict, patient: dict, text: str, feeling: str, resume: str, lead: list[str] | None = None) -> list[str]:
    """Rafik slows down: validates, reflects, and asks what's weighing on them."""
    st, lang = call["state"], call["context"]["lang"]
    st["supported"] = True
    st["support_feeling"] = feeling
    st["resume"] = resume
    st["step"] = "support_listen"
    first = patient["display_name"].split()[0]
    db.add_event(patient["id"], "note", {"kind": "wellbeing", "feeling": feeling, "text": text[:300], "call_id": call["id"]},
                 source=f"call:{call['id']}")
    follow = companion.follow_table(lang)[feeling]
    if lead is None:
        if llm.available():
            lead = [warm_ack(call, patient, text)]
        else:
            lines = companion.reply(text, lang, first, _conds(patient), st, ask=False)
            lead = [" ".join(lines[:3])]
    return lead + [companion.pick(st, f"f:{feeling}", follow)]


def _start_grief(call: dict, patient: dict, text: str) -> list[str]:
    """A family member died: the check-in questions stop for this call and Rafik only listens."""
    st, lang = call["state"], call["context"]["lang"]
    st["step"] = "grief"
    st["grief_turns"] = 0
    st.setdefault("notes", []).append(text)
    db.add_event(patient["id"], "note", {"kind": "grief", "text": text[:300], "call_id": call["id"]},
                 source=f"call:{call['id']}")
    return [companion.support_line(st, lang, "grief_open", name=patient["display_name"].split()[0])]


def _grief(call: dict, patient: dict, text: str) -> list[str]:
    st, lang = call["state"], call["context"]["lang"]
    first = patient["display_name"].split()[0]
    n = normalize(text)
    st["grief_turns"] = st.get("grief_turns", 0) + 1
    done = not text or (_has(n, NO + ["nothing", "rien", "that's all", "c'est tout", "bye", "au revoir", "beslema", "saha"])
                        and len(n.split()) <= 4)
    if text:
        st.setdefault("notes", []).append(text)
    if done or st["grief_turns"] >= 5:
        if call["context"]["kind"] == "checkin":
            _save_checkin(call, patient)   # keep whatever scores were given before the news
        st["step"] = "ended"
        return [companion.support_line(st, lang, "grief_close", name=first)]
    lead = [warm_ack(call, patient, text)] if llm.available() else []
    return lead + [companion.support_line(st, lang, "grief_listen")]


def _resume(call: dict, patient: dict) -> list[str]:
    st = call["state"]
    if st.get("resume") == "checkin":
        return _next_checkin_question(call, patient)
    st["step"] = "chat"
    return [v(call, "ask_anything")]


def _support(call: dict, patient: dict, text: str, step: str) -> list[str]:
    st, lang = call["state"], call["context"]["lang"]
    feeling = st.get("support_feeling", "low")
    if step == "support_listen":
        st.setdefault("notes", []).append(text)
        db.add_event(patient["id"], "note", {"kind": "shared", "text": text[:300], "call_id": call["id"]},
                     source=f"call:{call['id']}")
        offer_key, ex_key = companion.offer_for(feeling)
        st["exercise"] = ex_key
        st["step"] = "support_offer"
        if llm.available():
            lead = warm_ack(call, patient, text)
        else:
            lines = companion.reply(text, lang, patient["display_name"].split()[0], _conds(patient), st, ask=False)
            lead = " ".join(lines[:2])
        return [lead, companion.support_line(st, lang, offer_key)]
    if step == "support_offer":
        if companion.yes_no(text) == "yes":
            st["step"] = "support_after"
            return companion.support_lines(lang, st.get("exercise", "breath"))
        return [companion.support_line(st, lang, "declined")] + _resume(call, patient)
    # support_after: how do they feel after the exercise?
    if companion.feels_better(text):
        return [companion.support_line(st, lang, "better")] + _resume(call, patient)
    db.add_event(patient["id"], "flag", {"label": "Patient feeling low; emotional support offered on the call",
                                         "severity": "clinician", "utterance": text[:300], "call_id": call["id"]},
                 source=f"call:{call['id']}")
    return [companion.support_line(st, lang, "still_bad"), companion.support_line(st, lang, "care_team")] + _resume(call, patient)


def _ask_before_crisis(call: dict, st: dict, hit: dict) -> bool:
    return (hit["id"] == "SAFE-SUICIDE-01" and hit["layer"] == "classifier" and len(hit.get("all", [])) == 1
            and not st.get("safety_asked"))


def _after_safety_question(call: dict, patient: dict, text: str) -> list[str]:
    """Answer to 'are you having thoughts of hurting yourself?'. Anything but a clear no gets the crisis script."""
    st, lang = call["state"], call["context"]["lang"]
    if companion.yes_no(text) != "no":
        hit = next(c for c in rules.rules()["safety"]["categories"] if c["id"] == "SAFE-SUICIDE-01")
        st["step"] = "ended"
        db.add_event(patient["id"], "flag", {"label": hit["label"], "severity": "crisis", "utterance": text,
                                             "layer": "asked", "call_id": call["id"], "script": "crisis"},
                     rule_ids=[hit["id"]], source=f"call:{call['id']}")
        return [safety.script_text("crisis", lang, patient["plan"])]
    st["step"] = st.pop("before_safety", None) or "chat"
    out = [companion.support_line(st, lang, "safety_no")]
    if not st.get("supported"):
        st["supported"] = True
        st["support_feeling"] = "low"
        st["resume"] = "checkin" if call["context"]["kind"] == "checkin" and st["step"] not in ("anything", "chat") else "chat"
        st["step"] = "support_listen"
        follow = (companion.FR_FOLLOW if lang == "fr" else companion.EN_FOLLOW)["low"]
        return out + [companion.pick(st, "f:low", follow)]
    return out + _dispatch_prompt(call, patient)


def _dispatch_prompt(call: dict, patient: dict) -> list[str]:
    """Re-ask whatever Rafik was asking before the safety question."""
    st = call["state"]
    step = st["step"] or ""
    if step.startswith("score:"):
        return [v(call, f"ask_{step.split(':', 1)[1]}")]
    if step == "day":
        return [v(call, "ask_day")]
    if step == "glucose":
        return [v(call, "ask_glucose")]
    if step == "grief":
        return [companion.support_line(st, call["context"]["lang"], "grief_listen")]
    if step == "ask_taken" and st.get("queue"):
        return [v(call, "ask_taken")]
    return [v(call, "ask_anything")]


def _wanted_scores(patient: dict) -> list[str]:
    conds = (patient.get("plan") or {}).get("conditions", [])
    fields = ["fatigue"]
    if "steroid_taper" in conds or "general" in conds:
        fields.append("pain")
    fields += ["mood", "sleep"]
    return fields


def _next_checkin_question(call: dict, patient: dict, after_day: bool = False) -> list[str]:
    st, lang = call["state"], call["context"]["lang"]
    if not after_day:
        for f in _wanted_scores(patient):
            if st["scores"].get(f) is None and f not in st.get("asked", []):
                st["step"] = f"score:{f}"
                return [v(call, f"ask_{f}")]
        if not st.get("day_asked"):
            st["day_asked"] = True
            st["step"] = "day"
            return [v(call, "ask_day")]
    g = (patient.get("plan") or {}).get("glucose") or {}
    if g.get("monitoring") and not st.get("glucose_done"):
        st["step"] = "glucose"
        return [v(call, "ask_glucose")]
    return _finish_checkin(call, patient)


def _log_glucose(call, patient, g, text) -> list[str]:
    st, lang = call["state"], call["context"]["lang"]
    ev = rules.evaluate_glucose(g["mg_dl"], patient["plan"])
    db.add_event(patient["id"], "glucose", {"value": g["value"], "unit": g["unit"], "mg_dl": g["mg_dl"],
                                            "context": g.get("context"), "level": ev["level"], "said": text,
                                            "call_id": call["id"]},
                 rule_ids=ev["rule_ids"] + ["GLU-UNIT-01"], source=f"call:{call['id']}")
    st["glucose_done"] = True
    out = [v(call, "glucose_logged", value=_fmt(g["value"]), unit=g["unit"])]
    if ev["level"].startswith("hypo"):
        db.add_event(patient["id"], "flag", {"label": f"Low glucose reading {g['mg_dl']} mg/dL", "severity": "urgent",
                                             "call_id": call["id"]}, rule_ids=ev["rule_ids"], source=f"call:{call['id']}")
        out += [v(call, "glucose_low"), safety.script_text("urgent_hypo", lang, patient["plan"])]
        st["step"] = "ended"
        _save_checkin(call, patient)
        return out
    if ev["level"] == "high":
        db.add_event(patient["id"], "flag", {"label": f"High glucose reading {g['mg_dl']} mg/dL", "severity": "clinician",
                                             "call_id": call["id"]}, rule_ids=ev["rule_ids"], source=f"call:{call['id']}")
        out.append(v(call, "glucose_high"))
    return out + _finish_checkin(call, patient)


def _save_checkin(call, patient):
    st = call["state"]
    if st.get("checkin_saved"):
        return
    st["checkin_saved"] = True
    data = {k: st["scores"].get(k) for k in _wanted_scores(patient)}
    data["notes"] = " | ".join(n for n in st.get("notes", []) if n)[:600]
    data["extracted_by"] = st.get("extracted_by")
    data["call_id"] = call["id"]
    db.add_event(patient["id"], "symptom", data, source=f"call:{call['id']}")


def _finish_checkin(call, patient) -> list[str]:
    _save_checkin(call, patient)
    call["state"]["step"] = "anything"
    return [v(call, "ask_anything")]


def _remember(call: dict, patient: dict) -> None:
    """Extract non-clinical memories once, after the call. Never blocks safety."""
    st = call.get("state") or {}
    if st.get("memory_done"):
        return
    st["memory_done"] = True
    try:
        memory.extract(call, patient)
    except Exception:  # noqa: BLE001
        log.exception("memory extraction failed")


def end_call(call: dict, reason: str = "hangup") -> None:
    patient = db.get_patient(call["patient_id"])
    if call["status"] in ("ended", "missed"):
        if patient:
            _remember(call, patient)
        return
    st = call.get("state") or {}
    if call["context"]["kind"] == "checkin" and st.get("scores") is not None and patient:
        _save_checkin(call, patient)
    if call["context"]["kind"] == "pill" and patient:
        for mid in st.get("queue", []):
            med = _med(patient["plan"], mid)
            if med:
                _log_dose(call, patient, med, "unconfirmed", {"reason": reason})
    call["status"] = "ended"
    call["ended_at"] = db.now_iso()
    if patient:
        _remember(call, patient)
    db.save_call(call)


def mark_missed(call: dict) -> None:
    patient = db.get_patient(call["patient_id"])
    call["status"] = "missed"
    call["ended_at"] = db.now_iso()
    db.save_call(call)
    db.add_event(call["patient_id"], "call", {"kind": call["context"]["kind"], "status": "no_answer", "call_id": call["id"]},
                 source=f"call:{call['id']}")
    if call["context"]["kind"] == "pill" and patient:
        for mid in call["context"].get("med_ids", []):
            med = _med(patient["plan"], mid)
            if med:
                _log_dose(call, patient, med, "no_answer")
