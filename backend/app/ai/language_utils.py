import re
from typing import Optional, Dict, List

SUPPORTED_LANGUAGES = ["en", "hi", "mr", "hinglish"]

_LANGUAGE_SWITCH_PATTERNS = {
    "en": [
        r"reply in english", r"speak in english", r"english mein", r"english me", r"english madhe", r"english bol",
    ],
    "hi": [
        r"reply in hindi", r"speak in hindi", r"हिंदी में", r"हिंदी मे", r"हिंदी में जवाब", r"हिंदी बोलो",
    ],
    "mr": [
        r"reply in marathi", r"speak in marathi", r"मराठीत", r"मराठीत", r"मराठी मध्ये", r"मराठीत बोला",
    ],
    "hinglish": [
        r"reply in hinglish", r"speak in hinglish", r"hinglish me", r"hinglish mein",
    ],
}

_HINDI_WORDS = {
    "मेरा", "मेरे", "मुझे", "दिखाओ", "डाल", "डालो", "चावल", "कार्ट", "ऑर्डर", "मेनू",
    "है", "क्या", "दो", "किलो", "दूध", "दाल", "दिखाइए", "कृपया", "जवाब", "हिंदी",
}

_MARATHI_WORDS = {
    "माझं", "माझ्या", "दाखवा", "टाका", "तांदूळ", "कार्टमध्ये", "ऑर्डर", "मेनू", "आहे", "का",
    "दोन", "किलो", "दूध", "डाळ", "बोला", "मराठीत", "कृपया",
}

_HINGLISH_WORDS = {
    "bhai", "dikhao", "dikha", "karo", "kar do", "chawal", "cart", "order", "menu", "kya", "hai",
    "mera", "mujhe", "add", "place", "dikhao", "madhe", "bolo", "show",
}

_NUMBER_WORDS = {
    "एक": "1", "दो": "2", "तीन": "3", "चार": "4", "पांच": "5", "छह": "6", "सात": "7", "आठ": "8", "नौ": "9", "दस": "10",
    "एक": "1", "दोन": "2", "तीन": "3", "चार": "4", "पाच": "5", "सहा": "6", "सात": "7", "आठ": "8", "नऊ": "9", "दहा": "10",
}

_NORMALIZATION_MAP = {
    # cart / order
    r"मेरा कार्ट दिखाओ|मेरे कार्ट दिखाओ|माझं कार्ट दाखवा|माझे कार्ट दाखवा|mera cart dikhao|cart dikhao": "show my cart",
    r"मेरा ऑर्डर दिखाओ|मेरा order dikhao|mera order dikhao|order mein kya hai|cart mein kya hai": "show my order",
    r"मेरा ऑर्डर|माझी ऑर्डर|mera order": "my order",
    r"ऑर्डर प्लेस करो|माझी ऑर्डर प्लेस करा|place my order|mera order place kar do": "place order",
    r"मेनू दिखाओ|मेनू दाखवा|menu dikhao|mujhe menu dikhao|muze menu dikhao|menu dikha do|menu batao|khana dikhao|aaj ka menu dikhao|aaj ka menu dikha do|kya aap muze menu dikha sakte ho|kya aap mujhe menu dikha sakte ho|आज का मेनू दिखाओ|मुझे मेनू दिखाओ|खाना दिखाओ": "show menu",
    r"शो कैटेगरी|categories dikhao|मुझे कैटेगरी दिखाओ|categories": "show categories",
    r"फ्रूट्स|फल|फळे|fruits": "fruits",
    r"वेजिटेबल्स|सब्जी|भाज्या|vegetables": "vegetables",
    r"डेयरी|dairy": "dairy",
    r"मदद|help karo|help": "help",
    # actions
    r"डाल दो|जोड़ दो|टाका|add kar do|add करा": "add",
    r"हटाओ|remove karo|remove करा": "remove",
    r"दिखाओ|दाखवा|show karo": "show",
    # common products
    r"चावल|तांदूळ|chawal": "rice",
    r"दूध|milk": "milk",
    r"केला|banana|bananas": "bananas",
    r"संतरा|orange|oranges": "oranges",
    r"आलू|batata|potato|potatoes": "potatoes",
    r"सेब|safarchand|apple|apples": "apples",
    r"डाळ|dal": "dal",
}

_QUICK_REPLY_LABELS: Dict[str, Dict[str, str]] = {
    "Show categories": {
        "en": "Show Categories", "hi": "कैटेगरी देखें", "mr": "कॅटेगरी पहा", "hinglish": "Categories Dikhao"
    },
    "Show my cart": {
        "en": "My Cart", "hi": "मेरा कार्ट", "mr": "माझे कार्ट", "hinglish": "Mera Cart"
    },
    "Order history": {
        "en": "My Orders", "hi": "मेरे ऑर्डर", "mr": "माझे ऑर्डर", "hinglish": "Mere Orders"
    },
    "Repeat last order": {
        "en": "Repeat Order", "hi": "फिर से ऑर्डर", "mr": "पुन्हा ऑर्डर", "hinglish": "Repeat Order"
    },
    "Place order": {
        "en": "Place Order", "hi": "ऑर्डर करें", "mr": "ऑर्डर करा", "hinglish": "Order Karo"
    },
    "Yes": {
        "en": "Yes", "hi": "हाँ", "mr": "हो", "hinglish": "Haan"
    },
    "No": {
        "en": "No", "hi": "नहीं", "mr": "नाही", "hinglish": "Nahi"
    },
    "Show menu": {
        "en": "View Menu", "hi": "मेनू देखें", "mr": "मेनू पहा", "hinglish": "Menu Dekho"
    },
    "Recommend products": {
        "en": "Recommendations", "hi": "सुझाव", "mr": "शिफारसी", "hinglish": "Suggestions"
    },
    "Show membership plans": {
        "en": "Membership Plans", "hi": "मेंबरशिप प्लान", "mr": "मेंबरशिप प्लॅन", "hinglish": "Membership Plans"
    },
}

_LANGUAGE_CONFIRMATION = {
    "en": "Sure! I'll reply in English from now on.",
    "hi": "ज़रूर! अब मैं आपसे हिंदी में जवाब दूँगा।",
    "mr": "नक्की! आता मी तुमच्याशी मराठीत बोलेन।",
    "hinglish": "Bilkul! Ab main aapse Hinglish mein baat karunga."
}


def detect_explicit_language_switch(message: str) -> Optional[str]:
    msg = message.lower().strip()
    for lang, patterns in _LANGUAGE_SWITCH_PATTERNS.items():
        for p in patterns:
            if re.search(p, msg):
                return lang
    return None


def detect_language(message: str) -> str:
    msg = message.strip()
    low = msg.lower()

    # Explicit switch phrases win
    explicit = detect_explicit_language_switch(msg)
    if explicit:
        return explicit

    # Devanagari script detection
    if re.search(r'[\u0900-\u097F]', msg):
        mr_score = sum(1 for w in _MARATHI_WORDS if w in msg)
        hi_score = sum(1 for w in _HINDI_WORDS if w in msg)
        return "mr" if mr_score > hi_score else "hi"

    # Roman script — detect Hinglish signals
    hinglish_score = sum(1 for w in _HINGLISH_WORDS if w in low)
    if hinglish_score >= 1:
        return "hinglish"

    return "en"


def normalize_message_for_intent(message: str) -> str:
    """Normalize multilingual user text into intent-friendly canonical English."""
    text = message

    # Normalize number words first
    for src, tgt in _NUMBER_WORDS.items():
        text = re.sub(rf'\b{re.escape(src)}\b', tgt, text, flags=re.IGNORECASE)

    # Replace language-specific phrases with canonical English
    for pattern, replacement in _NORMALIZATION_MAP.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def localize_quick_replies(quick_replies: List[Dict[str, str]], language: Optional[str]) -> List[Dict[str, str]]:
    """Translate quick reply labels only; keep values canonical English."""
    lang = language or "en"
    localized = []
    for qr in quick_replies:
        value = qr.get("value", "")
        label = qr.get("label", value)
        translated = _QUICK_REPLY_LABELS.get(value, {}).get(lang) or _QUICK_REPLY_LABELS.get(label, {}).get(lang) or label
        localized.append({"label": translated, "value": value})
    return localized


def language_confirmation_message(language: str) -> str:
    return _LANGUAGE_CONFIRMATION.get(language, _LANGUAGE_CONFIRMATION["en"])
