/* =========================================================
   Khurakh in Hindi.

   Pages are written in English; when Hindi is on, text is looked up here as
   it appears on the page. Anything not listed (medicine names, addresses,
   what people type) stays as it is. Mark an element data-no-i18n to skip it.
   ========================================================= */

const LANG = (() => { try { return localStorage.getItem("khurakh.lang") === "hi" ? "hi" : "en"; } catch { return "en"; } })();

const HI = {
    // Navigation
    "Khurakh · Know your medicine": "Khurakh · अपनी दवा को जानें",
    "Khurakh home": "Khurakh होम", "Main": "मुख्य मेन्यू",
    "Search medicines, e.g. Crocin": "दवा खोजें, जैसे Crocin", "Search medicines": "दवा खोजें",
    "Home": "होम", "Scan": "स्कैन", "Browse": "श्रेणियाँ", "Find care": "डॉक्टर खोजें", "Pharmacy": "दवा दुकान",
    "& Labs": "और लैब", "Pharmacy & Labs": "दवा दुकान और लैब", "Ask AI": "AI से पूछें", "Compare": "तुलना",
    "My medicines": "मेरी दवाएँ", "About & privacy": "जानकारी और गोपनीयता", "← Home": "← होम", "← Back": "← वापस",

    // Home
    "Medicine information, made simple": "दवा की जानकारी, आसान भाषा में",
    "Know your medicine": "अपनी दवा को जानें", "in seconds.": "कुछ ही सेकंड में।",
    "Search by name or scan the strip. See what it's for, what's inside, side effects and alternatives.":
        "नाम से खोजें या पत्ते को स्कैन करें। जानें कि दवा किस काम की है, उसमें क्या है, उसके दुष्प्रभाव और विकल्प।",
    "What it’s for, what’s inside and what it clashes with.": "किस काम की है, इसमें क्या है और किसके साथ नहीं लेनी चाहिए।", "Clear": "मिटाएँ",
    "Taking more than one medicine?": "एक से ज़्यादा दवा लेते हैं?",
    "Some medicines are dangerous together. Add yours and we’ll check them for well-known clashes.": "कुछ दवाएँ साथ लेना खतरनाक है। अपनी दवाएँ जोड़ें, हम जाने-माने टकराव की जाँच करेंगे।",
    "You’ve saved 1 medicine. Add the others you take to check them together.": "आपने 1 दवा सेव की है। बाकी दवाएँ भी जोड़ें ताकि साथ में जाँच हो सके।",
    "Check my medicines": "मेरी दवाएँ जाँचें", "Open My medicines": "मेरी दवाएँ खोलें",
    "Not sure? Just ask.": "कोई शंका है? बस पूछिए।", "Ask your own question →": "अपना सवाल पूछें →", "View all →": "सभी देखें →",
    "What you can expect": "यहाँ आपको क्या मिलेगा", "2.2 lakh medicines": "2.2 लाख दवाएँ",
    "Type the name or scan the strip. Small spelling mistakes are fine.": "नाम लिखें या पत्ता स्कैन करें। वर्तनी की छोटी गलती चलेगी।",
    "Warnings from a fixed list": "चेतावनियाँ तय सूची से", "Clash warnings come from written rules, not from AI.": "टकराव की चेतावनियाँ लिखे हुए नियमों से आती हैं, AI से नहीं।",
    "We tell you what we don’t know": "जो नहीं पता, वह भी बताते हैं", "If something is missing or couldn’t be checked, the page says so.": "कुछ छूटा हो या जाँच न हो पाई हो, तो पेज पर लिखा होता है।",
    "Type a medicine name…": "दवा का नाम लिखें…", "Search": "खोजें", "or": "या",
    "Scan a medicine strip": "दवा का पत्ता स्कैन करें", "Popular:": "लोकप्रिय:", "Recent:": "हाल की खोज:",
    "Not sure about a medicine? Just ask.": "दवा के बारे में कोई शंका है? बस पूछिए।",
    "Clear, friendly answers in English, हिन्दी or Hinglish.": "हिन्दी, English या Hinglish में साफ़ और आसान जवाब।",
    "Ask the assistant": "सहायक से पूछें", "Scan a strip": "पत्ता स्कैन करें",
    "Snap or upload a photo. We read the name for you.": "फ़ोटो खींचें या अपलोड करें। नाम हम पढ़ लेंगे।",
    "Find a doctor": "डॉक्टर खोजें", "Doctors, clinics and hospitals on a map.": "नक्शे पर डॉक्टर, क्लिनिक और अस्पताल।",
    "Check your medicines": "अपनी दवाओं की जाँच करें",
    "Save what you take and see which ones clash.": "जो दवाएँ लेते हैं उन्हें सेव करें और देखें कौन-सी साथ में नहीं लेनी चाहिए।",
    "Compare medicines": "दवाओं की तुलना", "Price, uses and side effects side by side.": "कीमत, उपयोग और दुष्प्रभाव एक साथ देखें।",
    "Chemists, labs and government stores nearby.": "आस-पास की दवा दुकानें, लैब और सरकारी स्टोर।",
    "Browse by health concern": "बीमारी के अनुसार देखें", "Pick a concern to see related medicines.": "संबंधित दवाएँ देखने के लिए चुनें।",
    "View all categories →": "सभी श्रेणियाँ देखें →", "How it works": "यह कैसे काम करता है",
    "Search or scan": "खोजें या स्कैन करें", "Type the name, or take a photo of the strip.": "नाम लिखें, या पत्ते की फ़ोटो लें।",
    "We find the match": "हम दवा ढूँढते हैं", "Smart matching handles typos and blurry text.": "वर्तनी की गलती या धुंधला अक्षर हो, तब भी।",
    "Understand it": "आसानी से समझें", "Uses, composition, side effects and alternatives.": "उपयोग, सामग्री, दुष्प्रभाव और विकल्प।",

    // Health concerns
    "Pain & fever": "दर्द और बुखार", "Infections": "संक्रमण", "Cough, cold & breathing": "खाँसी, ज़ुकाम और साँस",
    "Heart & blood pressure": "दिल और ब्लड प्रेशर", "Brain & nerves": "दिमाग और नसें", "Stomach & digestion": "पेट और पाचन",
    "Skin care": "त्वचा", "Eye care": "आँखें", "Vitamins & supplements": "विटामिन और सप्लीमेंट", "Diabetes": "डायबिटीज़ (शुगर)",
    "Kidney & urinary": "किडनी और पेशाब", "Cancer care": "कैंसर", "Blood related": "खून संबंधी", "Women's health": "महिला स्वास्थ्य",
    "Hormones & thyroid": "हार्मोन और थायरॉइड", "Sexual wellness": "यौन स्वास्थ्य", "Malaria": "मलेरिया", "Ear care": "कान",
    "Eye & ear care": "आँख और कान", "Vaccines": "टीके", "Mouth & dental": "मुँह और दाँत", "Others": "अन्य",

    // Results
    "Results": "नतीजे", "Searching…": "खोज रहे हैं…", "Loading…": "लोड हो रहा है…", "From the catalogue": "हमारी सूची से", "✓ From catalogue": "✓ हमारी सूची से",
    "Verified catalogue data": "हमारी सूची की जानकारी", "From our medicine list": "हमारी सूची की जानकारी",
    "Closest names we have; they may be a different medicine": "मिलते-जुलते नाम; ये कोई दूसरी दवा हो सकती है",
    "No catalogue match": "सूची में नहीं मिली", "AI summary": "AI सारांश", "✦ AI summary": "✦ AI सारांश", "✦ Get AI summary": "✦ AI सारांश देखें",
    "Best match": "सबसे सही", "Used for:": "किस काम की:", "Contains:": "सामग्री:", "+ more, see pack": "+ और भी, पैकेट देखें",
    "Price not listed": "कीमत उपलब्ध नहीं", "+ Compare": "+ तुलना", "✓ Added": "✓ जोड़ी गई", "View details": "पूरी जानकारी",
    "Try again": "फिर से कोशिश करें", "Scan the strip": "पत्ता स्कैन करें", "Ask AI about it": "AI से पूछें", "Back to home": "होम पर जाएँ",
    "Check the spelling, try the brand name, or scan the strip instead.": "वर्तनी जाँचें, ब्रांड का नाम लिखें, या पत्ता स्कैन करें।",
    "Can’t reach the server": "सर्वर से संपर्क नहीं हो रहा", "You’re offline": "आप ऑफ़लाइन हैं",
    "The Khurakh server isn’t responding right now. Please try again in a moment.": "Khurakh का सर्वर अभी जवाब नहीं दे रहा। थोड़ी देर बाद कोशिश करें।",
    "Search needs the internet. Your saved medicines still open from My medicines.": "खोज के लिए इंटरनेट चाहिए। सेव की गई दवाएँ “मेरी दवाएँ” में अब भी खुलेंगी।",
    "Lots of AI requests right now. Please try again in a minute.": "अभी AI पर बहुत सवाल आ रहे हैं। एक मिनट बाद कोशिश करें।",
    "The AI service isn’t responding right now. Please try again later.": "AI सेवा अभी जवाब नहीं दे रही। बाद में कोशिश करें।",
    "Couldn’t reach the server for the AI summary.": "AI सारांश के लिए सर्वर से संपर्क नहीं हुआ।",

    // Medicine page
    "What’s inside": "इसमें क्या है", "Made by": "निर्माता:", "Added": "जोड़ी गई", "From your scan": "आपके स्कैन से",
    "Listed price. Shops may charge a different amount.": "सूची में दी गई कीमत। दुकान पर कीमत अलग हो सकती है।",
    "Not listed. Check the pack.": "जानकारी उपलब्ध नहीं। पैकेट देखें।",
    "Swollen face, trouble breathing or a sudden bad rash?": "चेहरे पर सूजन, साँस लेने में दिक्कत या अचानक तेज़ चकत्ते?", "Call 112 now": "अभी 112 पर फ़ोन करें",
    "Ask your doctor or pharmacist before you switch.": "दवा बदलने से पहले डॉक्टर या फ़ार्मासिस्ट से पूछें।",
    "Used for": "किस काम की", "Composition": "सामग्री", "Side effects": "दुष्प्रभाव", "Precautions": "सावधानियाँ", "Alternatives": "विकल्प",
    "Not listed": "जानकारी उपलब्ध नहीं", "Ask your doctor or pharmacist": "अपने डॉक्टर या फ़ार्मासिस्ट से पूछें", "No alternatives listed": "कोई विकल्प उपलब्ध नहीं",
    "+ Add to compare": "+ तुलना में जोड़ें", "✓ In compare": "✓ तुलना में है", "✦ Ask AI about this": "✦ इसके बारे में AI से पूछें",
    "💊 Find a pharmacy near you": "💊 पास की दवा दुकान खोजें", "📷 From your scan": "📷 आपके स्कैन से",
    "+ Add to My medicines": "+ मेरी दवाओं में जोड़ें", "✓ In My medicines": "✓ मेरी दवाओं में है",
    "Mixing with other medicines": "दूसरी दवाओं के साथ",
    "These are the main clashes we check for, not every possible one. Tell your doctor and pharmacist everything you take.":
        "ये मुख्य टकराव हैं जिनकी हम जाँच करते हैं, सभी नहीं। डॉक्टर और फ़ार्मासिस्ट को अपनी सारी दवाएँ बताएँ।",
    "We have no specific warning for this medicine. That doesn’t mean it is safe with everything, so tell your doctor and pharmacist all you take.":
        "इस दवा के लिए हमारे पास कोई खास चेतावनी नहीं है। इसका मतलब यह नहीं कि यह हर दवा के साथ सुरक्षित है। डॉक्टर और फ़ार्मासिस्ट को अपनी सारी दवाएँ बताएँ।",
    "Check the strength on your strip.": "अपने पत्ते पर दवा की मात्रा (mg) देखें।",
    "We recognised the brand but couldn’t read its strength, so your medicine may be a different strength from this one.":
        "हमने ब्रांड पहचान लिया पर mg नहीं पढ़ पाए, इसलिए आपकी दवा की मात्रा इससे अलग हो सकती है।",
    "Ingredient missing from this page.": "इस पेज पर एक सामग्री छूटी हुई है।",
    "The name shows this medicine has more ingredients than we list. Read the full list on the pack before taking it with any other medicine, as both could contain the same ingredient.":
        "नाम से पता चलता है कि इसमें हमारी सूची से ज़्यादा सामग्री है। किसी दूसरी दवा के साथ लेने से पहले पैकेट पर पूरी सूची पढ़ें, क्योंकि दोनों में एक ही सामग्री हो सकती है।",
    "Ingredients differ by maker.": "कंपनी के हिसाब से सामग्री अलग है।",
    "More than one medicine is sold under this name. Go by the ingredients on your pack, not this page.":
        "इस नाम से एक से ज़्यादा दवाएँ बिकती हैं। इस पेज को नहीं, अपने पैकेट पर लिखी सामग्री को सही मानें।",
    "Habit forming.": "इसकी लत लग सकती है।",
    "Take only as prescribed and don’t stop suddenly without your doctor’s advice.": "डॉक्टर के बताए अनुसार ही लें और उनकी सलाह के बिना अचानक बंद न करें।",
    "This medicine isn’t in our catalogue, so this summary was written by AI. It may be incomplete or wrong. Please confirm with a pharmacist.":
        "यह दवा हमारी सूची में नहीं है, इसलिए यह सारांश AI ने लिखा है। यह अधूरा या गलत हो सकता है। फ़ार्मासिस्ट से पुष्टि करें।",
    "Matched from its substitutes. Check the strip to confirm the strength.": "इसके विकल्पों से मिलाया गया। मात्रा (mg) पत्ते पर जाँच लें।",
    "We worked out the last ingredient from medicines with the same ingredients and strengths. Check the pack to confirm.":
        "आख़िरी सामग्री हमने समान सामग्री और मात्रा वाली दवाओं से निकाली है। पैकेट पर जाँच लें।",
    "We can list only two ingredients. Check the pack for any others.": "हम सिर्फ़ दो सामग्री दिखा पाते हैं। बाकी के लिए पैकेट देखें।",
    "For information only. Don’t start, stop or change a medicine without talking to your doctor.":
        "यह केवल जानकारी के लिए है। डॉक्टर से बात किए बिना कोई दवा शुरू, बंद या बदलें नहीं।",
    "We couldn’t find that medicine": "यह दवा नहीं मिली",
    "The link may be old. Try searching for its name.": "लिंक पुराना हो सकता है। नाम से खोजकर देखें।",

    // My medicines
    "Save what you take. We check them against each other for well-known clashes.": "जो दवाएँ लेते हैं उन्हें सेव करें। हम जाँचेंगे कि उनमें कोई जाना-माना टकराव तो नहीं।",
    "Add a medicine you take": "जो दवा लेते हैं उसे जोड़ें", "Add": "जोड़ें", "Name on the strip, e.g. Dolo 650": "पत्ते पर लिखा नाम, जैसे Dolo 650",
    "Which one is it?": "इनमें से कौन-सी है?", "Not here? Search for its main ingredient, written on the pack, so we can check it. Or add the name only.": "यहाँ नहीं है? पैकेट पर लिखी मुख्य सामग्री से खोजें, ताकि हम जाँच सकें। या सिर्फ़ नाम जोड़ दें।",
    "No medicines saved yet": "अभी कोई दवा सेव नहीं है",
    "Add each medicine you take, including painkillers and vitamins you buy yourself.": "हर दवा जोड़ें, अपने आप खरीदी दर्द की गोलियाँ और विटामिन भी।",
    "Checking your medicines…": "आपकी दवाओं की जाँच हो रही है…",
    "Add one more medicine to check for clashes.": "टकराव जाँचने के लिए एक और दवा जोड़ें।",
    "No known clash found": "कोई जाना-माना टकराव नहीं मिला",
    "This isn’t a guarantee. We check the most common serious clashes only, so still show this list to your doctor or pharmacist.":
        "यह गारंटी नहीं है। हम सिर्फ़ आम और गंभीर टकराव जाँचते हैं, इसलिए यह सूची डॉक्टर या फ़ार्मासिस्ट को ज़रूर दिखाएँ।",
    "Don’t take together": "साथ में न लें", "Ask your doctor first": "पहले डॉक्टर से पूछें", "Take at different times": "अलग-अलग समय पर लें",
    "Don’t stop a prescribed medicine on your own. Call your doctor or pharmacist and tell them about this.":
        "डॉक्टर की लिखी दवा अपने आप बंद न करें। डॉक्टर या फ़ार्मासिस्ट को फ़ोन करके यह बताएँ।",
    "Couldn’t check fully": "पूरी जाँच नहीं हो पाई", "Source": "स्रोत", "Remove": "हटाएँ", "Copy list for my doctor": "डॉक्टर के लिए सूची कॉपी करें",
    "Remove all": "सब हटाएँ", "Tap again to remove all": "सब हटाने के लिए फिर दबाएँ",
    "Couldn’t check right now. Showing your saved list only.": "अभी जाँच नहीं हो पाई। सिर्फ़ आपकी सेव की गई सूची दिखाई जा रही है।",
    "No clash found in what we could check": "जितनी जाँच हो पाई, उसमें कोई टकराव नहीं मिला",
    "Check these packs for a third ingredient": "इन पैकेट पर तीसरी सामग्री देखें",
    "We can list only two ingredients for these, so a clash could be missed:": "इनकी हम सिर्फ़ दो सामग्री दिखा पाते हैं, इसलिए कोई टकराव छूट सकता है:",
    "Its ingredients were written by AI and may be wrong.": "इसकी सामग्री AI ने लिखी है और गलत हो सकती है।",
    "We only know its name, not all that is in it.": "हमें सिर्फ़ इसका नाम पता है, पूरी सामग्री नहीं।",
    "Checked against your medicines": "आपकी दवाओं के साथ जाँच",
    "We couldn’t check this against your medicines just now.": "अभी आपकी दवाओं के साथ इसकी जाँच नहीं हो पाई।",
    "Your list is kept only on this phone or computer. To check it, we send the medicine names to our server, which doesn’t save them. Anyone using this browser can see the list.":
        "आपकी सूची सिर्फ़ इसी फ़ोन या कंप्यूटर में रहती है। जाँच के लिए दवाओं के नाम हमारे सर्वर पर भेजे जाते हैं, जो उन्हें सेव नहीं करता। इस ब्राउज़र को इस्तेमाल करने वाला कोई भी यह सूची देख सकता है।",
    "Add to list": "सूची में जोड़ें", "List copied": "सूची कॉपी हो गई", "Couldn’t copy the list": "सूची कॉपी नहीं हो पाई",
    "Already in your list": "पहले से सूची में है", "Clash with your medicines": "आपकी दवाओं से टकराव", "See My medicines": "मेरी दवाएँ देखें",
    "We don’t have this medicine’s ingredients.": "इस दवा की सामग्री हमारे पास नहीं है।",
    "It has another ingredient we don’t have.": "इसमें एक और सामग्री है जो हमारे पास नहीं है।",
    "Makers sell different ingredients under this name.": "अलग-अलग कंपनियाँ इस नाम से अलग सामग्री बेचती हैं।",
    "Creams, drops and other applied medicines are only checked for a repeated ingredient.": "क्रीम, ड्रॉप और लगाने वाली दवाओं में सिर्फ़ दोहराई गई सामग्री जाँची जाती है।",

    // Compare and browse
    "Add up to 4 medicines from search results.": "खोज के नतीजों से 4 तक दवाएँ जोड़ें।", "Clear all": "सब हटाएँ", "Nothing to compare yet": "तुलना के लिए अभी कुछ नहीं है",
    "Search for a medicine and tap “+ Compare” on the ones you want to see side by side.": "दवा खोजें और जिनकी तुलना करनी है उन पर “+ तुलना” दबाएँ।",
    "Medicine": "दवा", "Price": "कीमत", "Lowest": "सबसे कम", "selected to compare": "तुलना के लिए चुनी गईं", "Compare now →": "तुलना करें →",
    "Pick one to see its medicines.": "दवाएँ देखने के लिए चुनें।", "← Browse": "← श्रेणियाँ", "These are the first 100. Search by name to find others.": "ये पहली 100 हैं। बाकी के लिए नाम से खोजें।",
    "Browse categories": "श्रेणियाँ देखें", "Medicines grouped by what they treat.": "दवाएँ, बीमारी के अनुसार।",

    // Scan
    "Upload a clear photo where the medicine name is visible.": "साफ़ फ़ोटो अपलोड करें जिसमें दवा का नाम दिखे।",
    "Add photo": "फ़ोटो जोड़ें", "Adjust": "ठीक करें", "Click to upload or drag a photo here": "अपलोड करने के लिए दबाएँ या फ़ोटो यहाँ लाएँ", "JPG or PNG": "JPG या PNG",
    "Choose a photo from your phone": "फ़ोन से फ़ोटो चुनें", "Listen": "सुनें", "Stop": "रोकें",
    "Use camera": "कैमरा खोलें", "Cancel": "रद्द करें", "Take photo": "फ़ोटो लें", "For best results": "अच्छे नतीजे के लिए",
    "Good lighting, no glare on the foil": "अच्छी रोशनी हो, पत्ते पर चमक न पड़े", "Medicine name clearly in frame": "दवा का नाम साफ़ दिखे", "Hold the camera steady": "कैमरा स्थिर रखें",
    "Drag the box around the medicine name for better accuracy (optional).": "बेहतर नतीजे के लिए बॉक्स को दवा के नाम पर लाएँ (ज़रूरी नहीं)।",
    "Choose another": "दूसरी फ़ोटो चुनें", "Scan medicine": "दवा स्कैन करें", "Reading the strip…": "पत्ता पढ़ रहे हैं…", "This can take a few seconds.": "इसमें कुछ सेकंड लग सकते हैं।",
    "Loading the text reader (first scan only)…": "रीडर लोड हो रहा है (सिर्फ़ पहली बार)…", "Matching against 2.2 lakh medicines…": "2.2 लाख दवाओं से मिला रहे हैं…",
    "That file isn’t an image.": "यह फ़ाइल फ़ोटो नहीं है।", "Please choose a JPG or PNG photo.": "JPG या PNG फ़ोटो चुनें।",
    "The text reader couldn’t start.": "रीडर शुरू नहीं हो पाया।", "Check your internet connection, or search by name instead.": "इंटरनेट जाँचें, या नाम से खोजें।",
    "Too many scans.": "बहुत ज़्यादा स्कैन हो गए।", "Please wait a minute and try again.": "एक मिनट रुककर फिर कोशिश करें।", "Can’t reach the server.": "सर्वर से संपर्क नहीं हो रहा।",
    "Check your internet connection, then try again.": "इंटरनेट जाँचें, फिर कोशिश करें।",
    "Camera isn’t available in this browser.": "इस ब्राउज़र में कैमरा उपलब्ध नहीं है।", "Please upload a photo instead.": "इसकी जगह फ़ोटो अपलोड करें।",
    "Camera access was blocked.": "कैमरे की अनुमति नहीं मिली।", "Allow camera access in your browser, or upload a photo instead.": "ब्राउज़र में कैमरे की अनुमति दें, या फ़ोटो अपलोड करें।",
    "We couldn’t read a medicine name.": "दवा का नाम पढ़ा नहीं जा सका।", "We couldn't identify the medicine.": "दवा पहचानी नहीं जा सकी।", "No text could be read from the photo.": "फ़ोटो से कुछ पढ़ा नहीं जा सका।",

    // Assistant
    "Khurakh Assistant": "Khurakh सहायक", "New chat": "नई बातचीत", "Conversation": "बातचीत", "Ask about a medicine…": "दवा के बारे में पूछें…", "Your question": "आपका सवाल", "Send": "भेजें",
    "Namaste! 👋 How can I help?": "नमस्ते! 👋 मैं कैसे मदद करूँ?",
    "Ask me what a medicine is for, its side effects, or what to be careful about. I can’t diagnose you or prescribe a dose.":
        "पूछिए कि दवा किस काम की है, उसके दुष्प्रभाव क्या हैं, या क्या सावधानी रखनी है। मैं बीमारी नहीं बता सकता और न ही खुराक तय कर सकता हूँ।",
    "Try asking": "ऐसे पूछें", "What is Dolo 650 used for?": "Dolo 650 किस काम आती है?", "Can I take ibuprofen on an empty stomach?": "क्या ibuprofen खाली पेट ले सकते हैं?",
    "Which medicines should not be taken together?": "कौन-सी दवाएँ साथ में नहीं लेनी चाहिए?",
    "AI can make mistakes. Check with a doctor or pharmacist. Emergency:": "AI से गलती हो सकती है। डॉक्टर या फ़ार्मासिस्ट से पूछें। आपातकाल:", "call 112": "112 पर कॉल करें",
    "Who is this for?": "दवा किसके लिए है?", "Optional. Makes answers safer.": "ज़रूरी नहीं। इससे जवाब ज़्यादा सुरक्षित होंगे।",
    "Age": "उम्र", "Child": "बच्चा", "Adult": "वयस्क", "Over 60": "60 से ऊपर", "Pregnant or breastfeeding": "गर्भवती या स्तनपान कराने वाली",
    "Health conditions or allergies": "बीमारी या एलर्जी", "e.g. asthma, penicillin allergy": "जैसे अस्थमा, penicillin से एलर्जी",
    "Medicines already taken": "पहले से ली जा रही दवाएँ", "e.g. metformin, aspirin": "जैसे metformin, aspirin", "Use My medicines": "मेरी दवाएँ भरें",
    "Kept only in this browser tab. Sent to the AI service with your questions, so don’t add names or phone numbers.":
        "यह सिर्फ़ इस टैब में रहता है और सवाल के साथ AI सेवा को भेजा जाता है, इसलिए नाम या फ़ोन नंबर न लिखें।", "Clear details": "जानकारी हटाएँ",
    "Lots of questions right now. Please wait a minute, then try again.": "अभी बहुत सवाल आ रहे हैं। एक मिनट रुककर फिर कोशिश करें।",
    "Sorry, I can’t answer just now. Please try again in a moment.": "माफ़ कीजिए, अभी जवाब नहीं दे सकता। थोड़ी देर बाद कोशिश करें।",
    "I can’t connect right now. Check your internet and try again. In an emergency, call 112.": "अभी कनेक्ट नहीं हो रहा। इंटरनेट जाँचकर फिर कोशिश करें। आपातकाल में 112 पर कॉल करें।",
    "From our medicine list, not AI": "हमारी सूची से, AI से नहीं",
    "This could be an emergency": "यह आपातकाल हो सकता है", "Call an ambulance now. Don’t wait for an online answer.": "अभी एम्बुलेंस बुलाएँ। ऑनलाइन जवाब का इंतज़ार न करें।",
    "Possible overdose or poisoning": "ज़्यादा दवा या ज़हर का असर हो सकता है",
    "Get help now, even if there are no symptoms yet. Keep the strip or bottle with you.": "अभी मदद लें, चाहे कोई लक्षण न हो। पत्ता या बोतल साथ रखें।",
    "You don’t have to face this alone": "आप अकेले नहीं हैं",
    "Please talk to someone now. Tele-MANAS is free, and trained counsellors are there day and night.": "कृपया अभी किसी से बात करें। Tele-MANAS मुफ़्त है और प्रशिक्षित काउंसलर दिन-रात उपलब्ध हैं।",

    // Find care, pharmacies
    "Emergency? Call 112": "इमरजेंसी? 112 पर कॉल करें", "Any specialist": "कोई भी विशेषज्ञ", "Specialist": "विशेषज्ञ", "Call": "कॉल करें", "Closest to you first": "सबसे पास वाले पहले",
    "Hospitals": "अस्पताल", "Clinics": "क्लिनिक", "Doctors": "डॉक्टर", "Dentists": "दाँत के डॉक्टर",
    "These places list this speciality. Call first to check timings.": "इन जगहों पर यह विशेषज्ञ दर्ज हैं। समय जानने के लिए पहले कॉल करें।",
    "No place here lists this speciality, so these are hospitals. Call first to ask.": "यहाँ किसी जगह पर यह विशेषज्ञ दर्ज नहीं हैं, इसलिए ये अस्पताल हैं। पहले कॉल करके पूछ लें।",
    "Find care near you": "पास में इलाज खोजें", "Hospitals, clinics, doctors, dentists and pharmacies in Delhi NCR.": "दिल्ली NCR में अस्पताल, क्लिनिक, डॉक्टर, दाँत के डॉक्टर और दवा दुकानें।",
    "City": "शहर", "Use my location": "मेरी लोकेशन लें", "All": "सभी", "🏥 Hospitals": "🏥 अस्पताल", "🩺 Clinics": "🩺 क्लिनिक", "👩‍⚕️ Doctors": "👩‍⚕️ डॉक्टर", "🦷 Dentists": "🦷 दाँत के डॉक्टर", "💊 Pharmacies": "💊 दवा दुकानें",
    "Hospital": "अस्पताल", "Clinic": "क्लिनिक", "Doctor": "डॉक्टर", "Dentist": "दाँत के डॉक्टर", "Search by name or area": "नाम या इलाके से खोजें", "Search places": "जगह खोजें",
    "Looking for a specialist?": "विशेषज्ञ डॉक्टर चाहिए?", "Search for specialists on Google Maps, with ratings and up-to-date timings.": "Google Maps पर विशेषज्ञ खोजें, रेटिंग और ताज़ा समय के साथ।",
    "Directions ↗": "रास्ता देखें ↗", "Website ↗": "वेबसाइट ↗", "No places found": "कोई जगह नहीं मिली", "Try another category or city, or search on Google Maps.": "दूसरी श्रेणी या शहर चुनें, या Google Maps पर खोजें।",
    "Search Google Maps ↗": "Google Maps पर खोजें ↗", "Show more": "और दिखाएँ", "You are here": "आप यहाँ हैं", "📍 Near you": "📍 आपके पास",
    "Finding your location…": "आपकी लोकेशन ढूँढ रहे हैं…", "Couldn’t get your location. Please pick a city instead.": "लोकेशन नहीं मिली। कृपया शहर चुनें।", "Location isn’t available in this browser": "इस ब्राउज़र में लोकेशन उपलब्ध नहीं है",
    "Place data ©": "जगहों का डेटा ©", "OpenStreetMap contributors": "OpenStreetMap योगदानकर्ता",
    ". Details may be out of date, so please check before visiting. In an emergency, call 112.": "। जानकारी पुरानी हो सकती है, जाने से पहले पता कर लें। आपातकाल में 112 पर कॉल करें।",
    "Pharmacies and labs near you": "पास की दवा दुकानें और लैब", "Near me": "मेरे पास", "Near you": "आपके पास",
    "Delhi NCR: medicine shops, test labs, scan centres and blood banks.": "दिल्ली NCR: दवा दुकानें, जाँच लैब, स्कैन सेंटर और ब्लड बैंक।",
    "Government stores": "सरकारी दुकानें", "Show map": "नक्शा देखें", "Show list": "सूची देखें", "Directions": "रास्ता",
    "Address not listed. Use directions to find it.": "पता उपलब्ध नहीं। रास्ता देखने के लिए बटन दबाएँ।",
    "Pay less at government stores": "सरकारी दुकानों पर कम खर्च",
    "Jan Aushadhi Kendras sell generic medicines with the same active ingredients at lower prices.": "जन औषधि केंद्रों पर उसी असरदार सामग्री वाली जेनेरिक दवाएँ कम दाम पर मिलती हैं।",
    "Show them": "दिखाएँ", "These are the first 120. Search by name or area to find others.": "ये पहले 120 हैं। बाकी के लिए नाम या इलाके से खोजें।",
    "Medicines and tests near you": "पास में दवाएँ और जाँच", "Pharmacies, medicine stores, diagnostic labs, scan centres and blood banks across Delhi NCR.": "दिल्ली NCR में दवा दुकानें, जाँच लैब, स्कैन सेंटर और ब्लड बैंक।",
    "Save on medicines at government stores": "सरकारी दुकानों से सस्ती दवाएँ लें",
    "Jan Aushadhi Kendras are government stores that sell generic medicines with the same active ingredients at lower prices. Government places show a green badge and square pins on the map.":
        "जन औषधि केंद्र सरकारी दुकानें हैं जहाँ उसी सामग्री वाली जेनेरिक दवाएँ कम दाम पर मिलती हैं। सरकारी जगहों पर हरा निशान और नक्शे पर चौकोर पिन दिखती है।",
    "Show government only": "सिर्फ़ सरकारी दिखाएँ", "Within": "दूरी", "Show": "दिखाएँ", "Government or private": "सरकारी या प्राइवेट", "Government": "सरकारी", "Private": "प्राइवेट", "🏛️ Government": "🏛️ सरकारी",
    "Open now": "अभी खुला", "Closed now": "अभी बंद", "Open 24×7": "24×7 खुला", "Hours not listed": "समय उपलब्ध नहीं", "Name, chain, area or PIN": "नाम, इलाका या PIN", "Search pharmacies and labs": "दवा दुकान और लैब खोजें",
    "Pharmacies": "दवा दुकानें", "Medicine store": "मेडिकल स्टोर", "Medicine stores": "मेडिकल स्टोर", "Medical supplies": "मेडिकल सामान", "Diagnostic lab": "जाँच लैब", "Labs": "लैब", "Imaging & scans": "एक्स-रे और स्कैन", "Blood bank": "ब्लड बैंक", "Blood banks": "ब्लड बैंक",
    "Jan Aushadhi Kendra: generic medicines at government prices.": "जन औषधि केंद्र: सरकारी दाम पर जेनेरिक दवाएँ।", "Sample collection point: samples are tested at another lab.": "सैंपल यहाँ लिया जाता है, जाँच दूसरी लैब में होती है।",
    "Nothing found with these filters": "इन फ़िल्टर से कुछ नहीं मिला", "Try another city or type.": "दूसरा शहर या प्रकार चुनें।",
    ". Opening hours and government status come from OpenStreetMap and may be missing or out of date; a place is shown as government only when it is marked so or its name is a known government scheme. Please check before visiting.":
        "। खुलने का समय और सरकारी होने की जानकारी OpenStreetMap से है और अधूरी या पुरानी हो सकती है। जाने से पहले पता कर लें।",

    "Delhi": "दिल्ली", "Gurugram": "गुरुग्राम", "Ghaziabad": "गाज़ियाबाद", "Noida": "नोएडा", "Greater Noida": "ग्रेटर नोएडा",
    "Jan Aushadhi": "जन औषधि", "Showing": "दिखा रहे हैं:", "Run by the government": "सरकार द्वारा संचालित", "Not marked as government": "सरकारी के रूप में दर्ज नहीं",
    "Pharmacies near you": "पास की दवा दुकानें",

    // Specialists, as used in “Find a …”
    "General physician": "सामान्य डॉक्टर", "Cardiologist": "दिल के डॉक्टर", "Dermatologist": "त्वचा के डॉक्टर", "Gynaecologist": "स्त्री रोग डॉक्टर", "Paediatrician": "बच्चों के डॉक्टर", "Orthopaedic": "हड्डी के डॉक्टर",
    "Eye specialist": "आँख के डॉक्टर", "ENT specialist": "कान-नाक-गला डॉक्टर", "Neurologist": "दिमाग और नसों के डॉक्टर", "Diabetologist": "शुगर के डॉक्टर", "Pulmonologist": "फेफड़ों के डॉक्टर", "Gastroenterologist": "पेट के डॉक्टर",
    "Urologist": "मूत्र रोग डॉक्टर", "Oncologist": "कैंसर के डॉक्टर", "Endocrinologist": "हार्मोन के डॉक्टर", "Psychiatrist": "मानसिक रोग डॉक्टर",

    // About, footer
    "About Khurakh": "Khurakh के बारे में", "Privacy": "गोपनीयता", "Disclaimer": "ज़रूरी सूचना", "Medicine information for everyone.": "सबके लिए दवा की जानकारी।", "Medical disclaimer:": "ज़रूरी सूचना:",
    "Khurakh helps you understand your medicines. Search by name or scan a strip to see composition, uses, side effects and alternatives from a catalogue of over 2.2 lakh medicines. When a medicine isn't in the catalogue, an AI model writes a summary, which is always labelled.":
        "Khurakh आपको अपनी दवाएँ समझने में मदद करता है। नाम से खोजें या पत्ता स्कैन करें और 2.2 लाख से ज़्यादा दवाओं की सूची से सामग्री, उपयोग, दुष्प्रभाव और विकल्प देखें। जो दवा सूची में नहीं है, उसका सारांश AI लिखता है और उस पर हमेशा निशान रहता है।",
    "Photos you scan are only used to read the medicine name and are deleted right after. Recent searches stay in your browser.": "स्कैन की गई फ़ोटो सिर्फ़ दवा का नाम पढ़ने के काम आती है और तुरंत हटा दी जाती है। हाल की खोज आपके ब्राउज़र में ही रहती है।",
    "Your My medicines list stays in your browser. To check for clashes, the medicine names are sent to our server, which doesn’t save them.": "“मेरी दवाएँ” की सूची आपके ब्राउज़र में ही रहती है। टकराव जाँचने के लिए दवाओं के नाम हमारे सर्वर पर भेजे जाते हैं, जो उन्हें सेव नहीं करता।",
    "Questions you ask the assistant, the last few messages and any “Who is this for?” details are sent to our AI provider (Groq) to write the answer. Khurakh doesn’t save them; they stay in your browser tab until you close it or start a new chat.":
        "सहायक से पूछे गए सवाल, पिछले कुछ संदेश और “दवा किसके लिए है?” की जानकारी जवाब लिखने के लिए हमारी AI सेवा (Groq) को भेजी जाती है। Khurakh इन्हें सेव नहीं करता; ये आपके टैब में तब तक रहते हैं जब तक आप उसे बंद न करें या नई बातचीत शुरू न करें।",
    "Khurakh is for education and information only. It is not a substitute for advice from a qualified doctor or pharmacist.": "Khurakh केवल जानकारी के लिए है। यह डॉक्टर या फ़ार्मासिस्ट की सलाह का विकल्प नहीं है।",
    "Khurakh is for informational purposes only and is not a substitute for professional medical advice. Always consult a doctor before starting, stopping or changing any medicine.":
        "Khurakh केवल जानकारी के लिए है और डॉक्टर की सलाह का विकल्प नहीं है। कोई भी दवा शुरू, बंद या बदलने से पहले हमेशा डॉक्टर से पूछें।",
    "Install Khurakh": "Khurakh इंस्टॉल करें", "Open it like an app, even without internet.": "इसे ऐप की तरह खोलें, बिना इंटरनेट भी।", "Install": "इंस्टॉल करें",
    "Too many requests. Please wait a minute and try again.": "बहुत ज़्यादा अनुरोध। एक मिनट रुककर कोशिश करें।",
};

// Text with a changing part. Checked in order when there is no exact match.
const HI_PATTERNS = [
    [/^([\d,]+) places? within (\d+) km of you$/, "आपसे $2 km के अंदर $1 जगहें"],
    [/^([\d,]+) places? in (.+)$/, (m, n, city) => `${HI[city] || city} में ${n} जगहें`],
    [/^You’ve saved (\d+) medicines\. See if any of them clash\.$/, "आपने $1 दवाएँ सेव की हैं। देखें कि कोई आपस में टकराती तो नहीं।"],
    [/^Show (\d+) more$/, "$1 और दिखाएँ"],
    [/^Results for “(.+)”$/, "“$1” के नतीजे"],
    [/^No results for “(.+)”$/, "“$1” नहीं मिली"],
    [/^(\d+) catalogue match(?:es)? · AI summary below$/, "सूची में $1 दवाएँ मिलीं · नीचे AI सारांश"],
    [/^(\d+) catalogue match(?:es)?$/, "सूची में $1 दवाएँ मिलीं"],
    [/^Showing (\d+) medicines? in this category$/, "इस श्रेणी की $1 दवाएँ"],
    [/^([\d,]+) medicines$/, "$1 दवाएँ"],
    [/^Written by AI for “(.+)”; may be incomplete or wrong$/, "“$1” के लिए AI ने लिखा; अधूरा या गलत हो सकता है"],
    [/^“(.+)” isn’t in our catalogue of 2\.2 lakh medicines\.$/, "“$1” हमारी 2.2 लाख दवाओं की सूची में नहीं है।"],
    [/^instead, or see the AI summary\.$/, "या AI सारांश देखें।"],
    [/^Want a plain-language summary of “(.+)”: uses, side effects and precautions\?$/, "“$1” का आसान सारांश चाहिए: उपयोग, दुष्प्रभाव और सावधानियाँ?"],
    [/^Asking the AI about “(.+)”…$/, "“$1” के बारे में AI से पूछ रहे हैं…"],
    [/^The AI doesn’t recognise “(.+)” as a medicine, so it didn’t write a summary\. Check the spelling or scan the strip\.$/, "AI “$1” को दवा के रूप में नहीं पहचानता। वर्तनी जाँचें या पत्ता स्कैन करें।"],
    [/^Added (.+) to compare$/, "$1 तुलना में जोड़ी गई"], [/^Removed (.+) from compare$/, "$1 तुलना से हटाई गई"],
    [/^Added (.+) to My medicines$/, "$1 मेरी दवाओं में जोड़ी गई"], [/^Removed (.+) from My medicines$/, "$1 मेरी दवाओं से हटाई गई"],
    [/^You can compare up to (\d+) medicines$/, "$1 तक दवाओं की तुलना कर सकते हैं"], [/^You can save up to (\d+) medicines$/, "$1 तक दवाएँ सेव कर सकते हैं"],
    [/^1 thing to know about$/, "1 बात ध्यान देने की"],
    [/^(\d+) (?:things?|clash(?:es)?) to know about$/, "$1 बातें ध्यान देने की"],
    [/^Add “(.+)” by name only$/, "सिर्फ़ नाम “$1” जोड़ें"],
    [/^No medicine called “(.+)” found\. Check the spelling on the strip\.$/, "“$1” नाम की दवा नहीं मिली। पत्ते पर वर्तनी जाँचें।"],
    [/^(🩺 )?Find an? (.+?)( near you)?$/, (m, icon, who, near) => `${icon || ""}${near ? "पास के " : ""}${hiSpecialist(who)} खोजें`],
    [/^Emergency: (.*)$/, "आपातकाल: $1"], [/^Emergency:$/, "आपातकाल:"], [/^Ambulance:$/, "एम्बुलेंस:"],
    [/^Showing ([\d,]+) of ([\d,]+) (?:in|near) (.+?)\.$/, (m, n, all, city) => `${city === "you" ? "आपके पास" : (HI[city] || city) + " में"} ${all} में से ${n} दिखा रहे हैं।`],
    [/^([\d,]+) found (?:in|near) (.+?)\.$/, (m, n, city) => `${city === "you" ? "आपके पास" : (HI[city] || city) + " में"} ${n} मिले।`],
    [/^(?:of ([\d,]+)|found) in (.+)$/, (m, all, city) => `${all ? `(कुल ${all}) ` : "मिले, "}${HI[city] || city}`],
    [/^(?:of ([\d,]+)|found) within (\d+) km of you$/, (m, all, km) => `${all ? `(कुल ${all}), ` : "मिले, "}आपसे ${km} km के अंदर`],
    [/^(\d+) government$/, "$1 सरकारी"], [/^(\d+) open now$/, "$1 अभी खुली"], [/^· (\d+) min walk$/, "· $1 मिनट पैदल"],
    [/^Try to .+\.$/, "फ़िल्टर बदलकर या दूरी बढ़ाकर देखें।"],
    [/^We couldn’t check just now\. This result is from (.+)\.$/, "अभी जाँच नहीं हो पाई। यह नतीजा $1 का है।"],
    [/^Sorry, I can’t answer just now\. Please try again in a moment\. (.+)$/, "माफ़ कीजिए, अभी जवाब नहीं दे सकता। $1"],
    [/^Takes (.+)$/, "लेते हैं: $1"],
    [/^The strip mentions (.+); try searching for it\.$/, "पत्ते पर $1 लिखा है; उसे खोजकर देखें।"],
];

// Words used in the uses and side effects of the catalogue.
const HI_TERMS = {
    "nausea": "मतली", "diarrhea": "दस्त", "vomiting": "उल्टी", "headache": "सिरदर्द", "dizziness": "चक्कर आना", "stomach pain": "पेट दर्द", "rash": "चकत्ते", "skin rash": "त्वचा पर चकत्ते", "dryness in mouth": "मुँह सूखना", "sleepiness": "नींद आना", "drowsiness": "सुस्ती", "flatulence": "गैस बनना", "indigestion": "अपच", "dyspepsia": "अपच", "abdominal pain": "पेट दर्द", "constipation": "कब्ज़", "fatigue": "थकान", "tiredness": "थकान", "loss of appetite": "भूख न लगना", "decreased appetite": "भूख कम लगना", "increased appetite": "भूख ज़्यादा लगना", "increased liver enzymes": "लिवर एंज़ाइम बढ़ना", "abnormal liver function tests": "लिवर की जाँच में गड़बड़ी", "heartburn": "सीने में जलन", "allergic reaction": "एलर्जी", "allergy": "एलर्जी", "weakness": "कमज़ोरी", "insomnia (difficulty in sleeping)": "नींद न आना", "insomnia": "नींद न आना", "weight gain": "वज़न बढ़ना", "weight loss": "वज़न घटना", "itching": "खुजली", "blurred vision": "धुंधला दिखना", "tremors": "कँपकँपी", "upset stomach": "पेट खराब", "hypoglycemia (low blood glucose level)": "शुगर कम होना", "joint pain": "जोड़ों का दर्द", "irritation": "जलन", "palpitations": "धड़कन तेज़ महसूस होना", "swelling": "सूजन", "cough": "खाँसी", "edema (swelling)": "सूजन", "edema": "सूजन", "flu-like symptoms": "फ़्लू जैसे लक्षण", "redness": "लाली", "upper respiratory tract infection": "साँस की ऊपरी नली का संक्रमण", "bloating": "पेट फूलना", "stomach pain/epigastric pain": "पेट दर्द", "increased heart rate": "दिल की धड़कन तेज़ होना", "slow heart rate": "दिल की धड़कन धीमी होना", "anemia (low number of red blood cells)": "खून की कमी", "restlessness": "बेचैनी", "sweating": "पसीना आना", "increased sweating": "ज़्यादा पसीना आना", "muscle pain": "मांसपेशियों में दर्द", "decreased blood pressure": "ब्लड प्रेशर कम होना", "hypotension (low blood pressure)": "ब्लड प्रेशर कम होना", "high blood pressure": "ब्लड प्रेशर बढ़ना", "breathlessness": "साँस फूलना", "nervousness": "घबराहट", "depression": "अवसाद (डिप्रेशन)", "confusion": "भ्रम", "fever": "बुखार", "taste change": "स्वाद बदलना", "metallic taste": "मुँह में धातु जैसा स्वाद", "low blood platelets": "प्लेटलेट कम होना", "anxiety": "घबराहट (एंग्ज़ायटी)", "hair loss": "बाल झड़ना", "sore throat": "गले में खराश", "pain in extremities": "हाथ-पैर में दर्द", "dry skin": "त्वचा सूखना", "skin peeling": "त्वचा उतरना", "vertigo": "चक्कर (वर्टिगो)", "memory impairment": "याददाश्त कमज़ोर होना", "urinary tract infection": "पेशाब का संक्रमण", "urticaria": "पित्ती", "hives": "पित्ती", "back pain": "पीठ दर्द", "sedation": "नींद जैसा असर", "no common side effects seen": "कोई आम दुष्प्रभाव नहीं देखा गया", "common cold": "ज़ुकाम", "infection": "संक्रमण", "ankle swelling": "टखनों में सूजन", "burning sensation": "जलन", "hallucination": "भ्रम दिखना या सुनना", "mood changes": "मूड बदलना", "nosebleeds": "नाक से खून", "lightheadedness": "सिर हल्का लगना", "acne": "मुँहासे", "muscle cramp": "मांसपेशियों में ऐंठन", "eye irritation": "आँखों में जलन", "injection site pain": "इंजेक्शन की जगह दर्द",
    "increased potassium level in blood": "खून में पोटैशियम बढ़ना", "difficulty in urination": "पेशाब में दिक्कत", "nasal congestion (stuffy nose)": "बंद नाक", "nasal congestion (blocked nose)": "बंद नाक",
    "bacterial infections": "बैक्टीरिया का संक्रमण", "severe bacterial infections": "बैक्टीरिया का गंभीर संक्रमण", "bacterial skin infections": "त्वचा में बैक्टीरिया का संक्रमण", "bacterial eye infections": "आँख में बैक्टीरिया का संक्रमण", "bacterial & parasitic infections": "बैक्टीरिया और परजीवी संक्रमण", "pain relief": "दर्द से राहत", "gastroesophageal reflux disease (acid reflux)": "एसिड रिफ्लक्स (खट्टी डकार)", "peptic ulcer disease": "पेट का अल्सर", "stomach ulcers": "पेट का अल्सर", "hypertension (high blood pressure)": "हाई ब्लड प्रेशर", "type 2 diabetes mellitus": "टाइप 2 डायबिटीज़", "allergic conditions": "एलर्जी", "sneezing and runny nose due to allergies": "एलर्जी से छींक और बहती नाक", "neuropathic pain": "नसों का दर्द", "heart attack": "दिल का दौरा", "fungal infections": "फंगल संक्रमण", "fungal skin infections": "त्वचा का फंगल संक्रमण", "epilepsy/seizures": "मिर्गी/दौरे", "epilepsy": "मिर्गी", "allergic skin conditions": "त्वचा की एलर्जी", "heart attack and stroke": "दिल का दौरा और स्ट्रोक", "prevention of heart attack and stroke": "दिल के दौरे और स्ट्रोक से बचाव", "anxiety disorder": "घबराहट की बीमारी", "hay fever": "एलर्जी वाला ज़ुकाम", "migraine": "माइग्रेन", "high cholesterol": "हाई कोलेस्ट्रॉल", "angina (heart-related chest pain)": "एंजाइना (दिल से जुड़ा सीने का दर्द)", "schizophrenia": "स्किज़ोफ्रेनिया", "heart failure": "दिल का कमज़ोर होना (हार्ट फ़ेल)", "pain due to muscle spasm": "मांसपेशियों की ऐंठन का दर्द", "muscular pain": "मांसपेशियों का दर्द", "cancer": "कैंसर", "panic disorder": "पैनिक की बीमारी", "dry cough": "सूखी खाँसी", "cough with mucus": "बलगम वाली खाँसी", "inflammatory conditions": "सूजन वाली बीमारियाँ", "stroke": "स्ट्रोक (लकवा)", "malaria": "मलेरिया", "skin disorders": "त्वचा के रोग", "eye disorders": "आँखों के रोग", "acidity": "एसिडिटी", "skin infections": "त्वचा का संक्रमण", "respiratory tract infection": "साँस की नली का संक्रमण", "parasitic infections": "परजीवी संक्रमण", "worm infections": "पेट के कीड़े", "dysentery": "पेचिश", "nutritional deficiencies": "पोषण की कमी", "vitamin b12 deficiency": "विटामिन B12 की कमी", "iron deficiency anemia": "आयरन की कमी से खून की कमी", "gout": "गाउट (यूरिक एसिड)", "osteoarthritis": "जोड़ों का घिसना (ऑस्टियोआर्थराइटिस)", "rheumatoid arthritis": "गठिया", "osteoporosis": "हड्डियों की कमज़ोरी", "moderate to severe pain": "मध्यम से तेज़ दर्द", "psoriasis": "सोरायसिस", "dry eyes": "आँखों का सूखापन", "menstrual pain": "माहवारी का दर्द", "heavy menstrual bleeding": "माहवारी में ज़्यादा खून", "severe allergic reactions": "गंभीर एलर्जी", "bleeding": "खून बहना", "treatment and prevention of blood clots": "खून के थक्के का इलाज और बचाव", "tuberculosis (tb)": "टीबी", "asthma": "अस्थमा (दमा)", "eczema": "एक्ज़िमा", "scabies": "खाज (स्केबीज़)", "glaucoma": "काला मोतिया", "irritable bowel syndrome": "आँतों की संवेदनशीलता (IBS)", "abdominal cramp": "पेट में मरोड़", "nausea and vomiting in pregnancy": "गर्भावस्था में मतली और उल्टी", "muscle relaxation": "मांसपेशियों को आराम", "female infertility": "महिला बांझपन", "chronic obstructive pulmonary disease (copd)": "COPD (फेफड़ों की पुरानी बीमारी)", "diabetic nerve pain": "शुगर से नसों का दर्द", "erectile dysfunction": "स्तंभन दोष", "headache relief": "सिरदर्द से राहत", "fever reduction": "बुखार कम करना",
};

const TR_KEYS = new Map(Object.entries(HI).map(([en, hi]) => [en, hi]));
const hiSpecialist = (who) => {
    const found = Object.keys(HI).find((k) => k.toLowerCase() === who.toLowerCase());
    return found ? HI[found] : who;
};

/** Hindi for a piece of interface text, or the text itself. */
function tr(text) {
    if (LANG !== "hi") return text;
    const key = String(text).replace(/\s+/g, " ").trim();
    if (!key) return text;
    let out = TR_KEYS.get(key);
    if (out === undefined) {
        const hit = HI_PATTERNS.find(([re]) => re.test(key));
        // "🧪 Labs": the picture stays, the word is looked up.
        const [, icon, word] = key.match(/^([^\p{L}\p{N}\s]+) (.+)$/u) || [];
        if (hit) out = key.replace(hit[0], hit[1]);
        else if (word && TR_KEYS.has(word)) out = `${icon} ${TR_KEYS.get(word)}`;
        else return text;
    }
    return String(text).match(/^\s*/)[0] + out + String(text).match(/\s*$/)[0];
}

/** Hindi for a comma-separated list of uses or side effects; unknown terms stay in English. */
function trTerms(text) {
    if (LANG !== "hi") return text;
    // Commas inside brackets belong to one term.
    return String(text).split(/,\s*(?![^(]*\))/).map((t) => HI_TERMS[t.trim().toLowerCase()] || t.trim()).join(", ");
}

/* Translate the page as it changes. */
if (LANG === "hi") {
    document.documentElement.lang = "hi";
    const SKIP = "script,style,textarea,[data-no-i18n],.bubble";
    const ATTRS = ["placeholder", "aria-label", "title"];
    const set = (el, name) => {
        const value = el.getAttribute(name), out = tr(value);
        if (out !== value) el.setAttribute(name, out);
    };
    const walk = (node) => {
        if (node.nodeType === Node.TEXT_NODE) {
            if (node.parentElement?.closest(SKIP) && !node.parentElement.closest("[data-i18n]")) return;
            const out = tr(node.data);
            if (out !== node.data) node.data = out;
            return;
        }
        if (node.nodeType !== Node.ELEMENT_NODE || node.matches("script,style")) return;
        ATTRS.forEach((a) => node.hasAttribute(a) && set(node, a));
        node.childNodes.forEach(walk);
    };
    const start = () => {
        document.title = tr(document.title);
        walk(document.body);
        new MutationObserver((list) => list.forEach((m) => {
            if (m.type === "characterData") walk(m.target);
            else if (m.type === "attributes") set(m.target, m.attributeName);
            else m.addedNodes.forEach(walk);
        })).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
}
