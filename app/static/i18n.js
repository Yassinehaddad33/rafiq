// Interface text in Tunisian Derja (Arabic script). English is the key; a string with no entry stays English.
// French users keep the English interface for now (Rafik himself speaks French to them).
// Every line here needs a native speaker's read before real use.
const I18N = { ar: {
  // page and brand
  "Rafik · your caring companion": "رفيق · صاحبك اللي يتهلّا بيك", "Rafik": "رفيق", "Rafik, sign in": "رفيق، الدخول",
  "Your caring companion": "صاحبك اللي يتهلّا بيك", "through every step of recovery": "في كل خطوة متاع الشفاء",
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
  // medication screen
  "Medication": "الدوا", "It's time for your medication": "وقت الدوا متاعك", "Have you taken it?": "خذيتو؟", "Hello! It's Rafik.": "عسلامة! أنا رفيق.",
  "All done for now": "كمّلنا توّا", "Thank you, it's noted": "يعطيك الصحة، تسجّلت", "It's time for your {part} medication": "وقت دوا {part}",
  "morning": "الصباح", "afternoon": "العشية", "evening": "الليل", "no stage today": "ما فماش مرحلة اليوم",
  "Where did you inject it?": "وين ضربت الإبرة؟", "Anything else to tell Rafik?": "عندك حاجة أخرى تقولها لرفيق؟",
  "Thank you, take care.": "يعطيك الصحة، ردّ بالك على روحك.", "Yes, I have": "إيه، خذيتو", "Remind me later": "فكّرني من بعد",
  "No, I haven't taken it": "لا، ما خذيتوش", "Suggested site is highlighted": "البلاصة المقترحة ملوّنة", "Talk to Rafik": "احكي مع رفيق",
  // dose states
  "Completed": "تعمل", "Reminder set": "باش نفكّرك", "Call missed": "ما جاوبتش", "Not taken": "ما تخذاش", "Not confirmed yet": "مازال ما تأكّدش",
  // consent and settings
  "Hello {name}, I'm Rafik": "عسلامة {name}، أنا رفيق",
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
  "questions for your doctor": "أسئلة للطبيب", "Reading your report...": "نقرا في التحليل متاعك...", "Please get help now": "اطلب العاونة توّا",
  "e.g. Why is my HbA1c above my target?": "مثلا علاش الـ HbA1c متاعي فوق الهدف؟", "Ask a question": "اسأل سؤال",
  "Rafik adds your question to the notes for your next visit, so your doctor can answer it.": "رفيق يزيد سؤالك في الملاحظات متاع الزيارة الجاية، باش الطبيب متاعك يجاوبك.",
  "Added to your doctor's notes": "تزاد في ملاحظات الطبيب", "Send to my doctor's notes": "ابعثو لملاحظات الطبيب",
  "Why? See the rule and its source": "علاش؟ شوف القاعدة ومصدرها",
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
  "Take a photo": "صوّر", "Try the sample plate": "جرّب بصحن مثال", "Sample plate (simulated detection)": "صحن مثال (تعرّف تجريبي)",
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
  // customization studio
  "Customize Rafik": "بدّل شكل رفيق",
  "Customize": "بدّل الشكل",
  "Clothes": "الحوايج",
  "Accessories": "الأكسسوارات",
  "Colors": "الألوان",
  "Face": "الوجه",
  "Traditional": "تقليدي",
  "Casual": "عادي",
  "Formal": "رسمي",
  "Summer": "صيفي",
  "Reset": "رجّعو كيما كان",
  "Apply Changes": "سجّل التبديلات",
  "Rotate": "دوّرو",
  "Drag to turn Rafik": "اسحب باش تدوّر رفيق",
  "Expressions": "التعابير",
  "Tap one to see it": "اضغط على وحدة باش تشوفها",
  "Chechia": "الشاشية",
  "Glasses": "المناظر",
  "None": "بلاش",
  "Classic": "كلاسيك",
  "Round gold": "مدوّرين ذهبي",
  "Beard": "اللحية",
  "Stubble": "خفيفة",
  "Short beard": "لحية قصيرة",
  "Full beard": "لحية كاملة",
  "Outfit colour": "لون الحوايج",
  "Chechia colour": "لون الشاشية",
  "Hair & beard": "الشعر واللحية",
  "Natural": "طبيعي",
  "Salt & pepper": "شيب خفيف",
  "Silver": "شايب",
  "Face shape": "شكل الوجه",
  "Eyes": "العينين",
  "Nose": "الخشم",
  "Head": "الراس",
  "Smaller": "أصغر",
  "Bigger": "أكبر",
  "Slimmer": "أرقّ",
  "Wider": "أعرض",
  "Rounder": "أدور",
  "Larger": "أكبر",
  "Gentle changes only, so Rafik always stays Rafik.": "تبديلات خفيفة برك، باش رفيق يبقى ديما رفيق.",
  "Same Rafik, same voice: only his look changes.": "نفس رفيق ونفس الصوت: كان الشكل اللي يتبدّل.",
  "Jebba": "جبّة",
  "Sweater": "تريكو",
  "Hoodie": "سويت بكابوشون",
  "Suit": "كوستيم",
  "Shirt & tie": "سورية وكرافات",
  "Linen shirt": "سورية كتّان",
  "Cream": "كريمي",
  "White": "أبيض",
  "Sand": "رملي",
  "Camel": "قهوي فاتح",
  "Terracotta": "طوبي",
  "Burgundy": "عنّابي",
  "Olive": "زيتوني",
  "Forest": "أخضر غامق",
  "Sage": "أخضر فاتح",
  "Sky blue": "سماوي",
  "Navy": "كحلي",
  "Charcoal": "رمادي غامق",
  "Red": "أحمر",
  "Black": "أكحل",
  "Original": "الأصلي",
  "Happy": "فرحان",
  "Smiling": "يتبسّم",
  "Talking": "يحكي",
  "Surprised": "مستغرب",
  "Thinking": "يخمّم",
  "Listening": "يسمع فيك",
  "Wink": "يغمز",
  "Laughing": "يضحك",
  "Rafik's new look is saved": "تسجّل الشكل الجديد متاع رفيق",
  "Could not save, please try again": "ما نجّمتش نسجّل، عاود جرّب",
  "Preview of Rafik": "رفيق بالشكل الجديد",
  "Clothes, chechia, glasses, beard and face": "الحوايج، الشاشية، المناظر، اللحية والوجه",
}, fr: {
  // French: the customization studio only (the rest of the interface stays English for French users for now)
  "Customize Rafik": "Personnaliser Rafik",
  "Customize": "Personnaliser",
  "Clothes": "Vêtements",
  "Accessories": "Accessoires",
  "Colors": "Couleurs",
  "Face": "Visage",
  "Traditional": "Traditionnel",
  "Casual": "Décontracté",
  "Formal": "Habillé",
  "Summer": "Été",
  "Reset": "Réinitialiser",
  "Apply Changes": "Appliquer",
  "Rotate": "Tourner",
  "Drag to turn Rafik": "Glissez pour tourner Rafik",
  "Expressions": "Expressions",
  "Tap one to see it": "Touchez-en une pour la voir",
  "Chechia": "Chéchia",
  "Glasses": "Lunettes",
  "None": "Aucune",
  "Classic": "Classiques",
  "Round gold": "Rondes dorées",
  "Beard": "Barbe",
  "Stubble": "Naissante",
  "Short beard": "Barbe courte",
  "Full beard": "Barbe fournie",
  "Outfit colour": "Couleur de la tenue",
  "Chechia colour": "Couleur de la chéchia",
  "Hair & beard": "Cheveux et barbe",
  "Natural": "Naturel",
  "Salt & pepper": "Poivre et sel",
  "Silver": "Argenté",
  "Face shape": "Forme du visage",
  "Eyes": "Yeux",
  "Nose": "Nez",
  "Head": "Tête",
  "Smaller": "Plus petit",
  "Bigger": "Plus grand",
  "Slimmer": "Plus fin",
  "Wider": "Plus large",
  "Rounder": "Plus rond",
  "Larger": "Plus grande",
  "Gentle changes only, so Rafik always stays Rafik.": "Des retouches douces, pour que Rafik reste Rafik.",
  "Same Rafik, same voice: only his look changes.": "Même Rafik, même voix : seul son look change.",
  "Jebba": "Jebba",
  "Sweater": "Pull",
  "Hoodie": "Sweat à capuche",
  "Suit": "Costume",
  "Shirt & tie": "Chemise et cravate",
  "Linen shirt": "Chemise en lin",
  "Cream": "Crème",
  "White": "Blanc",
  "Sand": "Sable",
  "Camel": "Camel",
  "Terracotta": "Terracotta",
  "Burgundy": "Bordeaux",
  "Olive": "Olive",
  "Forest": "Vert forêt",
  "Sage": "Vert sauge",
  "Sky blue": "Bleu ciel",
  "Navy": "Marine",
  "Charcoal": "Anthracite",
  "Red": "Rouge",
  "Black": "Noir",
  "Original": "D'origine",
  "Happy": "Heureux",
  "Smiling": "Souriant",
  "Talking": "Parle",
  "Surprised": "Surpris",
  "Thinking": "Pensif",
  "Listening": "À l'écoute",
  "Wink": "Clin d'œil",
  "Laughing": "Rit",
  "Rafik's new look is saved": "Le nouveau look de Rafik est enregistré",
  "Could not save, please try again": "Échec de l'enregistrement, réessayez",
  "Close": "Fermer",
  "Preview of Rafik": "Aperçu de Rafik",
  "Clothes, chechia, glasses, beard and face": "Vêtements, chéchia, lunettes, barbe et visage",
  "Your caring companion": "Votre compagnon attentionné",
  "Settings": "Réglages",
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
  document.documentElement.dir = UI === "ar" ? "rtl" : "ltr";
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
