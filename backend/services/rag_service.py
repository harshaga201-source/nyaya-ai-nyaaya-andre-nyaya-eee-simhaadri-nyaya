import json
import logging
import math
import re
import threading
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from backend.config import settings
from backend.models.database import get_db
from backend.models.schemas import Citation
from backend.services.gemini_service import EMBEDDING_DIM, gemini_service
from backend.services.localization import detect_category, get_templates
from backend.services.translate import is_indic, translate_to_english

logger = logging.getLogger(__name__)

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
7. Mandatory Disclaimer:
   ALWAYS conclude your response with the exact sentence:
   "Legal information, not legal advice."
"""


def detect_language_simple(text: str) -> str:
    """Lightweight script detector for Indian languages."""
    for char in text:
        cp = ord(char)
        if 0x0900 <= cp <= 0x097F:
            return "hi"  # Devanagari (Hindi / Marathi)
        elif 0x0B80 <= cp <= 0x0BFF:
            return "ta"  # Tamil
        elif 0x0C00 <= cp <= 0x0C7F:
            return "te"  # Telugu
        elif 0x0C80 <= cp <= 0x0CFF:
            return "kn"  # Kannada
        elif 0x0D00 <= cp <= 0x0D7F:
            return "ml"  # Malayalam
        elif 0x0980 <= cp <= 0x09FF:
            return "bn"  # Bengali
        elif 0x0A80 <= cp <= 0x0AFF:
            return "gu"  # Gujarati
        elif 0x0A00 <= cp <= 0x0A7F:
            return "pa"  # Gurmukhi (Punjabi)
        elif 0x0600 <= cp <= 0x06FF:
            return "ur"  # Urdu
    return "en"


# Query-side vocabulary expansion. The corpus is full statutory text, so these
# add the words that Acts actually use ("lessor", "workman", "decree") without
# inventing section numbers.
LEGAL_EXPANSIONS: List[Tuple[str, List[str]]] = [
    (r"\b(?:stopped by police|police stop|police checking|police check|police interrogation|stop vehicle|stopped by traffic|traffic police)\b",
     ["police", "officer", "stop", "arrest", "grounds", "bail", "notice", "appearance", "memo", "search", "seizure"]),
    (r"\b(?:zero fir|file fir|register fir|fir)\b", ["fir", "information", "cognizable", "police", "station", "register", "complaint"]),
    (r"\b(?:arrest(?:ed)? without warrant|warrantless arrest|can police arrest|arrested by police|arrest)\b",
     ["arrest", "warrant", "cognizable", "notice", "appearance", "memo", "grounds", "custody", "bail"]),
    (r"\b(?:bail|bailable|anticipatory bail)\b", ["bail", "bailable", "bond", "surety", "release", "custody"]),
    (r"\b(?:assault|beaten up|hurt|grievous|marpeet|maar)\b", ["assault", "hurt", "grievous", "force", "intention", "voluntarily"]),
    (r"\b(?:domestic violence|wife cruelty|husband cruelty|498a|cruelty)\b",
     ["domestic", "violence", "cruelty", "aggrieved", "protection", "residence", "respondent", "husband", "wife"]),
    (r"\b(?:sexual harassment|posh act|internal complaints committee)\b",
     ["sexual", "harassment", "workplace", "woman", "complaint", "committee", "inquiry", "employer", "duties"]),
    (r"\b(?:arbitration|arbitral award|arbitrator)\b",
     ["arbitration", "arbitral", "award", "agreement", "arbitrator", "tribunal", "court"]),
    (r"\b(?:child sexual abuse|sexual assault of a child|sexual harassment of a child)\b",
     ["child", "sexual", "assault", "harassment", "penetrative", "pocso", "report"]),
    (r"\b(?:dowry|stridhan)\b", ["dowry", "demand", "marriage", "harassment", "cruelty"]),
    (r"\b(?:divorce|dissolution of marriage|mutual consent)\b",
     ["divorce", "dissolution", "marriage", "decree", "mutual", "consent", "cruelty", "desertion"]),
    (r"\b(?:maintenance|alimony)\b", ["maintenance", "wife", "children", "parents", "monthly", "allowance", "unable", "support"]),
    (r"\b(?:adoption|adopt(?:ed)?)\b", ["adoption", "adopted", "guardian", "child", "consent", "giving", "taking"]),
    (r"\b(?:inheritance|succession|heir|ancestral property)\b",
     ["succession", "intestate", "heir", "property", "share", "daughter", "son", "deceased"]),
    (r"\b(?:rent|rented house|tenant|landlord|eviction|lease)\b",
     ["lease", "lessor", "lessee", "rent", "tenant", "landlord", "eviction", "notice", "forfeiture", "possession"]),
    (r"\b(?:property sale|sale deed|registry|immovable property|mortgage|possession|partition)\b",
     ["sale", "transfer", "immovable", "property", "registration", "deed", "possession", "mortgage", "partition"]),
    (r"\b(?:salary|wages|unpaid salary|employer|employee|worker)\b",
     ["wages", "salary", "employer", "employee", "worker", "payment", "deduction", "minimum", "remuneration"]),
    (r"\b(?:termination|retrench\w*|dismissal|fired from job|layoff|lay-off|notice period)\b",
     ["termination", "retrenchment", "dismissal", "discharge", "notice", "compensation", "worker", "employer"]),
    (r"\b(?:gratuity|provident fund|pf|pension|esi)\b",
     ["gratuity", "provident", "pension", "fund", "employee", "contribution", "benefit"]),
    (r"\b(?:maternity leave|maternity benefit)\b", ["maternity", "benefit", "woman", "delivery", "employment"]),
    (r"\b(?:consumer|refund|defective|warranty|unfair trade)\b",
     ["consumer", "goods", "service", "defective", "defect", "deficiency", "unfair", "trade", "refund", "complaint"]),
    (r"\b(?:cheque\b.*\b(?:bounce|bounced|dishonou?r|return)|(?:bounce|bounced|dishonou?r)\b.*\bcheque)\b",
     ["cheque", "dishonour", "insufficiency", "funds", "account", "drawer", "notice", "payment"]),
    (r"\b(?:rti|right to information|pio|cpio)\b",
     ["information", "public", "authority", "application", "appeal", "penalty", "officer"]),
    (r"\b(?:online fraud|cyber|hacking|hacked|otp fraud|phishing|fake profile|identity theft)\b",
     ["computer", "internet", "fraud", "cheating", "identity", "password", "data", "unauthorised", "electronic"]),
    (r"\b(?:data protection|privacy|personal data)\b",
     ["data", "personal", "protection", "consent", "fiduciary", "privacy", "processing"]),
    (r"\b(?:school admission|rte|free education|school fees|dropout)\b",
     ["school", "child", "admission", "education", "teacher", "fee", "compulsory", "elementary"]),
    (r"\b(?:passport|travel document)\b", ["passport", "travel", "document", "application", "issuing", "authority"]),
    (r"\b(?:aadhaar|aadhar|biometric|identity card)\b", ["aadhaar", "identity", "biometric", "authentication", "enrolment"]),
    (r"\b(?:citizenship|naturalisation|nrc)\b", ["citizenship", "citizen", "naturalisation", "registration", "renunciation"]),
    (r"\b(?:electricity|power cut|discom|electricity bill|meter|disconnection)\b",
     ["electricity", "licensee", "consumer", "meter", "tariff", "theft", "disconnection", "supply"]),
    (r"\b(?:child sexual abuse|pocso|sexual assault on child)\b",
     ["child", "sexual", "assault", "penetration", "harassment", "pocso"]),
    (r"\b(?:juvenile|minor offender|child in conflict with law)\b",
     ["juvenile", "child", "board", "custody", "offence", "rehabilitation", "observation"]),
    (r"\b(?:street vendor|hawker|vending)\b", ["vendor", "vending", "street", "hawker", "certificate", "eviction"]),
    (r"\b(?:ration card|food security|ration shop|pds)\b", ["food", "ration", "security", "entitled", "household", "distribution"]),
    (r"\b(?:senior citizen|elderly parents|old age|maintenance of parents)\b",
     ["senior", "parent", "maintenance", "elderly", "tribunal", "children"]),
]

# High-frequency English function words and legal-meta terms carry no topical
# signal: "the Motor Vehicles Act" matches every statute title ("act"), and
# "Section 12" matches every chunk. Removing them stops generic overlap from
# dragging unrelated sections into the results.
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "nor", "of", "to", "in", "on", "for",
    "with", "by", "at", "from", "into", "over", "under", "between", "through",
    "during", "before", "after", "about", "above", "below", "up", "down", "out",
    "off", "again", "once", "here", "there", "when", "where", "why", "how",
    "what", "which", "who", "whom", "whose", "this", "that", "these", "those",
    "i", "me", "my", "we", "us", "our", "you", "your", "he", "she", "it", "its",
    "they", "them", "their", "his", "her", "him", "am", "is", "are", "was",
    "were", "be", "been", "being", "do", "does", "did", "done", "doing",
    "can", "could", "shall", "should", "will", "would", "may", "might", "must",
    "have", "has", "had", "having", "not", "no", "if", "then", "than", "so",
    "as", "more", "most", "some", "such", "only", "own", "same", "any", "each",
    "all", "every", "both", "few", "other", "also",
    # legal-meta words that match every statute without adding topic
    "act", "acts", "law", "laws", "legal", "section", "sections", "right",
    "rights", "offence", "offences", "offense", "offenses", "civil", "criminal",
    "india", "indian", "statute", "provision", "provisions", "chapter", "rule",
    "rules", "regulation", "regulations",
    # conversational filler
    "please", "tell", "told", "explain", "describe", "want", "wanted", "wants",
    "need", "know", "help", "question", "asking", "asked", "give", "get",
    "got", "make", "made", "much", "many", "good", "best", "guide", "answer",
    "detail", "details", "information", "file", "files", "filed", "filing",
    "apply", "applied", "application", "applications", "complaint", "complaints",
    "case", "cases", "matter", "court", "courts", "legal proceedings",
    "time", "times", "first", "second", "fresh", "new", "date", "dates",
    "happen", "happens", "happened", "available", "facing", "regarding",
    "related", "concerning", "situation", "scenario", "exactly", "actually",
    # generic verbs/adjectives in questions that carry no topical signal and
    # would otherwise become the sole rare token in an IDF gate.
    "covered", "cover", "covers", "covering", "considered", "consider",
    "define", "defines", "defined", "definition", "definitions",
    "mandatory", "constitute", "constitutes", "constituting", "described",
    "describe", "means", "meaning", "provide", "provides", "provided",
    "require", "requires", "required", "requirement", "requirements",
    "allowed", "allow", "permitted", "permit", "possible", "legally",
    # penalties/sentences match every criminal section without telling us which
    "punishment", "penalty", "penalties", "fine", "fines", "imprisonment",
    "sentence", "sentences", "conviction", "sentenced", "years", "months",
    "person", "persons", "thing", "things", "under", "within", "against",
}

YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
WORD_RE = re.compile(r"[a-z0-9]+")
HOURS_24_RE = re.compile(r"\b(?:twenty[- ]four|24)[\s-]*(?:hours?|hrs?)\b", re.IGNORECASE)


def _normalize_for_tokens(text: str) -> str:
    normalized = (
        text.lower()
        .replace("seatbelt", "seat belt safety belt")
        .replace("challans", "challan")
        .replace("e-challan", "challan")
    )
    normalized = HOURS_24_RE.sub("24 hours", normalized)
    # Drop bare years (1988, 2019, 2023): they match every amended act title.
    return YEAR_RE.sub(" ", normalized)


def tokenize(text: str) -> Set[str]:
    # Normalize common compound terms and expand legal semantics
    normalized = _normalize_for_tokens(text)
    words = WORD_RE.findall(normalized)
    tokens = {w for w in words if len(w) > 2 and w not in STOPWORDS}
    for pattern, extra in LEGAL_EXPANSIONS:
        if re.search(pattern, normalized):
            tokens.update(extra)
    if "24 hours" in normalized:
        tokens.update({"arrested", "magistrate", "produced", "detention", "police"})
    return tokens


# Intent families. The engine must not hand a citizen criminal statutes for a
# consumer complaint, or MVA rules for an RTI question, just because the words
# "phone"/"case"/"section" appear somewhere.
INTENT_PATTERNS = {
    "traffic": re.compile(
        r"\b(?:helmet|seatbelt|seat belt|traffic|challan|challans|speed|overspeed|"
        r"license|licence|driving|driver|vehicle|bike|scooter|motorcycle|car|motor|"
        r"puc|pollution|e-?challan|accident|crash|hit and run|parking|drunk|drunken|"
        r"alcohol|red light|signal|over speed|insurance policy|highway|red light jumping|road)\b"
    ),
    "consumer": re.compile(
        r"\b(?:consumer|refund|defective|warranty|guarantee|unfair trade|seller|"
        r"e-?daakhil|invoice|bought|purchased|purchase|purchases|deliver|delivery|"
        r"shop|store|e-?commerce)\b"
    ),
    "rti": re.compile(r"\b(?:rti|right to information|cpio|first appeal|pio)\b"),
    "criminal": re.compile(
        r"\b(?:police|arrest|bail|fir|cognizable|warrant|custody|lockup|lock-up|"
        r"interrogation|theft|stolen|cheating|fraud|conspiracy|assault|attack|murder|"
        r"hurt|grievous|domestic violence|498a|dowry|kidnapping|rape|pocso|trespass|"
        r"criminal intimidation|criminal breach of trust|cheque bounce|forgery)\b"
    ),
    "lsa": re.compile(r"\b(?:legal aid|nalsa|tele-?law|14454)\b"),
    "family": re.compile(
        r"\b(?:divorce|marriage|maintenance|alimony|adoption|adopt|custody|guardian|"
        r"inheritance|succession|will|probate|dowry|domestic violence|matrimonial|"
        r"stridhan|wife|husband|child marriage|muslim women|christian marriage|"
        r"special marriage|hindu marriage|deceased|heir|ancestral|coparcenary|"
        r"daughter|legal heir|sexual harassment|posh|internal complaints committee)\b"
    ),
    "labour": re.compile(
        r"\b(?:salary|wages|wage|employer|employee|worker|termination|retrench\w*|"
        r"dismissal|gratuity|provident fund|pf|esi|maternity|bonus|overtime|working hours|"
        r"labour|labor|layoff|lay-off|resignation|notice period|gig worker|contract labour|"
        r"minimum wage|trade union)\b"
    ),
    "property": re.compile(
        r"\b(?:rent|rented|tenant|landlord|lessor|lessee|lease|eviction|property|"
        r"sale deed|registry|registration|stamp duty|possession|partition|mortgage|"
        r"easement|boundary|encroachment|flat|apartment|builder|land|security deposit|"
        r"deposit)\b"
    ),
    "business": re.compile(
        r"\b(?:company|director|shareholder|partnership|llp|contract|agreement|"
        r"cheque|negotiable|arbitration|business|firm|startup|msme|insolvency|"
        r"promissory note|bill of exchange)\b"
    ),
    "cyber": re.compile(
        r"\b(?:online fraud|cyber|hacking|hacked|identity theft|otp fraud|phishing|"
        r"social media|data protection|privacy|obscene|morph|fake profile|internet|"
        r"computer|digital|aadhaar|password|personal data|data breach|data fiduciary|"
        r"misuse)\b"
    ),
    "education": re.compile(
        r"\b(?:school|admission|rte|education|student|teacher|tuition|fee|detention|"
        r"dropout|college)\b"
    ),
    "identity": re.compile(
        r"\b(?:passport|aadhaar|aadhar|citizenship|identity|birth certificate|pan card)\b"
    ),
    "utility": re.compile(
        r"\b(?:electricity|power cut|discom|meter|electricity bill|disconnection|electric)\b"
    ),
    "child": re.compile(
        r"\b(?:child|minor|pocso|juvenile|child labour|child marriage|street child|"
        r"child sexual|sexual assault of a child|sexual harassment of a child)\b"
    ),
    "senior": re.compile(
        r"\b(?:senior citizen|elderly|parents|old age|maintenance of parents)\b"
    ),
    "food": re.compile(r"\b(?:ration|food security|food|pds|hunger)\b"),
    "livelihood": re.compile(r"\b(?:street vendor|hawker|vending|vendor)\b"),
    "scst": re.compile(
        r"\b(?:caste|dalit|atrocity|sc st|scheduled caste|scheduled tribe)\b"
    ),
}

# Chunk categories that can legitimately answer a question from each family.
# Related categories are kept deliberately wide; the lexical/IDF gate below
# removes sections that merely belong to the same broad area.
FAMILY_CATEGORIES: Dict[str, Set[str]] = {
    "traffic": {"traffic", "criminal"},
    "consumer": {"consumer", "business", "criminal"},
    "rti": {"rti", "legal_aid"},
    "criminal": {"criminal", "child", "family", "cyber"},
    "lsa": {"legal_aid", "criminal"},
    "family": {"family", "criminal"},
    "labour": {"labour", "business", "criminal"},
    "property": {"property", "business", "criminal", "family"},
    "business": {"business", "property", "criminal"},
    "cyber": {"cyber", "criminal", "consumer", "identity"},
    "education": {"education", "child", "consumer"},
    "identity": {"identity", "criminal", "cyber"},
    "utility": {"utility", "consumer", "criminal"},
    "child": {"child", "juvenile", "family", "criminal"},
    "senior": {"senior", "family", "criminal", "property"},
    "food": {"food", "consumer", "livelihood"},
    "livelihood": {"livelihood", "consumer", "criminal"},
    "scst": {"criminal"},
}

# Named Acts in a query override category routing ("under the Hindu Marriage
# Act...") and add a small ranking boost.
ACT_ALIASES: Dict[str, str] = {
    "motor vehicles act": "Motor Vehicles Act",
    "mva": "Motor Vehicles Act",
    "consumer protection act": "Consumer Protection Act",
    "cpa": "Consumer Protection Act",
    "right to information act": "Right to Information Act",
    "rti act": "Right to Information Act",
    "bharatiya nyaya sanhita": "Bharatiya Nyaya Sanhita",
    "bns": "Bharatiya Nyaya Sanhita",
    "bharatiya nagarik suraksha sanhita": "Bharatiya Nagarik Suraksha Sanhita",
    "bnss": "Bharatiya Nagarik Suraksha Sanhita",
    "bharatiya sakshya adhiniyam": "Bharatiya Sakshya Adhiniyam",
    "bsa": "Bharatiya Sakshya Adhiniyam",
    "hindu marriage act": "Hindu Marriage Act",
    "special marriage act": "Special Marriage Act",
    "hindu adoptions and maintenance act": "Hindu Adoptions and Maintenance Act",
    "hindu succession act": "Hindu Succession Act",
    "indian succession act": "Indian Succession Act",
    "protection of women from domestic violence act": "Protection of Women from Domestic Violence Act",
    "domestic violence act": "Protection of Women from Domestic Violence Act",
    "dowry prohibition act": "Dowry Prohibition Act",
    "child marriage act": "Prohibition of Child Marriage Act",
    "prohibition of child marriage act": "Prohibition of Child Marriage Act",
    "posh act": "Sexual Harassment of Women at Workplace",
    "sexual harassment of women at workplace": "Sexual Harassment of Women at Workplace",
    "senior citizens act": "Maintenance and Welfare of Parents and Senior Citizens Act",
    "maintenance and welfare of parents": "Maintenance and Welfare of Parents and Senior Citizens Act",
    "juvenile justice act": "Juvenile Justice",
    "food security act": "National Food Security Act",
    "street vendors act": "Street Vendors",
    "code on wages": "Code on Wages",
    "industrial relations code": "Industrial Relations Code",
    "code on social security": "Code on Social Security",
    "occupational safety": "Occupational Safety",
    "transfer of property act": "Transfer of Property Act",
    "registration act": "Registration Act",
    "indian contract act": "Indian Contract Act",
    "negotiable instruments act": "Negotiable Instruments Act",
    "companies act": "Companies Act",
    "arbitration and conciliation act": "Arbitration and Conciliation Act",
    "information technology act": "Information Technology Act",
    "it act": "Information Technology Act",
    "digital personal data protection act": "Digital Personal Data Protection Act",
    "dpdp act": "Digital Personal Data Protection Act",
    "right of children to free and compulsory education act": "Right of Children",
    "rte act": "Right of Children",
    "passports act": "Passports Act",
    "aadhaar act": "Aadhaar",
    "citizenship act": "Citizenship Act",
    "electricity act": "Electricity Act",
    "pocso": "Protection of Children from Sexual Offences Act",
    "juvenile justice": "Juvenile Justice",
    "street vendors": "Street Vendors",
    "national food security act": "National Food Security Act",
    "legal services authorities act": "Legal Services Authorities Act",
    "sale of goods act": "Sale of Goods Act",
    "indian partnership act": "Indian Partnership Act",
    "limited liability partnership act": "Limited Liability Partnership Act",
    "specific relief act": "Specific Relief Act",
    "easements act": "Easements Act",
}

# Topics with no statute in the imported corpus. Refusing is better than
# returning an unrelated Act that happens to share a word.
OUT_OF_SCOPE_PATTERNS = re.compile(
    r"\b(?:trademark|trade mark|copyright|patent|intellectual property|"
    r"income tax|income-tax|itr|gst|goods and services tax|tds|tax return|"
    r"gun licence|gun license|arms licence|arms license|firearm|"
    r"mining lease|mining licence|royalty|"
    r"surrogacy|surrogate|ivf|assisted reproduction|"
    r"insolvency|bankruptcy|"
    r"visa|immigration|green card|extradition|"
    r"court martial|armed forces|military law|"
    r"wildlife|forest|environment protection|pollution control board|"
    r"land acquisition|"
    r"electricity theft|\btheft of electricity)\b"
)

# Curated anchors for common citizen questions. They only need the Act family
# and section number; the imported text supplies the wording. A hit adds a
# ranking boost, never a fabricated citation.
SECTION_HINTS: List[Tuple[re.Pattern, List[Tuple[str, str]]]] = [
    (re.compile(r"\b(?:helmet|protective headgear)\b"),
     [("Motor Vehicles Act", "129"), ("Motor Vehicles Act", "194D")]),
    (re.compile(r"\b(?:seat ?belt|safety belt)\b"),
     [("Motor Vehicles Act", "194B")]),
    (re.compile(r"\b(?:speed|overspeed|speeding)\b"),
     [("Motor Vehicles Act", "112"), ("Motor Vehicles Act", "183")]),
    (re.compile(r"\b(?:drunk|drink and drive|alcohol|breath)\b"),
     [("Motor Vehicles Act", "185")]),
    (re.compile(r"\b(?:without (?:a )?(?:valid )?(?:driving )?licen[cs]e|no licen[cs]e)\b"),
     [("Motor Vehicles Act", "3"), ("Motor Vehicles Act", "181")]),
    (re.compile(r"\b(?:third[- ]party insurance|uninsured|insurance)\b"),
     [("Motor Vehicles Act", "146"), ("Motor Vehicles Act", "196")]),
    (re.compile(r"\b(?:mobile phone|red light|dangerous driving|rash driving)\b"),
     [("Motor Vehicles Act", "184")]),
    (re.compile(r"\b(?:puc|pollution under control)\b"),
     [("Motor Vehicles Act", "190")]),
    (re.compile(r"\b(?:digilocker|mparivahan|digital (?:licence|license|rc))\b"),
     [("Motor Vehicles Act", "130")]),
    (re.compile(r"\b(?:challan|virtual court|lok adalat)\b"),
     [("Motor Vehicles Act", "208")]),
    (re.compile(r"\barrest\w*\b.*\bwithout (?:a )?warrant\b|\bwarrantless arrest\b|\bcan police arrest\b"),
     [("Bharatiya Nagarik Suraksha Sanhita", "35")]),
    (re.compile(r"\b(?:arrest memo|memo of arrest|witness signature)\b"),
     [("Bharatiya Nagarik Suraksha Sanhita", "36")]),
    (re.compile(r"\b(?:advocate of (?:his |her |your )?choice|during interrogation|police interrogation)\b"),
     [("Bharatiya Nagarik Suraksha Sanhita", "38")]),
    (re.compile(r"\b(?:woman|women|female)\b.*\b(?:arrest|sunset|sunrise)\b|\b(?:sunset|sunrise)\b.*\b(?:arrest|woman)\b"),
     [("Bharatiya Nagarik Suraksha Sanhita", "43")]),
    (re.compile(r"\b(?:grounds of arrest|bailability|bail eligibility)\b"),
     [("Bharatiya Nagarik Suraksha Sanhita", "47")]),
    (re.compile(r"\b(?:24[- ]?hours?|twenty[- ]four hours|produced before (?:a )?magistrate|produce (?:an? )?arrested)\b"),
     [("Bharatiya Nagarik Suraksha Sanhita", "57"), ("Bharatiya Nagarik Suraksha Sanhita", "58")]),
    (re.compile(r"\b(?:zero fir|register (?:an )?fir|refuse to register)\b"),
     [("Bharatiya Nagarik Suraksha Sanhita", "173")]),
    (re.compile(r"\bconfession\b.*\bpolice\b|\bpolice\b.*\bconfession\b|\bconfession\b.*\badmissible\b"),
     [("Bharatiya Sakshya Adhiniyam", "23")]),
    (re.compile(r"\b(?:free legal aid|nalsa|tele-?law|14454)\b"),
     [("Legal Services Authorities Act", "12")]),
    # Consumer protection: definitions live in Section 2 (sub-sections 2(7),
    # 2(10), 2(11), 2(47) are part of the same imported chunk).
    (re.compile(r"\b(?:who (?:is|qualifies as) (?:a )?consumer|what is (?:a )?consumer|definition of consumer|considered (?:a )?consumer)\b"),
     [("Consumer Protection Act", "2")]),
    (re.compile(r"\b(?:defective goods|defect in goods|what constitutes defective|definition of defect)\b"),
     [("Consumer Protection Act", "2")]),
    (re.compile(r"\b(?:defective (?:product|phone|mobile|laptop|item)|refund|warranty|guarantee|repair or replace|replacement)\b"),
     [("Consumer Protection Act", "2"), ("Consumer Protection Act", "35"), ("Consumer Protection Act", "39")]),
    (re.compile(r"\b(?:unfair trade practice|deficiency in service|deficiency of service|e-?commerce|e-?commerce seller|online seller)\b"),
     [("Consumer Protection Act", "2")]),
    (re.compile(r"\b(?:district commission|consumer complaint|e-?daakhil)\b"),
     [("Consumer Protection Act", "34"), ("Consumer Protection Act", "35"), ("Consumer Protection Act", "39")]),
    (re.compile(r"\b(?:financial|pecuniary)\s+jurisdiction\b|\bjurisdiction of (?:the )?(?:district|state|national) commission\b"),
     [("Consumer Protection Act", "34"), ("Consumer Protection Act", "47"), ("Consumer Protection Act", "58")]),
    # Assault and hurt under the Bharatiya Nyaya Sanhita.
    (re.compile(r"^(?!.*(?:pocso|child sexual|sexual assault of a child|sexual harassment of a child)).*\b(?:assault|criminal force)\b"),
     [("Bharatiya Nyaya Sanhita", "130"), ("Bharatiya Nyaya Sanhita", "131")]),
    (re.compile(r"\b(?:causing hurt|voluntarily causing hurt|grievous hurt|hurt)\b"),
     [("Bharatiya Nyaya Sanhita", "115"), ("Bharatiya Nyaya Sanhita", "117")]),
    (re.compile(r"\b(?:opposite party|respond(?:ent|ing)?)\b.*\b(?:consumer|complaint|commission)\b|\b(?:consumer|complaint|commission)\b.*\b(?:opposite party|respond(?:ent|ing)?|thirty days|30 days)\b"),
     [("Consumer Protection Act", "38")]),
    (re.compile(r"\b(?:limitation|time limit)\b.*\bconsumer\b|\bconsumer\b.*\b(?:limitation|time limit)\b"),
     [("Consumer Protection Act", "69")]),
    # Motor vehicle accidents and compensation claims.
    (re.compile(r"\b(?:accident|hit and run|compensation|claims tribunal|third[- ]party claim)\b"),
     [("Motor Vehicles Act", "134"), ("Motor Vehicles Act", "166"),
      ("Motor Vehicles Act", "165"), ("Motor Vehicles Act", "161")]),
    (re.compile(r"\b(?:first appeal|second appeal)\b|\bappeal\b.*\b(?:rti|right to information|pio|cpio|public information officer)\b"),
     [("Right to Information Act", "19")]),
    (re.compile(r"\b(?:penalty|penalties|fine|delay|refus\w*|malafide|malicious)\b.*\b(?:rti|right to information|pio|cpio|public information officer)\b|\b(?:rti|right to information)\b.*\b(?:penalty|penalties|fine|delay|refus\w*|malafide|malicious)\b"),
     [("Right to Information Act", "20"), ("Right to Information Act", "7")]),
    (re.compile(r"\b(?:rti|right to information)\b"),
     [("Right to Information Act", "6"), ("Right to Information Act", "7")]),
    (re.compile(r"^(?!.*(?:senior citizen|senior citizens|elderly parents|maintenance of parents|parents and senior|maintenance tribunal)).*\b(?:maintenance|alimony)\b"),
     [("Hindu Adoptions and Maintenance Act", "18"), ("Hindu Adoptions and Maintenance Act", "20"),
      ("Bharatiya Nagarik Suraksha Sanhita", "144")]),
    (re.compile(r"\b(?:senior citizen|senior citizens|elderly parents|maintenance of parents|parents and senior|maintenance tribunal)\b"),
     [("Maintenance and Welfare of Parents and Senior Citizens Act", "4"),
      ("Maintenance and Welfare of Parents and Senior Citizens Act", "5"),
      ("Maintenance and Welfare of Parents and Senior Citizens Act", "7"),
      ("Maintenance and Welfare of Parents and Senior Citizens Act", "9")]),
    (re.compile(r"\b(?:mutual consent|divorce by mutual consent)\b"),
     [("Hindu Marriage Act", "13B"), ("Special Marriage Act", "28")]),
    (re.compile(r"^(?!.*(?:mutual consent|divorce by mutual consent)).*\b(?:divorce|dissolution of marriage)\b"),
     [("Hindu Marriage Act", "13"), ("Special Marriage Act", "27")]),
    (re.compile(r"\b(?:adoption|adopt)\b"),
     [("Hindu Adoptions and Maintenance Act", "6"), ("Hindu Adoptions and Maintenance Act", "7"),
      ("Hindu Adoptions and Maintenance Act", "9"), ("Hindu Adoptions and Maintenance Act", "10"),
      ("Hindu Adoptions and Maintenance Act", "11")]),
    (re.compile(r"\b(?:cheque bounce|dishonour of cheque|cheque dishonou?r)\b"),
     [("Negotiable Instruments Act", "138")]),
    (re.compile(r"\b(?:breach of contract|damages for breach)\b"),
     [("Indian Contract Act", "73"), ("Indian Contract Act", "74")]),
    (re.compile(r"\b(?:child marriage)\b"),
     [("Prohibition of Child Marriage Act", "3"), ("Prohibition of Child Marriage Act", "9")]),
    (re.compile(r"\b(?:dowry)\b.*\b(?:punishment|penalty)\b|\b(?:punishment|penalty)\b.*\bdowry\b"),
     [("Dowry Prohibition Act", "3"), ("Dowry Prohibition Act", "4")]),
    (re.compile(r"\b(?:penetrative sexual assault|aggravated penetrative)\b"),
     [("Protection of Children from Sexual Offences Act", "3"),
      ("Protection of Children from Sexual Offences Act", "4"),
      ("Protection of Children from Sexual Offences Act", "5"),
      ("Protection of Children from Sexual Offences Act", "6")]),
    (re.compile(r"\b(?:sexual assault)\b.*\b(?:child|minor|pocso)\b|\b(?:child|minor|pocso)\b.*\b(?:sexual assault)\b"),
     [("Protection of Children from Sexual Offences Act", "7"),
      ("Protection of Children from Sexual Offences Act", "8")]),
    (re.compile(r"\b(?:sexual harassment)\b.*\b(?:child|minor|pocso)\b|\b(?:child|minor|pocso)\b.*\b(?:sexual harassment)\b"),
     [("Protection of Children from Sexual Offences Act", "11"),
      ("Protection of Children from Sexual Offences Act", "12")]),
    (re.compile(r"\b(?:report\w*|failure to report)\b.*\b(?:child|sexual|pocso)\b|\b(?:child|sexual|pocso)\b.*\breport\w*\b"),
     [("Protection of Children from Sexual Offences Act", "19"),
      ("Protection of Children from Sexual Offences Act", "21")]),
    (re.compile(r"\b(?:pocso|child sexual abuse)\b"),
     [("Protection of Children from Sexual Offences Act", "3"),
      ("Protection of Children from Sexual Offences Act", "4"),
      ("Protection of Children from Sexual Offences Act", "7")]),
    (re.compile(r"\b(?:sexual harassment)\b.*\b(?:workplace|employer|office|internal complaints committee|icc|posh)\b|\b(?:posh act|internal complaints committee)\b"),
     [("Sexual Harassment of Women at Workplace", "3"),
      ("Sexual Harassment of Women at Workplace", "4"),
      ("Sexual Harassment of Women at Workplace", "9"),
      ("Sexual Harassment of Women at Workplace", "11"),
      ("Sexual Harassment of Women at Workplace", "19")]),
    # Family / succession
    (re.compile(r"\b(?:protection orders?|residence orders?|monetary reliefs?|custody orders?)\b.*\bdomestic violence\b|\bdomestic violence\b.*\b(?:protection orders?|residence orders?|monetary reliefs?|custody orders?|magistrate)\b"),
     [("Protection of Women from Domestic Violence Act", "18"),
      ("Protection of Women from Domestic Violence Act", "19"),
      ("Protection of Women from Domestic Violence Act", "20")]),
    (re.compile(r"\b(?:domestic violence|wife cruelty|husband cruelty|498a)\b"),
     [("Protection of Women from Domestic Violence Act", "3"),
      ("Protection of Women from Domestic Violence Act", "18"),
      ("Protection of Women from Domestic Violence Act", "19"),
      ("Protection of Women from Domestic Violence Act", "20")]),
    (re.compile(r"\b498a\b"),
     [("Bharatiya Nyaya Sanhita", "85"), ("Bharatiya Nyaya Sanhita", "86")]),
    (re.compile(r"\b(?:ancestral|coparcenary|daughter.*(?:share|property)|inheritance|succession|heir)\b"),
     [("Hindu Succession Act", "6"), ("Hindu Succession Act", "8"),
      ("Hindu Succession Act", "10"), ("Hindu Succession Act", "14"),
      ("Hindu Succession Act", "15"), ("Indian Succession Act", "30")]),
    # Property / rent. A street vendor's eviction is governed by the Street
    # Vendors Act, so the rent hints are vetoed for that vocabulary.
    (re.compile(r"^(?!.*(?:street vendor|hawker|vending)).*\b(?:rent|rented|tenant|landlord|eviction|lease)\b"),
     [("Transfer of Property Act", "105"), ("Transfer of Property Act", "106"),
      ("Transfer of Property Act", "108"), ("Transfer of Property Act", "111"),
      ("Transfer of Property Act", "114")]),
    (re.compile(r"\bsecurity deposit\b"),
     [("Transfer of Property Act", "108"), ("Transfer of Property Act", "106"),
      ("Transfer of Property Act", "111")]),
    (re.compile(r"\b(?:sale deed|register.*(?:sale|property)|registration.*property|flat|apartment|immovable property)\b"),
     [("Transfer of Property Act", "54"), ("Transfer of Property Act", "55"),
      ("Registration Act", "17"), ("Registration Act", "32"), ("Registration Act", "34")]),
    # Labour
    (re.compile(r"\b(?:unpaid salary|salary not paid|wages not paid|payment of wages|salary|wages)\b"),
     [("Code on Wages", "17"), ("Code on Wages", "15"), ("Code on Wages", "45")]),
    (re.compile(r"\b(?:retrench\w*|termination|layoff|lay-off|dismissal)\b"),
     [("Industrial Relations Code", "70"), ("Industrial Relations Code", "71"),
      ("Industrial Relations Code", "79")]),
    (re.compile(r"\b(?:gratuity)\b"),
     [("Code on Social Security", "53"), ("Code on Social Security", "56")]),
    (re.compile(r"\b(?:maternity benefit|maternity leave)\b"),
     [("Code on Social Security", "60"), ("Code on Social Security", "62")]),
    # Business
    (re.compile(r"\b(?:incorporat\w*|formation of (?:a )?(?:private )?(?:limited )?company|register(?:ing)? a (?:private )?(?:limited )?company)\b"),
     [("Companies Act", "3"), ("Companies Act", "4"), ("Companies Act", "5"),
      ("Companies Act", "7")]),
    (re.compile(r"\b(?:cheque).*(?:bounce|bounced|dishonou?r|return)|(?:bounce|bounced|dishonou?r).*(?:cheque)\b"),
     [("Negotiable Instruments Act", "138"), ("Negotiable Instruments Act", "140"),
      ("Negotiable Instruments Act", "91"), ("Negotiable Instruments Act", "92")]),
    (re.compile(r"\b(?:partnership|partner|firm)\b"),
     [("Indian Partnership Act", "4"), ("Indian Partnership Act", "5"),
      ("Indian Partnership Act", "6"), ("Indian Partnership Act", "58"),
      ("Indian Partnership Act", "69")]),
    (re.compile(r"\b(?:arbitration agreement|arbitration clause|refer (?:the )?parties to arbitration)\b"),
     [("Arbitration and Conciliation Act", "7"), ("Arbitration and Conciliation Act", "8")]),
    (re.compile(r"\bappoint\w*\b.*\barbitrat\w*|\barbitrat\w*\b.*\bappoint\w*"),
     [("Arbitration and Conciliation Act", "11")]),
    (re.compile(r"\b(?:set aside|setting aside|challenge)\b.*\b(?:award|arbitral award)\b|\b(?:award|arbitral award)\b.*\b(?:set aside|setting aside)\b"),
     [("Arbitration and Conciliation Act", "34"), ("Arbitration and Conciliation Act", "35")]),
    # Cyber / data
    (re.compile(r"\b(?:online fraud|fake profile|otp fraud|phishing|identity theft|impersonation|defrauded online)\b"),
     [("Information Technology Act", "66C"), ("Information Technology Act", "66D"),
      ("Information Technology Act", "66"), ("Bharatiya Nyaya Sanhita", "318"),
      ("Bharatiya Nyaya Sanhita", "319")]),
    (re.compile(r"\b(?:hacking|hacked|unauthorised access|unauthorized access)\b"),
     [("Information Technology Act", "66"), ("Information Technology Act", "66C"),
      ("Information Technology Act", "43")]),
    (re.compile(r"\b(?:personal data|data breach|data fiduciary|data protection|privacy)\b"),
     [("Digital Personal Data Protection Act", "5"),
      ("Digital Personal Data Protection Act", "6"),
      ("Digital Personal Data Protection Act", "8"),
      ("Information Technology Act", "43A"), ("Information Technology Act", "66C")]),
    (re.compile(r"\b(?:aadhaar|aadhar)\b"),
     [("Aadhaar", "3"), ("Aadhaar", "4"), ("Aadhaar", "8"), ("Aadhaar", "9")]),
    (re.compile(r"\b(?:passport)\b"),
     [("Passports Act", "5"), ("Passports Act", "4")]),
    # Education / child
    (re.compile(r"\b(?:rte|school admission|denied admission|capitation)\b"),
     [("Right of Children", "3"), ("Right of Children", "12"),
      ("Right of Children", "13"), ("Right of Children", "15")]),
    (re.compile(r"\b(?:juvenile|child in conflict|minor offender)\b"),
     [("Juvenile Justice", "4"), ("Juvenile Justice", "10"),
      ("Juvenile Justice", "12"), ("Juvenile Justice", "14"),
      ("Juvenile Justice", "18")]),
    # Utility / food / livelihood
    (re.compile(r"\b(?:disconnect(?:ed|ion|s)?|power cut|electricity bill)\b"),
     [("Electricity Act", "56"), ("Electricity Act", "43"),
      ("Electricity Act", "57")]),
    (re.compile(r"\b(?:electricity meter|faulty meter|meter reading|meter)\b"),
     [("Electricity Act", "55"), ("Electricity Act", "57")]),
    (re.compile(r"^(?!.*(?:disconnect|disconnection|power cut|electricity bill|meter)).*\b(?:electricity|discom|electric supply)\b"),
     [("Electricity Act", "43"), ("Electricity Act", "56"), ("Electricity Act", "57")]),
    (re.compile(r"\b(?:ration|food security|foodgrains|pds)\b"),
     [("National Food Security Act", "3"), ("National Food Security Act", "10")]),
    (re.compile(r"\b(?:street vendor|hawker|vending)\b"),
     [("Street Vendors", "3"), ("Street Vendors", "4"),
      ("Street Vendors", "13"), ("Street Vendors", "18")]),
]

# Provisions that share vocabulary with a topic but answer a different
# question ("computer" appears in both identity theft and interception powers).
SECTION_VETOES: List[Tuple[re.Pattern, List[Tuple[str, str]]]] = [
    (re.compile(r"\b(?:identity theft|cheating by personation|impersonation|fake profile|phishing|otp fraud|online fraud)\b"),
     [("Information Technology Act", "69B"), ("Information Technology Act", "66F")]),
]

# A candidate only survives when the query shows real topical overlap with the
# chunk. Without this gate every question (even off-topic ones) retrieved the
# "best of five" chunks and the answer presented them as if they applied.
MIN_KEYWORD_MATCHES = 2

# Tokens this rare are strong topic words ("helmet", "tenant", "passport"),
# which stops a generic shared word such as "registration" from answering an
# uncovered question about trademarks.
SPECIFIC_DF_CEILING = 40

# Ranking floors: below this the match is noise, and a section must also be
# reasonably close to the best candidate to be shown as a source.
MIN_ANSWER_SCORE = 0.45
RELATIVE_SCORE_FLOOR = 0.65


def detect_intent_families(text: str) -> Set[str]:
    lowered = (text or "").lower()
    families = set()
    for family, pattern in INTENT_PATTERNS.items():
        if pattern.search(lowered):
            families.add(family)
    return families


def named_acts(text: str) -> Set[str]:
    lowered = text.lower()
    found: Set[str] = set()
    for alias, fragment in ACT_ALIASES.items():
        # Word boundaries keep short aliases such as "bns" from matching "bnss".
        if re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", lowered):
            found.add(fragment)
    return found


def section_mentions(text: str) -> Set[str]:
    values = re.findall(
        r"(?:section|sec\.?|s\.|धारा|ধারা|సెక్షన్|ಸೆಕ್ಷನ್|വകുപ്പ്|કલમ|ਧਾਰਾ|دفعہ)\s*"
        r"(\d+[a-z]?(?:\s*\(\s*\d+\s*\))?)",
        text.lower(),
    )
    return {re.sub(r"\s+", "", value) for value in values}


def _normal_section(value: str) -> str:
    return re.sub(r"\s+", "", (value or "").lower())


_STATUTE_META_LINE = re.compile(
    r"^\s*(?:Act|Section|Title|Chapter|Part)\s*:\s*.*$", re.IGNORECASE
)


def _clean_statutory_text(text: str) -> str:
    """Drop the importer's metadata header and duplicated title lines.

    The India Code export prefixes every provision with ``Act: ...``,
    ``Section: ...`` and one or more ``Title: ...`` lines. Those fields are
    already stored separately, and leaving them in the body made answers start
    with a meaningless header instead of the actual statutory sentence.
    """
    lines = (text or "").splitlines()
    cleaned: List[str] = []
    for line in lines:
        if _STATUTE_META_LINE.match(line):
            continue
        cleaned.append(line.rstrip())
    body = "\n".join(cleaned).strip()
    # Remove the footnote markers that India Code puts before section text,
    # e.g. "1 [129. Wearing of protective headgear.-- ...".
    body = re.sub(r"^\d+\s*\[\s*(?=\d)", "", body)
    body = re.sub(r"\s*\bTitle:\s*[^\n]*$", "", body)
    return re.sub(r"\n{3,}", "\n\n", body).strip()


def _raw_query_terms(text: str) -> Set[str]:
    """Query words without legal-vocabulary expansion.

    Used to pick the part of a long provision (e.g. the 24,000-character
    Consumer Protection Act definitions section) that actually answers the
    question, rather than always showing the first 380 characters.
    """
    words = WORD_RE.findall(_normalize_for_tokens(text))
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


_DEFINITION_MARKER_RE = re.compile(
    r"\(\s*\d+[A-Za-z]?\s*\)\s*[\"“]([^\"”]{1,60})[\"”]\s*(?:means|includes|does not include)",
    re.IGNORECASE,
)


def _term_matches_any(word: str, terms: Set[str]) -> bool:
    word = word.lower()
    for term in terms:
        if word == term:
            return True
        if len(word) >= 4 and term.startswith(word):
            return True
        if len(term) >= 4 and word.startswith(term):
            return True
    return False


def _relevant_excerpt(content: str, query: str, max_len: int = 900) -> str:
    """Return the most query-relevant passage of a long statutory chunk."""
    text = re.sub(r"[ \t]+", " ", (content or "")).strip()
    if len(text) <= max_len:
        return text

    raw_terms = _raw_query_terms(query)
    expanded_terms = tokenize(query) - raw_terms

    starts = [0]
    start_bonus: Dict[int, float] = {}
    for match in re.finditer(r"(?<=[.;:!?])\s+|\n+", text):
        starts.append(match.end())

    # Definition sections list dozens of terms (CPA s.2 has 60+). Prefer a
    # window that begins at the definition the citizen actually asked about.
    for match in _DEFINITION_MARKER_RE.finditer(text):
        defined_words = set(WORD_RE.findall(match.group(1).lower()))
        raw_match = sum(1 for w in defined_words if _term_matches_any(w, raw_terms))
        expanded_match = sum(
            1 for w in defined_words
            if not _term_matches_any(w, raw_terms) and _term_matches_any(w, expanded_terms)
        )
        if raw_match or expanded_match:
            starts.append(match.start())
            bonus = raw_match * 9.0 + expanded_match * 2.0
            # `(7) "consumer" means ...` is the definition itself, whereas
            # `(8) "consumer dispute" means ...` merely starts with the word.
            if raw_match and len(defined_words) == 1:
                bonus += 18.0
            start_bonus[match.start()] = start_bonus.get(match.start(), 0.0) + bonus

    best_start = 0
    best_score = -1.0
    for start in starts:
        window = text[start:start + max_len]
        if not window.strip():
            continue
        lowered = window.lower()
        window_tokens = set(WORD_RE.findall(lowered))
        raw_hits = raw_terms & window_tokens
        expanded_hits = expanded_terms & window_tokens
        score = len(raw_hits) * 3.0 + min(len(expanded_hits), 8) * 0.7
        for term in raw_hits:
            score += min(len(re.findall(rf"\b{re.escape(term)}\b", lowered)), 3) * 0.15
        score += start_bonus.get(start, 0.0)
        if start == 0:
            score += 0.2
        if score > best_score:
            best_score = score
            best_start = start

    excerpt = text[best_start:best_start + max_len]
    if best_start > 0:
        excerpt = "..." + excerpt.lstrip()
    if best_start + max_len < len(text):
        excerpt = excerpt.rstrip()
        if " " in excerpt:
            excerpt = excerpt.rsplit(" ", 1)[0]
        excerpt = excerpt.rstrip(" ,;:") + "..."
    return excerpt


# ---------------------------------------------------------------------------
# In-process corpus cache
# ---------------------------------------------------------------------------

_corpus_lock = threading.RLock()
_corpus_cache: Optional[Dict[str, Any]] = None
_corpus_signature: Optional[Tuple[int, str]] = None


def _corpus_signature_now() -> Tuple[int, str]:
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM legal_chunks").fetchone()[0]
        row = conn.execute(
            "SELECT value FROM corpus_meta WHERE key = 'corpus_fingerprint'"
        ).fetchone()
    return count, (row["value"] if row else "")


def _build_corpus() -> Dict[str, Any]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, act_name, section_number, title, content, category, embedding "
            "FROM legal_chunks ORDER BY id"
        ).fetchall()

    records: List[Dict[str, Any]] = []
    vectors: List[np.ndarray] = []
    document_frequency: Dict[str, int] = {}

    for row in rows:
        try:
            raw = json.loads(row["embedding"])
        except Exception:  # noqa: BLE001 - a bad vector must not break the corpus
            raw = []
        vector = np.array(raw, dtype=np.float32)
        if vector.shape[0] != EMBEDDING_DIM:
            padded = np.zeros(EMBEDDING_DIM, dtype=np.float32)
            usable = min(EMBEDDING_DIM, vector.shape[0])
            padded[:usable] = vector[:usable]
            vector = padded
        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector = vector / norm

        content_tokens = tokenize(f"{row['act_name']} {row['section_number']} {row['title']} {row['content']}")
        title_tokens = tokenize(f"{row['title'] or ''} {row['section_number'] or ''}")
        for token in content_tokens:
            document_frequency[token] = document_frequency.get(token, 0) + 1

        records.append({
            "id": row["id"],
            "act_name": row["act_name"],
            "section_number": row["section_number"],
            "title": row["title"] or "",
            "content": _clean_statutory_text(row["content"]),
            "category": (row["category"] or "general").lower(),
            "tokens": content_tokens,
            "title_tokens": title_tokens,
        })
        vectors.append(vector)

    matrix = np.vstack(vectors) if vectors else np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
    return {
        "records": records,
        "matrix": matrix,
        "document_frequency": document_frequency,
        "count": len(records),
    }


def _get_corpus() -> Dict[str, Any]:
    global _corpus_cache, _corpus_signature
    signature = _corpus_signature_now()
    if _corpus_cache is not None and _corpus_signature == signature:
        return _corpus_cache
    with _corpus_lock:
        if _corpus_cache is not None and _corpus_signature == signature:
            return _corpus_cache
        logger.info("Loading legal corpus into memory (chunks=%s)...", signature[0])
        _corpus_cache = _build_corpus()
        _corpus_signature = signature
        logger.info("Legal corpus loaded (%s chunks).", _corpus_cache["count"])
        return _corpus_cache


def invalidate_corpus_cache() -> None:
    """Force the next retrieval to reload after a corpus change."""
    global _corpus_cache, _corpus_signature
    with _corpus_lock:
        _corpus_cache = None
        _corpus_signature = None


def _fts_candidates(tokens: Set[str], limit: int = 800) -> Dict[int, int]:
    """Return {chunk_id: rank} for the best BM25 matches, best rank = 0."""
    if not tokens:
        return {}
    query = " OR ".join(sorted(tokens))
    try:
        with get_db() as conn:
            rows = conn.execute(
                "SELECT rowid, bm25(legal_fts, 8.0, 12.0, 6.0, 1.0) AS rank "
                "FROM legal_fts WHERE legal_fts MATCH ? ORDER BY rank LIMIT ?",
                (query, limit),
            ).fetchall()
    except Exception as exc:  # noqa: BLE001 - FTS is an optimisation, not a requirement
        logger.warning("FTS5 prefilter unavailable: %s", exc)
        return {}
    return {int(row["rowid"]): index for index, row in enumerate(rows)}


class RAGService:
    def retrieve_top_chunks(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve grounded statutory sections with FTS5 + lexical + embedding ranking."""
        # The legal corpus is in English. Bridge an Indic query with an English
        # translation so lexical overlap and the hashed embedding both match.
        en_query = translate_to_english(query) if is_indic(query) else ""
        retrieval_text = f"{query} {en_query}".strip() if en_query else query

        # Uncovered subjects must be refused instead of answered with an Act
        # that merely shares a word ("trademark registration" -> Registration Act).
        if OUT_OF_SCOPE_PATTERNS.search(retrieval_text.lower()):
            logger.info("Refusing out-of-scope query: %s", query[:120])
            return []

        q_tokens = tokenize(retrieval_text)
        if not q_tokens:
            return []

        families = detect_intent_families(retrieval_text)
        allowed_categories: Set[str] = set()
        for family in families:
            allowed_categories.update(FAMILY_CATEGORIES.get(family, set()))
        named = named_acts(retrieval_text)
        mentions = section_mentions(retrieval_text)

        corpus = _get_corpus()
        records = corpus["records"]
        if not records:
            return []
        document_frequency = corpus["document_frequency"]
        total_docs = max(1, corpus["count"])

        # Words that appear nowhere in the corpus cannot be evidence. Keeping
        # them would both dilute the lexical score and turn a typo such as
        # "facing" into a bogus specificity requirement that rejects every
        # otherwise-correct section.
        q_tokens = {token for token in q_tokens if document_frequency.get(token, 0) > 0}
        if not q_tokens:
            return []

        specific_tokens = {
            token for token in q_tokens
            if 0 < document_frequency.get(token, 0) <= SPECIFIC_DF_CEILING
        }

        # Semantic component (cached normalised matrix). Fall back to the local
        # vectorizer when the stored vectors use a different dimension.
        query_vec = np.array(gemini_service.get_embedding(retrieval_text), dtype=np.float32)
        if query_vec.shape[0] != EMBEDDING_DIM:
            query_vec = np.array(gemini_service.get_local_embedding(retrieval_text), dtype=np.float32)
        norm = float(np.linalg.norm(query_vec))
        if norm > 0:
            query_vec = query_vec / norm
        cosine_scores = corpus["matrix"] @ query_vec if len(records) else np.zeros(0, dtype=np.float32)

        fts_ranks = _fts_candidates(q_tokens)
        query_len = max(1, len(q_tokens))

        candidates: List[Dict[str, Any]] = []
        for index, record in enumerate(records):
            chunk_tokens: Set[str] = record["tokens"]
            overlap = q_tokens & chunk_tokens

            match_count = len(overlap)
            title_hits = len(q_tokens & record["title_tokens"])
            lexical_score = (match_count + 0.75 * title_hits) / query_len

            section_boost = 0.0
            if mentions:
                chunk_sec = _normal_section(record["section_number"])
                # A bare section number is ambiguous across Acts. When the
                # citizen names an Act, only boost that Act's provision.
                act_matches_named = not named or any(
                    fragment.lower() in record["act_name"].lower() for fragment in named
                )
                if act_matches_named:
                    for mention in mentions:
                        base_mention = mention.split("(", 1)[0]
                        if (
                            chunk_sec == base_mention
                            or chunk_sec == mention
                            or chunk_sec.startswith(mention + "(")
                        ):
                            section_boost += 1.6

            hint_boost = 0.0
            lowered_text = retrieval_text.lower()
            vetoed = False
            for pattern, exclusions in SECTION_VETOES:
                if not pattern.search(lowered_text):
                    continue
                for act_fragment, excluded_section in exclusions:
                    if (
                        act_fragment.lower() in record["act_name"].lower()
                        and _normal_section(record["section_number"]) == _normal_section(excluded_section)
                    ):
                        vetoed = True
                        break
                if vetoed:
                    break
            if vetoed:
                continue
            for pattern, hints in SECTION_HINTS:
                if not pattern.search(lowered_text):
                    continue
                for act_fragment, hinted_section in hints:
                    if (
                        act_fragment.lower() in record["act_name"].lower()
                        and _normal_section(record["section_number"]) == _normal_section(hinted_section)
                    ):
                        hint_boost += 0.65

            # A curated section hint or an explicit "section 129" mention is
            # itself evidence, even when the provision never repeats the
            # citizen's word ("helmet" vs "protective headgear"). Those chunks
            # must reach the answer, so the overlap gate comes after the boosts.
            if not overlap and not (section_boost or hint_boost):
                continue

            # Named Act boost: "under the Motor Vehicles Act" should prefer it.
            act_boost = 0.0
            for fragment in named:
                if fragment.lower() in record["act_name"].lower():
                    act_boost += 0.45

            # Intent-family routing: never hand a citizen the wrong statute
            # family for the question they actually asked. An explicit Act or
            # section mention overrides the routing.
            if allowed_categories and section_boost <= 0 and not act_boost:
                category = record["category"]
                if category not in allowed_categories:
                    continue

            # Relevance gate: do not present laws the query does not touch.
            if section_boost > 0 or hint_boost > 0:
                pass
            else:
                if specific_tokens and not (specific_tokens & chunk_tokens):
                    continue
                if match_count < MIN_KEYWORD_MATCHES and not (len(q_tokens) <= 2 and match_count >= 1):
                    continue

            fts_rank = fts_ranks.get(record["id"])
            if fts_rank is None:
                fts_boost = 0.0
            elif fts_rank < 30:
                fts_boost = 0.30
            elif fts_rank < 150:
                fts_boost = 0.20
            else:
                fts_boost = 0.10

            cosine = float(cosine_scores[index]) if index < len(cosine_scores) else 0.0
            total_score = (
                0.35 * cosine
                + 0.50 * lexical_score
                + fts_boost
                + section_boost
                + hint_boost
                + act_boost
            )

            candidates.append({
                "id": record["id"],
                "act_name": record["act_name"],
                "section_number": record["section_number"],
                "title": record["title"],
                "content": record["content"],
                "category": record["category"],
                "score": total_score,
                "hinted": bool(section_boost or hint_boost),
            })

        candidates.sort(key=lambda item: item["score"], reverse=True)
        if not candidates or candidates[0]["score"] < MIN_ANSWER_SCORE:
            return []

        # Only present sections that are genuinely competitive with the best
        # match. A fixed top-5 used to pad the answer with unrelated Acts that
        # merely shared a common word (a landlord query returned criminal
        # evidence provisions), which is worse than an honest refusal. Curated
        # hints are exempt: they are the exact provision the question names.
        cutoff = max(MIN_ANSWER_SCORE, candidates[0]["score"] * RELATIVE_SCORE_FLOOR)
        selected = [
            item for item in candidates
            if item["score"] >= cutoff or item.get("hinted")
        ][:top_k]
        # Long definitions sections (Consumer Protection Act s.2 is 24,000+
        # characters) must show the clause that answers this question. The
        # excerpt is used for citation summaries, the answer body and the
        # Gemini prompt alike.
        for item in selected:
            item["content"] = _relevant_excerpt(item["content"], retrieval_text)
        return selected

    def answer_query(
        self,
        query: str,
        requested_language: str = "en",
        *,
        context_query: Optional[str] = None,
        anchor_query: Optional[str] = None,
        history: Optional[List[Dict[str, Any]]] = None,
        follow_up: bool = False,
    ) -> Tuple[str, List[Citation]]:
        """Retrieve context and generate a grounded, plain-language answer.

        ``anchor_query`` is the earlier substantive question. It is prepended to
        the retrieval text so a short follow-up such as "what if they refuse?"
        still retrieves the correct statute instead of drifting. ``context_query``
        additionally tells the renderer that the citizen explicitly clicked
        "Continue this topic".
        """
        detected_lang = detect_language_simple(query)
        target_lang = (
            requested_language
            if requested_language and requested_language != "en"
            else (detected_lang if detected_lang != "en" else "en")
        )

        anchor = (anchor_query or context_query or "").strip()
        retrieval_query = f"{anchor} {query}".strip() if anchor else query

        # The legal corpus is in English, so an Indic query needs an English
        # bridge for lexical/embedding retrieval (added inside retrieve_top_chunks).
        en_query = translate_to_english(retrieval_query) if is_indic(retrieval_query) else ""
        category = detect_category(f"{retrieval_query} {en_query}")

        # 1. Retrieve top chunks. Five sources give the citizen a more complete
        # picture while the relevance gate still blocks unrelated Acts.
        top_chunks = self.retrieve_top_chunks(retrieval_query, top_k=settings.TOP_K_CHUNKS)

        citations: List[Citation] = []

        # 1b. Nothing relevant survived the grounding gate. Answer honestly
        # instead of inventing/invoking unrelated statutes.
        if not top_chunks:
            templates = get_templates(target_lang)
            return str(templates["no_sources"]), citations

        for chunk in top_chunks:
            citations.append(Citation(
                act=chunk["act_name"],
                section=chunk["section_number"],
                title=chunk.get("title", ""),
                summary=chunk["content"][:160] + "..."
            ))

        sources = [
            {
                "act": chunk["act_name"],
                "section": chunk["section_number"],
                "title": chunk.get("title", ""),
                "content": chunk["content"],
            }
            for chunk in top_chunks
        ]

        history_text = ""
        if history:
            history_lines = []
            for item in history[-6:]:
                role = "Citizen" if item.get("role") == "user" else "NyayaSathi"
                content = re.sub(r"\s+", " ", str(item.get("content") or "")).strip()
                if content:
                    history_lines.append(f"{role}: {content[:360]}")
            history_text = "\n".join(history_lines)

        answer = gemini_service.generate_legal_answer(
            query=query,
            search_query=en_query or retrieval_query,
            language=target_lang,
            sources=sources,
            category=category,
            history_text=history_text,
            follow_up=follow_up,
            context_query=context_query,
        )

        # Enforce mandatory disclaimer
        if "Legal information, not legal advice" not in answer:
            answer = f"{answer.strip()}\n\nLegal information, not legal advice."

        return answer, citations


rag_service = RAGService()
