"""Multi-turn conversation memory for NyayaSathi.

The chat screen is a dialogue, not a search box. This module stores every turn,
detects when the new message is a follow-up to the earlier query, resolves the
topic so retrieval does not drift, and proposes useful next questions in the
citizen's language.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple

from backend.models.database import get_db
from backend.services.localization import detect_category

logger = logging.getLogger(__name__)

MAX_TITLE_CHARS = 140
MAX_STORED_CITATIONS = 5
HISTORY_LIMIT = 12

# Words that point back to something already discussed. English and Indic
# equivalents are included because citizens freely mix scripts.
_REFERENCE_RE = re.compile(
    r"\b(?:it|its|it's|this|that|these|those|they|them|their|there|then|"
    r"the same|such|he|she|him|her|his|above|previous|earlier|said|"
    r"aage|aur|phir|uska|uski|uske|yeh|ye|woh|wo|vahi|"
    r"उस|उसका|उसकी|उसके|यह|ये|वह|वही|फिर|आगे|और|पिछला|पिछले|"
    r"அது|இது|அவர்|மேலும்|பிறகு|முந்தைய|"
    r"అది|ఇది|అతను|ఆమె|తరువాత|మునుపటి|"
    r"ಅದು|ಇದು|ಅವರು|ನಂತರ|ಹಿಂದಿನ|"
    r"അത്|ഇത്|അവർ|പിന്നീട്|മുമ്പത്തെ|"
    r"ते|ती|तो|नंतर|मागील|"
    r"এটা|ওটা|সেটা|পরে|আগের|"
    r"એ|તે|પછી|અગાઉન|"
    r"ਇਹ|ਉਹ|ਫਿਰ|ਪਿਛਲ|"
    r"یہ|وہ|پھر|پچھل)"
    r"\b",
    re.IGNORECASE,
)

_FOLLOW_UP_OPENER_RE = re.compile(
    r"^\s*(?:what about|how about|what if|and if|in that case|then what|"
    r"what next|now what|how do i|how can i|can i|is it|does it|will it|"
    r"what documents|which documents|how much|how long|why|who can|"
    r"where do i|do i need|should i|explain (?:it|this|that)|"
    r"tell me more|more details|continue|go on|also|"
    r"और क्या|फिर क्या|उसके बाद|इसके बाद|अब क्या|और बताइए|"
    r"இன்னும்|அதன் பிறகு|அடுத்து|"
    r"ఇంకా|తరువాత|తదుపరి|"
    r"ಇನ್ನಷ್ಟು|ನಂತರ|ಮುಂದೆ|"
    r"കൂടുതൽ|അതിനുശേഷം|അടുത്തത്|"
    r"अजून|नंतर|पुढे|"
    r"আরও|তারপর|পরবর্তী|"
    r"વધુ|પછી|આગળ|"
    r"ਹੋਰ|ਫਿਰ|ਅੱਗੇ|"
    r"مزید|اس کے بعد|آگے)\b",
    re.IGNORECASE,
)

# A short message that still names a concrete legal subject is a new question,
# not a follow-up ("Zero FIR?", "helmet fine?").
_TOPIC_WORDS = re.compile(
    r"\b(?:fir|police|arrest|bail|traffic|challan|helmet|vehicle|licence|license|"
    r"consumer|refund|defective|warranty|rti|right to information|divorce|marriage|"
    r"maintenance|adoption|inheritance|rent|tenant|landlord|property|salary|wages|"
    r"employer|termination|gratuity|company|partnership|cheque|cyber|fraud|hacking|"
    r"school|education|passport|aadhaar|electricity|ration|vendor|pocso|child|"
    r"senior|pension|insurance|contract|registration|stamp duty|"
    r"एफआईआर|पुलिस|गिरफ्तार|हेलमेट|चालान|उपभोक्ता|रिफंड|आरटीआई|तलाक|विवाह|"
    r"भरण|किराया|संपत्ति|वेतन|नौकरी|कंपनी|धोखा|साइबर|स्कूल|पासपोर्ट|आधार|बिजली|"
    r"राशन|बच्चा|पॉक्सो|वरिष्ठ|पेंशन|बीमा|अनुबंध|रजिस्ट्री)\b",
    re.IGNORECASE,
)

_FOLLOW_UP_MAX_WORDS = 14

# Language-aware fallback chips. Category-specific banks exist for English and
# Hindi; other supported languages get these three useful generic questions.
_GENERIC_FOLLOW_UPS: Dict[str, List[str]] = {
    "en": [
        "Can you explain this in simpler words?",
        "What documents should I keep?",
        "What should I do next?",
    ],
    "hi": [
        "इसे और सरल शब्दों में समझाइए।",
        "मुझे कौन से दस्तावेज़ रखने चाहिए?",
        "अब मुझे क्या करना चाहिए?",
    ],
    "ta": [
        "இதை இன்னும் எளிய வார்த்தைகளில் விளக்குங்கள்.",
        "நான் எந்த ஆவணங்களை வைத்திருக்க வேண்டும்?",
        "அடுத்து நான் என்ன செய்ய வேண்டும்?",
    ],
    "te": [
        "దీన్ని మరింత సరళమైన మాటల్లో వివరించండి.",
        "నేను ఏ పత్రాలను ఉంచుకోవాలి?",
        "తర్వాత నేను ఏమి చేయాలి?",
    ],
    "kn": [
        "ಇದನ್ನು ಇನ್ನಷ್ಟು ಸರಳ ಮಾತುಗಳಲ್ಲಿ ವಿವರಿಸಿ.",
        "ನಾನು ಯಾವ ದಾಖಲೆಗಳನ್ನು ಇಟ್ಟುಕೊಳ್ಳಬೇಕು?",
        "ಮುಂದೆ ನಾನು ಏನು ಮಾಡಬೇಕು?",
    ],
    "ml": [
        "ഇത് കൂടുതൽ ലളിതമായ വാക്കുകളിൽ വിശദീകരിക്കൂ.",
        "ഞാൻ ഏത് രേഖകൾ സൂക്ഷിക്കണം?",
        "അടുത്തതായി ഞാൻ എന്ത് ചെയ്യണം?",
    ],
    "mr": [
        "हे अधिक सोप्या शब्दांत समजावून सांगा.",
        "माझ्याकडे कोणती कागदपत्रे ठेवायची?",
        "पुढे मी काय करावे?",
    ],
    "bn": [
        "এটি আরও সহজ ভাষায় বুঝিয়ে দিন।",
        "আমাকে কোন নথিগুলো রাখতে হবে?",
        "এখন আমার কী করা উচিত?",
    ],
    "gu": [
        "આને વધુ સરળ શબ્દોમાં સમજાવો.",
        "મને કયા દસ્તાવેજો રાખવા જોઈએ?",
        "હવે મારે શું કરવું જોઈએ?",
    ],
    "pa": [
        "ਇਸ ਨੂੰ ਹੋਰ ਸਧਾਰਨ ਸ਼ਬਦਾਂ ਵਿੱਚ ਸਮਝਾਓ।",
        "ਮੈਨੂੰ ਕਿਹੜੇ ਦਸਤਾਵੇਜ਼ ਰੱਖਣੇ ਚਾਹੀਦੇ ਹਨ?",
        "ਹੁਣ ਮੈਨੂੰ ਕੀ ਕਰਨਾ ਚਾਹੀਦਾ ਹੈ?",
    ],
    "ur": [
        "اسے مزید آسان الفاظ میں سمجھائیں۔",
        "مجھے کون سی دستاویزات رکھنی چاہئیں؟",
        "اب مجھے کیا کرنا چاہیے؟",
    ],
}

_CATEGORY_FOLLOW_UPS: Dict[str, Dict[str, List[str]]] = {
    "en": {
        "police": [
            "What if the police refuse to register my complaint?",
            "What documents should I keep after an arrest?",
            "How can I get free legal aid for this?",
        ],
        "fir": [
            "Can I file a Zero FIR outside my district?",
            "What should I do if the police refuse to register it?",
            "How do I get a free copy of the FIR?",
        ],
        "traffic": [
            "Can I contest this challan online?",
            "What documents should I show to the traffic police?",
            "What if the challan amount is wrong?",
        ],
        "consumer": [
            "How do I file this complaint on e-Daakhil?",
            "What compensation can I claim?",
            "How long do I have to file the complaint?",
        ],
        "rti": [
            "What if the PIO does not reply in 30 days?",
            "How do I file the first appeal?",
            "What details must the RTI application contain?",
        ],
        "family": [
            "What documents should I collect for this case?",
            "Which court should I approach?",
            "Can I claim interim maintenance?",
        ],
        "labour": [
            "Where do I file the wage or termination claim?",
            "What evidence should I preserve?",
            "How is gratuity or maternity benefit calculated?",
        ],
        "property": [
            "What notice should I send to the other side?",
            "Which court handles this property dispute?",
            "What documents prove my ownership or tenancy?",
        ],
        "business": [
            "What notice should I send before filing?",
            "Can this dispute go to arbitration?",
            "What is the limitation period for this claim?",
        ],
        "cyber": [
            "How do I report this on cybercrime.gov.in?",
            "What evidence should I preserve?",
            "Can the bank freeze the fraudulent transaction?",
        ],
        "education": [
            "Which authority should I complain to?",
            "What documents show the admission denial?",
            "What does the RTE Act require the school to do?",
        ],
        "identity": [
            "What if the application is rejected?",
            "Where can I file an appeal or grievance?",
            "Which documents are required?",
        ],
        "utility": [
            "How do I complain to the electricity company?",
            "Can the supply be disconnected without notice?",
            "Where is the consumer grievance forum?",
        ],
        "child": [
            "How do I report this safely?",
            "What protection does the child get?",
            "Who can apply on the child's behalf?",
        ],
        "senior": [
            "How do I apply to the Maintenance Tribunal?",
            "What documents prove neglect or income?",
            "How is the maintenance order enforced?",
        ],
        "food": [
            "Who do I complain to if ration is denied?",
            "What documents prove eligibility?",
            "Can I escalate to the State Food Commission?",
        ],
        "livelihood": [
            "How do I apply for a vending certificate?",
            "What can I do against arbitrary eviction?",
            "What is the relocation process?",
        ],
        "default": [
            "Can you explain this in simpler words?",
            "Which authority should I approach?",
            "How can I get free legal aid?",
        ],
    },
    "hi": {
        "police": [
            "अगर पुलिस मेरी शिकायत दर्ज न करे तो क्या करें?",
            "गिरफ्तारी के बाद कौन से दस्तावेज़ रखें?",
            "इस मामले में मुफ्त कानूनी सहायता कैसे मिलेगी?",
        ],
        "fir": [
            "क्या मैं अपने जिले से बाहर जीरो एफआईआर दर्ज करा सकता हूं?",
            "पुलिस मना करे तो क्या करें?",
            "एफआईआर की मुफ्त प्रति कैसे मिलेगी?",
        ],
        "traffic": [
            "क्या मैं यह चालान ऑनलाइन चुनौती दे सकता हूं?",
            "ट्रैफिक पुलिस को कौन से दस्तावेज़ दिखाने हैं?",
            "चालान की राशि गलत हो तो क्या करें?",
        ],
        "consumer": [
            "ई-दाखिल पर शिकायत कैसे दर्ज करें?",
            "मैं कितना मुआवजा मांग सकता हूं?",
            "शिकायत दर्ज करने की समय सीमा क्या है?",
        ],
        "rti": [
            "पीआईओ 30 दिन में जवाब न दे तो क्या करें?",
            "पहली अपील कैसे दर्ज करें?",
            "आरटीआई आवेदन में क्या जानकारी देनी होती है?",
        ],
        "family": [
            "इस मामले के लिए कौन से दस्तावेज़ इकट्ठा करें?",
            "मुझे किस अदालत में जाना चाहिए?",
            "क्या मैं अंतरिम भरण-पोषण मांग सकता हूं?",
        ],
        "labour": [
            "वेतन या नौकरी की शिकायत कहां दर्ज करें?",
            "कौन से सबूत सुरक्षित रखें?",
            "ग्रेच्युटी या मातृत्व लाभ की गणना कैसे होती है?",
        ],
        "property": [
            "दूसरे पक्ष को कौन सा नोटिस भेजना चाहिए?",
            "यह संपत्ति विवाद किस अदालत में जाएगा?",
            "मालिकाना या किरायेदारी के दस्तावेज़ क्या हैं?",
        ],
        "business": [
            "फाइल करने से पहले कौन सा नोटिस भेजें?",
            "क्या यह विवाद मध्यस्थता में जा सकता है?",
            "इस दावे की समय सीमा क्या है?",
        ],
        "cyber": [
            "साइबर क्राइम डॉट जीओवी डॉट इन पर शिकायत कैसे करें?",
            "कौन से सबूत सुरक्षित रखें?",
            "क्या बैंक धोखाधड़ी वाला लेनदेन रोक सकता है?",
        ],
        "education": [
            "मुझे किस अधिकारी से शिकायत करनी चाहिए?",
            "प्रवेश से मना होने के क्या सबूत हैं?",
            "आरटीई कानून स्कूल से क्या करवाता है?",
        ],
        "identity": [
            "आवेदन अस्वीकार हो तो क्या करें?",
            "अपील या शिकायत कहां दर्ज करें?",
            "कौन से दस्तावेज़ आवश्यक हैं?",
        ],
        "utility": [
            "बिजली कंपनी से शिकायत कैसे करें?",
            "क्या बिना नोटिस बिजली काटी जा सकती है?",
            "उपभोक्ता शिकायत मंच कहां है?",
        ],
        "child": [
            "इसकी सुरक्षित रिपोर्टिंग कैसे करें?",
            "बच्चे को क्या सुरक्षा मिलती है?",
            "बच्चे की ओर से कौन आवेदन कर सकता है?",
        ],
        "senior": [
            "रखरखाव न्यायाधिकरण में आवेदन कैसे करें?",
            "उपेक्षा या आय के क्या सबूत चाहिए?",
            "भरण-पोषण आदेश कैसे लागू होता है?",
        ],
        "food": [
            "राशन न मिले तो किससे शिकायत करें?",
            "पात्रता के लिए कौन से दस्तावेज़ चाहिए?",
            "क्या राज्य खाद्य आयोग में अपील हो सकती है?",
        ],
        "livelihood": [
            "वेंडिंग सर्टिफिकेट के लिए कैसे आवेदन करें?",
            "मनमानी बेदखली के खिलाफ क्या करें?",
            "पुनर्वास की प्रक्रिया क्या है?",
        ],
        "default": [
            "इसे और सरल शब्दों में समझाइए।",
            "मुझे किस अधिकारी के पास जाना चाहिए?",
            "मुफ्त कानूनी सहायता कैसे मिलेगी?",
        ],
    },
}


def _clean_id(value: Optional[str]) -> str:
    raw = (value or "").strip()
    raw = re.sub(r"[^A-Za-z0-9_\-]", "", raw)
    return raw[:120]


def create_conversation(language: str = "en", title: Optional[str] = None) -> Dict[str, Any]:
    """Create an empty conversation and return its row."""
    conversation_id = f"conv_{uuid.uuid4().hex}"
    clean_title = (title or "").strip()[:MAX_TITLE_CHARS] or None
    with get_db() as conn:
        conn.execute(
            "INSERT INTO conversations (id, language, title) VALUES (?, ?, ?)",
            (conversation_id, (language or "en").lower(), clean_title),
        )
    return get_conversation_row(conversation_id)  # type: ignore[return-value]


def get_conversation_row(conversation_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, language, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
    return dict(row) if row else None


def ensure_conversation(conversation_id: Optional[str], language: str = "en") -> Dict[str, Any]:
    """Return an existing conversation, or create one with the supplied id."""
    cleaned = _clean_id(conversation_id)
    if cleaned:
        existing = get_conversation_row(cleaned)
        if existing:
            return existing
        # A client may remember an id that predates a database reset. Accept it
        # rather than losing the thread.
        with get_db() as conn:
            conn.execute(
                "INSERT INTO conversations (id, language) VALUES (?, ?)",
                (cleaned, (language or "en").lower()),
            )
        return get_conversation_row(cleaned)  # type: ignore[return-value]
    return create_conversation(language)


def get_history(conversation_id: str, limit: int = HISTORY_LIMIT) -> List[Dict[str, Any]]:
    """Return the most recent turns in chronological order."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, role, content, citations, language, category, created_at "
            "FROM conversation_messages WHERE conversation_id = ? "
            "ORDER BY id DESC LIMIT ?",
            (conversation_id, max(1, limit)),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def add_message(
    conversation_id: str,
    role: str,
    content: str,
    citations: Optional[List[Dict[str, Any]]] = None,
    language: str = "en",
    category: Optional[str] = None,
    title: Optional[str] = None,
) -> None:
    serialized = json.dumps((citations or [])[:MAX_STORED_CITATIONS], ensure_ascii=False)
    with get_db() as conn:
        conn.execute(
            "INSERT INTO conversation_messages "
            "(conversation_id, role, content, citations, language, category) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (conversation_id, role, content, serialized, (language or "en").lower(), category),
        )
        if title:
            conn.execute(
                "UPDATE conversations SET title = COALESCE(NULLIF(title, ''), ?), "
                "language = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (title[:MAX_TITLE_CHARS], (language or "en").lower(), conversation_id),
            )
        else:
            conn.execute(
                "UPDATE conversations SET language = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                ((language or "en").lower(), conversation_id),
            )


def get_conversation_detail(conversation_id: str, limit: int = 200) -> Optional[Dict[str, Any]]:
    row = get_conversation_row(conversation_id)
    if not row:
        return None
    with get_db() as conn:
        messages = conn.execute(
            "SELECT id, role, content, citations, language, category, created_at "
            "FROM conversation_messages WHERE conversation_id = ? "
            "ORDER BY id ASC LIMIT ?",
            (conversation_id, max(1, limit)),
        ).fetchall()

    parsed: List[Dict[str, Any]] = []
    for message in messages:
        item = dict(message)
        try:
            item["citations"] = json.loads(item.get("citations") or "[]")
        except (TypeError, ValueError):
            item["citations"] = []
        parsed.append(item)

    row["messages"] = parsed
    return row


def delete_conversation(conversation_id: str) -> bool:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    return cursor.rowcount > 0


def _looks_like_follow_up(message: str) -> bool:
    text = re.sub(r"\s+", " ", (message or "").strip())
    if not text:
        return False
    if _FOLLOW_UP_OPENER_RE.search(text):
        return True
    words = text.split()
    if _TOPIC_WORDS.search(text):
        return False
    if len(words) <= 5:
        return True
    if len(words) <= _FOLLOW_UP_MAX_WORDS and _REFERENCE_RE.search(text):
        return True
    # Short Indic text with no recognizable case subject is almost always a
    # continuation ("और अगर वह मना करे?").
    if len(text) <= 32 and detect_category(text) == "default":
        return True
    return False


_EN_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "what", "when", "where",
    "which", "who", "whom", "whose", "why", "how", "does", "did", "done",
    "can", "could", "will", "would", "should", "shall", "may", "might",
    "must", "not", "but", "from", "into", "onto", "about", "under", "over",
    "after", "before", "have", "has", "had", "are", "was", "were", "been",
    "being", "you", "your", "yours", "they", "them", "their", "there",
    "then", "than", "its", "it's", "his", "her", "him", "she", "he", "we",
    "our", "us", "me", "my", "mine", "if", "or", "of", "in", "on", "to",
    "at", "by", "as", "is", "be", "do", "a", "an", "any", "all", "also",
    "different", "please", "tell", "know", "get", "got", "more", "some",
}


def _content_tokens(text: str) -> set[str]:
    tokens = set()
    for token in re.findall(r"[^\W_]+", (text or "").lower()):
        if len(token) <= 2 or token.isdigit() or token in _EN_STOPWORDS:
            continue
        tokens.add(token)
    return tokens


def resolve_turn(
    message: str,
    history: List[Dict[str, Any]],
    context_query: Optional[str] = None,
) -> Dict[str, Any]:
    """Work out whether this turn continues an earlier topic.

    Returns the merged retrieval query, a human-readable topic label, and the
    history that generation may use. An explicit ``context_query`` (the
    "Continue this topic" button) always wins, so a citizen can resume an older
    answer even after discussing other things.
    """
    prior_users = [
        str(item.get("content") or "").strip()
        for item in history
        if item.get("role") == "user" and str(item.get("content") or "").strip()
    ]

    anchor = (context_query or "").strip()
    if anchor:
        is_follow_up = True
    elif not prior_users:
        # The first message of a conversation can never be a follow-up, even
        # when it starts with "How do I..." or "Can I...".
        is_follow_up = False
    else:
        is_follow_up = _looks_like_follow_up(message)
        if not is_follow_up:
            # A short message with no new subject that repeats a content word
            # from the earlier question continues that question ("Is the fine
            # different for a pillion rider?" after a helmet query).
            if (
                not _TOPIC_WORDS.search(message)
                and len(message.split()) <= _FOLLOW_UP_MAX_WORDS
                and _content_tokens(message) & _content_tokens(prior_users[-1])
            ):
                is_follow_up = True
        if is_follow_up:
            anchor = prior_users[-1]
            # Include the earlier question in a follow-up chain, but stop at
            # the first substantive question so unrelated old topics do not
            # leak into retrieval.
            chain: List[str] = [anchor]
            for older in reversed(prior_users[:-1]):
                if len(chain) >= 2:
                    break
                if _looks_like_follow_up(older):
                    chain.append(older)
                else:
                    chain.append(older)
                    break
            anchor = " ".join(reversed(chain)).strip()

    if is_follow_up and anchor and anchor.lower() not in message.lower():
        resolved_query = f"{anchor} {message}".strip()
    else:
        resolved_query = message.strip()

    topic = anchor or message.strip()
    topic = re.sub(r"\s+", " ", topic)[:MAX_TITLE_CHARS]

    # When the citizen explicitly resumes an older answer, do not feed the
    # server's newer turns into the model: they describe a different branch.
    generation_history = [] if context_query else history[-6:]

    return {
        "is_follow_up": is_follow_up,
        "anchor": anchor or None,
        "resolved_query": resolved_query,
        "topic": topic,
        "history": generation_history,
    }


def _format_history(history: List[Dict[str, Any]]) -> str:
    lines: List[str] = []
    for item in history[-6:]:
        role = "Citizen" if item.get("role") == "user" else "NyayaSathi"
        content = re.sub(r"\s+", " ", str(item.get("content") or "")).strip()
        if content:
            lines.append(f"{role}: {content[:360]}")
    return "\n".join(lines)


def build_history_text(history: List[Dict[str, Any]]) -> str:
    return _format_history(history)


def build_follow_up_suggestions(
    category: str,
    language: str,
    has_sources: bool = True,
    is_follow_up: bool = False,
) -> List[str]:
    """Return three useful next questions in the citizen's language."""
    lang = (language or "en").lower()
    if not has_sources:
        return list(_GENERIC_FOLLOW_UPS.get(lang, _GENERIC_FOLLOW_UPS["en"]))

    bank = _CATEGORY_FOLLOW_UPS.get(lang, {})
    suggestions = bank.get(category) or bank.get("default") or []
    if not suggestions:
        suggestions = _GENERIC_FOLLOW_UPS.get(lang, _GENERIC_FOLLOW_UPS["en"])

    # A follow-up answer is already deep in the topic; offer the "explain
    # simply" and "next step" questions instead of repeating the same three.
    if is_follow_up:
        generic = _GENERIC_FOLLOW_UPS.get(lang, _GENERIC_FOLLOW_UPS["en"])
        merged = [generic[0], suggestions[0] if suggestions else generic[2], generic[2]]
    else:
        merged = list(suggestions)

    unique: List[str] = []
    for item in merged:
        if item and item not in unique:
            unique.append(item)
        if len(unique) == 3:
            break
    return unique


def conversation_title_from_query(query: str) -> str:
    return re.sub(r"\s+", " ", (query or "").strip())[:MAX_TITLE_CHARS]
