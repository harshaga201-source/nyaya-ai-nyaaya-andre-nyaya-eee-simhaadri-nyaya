"""Localized deterministic response templates.

This module is used by the offline / no-API-key legal engine so that answers are
actually produced in the language selected by the citizen instead of always
falling back to English. Statutory names and section numbers are intentionally
kept in English inside brackets, as required for legal accuracy.
"""

from typing import Dict, List

DISCLAIMER = "Legal information, not legal advice."

# Category keys: police, traffic, fir, consumer, rti, default
L10N: Dict[str, Dict[str, object]] = {
    "en": {
        "intro": 'According to statutory Indian law, the relevant provisions for your question "{query}" are:',
        "safeguards_heading": "Key Citizen Safeguards & Statutory Rights:",
        "source_label": "Statutory text",
        "note": "(Note: The Indian Penal Code is replaced by the Bharatiya Nyaya Sanhita; CrPC by the Bharatiya Nagarik Suraksha Sanhita; and the Indian Evidence Act by the Bharatiya Sakshya Adhiniyam.)",
        "no_sources": (
            "The available statutory sources do not cover this specific question. "
            "For formal legal counsel, please consult a verified advocate or call the "
            "Government of India Tele-Law toll-free helpline at 14454.\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• Grounds of arrest and bailability must be communicated immediately [BNSS Section 47 (CrPC S.50)].",
                "• An arrest memo must be prepared and a family member informed without delay [BNSS Section 36 (CrPC S.41B)].",
                "• You have the right to consult an advocate of your choice during interrogation [BNSS Section 38 (CrPC S.41D)].",
            ],
            "traffic": [
                "• Presenting documents through DigiLocker or mParivahan is legally valid [MVA Section 130].",
                "• A compliant helmet is mandatory for rider and pillion; violations attract a fine [MVA Sections 129, 194D].",
                "• E-challans can be contested online through Virtual Courts [MVA Section 208].",
            ],
            "fir": [
                "• A Zero FIR can be registered at ANY police station, irrespective of jurisdiction [BNSS Section 173 (CrPC S.154)].",
                "• The police must record the complaint and transfer it to the jurisdictional station.",
            ],
            "consumer": [
                "• A store cannot refuse a refund for a defective product; it is an unfair trade practice [Consumer Protection Act, Section 2(47)].",
                "• Consumer complaints can be filed online through e-Daakhil [Consumer Protection Act, Section 35].",
            ],
            "rti": [
                "• The Public Information Officer must reply within 30 days (48 hours for life or liberty) [RTI Act, Section 7].",
                "• Unjustified delay can attract a penalty of up to ₹25,000 on the officer [RTI Act, Section 20].",
            ],
            "family": [
                "• Divorce and matrimonial relief are governed by the Hindu Marriage Act, 1955 (S.13) or the Special Marriage Act, 1954 (S.27) [Hindu Marriage Act, Section 13].",
                "• A wife, children and parents can claim maintenance [Hindu Adoptions and Maintenance Act, Sections 18, 20; BNSS Section 144].",
                "• Daughters have equal coparcenary rights in ancestral property [Hindu Succession Act, Section 6].",
                "• Domestic violence relief includes protection, residence and monetary orders [PWDVA, Sections 18-20].",
                "• Child marriage is voidable and punishable [Prohibition of Child Marriage Act, Sections 3, 9, 10].",
            ],
            "labour": [
                "• Wages must be paid within the statutory time limit; unpaid wages can be claimed under the Code on Wages [Code on Wages, Sections 17, 45].",
                "• Retrenchment requires the statutory conditions, notice and compensation [Industrial Relations Code, Sections 70, 79].",
                "• Gratuity is payable after five years of continuous service [Code on Social Security, Section 53].",
                "• Eligible women employees can claim maternity benefit [Code on Social Security, Section 60].",
            ],
            "property": [
                "• A lease is governed by the Transfer of Property Act; termination generally requires a valid notice to quit [Transfer of Property Act, Sections 106, 111].",
                "• Sale of immovable property requires a registered sale deed [Transfer of Property Act, Section 54; Registration Act, Section 17].",
                "• Security deposits are usually governed by the State Rent Control Act and the rent agreement; preserve receipts and written notices.",
            ],
            "business": [
                "• A dishonoured cheque can support a complaint under Section 138 of the Negotiable Instruments Act within the limitation period [Negotiable Instruments Act, Section 138].",
                "• Breach of contract remedies include damages and compensation [Indian Contract Act, Sections 73, 74].",
                "• A partnership is governed by the Indian Partnership Act; registration is optional but affects enforceability [Indian Partnership Act, Sections 4, 58, 69].",
            ],
            "cyber": [
                "• Identity theft and cheating by personation online are punishable [IT Act, Sections 66C, 66D].",
                "• Report cyber fraud immediately at cybercrime.gov.in and call 1930 for payment fraud.",
                "• Personal data processing obligations are under the DPDP Act [DPDP Act, Sections 5, 6, 8].",
            ],
            "education": [
                "• RTE guarantees free and compulsory education for children aged 6-14 [RTE Act, Sections 3, 12].",
                "• No capitation fee or screening procedure is permitted for admission [RTE Act, Section 13].",
                "• Denial of admission can be challenged before the local education authority [RTE Act, Section 15].",
            ],
            "identity": [
                "• Passport applications and issue are governed by the Passports Act [Passports Act, Sections 5, 4].",
                "• Aadhaar enrolment and authentication are governed by the Aadhaar Act; Aadhaar is not proof of citizenship [Aadhaar Act, Sections 3, 8, 9].",
            ],
            "utility": [
                "• Electricity supply can be disconnected only in accordance with the Act, generally for non-payment after notice [Electricity Act, Section 56].",
                "• Complain about meter or supply standards to the licensee and the Electricity Ombudsman [Electricity Act, Sections 55, 57].",
            ],
            "child": [
                "• Child sexual abuse is punishable under POCSO [POCSO Act, Sections 3, 4, 7].",
                "• Children in conflict with law are dealt with by the Juvenile Justice Board [JJ Act, Sections 4, 14, 18].",
                "• Child marriage is voidable and punishable [Prohibition of Child Marriage Act, Sections 3, 9, 10].",
            ],
            "senior": [
                "• Parents and senior citizens can apply to the Maintenance Tribunal for monthly maintenance [Senior Citizens Act, Sections 4, 5, 9].",
                "• Maintenance orders are enforceable against the children or relatives [Senior Citizens Act, Section 11].",
            ],
            "food": [
                "• Eligible households have a right to subsidised foodgrains under the NFSA [NFSA, Section 3].",
                "• State Governments identify priority households for distribution [NFSA, Section 10].",
            ],
            "livelihood": [
                "• Street vendors are protected from arbitrary eviction and relocation [Street Vendors Act, Sections 3, 18].",
                "• A certificate of vending is required, and relocation entitles the vendor to a new site [Street Vendors Act, Sections 4, 13].",
            ],
            "default": [
                "• Eligible citizens can get free legal aid under Section 12 of the Legal Services Authorities Act. Call Tele-Law at 14454.",
            ],
        },
    },
    "hi": {
        "intro": 'भारतीय वैधानिक कानून के अनुसार, आपके प्रश्न "{query}" के संदर्भ में विधिक प्रावधान निम्नलिखित हैं:',
        "safeguards_heading": "नागरिकों के लिए मुख्य वैधानिक सुरक्षा उपाय:",
        "source_label": "वैधानिक पाठ",
        "note": "(नोट: IPC को BNS, CrPC को BNSS और भारतीय साक्ष्य अधिनियम को BSA द्वारा प्रतिस्थापित किया गया है।)",
        "no_sources": (
            "उपलब्ध वैधानिक स्रोत इस विशिष्ट प्रश्न को कवर नहीं करते हैं। "
            "औपचारिक कानूनी सलाह के लिए, कृपया किसी सत्यापित अधिवक्ता से परामर्श लें या "
            "भारत सरकार की टेली-लॉ हेल्पलाइन 14454 पर संपर्क करें।\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• गिरफ्तारी के आधार और जमानत की पात्रता तुरंत बतानी होगी [BNSS Section 47 (CrPC S.50)]।",
                "• गिरफ्तारी मेमो बनाकर परिवार को तुरंत सूचित करना अनिवार्य है [BNSS Section 36 (CrPC S.41B)]।",
                "• पूछताछ के दौरान अपने पसंद के वकील से परामर्श करने का अधिकार है [BNSS Section 38 (CrPC S.41D)]।",
                "• महिलाओं को सूर्यास्त के बाद केवल असाधारण परिस्थितियों में, मजिस्ट्रेट की पूर्व अनुमति से महिला पुलिस अधिकारी द्वारा गिरफ्तार किया जा सकता है [BNSS Section 43]।",
            ],
            "traffic": [
                "• डिजिलॉकर या एम-परिवहन से दस्तावेज दिखाना पूरी तरह वैध है [MVA Section 130]।",
                "• हेलमेट पहनना अनिवार्य है; उल्लंघन पर जुर्माना लगेगा [MVA Sections 129, 194D]।",
                "• ई-चालान का ऑनलाइन वर्चुअल कोर्ट के माध्यम से विरोध किया जा सकता है [MVA Section 208]।",
            ],
            "fir": [
                "• किसी भी पुलिस थाने में जीरो एफआईआर दर्ज कराई जा सकती है [BNSS Section 173 (CrPC S.154)]।",
                "• पुलिस शिकायत दर्ज कर उसे संबंधित थाने को भेजने के लिए बाध्य है।",
            ],
            "consumer": [
                "• दोषपूर्ण उत्पाद पर रिफंड से मना करना अनुचित व्यापार व्यवहार है [Consumer Protection Act, Section 2(47)]।",
                "• उपभोक्ता शिकायत ई-दाखिल पोर्टल से ऑनलाइन दर्ज की जा सकती है [Consumer Protection Act, Section 35]।",
            ],
            "rti": [
                "• सूचना अधिकारी को 30 दिनों के भीतर (जीवन या स्वतंत्रता के मामले में 48 घंटे) जवाब देना होगा [RTI Act, Section 7]।",
                "• बिना कारण देरी पर अधिकारी पर ₹25,000 तक जुर्माना लग सकता है [RTI Act, Section 20]।",
            ],
            "family": [
                "• तलाक और वैवाहिक राहत हिंदू विवाह अधिनियम, 1955 (धारा 13) या विशेष विवाह अधिनियम, 1954 (धारा 27) के अंतर्गत आती है [Hindu Marriage Act, Section 13]।",
                "• पत्नी, बच्चे और माता-पिता भरण-पोषण का दावा कर सकते हैं [Hindu Adoptions and Maintenance Act, Sections 18, 20; BNSS Section 144]।",
                "• पुत्रियों को पैतृक संपत्ति में समान अधिकार है [Hindu Succession Act, Section 6]।",
                "• घरेलू हिंसा में संरक्षण, निवास और आर्थिक राहत के आदेश मिल सकते हैं [PWDVA, Sections 18-20]।",
                "• बाल विवाह अमान्यकरणीय और दंडनीय है [Prohibition of Child Marriage Act, Sections 3, 9, 10]।",
            ],
            "labour": [
                "• वेतन निर्धारित समय सीमा में देना अनिवार्य है; बकाया वेतन का दावा श्रम संहिता के तहत करें [Code on Wages, Sections 17, 45]।",
                "• छंटनी के लिए वैधानिक शर्तें, नोटिस और मुआवज़ा आवश्यक है [Industrial Relations Code, Sections 70, 79]।",
                "• पाँच वर्ष की निरंतर सेवा के बाद ग्रेच्युटी देय है [Code on Social Security, Section 53]।",
                "• पात्र महिला कर्मचारी मातृत्व लाभ का दावा कर सकती हैं [Code on Social Security, Section 60]।",
            ],
            "property": [
                "• किरायेदारी स्थानांतरण अधिनियम के अंतर्गत है; समाप्ति के लिए वैध नोटिस आवश्यक है [Transfer of Property Act, Sections 106, 111]।",
                "• अचल संपत्ति की बिक्री के लिए पंजीकृत विक्रय विलेख आवश्यक है [Transfer of Property Act, Section 54; Registration Act, Section 17]।",
                "• सुरक्षा जमा पर सामान्यतः राज्य किराया नियंत्रण अधिनियम और किराया अनुबंध लागू होता है; रसीदें और लिखित नोटिस सुरक्षित रखें।",
            ],
            "business": [
                "• अनादृत चेक पर सीमा अवधि के भीतर धारा 138 के तहत शिकायत की जा सकती है [Negotiable Instruments Act, Section 138]।",
                "• अनुबंध भंग पर हर्जाना और मुआवज़ा मिल सकता है [Indian Contract Act, Sections 73, 74]।",
                "• साझेदारी भारतीय साझेदारी अधिनियम के अंतर्गत है; पंजीकरण वैकल्पिक है पर प्रवर्तनीयता को प्रभावित करता है [Indian Partnership Act, Sections 4, 58, 69]।",
            ],
            "cyber": [
                "• ऑनलाइन पहचान चोरी और प्रतिरूपण से धोखाधड़ी दंडनीय है [IT Act, Sections 66C, 66D]।",
                "• साइबर धोखाधड़ी की शिकायत cybercrime.gov.in पर करें और भुगतान धोखाधड़ी के लिए 1930 पर कॉल करें।",
                "• व्यक्तिगत डेटा के प्रसंस्करण पर DPDP अधिनियम लागू होता है [DPDP Act, Sections 5, 6, 8]।",
            ],
            "education": [
                "• RTE 6-14 वर्ष के बच्चों को मुफ्त और अनिवार्य शिक्षा की गारंटी देता है [RTE Act, Sections 3, 12]।",
                "• प्रवेश में कैपिटेशन फीस या स्क्रीनिंग प्रतिबंधित है [RTE Act, Section 13]।",
                "• प्रवेश से इनकार पर स्थानीय शिक्षा अधिकारी से शिकायत करें [RTE Act, Section 15]।",
            ],
            "identity": [
                "• पासपोर्ट आवेदन और जारी करना पासपोर्ट अधिनियम के अंतर्गत है [Passports Act, Sections 5, 4]।",
                "• आधार नामांकन और प्रमाणीकरण आधार अधिनियम के अंतर्गत है; आधार नागरिकता का प्रमाण नहीं है [Aadhaar Act, Sections 3, 8, 9]।",
            ],
            "utility": [
                "• बिजली कनेक्शन केवल अधिनियम के अनुसार, सामान्यतः बकाया पर नोटिस के बाद, काटा जा सकता है [Electricity Act, Section 56]।",
                "• मीटर या आपूर्ति की गुणवत्ता की शिकायत लाइसेंसी और बिजली लोकपाल से करें [Electricity Act, Sections 55, 57]।",
            ],
            "child": [
                "• बाल यौन शोषण POCSO के तहत दंडनीय है [POCSO Act, Sections 3, 4, 7]।",
                "• कानून से टकराव में बच्चों के मामले किशोर न्याय बोर्ड में जाते हैं [JJ Act, Sections 4, 14, 18]।",
                "• बाल विवाह अमान्यकरणीय और दंडनीय है [Prohibition of Child Marriage Act, Sections 3, 9, 10]।",
            ],
            "senior": [
                "• माता-पिता और वरिष्ठ नागरिक भरण-पोषण न्यायाधिकरण में मासिक भरण-पोषण के लिए आवेदन कर सकते हैं [Senior Citizens Act, Sections 4, 5, 9]।",
                "• भरण-पोषण आदेश संतान या संबंधियों पर प्रवर्तनीय है [Senior Citizens Act, Section 11]।",
            ],
            "food": [
                "• पात्र परिवारों को NFSA के तहत रियायती खाद्यान्न का अधिकार है [NFSA, Section 3]।",
                "• राज्य सरकार प्राथमिकता वाले परिवारों की पहचान करती है [NFSA, Section 10]।",
            ],
            "livelihood": [
                "• फेरीवालों को मनमानी बेदखली और स्थानांतरण से संरक्षण है [Street Vendors Act, Sections 3, 18]।",
                "• वेंडिंग प्रमाणपत्र आवश्यक है; स्थानांतरण पर नया स्थान मिलना चाहिए [Street Vendors Act, Sections 4, 13]।",
            ],
            "default": [
                "• पात्र नागरिक विधिक सेवा प्राधिकरण अधिनियम की धारा 12 के तहत मुफ्त कानूनी सहायता प्राप्त कर सकते हैं। टेली-लॉ 14454 पर कॉल करें।",
            ],
        },
    },
    "ta": {
        "intro": 'இந்தியச் சட்டத்தின்படி, உங்கள் கேள்வி "{query}" தொடர்பான சட்ட விதிகள் கீழே உள்ளன:',
        "safeguards_heading": "குடிமக்களுக்கான முக்கிய சட்டப் பாதுகாப்புகள்:",
        "source_label": "சட்ட வாசகம்",
        "note": "(குறிப்பு: IPC → BNS, CrPC → BNSS, இந்திய சாட்சியச் சட்டம் → BSA ஆக மாற்றப்பட்டுள்ளது.)",
        "no_sources": (
            "கிடைக்கக்கூடிய விதிகள் இந்தக் கேள்வியை உள்ளடக்கவில்லை. "
            "முறையான சட்ட ஆலோசனைக்கு தகுதியான வழக்கறிஞரை அணுகவும் அல்லது "
            "தொலை-சட்ட உதவி எண் 14454 ஐ அழைக்கவும்.\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• கைதுக்கான துல்லியமான காரணங்களையும் ஜாமீன் விவரத்தையும் உடனடியாகத் தெரிவிக்க வேண்டும் [BNSS Section 47].",
                "• கைது நினைவுக் குறிப்பை (Arrest Memo) தயாரித்து குடும்பத்தினருக்கு உடனடியாகத் தெரிவிக்க வேண்டும் [BNSS Section 36].",
                "• விசாரணையின்போது தேர்ந்தெடுத்த வழக்கறிஞரைச் சந்திக்க உரிமை உண்டு [BNSS Section 38].",
            ],
            "traffic": [
                "• DigiLocker அல்லது mParivahan மூலம் ஆவணங்களைக் காட்டுவது சட்டப்படி செல்லும் [MVA Section 130].",
                "• ஹெல்மெட் அணிவது கட்டாயம்; மீறினால் அபராதம் [MVA Sections 129, 194D].",
                "• e-சலான் போட்டியை ஆன்லைன் விர்ச்சுவல் நீதிமன்றம் மூலம் எதிர்க்கலாம் [MVA Section 208].",
            ],
            "fir": [
                "• எந்தக் காவல்நிலையத்திலும் Zero FIR பதிவு செய்யலாம் [BNSS Section 173].",
                "• காவல்துறை புகாரைப் பதிவு செய்து சம்பந்தப்பட்ட நிலையத்திற்கு அனுப்ப வேண்டும்.",
            ],
            "consumer": [
                "• குறைபாடுள்ள பொருளுக்கு பணத்தைத் திரும்பப் பெற மறுக்க முடியாது; இது நியாயமற்ற வணிக நடைமுறை [CPA Section 2(47)].",
                "• e-Daakhil மூலம் ஆன்லைனில் புகார் அளிக்கலாம் [CPA Section 35].",
            ],
            "rti": [
                "• தகவல் அறியும் உரிமை விண்ணப்பத்திற்கு 30 நாட்களுக்குள் பதிலளிக்க வேண்டும் [RTI Act Section 7].",
                "• தாமதத்திற்கு அதிகாரிக்கு ₹25,000 வரை அபராதம் [RTI Act Section 20].",
            ],
            "default": [
                "• தகுதியுள்ள குடிமக்களுக்கு இலவச சட்ட உதவி கிடைக்கும்; 14454 ஐ அழைக்கவும் [Legal Services Authorities Act Section 12].",
            ],
        },
    },
    "te": {
        "intro": 'భారతీయ చట్టం ప్రకారం, మీ ప్రశ్న "{query}"కు సంబంధించిన చట్టపరమైన నిబంధనలు క్రింద ఉన్నాయి:',
        "safeguards_heading": "పౌరులకు ముఖ్యమైన చట్టపరమైన రక్షణలు:",
        "source_label": "చట్టపరమైన పాఠ్యం",
        "note": "(గమనిక: IPC → BNS, CrPC → BNSS, భారతీయ సాక్ష్య చట్టం → BSAగా మార్చబడ్డాయి.)",
        "no_sources": (
            "అందుబాటులో ఉన్న చట్టపరమైన మూలాలు ఈ ప్రశ్నను కవర్ చేయవు. "
            "అధికారిక చట్టపరమైన సలహా కోసం అర్హత కలిగిన న్యాయవాదిని సంప్రదించండి లేదా "
            "టెలి-లా ఉచిత హెల్ప్‌లైన్ 14454కు కాల్ చేయండి.\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• అరెస్టుకు గల ఖచ్చితమైన కారణాలు మరియు బెయిల్ వివరాలను వెంటనే తెలియజేయాలి [BNSS Section 47].",
                "• అరెస్ట్ మెమో తయారు చేసి కుటుంబ సభ్యులకు వెంటనే సమాచారం ఇవ్వాలి [BNSS Section 36].",
                "• విచారణ సమయంలో తాను ఎంచుకున్న న్యాయవాదిని కలవడానికి హక్కు ఉంది [BNSS Section 38].",
            ],
            "traffic": [
                "• DigiLocker లేదా mParivahan ద్వారా పత్రాలు చూపించడం చట్టబద్ధం [MVA Section 130].",
                "• హెల్మెట్ ధరించడం తప్పనిసరి; ఉల్లంఘనకు జరిమానా [MVA Sections 129, 194D].",
                "• ఈ-చలాన్‌ను ఆన్‌లైన్ వర్చువల్ కోర్టు ద్వారా సవాలు చేయవచ్చు [MVA Section 208].",
            ],
            "fir": [
                "• ఏ పోలీస్ స్టేషన్‌లో అయినా Zero FIR నమోదు చేయవచ్చు [BNSS Section 173].",
                "• పోలీసులు ఫిర్యాదును నమోదు చేసి సంబంధిత స్టేషన్‌కు పంపాలి.",
            ],
            "consumer": [
                "• లోపభూయిష్ట వస్తువుపై రిఫండ్‌ను నిరాకరించడం అన్యాయమైన వాణిజ్య పద్ధతి [CPA Section 2(47)].",
                "• e-Daakhil ద్వారా ఆన్‌లైన్‌లో ఫిర్యాదు చేయవచ్చు [CPA Section 35].",
            ],
            "rti": [
                "• సమాచార హక్కు దరఖాస్తుకు 30 రోజుల్లోగా సమాధానం ఇవ్వాలి [RTI Act Section 7].",
                "• ఆలస్యానికి అధికారిపై ₹25,000 వరకు జరిమానా [RTI Act Section 20].",
            ],
            "default": [
                "• అర్హత కలిగిన పౌరులు ఉచిత న్యాయ సహాయం పొందవచ్చు; 14454కు కాల్ చేయండి [Legal Services Authorities Act Section 12].",
            ],
        },
    },
    "kn": {
        "intro": 'ಭಾರತೀಯ ಕಾನೂನಿನ ಪ್ರಕಾರ, ನಿಮ್ಮ ಪ್ರಶ್ನೆ "{query}" ಗೆ ಸಂಬಂಧಿಸಿದ ಕಾನೂನು ನಿಬಂಧನೆಗಳು ಕೆಳಗಿವೆ:',
        "safeguards_heading": "ನಾಗರಿಕರಿಗೆ ಪ್ರಮುಖ ಕಾನೂನು ರಕ್ಷಣೆಗಳು:",
        "source_label": "ಕಾನೂನು ಪಠ್ಯ",
        "note": "(ಸೂಚನೆ: IPC → BNS, CrPC → BNSS, ಭಾರತೀಯ ಸಾಕ್ಷ್ಯ ಕಾಯ್ದೆ → BSA ಆಗಿ ಬದಲಾಗಿದೆ.)",
        "no_sources": (
            "ಲಭ್ಯವಿರುವ ಕಾನೂನು ಮೂಲಗಳು ಈ ಪ್ರಶ್ನೆಯನ್ನು ಒಳಗೊಂಡಿಲ್ಲ. "
            "ಅಧಿಕೃತ ಕಾನೂನು ಸಲಹೆಗಾಗಿ ಅರ್ಹ ವಕೀಲರನ್ನು ಸಂಪರ್ಕಿಸಿ ಅಥವಾ "
            "ಟೆಲಿ-ಲಾ ಉಚಿತ ಸಹಾಯವಾಣಿ 14454 ಗೆ ಕರೆ ಮಾಡಿ.\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• ಬಂಧನದ ನಿಖರ ಕಾರಣಗಳು ಮತ್ತು ಜಾಮೀನು ಮಾಹಿತಿಯನ್ನು ತಕ್ಷಣ ತಿಳಿಸಬೇಕು [BNSS Section 47].",
                "• ಬಂಧನ ಮೆಮೊ ಸಿದ್ಧಪಡಿಸಿ ಕುಟುಂಬ ಸದಸ್ಯರಿಗೆ ತಕ್ಷಣ ಮಾಹಿತಿ ನೀಡಬೇಕು [BNSS Section 36].",
                "• ವಿಚಾರಣೆ ವೇಳೆ ತಾವು ಆಯ್ಕೆ ಮಾಡಿದ ವಕೀಲರನ್ನು ಸಂಪರ್ಕಿಸುವ ಹಕ್ಕಿದೆ [BNSS Section 38].",
            ],
            "traffic": [
                "• DigiLocker ಅಥವಾ mParivahan ಮೂಲಕ ದಾಖಲೆಗಳನ್ನು ತೋರಿಸುವುದು ಕಾನೂನುಬದ್ಧ [MVA Section 130].",
                "• ಹೆಲ್ಮೆಟ್ ಧರಿಸುವುದು ಕಡ್ಡಾಯ; ಉಲ್ಲಂಘನೆಗೆ ದಂಡ [MVA Sections 129, 194D].",
                "• ಇ-ಚಲಾನ್ ಅನ್ನು ಆನ್‌ಲೈನ್ ವರ್ಚುವಲ್ ನ್ಯಾಯಾಲಯದ ಮೂಲಕ ಪ್ರಶ್ನಿಸಬಹುದು [MVA Section 208].",
            ],
            "fir": [
                "• ಯಾವುದೇ ಪೊಲೀಸ್ ಠಾಣೆಯಲ್ಲಿ Zero FIR ದಾಖಲಿಸಬಹುದು [BNSS Section 173].",
                "• ಪೊಲೀಸರು ದೂರನ್ನು ದಾಖಲಿಸಿ ಸಂಬಂಧಿತ ಠಾಣೆಗೆ ಕಳುಹಿಸಬೇಕು.",
            ],
            "consumer": [
                "• ದೋಷಯುಕ್ತ ಉತ್ಪನ್ನಕ್ಕೆ ಮರುಪಾವತಿಯನ್ನು ನಿರಾಕರಿಸುವುದು ಅನ್ಯಾಯದ ವ್ಯಾಪಾರ ಪದ್ಧತಿ [CPA Section 2(47)].",
                "• e-Daakhil ಮೂಲಕ ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ದೂರು ಸಲ್ಲಿಸಬಹುದು [CPA Section 35].",
            ],
            "rti": [
                "• ಮಾಹಿತಿ ಹಕ್ಕು ಅರ್ಜಿಗೆ 30 ದಿನಗಳೊಳಗೆ ಉತ್ತರ ನೀಡಬೇಕು [RTI Act Section 7].",
                "• ವಿಳಂಬಕ್ಕೆ ಅಧಿಕಾರಿಗೆ ₹25,000 ವರೆಗೆ ದಂಡ [RTI Act Section 20].",
            ],
            "default": [
                "• ಅರ್ಹ ನಾಗರಿಕರು ಉಚಿತ ಕಾನೂನು ಸಹಾಯ ಪಡೆಯಬಹುದು; 14454 ಗೆ ಕರೆ ಮಾಡಿ [Legal Services Authorities Act Section 12].",
            ],
        },
    },
    "ml": {
        "intro": 'ഇന്ത്യൻ നിയമപ്രകാരം, നിങ്ങളുടെ ചോദ്യം "{query}" സംബന്ധിച്ച നിയമവ്യവസ്ഥകൾ താഴെ നൽകുന്നു:',
        "safeguards_heading": "പൗരന്മാർക്കുള്ള പ്രധാന നിയമസംരക്ഷണങ്ങൾ:",
        "source_label": "നിയമപാഠം",
        "note": "(കുറിപ്പ്: IPC → BNS, CrPC → BNSS, ഇന്ത്യൻ തെളിവ് നിയമം → BSA എന്നിവയായി മാറ്റിയിട്ടുണ്ട്.)",
        "no_sources": (
            "ലഭ്യമായ നിയമസ്രോതസ്സുകൾ ഈ ചോദ്യം ഉൾക്കൊള്ളുന്നില്ല. "
            "ഔദ്യോഗിക നിയമോപദേശത്തിന് യോഗ്യതയുള്ള അഭിഭാഷകനെ സമീപിക്കുക അല്ലെങ്കിൽ "
            "ടെലി-ലോ സൗജന്യ ഹെൽപ്‌ലൈൻ 14454 വിളിക്കുക.\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• അറസ്റ്റിന്റെ കൃത്യമായ കാരണങ്ങളും ജാമ്യവിവരവും ഉടൻ അറിയിക്കണം [BNSS Section 47].",
                "• അറസ്റ്റ് മെമോ തയ്യാറാക്കി കുടുംബാംഗങ്ങളെ ഉടൻ അറിയിക്കണം [BNSS Section 36].",
                "• ചോദ്യം ചെയ്യലിനിടെ താൻ തിരഞ്ഞെടുത്ത അഭിഭാഷകനെ കാണാനുള്ള അവകാശമുണ്ട് [BNSS Section 38].",
            ],
            "traffic": [
                "• DigiLocker അല്ലെങ്കിൽ mParivahan വഴി രേഖകൾ കാണിക്കുന്നത് നിയമപരമായി സാധുതയുള്ളതാണ് [MVA Section 130].",
                "• ഹെൽമെറ്റ് ധരിക്കുന്നത് നിർബന്ധമാണ്; ലംഘനത്തിന് പിഴ [MVA Sections 129, 194D].",
                "• ഇ-ചലാൻ ഓൺലൈൻ വെർച്വൽ കോടതി വഴി ചോദ്യം ചെയ്യാം [MVA Section 208].",
            ],
            "fir": [
                "• ഏത് പോലീസ് സ്റ്റേഷനിലും Zero FIR രജിസ്റ്റർ ചെയ്യാം [BNSS Section 173].",
                "• പോലീസ് പരാതി രേഖപ്പെടുത്തി ബന്ധപ്പെട്ട സ്റ്റേഷനിലേക്ക് അയക്കണം.",
            ],
            "consumer": [
                "• വീണ്ടും വിൽക്കാനാകാത്ത വസ്തുവിന് റീഫണ്ട് നിഷേധിക്കുന്നത് അന്യായ വ്യാപാരരീതിയാണ് [CPA Section 2(47)].",
                "• e-Daakhil വഴി ഓൺലൈനായി പരാതി നൽകാം [CPA Section 35].",
            ],
            "rti": [
                "• വിവരാവകാശ അപേക്ഷയ്ക്ക് 30 ദിവസത്തിനുള്ളിൽ മറുപടി നൽകണം [RTI Act Section 7].",
                "• കാലതാമസത്തിന് ഉദ്യോഗസ്ഥന് ₹25,000 വരെ പിഴ [RTI Act Section 20].",
            ],
            "default": [
                "• യോഗ്യരായ പൗരന്മാർക്ക് സൗജന്യ നിയമസഹായം ലഭിക്കും; 14454 വിളിക്കുക [Legal Services Authorities Act Section 12].",
            ],
        },
    },
    "mr": {
        "intro": 'भारतीय कायद्यानुसार, तुमच्या "{query}" या प्रश्नाशी संबंधित कायदेशीर तरतुदी खाली दिल्या आहेत:',
        "safeguards_heading": "नागरिकांसाठी महत्त्वाच्या कायदेशीर सुरक्षा:",
        "source_label": "कायदेशीर मजकूर",
        "note": "(टीप: IPC ची जागा BNS, CrPC ची जागा BNSS आणि भारतीय पुरावा कायद्याची जागा BSA ने घेतली आहे.)",
        "no_sources": (
            "उपलब्ध कायदेशीर स्रोत या विशिष्ट प्रश्नाचे उत्तर देत नाहीत. "
            "औपचारिक कायदेशीर सल्ल्यासाठी पात्र वकिलाचा सल्ला घ्या किंवा "
            "टेली-लॉ मोफत हेल्पलाइन 14454 वर कॉल करा.\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• अटक केल्याची नेमकी कारणे आणि जामीन माहिती तात्काळ सांगणे आवश्यक [BNSS Section 47].",
                "• अटक मेमो तयार करून कुटुंबियांना तात्काळ कळवणे बंधनकारक [BNSS Section 36].",
                "• चौकशीदरम्यान आपल्या पसंतीच्या वकिलाचा सल्ला घेण्याचा अधिकार आहे [BNSS Section 38].",
            ],
            "traffic": [
                "• DigiLocker किंवा mParivahan द्वारे कागदपत्रे दाखवणे कायदेशीरदृष्ट्या वैध आहे [MVA Section 130].",
                "• हेल्मेट घालणे अनिवार्य; उल्लंघनास दंड [MVA Sections 129, 194D].",
                "• ई-चलनाला ऑनलाइन व्हर्च्युअल कोर्टाद्वारे आव्हान देता येते [MVA Section 208].",
            ],
            "fir": [
                "• कोणत्याही पोलीस ठाण्यात Zero FIR नोंदवता येते [BNSS Section 173].",
                "• पोलिसांनी तक्रार नोंदवून संबंधित ठाण्याकडे पाठवणे आवश्यक.",
            ],
            "consumer": [
                "• सदोष वस्तूसाठी परतावा नाकारणे अनुचित व्यापार पद्धत आहे [CPA Section 2(47)].",
                "• e-Daakhil द्वारे ऑनलाइन तक्रार दाखल करता येते [CPA Section 35].",
            ],
            "rti": [
                "• माहिती अधिकार अर्जाला 30 दिवसांत उत्तर देणे आवश्यक [RTI Act Section 7].",
                "• उशिरासाठी अधिकाऱ्यावर ₹25,000 पर्यंत दंड [RTI Act Section 20].",
            ],
            "default": [
                "• पात्र नागरिकांना मोफत कायदेशीर मदत मिळू शकते; 14454 वर कॉल करा [Legal Services Authorities Act Section 12].",
            ],
        },
    },
    "bn": {
        "intro": 'ভারতীয় আইন অনুযায়ী, আপনার প্রশ্ন "{query}" সম্পর্কিত আইনি বিধানগুলি নিচে দেওয়া হলো:',
        "safeguards_heading": "নাগরিকদের জন্য প্রধান আইনি সুরক্ষা:",
        "source_label": "আইনি পাঠ",
        "note": "(দ্রষ্টব্য: IPC → BNS, CrPC → BNSS এবং ভারতীয় সাক্ষ্য আইন → BSA দ্বারা প্রতিস্থাপিত হয়েছে।)",
        "no_sources": (
            "উপলব্ধ আইনি উৎসগুলি এই নির্দিষ্ট প্রশ্নটি কভার করে না। "
            "আনুষ্ঠানিক আইনি পরামর্শের জন্য যোগ্য আইনজীবীর সাথে পরামর্শ করুন অথবা "
            "টেলি-ল ফ্রি হেল্পলাইন 14454-এ কল করুন।\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• গ্রেপ্তারের সঠিক কারণ ও জামিনের তথ্য অবিলম্বে জানাতে হবে [BNSS Section 47]।",
                "• গ্রেপ্তার মেমো তৈরি করে পরিবারকে অবিলম্বে জানাতে হবে [BNSS Section 36]।",
                "• জিজ্ঞাসাবাদের সময় নিজের পছন্দের আইনজীবীর সাথে পরামর্শের অধিকার আছে [BNSS Section 38]।",
            ],
            "traffic": [
                "• DigiLocker বা mParivahan-এ নথি দেখানো আইনত বৈধ [MVA Section 130]।",
                "• হেলমেট পরা বাধ্যতামূলক; লঙ্ঘনে জরিমানা [MVA Sections 129, 194D]।",
                "• ই-চালান অনলাইন ভার্চুয়াল কোর্টে চ্যালেঞ্জ করা যায় [MVA Section 208]।",
            ],
            "fir": [
                "• যেকোনো থানায় Zero FIR দায়ের করা যায় [BNSS Section 173]।",
                "• পুলিশ অভিযোগ নথিভুক্ত করে সংশ্লিষ্ট থানায় পাঠাতে বাধ্য।",
            ],
            "consumer": [
                "• ত্রুটিপূর্ণ পণ্যের জন্য রিফান্ড অস্বীকার করা অন্যায্য বাণিজ্যিক প্রথা [CPA Section 2(47)]।",
                "• e-Daakhil-এর মাধ্যমে অনলাইনে অভিযোগ করা যায় [CPA Section 35]।",
            ],
            "rti": [
                "• তথ্য অধিকার আবেদনের ৩০ দিনের মধ্যে উত্তর দিতে হবে [RTI Act Section 7]।",
                "• বিলম্বের জন্য কর্মকর্তার উপর ₹২৫,০০০ পর্যন্ত জরিমানা [RTI Act Section 20]।",
            ],
            "default": [
                "• যোগ্য নাগরিকরা বিনামূল্যে আইনি সহায়তা পেতে পারেন; 14454-এ কল করুন [Legal Services Authorities Act Section 12]।",
            ],
        },
    },
    "gu": {
        "intro": 'ભારતીય કાયદા અનુસાર, તમારા પ્રશ્ન "{query}" સંબંધિત કાનૂની જોગવાઈઓ નીચે આપેલી છે:',
        "safeguards_heading": "નાગરિકો માટે મુખ્ય કાનૂની રક્ષણ:",
        "source_label": "કાનૂની લખાણ",
        "note": "(નોંધ: IPC → BNS, CrPC → BNSS અને ભારતીય પુરાવા કાયદો → BSA દ્વારા બદલાયા છે.)",
        "no_sources": (
            "ઉપલબ્ધ કાનૂની સ્રોતો આ પ્રશ્નને આવરી લેતા નથી. "
            "ઔપચારિક કાનૂની સલાહ માટે લાયક વકીલનો સંપર્ક કરો અથવા "
            "ટેલી-લૉ મફત હેલ્પલાઇન 14454 પર કૉલ કરો.\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• ધરપકડના ચોક્કસ કારણો અને જામીનની માહિતી તરત જ જણાવવી જરૂરી [BNSS Section 47].",
                "• ધરપકડ મેમો બનાવીને પરિવારને તરત જ જાણ કરવી ફરજિયાત [BNSS Section 36].",
                "• પૂછપરછ દરમિયાન પોતાની પસંદગીના વકીલની સલાહ લેવાનો અધિકાર છે [BNSS Section 38].",
            ],
            "traffic": [
                "• DigiLocker અથવા mParivahan દ્વારા દસ્તાવેજો બતાવવા કાયદેસર માન્ય છે [MVA Section 130].",
                "• હેલ્મેટ પહેરવું ફરજિયાત છે; ઉલ્લંઘન પર દંડ [MVA Sections 129, 194D].",
                "• ઈ-ચલાણને ઓનલાઈન વર્ચ્યુઅલ કોર્ટ દ્વારા પડકારી શકાય છે [MVA Section 208].",
            ],
            "fir": [
                "• કોઈપણ પોલીસ સ્ટેશનમાં Zero FIR નોંધી શકાય છે [BNSS Section 173].",
                "• પોલીસે ફરિયાદ નોંધીને સંબંધિત સ્ટેશનને મોકલવી જરૂરી છે.",
            ],
            "consumer": [
                "• ખામીયુક્ત ઉત્પાદન પર રિફંડ આપવાનો ઇનકાર અન્યાયી વેપાર પ્રથા છે [CPA Section 2(47)].",
                "• e-Daakhil દ્વારા ઓનલાઈન ફરિયાદ કરી શકાય છે [CPA Section 35].",
            ],
            "rti": [
                "• માહિતી અધિકાર અરજીનો જવાબ 30 દિવસમાં આપવો પડે [RTI Act Section 7].",
                "• વિલંબ માટે અધિકારી પર ₹25,000 સુધીનો દંડ [RTI Act Section 20].",
            ],
            "default": [
                "• લાયક નાગરિકોને મફત કાનૂની સહાય મળી શકે છે; 14454 પર કૉલ કરો [Legal Services Authorities Act Section 12].",
            ],
        },
    },
    "pa": {
        "intro": 'ਭਾਰਤੀ ਕਾਨੂੰਨ ਅਨੁਸਾਰ, ਤੁਹਾਡੇ ਸਵਾਲ "{query}" ਨਾਲ ਸੰਬੰਧਿਤ ਕਾਨੂੰਨੀ ਪ੍ਰਬੰਧ ਹੇਠਾਂ ਦਿੱਤੇ ਗਏ ਹਨ:',
        "safeguards_heading": "ਨਾਗਰਿਕਾਂ ਲਈ ਮੁੱਖ ਕਾਨੂੰਨੀ ਸੁਰੱਖਿਆ:",
        "source_label": "ਕਾਨੂੰਨੀ ਪਾਠ",
        "note": "(ਨੋਟ: IPC → BNS, CrPC → BNSS ਅਤੇ ਭਾਰਤੀ ਸਬੂਤ ਕਾਨੂੰਨ → BSA ਨਾਲ ਬਦਲ ਦਿੱਤੇ ਗਏ ਹਨ।)",
        "no_sources": (
            "ਉਪਲਬਧ ਕਾਨੂੰਨੀ ਸਰੋਤ ਇਸ ਖਾਸ ਸਵਾਲ ਨੂੰ ਕਵਰ ਨਹੀਂ ਕਰਦੇ। "
            "ਰਸਮੀ ਕਾਨੂੰਨੀ ਸਲਾਹ ਲਈ ਯੋਗ ਵਕੀਲ ਨਾਲ ਸੰਪਰਕ ਕਰੋ ਜਾਂ "
            "ਟੈਲੀ-ਲਾਅ ਮੁਫ਼ਤ ਹੈਲਪਲਾਈਨ 14454 'ਤੇ ਕਾਲ ਕਰੋ।\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• ਗ੍ਰਿਫ਼ਤਾਰੀ ਦੇ ਸਹੀ ਕਾਰਨ ਅਤੇ ਜ਼ਮਾਨਤ ਦੀ ਜਾਣਕਾਰੀ ਤੁਰੰਤ ਦੇਣੀ ਲਾਜ਼ਮੀ ਹੈ [BNSS Section 47].",
                "• ਗ੍ਰਿਫ਼ਤਾਰੀ ਮੈਮੋ ਬਣਾ ਕੇ ਪਰਿਵਾਰ ਨੂੰ ਤੁਰੰਤ ਸੂਚਿਤ ਕਰਨਾ ਲਾਜ਼ਮੀ ਹੈ [BNSS Section 36].",
                "• ਪੁੱਛਗਿੱਛ ਦੌਰਾਨ ਆਪਣੀ ਪਸੰਦ ਦੇ ਵਕੀਲ ਦੀ ਸਲਾਹ ਲੈਣ ਦਾ ਅਧਿਕਾਰ ਹੈ [BNSS Section 38].",
            ],
            "traffic": [
                "• DigiLocker ਜਾਂ mParivahan ਰਾਹੀਂ ਦਸਤਾਵੇਜ਼ ਦਿਖਾਉਣਾ ਕਾਨੂੰਨੀ ਤੌਰ 'ਤੇ ਵੈਧ ਹੈ [MVA Section 130].",
                "• ਹੈਲਮੇਟ ਪਹਿਨਣਾ ਲਾਜ਼ਮੀ ਹੈ; ਉਲੰਘਣਾ 'ਤੇ ਜੁਰਮਾਨਾ [MVA Sections 129, 194D].",
                "• ਈ-ਚਲਾਨ ਨੂੰ ਆਨਲਾਈਨ ਵਰਚੁਅਲ ਕੋਰਟ ਰਾਹੀਂ ਚੁਣੌਤੀ ਦਿੱਤੀ ਜਾ ਸਕਦੀ ਹੈ [MVA Section 208].",
            ],
            "fir": [
                "• ਕਿਸੇ ਵੀ ਪੁਲਿਸ ਥਾਣੇ ਵਿੱਚ Zero FIR ਦਰਜ ਕੀਤੀ ਜਾ ਸਕਦੀ ਹੈ [BNSS Section 173].",
                "• ਪੁਲਿਸ ਨੂੰ ਸ਼ਿਕਾਇਤ ਦਰਜ ਕਰਕੇ ਸੰਬੰਧਿਤ ਥਾਣੇ ਭੇਜਣੀ ਲਾਜ਼ਮੀ ਹੈ.",
            ],
            "consumer": [
                "• ਖਰਾਬ ਉਤਪਾਦ ਲਈ ਰਿਫੰਡ ਦੇਣ ਤੋਂ ਇਨਕਾਰ ਕਰਨਾ ਅਨਿਆਂਪੂਰਨ ਵਪਾਰਕ ਅਭਿਆਸ ਹੈ [CPA Section 2(47)].",
                "• e-Daakhil ਰਾਹੀਂ ਆਨਲਾਈਨ ਸ਼ਿਕਾਇਤ ਕੀਤੀ ਜਾ ਸਕਦੀ ਹੈ [CPA Section 35].",
            ],
            "rti": [
                "• ਸੂਚਨਾ ਦੇ ਅਧਿਕਾਰ ਦੀ ਅਰਜ਼ੀ ਦਾ ਜਵਾਬ 30 ਦਿਨਾਂ ਵਿੱਚ ਦੇਣਾ ਹੁੰਦਾ ਹੈ [RTI Act Section 7].",
                "• ਦੇਰੀ ਲਈ ਅਧਿਕਾਰੀ 'ਤੇ ₹25,000 ਤੱਕ ਜੁਰਮਾਨਾ [RTI Act Section 20].",
            ],
            "default": [
                "• ਯੋਗ ਨਾਗਰਿਕਾਂ ਨੂੰ ਮੁਫ਼ਤ ਕਾਨੂੰਨੀ ਸਹਾਇਤਾ ਮਿਲ ਸਕਦੀ ਹੈ; 14454 'ਤੇ ਕਾਲ ਕਰੋ [Legal Services Authorities Act Section 12].",
            ],
        },
    },
    "ur": {
        "intro": 'بھارتی قانون کے مطابق، آپ کے سوال "{query}" سے متعلق قانونی دفعات درج ذیل ہیں:',
        "safeguards_heading": "شہریوں کے لیے اہم قانونی تحفظات:",
        "source_label": "قانونی متن",
        "note": "(نوٹ: IPC کی جگہ BNS، CrPC کی جگہ BNSS اور انڈین ایویڈنس ایکٹ کی جگہ BSA لے چکا ہے۔)",
        "no_sources": (
            "دستیاب قانونی ذرائع اس مخصوص سوال کا احاطہ نہیں کرتے۔ "
            "رسمی قانونی مشورے کے لیے کسی مستند وکیل سے رابطہ کریں یا "
            "ٹیلی-لا مفت ہیلپ لائن 14454 پر کال کریں۔\n\n" + DISCLAIMER
        ),
        "bullets": {
            "police": [
                "• گرفتاری کی درست وجوہات اور ضمانت کی معلومات فوری بتانا لازم ہے [BNSS Section 47]۔",
                "• گرفتاری میمو تیار کر کے خاندان کو فوری اطلاع دینا لازمی ہے [BNSS Section 36]۔",
                "• تفتیش کے دوران اپنی پسند کے وکیل سے مشورہ کرنے کا حق ہے [BNSS Section 38]۔",
            ],
            "traffic": [
                "• DigiLocker یا mParivahan کے ذریعے دستاویزات دکھانا قانونی طور پر درست ہے [MVA Section 130]۔",
                "• ہیلمٹ پہننا لازمی ہے؛ خلاف ورزی پر جرمانہ [MVA Sections 129, 194D]۔",
                "• ای-چالان کو آن لائن ورچوئل کورٹ کے ذریعے چیلنج کیا جا سکتا ہے [MVA Section 208]۔",
            ],
            "fir": [
                "• کسی بھی پولیس اسٹیشن میں Zero FIR درج کرائی جا سکتی ہے [BNSS Section 173]۔",
                "• پولیس شکایت درج کر کے متعلقہ اسٹیشن کو بھیجنے کی پابند ہے۔",
            ],
            "consumer": [
                "• خراب مصنوعات پر رقم واپس کرنے سے انکار غیر منصفانہ تجارتی عمل ہے [CPA Section 2(47)]۔",
                "• e-Daakhil کے ذریعے آن لائن شکایت کی جا سکتی ہے [CPA Section 35]۔",
            ],
            "rti": [
                "• معلومات کے حق کی درخواست کا جواب 30 دنوں میں دینا لازم ہے [RTI Act Section 7]۔",
                "• تاخیر پر افسر پر ₹25,000 تک جرمانہ [RTI Act Section 20]۔",
            ],
            "default": [
                "• اہل شہری مفت قانونی امداد حاصل کر سکتے ہیں؛ 14454 پر کال کریں [Legal Services Authorities Act Section 12]۔",
            ],
        },
    },
}

# ---------------------------------------------------------------------------
# Plain-language layer
#
# Citizens should not have to parse statutory English. Every answer starts with
# a short everyday summary, then the exact provision, then practical steps.
# English and Hindi carry full category-specific guidance; the other supported
# languages carry localised headings, generic meaning and generic next steps,
# while the statutory excerpts themselves are translated at render time.
# ---------------------------------------------------------------------------

PLAIN_UI: Dict[str, Dict[str, object]] = {
    "en": {
        "intro": 'Here is the plain-language answer for your question: "{query}"',
        "simple": "In simple words",
        "meaning": "What this means for you",
        "law": "What the law says",
        "steps": "Practical next steps",
        "continuing": "Continuing the earlier question",
        "generic_meaning": "The sections below are the exact laws for your situation. Read the plain summary first, then read the rights and the practical steps together.",
        "generic_steps": [
            "Keep copies of all documents, notices and payment receipts.",
            "Note the dates, names and reference numbers of every communication.",
            "Ask for a written reason for any refusal or adverse order.",
            "Before filing, confirm the strategy with a verified advocate or Tele-Law 14454.",
        ],
    },
    "hi": {
        "intro": 'आपके प्रश्न "{query}" का सरल भाषा में उत्तर यह है:',
        "simple": "सरल शब्दों में",
        "meaning": "इसका आपके लिए क्या अर्थ है",
        "law": "कानून क्या कहता है",
        "steps": "व्यावहारिक अगले कदम",
        "continuing": "पिछले प्रश्न को जारी रखते हुए",
        "generic_meaning": "नीचे दिए गए प्रावधान आपकी स्थिति के लिए सटीक कानून हैं। पहले सरल सारांश पढ़ें, फिर अधिकारों और व्यावहारिक कदमों को साथ में समझें।",
        "generic_steps": [
            "सभी दस्तावेज़, नोटिस और भुगतान रसीदों की प्रतियां रखें।",
            "हर बातचीत की तारीख, नाम और संदर्भ संख्या नोट करें।",
            "किसी भी मना करने या प्रतिकूल आदेश का लिखित कारण मांगें।",
            "फाइल करने से पहले सत्यापित अधिवक्ता या टेली-लॉ 14454 से सलाह लें।",
        ],
    },
    "kn": {
        "intro": 'ನಿಮ್ಮ ಪ್ರಶ್ನೆ "{query}" ಗೆ ಸರಳ ಭಾಷೆಯಲ್ಲಿ ಉತ್ತರ:',
        "simple": "ಸರಳ ಮಾತುಗಳಲ್ಲಿ",
        "meaning": "ಇದರ ಅರ್ಥ ನಿಮಗೆ",
        "law": "ಕಾನೂನು ಏನು ಹೇಳುತ್ತದೆ",
        "steps": "ಪ್ರಾಯೋಗಿಕ ಮುಂದಿನ ಹೆಜ್ಜೆಗಳು",
        "continuing": "ಹಿಂದಿನ ಪ್ರಶ್ನೆಯನ್ನು ಮುಂದುವರಿಸಲಾಗಿದೆ",
        "generic_meaning": "ಕೆಳಗಿನ ಪ್ರಾವಿಧಾನಗಳು ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಗೆ ಅನ್ವಯಿಸುವ ನಿಖರ ಕಾನೂನುಗಳು. ಮೊದಲು ಸರಳ ಸಾರಾಂಶವನ್ನು ಓದಿ, ನಂತರ ಹಕ್ಕುಗಳು ಮತ್ತು ಪ್ರಾಯೋಗಿಕ ಹೆಜ್ಜೆಗಳನ್ನು ಒಟ್ಟಿಗೆ ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ.",
        "generic_steps": [
            "ಎಲ್ಲಾ ದಾಖಲೆಗಳು, ನೋಟಿಸ್‌ಗಳು ಮತ್ತು ಪಾವತಿ ರಸೀದಿಗಳ ಪ್ರತಿಗಳನ್ನು ಇಟ್ಟುಕೊಳ್ಳಿ.",
            "ಪ್ರತಿ ಸಂವಹನದ ದಿನಾಂಕ, ಹೆಸರು ಮತ್ತು ಉಲ್ಲೇಖ ಸಂಖ್ಯೆಯನ್ನು ಬರೆಯಿರಿ.",
            "ಯಾವುದೇ ನಿರಾಕರಣೆ ಅಥವಾ ಪ್ರತಿಕೂಲ ಆದೇಶಕ್ಕೆ ಲಿಖಿತ ಕಾರಣ ಕೇಳಿ.",
            "ಫೈಲ್ ಮಾಡುವ ಮೊದಲು ಪರಿಶೀಲಿತ ವಕೀಲರು ಅಥವಾ ಟೆಲಿ-ಲಾ 14454 ರೊಂದಿಗೆ ಸಲಹೆ ಪಡೆಯಿರಿ.",
        ],
    },
    "ta": {
        "intro": 'உங்கள் கேள்விக்கு "{query}" எளிய மொழியில் பதில்:',
        "simple": "எளிய வார்த்தைகளில்",
        "meaning": "இது உங்களுக்கு என்ன அர்த்தம்",
        "law": "சட்டம் என்ன கூறுகிறது",
        "steps": "நடைமுறை அடுத்த படிகள்",
        "continuing": "முந்தைய கேள்வியைத் தொடர்கிறது",
        "generic_meaning": "கீழே உள்ள பிரிவுகள் உங்கள் சூழலுக்குப் பொருந்தும் சரியான சட்டங்கள். முதலில் எளிய சுருக்கத்தைப் படியுங்கள், பின்னர் உரிமைகளையும் நடைமுறை படிகளையும் சேர்த்து புரிந்து கொள்ளுங்கள்.",
        "generic_steps": [
            "அனைத்து ஆவணங்கள், அறிவிப்புகள் மற்றும் பணம் செலுத்திய ரசீதுகளின் நகல்களை வைத்திருங்கள்.",
            "ஒவ்வொரு தொடர்பின் தேதி, பெயர் மற்றும் குறிப்பு எண்ணை பதிவு செய்யுங்கள்.",
            "எந்த மறுப்பு அல்லது பாதகமான உத்தரவுக்கும் எழுத்துப்பூர்வ காரணம் கேளுங்கள்.",
            "தாக்கல் செய்வதற்கு முன் சரிபார்க்கப்பட்ட வழக்கறிஞர் அல்லது டெலி-லா 14454 உடன் ஆலோசனை பெறுங்கள்.",
        ],
    },
    "te": {
        "intro": 'మీ ప్రశ్న "{query}" కు సరళమైన భాషలో సమాధానం:',
        "simple": "సరళమైన మాటల్లో",
        "meaning": "ఇది మీకు ఏమి అర్థం",
        "law": "చట్టం ఏమి చెబుతుంది",
        "steps": "ఆచరణాత్మక తదుపరి చర్యలు",
        "continuing": "మునుపటి ప్రశ్నను కొనసాగిస్తోంది",
        "generic_meaning": "క్రింది నిబంధనలు మీ పరిస్థితికి వర్తించే ఖచ్చితమైన చట్టాలు. మొదట సరళ సారాంశాన్ని చదవండి, తర్వాత హక్కులు మరియు ఆచరణాత్మక చర్యలను కలిపి అర్థం చేసుకోండి.",
        "generic_steps": [
            "అన్ని పత్రాలు, నోటీసులు మరియు చెల్లింపు రసీదుల కాపీలను ఉంచుకోండి.",
            "ప్రతి సంభాషణ తేదీ, పేరు మరియు సూచన సంఖ్యను నమోదు చేయండి.",
            "ఏదైనా నిరాకరణ లేదా ప్రతికూల ఆదేశానికి లిఖిత కారణం అడగండి.",
            "ఫైల్ చేసే ముందు ధృవీకరించిన న్యాయవాది లేదా టెలి-లా 14454తో సంప్రదించండి.",
        ],
    },
    "ml": {
        "intro": 'നിങ്ങളുടെ ചോദ്യത്തിന് "{query}" ലളിതമായ ഭാഷയിൽ ഉത്തരം:',
        "simple": "ലളിതമായ വാക്കുകളിൽ",
        "meaning": "ഇതിന്റെ അർത്ഥം നിങ്ങൾക്ക്",
        "law": "നിയമം എന്ത് പറയുന്നു",
        "steps": "പ്രായോഗിക അടുത്ത നടപടികൾ",
        "continuing": "മുൻ ചോദ്യം തുടരുന്നു",
        "generic_meaning": "താഴെയുള്ള വ്യവസ്ഥകൾ നിങ്ങളുടെ സാഹചര്യത്തിന് ബാധകമായ കൃത്യമായ നിയമങ്ങളാണ്. ആദ്യം ലളിതമായ സാരാംശം വായിക്കുക, തുടർന്ന് അവകാശങ്ങളും പ്രായോഗിക നടപടികളും ഒരുമിച്ച് മനസ്സിലാക്കുക.",
        "generic_steps": [
            "എല്ലാ രേഖകളുടെയും നോട്ടീസുകളുടെയും പേയ്‌മെന്റ് രസീതുകളുടെയും പകർപ്പുകൾ സൂക്ഷിക്കുക.",
            "ഓരോ ആശയവിനിമയത്തിന്റെയും തീയതി, പേര്, റഫറൻസ് നമ്പർ എന്നിവ കുറിക്കുക.",
            "ഏതെങ്കിലും നിരസിക്കലിനോ പ്രതികൂല ഉത്തരവിനോ രേഖാമൂലമുള്ള കാരണം ആവശ്യപ്പെടുക.",
            "ഫയൽ ചെയ്യുന്നതിന് മുമ്പ് സാക്ഷ്യപ്പെടുത്തിയ അഭിഭാഷകനെയോ ടെലി-ലോ 14454-നെയോ സമീപിക്കുക.",
        ],
    },
    "mr": {
        "intro": 'तुमच्या प्रश्नाचे "{query}" सोप्या भाषेत उत्तर:',
        "simple": "सोप्या शब्दांत",
        "meaning": "याचा तुमच्यासाठी अर्थ",
        "law": "कायदा काय सांगतो",
        "steps": "व्यावहारिक पुढील पावले",
        "continuing": "मागील प्रश्न सुरू आहे",
        "generic_meaning": "खालील तरतुदी तुमच्या परिस्थितीला लागू होणारे नेमके कायदे आहेत. आधी सोपा सारांश वाचा, नंतर हक्क आणि व्यावहारिक पावले एकत्र समजून घ्या.",
        "generic_steps": [
            "सर्व कागदपत्रे, नोटिसा आणि पेमेंट पावत्यांच्या प्रती ठेवा.",
            "प्रत्येक संवादाची तारीख, नाव आणि संदर्भ क्रमांक नोंदवा.",
            "कोणत्याही नकार किंवा प्रतिकूल आदेशाचे लेखी कारण मागा.",
            "फाइल करण्यापूर्वी सत्यापित वकील किंवा टेली-लॉ 14454 यांचा सल्ला घ्या.",
        ],
    },
    "bn": {
        "intro": 'আপনার প্রশ্নের "{query}" সহজ ভাষায় উত্তর:',
        "simple": "সহজ কথায়",
        "meaning": "এর অর্থ আপনার জন্য",
        "law": "আইন কী বলে",
        "steps": "ব্যবহারিক পরবর্তী পদক্ষেপ",
        "continuing": "আগের প্রশ্ন চালিয়ে যাচ্ছে",
        "generic_meaning": "নিচের ধারাগুলো আপনার পরিস্থিতির জন্য প্রযোজ্য সঠিক আইন। প্রথমে সহজ সারাংশ পড়ুন, তারপর অধিকার ও ব্যবহারিক পদক্ষেপ একসঙ্গে বুঝুন।",
        "generic_steps": [
            "সব নথি, নোটিশ এবং পেমেন্ট রসিদের কপি রাখুন।",
            "প্রতিটি যোগাযোগের তারিখ, নাম ও রেফারেন্স নম্বর লিখে রাখুন।",
            "কোনো প্রত্যাখ্যান বা বিরূপ আদেশের লিখিত কারণ চান।",
            "ফাইল করার আগে যাচাইকৃত আইনজীবী বা টেলি-ল 14454-এর পরামর্শ নিন।",
        ],
    },
    "gu": {
        "intro": 'તમારા પ્રશ્ન "{query}" નો સરળ ભાષામાં જવાબ:',
        "simple": "સરળ શબ્દોમાં",
        "meaning": "આનો અર્થ તમારા માટે",
        "law": "કાયદો શું કહે છે",
        "steps": "વ્યવહારુ આગળના પગલાં",
        "continuing": "અગાઉના પ્રશ્નને ચાલુ રાખીને",
        "generic_meaning": "નીચેની જોગવાઈઓ તમારી પરિસ્થિતિને લાગુ પડતા ચોક્કસ કાયદા છે. પહેલા સરળ સારાંશ વાંચો, પછી અધિકારો અને વ્યવહારુ પગલાં સાથે સમજો.",
        "generic_steps": [
            "બધા દસ્તાવેજો, નોટિસ અને ચુકવણી રસીદોની નકલો રાખો.",
            "દરેક વાતચીતની તારીખ, નામ અને સંદર્ભ નંબર નોંધો.",
            "કોઈપણ ઇનકાર અથવા પ્રતિકૂળ આદેશનું લેખિત કારણ માંગો.",
            "ફાઇલ કરતા પહેલા ચકાસાયેલ વકીલ અથવા ટેલી-લો 14454 સાથે સલાહ લો.",
        ],
    },
    "pa": {
        "intro": 'ਤੁਹਾਡੇ ਸਵਾਲ "{query}" ਦਾ ਸਧਾਰਨ ਭਾਸ਼ਾ ਵਿੱਚ ਜਵਾਬ:',
        "simple": "ਸਧਾਰਨ ਸ਼ਬਦਾਂ ਵਿੱਚ",
        "meaning": "ਇਸਦਾ ਤੁਹਾਡੇ ਲਈ ਕੀ ਅਰਥ ਹੈ",
        "law": "ਕਾਨੂੰਨ ਕੀ ਕਹਿੰਦਾ ਹੈ",
        "steps": "ਵਿਹਾਰਕ ਅਗਲੇ ਕਦਮ",
        "continuing": "ਪਿਛਲੇ ਸਵਾਲ ਨੂੰ ਜਾਰੀ ਰੱਖਦੇ ਹੋਏ",
        "generic_meaning": "ਹੇਠਾਂ ਦਿੱਤੀਆਂ ਵਿਵਸਥਾਵਾਂ ਤੁਹਾਡੀ ਸਥਿਤੀ ਲਈ ਲਾਗੂ ਹੋਣ ਵਾਲੇ ਸਹੀ ਕਾਨੂੰਨ ਹਨ। ਪਹਿਲਾਂ ਸਧਾਰਨ ਸਾਰ ਪੜ੍ਹੋ, ਫਿਰ ਅਧਿਕਾਰ ਅਤੇ ਵਿਹਾਰਕ ਕਦਮ ਇਕੱਠੇ ਸਮਝੋ।",
        "generic_steps": [
            "ਸਾਰੇ ਦਸਤਾਵੇਜ਼, ਨੋਟਿਸ ਅਤੇ ਭੁਗਤਾਨ ਰਸੀਦਾਂ ਦੀਆਂ ਕਾਪੀਆਂ ਰੱਖੋ।",
            "ਹਰ ਗੱਲਬਾਤ ਦੀ ਤਾਰੀਖ, ਨਾਮ ਅਤੇ ਹਵਾਲਾ ਨੰਬਰ ਨੋਟ ਕਰੋ।",
            "ਕਿਸੇ ਵੀ ਇਨਕਾਰ ਜਾਂ ਪ੍ਰਤੀਕੂਲ ਹੁਕਮ ਦਾ ਲਿਖਤੀ ਕਾਰਨ ਮੰਗੋ।",
            "ਫਾਇਲ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ ਪ੍ਰਮਾਣਿਤ ਵਕੀਲ ਜਾਂ ਟੈਲੀ-ਲਾਅ 14454 ਨਾਲ ਸਲਾਹ ਕਰੋ।",
        ],
    },
    "ur": {
        "intro": 'آپ کے سوال "{query}" کا آسان زبان میں جواب:',
        "simple": "آسان الفاظ میں",
        "meaning": "اس کا آپ کے لیے کیا مطلب ہے",
        "law": "قانون کیا کہتا ہے",
        "steps": "عملی اگلے اقدامات",
        "continuing": "پچھلے سوال کو جاری رکھتے ہوئے",
        "generic_meaning": "نیچے دی گئی دفعات آپ کی صورتحال پر لاگو ہونے والے درست قوانین ہیں۔ پہلے آسان خلاصہ پڑھیں، پھر حقوق اور عملی اقدامات کو ساتھ سمجھیں۔",
        "generic_steps": [
            "تمام دستاویزات، نوٹسز اور ادائیگی کی رسیدوں کی کاپیاں رکھیں۔",
            "ہر رابطے کی تاریخ، نام اور حوالہ نمبر نوٹ کریں۔",
            "کسی بھی انکار یا ناموافق حکم کی تحریری وجہ طلب کریں۔",
            "دائر کرنے سے پہلے تصدیق شدہ وکیل یا ٹیلی-لا 14454 سے مشورہ کریں۔",
        ],
    },
}

PLAIN_MEANINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "police": "The police must follow fixed arrest safeguards. You can ask for the grounds, a written memo, access to a lawyer, and production before a magistrate within 24 hours.",
        "fir": "You can report a crime at any police station. A Zero FIR must be registered even if the incident happened outside that station's normal area.",
        "traffic": "The penalty depends on the exact violation. Documents can be shown digitally, and a wrong challan can be contested before the virtual court.",
        "consumer": "A seller or service provider cannot ignore a genuine defect. You can ask for repair, replacement or refund and file a consumer complaint, usually without a lawyer.",
        "rti": "You can ask a public authority for information. The officer must reply within the legal time limit, and unjustified delay can attract a penalty.",
        "family": "Family law sets out rights on marriage, maintenance, inheritance and protection from violence. The court can order money, residence or protection depending on the facts.",
        "labour": "Wages, termination, gratuity and maternity benefits are protected by the labour codes. Your remedy depends on how long you worked and the type of employer.",
        "property": "Property and rent rights depend on a valid lease or sale deed, proper notice and registration. Keep written agreements and payment proof.",
        "business": "Business disputes are decided by the contract, negotiable instruments and company or partnership law. Preserve invoices, agreements and written demands.",
        "cyber": "Online fraud, identity theft and data misuse are punishable. Report quickly so the transaction can be frozen and electronic evidence preserved.",
        "education": "Children aged 6 to 14 have a right to free and compulsory schooling. Schools cannot charge capitation fees or screen children unlawfully.",
        "identity": "Passport, Aadhaar and citizenship documents have fixed application and appeal procedures. Aadhaar is an identity document, not proof of citizenship.",
        "utility": "Electricity supply cannot be cut off arbitrarily. Billing and meter disputes go first to the licensee and then to the consumer grievance forum.",
        "child": "Children get special protection under POCSO and juvenile justice law. The priority is the child's safety, dignity and rehabilitation.",
        "senior": "Parents and senior citizens can seek monthly maintenance from children or relatives through the Maintenance Tribunal.",
        "food": "Eligible households have a legal right to subsidised foodgrains. A denial can be challenged before the designated authority.",
        "livelihood": "Street vendors have protection against arbitrary eviction and a right to a vending certificate and a fair relocation process.",
        "default": "The sections below are the exact statutory anchors. Read the rights and the practical steps together, and confirm the facts with a lawyer.",
    },
    "hi": {
        "police": "पुलिस को गिरफ्तारी के तय कानूनी सुरक्षा उपायों का पालन करना होता है। आप गिरफ्तारी के आधार, लिखित मेमो, वकील से सलाह और 24 घंटे में मजिस्ट्रेट के सामने पेश करने की मांग कर सकते हैं।",
        "fir": "किसी भी पुलिस थाने में अपराध की सूचना दी जा सकती है। घटना थाने के क्षेत्र से बाहर हुई हो तो भी जीरो एफआईआर दर्ज की जानी चाहिए।",
        "traffic": "जुर्माना सटीक उल्लंघन पर निर्भर करता है। दस्तावेज़ डिजिटल रूप में दिखाए जा सकते हैं और गलत चालान को वर्चुअल कोर्ट में चुनौती दी जा सकती है।",
        "consumer": "विक्रेता या सेवा प्रदाता असली दोष को नजरअंदाज नहीं कर सकता। आप मरम्मत, बदलाव या रिफंड मांग सकते हैं और आमतौर पर बिना वकील उपभोक्ता शिकायत दर्ज कर सकते हैं।",
        "rti": "आप सार्वजनिक प्राधिकरण से जानकारी मांग सकते हैं। अधिकारी को तय समय सीमा में जवाब देना होता है; बिना कारण देरी पर जुर्माना लग सकता है।",
        "family": "पारिवारिक कानून विवाह, भरण-पोषण, विरासत और हिंसा से सुरक्षा के अधिकार बताता है। तथ्यों के अनुसार अदालत पैसे, निवास या संरक्षण का आदेश दे सकती है।",
        "labour": "वेतन, छंटनी, ग्रेच्युटी और मातृत्व लाभ श्रम संहिताओं से संरक्षित हैं। उपाय इस पर निर्भर करता है कि आपने कितने समय काम किया और नियोक्ता किस प्रकार का है।",
        "property": "संपत्ति और किराये के अधिकार वैध लीज या विक्रय पत्र, उचित नोटिस और पंजीकरण पर निर्भर करते हैं। लिखित समझौते और भुगतान के सबूत रखें।",
        "business": "व्यापार विवाद अनुबंध, परक्राम्य लिखत और कंपनी या साझेदारी कानून से तय होते हैं। बिल, समझौते और लिखित मांग सुरक्षित रखें।",
        "cyber": "ऑनलाइन धोखाधड़ी, पहचान की चोरी और डेटा का दुरुपयोग दंडनीय है। जल्दी रिपोर्ट करें ताकि लेनदेन रोका जा सके और इलेक्ट्रॉनिक सबूत सुरक्षित रहें।",
        "education": "6 से 14 वर्ष के बच्चों को मुफ्त और अनिवार्य शिक्षा का अधिकार है। स्कूल कैपिटेशन फीस नहीं ले सकते और बच्चों की अवैध छंटनी नहीं कर सकते।",
        "identity": "पासपोर्ट, आधार और नागरिकता दस्तावेजों की आवेदन और अपील प्रक्रिया तय है। आधार पहचान का दस्तावेज है, नागरिकता का सबूत नहीं।",
        "utility": "बिजली मनमाने तरीके से नहीं काटी जा सकती। बिल या मीटर विवाद पहले बिजली कंपनी और फिर उपभोक्ता शिकायत मंच में जाता है।",
        "child": "बच्चों को पॉक्सो और किशोर न्याय कानून के तहत विशेष सुरक्षा मिलती है। प्राथमिकता बच्चे की सुरक्षा, गरिमा और पुनर्वास है।",
        "senior": "माता-पिता और वरिष्ठ नागरिक रखरखाव न्यायाधिकरण के माध्यम से बच्चों या रिश्तेदारों से मासिक भरण-पोषण मांग सकते हैं।",
        "food": "पात्र परिवारों को रियायती खाद्यान्न का कानूनी अधिकार है। मना किए जाने पर निर्धारित प्राधिकरण में शिकायत की जा सकती है।",
        "livelihood": "रेहड़ी-पटरी विक्रेताओं को मनमानी बेदखली से सुरक्षा और वेंडिंग प्रमाणपत्र तथा उचित पुनर्वास का अधिकार है।",
        "default": "नीचे दिए गए प्रावधान सटीक कानूनी आधार हैं। अधिकारों और व्यावहारिक कदमों को साथ में पढ़ें और तथ्य वकील से जांचें।",
    },
}


def get_plain_templates(language: str) -> Dict[str, object]:
    """Return plain-language headings for a language, defaulting to English."""
    return PLAIN_UI.get((language or "en").lower(), PLAIN_UI["en"])


def get_plain_meaning(language: str, category: str) -> str:
    """Return a category-specific everyday explanation where available."""
    lang = (language or "en").lower()
    meanings = PLAIN_MEANINGS.get(lang, {})
    return meanings.get(category) or str(get_plain_templates(lang)["generic_meaning"])


def get_generic_steps(language: str) -> List[str]:
    return [str(item) for item in get_plain_templates(language)["generic_steps"]]  # type: ignore[index]


SUPPORTED_OUTPUT_LANGUAGES = tuple(L10N.keys())


def get_templates(language: str) -> Dict[str, object]:
    """Return localized templates for a language code, defaulting to English."""
    return L10N.get((language or "en").lower(), L10N["en"])


def detect_category(query: str) -> str:
    """Keyword classifier used by the deterministic fallback engine.

    Coverage spans all 11 supported languages (native script + the Latin
    legal vocabulary that citizens naturally mix in, e.g. "Zero FIR"). The
    order is deliberate: a specific subject (street vendor, senior citizen,
    cyber fraud, RTE) must win over a broader one that shares a word such as
    "eviction", "maintenance", "information" or "property".
    """
    q = (query or "").lower()
    padded = f" {q} "

    def has(*words: str) -> bool:
        return any(word in padded for word in words)

    police_words = (
        "police", "arrest", "warrant", "custody", "lockup", "lock-up",
        "interrogation", "interrogate", "questioned",
        "पुलिस", "गिरफ्तार", "थाने", "हिरासत",
        "போலீஸ்", "கைது", "காவல்",
        "పోలీస్", "అరెస్ట్", "విచారణ",
        "ಪೊಲೀಸ್", "ಬಂಧನ", "ವಿಚಾರಣೆ",
        "പോലീസ്", "അറസ്റ്റ്", "വിചാരണ",
        "पोलीस", "अटक", "चौकशी",
        "পুলিশ", "গ্রেপ্তার", "থানা",
        "પોલીસ", "ધરપકડ", "પૂછપરછ",
        "ਪੁਲਿਸ", "ਗ੍ਰਿਫਤਾਰੀ", "ਥਾਣਾ",
        "پولیس", "گرفتار", "تھانہ",
    )
    fir_words = (
        "zero fir", "zero-fir", " fir ", " fir", "fir", "first information",
        "register fir", "file fir",
        "एफआईआर", "एफ.आई.आर", "प्राथमिकी", "जीरो एफआईआर",
        "எப்ஐஆர்", "ஜீரோ எப்ஐஆர்", "புகார்",
        "ఎఫ్ఐఆర్", "జిరో ఎఫ్ఐఆర్", "ఫిర్యాదు",
        "ಎಫ್ಐಆರ್", "ಜೀರೋ ಎಫ್ಐಆರ್", "ದೂರು",
        "എഫ്ഐആർ", "സീറോ എഫ്ഐആർ", "പരാതി",
        "एफआयआर", "तक्रार",
        "এফআইআর", "জিরো এফআইআর", "অভিযোগ",
        "એફઆઇઆર", "ફરિયાદ",
        "ਐਫਆਈਆਰ", "ਸ਼ਿਕਾਇਤ",
        "ایف آئی آر", "شکایت",
    )
    traffic_words = (
        "traffic", "vehicle", "helmet", "licence", "license", "challan", "speed",
        "insurance", "drunk", "drink and drive", "seatbelt", "seat belt", "mva",
        "puc", "parking", "driving", "rash", "negligent", "rash driving",
        "हेलमेट", "चालान", "गाड़ी", "बाइक", "सीट बेल्ट",
        "ஹெல்மெட்", "சலான்", "வாகன",
        "హెల్మెట్", "చలాన్", "వాహన",
        "ಹೆಲ್ಮೆಟ್", "ಚಲಾನ್", "ವಾಹನ",
        "ഹെൽമെറ്റ്", "ചലാൻ", "വാഹന",
        "हेल्मेट", "चलन", "वाहन",
        "হেলমেট", "চালান", "গাড়ি",
        "હેલ્મેટ", "ચલાણ", "વાહન",
        "ਹੈਲਮੇਟ", "ਚਲਾਨ", "ਵਾਹਨ",
        "ہیلمٹ", "چالان", "گاڑی",
    )
    consumer_words = (
        "consumer", "refund", "defective", "warranty", "store", "e-daakhil",
        "edaakhil", "e daakhil", "replace", "replacement", "damaged",
        "product", "unfair trade", "seller", "online shopping",
        "रिफंड", "उपभोक्ता", "वारंटी", "वापसी",
        "நுகர்வோர்", "பணம் திரும்ப", "பொருள்",
        "వినియోగదారు", "రిఫండ్",
        "ಗ್ರಾಹಕ", "ರಿಫಂಡ್",
        "ഉപഭോക്താവ്", "തിരിച്ചടയ്ക്കൽ",
        "ग्राहक",
        "ভোক্তা", "রিফাণ্ড",
        "ગ્રાહક", "રિફંડ",
        "ਖਪਤਕਾਰ",
        "صارف", "ریفر",
    )
    rti_words = (
        "rti", "right to information", "public information officer",
        "आरटीआई", "सूचना का अधिकार",
        "தகவல் அறியும் உரிமை",
        "సమాచార హక్కు",
        "ಮಾಹಿತಿ ಹಕ್ಕು",
        "വിവരാവകാശ",
        "माहिती अधिकार",
        "তথ্য অধিকার",
        "માહિતી અધિકાર",
        "ਸੂਚਨਾ ਦਾ ਅਧਿਕਾਰ",
        "معلومات تک رسائی",
    )
    senior_words = (
        "senior citizen", "elderly", "old age", "maintenance of parents",
        "parents", "वरिष्ठ नागरिक", "बुजुर्ग", "वृद्ध", "माता-पिता",
        "மூத்த குடிமகன்", "வயதான", "பெற்றோர்",
        "వృద్ధ", "సీనియర్ సిటిజన్", "తల్లిదండ్రులు",
        "ಹಿರಿಯ ನಾಗರಿಕ", "ವೃದ್ಧ", "ಪೋಷಕರು",
        "മുതിർന്ന പൗരൻ", "വൃദ്ധ", "മാതാപിതാക്കൾ",
        "ज्येष्ठ नागरिक", "वृद्ध", "पालक",
        "প্রবীণ", "বৃদ্ধ", "পিতা-মাতা",
        "વરિષ્ઠ નાગરિક", "વૃદ્ધ", "માતા-પિતા",
        "ਵਰਿਸ਼ਠ ਨਾਗਰਿਕ", "ਬਜ਼ੁਰਗ", "ਮਾਪੇ",
        "بزرگ", "والدین",
    )
    food_words = (
        "ration", "food security", "foodgrain", "pds", "राशन", "खाद्य सुरक्षा",
        "राशन कार्ड", "உணவு", "రేషన్", "ಆಹಾರ", "റേഷൻ", "अन्न",
        "রেশন", "રાશન", "ਰਾਸ਼ਨ", "راشن",
    )
    livelihood_words = (
        "street vendor", "hawker", "vending", "vendor", "फेरीवाला", "रेहड़ी",
        "विक्रेता", "தெரு வியாபாரி", "వీధి వ్యాపారి", "ಬೀದಿ ವ್ಯಾಪಾರಿ",
        "തെരുവ് വ്യാപാരി", "फेरीवाला", "হকার", "ફેરિયો", "ਰੇਹੜੀ",
        "ریڑھی", "فروش",
    )
    cyber_words = (
        "online fraud", "cyber", "hacking", "hacked", "otp fraud", "phishing",
        "identity theft", "fake profile", "social media", "data protection",
        "personal data", "data breach", "privacy", "password",
        "साइबर", "ऑनलाइन धोखाधड़ी", "हैकिंग", "ओटीपी", "फिशिंग",
        "निजी डेटा", "सोशल मीडिया",
        "சைபர்", "ஹேக்கிங்", "இணைய மோசடி",
        "సైబర్", "హ్యాకింగ్", "ఆన్‌లైన్ మోసం",
        "ಸೈಬರ್", "ಹ್ಯಾಕಿಂಗ್", "ಆನ್‌ಲೈನ್ ವಂಚನೆ",
        "സൈബർ", "ഹാക്കിംഗ്", "ഓൺലൈൻ തട്ടിപ്പ്",
        "सायबर", "हॅकिंग", "ऑनलाइन फसवणूक",
        "সাইবার", "হ্যাকিং", "অনলাইন প্রতারণা",
        "સાયબર", "હેકિંગ", "ઓનલાઇન છેતરપિંડી",
        "ਸਾਈਬਰ", "ਹੈਕਿੰਗ", "ਆਨਲਾਈਨ ਧੋਖਾਧੜੀ",
        "سائبر", "آن لائن فراڈ",
    )
    identity_words = (
        "passport", "aadhaar", "aadhar", "citizenship", "birth certificate",
        "pan card", "पासपोर्ट", "आधार", "नागरिकता", "जन्म प्रमाण",
        "பாஸ்போர்ட்", "ஆதார்", "குடியுரிமை",
        "పాస్‌పోర్ట్", "ఆధార్", "పౌరసత్వం",
        "ಪಾಸ್‌ಪೋರ್ಟ್", "ಆಧಾರ್", "ಪೌರತ್ವ",
        "പാസ്പോർട്ട്", "ആധാർ", "പൗരത്വം",
        "पासपोर्ट", "आधार", "नागरिकत्व",
        "পাসপোর্ট", "আধার", "নাগরিকত্ব",
        "પાસપોર્ટ", "આધાર", "નાગરિકતા",
        "ਪਾਸਪੋਰਟ", "ਆਧਾਰ", "ਨਾਗਰਿਕਤਾ",
        "پاسپورٹ", "آدھار", "شہریت",
    )
    utility_words = (
        "electricity", "power cut", "discom", "electricity bill", "meter",
        "disconnection", "disconnected", "electric connection",
        "बिजली", "मीटर", "कनेक्शन", "बिजली बिल",
        "மின்சாரம்", "மீட்டர்", "மின் இணைப்பு",
        "విద్యుత్", "మీటర్", "విద్యుత్ కనెక్షన్",
        "ವಿದ್ಯುತ್", "ಮೀಟರ್", "ವಿದ್ಯುತ್ ಸಂಪರ್ಕ",
        "വൈദ്യുതി", "മീറ്റർ", "വൈദ്യുതി കണക്ഷൻ",
        "वीज", "मीटर", "वीज जोडणी",
        "বিদ্যুৎ", "মিটার", "বিদ্যুৎ সংযোগ",
        "વીજળી", "મીટર", "વીજ કનેક્શન",
        "ਬਿਜਲੀ", "ਮੀਟਰ", "ਬਿਜਲੀ ਕੁਨੈਕਸ਼ਨ",
        "بجلی", "میٹر", "بجلی کنکشن",
    )
    education_words = (
        "school", "admission", "rte", "education", "student", "teacher",
        "tuition", " fee ", " fees ", "capitation", "dropout", "college",
        "स्कूल", "प्रवेश", "शिक्षा", "छात्र", "फीस", "कैपिटेशन",
        "பள்ளி", "சேர்க்கை", "கல்வி", "மாணவர்", "கட்டணம்",
        "పాఠశాల", "ప్రవేశం", "విద్య", "విద్యార్థి", "ఫీజు",
        "ಶಾಲೆ", "ಪ್ರವೇಶ", "ಶಿಕ್ಷಣ", "ವಿದ್ಯಾರ್ಥಿ", "ಶುಲ್ಕ",
        "സ്കൂൾ", "പ്രവേശനം", "വിദ്യാഭ്യാസം", "വിദ്യാർത്ഥി",
        "शाळा", "प्रवेश", "शिक्षण", "विद्यार्थी", "फी",
        "স্কুল", "ভর্তি", "শিক্ষা", "ছাত্র", "ফি",
        "શાળા", "પ્રવેશ", "શિક્ષણ", "વિદ્યાર્થી", "ફી",
        "ਸਕੂਲ", "ਦਾਖਲਾ", "ਸਿੱਖਿਆ", "ਵਿਦਿਆਰਥੀ", "ਫੀਸ",
        "اسکول", "داخلہ", "تعلیم", "طالب علم", "فیس",
    )
    labour_words = (
        "salary", "wage", "wages", "employer", "employee", "worker",
        "termination", "retrenchment", "dismissal", "gratuity", "provident fund",
        "maternity", "bonus", "overtime", "labour", "labor", "layoff",
        "resignation", "notice period", "trade union", "minimum wage",
        "वेतन", "मजदूरी", "नियोक्ता", "कर्मचारी", "मजदूर", "छंटनी",
        "ग्रेच्युटी", "भविष्य निधि", "मातृत्व", "नौकरी",
        "சம்பளம்", "கூலி", "முதலாளி", "பணியாளர்", "தொழிலாளர்",
        "జీతం", "వేతనం", "యజమాని", "ఉద్యోగి", "కార్మికుడు",
        "ಸಂಬಳ", "ವೇತನ", "ಉದ್ಯೋಗದಾತ", "ಉದ್ಯೋಗಿ", "ಕಾರ್ಮಿಕ",
        "ശമ്പളം", "കൂലി", "തൊഴിലുടമ", "തൊഴിലാളി",
        "पगार", "मजुरी", "नियोक्ता", "कर्मचारी", "कामगार",
        "বেতন", "মজুরি", "নিয়োগকর্তা", "কর্মচারী", "শ্রমিক",
        "પગાર", "વેતન", "માલિક", "કર્મચારી", "મજૂર",
        "ਤਨਖਾਹ", "ਮਜ਼ਦੂਰੀ", "ਮਾਲਕ", "ਕਰਮਚਾਰੀ", "ਮਜ਼ਦੂਰ",
        "تنخواہ", "اجرت", "مالک", "ملازم", "مزدور",
    )
    property_words = (
        " rent ", " rented ", " rental", " tenant", "tenant ", "landlord",
        "eviction", "evict", "lease", "property", "sale deed", "registry",
        "registration", "stamp duty", "possession", "partition", "mortgage",
        "security deposit", "encroachment", "flat", "apartment", "builder",
        "किराया", "किराएदार", "मकान मालिक", "बेदखली", "संपत्ति",
        "रजिस्ट्री", "कब्जा", "बंटवारा", "बंधक", "फ्लैट",
        "வாடகை", "வாடகையாளர்", "வீட்டு உரிமையாளர்", "வீடு",
        "అద్దె", "అద్దెదారు", "యజమాని", "ఆస్తి", "ఇల్లు",
        "ಬಾಡಿಗೆ", "ಬಾಡಿಗೆದಾರ", "ಮಾಲೀಕ", "ಆಸ್ತಿ", "ಮನೆ",
        "വാടക", "വാടകക്കാരൻ", "ഉടമ", "സ്വത്ത്", "വീട്",
        "भाडे", "भाडेकरू", "घरमालक", "मालमत्ता", "घर",
        "ভাড়া", "ভাড়াটিয়া", "বাড়িওয়ালা", "সম্পত্তি", "বাড়ি",
        "ભાડું", "ભાડૂત", "મકાનમાલિક", "મિલકત", "ઘર",
        "ਕਿਰਾਇਆ", "ਕਿਰਾਏਦਾਰ", "ਮਕਾਨ ਮਾਲਕ", "ਜਾਇਦਾਦ", "ਘਰ",
        "کرایہ", "کرایہ دار", "مالک مکان", "جائیداد", "گھر",
    )
    business_words = (
        "company", "director", "shareholder", "partnership", "llp",
        " contract", "contract ", "agreement", "cheque", "negotiable",
        "arbitration", "business", "firm", "startup", "msme",
        "कंपनी", "साझेदारी", "अनुबंध", "चेक", "व्यापार", "फर्म",
        "நிறுவனம்", "கூட்டாண்மை", "ஒப்பந்தம்", "காசோலை", "வணிகம்",
        "కంపెనీ", "భాగస్వామ్యం", "ఒప్పందం", "చెక్కు", "వ్యాపారం",
        "ಕಂಪನಿ", "ಪಾಲುದಾರಿಕೆ", "ಒಪ್ಪಂದ", "ಚೆಕ್", "ವ್ಯಾಪಾರ",
        "കമ്പനി", "പങ്കാളിത്തം", "കരാർ", "ചെക്ക്", "വ്യാപാരം",
        "कंपनी", "भागीदारी", "करार", "धनादेश", "व्यवसाय",
        "কোম্পানি", "অংশীদারিত্ব", "চুক্তি", "চেক", "ব্যবসা",
        "કંપની", "ભાગીદારી", "કરાર", "ચેક", "વ્યવસાય",
        "ਕੰਪਨੀ", "ਸਾਂਝੇਦਾਰੀ", "ਸਮਝੌਤਾ", "ਚੈੱਕ", "ਕਾਰੋਬਾਰ",
        "کمپنی", "شراکت داری", "معاہدہ", "چیک", "کاروبار",
    )
    family_words = (
        "divorce", "marriage", "maintenance", "alimony", "adoption", "custody",
        "guardian", "inheritance", "succession", "probate", "dowry",
        "domestic violence", "matrimonial", "stridhan", "wife", "husband",
        "ancestral", "coparcenary", "daughter", "heir", "child marriage",
        "तलाक", "विवाह", "भरण-पोषण", "गुजारा भत्ता", "गोद", "अभिरक्षा",
        "विरासत", "उत्तराधिकार", "दहेज", "घरेलू हिंसा", "पत्नी", "पति",
        "बेटी", "वारिस", "बाल विवाह",
        "விவாகரத்து", "திருமணம்", "ஜீவனாம்சம்", "தத்தெடுப்பு", "பரம்பரை",
        "வாரிசு", "மனைவி", "கணவன்", "வரதட்சணை",
        "విడాకులు", "వివాహం", "భరణం", "దత్తత", "వారసత్వం", "భార్య", "భర్త",
        "ವಿಚ್ಛೇದನ", "ವಿವಾಹ", "ಜೀವನಾಂಶ", "ದತ್ತು", "ಉತ್ತರಾಧಿಕಾರ", "ಹೆಂಡತಿ", "ಗಂಡ",
        "വിവാഹമോചനം", "വിവാഹം", "ജീവനാംശം", "ദത്തെടുക്കൽ", "അനന്തരാവകാശം",
        "घटस्फोट", "विवाह", "पोटगी", "दत्तक", "वारसा", "पत्नी", "पती",
        "বিবাহবিচ্ছেদ", "বিবাহ", "ভরণপোষণ", "দত্তক", "উত্তরাধিকার", "স্ত্রী", "স্বামী",
        "છૂટાછેડા", "લગ્ન", "ભરણપોષણ", "દત્તક", "વારસો", "પત્ની", "પતિ",
        "ਤਲਾਕ", "ਵਿਆਹ", "ਭਰਨ-ਪੋਸ਼ਣ", "ਗੋਦ", "ਵਿਰਾਸਤ", "ਪਤਨੀ", "ਪਤੀ",
        "طلاق", "شادی", "نان نفقہ", "گود", "وراثت", "بیوی", "شوہر",
    )
    child_words = (
        "child", "minor", "pocso", "juvenile", "child labour", "child sexual",
        "बच्चा", "बाल", "नाबालिग", "पॉक्सो", "किशोर", "बाल श्रम",
        "குழந்தை", "சிறார்", "பாலியல்", "குழந்தைத் தொழிலாளர்",
        "పిల్లలు", "బాల", "అప్రాప్త వయస్కుడు", "పోక్సో",
        "ಮಗು", "ಮಕ್ಕಳ", "ಅಪ್ರಾಪ್ತ", "ಪೋಕ್ಸೋ",
        "കുട്ടി", "ബാല", "പ്രായപൂർത്തിയാകാത്ത", "പോക്സോ",
        "मूल", "बाल", "अज्ञान", "पॉक्सो",
        "শিশু", "বাল", "নাবালক", "পকসো",
        "બાળક", "બાળ", "સગીર", "પોક્સો",
        "ਬੱਚਾ", "ਬਾਲ", "ਨਾਬਾਲਗ", "ਪੋਕਸੋ",
        "بچہ", "بچوں", "نابالغ", "پوکسو",
    )

    # Order matters: FIR before police ("Zero FIR" is a legal process, not
    # custody); traffic before consumer (e-challan disputes, not refunds);
    # specific subjects before broad ones (street vendor before property,
    # senior citizens before family maintenance, cyber before business).
    if has(*fir_words):
        return "fir"
    if has(*police_words):
        return "police"
    if has(*traffic_words):
        return "traffic"
    if has(*consumer_words):
        return "consumer"
    if has(*rti_words):
        return "rti"
    if has(*senior_words):
        return "senior"
    if has(*food_words):
        return "food"
    if has(*livelihood_words):
        return "livelihood"
    if has(*cyber_words):
        return "cyber"
    if has(*identity_words):
        return "identity"
    if has(*utility_words):
        return "utility"
    if has(*education_words):
        return "education"
    if has(*labour_words):
        return "labour"
    if has(*property_words):
        return "property"
    if has(*business_words):
        return "business"
    if has(*family_words):
        return "family"
    if has(*child_words):
        return "child"
    return "default"
