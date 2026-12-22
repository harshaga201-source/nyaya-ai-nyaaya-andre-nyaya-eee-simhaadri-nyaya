import os
import io
import re
import math
import hashlib
import json
import logging
from typing import List, Optional, Dict, Any
from backend.config import settings
from backend.services.localization import (
    DISCLAIMER,
    detect_category,
    get_generic_steps,
    get_plain_meaning,
    get_plain_templates,
    get_templates,
)
from backend.services.translate import translate_texts

logger = logging.getLogger(__name__)

# Feature vector dimensionality for fallback deterministic embeddings
EMBEDDING_DIM = 384

# Context-aware, grounded next steps. These are actions a citizen can actually
# take, not a restatement of the section. The citations in each step point back
# to the retrieved provisions so the answer stays verifiable.
PRACTICAL_STEPS: Dict[str, Dict[str, List[str]]] = {
    "en": {
        "police": [
            "Ask the officer for the exact grounds of arrest and whether the offence is bailable [BNSS Section 47].",
            "Ask for the arrest memo and ensure a family member or friend is informed without delay [BNSS Section 36].",
            "For offences punishable up to 7 years, ask whether a notice of appearance can be issued instead [BNSS Section 35].",
            "Ask to consult an advocate of your choice during interrogation [BNSS Section 38].",
            "A person in custody must be produced before a Magistrate without unnecessary delay, and cannot be detained beyond 24 hours [BNSS Sections 57, 58].",
            "If the person is a woman, note the sunrise/sunset and woman-officer safeguards [BNSS Section 43].",
        ],
        "fir": [
            "Give the complaint in writing at the nearest police station; jurisdiction does not bar a Zero FIR [BNSS Section 173].",
            "Ask for a free copy of the FIR or the written acknowledgment of your complaint.",
            "If the police refuse, send a written complaint to the district Superintendent of Police and keep the receipt.",
            "Call Tele-Law 14454 or consult an advocate if the refusal continues.",
        ],
        "traffic": [
            "Check the challan number, vehicle number, section and amount on echallan.parivahan.gov.in.",
            "Show your licence, RC, insurance and PUC through DigiLocker or mParivahan; digital copies are legally valid [MVA Section 130].",
            "Pay a valid challan only on the official portal, never through an unknown third party.",
            "Contest a wrong challan before the Virtual Court or Lok Adalat with photos, receipts or dashcam evidence [MVA Section 208].",
        ],
        "consumer": [
            "Send a written complaint to the seller asking for repair, replacement or refund; keep the invoice and warranty card.",
            "File the complaint on e-Daakhil or before the District Consumer Commission [CPA Section 35].",
            "Claim refund, compensation for loss or suffering, and litigation costs [CPA Section 39].",
            "File within 2 years of the cause of action; delay can be condoned only with reasons [CPA Section 69].",
        ],
        "rti": [
            "File the application with the concerned Public Information Officer and pay the prescribed fee [RTI Act Section 6].",
            "The PIO must reply within 30 days, or 48 hours where life or liberty is involved [RTI Act Section 7].",
            "If there is no reply or an unsatisfactory reply, file the first appeal [RTI Act Section 19].",
            "Unjustified delay can attract a penalty of up to Rs 25,000 on the officer [RTI Act Section 20].",
        ],
        "family": [
            "Collect the marriage certificate, income proof, residence proof and evidence of cruelty, desertion or neglect.",
            "For maintenance, apply under the Hindu Adoptions and Maintenance Act or BNSS Section 144 as applicable [HAMA Sections 18, 20].",
            "For divorce, file under the applicable marriage law (Hindu Marriage Act Section 13 or Special Marriage Act Section 27).",
            "For domestic violence, seek protection, residence and monetary orders from the Magistrate [PWDVA Sections 18-20].",
            "For inheritance, obtain the legal heir or succession certificate and apply under the Hindu Succession Act.",
        ],
        "labour": [
            "Collect the appointment letter, salary slips, bank statements, attendance records and termination letter.",
            "Send a written demand for unpaid wages or dues to the employer and keep proof of delivery.",
            "Approach the Labour Commissioner or the competent authority under the Code on Wages or Industrial Relations Code [Code on Wages Sections 17, 45].",
            "For gratuity or maternity benefit, apply under the Code on Social Security [Sections 53, 60].",
            "Note every date and amount; consult a labour lawyer before filing a claim.",
        ],
        "property": [
            "Read the lease or sale agreement carefully, especially the notice, rent and termination clauses.",
            "Send and preserve written notices, rent receipts and bank transfer records.",
            "For a sale, ensure a registered deed and check encumbrances before paying [TPA Section 54; Registration Act Section 17].",
            "For eviction or possession, file before the competent civil court; do not use self-help or force.",
            "Security-deposit disputes depend on the rent agreement and the applicable State Rent Control Act; preserve the handover inventory.",
        ],
        "business": [
            "Gather the contract, invoices, delivery proof, emails and payment records.",
            "Send a written demand or legal notice before filing.",
            "For a dishonoured cheque, send the statutory notice and file under the Negotiable Instruments Act within limitation [Section 138].",
            "For breach of contract, claim damages or compensation [Indian Contract Act Sections 73, 74].",
            "If the agreement has an arbitration clause, consider arbitration before litigation.",
        ],
        "cyber": [
            "Report immediately on cybercrime.gov.in and call 1930 for payment fraud.",
            "Preserve screenshots, transaction IDs, email headers, UPI references and bank statements.",
            "Inform your bank at once and ask it to freeze or reverse the fraudulent transaction.",
            "File an FIR at the cyber police station; identity theft and online cheating are punishable [IT Act Sections 66C, 66D].",
            "Do not pay any 'recovery fee' to the fraudster or an unknown agent.",
        ],
        "education": [
            "Apply in writing to the school and keep the acknowledgment or rejection letter.",
            "Quote the RTE Act and the admission timeline in your complaint [RTE Act Sections 3, 12].",
            "Complain to the local education authority or District Education Officer [RTE Act Section 15].",
            "Capitation fees and unlawful screening are prohibited [RTE Act Section 13].",
        ],
        "identity": [
            "Apply through the official Passport Seva or Aadhaar portal and keep the acknowledgement number.",
            "If rejected, ask for the written reason and use the prescribed appeal or review remedy [Passports Act Sections 4, 5].",
            "For Aadhaar problems, use the UIDAI grievance portal; Aadhaar is not proof of citizenship [Aadhaar Act Section 8].",
            "For citizenship matters, follow the Citizenship Act procedure and consult an advocate.",
        ],
        "utility": [
            "Keep the bill, meter reading, payment receipts and complaint number.",
            "Send a written complaint to the electricity licensee and note the complaint reference.",
            "If unresolved, approach the Consumer Grievance Redressal Forum or Electricity Ombudsman [Electricity Act Section 57].",
            "A disconnection must follow the statutory notice and procedure [Electricity Act Section 56].",
        ],
        "child": [
            "If a child is in immediate danger, call 112 or 1098 and move the child to safety.",
            "Report sexual abuse to the police or Childline; POCSO protects the child's identity and dignity [POCSO Sections 3, 4, 7].",
            "For a child in conflict with law, involve the Juvenile Justice Board and a legal aid lawyer [JJ Act Sections 4, 14, 18].",
            "Do not settle a serious child offence privately; ask for free legal aid.",
        ],
        "senior": [
            "Apply to the Maintenance Tribunal in the district where the senior citizen lives [Senior Citizens Act Sections 4, 5].",
            "Attach proof of age, relationship, income and neglect.",
            "Seek monthly maintenance and enforcement of the order [Senior Citizens Act Sections 9, 11].",
            "Contact the District Social Welfare Officer or free legal aid for help.",
        ],
        "food": [
            "Check your ration card and eligibility details with the fair price shop.",
            "Ask for the entitlement in writing and keep the distribution receipt.",
            "Complain to the District Grievance Redressal Officer [NFSA Section 3].",
            "Escalate to the State Food Commission if the denial continues.",
        ],
        "livelihood": [
            "Apply for a certificate of vending to the Town Vending Committee [Street Vendors Act Section 4].",
            "Keep proof of vending and ensure you are included in the survey.",
            "Challenge arbitrary eviction or relocation before the committee or the competent court [Street Vendors Act Section 18].",
            "If relocation is ordered, ask for a replacement site and transition support [Street Vendors Act Section 13].",
        ],
        "default": [
            "Keep all documents, notices and payment proof safely.",
            "Note the dates, names and reference numbers of every communication.",
            "Ask for a written reason for any refusal or adverse order.",
            "Contact a verified advocate or Tele-Law 14454 before filing.",
        ],
    },
    "hi": {
        "police": [
            "अधिकारी से गिरफ्तारी के सटीक आधार और अपराध के जमानती होने की जानकारी मांगें [BNSS Section 47]।",
            "गिरफ्तारी मेमो मांगें और परिवार या मित्र को तुरंत सूचित करें [BNSS Section 36]।",
            "7 वर्ष तक की सजा वाले अपराध में उपस्थिति नोटिस के विकल्प के बारे में पूछें [BNSS Section 35]।",
            "पूछताछ के दौरान अपनी पसंद के अधिवक्ता से सलाह लेने की मांग करें [BNSS Section 38]।",
            "हिरासत में लिए गए व्यक्ति को बिना अनावश्यक देरी मजिस्ट्रेट के सामने पेश करना होगा और 24 घंटे से अधिक नहीं रोका जा सकता [BNSS Sections 57, 58]।",
            "यदि व्यक्ति महिला है तो सूर्योदय-सूर्यास्त और महिला अधिकारी के नियमों का ध्यान रखें [BNSS Section 43]।",
        ],
        "fir": [
            "निकटतम पुलिस थाने में लिखित शिकायत दें; क्षेत्राधिकार जीरो एफआईआर नहीं रोकता [BNSS Section 173]।",
            "एफआईआर की मुफ्त प्रति या शिकायत की लिखित पावती मांगें।",
            "पुलिस मना करे तो जिला पुलिस अधीक्षक को लिखित शिकायत भेजें और रसीद रखें।",
            "मना करने पर टेली-लॉ 14454 पर कॉल करें या अधिवक्ता से सलाह लें।",
        ],
        "traffic": [
            "echallan.parivahan.gov.in पर चालान नंबर, वाहन नंबर, धारा और राशि जांचें।",
            "लाइसेंस, आरसी, बीमा और पीयूसी डिजिलॉकर या एम-परिवहन पर दिखाएं; डिजिटल प्रति मान्य है [MVA Section 130]।",
            "वैध चालान का भुगतान केवल सरकारी पोर्टल पर करें, किसी अनजान तीसरे पक्ष से नहीं।",
            "गलत चालान को फोटो, रसीद या डैशकैम सबूत के साथ वर्चुअल कोर्ट या लोक अदालत में चुनौती दें [MVA Section 208]।",
        ],
        "consumer": [
            "विक्रेता को लिखित शिकायत भेजकर मरम्मत, बदलाव या रिफंड मांगें; बिल और वारंटी कार्ड रखें।",
            "ई-दाखिल या जिला उपभोक्ता आयोग में शिकायत दर्ज करें [CPA Section 35]।",
            "रिफंड, नुकसान का मुआवजा और वाद-व्यय मांगें [CPA Section 39]।",
            "कारण उत्पन्न होने के 2 वर्ष के भीतर शिकायत करें; देरी के लिए कारण बताना होगा [CPA Section 69]।",
        ],
        "rti": [
            "संबंधित लोक सूचना अधिकारी को आवेदन दें और निर्धारित शुल्क जमा करें [RTI Act Section 6]।",
            "लोक सूचना अधिकारी को 30 दिन में जवाब देना होता है; जीवन या स्वतंत्रता के मामले में 48 घंटे [RTI Act Section 7]।",
            "जवाब न मिले या असंतोषजनक हो तो पहली अपील दर्ज करें [RTI Act Section 19]।",
            "बिना कारण देरी पर अधिकारी पर 25,000 रुपये तक जुर्माना लग सकता है [RTI Act Section 20]।",
        ],
        "family": [
            "विवाह प्रमाणपत्र, आय प्रमाण, निवास प्रमाण और क्रूरता, परित्याग या उपेक्षा के सबूत इकट्ठा करें।",
            "भरण-पोषण के लिए हिंदू दत्तक एवं भरण-पोषण अधिनियम या BNSS Section 144 के तहत आवेदन करें [HAMA Sections 18, 20]।",
            "तलाक के लिए लागू विवाह कानून के तहत याचिका दें (हिंदू विवाह अधिनियम Section 13 या विशेष विवाह अधिनियम Section 27)।",
            "घरेलू हिंसा में मजिस्ट्रेट से संरक्षण, निवास और आर्थिक आदेश मांगें [PWDVA Sections 18-20]।",
            "विरासत के लिए वारिस या उत्तराधिकार प्रमाणपत्र प्राप्त कर हिंदू उत्तराधिकार अधिनियम के तहत आवेदन करें।",
        ],
        "labour": [
            "नियुक्ति पत्र, वेतन पर्ची, बैंक स्टेटमेंट, उपस्थिति रिकॉर्ड और बर्खास्तगी पत्र इकट्ठा करें।",
            "बकाया वेतन या दावों के लिए नियोक्ता को लिखित मांग भेजें और डिलीवरी का सबूत रखें।",
            "श्रम आयुक्त या वेतन संहिता/औद्योगिक संबंध संहिता के सक्षम प्राधिकरण के पास जाएं [Code on Wages Sections 17, 45]।",
            "ग्रेच्युटी या मातृत्व लाभ के लिए सामाजिक सुरक्षा संहिता के तहत आवेदन करें [Sections 53, 60]।",
            "हर तारीख और राशि नोट करें; दावा दायर करने से पहले श्रम कानून विशेषज्ञ से सलाह लें।",
        ],
        "property": [
            "लीज या विक्रय समझौते की नोटिस, किराया और समाप्ति शर्तें ध्यान से पढ़ें।",
            "लिखित नोटिस, किराया रसीद और बैंक ट्रांसफर रिकॉर्ड भेजें और सुरक्षित रखें।",
            "बिक्री में पंजीकृत विलेख सुनिश्चित करें और भुगतान से पहले भार जांचें [TPA Section 54; Registration Act Section 17]।",
            "बेदखली या कब्जे के लिए सक्षम सिविल अदालत में मुकदमा करें; खुद बलपूर्वक कब्जा न लें।",
            "सिक्योरिटी डिपॉजिट विवाद किराया समझौते और राज्य किराया कानून पर निर्भर है; हैंडओवर इन्वेंटरी रखें।",
        ],
        "business": [
            "अनुबंध, बिल, डिलीवरी प्रमाण, ईमेल और भुगतान रिकॉर्ड इकट्ठा करें।",
            "मुकदमे से पहले लिखित मांग या कानूनी नोटिस भेजें।",
            "अनादृत चेक पर वैधानिक नोटिस भेजकर परक्राम्य लिखत अधिनियम के तहत समय सीमा में शिकायत करें [Section 138]।",
            "अनुबंध भंग पर हर्जाना या मुआवजा मांगें [Indian Contract Act Sections 73, 74]।",
            "समझौते में मध्यस्थता खंड हो तो मुकदमे से पहले मध्यस्थता पर विचार करें।",
        ],
        "cyber": [
            "cybercrime.gov.in पर तुरंत शिकायत करें और भुगतान धोखाधड़ी में 1930 पर कॉल करें।",
            "स्क्रीनशॉट, ट्रांजैक्शन आईडी, ईमेल हेडर, यूपीआई संदर्भ और बैंक स्टेटमेंट सुरक्षित रखें।",
            "बैंक को तुरंत सूचित करें और धोखाधड़ी वाला लेनदेन रोकने या उलटने का अनुरोध करें।",
            "साइबर पुलिस थाने में एफआईआर दर्ज करें; पहचान की चोरी और ऑनलाइन धोखा दंडनीय है [IT Act Sections 66C, 66D]।",
            "धोखाधड़ी करने वाले या किसी अनजान एजेंट को 'रिकवरी फीस' न दें।",
        ],
        "education": [
            "स्कूल को लिखित आवेदन दें और पावती या अस्वीकृति पत्र रखें।",
            "शिकायत में आरटीई अधिनियम और प्रवेश समय सीमा का हवाला दें [RTE Act Sections 3, 12]।",
            "स्थानीय शिक्षा प्राधिकरण या जिला शिक्षा अधिकारी से शिकायत करें [RTE Act Section 15]।",
            "कैपिटेशन फीस और अवैध चयन प्रक्रिया प्रतिबंधित है [RTE Act Section 13]।",
        ],
        "identity": [
            "आधिकारिक पासपोर्ट सेवा या आधार पोर्टल से आवेदन करें और पावती नंबर रखें।",
            "अस्वीकृति पर लिखित कारण मांगें और निर्धारित अपील या पुनर्विचार का उपाय करें [Passports Act Sections 4, 5]।",
            "आधार समस्या के लिए UIDAI शिकायत पोर्टल का उपयोग करें; आधार नागरिकता का प्रमाण नहीं है [Aadhaar Act Section 8]।",
            "नागरिकता के मामले में नागरिकता अधिनियम की प्रक्रिया अपनाएं और अधिवक्ता से सलाह लें।",
        ],
        "utility": [
            "बिल, मीटर रीडिंग, भुगतान रसीद और शिकायत नंबर रखें।",
            "बिजली कंपनी को लिखित शिकायत भेजें और शिकायत संदर्भ नोट करें।",
            "समाधान न होने पर उपभोक्ता शिकायत निवारण मंच या बिजली लोकपाल के पास जाएं [Electricity Act Section 57]।",
            "बिजली काटने से पहले वैधानिक नोटिस और प्रक्रिया का पालन आवश्यक है [Electricity Act Section 56]।",
        ],
        "child": [
            "बच्चा तत्काल खतरे में हो तो 112 या 1098 पर कॉल करें और बच्चे को सुरक्षित स्थान पर ले जाएं।",
            "यौन शोषण की रिपोर्ट पुलिस या चाइल्डलाइन को करें; पॉक्सो बच्चे की पहचान और गरिमा की रक्षा करता है [POCSO Sections 3, 4, 7]।",
            "कानून से टकराव में बच्चे के लिए किशोर न्याय बोर्ड और विधिक सहायता वकील को शामिल करें [JJ Act Sections 4, 14, 18]।",
            "गंभीर बाल अपराध को निजी तौर पर समझौते से न निपटाएं; मुफ्त कानूनी सहायता मांगें।",
        ],
        "senior": [
            "वरिष्ठ नागरिक के निवास वाले जिले के रखरखाव न्यायाधिकरण में आवेदन करें [Senior Citizens Act Sections 4, 5]।",
            "आयु, रिश्ते, आय और उपेक्षा के सबूत संलग्न करें।",
            "मासिक भरण-पोषण और आदेश के प्रवर्तन की मांग करें [Senior Citizens Act Sections 9, 11]।",
            "जिला समाज कल्याण अधिकारी या मुफ्त कानूनी सहायता से मदद लें।",
        ],
        "food": [
            "उचित दर दुकान पर राशन कार्ड और पात्रता विवरण जांचें।",
            "हक की लिखित पुष्टि मांगें और वितरण रसीद रखें।",
            "जिला शिकायत निवारण अधिकारी के पास शिकायत करें [NFSA Section 3]।",
            "इनकार जारी रहे तो राज्य खाद्य आयोग में अपील करें।",
        ],
        "livelihood": [
            "नगर वेंडिंग समिति के पास वेंडिंग प्रमाणपत्र के लिए आवेदन करें [Street Vendors Act Section 4]।",
            "वेंडिंग का सबूत रखें और सुनिश्चित करें कि सर्वेक्षण में आपका नाम है।",
            "मनमानी बेदखली या स्थानांतरण को समिति या सक्षम अदालत में चुनौती दें [Street Vendors Act Section 18]।",
            "स्थानांतरण का आदेश हो तो वैकल्पिक स्थल और सहायता मांगें [Street Vendors Act Section 13]।",
        ],
        "default": [
            "सभी दस्तावेज़, नोटिस और भुगतान के सबूत सुरक्षित रखें।",
            "हर बातचीत की तारीख, नाम और संदर्भ संख्या नोट करें।",
            "किसी भी मना करने या प्रतिकूल आदेश का लिखित कारण मांगें।",
            "फाइल करने से पहले सत्यापित अधिवक्ता या टेली-लॉ 14454 से संपर्क करें।",
        ],
    },
}


SYSTEM_PROMPT = """You are NyayaSathi, a strictly factual and helpful Indian Legal Awareness Assistant.
Your mission is to provide accurate legal information derived directly and exclusively from the provided statutory provisions.

STRICT CONSTRAINTS:
1. Answer ONLY and EXCLUSIVELY using the retrieved legal sections provided in the context below.
2. For EVERY claim, rule, or penalty mentioned, you MUST explicitly cite the statutory provision in the exact format: "[Act Name, Section X]".
3. NEVER invent or hallucinate statutory sections, fines, case names, or legal rules.
4. If the retrieved legal sections do NOT cover the user's specific question, you MUST explicitly state that the topic is not covered in your current statutory database, and recommend consulting a verified advocate or calling the Government of India Tele-Law toll-free helpline at 14454.
5. Statutory Mapping: Always respect the transition to India's new criminal codes:
   - Indian Penal Code (IPC) -> Bharatiya Nyaya Sanhita (BNS)
   - Code of Criminal Procedure (CrPC) -> Bharatiya Nagarik Suraksha Sanhita (BNSS)
   - Indian Evidence Act -> Bharatiya Sakshya Adhiniyam (BSA)
   Mention the old and new sections where relevant so citizens can understand both.
6. Language & Formatting:
   - Reply in the user's requested language ({target_language}).
   - In translated replies, KEEP Act names, section numbers, and legal codes in English inside brackets (e.g. "[Motor Vehicles Act, Section 183]" or "[Bharatiya Nagarik Suraksha Sanhita (BNSS), Section 35]").
   - If the user wrote in a different Indic language, auto-adapt to communicate clearly.
7. Plain language first:
   - Begin with a short "In simple words" explanation that a person without legal training can understand.
   - Follow with "What this means for you", the exact statutory citations under "What the law says", and numbered "Practical next steps".
   - When the citizen is continuing an earlier conversation, connect the answer to that earlier topic.
8. Mandatory Disclaimer:
   ALWAYS conclude your response with the exact sentence:
   "Legal information, not legal advice."
"""


def _clip_text(text: str, limit: int) -> str:
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    if len(clean) <= limit:
        return clean
    clipped = clean[:limit]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(" ,;:") + "..."


def _first_sentences(text: str, limit: int = 300) -> str:
    """Return the operative opening of a statutory provision in plain form."""
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    clean = re.sub(r"^\(?\d+[A-Za-z]?\)?[\s.\-]+", "", clean)
    parts = re.split(r"(?<=[.!?])\s+", clean)
    plain = " ".join(parts[:2]).strip() or clean
    return _clip_text(plain, limit)

def _fallback_embedding(text: str) -> List[float]:
    """
    Deterministic normalized embedding generator based on token hashed projections.
    Provides reliable, cosine-comparable embeddings even without an internet connection or API key.
    """
    vec = [0.0] * EMBEDDING_DIM
    words = text.lower().replace("\n", " ").split()
    if not words:
        return [0.0] * EMBEDDING_DIM
        
    for i, word in enumerate(words):
        # unigram
        h = int(hashlib.md5(word.encode('utf-8')).hexdigest(), 16)
        idx = h % EMBEDDING_DIM
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign * 1.0
        
        # bigram
        if i < len(words) - 1:
            bigram = f"{word}_{words[i+1]}"
            hb = int(hashlib.md5(bigram.encode('utf-8')).hexdigest(), 16)
            idx_b = hb % EMBEDDING_DIM
            sign_b = 1.0 if ((hb >> 8) & 1) == 0 else -1.0
            vec[idx_b] += sign_b * 1.5

    # L2 normalize
    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0:
        return [x / norm for x in vec]
    return vec

class GeminiService:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")
        self.client = None
        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
                logger.info("Initialized Google GenAI Client successfully.")
            except Exception as e:
                logger.warning(f"Could not initialize GenAI client: {e}. Fallback enabled.")

    @property
    def is_available(self) -> bool:
        """True when a real Gemini client is configured (and was initialisable)."""
        return self.client is not None

    def get_embedding(self, text: str) -> List[float]:
        """Generate embedding vector using Gemini API or fallback vectorizer."""
        if self.client:
            try:
                # Using official google-genai SDK
                result = self.client.models.embed_content(
                    model=settings.GEMINI_EMBEDDING_MODEL,
                    contents=text,
                )
                if hasattr(result, "embedding") and result.embedding:
                    return result.embedding.values
                if hasattr(result, "embeddings") and result.embeddings:
                    return result.embeddings[0].values
            except Exception as e:
                logger.warning(f"Gemini embed_content call failed: {e}. Using fallback vectorizer.")
        return _fallback_embedding(text)

    def get_local_embedding(self, text: str) -> List[float]:
        """Fast deterministic embedding (no network), used for bulk ingestion.

        Keeping the whole corpus on the same 384-dimension vector space avoids
        a mixed-dimension database when an API key is added later.
        """
        return _fallback_embedding(text)

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        """Generate text using Gemini fast model (gemini-2.5-flash / gemini-1.5-flash)."""
        if self.client:
            try:
                from google.genai import types
                config = types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2, # Low temperature for accurate legal citations
                )
                response = self.client.models.generate_content(
                    model=settings.GEMINI_CHAT_MODEL,
                    contents=prompt,
                    config=config,
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                logger.warning(f"Gemini generate_content failed on {settings.GEMINI_CHAT_MODEL}: {e}. Retrying backup {settings.GEMINI_BACKUP_MODEL}...")
                try:
                    response = self.client.models.generate_content(
                        model=settings.GEMINI_BACKUP_MODEL,
                        contents=prompt,
                    )
                    if response and response.text:
                        return response.text.strip()
                except Exception as e2:
                    logger.warning(f"Gemini backup failed: {e2}. Using local synthesis.")
        
        # Local deterministic synthesis fallback
        return self._local_synthesis(prompt, system_instruction)

    def transcribe_audio(self, audio_bytes: bytes, mime_type: str = "audio/wav", language: str = "en") -> str:
        """Transcribe speech using Gemini multimodal audio capabilities."""
        if self.client:
            try:
                from google.genai import types
                prompt = f"Transcribe the spoken speech in this audio accurately. Target language: {language}. Return ONLY the transcribed text without commentary."
                response = self.client.models.generate_content(
                    model=settings.GEMINI_CHAT_MODEL,
                    contents=[
                        types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                        prompt
                    ]
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                logger.warning(f"Gemini audio transcription failed: {e}. Using fallback.")
                
        # No API key / network: do NOT fabricate a transcript. Repeating a canned
        # sentence made every voice query look identical. The client shows a clear
        # "could not transcribe, please type" message when this is empty.
        return ""

    def analyze_document_multimodal(self, file_bytes: bytes, mime_type: str, prompt: str) -> str:
        """Analyze legal document (PDF / image) using Gemini multimodal."""
        if self.client:
            try:
                from google.genai import types
                response = self.client.models.generate_content(
                    model=settings.GEMINI_CHAT_MODEL,
                    contents=[
                        types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                        prompt
                    ]
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                logger.warning(f"Gemini multimodal document analysis failed: {e}.")
        return ""

    def generate_legal_answer(
        self,
        query: str,
        search_query: str,
        language: str,
        sources: List[Dict[str, Any]],
        category: str,
        history_text: str = "",
        follow_up: bool = False,
        context_query: Optional[str] = None,
    ) -> str:
        """Answer a legal question in plain language, grounded in the sources.

        This is the single entry point used by the chat RAG pipeline. It keeps
        the online (Gemini) and offline (deterministic) answers in the same
        shape: simple summary -> exact law -> practical next steps.
        """
        lang = (language or "en").lower()
        if not sources:
            return str(get_templates(lang)["no_sources"])

        if self.client:
            prompt = self._build_legal_prompt(
                query=query,
                search_query=search_query,
                language=lang,
                sources=sources,
                history_text=history_text,
                follow_up=follow_up,
                context_query=context_query,
            )
            system_instruction = SYSTEM_PROMPT.format(
                target_language=f"{settings.LANGUAGE_NAMES.get(lang, 'English')} ({lang})"
            )
            answer = self.generate_text(prompt, system_instruction=system_instruction)
            if answer and len(answer.strip()) > 20:
                if DISCLAIMER.lower() not in answer.lower():
                    answer = f"{answer.strip()}\n\n{DISCLAIMER}"
                return answer

        return self._render_plain_answer(
            user_query=query,
            lang=lang,
            sources=sources,
            category=category,
            follow_up=follow_up,
            context_query=context_query,
        )

    def _build_legal_prompt(
        self,
        query: str,
        search_query: str,
        language: str,
        sources: List[Dict[str, Any]],
        history_text: str,
        follow_up: bool,
        context_query: Optional[str],
    ) -> str:
        context_parts = []
        for idx, chunk in enumerate(sources[:5], 1):
            context_parts.append(
                f"[Source {idx}]: {chunk['act']} - {chunk['section']}: {chunk.get('title', '')}\n"
                f"{chunk.get('content', '')}"
            )

        return f"""
CONVERSATION SO FAR:
{history_text or '(This is the first question.)'}

FOLLOW-UP: {'yes' if follow_up else 'no'}
EARLIER TOPIC: {context_query or '(none)'}
USER QUESTION: {query}
SEARCH QUERY (English translation for retrieval): {search_query or query}
REQUESTED LANGUAGE: {settings.LANGUAGE_NAMES.get(language, 'English')} ({language})

RETRIEVED LEGAL SECTIONS:
{chr(10).join(context_parts)}

Answer in this exact shape:
1. Start with a 2-3 sentence answer in everyday language under the heading "In simple words". Explain the law as you would to a neighbour who is not a lawyer.
2. Add "What this means for you": connect the facts in the question to the practical consequence.
3. Add "What the law says": cite every relevant provision as [Act, Section X]. Use up to 5 retrieved sections. Do not cite a section that was not retrieved.
4. Add "Practical next steps": numbered actions the citizen can actually take (where to file, what documents, time limits, official portal/helpline).
5. If FOLLOW-UP is yes, explicitly connect the answer to EARLIER TOPIC instead of starting from scratch.
6. If the retrieved sections do not cover the specific question, say so plainly and recommend a verified advocate or Tele-Law 14454. Never invent a section.
7. Reply in the requested language. Keep Act names and section numbers in English inside brackets.
8. End with exactly: "{DISCLAIMER}"
"""

    def _render_plain_answer(
        self,
        user_query: str,
        lang: str,
        sources: List[Dict[str, Any]],
        category: Optional[str] = None,
        follow_up: bool = False,
        context_query: Optional[str] = None,
    ) -> str:
        """Render the deterministic plain-language answer.

        The summary is extracted from the top retrieved provision, so it stays
        faithful to the statute while being much easier to read. The practical
        steps are domain-specific for English and Hindi and localised generic
        actions for the other supported languages.
        """
        lang = (lang or "en").lower()
        templates = get_templates(lang)
        headings = get_plain_templates(lang)
        cat = category or detect_category(user_query)
        sources = sources[:5]

        if not sources:
            return str(templates["no_sources"])

        excerpts = [_clip_text((source.get("content") or ""), 380) for source in sources]
        local_excerpts = translate_texts(excerpts, lang) if lang != "en" else excerpts

        top = sources[0]
        top_title = f" — {top.get('title')}" if top.get("title") else ""
        top_plain = _first_sentences(local_excerpts[0], 310)

        out = [str(headings["intro"]).format(query=user_query)]
        if follow_up and context_query:
            out.append(f"{headings['continuing']}: \"{_clip_text(context_query, 150)}\"")
        out.append("")
        out.append(str(headings["simple"]))
        out.append(f"[{top['act']}, {top['section']}]{top_title}: {top_plain}")
        out.append("")
        out.append(str(headings["meaning"]))
        out.append(get_plain_meaning(lang, cat))
        out.append("")
        out.append(str(headings["law"]))
        for idx, (source, excerpt) in enumerate(zip(sources, local_excerpts), 1):
            title = f" — {source.get('title')}" if source.get("title") else ""
            out.append(f"{idx}. [{source['act']}, {source['section']}]{title}")
            out.append(f"{templates['source_label']}: {excerpt}\n")

        out.append(str(headings["steps"]))
        steps = PRACTICAL_STEPS.get(lang, {}).get(cat) or []
        if not steps:
            # Localised category rights (where available) followed by the
            # localised generic actions. This keeps every language useful.
            bullets = templates["bullets"].get(cat, templates["bullets"]["default"])  # type: ignore[index]
            if bullets:
                out.append(str(templates["safeguards_heading"]))
                out.extend(str(item) for item in bullets)
            steps = get_generic_steps(lang)
        for idx, step in enumerate(steps[:6], 1):
            out.append(f"{idx}. {step}")

        out.append("")
        out.append(str(templates["note"]))
        out.append("")
        out.append(DISCLAIMER)
        return "\n".join(out)

    def _render_localized(
        self,
        user_query: str,
        lang: str,
        sources: List[Dict[str, Any]],
        category: str | None = None,
    ) -> str:
        """Backward-compatible wrapper around the plain-language renderer."""
        return self._render_plain_answer(user_query, lang, sources, category)

    def _local_synthesis(self, prompt: str, system_instruction: Optional[str]) -> str:
        """Parse a RAG prompt and render a grounded plain-language answer."""
        # Everything after the sources is instruction text; keeping it would
        # leak the prompt into the "statutory" excerpt.
        prompt = prompt.split("Answer in this exact shape", 1)[0]
        lines = prompt.split("\n")
        user_query = ""
        req_lang = "en"
        search_query = ""
        follow_up = False
        context_query = ""

        for line in lines:
            if line.startswith("USER QUESTION:"):
                user_query = line.replace("USER QUESTION:", "", 1).strip()
            elif line.startswith("SEARCH QUERY"):
                search_query = line.split(":", 1)[1].strip() if ":" in line else ""
            elif line.startswith("FOLLOW-UP:"):
                follow_up = line.split(":", 1)[1].strip().lower() in {"yes", "true", "1"}
            elif line.startswith("EARLIER TOPIC:"):
                context_query = line.split(":", 1)[1].strip()
                if context_query in {"(none)", "none"}:
                    context_query = ""
            elif line.startswith("REQUESTED LANGUAGE:"):
                val = line.replace("REQUESTED LANGUAGE:", "", 1).strip()
                if "(" in val and ")" in val:
                    req_lang = val.split("(")[-1].replace(")", "").strip().lower()
                elif "hindi" in val.lower():
                    req_lang = "hi"
                elif "kannada" in val.lower():
                    req_lang = "kn"

        # Parse sources: "[Source 1]: Act - Section: Title" followed by text.
        raw_sources = re.split(r"\[Source\s+\d+\]:\s*", prompt)
        sources: List[Dict[str, Any]] = []
        for raw in raw_sources[1:]:
            source_lines = raw.strip().split("\n")
            if not source_lines:
                continue
            header = source_lines[0].strip()
            body_lines = [
                item.strip()
                for item in source_lines[1:]
                if item.strip()
                and not item.startswith("Act:")
                and not item.startswith("Section:")
                and not item.startswith("Title:")
                and not item.startswith("Text:")
                and not item.startswith("Answer in this exact shape")
            ]
            body = " ".join(body_lines)

            act = ""
            section = ""
            title = ""
            if " - " in header:
                act_part, rest = header.split(" - ", 1)
                act = act_part.strip()
                if ":" in rest:
                    section_part, title_part = rest.split(":", 1)
                    section = section_part.strip()
                    title = title_part.strip()
                else:
                    section = rest.strip()
            else:
                act = header

            if act and section:
                sources.append({
                    "act": act,
                    "section": section,
                    "title": title,
                    "content": body,
                })

        if not sources:
            return str(get_templates(req_lang)["no_sources"])

        cat = detect_category(f"{user_query} {search_query}")
        return self._render_plain_answer(
            user_query=user_query,
            lang=req_lang,
            sources=sources,
            category=cat,
            follow_up=follow_up,
            context_query=context_query or None,
        )


gemini_service = GeminiService()
