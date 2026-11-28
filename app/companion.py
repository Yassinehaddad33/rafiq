"""Rafik's conversational side: varied wording, listening, and emotional support.

Everything here is offline and deterministic enough to test, but varied enough
that two calls never sound the same. It never says anything medical: no doses,
no diagnoses, no "it's nothing". It notices how the patient feels, reflects
their own words back, connects it to what living with their condition is like,
and offers small, well-known calming techniques (slow breathing, grounding,
noticing one good thing). Safety scripts live in safety.py and always win:
every utterance is screened there before it reaches this module.
"""
from __future__ import annotations

import random
import re

from .rules import normalize

# --------------------------------------------------------------------------
# Picking a line without repeating ourselves
# --------------------------------------------------------------------------


def pick(state: dict | None, key: str, options: list[str], **kw) -> str:
    """Choose one of `options`, never the same one twice in a row within a call."""
    if not options:
        return ""
    if state is None:
        return random.choice(options).format(**kw)
    used = state.setdefault("used", {})
    seen = used.get(key, [])
    fresh = [i for i in range(len(options)) if i not in seen]
    if not fresh:
        seen = seen[-1:] if len(options) > 1 else []
        fresh = [i for i in range(len(options)) if i not in seen]
    i = random.choice(fresh)
    used[key] = (seen + [i])[-len(options):]
    return options[i].format(**kw)


# --------------------------------------------------------------------------
# Reading feelings and topics
# --------------------------------------------------------------------------
LEX = {
    "lonely": ["lonely", "alone", "by myself", "nobody", "no one calls", "no one visits", "isolated", "miss my", "i miss", "miss her", "miss him", "miss them", "so quiet", "empty house", "seul",
               "seule", "personne ne", "isole", "isolee", "wa7di", "wahdi", "wa7dy"],
    "low": ["sad", "feeling down", "feel down", "bit down", "so down", "been down", "i'm down", "really down", "pretty down", "quite down", "kinda down", "a little down", "depressed", "unhappy", "miserable", "crying", "cried", "bad day", "awful", "terrible",
            "fed up", "sick of", "tired of this", "feel heavy", "hard day", "rough day", "not myself", "upset", "hopeless day",
            "triste", "deprime", "deprimee", "pas le moral", "cafard", "marre", "ras le bol", "pleure", "pleurer",
            "mdhaye9", "mdhayeq", "mdhay9", "ma7zoun", "mahzoun", "mqalle9"],
    "anxious": ["worried", "worry", "anxious", "nervous", "scared", "afraid", "panic", "overwhelmed", "on edge",
                "stress", "stressed", "tense", "inquiet", "inquiete", "angoisse", "angoissee", "stresse", "stressee",
                "peur", "m9ala9", "mqala9", "khayef", "5ayef", "khayfa"],
    "angry": ["angry", "annoyed", "frustrated", "irritated", "furious", "irritable", "snapped", "enerve", "enervee",
              "en colere", "agace", "agacee", "ma9hour", "mte9le9"],
    "sleep_bad": ["couldn't sleep", "could not sleep", "didn't sleep", "did not sleep", "slept badly", "slept bad",
                  "bad night", "insomnia", "woke up at", "kept waking", "nightmare", "mal dormi", "pas dormi",
                  "insomnie", "ma r9adtech", "ma rgadtech"],
    "tired": ["tired", "exhausted", "no energy", "drained", "worn out", "weak", "fatigue", "fatiguee", "epuise",
              "epuisee", "creve", "crevee", "ta3ban", "t3ab", "ta3bana"],
    "pain": ["pain", "hurt", "hurts", "ache", "aching", "stiff", "sore", "douleur", "j'ai mal", "raide", "youja3ni",
             "yewja3ni"],
    "diet": ["sweets", "cake", "dessert", "sugary", "makroudh", "baklawa", "bambalouni", "zlabia", "gateau", "gateaux",
             "sucreries", "bonbon", "can't eat", "cannot eat", "not allowed to eat", "miss eating", "diet"],
    "appetite": ["hungry all", "always hungry", "appetite", "gained weight", "weight gain", "putting on weight",
                 "faim tout", "toujours faim", "appetit", "grossi", "pris du poids"],
    "moody": ["mood swings", "emotional", "moody", "up and down", "sautes d'humeur", "a fleur de peau"],
    "family": ["daughter", "son", "grandchild", "grandchildren", "grandson", "granddaughter", "husband", "wife",
               "kids", "children", "family", "mother", "father", "sister", "brother", "fille", "fils", "petits-enfants",
               "petit-fils", "petite-fille", "mari", "femme", "famille", "mere", "pere", "soeur", "frere", "bent",
               "weld", "omi", "bouya", "3a2ilti"],
    "activity": ["walk", "walked", "market", "souk", "garden", "gardening", "beach", "mosque", "prayer", "gym",
                 "swim", "marche", "jardin", "plage", "mosquee", "priere", "sport"],
    "food": ["couscous", "lunch", "dinner", "breakfast", "cooking", "cooked", "ojja", "brik", "lablabi", "mloukhia",
             "tea", "coffee", "dejeuner", "diner", "cuisine", "cafe", "chorba"],
    "work": ["work", "worked", "working", "from home", "office", "job", "boss", "meeting", "deadline", "travail", "bureau", "reunion", "khedma"],
    "football": ["football", "match", "esperance", "club africain", "etoile", "css", "foot", "game last night"],
    "weather": ["hot", "heat", "rain", "raining", "cold", "weather", "sunny", "wind", "chaud", "chaleur", "pluie",
                "froid", "soleil", "s5ana", "skhana"],
    "good": ["good", "great", "well", "better", "happy", "lovely", "wonderful", "nice day", "excellent", "amazing",
             "bien", "super", "mieux", "content", "contente", "mriguel", "behi", "top"],
    "okay": ["fine", "okay", "ok", "not bad", "alright", "all right", "so so", "ca va", "labes", "hamdoulah",
             "alhamdulillah", "el hamdoulah", "normal"],
}
NEG_GOOD = ["not good", "not great", "not well", "not so good", "not too good", "not okay", "not ok", "not fine",
            "don't feel well", "not feeling well", "don't feel good", "not feeling good", "not feeling great",
            "pas bien", "pas super", "pas terrible", "pas top", "mouch labes", "mech labes", "mouch behi", "so so", "meh",
            "could be better", "bof"]
NEG_OKAY = ["not fine", "not okay", "not ok", "not alright", "mouch labes", "mech labes"]
STRONG = ["lonely", "low", "anxious", "angry"]
ORDER = ["lonely", "low", "anxious", "angry", "moody", "sleep_bad", "tired", "pain", "diet", "appetite", "mild_low",
         "football", "activity", "food", "family", "work", "weather", "good", "okay"]

# Derja emotional keywords (Tunisian Arabic, Latin script)
DERJA_LEX = {
    "lonely": ["wahdi", "wa7di", "isolation", "wahd", "seul", "seule", "alone", "isolated", "seul(e)"],
    "low": ["s5an", "21bayech nhar", "disappointed", "fed up", "ras le bol", "tired", "fed up", "mcharr3", "m3asse9"],
    "anxious": ["stressed", "angoisse", "angoissee", "on edge", "m9ala9", "mqala9", "scared", "afraid", "panik"],
    "angry": ["en colere", "agace", "agacee", "frustrated", "ma9hour", "mte9le9", "annoyed", "irritable"],
    "sleep_bad": ["mal dormi", "ma r9adtech", "ma rgadtech", "insomnia", "woke up at", "kept waking"],
    "tired": ["fatigue", "epuise", "crevee", "ta3ban", "t3ab", "worn out", "drained"],
    "pain": ["raide", "youja3ni", "yewja3ni", "douleur", "j'ai mal", "stiff"],
    "good": ["marrifach", "9a9", "super", "bien", "marrant"],
    "okay": ["ca va", "labes", "hamdoulah", "el hamdoulah", "normal", "al hamdoulah"],
}

# Derja emotional valence keywords (Tunisian Arabic, Latin script)
DERJA = {
    "lonely": ["wahdi", "wa7di", "isolation", "wahd", "seul", "seule", "alone", "isolated", "seul(e)"],
    "low": ["s5an", "21bayech nhar", "disappointed", "fed up", "ras le bol", "tired", "fed up", "mcharr3", "m3asse9"],
    "anxious": ["stressed", "angoisse", "angoissee", "on edge", "m9ala9", "mqala9", "scared", "afraid", "panik"],
    "angry": ["en colere", "agace", "agacee", "frustrated", "ma9hour", "mte9le9", "annoyed", "irritable"],
    "sleep_bad": ["mal dormi", "ma r9adtech", "ma rgadtech", "insomnia", "woke up at", "kept waking"],
    "tired": ["fatigue", "epuise", "crevee", "ta3ban", "t3ab", "worn out", "drained"],
    "pain": ["raide", "youja3ni", "yewja3ni", "douleur", "j'ai mal", "stiff"],
    "good": ["marrifach", "9a9", "super", "bien", "marrant"],
    "okay": ["ca va", "labes", "hamdoulah", "el hamdoulah", "normal", "al hamdoulah"],
}


def _has(n: str, phrase: str) -> bool:
    p = normalize(phrase)
    return re.search(rf"(?<![a-z0-9']){re.escape(p.strip())}(?![a-z0-9])", n) is not None


def read(text: str) -> list[str]:
    """Feelings and topics in what the patient said, most important first."""
    n = normalize(text or "")
    tags = {tag for tag, words in LEX.items() if any(_has(n, w) for w in words)}
    if any(_has(n, w) for w in NEG_GOOD):
        tags.discard("good")
        tags.add("mild_low")
    if any(_has(n, w) for w in NEG_OKAY) or "mild_low" in tags:
        tags.discard("okay")
    if tags & {"lonely", "low", "anxious", "angry", "tired", "pain", "sleep_bad"}:
        tags.discard("good")
        tags.discard("okay")
    return [t for t in ORDER if t in tags]


def strong_feeling(tags: list[str]) -> str | None:
    return next((t for t in tags if t in STRONG), None)


SWAPS = [(r"\bi am\b", "you are"), (r"\bi'm\b", "you're"), (r"\bi was\b", "you were"), (r"\bi've\b", "you've"),
         (r"\bi\b", "you"), (r"\bmy\b", "your"), (r"\bme\b", "you"), (r"\bmyself\b", "yourself"), (r"\bmine\b", "yours"),
         (r"\bwe\b", "you"), (r"\bour\b", "your")]


def reflect(text: str) -> str | None:
    """Echo the patient's reason back to them: 'because my son moved away' -> 'because your son moved away'."""
    m = re.search(r"\b(because|since|after|ever since)\b\s+(.+)", text or "", re.I)
    if not m:
        return None
    clause = re.split(r"[.!?;]", m.group(2))[0].strip()
    if not clause or len(clause.split()) > 12:
        return None
    out = clause
    for a, b in SWAPS:
        out = re.sub(a, b, out, flags=re.I)
    return f"{m.group(1).lower()} {out}"


# --------------------------------------------------------------------------
# What Rafik says
# --------------------------------------------------------------------------
EN = {
    "lonely": ["Feeling alone can be really heavy, {name}. I'm glad you told me.",
               "That sounds lonely, and I'm sorry. You're not bothering me at all by saying it.",
               "Missing people hurts. Thank you for trusting me with that."],
    "low": ["I'm sorry it's a hard day, {name}. It's okay to not feel okay.",
            "That sounds heavy. Thank you for telling me honestly.",
            "I can hear that today is tough. I'm right here with you."],
    "anxious": ["That sounds stressful, {name}. Worry can sit on your chest all day.",
                "I can hear the worry in that. It makes sense to feel that way.",
                "Feeling on edge is exhausting. Let's slow down together for a moment."],
    "angry": ["That sounds really frustrating. You have every right to feel annoyed.",
              "I'd be frustrated too, honestly. Thank you for letting it out.",
              "It's alright to be fed up sometimes. Better to say it than keep it inside."],
    "moody": ["Feeling up and down is tiring. Thank you for noticing it and telling me."],
    "sleep_bad": ["A bad night makes everything feel harder the next day. I'm sorry.",
                  "Poor sleep really drags on you. Let's take today gently.",
                  "Oh, nights like that are rough. I've written it down."],
    "tired": ["Being that tired is hard, {name}. Go easy on yourself today.",
              "That kind of tiredness is real. Thank you for telling me.",
              "Low energy days happen. You don't have to do everything today."],
    "pain": ["I'm sorry you're hurting. I've noted it so your care team knows.",
             "Pain wears you down. Thank you for telling me about it.",
             "That sounds uncomfortable. I've written it down for your doctor."],
    "diet": ["It's hard to watch others enjoy sweets you love. That feeling is very human.",
             "Food is family and celebration here, so saying no can feel unfair sometimes."],
    "appetite": ["Feeling hungrier or noticing your weight change can be frustrating. I've noted it for your doctor."],
    "mild_low": ["Not your best day, then. Thanks for being honest with me.",
                 "Alright, a bit of an off day. I'm listening.",
                 "Hmm, I'm sorry it's not a great one."],
    "family": ["Family really matters, doesn't it?", "That's lovely to hear about your family.",
               "It sounds like your family is close to your heart."],
    "activity": ["That's good to hear, getting out does a lot for the mind.",
                 "Oh nice, a bit of movement and fresh air.", "I like hearing that you got out a little."],
    "food": ["Mmm, that sounds good.", "Ah, now you're making me hungry.", "That sounds like a proper home meal."],
    "football": ["Ah, football! Every match is a little drama, isn't it?",
                 "I hope the result made you happy at least."],
    "work": ["Work can take a lot out of you.", "That sounds like a full day of work.",
             "A busy day, then. I hope you got a moment to breathe."],
    "weather": ["The weather really changes the mood of a day, doesn't it?", "Ah, the weather in Tunisia keeps us guessing."],
    "good": ["I'm really glad to hear that, {name}.", "That's lovely, it makes me happy to hear it.",
             "Good! That's the kind of news I like.", "Wonderful, I love hearing that."],
    "okay": ["Okay, good to hear.", "Alright, a steady day then.", "Good, I'm glad things are calm.", "Okay, thank you, {name}."],
    "default": ["Ah, I see.", "Oh, that's nice.", "Mm, I hear you.", "Thanks for telling me, {name}.", "Really? Tell me.",
                "I like hearing about your day."],
}
AR = {
    "lonely": ["Ana wahdi, {name}. C'est lourd, mais merci m3andich l3talik.",
                "Alone hurts. Thank you for trusting me with that."],
    "low": ["Ana s5an, {name}. C'est okay de ne pas aller bien.",
            "I hear you. It's heavy today. Merci m3andich l'honnêteté."],
    "anxious": ["Zew9et, {name}. L'inquiétude s'assied sur votre poitrine toute la journée.",
                "I can hear the worry in that. It makes sense to feel that way."],
    "angry": ["Z8al, {name}. Vous avez le droit d'être frustré.",
              "I'd be frustrated too, honestly. Thank you for letting it out."],
    "moody": ["A7la l7wa, {name}. C'est fatigant d'avoir le moral en dents de scie. Merci m3andich l'7dar."],
    "sleep_bad": ["Nuit mauvaise, {name}. C'est plus dur le lendemain. Je suis désolé.",
                  "Poor sleep really drags on you. Let's take today gently."],
    "tired": ["7a9et 3la, {name}. Ménagez-vous aujourd'hui.",
              "That kind of tiredness is real. Thank you for telling me."],
    "pain": ["Z3jit, {name}. Je l'ai noté pour votre équipe soignante.",
             "Pain wears you down. Thank you for telling me about it."],
    "diet": ["C'est dur de voir les autres profiter des sucreries que vous aimez. C'est très humain."],
    "appetite": ["Avoir plus faim ou remarquer votre poids qui change peut être frustrant. Je l'ai noté pour votre médecin."],
    "mild_low": ["Pas votre meilleure journée, alors. Merci d'être honnête.",
                 "Alright, a bit of an off day. I'm listening."],
    "family": ["La famille, c'est précieux, {name}.", "That's lovely to hear about your family."],
    "activity": ["C'est bon à entendre, sortir fait beaucoup pour l'esprit."],
    "food": ["Mmm, ça a l'air bon, {name}."],
    "football": ["Ah, football! Every match is a little drama, isn't it?"],
    "work": ["Le travail peut really vous épuiser, {name}.",
             "That sounds like a full day of work."],
    "weather": ["Le temps changes l'humeur d'une journée, {name}.",
                "Ah, the weather in Tunisia keeps us guessing."],
    "good": ["I'm really glad to hear that, {name}.", "That's lovely, it makes me happy to hear it."],
    "okay": ["Okay, good to hear.", "Alright, a steady day then."],
    "default": ["Ah, I see.", "Oh, that's nice."],
}
AR_COND = {
    ("t2d", "low"): ["Living with diabetes every single day, the meals, the readings, it's real work. Feeling worn out by it is very human."],
    ("t2d", "angry"): ["Managing diabetes all day, every day, would frustrate anyone. You're doing more than you give yourself credit for."],
    ("t2d", "diet"): ["Your care team can help you find ways to enjoy family meals within your plan. I've added it to your notes."],
    ("t2d", "anxious"): ["Keeping an eye on your numbers all the time can be stressful. You're paying attention, and that matters."],
    ("steroid_taper", "moody"): ["Many people notice their mood shifting while a taper is going on. It's worth telling your doctor, and I've noted it."],
    ("steroid_taper", "sleep_bad"): ["Sleep changes are worth mentioning to your doctor during a taper, so I've added it to your notes."],
    ("steroid_taper", "tired"): ["Tiredness during a taper is something your care team wants to hear about, so I've written it down for them."],
    ("steroid_taper", "pain"): ["Your doctor will want to know about the stiffness during the taper. It's in your notes now."],
    ("steroid_taper", "low"): ["A taper can be a bumpy road, and feeling low along the way is worth telling your doctor about too."],
    ("steroid_taper", "anxious"): ["Changes in your plan can make anyone a bit anxious. You're handling a lot right now."],
}
AR_REFLECT = ["So it's been hard {why}. That makes a lot of sense.",
              "I can understand feeling that way {why}.",
              "Of course, {why}, anyone would feel it."]
AR_FOLLOW = {
    "lonely": ["Is there someone you could call or sit with today, even for a few minutes?",
               "Who usually makes you feel less alone?"],
    "low": ["What's been weighing on you the most?", "Do you want to tell me a little more about it?"],
    "anxious": ["What's worrying you the most right now?", "Is it one thing in particular, or a bit of everything?"],
    "angry": ["What happened?", "What got under your skin today?"],
    "sleep_bad": ["Was it your thoughts keeping you up, or something else?", "Did anything help you rest a little?"],
    "tired": ["Have you been able to rest at all today?", "Is there something you can put off until tomorrow?"],
    "pain": ["Where is it bothering you most today?", "Is it worse than yesterday, or about the same?"],
    "family": ["How are they doing?", "When did you last see them?", "What have they been up to?"],
    "activity": ["Where did you go?", "Did it lift your mood a bit?"],
    "food": ["Who cooked?", "Is that a family recipe?"],
    "football": ["Who were you supporting?", "Did you watch it with anyone?"],
    "work": ["How did it go?", "Are you able to take a break today?"],
    "weather": ["Have you been able to get outside at all?"],
    "good": ["What made it a good day?", "Anything special happen?"],
}
AR_SUPPORT = {
    "offer_breath": ["Would you like to try a slow breathing exercise with me? It only takes a minute.",
                     "Can I show you a little breathing trick that helps calm the body? One minute, that's all."],
    "offer_ground": ["Would you like to try something small with me that can bring you back to the present? It takes a minute."],
    "offer_kind": ["Would you like to try something small with me that can ease the heaviness a little? It takes a minute.",
                   "Can we try a tiny exercise together? It's gentle, and it only takes a minute."],
    "breath": ["Let's do it together, nice and slow.", "Breathe in through your nose... two, three, four.",
               "And out through your mouth... two, three, four, five, six.", "Once more. In... and out, letting your shoulders drop.",
               "How do you feel now, even a little?"],
    "ground": ["Let's come back to this moment together.", "Look around and name five things you can see.",
               "Now four things you can touch, like your chair or your clothes.", "Three sounds you can hear right now.",
               "And one slow breath, in... and out.", "How does that feel?"],
    "kind": ["Let's try this together.", "Put one hand on your chest and take one slow breath.",
             "Now think of one small thing that went okay today, even a tiny one, like a cup of tea or a kind word.",
             "Hold it in your mind for a moment.", "What came to mind?"],
    "declined": ["That's completely fine. I'm just glad you told me how you feel.",
                 "No problem at all. Talking about it already counts for something."],
    "better": ["I'm really glad. You can do that any time you feel it building up.",
               "Good. Remember that little trick, it's yours now.",
               "That's lovely to hear. You did well."],
    "still_bad": ["Thank you for trying with me. Some days are just heavy, and that's okay.",
                  "That's alright. Not every feeling shifts in a minute."],
    "care_team": ["I've let your care team know you're having a hard time, so they can check in with you too."],
    "mood_low": ["A {score} out of 10 sounds like a hard day, {name}. I'm sorry.",
                 "Only {score} out of 10. That's low, and I'm glad you told me honestly."],
    "after_share": ["Thank you for telling me all that. It takes courage."],
}
AR_COND = {
    ("t2d", "low"): ["Living with diabetes every single day, the meals, the readings, it's real work. Feeling worn out by it is very human."],
    ("t2d", "angry"): ["Managing diabetes all day, every day, would frustrate anyone. You're doing more than you give yourself credit for."],
    ("t2d", "diet"): ["Your care team can help you find ways to enjoy family meals within your plan. I've added it to your notes."],
    ("t2d", "anxious"): ["Keeping an eye on your numbers all the time can be stressful. You're paying attention, and that matters."],
    ("t2d", "tired"): ["I've noted the tiredness so your doctor can see it next time."],
    ("steroid_taper", "moody"): ["Many people notice their mood shifting while a taper is going on. It's worth telling your doctor, and I've noted it."],
    ("steroid_taper", "sleep_bad"): ["Sleep changes are worth mentioning to your doctor during a taper, so I've added it to your notes."],
    ("steroid_taper", "tired"): ["Tiredness during a taper is something your care team wants to hear about, so I've written it down for them."],
    ("steroid_taper", "pain"): ["Your doctor will want to know about the stiffness during the taper. It's in your notes now."],
    ("steroid_taper", "low"): ["A taper can be a bumpy road, and feeling low along the way is worth telling your doctor about too."],
    ("steroid_taper", "anxious"): ["Changes in your plan can make anyone a bit anxious. You're handling a lot right now."],
}
EN_REFLECT = ["So it's been hard {why}. That makes a lot of sense.",
              "I can understand feeling that way {why}.",
              "Of course, {why}, anyone would feel it."]
EN_FOLLOW = {
    "lonely": ["Is there someone you could call or sit with today, even for a few minutes?",
               "Who usually makes you feel less alone?"],
    "low": ["What's been weighing on you the most?", "Do you want to tell me a little more about it?"],
    "anxious": ["What's worrying you the most right now?", "Is it one thing in particular, or a bit of everything?"],
    "angry": ["What happened?", "What got under your skin today?"],
    "sleep_bad": ["Was it your thoughts keeping you up, or something else?", "Did anything help you rest a little?"],
    "tired": ["Have you been able to rest at all today?", "Is there something you can put off until tomorrow?"],
    "pain": ["Where is it bothering you most today?", "Is it worse than yesterday, or about the same?"],
    "family": ["How are they doing?", "When did you last see them?", "What have they been up to?"],
    "activity": ["Where did you go?", "Did it lift your mood a bit?"],
    "food": ["Who cooked?", "Is that a family recipe?"],
    "football": ["Who were you supporting?", "Did you watch it with anyone?"],
    "work": ["How did it go?", "Are you able to take a break today?"],
    "weather": ["Have you been able to get outside at all?"],
    "good": ["What made it a good day?", "Anything special happen?"],
    "okay": ["Anything on your mind today?", "What have you been up to?"],
    "diet": ["Which treat do you miss the most?", "Was there a family gathering?"],
    "default": ["Tell me more.", "What else has been happening?", "And how have you been keeping busy?",
                "What else is on your mind today?"],
}

AR_FOLLOW = {
    "lonely": [
        "Chouf, n7obbtek n9ades n7a9. T9talchi li mteach t9alli?",
        "7a9tech n7a9, ts9a7 li achi 3lik?",
        "3lik achi men t9alli? Ts9a7 n9s."
    ],
    "low": [
        "S5an n3assek. Ach9al lhom l8na. Tsaw l7la ach n9at?",
        "S7l9et lhwa ach n9at? Y7ot l7wa ach9at tf9el?",
        "Ts9a7 n9s! Inti nbre7 in 4 chwi, out 6 chwi. T9tchi n7a9?"
    ],
    "anxious": [
        "Chouf, b9et7ess n7ettha bghit. Ts9a7 l7at?",
        "Ch7i 5chi ts7ti tm9ach tmach7. 5ach t7awt?",
        "T9tchi n9s! T9talchi 5chi ts3ed tmach9 tekhdmt?"
    ],
    "angry": [
        "Chouf, n9et7ess n3chour. M3ach n3malch l7wl l9.",
        "Ts9a7 s7a l9. M3ach ts9a7 tkhdmet l8na.",
        "3lik achi n7et7ess l3ndach? Ts9a7 n9s."
    ],
    "sleep_bad": [
        "Mal dormi bghit? Tahi l7la l8na. Y9ed t7awt?",
        "Zzinech n7as, tf9el l7la tchouf tchouf."
    ],
    "tired": [
        "T3ban n9ades? Tsaw l7la l8na.",
        "M3a9 l7wa tf9el ach n9at?"
    ],
    "good": [
        "Marrifach! Ach9 lhom bhal.",
        "Super! Tsaw l9na ach n9at?"
    ],
}
EN_SUPPORT = {
    "offer_breath": ["Would you like to try a slow breathing exercise with me? It only takes a minute.",
                     "Can I show you a little breathing trick that helps calm the body? One minute, that's all."],
    "offer_ground": ["Would you like to try something small with me that can bring you back to the present? It takes a minute."],
    "offer_kind": ["Would you like to try something small with me that can ease the heaviness a little? It takes a minute.",
                   "Can we try a tiny exercise together? It's gentle, and it only takes a minute."],
    "breath": ["Let's do it together, nice and slow.", "Breathe in through your nose... two, three, four.",
               "And out through your mouth... two, three, four, five, six.", "Once more. In... and slowly out.",
               "One last time. In... and out, letting your shoulders drop.", "How do you feel now, even a little?"],
    "ground": ["Let's come back to this moment together.", "Look around and name five things you can see.",
               "Now four things you can touch, like your chair or your clothes.", "Three sounds you can hear right now.",
               "And one slow breath, in... and out.", "How does that feel?"],
    "kind": ["Let's try this together.", "Put one hand on your chest and take one slow breath.",
             "Now think of one small thing that went okay today, even a tiny one, like a cup of tea or a kind word.",
             "Hold it in your mind for a moment.", "What came to mind?"],
    "declined": ["That's completely fine. I'm just glad you told me how you feel.",
                 "No problem at all. Talking about it already counts for something."],
    "better": ["I'm really glad. You can do that any time you feel it building up.",
               "Good. Remember that little trick, it's yours now.",
               "That's lovely to hear. You did well."],
    "still_bad": ["Thank you for trying with me. Some days are just heavy, and that's okay.",
                  "That's alright. Not every feeling shifts in a minute."],
    "care_team": ["I've let your care team know you're having a hard time, so they can check in with you too."],
    "mood_low": ["A {score} out of 10 sounds like a hard day, {name}. I'm sorry.",
                 "Only {score} out of 10. That's low, and I'm glad you told me honestly."],
    "after_share": ["Thank you for telling me all that. It takes courage."],
    "safety_ask": ["Thank you for telling me, I'm listening. Can I ask you something important? Sometimes when people "
                   "feel this low, they have thoughts of hurting themselves or of not wanting to live. Are you having "
                   "thoughts like that?"],
    "safety_no": ["Thank you for answering me honestly. I'm glad, and I'm right here with you.",
                  "Okay, thank you for telling me. I'm here, and we can take this slowly."],
}

FR = {
    "lonely": ["Se sentir seul, c'est vraiment lourd, {name}. Merci de me le dire.",
               "Ça a l'air difficile d'être seul. Vous ne me dérangez pas du tout."],
    "low": ["Je suis désolé que ce soit une journée difficile, {name}. On a le droit de ne pas aller bien.",
            "Ça a l'air lourd. Merci de me le dire franchement."],
    "anxious": ["Ça a l'air stressant, {name}. L'inquiétude pèse toute la journée.",
                "J'entends votre inquiétude. Ça se comprend tout à fait."],
    "angry": ["Ça a l'air vraiment agaçant. Vous avez le droit d'être énervé.",
              "Moi aussi je serais frustré. Mieux vaut le dire que le garder."],
    "moody": ["Avoir le moral en dents de scie, c'est fatigant. Merci de me le dire."],
    "sleep_bad": ["Une mauvaise nuit rend tout plus dur le lendemain. Je suis désolé.",
                  "Mal dormir, ça épuise. Allons-y doucement aujourd'hui."],
    "tired": ["Être aussi fatigué, c'est dur, {name}. Ménagez-vous aujourd'hui.",
              "Cette fatigue est bien réelle. Merci de me le dire."],
    "pain": ["Je suis désolé que vous ayez mal. Je l'ai noté pour votre équipe soignante.",
             "La douleur, ça use. Je l'ai noté pour votre médecin."],
    "diet": ["C'est dur de voir les autres manger les douceurs qu'on aime. C'est très humain."],
    "appetite": ["Avoir plus faim ou voir son poids changer, c'est frustrant. Je l'ai noté pour votre médecin."],
    "mild_low": ["Pas votre meilleure journée, alors. Merci d'être honnête.", "D'accord, une journée moyenne. Je vous écoute."],
    "family": ["La famille, c'est précieux.", "Ça fait plaisir d'entendre parler de votre famille."],
    "activity": ["Ça fait du bien de sortir un peu.", "Ah, un peu d'air frais, c'est bien."],
    "food": ["Mmm, ça a l'air bon.", "Ah, vous me donnez faim."],
    "football": ["Ah, le foot ! Chaque match est un petit drame."],
    "work": ["Le travail peut vraiment épuiser."],
    "weather": ["Le temps change vraiment l'humeur d'une journée."],
    "good": ["Je suis vraiment content de l'entendre, {name}.", "Super, ça me fait plaisir.", "Très bien, j'aime ce genre de nouvelles."],
    "okay": ["D'accord, tant mieux.", "Bien, une journée tranquille alors."],
    "default": ["Merci de me le dire, {name}.", "Je vous entends.", "Je comprends.", "Merci de partager ça avec moi."],
}
FR_COND = {
    ("t2d", "low"): ["Vivre avec le diabète chaque jour, les repas, les mesures, c'est un vrai travail. Être fatigué de tout ça, c'est humain."],
    ("t2d", "diet"): ["Votre équipe soignante peut vous aider à profiter des repas de famille dans votre plan. Je l'ai noté."],
    ("steroid_taper", "moody"): ["Beaucoup de gens sentent leur humeur changer pendant une diminution. Parlez-en à votre médecin, je l'ai noté."],
    ("steroid_taper", "tired"): ["La fatigue pendant une diminution intéresse votre équipe soignante, je l'ai notée pour eux."],
    ("steroid_taper", "pain"): ["Votre médecin voudra savoir pour la raideur pendant la diminution. C'est noté."],
}
FR_REFLECT = ["Donc c'est difficile {why}. Je comprends tout à fait."]
FR_FOLLOW = {
    "lonely": ["Y a-t-il quelqu'un que vous pourriez appeler aujourd'hui, même quelques minutes ?"],
    "low": ["Qu'est-ce qui vous pèse le plus ?", "Vous voulez m'en dire un peu plus ?"],
    "anxious": ["Qu'est-ce qui vous inquiète le plus en ce moment ?"],
    "angry": ["Qu'est-ce qui s'est passé ?"],
    "sleep_bad": ["Ce sont vos pensées qui vous ont empêché de dormir ?"],
    "tired": ["Avez-vous pu vous reposer un peu aujourd'hui ?"],
    "pain": ["Où est-ce que ça vous gêne le plus aujourd'hui ?"],
    "family": ["Comment vont-ils ?", "Quand les avez-vous vus pour la dernière fois ?"],
    "activity": ["Où êtes-vous allé ?"],
    "food": ["Qui a cuisiné ?"],
    "football": ["Vous supportiez qui ?"],
    "work": ["Comment ça s'est passé ?"],
    "good": ["Qu'est-ce qui a rendu la journée bonne ?"],
    "okay": ["Qu'avez-vous fait aujourd'hui ?"],
    "default": ["Racontez-moi.", "Et comment vous sentez-vous maintenant ?", "Qu'avez-vous d'autre en tête aujourd'hui ?"],
}
FR_SUPPORT = {
    "offer_breath": ["Voulez-vous essayer un petit exercice de respiration avec moi ? Ça prend une minute."],
    "offer_ground": ["Voulez-vous essayer un petit exercice pour revenir au moment présent ? Une minute seulement."],
    "offer_kind": ["Voulez-vous essayer un petit exercice qui peut alléger un peu ce poids ? Ça prend une minute."],
    "breath": ["Faisons-le ensemble, doucement.", "Inspirez par le nez... deux, trois, quatre.",
               "Et soufflez par la bouche... deux, trois, quatre, cinq, six.", "Encore une fois. Inspirez... et soufflez lentement.",
               "Une dernière fois, en relâchant les épaules.", "Comment vous sentez-vous maintenant ?"],
    "ground": ["Revenons ensemble au moment présent.", "Regardez autour de vous et nommez cinq choses que vous voyez.",
               "Quatre choses que vous pouvez toucher.", "Trois sons que vous entendez.", "Et une longue respiration.",
               "Comment ça va ?"],
    "kind": ["Essayons ensemble.", "Posez une main sur votre poitrine et respirez lentement.",
             "Pensez à une petite chose qui s'est bien passée aujourd'hui, même minuscule.", "Gardez-la en tête un instant.",
             "À quoi avez-vous pensé ?"],
    "declined": ["Pas de problème. Je suis content que vous m'ayez dit comment vous vous sentez."],
    "better": ["Je suis vraiment content. Vous pouvez le refaire dès que vous en avez besoin."],
    "still_bad": ["Merci d'avoir essayé avec moi. Certains jours sont lourds, et c'est d'accord."],
    "care_team": ["J'ai prévenu votre équipe soignante que c'est difficile en ce moment, pour qu'ils prennent de vos nouvelles."],
    "mood_low": ["{score} sur 10, c'est une journée difficile, {name}. Je suis désolé."],
    "after_share": ["Merci de m'avoir dit tout ça. Il faut du courage."],
    "safety_ask": ["Merci de me le dire, je vous écoute. Je peux vous poser une question importante ? Parfois, quand on "
                   "se sent aussi mal, on a des pensées de se faire du mal ou de ne plus vouloir vivre. Est-ce que vous "
                   "avez des pensées comme ça ?"],
    "safety_no": ["Merci de m'avoir répondu franchement. Je suis là, avec vous."],
}


def _tables(lang: str):
    if lang == "fr":
        return FR, FR_COND, FR_REFLECT, FR_FOLLOW, FR_SUPPORT
    if lang == "ar":
        return AR, AR_COND, AR_REFLECT, AR_FOLLOW, AR_SUPPORT
    return EN, EN_COND, EN_REFLECT, EN_FOLLOW, EN_SUPPORT


def support_line(state: dict | None, lang: str, key: str, **kw) -> str:
    return pick(state, f"sup:{key}", _tables(lang)[4][key], **kw)


def support_lines(lang: str, key: str) -> list[str]:
    return list(_tables(lang)[4][key])


def reply(text: str, lang: str, name: str, conditions: list[str], state: dict | None = None,
          ask: bool = False) -> list[str]:
    """A natural response to what the patient said: validation, the condition link, a reflection,
    and (when `ask`) one open follow-up question."""
    lines, cond, refl, follow, _ = _tables(lang)
    tags = read(text)
    top = tags[0] if tags else "default"
    out = [pick(state, f"r:{top}", lines.get(top) or lines["default"], name=name)]
    why = reflect(text)
    if why and top in ("lonely", "low", "anxious", "angry", "tired", "sleep_bad", "mild_low", "moody"):
        # Their own reason matters more than a general line about their condition.
        out.append(pick(state, "reflect", refl, why=why))
    else:
        for c in conditions or []:
            extra = cond.get((c, top))
            if extra:
                out.append(pick(state, f"c:{c}:{top}", extra))
                break
    if ask:
        out.append(pick(state, f"f:{top}", follow.get(top) or follow["default"]))
    if state is not None:
        topics = state.setdefault("topics", [])
        for tg in tags:
            if tg not in topics:
                topics.append(tg)
    return out


def offer_for(feeling: str) -> tuple[str, str]:
    """(offer key, exercise key) that suits the feeling."""
    if feeling in ("anxious", "angry"):
        return "offer_breath", "breath"
    if feeling == "overwhelmed":
        return "offer_ground", "ground"
    return "offer_kind", "kind"


YES_WORDS = ["yes", "yeah", "yep", "sure", "ok", "okay", "alright", "let's", "lets", "go on", "go ahead", "why not",
             "please", "oui", "d'accord", "dac", "vas-y", "allez", "pourquoi pas", "ey", "ih", "eyh", "behi", "yezzi"]
NO_WORDS = ["no", "nope", "not now", "no thanks", "maybe later", "i'm fine", "non", "pas maintenant", "la2"]


def yes_no(text: str) -> str | None:
    n = normalize(text or "")
    if any(_has(n, w) for w in NO_WORDS):
        return "no"
    if any(_has(n, w) for w in YES_WORDS):
        return "yes"
    return None


def feels_better(text: str) -> bool:
    tags = read(text)
    n = normalize(text or "")
    return ("good" in tags or any(_has(n, w) for w in ["calmer", "a bit better", "little better", "lighter", "relaxed",
                                                        "un peu mieux", "plus calme", "soulage", "soulagee"])) \
        and not strong_feeling(tags)


# --------------------------------------------------------------------------
# Openers and goodbyes that remember things
# --------------------------------------------------------------------------
GOODBYE_MEMORY = {
    "en": {"family": "Give my love to your family.", "football": "Enjoy the next match!",
           "food": "Enjoy your meal.", "activity": "Enjoy your walks.",
           "low": "Be gentle with yourself today.", "lonely": "Remember you can call someone you love today.",
           "anxious": "And remember the slow breathing whenever you need it.",
           "tired": "Rest as much as you can.", "sleep_bad": "I hope tonight is a calmer night."},
    "fr": {"family": "Embrassez votre famille pour moi.", "football": "Bon match la prochaine fois !",
           "low": "Soyez doux avec vous-même aujourd'hui.", "anxious": "Et pensez à la respiration lente si besoin.",
           "tired": "Reposez-vous autant que possible.", "sleep_bad": "J'espère que cette nuit sera plus calme."},
}


def goodbye_extra(state: dict | None, lang: str) -> str | None:
    if not state:
        return None
    mem = GOODBYE_MEMORY.get(lang) or GOODBYE_MEMORY["en"]
    for tg in ["lonely", "low", "anxious", "sleep_bad", "tired", "family", "football", "activity", "food"]:
        if tg in state.get("topics", []) and tg in mem:
            return mem[tg]
    return None
