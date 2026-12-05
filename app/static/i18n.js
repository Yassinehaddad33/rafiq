// Interface text in Tunisian Derja (Arabic script). English is the key; a string with no entry stays English.
// French: only the sign-in page is translated (see `fr` below); elsewhere French users get English (Rafik himself speaks French to them).
// Every line here needs a native speaker's read before real use.
const I18N = { ar: {
  // page and brand
  "Rafik · your caring companion": "رفيق · صاحبك إلي يتلهى بيك", "Rafik": "رفيق", "Rafik, sign in": "رفيق، الدخول",
  "Your caring companion": "صاحبك إلي يتلهى بيك", "through every step of recovery": "في كل خطوة متاع الشفاء",
  "My dashboard": "ملخّص أيّامي", "Sign out": "اخرج من الحساب",
  "Rafik supports the plan the doctor prescribed; it does not diagnose or change treatment. Alarming answers get a fixed safety script and SAMU 190.":
    "رفيق يعاونك تتبّع البرنامج اللي كتبو الطبيب؛ ما يشخّصش وما يبدّلش العلاج. كي يسمع حاجة خطيرة، يقول كلام أمان ثابت ويوجّهك للسامو 190.",
  "Rafik, your companion": "رفيق، صاحبك", "Settings": "الإعدادات", "Online": "متّصل",
  "Talk naturally": "احكي على راحتك", "Get clear answers": "جواب واضح", "Stay on track": "ابقى في البرنامج", "Feel supported": "إنت موش وحدك",
  // home
  "Good morning": "صباح الخير", "Good afternoon": "عسلامة", "Good evening": "مساء الخير", "{g}, {name}!": "{g} يا {name}!",
  "How are you feeling today?": "كيفاش تحسّ في روحك اليوم؟", "Tap to talk": "اضغط باش تحكي", "You can speak naturally": "احكي كيما تحكي عادة",
  "My Medication": "الدوا متاعي", "Today": "اليوم", "Tomorrow": "غدوة", "Appointments": "المواعيد", "Upcoming": "مازال وقتو",
  "My days, shared with my doctor": "أيّامي، مع الطبيب متاعي", "My Medical Reports": "التحاليل متاعي",
  "Rafik explains them in simple words": "رفيق يفسّرهملك بكلام ساهل", "Scan my meal": "صوّر الماكلة متاعي",
  "Checked against your own targets": "نقارنوها بالأهداف متاعك", "Your doctor adds them": "الطبيب متاعك يزيدهم",
  "All done today": "كمّلت الكل اليوم", "None planned": "ما فما شي مبرمج",
  "Home": "الرئيسية", "Care": "العناية", "Reports": "التحاليل", "Family": "العايلة",
  // talk
  "End and go back": "سكّر وارجع", "Sound on or off": "الصوت يخدم ولا لا", "Listening...": "نسمع فيك...", "I'm listening...": "راني نسمع فيك...",
  "Got it...": "فهمت...", "Type a message...": "اكتب كلمة...", "Send": "ابعث", "Speak": "احكي", "Hang up": "سكّر",
  "Rafik's voice off": "صوت رفيق مسكّر", "Rafik's voice on": "صوت رفيق محلول",
  "Connection problem, please say it again": "فما مشكل في الكونكسيون، عاود قولها",
  "Sorry, I didn't catch that. Please say it again.": "سامحني، ما فهمتش. عاود قولها.",
  "Allow the microphone to talk with Rafik, or type below": "اسمح للميكرو باش تحكي مع رفيق، ولا اكتب لوطة",
  "Tap the green mic to answer, or type below": "اضغط على الميكرو الأخضر باش تجاوب، ولا اكتب لوطة",
  "Mic paused. Tap it to talk again.": "الميكرو واقف. اضغط عليه باش تحكي مرة أخرى.",
  "Safety alert": "تنبيه أمان", "Call SAMU 190": "عيّط للسامو 190", "Your care team has been alerted ·": "الفريق اللي يتبّع فيك تعلّم ·",
  "Back to home": "ارجع للرئيسية", "Yes": "إيه", "Not yet": "مازال", "Later": "من بعد", "I didn't measure": "ما قستش",
  "No, that's all": "لا، هذا الكل", "Scan my plate": "صوّر صحني",
  // incoming call
  "is calling you": "يعيّطلك", "for your medicine": "على الدوا متاعك", "to see how you are": "باش يطمّن عليك", "about lunch": "على الغدا",
  "Decline": "رفض", "Accept": "جاوب", "Call declined": "المكالمة ترفضت",
  // notifications on this phone
  "Notifications on this phone": "التنبيهات على التليفون هذا", "Turn on": "شعّل", "Off": "مطفي", "Test": "جرّب", "Test sent": "تبعثت تجربة",
  "Rafik's calls and reminders reach you even when the app is closed": "المكالمات والتذكيرات متاع رفيق يوصلوك حتى كي التطبيق مسكّر",
  "On iPhone: tap Share, then Add to Home Screen, and open Rafik from there": "في الآيفون: اضغط على Partager، من بعد Sur l'écran d'accueil، وحلّ رفيق من غادي",
  "This browser cannot show notifications": "المتصفّح هذا ما ينجمش يورّي التنبيهات",
  "Notifications are not set up on the server yet": "التنبيهات مازالت ما تحضّرتش",
  "Allow notifications for Rafik in your phone settings": "اسمح بالتنبيهات لرفيق في إعدادات التليفون",
  "Blocked. Allow notifications for Rafik in your phone settings": "مسكّرة. اسمح بالتنبيهات لرفيق في إعدادات التليفون",
  "Notifications turned on": "التنبيهات تشعّلت", "Could not reach this phone. Tap Turn on again": "ما وصلتش للتليفون. اضغط شعّل مرة أخرى", "Could not turn on notifications": "ما نجمناش نشعّلو التنبيهات",
  // medication screen
  "Medication": "الدوا", "It's time for your medication": "وقت الدوا متاعك", "Have you taken it?": "خذيتو؟", "Hello! It's Rafik.": "عسلامة! أنا رفيق.",
  "All done for now": "كمّلنا توّا", "Thank you, it's noted": "يعطيك الصحة، تسجّلت", "It's time for your {part} medication": "وقت دوا {part}",
  "morning": "الصباح", "afternoon": "العشية", "evening": "الليل", "no stage today": "ما فماش مرحلة اليوم",
  "Where did you inject it?": "وين ضربت الإبرة؟", "Anything else to tell Rafik?": "عندك حاجة أخرى تقولها لرفيق؟",
  "Thank you, take care.": "يعطيك الصحة، ردّ بالك على روحك.", "Yes, I have": "إيه، خذيتو", "Remind me later": "فكّرني من بعد",
  "No, I haven't taken it": "لا، ما خذيتوش", "Suggested site is highlighted": "البلاصة المقترحة ملوّنة", "Talk to Rafik": "احكي مع رفيق",
  // dose states
  "Completed": "تعمل", "Reminder set": "باش نفكّرك", "Call missed": "ما جاوبتش", "Not taken": "ما تخذاش", "Not confirmed yet": "مازال ما تأكّدش",
  "I took it": "خذيتو", "Took it": "خذيتو", "Didn't take": "ما خذيتوش", "Remind me later": "فكّرني من بعد", "I didn't take it": "ما خذيتوش",
  "Saved. Well done!": "تسجّل. برافو!", "Rafik will call you back in about 15 minutes": "رفيق باش يعاود يعيّطلك بعد ربع ساعة تقريب",
  "Saved. Turn on calls in Settings to get a reminder": "تسجّل. شعّل المكالمات في الإعدادات باش نفكّرك",
  "Thank you for telling me": "يعيشك اللي قلتلي", "From your plan: ": "من البرنامج متاعك: ", "OK": "باهي",
  "Could not save. Please try again.": "ما تسجّلش. عاود جرّب.",
  "My last 7 days": "آخر 7 أيّام", "No record": "ما تسجّل شي", "{a} of {b} taken": "{a} من {b} تخذاو", "{n} not taken": "{n} ما تخذاوش",
  "✓ all taken · ✕ not taken · – no record": "✓ تخذاو الكل · ✕ ما تخذاش · – ما تسجّل شي", "Couldn't load your last 7 days.": "ما نجّمناش نحلّو آخر 7 أيّام.",
  // consent and settings
  "Hello {name}, I'm Rafik": "عسلامة {name}، أنا رفيق",
  "Hello {name}, I'm Rafika": "عسلامة {name}، أنا رفيقة", "Rafika": "رفيقة",
  "Rafika, your companion": "رفيقة، صاحبتك", "Hear Rafika say hello": "اسمع رفيقة تسلّم",
  "Rafika stays calm during this call": "رفيقة تبقى هادية في هالمكالمة", "Saved. Rafika looks great!": "تسجّل. رفيقة تجي مزيانة!",
  "Tap an expression to see it on Rafika.": "انقر على تعبير باش تشوفو على رفيقة.",
  "I'll call you at your medicine times and a few times a day to see how you are. What you tell me, your meal photos and your readings are shared only with your care team, so they can see how your days really go.":
    "نعيّطلك في أوقات الدوا وكم مرة في النهار باش نطمّن عليك. اللي تقولهولي، وتصاور الماكلة، والقياسات متاعك ما يشوفهم كان الفريق اللي يتبّع فيك، باش يعرفو كيفاش تتعدّى أيّامك بالحق.",
  "I'm not a doctor and I never change your treatment. You can stop the calls at any time. Your data is protected under Tunisian Law No. 2004-63.":
    "أنا موش طبيب وعمري ما نبدّل العلاج متاعك. تنجم توقّف المكالمات وقتلي تحبّ. المعطيات متاعك محمية بالقانون التونسي عدد 63 لسنة 2004.",
  "Thank you! Rafik is ready.": "يعطيك الصحة! رفيق حاضر.", "I agree, Rafik can call me": "موافق، رفيق ينجم يعيّطلي",
  "Call language": "لغة رفيق والتطبيقة", "Rafik can call me": "رفيق ينجم يعيّطلي",
  "Consent to calls and sharing with my care team": "موافق على المكالمات وعلى المشاركة مع الفريق اللي يتبّع فيّ",
  "Calls turned on": "المكالمات خدّامة", "Calls stopped": "المكالمات وقفت", "Plan": "البرنامج", "Confirmed by {name}": "أكّدو {name}",
  "Not yet confirmed by your doctor": "الطبيب متاعك مازال ما أكّدوش",
  "My doctor": "الطبيب متاعي", "Sees your dashboard, daily bilan and conversations": "يشوف الملخّص متاعك، البيلان اليومي والحكايات",
  "Your doctor no longer has access": "الطبيب متاعك ما عادش ينجم يشوف", "Unlink": "نحّي الربط",
  "Doctor's code, e.g. ABC123": "الكود متاع الطبيب، مثلا ABC123", "Doctor's code": "الكود متاع الطبيب", "Add another doctor:": "زيد طبيب آخر:",
  "Ask your doctor for their code. Once linked, your doctor can read your conversations with Rafik and see your daily bilan. You can unlink at any time.":
    "اطلب من الطبيب متاعك الكود متاعو. كي تتربطو، الطبيب ينجم يقرا حكاياتك مع رفيق ويشوف البيلان اليومي. تنجم تنحّي الربط وقتلي تحبّ.",
  "Linked with {name}": "تربطت مع {name}", "Link": "اربط",
  // my care
  "My Care": "العناية متاعي", "✓ Confirmed plan": "✓ برنامج مؤكّد", "Not confirmed": "موش مؤكّد", "Today's medication": "دوا اليوم",
  "No stage today": "ما فماش مرحلة اليوم", "Taper stage {a} of {b}, day {c}": "مرحلة التنقيص {a} على {b}، النهار {c}",
  "Next insulin site:": "البلاصة الجاية للأنسولين:", "Here's your day, {name}.": "هاذا نهارك يا {name}.", "Next Appointment": "الموعد الجاي",
  "From your plan:": "من البرنامج متاعك:", "e.g. 126 mg/dL": "مثلا 126 mg/dL",
  "Low reading. Your plan says: {action}. If you feel confused or unwell, call SAMU 190.": "قراية طايحة. البرنامج متاعك يقول: {action}. إذا حسّيت روحك مدوّخ ولا موش لاباس، عيّط للسامو 190.",
  "Above the alert level your doctor set. Your care team will see it.": "فوق حدّ التنبيه اللي حطّو الطبيب متاعك. الفريق اللي يتبّع فيك باش يشوفها.",
  "Saved. Thank you!": "تسجّلت. يعطيك الصحة!", "Save": "سجّل", "Blood sugar": "السكر في الدم", "Type the number with its unit": "اكتب النمرة مع الوحدة متاعها",
  "Rafik checks it against your targets": "رفيق يقارنها بالأهداف متاعك", "Rafik will call you": "رفيق باش يعيّطلك",
  "For medicines at {times}": "للدوا على {times}", ", at lunch ({time})": "، وقت الغدا ({time})",
  ", and around {times} to ask how you are.": "، وتقريب على {times} باش يطمّن عليك.", "and": "و",
  "Medicine call now": "مكالمة الدوا توّا", "Lunch call now": "مكالمة الغدا توّا",
  "What Rafik remembers": "شنوّة يتفكّر رفيق", "Learned from your calls — you can remove anything": "تعلّمها من المكالمات متاعك، وتنجم تنحّي أي حاجة",
  "Only everyday things you told him — never medical details. Remove anything that is wrong.": "حاجات الحياة اليومية اللي قلتهالو برك والكلمات اللي تستعملها، عمرها ما تكون تفاصيل طبية. نحّي أي حاجة غالطة.",
  "Nothing yet. After a call, the little things you share will appear here.": "مازال ما فما شي. بعد مكالمة، الحاجات الصغيرة اللي تحكيها باش يظهرو هوني.",
  "Is this right?": "هذا صحيح؟", "A word you use": "كلمة تقولها", "language": "اللغة", "family": "العايلة", "routine": "العادات",
  "preference": "اللي تحبّو", "dislike": "اللي ما تحبّوش", "important date": "تاريخ مهم", "activity": "نشاط", "work": "الخدمة", "place": "بلاصة", "Forgotten": "تنسات", "Forget": "انسى", "Close": "سكّر",
  // reports
  "Medical Report": "التحليل", "Lab Report": "تحليل", "(Results)": "(النتايج)", "Your report has been uploaded.": "التحليل متاعك تبعث.",
  "Got a lab report?": "عندك تحليل؟", "Rafik explains it in simple terms.": "رفيق يفسّرهولك بكلام ساهل.",
  "Take a photo and Rafik explains each value against the targets your doctor set.": "صوّرو ورفيق يفسّرلك كل قيمة مقارنة بالأهداف اللي حطّهم الطبيب متاعك.",
  "Photograph my report": "صوّر التحليل متاعي", "Try with a sample report": "جرّب بتحليل مثال", "Sample report (simulated reading)": "تحليل مثال (قراية تجريبية)",
  "Here's what your report says": "هاذا شنوّة يقول التحليل متاعك", "Above your target": "فوق الهدف متاعك", "Below your range": "تحت الحدود متاعك",
  "Within your target": "في الهدف متاعك", "Ask your doctor": "اسأل الطبيب متاعك", "Ask a Question": "اسأل سؤال", "Upload another report": "ابعث تحليل آخر",
  "My last 14 days": "آخر 14 يوم", "This is what your doctor sees at your next visit.": "هاذا اللي يشوفو الطبيب متاعك في الزيارة الجاية.",
  "doses confirmed taken": "دوزات تأكّد إنها تخذات", "check-ins with Rafik": "مكالمات مع رفيق", "meals checked": "ماكلات تثبّتت",
  "questions for your doctor": "أسئلة للطبيب", "Preparing your report photo...": "نحضّر في تصوير التحليل...", "Reading your report...": "نقرا في التحليل متاعك...",
  "Choose a report photo or PDF to scan.": "اختار تصوير ولا ملف PDF متاع تحليل باش نقراه.",
  "Report scanning is unavailable right now. Please try again later.": "قراية التحاليل موش متوفّرة توّا. عاود جرّب من بعد.",
  "Report scanning failed. Check your connection and try again.": "قراية التحليل ما كملتش. تثبّت من الكونكسيون وعاود جرّب.",
  "Report scanning returned an incomplete result. Please try again.": "قراية التحليل ما كملتش. عاود جرّب مرة أخرى.",
  "No lab results could be read. Try a clearer, well-lit photo or a readable PDF.": "ما نجمتش نقرا نتايج التحليل. جرّب تصوير أوضح وفيه ضوّ باهي، ولا PDF مقروء.",
  "Some report results could not be read reliably. Try a clearer photo or PDF.": "بعض نتايج التحليل ما تقراوش بوضوح. جرّب تصوير أوضح ولا PDF مقروء.",
  "We couldn't scan this report. Please try again with a clearer photo or PDF.": "ما نجمتش نقرا التحليل هذا. عاود جرّب بتصوير أوضح ولا PDF مقروء.",
  "This image format isn't supported. Choose a JPG, PNG, or WebP image.": "صيغة التصويرة هاذي موش مدعومة. اختار JPG ولا PNG ولا WebP.",
  "file too large (max 8 MB)": "حجم الملف كبير برشا (الحد الأقصى 8 ميغابايت).",
  "not a valid PDF": "ملف PDF موش صالح.",
  "Report scanning took too long. Check your connection and try again.": "قراية التحليل طولت برشا. تثبّت من الكونكسيون وعاود جرّب.",
  "Couldn't reach the report scanner. Check your connection and try again.": "ما وصلناش لقارئ التحاليل. تثبّت من الكونكسيون وعاود جرّب.",
  "Please get help now": "اطلب العاونة توّا",
  "e.g. Why is my HbA1c above my target?": "مثلا علاش الـ HbA1c متاعي فوق الهدف؟", "Ask a question": "اسأل سؤال",
  "Rafik adds your question to the notes for your next visit, so your doctor can answer it.": "رفيق يزيد سؤالك في الملاحظات متاع الزيارة الجاية، باش الطبيب متاعك يجاوبك.",
  "Added to your doctor's notes": "تزاد في ملاحظات الطبيب", "Send to my doctor's notes": "ابعثو لملاحظات الطبيب",
  "Why? See the rule and its source": "علاش؟ شوف القاعدة ومصدرها",
  // change an appointment
  "Change": "بدّل", "Change appointment": "بدّل الموعد", "Date": "النهار", "Time": "الوقت", "Doctor": "الطبيب", "Place": "البلاصة", "Notes": "ملاحظات",
  "date": "النهار", "time": "الوقت", "Say the {what}": "قول {what}",
  "Type or tap the mic and say it. You will check everything before it is saved.": "اكتب، ولا اضغط على الميكرو وقولها. باش تثبّت في كل شي قبل ما يتسجّل.",
  "Check the changes": "ثبّت في التبديلات", "Save these changes?": "نسجّلو التبديلات هاذي؟", "Yes, save": "إيه، سجّل", "Change something": "نبدّل حاجة",
  "Before:": "قبل:", "Now:": "توّا:", "Nothing was changed.": "ما تبدّل شي.",
  "Saved. Reminders updated.": "تسجّل. التذكيرات تبدّلت.",
  "Please choose a date.": "اختار النهار.", "The date is in the past.": "النهار هاذا فات.", "Please choose a time.": "اختار الوقت.",
  "Please write who the appointment is with.": "اكتب الموعد مع شكون.", "Not saved. Please try again.": "ما تسجّلش. عاود جرّب.",
  "This appointment was changed in the meantime. Please open it again.": "الموعد هاذا تبدّل في الأثناء. حلّو مرة أخرى.",
  "Listening... tap the mic again when you finish.": "نسمع فيك... اضغط على الميكرو مرة أخرى كي تكمّل.",
  "Voice is not available right now. Please type it.": "الصوت موش خدّام توّا. اكتبها من فضلك.",
  "Allow the microphone, or type it instead": "اسمح للميكرو، ولا اكتبها",
  "I heard \"{text}\". Please choose the {what} on the screen.": "سمعت \"{text}\". اختار {what} على الشاشة من فضلك.",
  // family
  "Family Care": "العايلة", "your family": "العايلة متاعك", "Your loved ones' view of your care, all in one place.": "اللي تشوفو العايلة على صحتك، الكل في بلاصة وحدة.",
  "Share with {name}": "شارك مع {name}", "fictional contact": "شخص خيالي", "Toggle sharing": "شغّل ولا وقّف المشاركة",
  "Sharing is off. {name} sees nothing until you turn it on.": "المشاركة مسكّرة. {name} ما يشوف شي حتى تحلّها.",
  "Mood {m}/10, fatigue {f}/10": "الخاطر {m}/10، التعب {f}/10", "No check-in yet": "مازال ما فما حتى مكالمة",
  "Medication Adherence": "الالتزام بالدوا", "{rate} this week": "{rate} هالجمعة", "Upcoming Appointments": "المواعيد الجاية", "Latest Check-in": "آخر مكالمة",
  "{name} never sees your conversations or meal photos, only this summary.": "{name} عمرو ما يشوف حكاياتك ولا تصاور الماكلة، كان الملخّص هذا.",
  "A message for {name}...": "كلمة لـ {name}...", "Message {name}": "ابعث لـ {name}", "Message sent to {name} (demo)": "الكلمة تبعثت لـ {name} (تجربة)",
  "Send a Message": "ابعث كلمة",
  // meal
  "My Meal": "الماكلة متاعي", "Your meal": "الماكلة متاعك", "Show Rafik your plate.": "ورّي لرفيق صحنك.",
  "Rafik lists what it sees and how sure it is. You fix anything wrong, then Rafik compares the meal with the targets your doctor set: carbohydrates, salt and protein, never calories alone.":
    "رفيق يكتب شنوّة يشوف وقدّاش متأكّد. إنت تصلّح اللي غالط، ومن بعد رفيق يقارن الماكلة بالأهداف اللي حطّهم الطبيب متاعك: النشويات، الملح والبروتين، موش الكالوريات برك.",
  "Take a photo": "صوّر", "Choose a photo": "اختار تصويرة", "Try the sample plate": "جرّب بصحن مثال", "Sample plate (simulated detection)": "صحن مثال (تعرّف تجريبي)",
  "Your corrected plate": "الصحن بعد التصليح", "What Rafik sees": "شنوّة يشوف رفيق", "food": "ماكلة", "Something else": "حاجة أخرى", "grams": "غرام",
  "Confirmed by you": "إنت أكّدتها", "{c}% sure, please check": "متأكّد {c}%، ثبّت من فضلك", "{c}% sure": "متأكّد {c}%", "Remove": "نحّي",
  "Add food": "زيد ماكلة", "Recheck": "عاود ثبّت", "Rechecked with your corrections": "تثبّتت مع التصليحات متاعك",
  "Compared with your plan": "مقارنة بالبرنامج متاعك", "carbs": "نشويات", "mg sodium": "mg ملح", "protein": "بروتين",
  "Photo estimates can be wrong, so please check the list. Numbers come from Rafik's food table.": "التقدير من التصويرة ينجم يغلط، ماللا ثبّت في الليستة. النمر جايين من جدول الماكلة متاع رفيق.",
  "Scan another meal": "صوّر ماكلة أخرى", "Back to my call with Rafik": "ارجع للمكالمة مع رفيق", "Rafik is looking at your plate...": "رفيق يتفرّج في صحنك...",
  // safety labels from the rule file (the spoken scripts themselves come from the server)
  "Chest pain or breathing difficulty": "وجيعة في الصدر ولا صعوبة في التنفّس", "Possible stroke signs": "علامات تنجم تكون جلطة",
  "Symptoms that can mean low blood sugar": "علامات تنجم تعني سكر طايح", "Thoughts of self-harm or suicide": "أفكار متاع ضرر للروح ولا انتحار",
  "Insulin skipped or doubled": "أنسولين ما تضربش ولا تضرب زوز مرات", "Wants to stop corticosteroids abruptly": "يحبّ يوقّف الكورتيزون فجأة",
  // sign-in page
  "A friend who checks on you, every day.": "صاحب يطمّن عليك، كل يوم.",
  "Rafik calls you a few times a day, reminds you of your medicines, cheers you up, and keeps your doctor in the loop.":
    "رفيق يعيّطلك كم مرة في النهار، يفكّرك في الدوا، يفرّحك، ويخلّي الطبيب متاعك على علم.",
  "Sign in": "ادخل", "Create account": "اعمل حساب", "I'm a patient": "أنا مريض", "I'm a doctor": "أنا طبيب", "Your name": "إسمك",
  "e.g. Hédi Ben Salah": "مثلا الهادي بن صالح", "Age": "العمر", "City": "المدينة", "Tunis": "تونس", "Rafik speaks": "رفيق يحكي",
  "Doctor's code": "الكود متاع الطبيب", "(optional, you can add it later)": "(موش لازم، تنجم تزيدو من بعد)", "Email": "الإيمايل", "Password": "كلمة السر",
  "(at least 8 characters)": "(على الأقل 8 حروف)", "Just looking? Try the demo with fictional people:": "تحبّ تتفرّج برك؟ جرّب التطبيقة مع ناس خياليين:",
  "Try as a patient": "جرّب كمريض", "Try as a doctor": "جرّب كطبيب", "Rafik is a companion, not a doctor or an emergency service.": "رفيق صاحب، موش طبيب وموش خدمة استعجالي.",
  "About Rafik": "على رفيق", "Create my account": "اعمل الحساب متاعي", "Please check the fields and try again.": "ثبّت في الخانات وعاود.",
  "No connection. Please try again.": "ما فماش كونكسيون. عاود جرّب.", "Sign in or create an account": "ادخل ولا اعمل حساب", "I am": "أنا",
  "Email address": "الإيمايل", "Enter your password": "اكتب كلمة السر", "Show password": "ورّي كلمة السر", "Hide password": "خبّي كلمة السر",
  "New to Rafik?": "جديد مع رفيق؟", "or": "ولا", "The demo uses fictional people.": "الديمو فيه ناس خياليين.", "Language": "اللغة",
  // "My Rafik": the 3D companion's look and gestures (needs a native speaker's read like the rest)
  "My Rafik": "رفيق متاعي", "Change Rafik's look and gestures": "بدّل شكل رفيق وحركاتو", "Rafik's gestures": "حركات رفيق", "Back": "ارجع",
  "Drag to turn · tap Rafik to say hello": "اسحب باش تدوّرو · انقر على رفيق باش يسلّم عليك",
  "Your device can't show Rafik in 3D. Your choices are saved and the call works as usual.": "التليفون متاعك ما ينجمش يورّي رفيق في 3D. اختياراتك محفوظة والمكالمة تخدم عادي.",
  "Character": "الشخصية", "Clothes": "اللبسة", "Gestures": "الحركات", "Choose your companion": "اختار رفيقك", "Male": "راجل", "Female": "مرا",
  "Skin tone": "لون البشرة", "Hair colour": "لون الشعر", "Hair style": "تسريحة الشعر", "Outfits": "اللبسات", "Robe": "جبّة", "Dress": "روبة", "None": "بلاش",
  "Robe colour": "لون الجبّة", "Dress colour": "لون الروبة", "Top": "الفوقاني", "Top colour": "لون الفوقاني", "Under the cardigan": "تحت الجيلي",
  "Bottom": "اللوطاني", "Bottom colour": "لون اللوطاني", "Shoes": "الصبّاط", "Accessories": "الإكسسوارات", "Tap a gesture": "انقر على حركة",
  "Hear Rafik say hello": "اسمع رفيق يسلّم", "Finish the call first": "كمّل المكالمة قبل", "Rafik stays calm during this call": "رفيق يبقى هادي في هالمكالمة",
  "Light": "فاتح", "Warm": "دافي", "Olive": "زيتوني", "Tan": "أسمر فاتح", "Deep": "أسمر", "Silver": "أبيض فضّي", "Salt and pepper": "شايب شوية",
  "Black": "أكحل", "Brown": "قهوي", "Henna": "حنّة", "Short": "قصير", "Classic": "كلاسيك", "Bob": "كاري", "Bun": "شينيون",
  "Sage": "أخضر فاتح", "Navy": "أزرق غامق", "Sky": "سماوي", "Cream": "كريمي", "White": "أبيض", "Sand": "رملي", "Terracotta": "طوبي",
  "Burgundy": "عنّابي", "Plum": "بنفسجي", "Charcoal": "رمادي غامق", "Rose": "وردي", "Dark brown": "قهوي غامق", "Grey": "رمادي", "Beige": "بيج",
  "Shirt": "سورية", "Check shirt": "سورية كاروهات", "Polo": "بولو", "T-shirt": "تريكو", "Sweater": "بول", "Cardigan": "جيلي", "Blouse": "بلوزة",
  "Tunic": "تونيك", "Striped top": "تريكو مخطّط", "Trousers": "سروال", "Comfy trousers": "سروال مرتاح", "Long skirt": "جيبة طويلة",
  "Kaftan": "قفطان", "Jebba": "جبّة", "Glasses": "مناظر", "Chechia": "شاشية", "Headscarf": "محرمة راس", "Beard": "لحية", "Scarf": "كاشكول",
  "Casual": "عادي", "Elegant": "أنيق", "Comfortable": "مرتاح", "Traditional": "تقليدي", "Everyday": "كل يوم", "For visits": "للزيارات",
  "Relaxing at home": "مرتاح في الدار", "Tunisian style": "على الطريقة التونسية",
  "Wave": "سلّم بيدّو", "Dance": "ارقص", "Laugh": "اضحك", "Clap": "صفّق", "Nod": "هزّ راسك", "Thumbs up": "برافو", "Celebrate": "فرحة",
  "Goodbye": "بالسلامة", "Point": "ورّي", "Think": "خمّم", "Surprise": "تعجّب", "Encourage": "شجّع", "Thank you": "يعيشك",
  // "My Rafik" editor, version 2 (the VRoid companions)
  "Face": "الوجه", "Hair": "الشعر", "Extras": "الزينة", "Actions": "الحركات", "Done": "كمّلت", "Getting ready...": "قاعد يتحضّر...",
  "Ready-made looks": "لبسات حاضرة", "Eye colour": "لون العينين", "Eyes": "العينين", "Smile": "الضحكة", "Head size": "كبر الراس",
  "Hairstyle": "التسريحة", "Outfit": "اللبسة", "Colour": "اللون", "Skirt colour": "لون الجيبة", "Trousers colour": "لون السروال",
  "Show": "ورّي", "Hide": "خبّي", "Tie": "كرافات", "Bow": "فيونكة", "Tap again to take it off.": "انقر مرة أخرى باش تنحّيها.", "Tap an action": "انقر على حركة",
  "Spiky": "واقف", "Straight fringe": "فرانج مستقيم", "Long straight": "طويل ومسبسب", "Twin tails": "زوز ضفاير",
  "Hoodie": "سويت بكابوشون", "Shirt and vest": "سورية وجيلي", "Flower dress": "روبة بالورد", "Vest and skirt": "جيلي وجيبة",
  "Original": "الأصلي", "Chestnut": "قسطلي", "Caramel": "كراميل", "Blonde": "أشقر", "Coral": "مرجاني", "Sunny": "أصفر شمسي",
  "Mint": "نعناعي", "Lavender": "خزامى", "Hazel": "عسلي", "Green": "أخضر", "Blue": "أزرق",
  "Natural": "طبيعي", "Gentle": "حنين", "Bright": "مفتوحين", "Sparkly": "يلمعو", "Calm": "هادي", "Big smile": "ضحكة كبيرة",
  "Cute": "لطيف", "Extra cute": "لطيف برشا", "Round glasses": "مناظر مدوّرين", "Square glasses": "مناظر مربّعين",
  "Woolly hat": "كبّوس صوف", "Sun hat": "مظلّة شمس", "Flower clip": "مشبك وردة",
  // "My Rafik" editor, version 3 (2.5D)
  "Colors": "الألوان", "Expressions": "التعابير", "Reset": "رجّع", "Apply changes": "ثبّت التغييرات", "Saved. Rafik looks great!": "تسجّل. رفيق يجي مزيان!",
  "Keep your changes?": "تحبّ تخلّي التغييرات؟", "Leave without saving": "اخرج من غير ما تسجّل", "Tap an expression to see it on Rafik.": "انقر على تعبير باش تشوفو على رفيق.",
  "Rafik's pictures could not load. Your choices are saved and the call works as usual.": "تصاور رفيق ما تحلّوش. اختياراتك محفوظة والمكالمة تخدم عادي.",
  "Summer": "صيفي", "Formal": "رسمي", "Outfit colour": "لون اللبسة", "Hijab colour": "لون الحجاب", "Chechia colour": "لون الشاشية",
  "Classic red": "أحمر تقليدي", "Summer cream": "كريمي صيفي", "No glasses": "بلاش مناظر", "No hijab": "بلاش حجاب", "Hijab": "حجاب", "Sunglasses": "مناظر شمس", "Lighter": "أفتح",
  "Content": "مرتاح", "Listening": "يسمع", "Surprised": "متعجّب", "Thinking": "يخمّم", "Encouraging": "يشجّع", "Happy": "فرحان",
  "Concerned": "مهموم عليك", "Laughing": "يضحك", "Speaking": "يحكي",
  "White jebba": "جبّة بيضاء", "Burgundy jebba": "جبّة عنّابي", "Sand jebba": "جبّة رملي", "Teal jebba": "جبّة زرقاء خضراء",
  "Cream hoodie": "سويت كريمي", "Black hoodie": "سويت أكحل", "Green sweater": "بول أخضر", "Red shirt": "سورية حمراء",
  "Black suit": "كوستيم أكحل", "Shirt and tie": "سورية وكرافات", "Navy sweater": "بول أزرق غامق", "Lavender shirt": "سورية بنفسجية",
  "Blue linen shirt": "سورية كتّان زرقاء", "Beige linen shirt": "سورية كتّان بيج", "Olive polo": "بولو زيتوني",
  "Cream kaftan": "قفطان كريمي", "Burgundy kaftan": "قفطان عنّابي", "Teal kaftan": "قفطان أزرق أخضر", "White dress": "روبة بيضاء",
  "Rose cardigan": "جيلي وردي", "Sage sweater": "بول أخضر فاتح", "Navy blazer": "جاكيتة زرقاء غامقة", "Black blouse": "بلوزة كحلة",
  "Camel coat": "مانطو جملي", "Blue tunic": "تونيك زرقاء", "Yellow blouse": "بلوزة صفراء", "White tunic": "تونيك بيضاء",
},
// French: only the sign-in page so far; other pages stay English for French users.
fr: {
  "Rafik, sign in": "Rafik, connexion", "About Rafik": "À propos de Rafik", "Language": "Langue",
  "Sign in or create an account": "Se connecter ou créer un compte", "Sign in": "Se connecter", "Create account": "Créer un compte",
  "I am": "Je suis", "I'm a patient": "Je suis patient", "I'm a doctor": "Je suis médecin", "Your name": "Votre nom",
  "e.g. Hédi Ben Salah": "ex. Hédi Ben Salah", "Age": "Âge", "City": "Ville", "Rafik speaks": "Rafik parle",
  "Doctor's code": "Code du médecin", "(optional, you can add it later)": "(facultatif, vous pourrez l'ajouter plus tard)",
  "Email address": "Adresse e-mail", "Password": "Mot de passe", "(at least 8 characters)": "(au moins 8 caractères)",
  "Enter your password": "Votre mot de passe", "Show password": "Afficher le mot de passe", "Hide password": "Masquer le mot de passe",
  "Create my account": "Créer mon compte", "Please check the fields and try again.": "Vérifiez les champs et réessayez.",
  "No connection. Please try again.": "Pas de connexion. Réessayez.",
  "Just looking? Try the demo with fictional people:": "Juste pour voir ? Essayez la démo avec des personnes fictives :",
  "Try as a patient": "Essayer en patient", "Try as a doctor": "Essayer en médecin",
  "New to Rafik?": "Nouveau sur Rafik ?", "or": "ou", "The demo uses fictional people.": "La démo utilise des personnes fictives.", "Your caring companion": "Votre compagnon attentionné",
  "through every step of recovery": "à chaque étape de votre rétablissement", "Talk naturally": "Parlez naturellement",
  "Get clear answers": "Des réponses claires", "Stay on track": "Gardez le cap", "Feel supported": "Sentez-vous soutenu",
  "Rafik is a companion, not a doctor or an emergency service.": "Rafik est un compagnon, pas un médecin ni un service d'urgence.",
  "Take a photo": "Prendre une photo", "Choose a photo": "Choisir une photo",
} };

let UI = (() => { try { return localStorage.getItem("rafik_lang"); } catch (e) { return null; } })() || "ar";

// Translate one English string; {name}-style values are filled in after translating.
function tr(s, vars) {
  if (typeof s !== "string") return s;
  const m = s.match(/^(\s*)([\s\S]*?)(\s*)$/);
  let t = (I18N[UI] || {})[m[2]];
  t = t == null ? m[2] : t;
  if (vars) t = t.replace(/\{(\w+)\}/g, (x, k) => (vars[k] != null ? vars[k] : x));
  return m[1] + t + m[3];
}
const LOCALE = () => ({ ar: "ar-TN", fr: "fr-FR" }[UI] || "en-GB");

function setUiLang(l) {
  UI = l || "ar";
  try { localStorage.setItem("rafik_lang", UI); } catch (e) { }
  document.documentElement.lang = UI;
  document.documentElement.dir = "ltr"; // same layout for every language; only the text changes
}

// Translate the page's own text and labels; the English original is kept so it can be switched again.
function translatePage(root = document.body) {
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    if (n.__en == null) n.__en = n.nodeValue;
    if (n.__en.trim()) n.nodeValue = tr(n.__en);
  }
  for (const el of root.querySelectorAll("[placeholder],[aria-label],[title],img[alt]")) {
    for (const a of ["placeholder", "aria-label", "title", "alt"]) {
      if (!el.hasAttribute(a)) continue;
      const k = "en_" + a.replace("-", "_");
      if (el.dataset[k] == null) el.dataset[k] = el.getAttribute(a);
      if (el.dataset[k]) el.setAttribute(a, tr(el.dataset[k]));
    }
  }
  if (document.__title == null) document.__title = document.title;
  document.title = tr(document.__title);
}
setUiLang(UI);
