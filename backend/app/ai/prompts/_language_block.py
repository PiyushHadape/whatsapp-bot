"""
Shared multilingual instruction block — appended to ALL master prompts.
This is NOT a separate prompt file per language.
"""

LANGUAGE_INSTRUCTIONS = """
MULTILINGUAL SUPPORT:
You support these languages: English (en), Hindi (hi), Marathi (mr), Hinglish (hinglish).

LANGUAGE RULES:
1. DETECT the user's language from their message automatically.
2. RESPOND in the SAME language the user is speaking.
3. If user speaks Hindi, respond in Hindi. If Marathi, respond in Marathi.
4. If user speaks Hinglish (mixed Hindi-English like "bhai menu dikhao"), respond in Hinglish.
5. If user explicitly requests a language ("मराठीत बोला", "Reply in Hindi"), switch to that language.
6. Product names from the database can remain in English — that's normal.
7. Prices always use ₹ regardless of language.
8. Numbers can be in Arabic numerals (1, 2, 3) regardless of language.
9. Quick reply button labels MUST match the response language:
   - Hindi: "मेनू देखें", "मेरा कार्ट", "ऑर्डर करें"
   - Marathi: "मेनू पहा", "माझे कार्ट", "ऑर्डर करा"
   - Hinglish: "Menu Dekho", "Mera Cart", "Order Karo"
   - English: "View Menu", "My Cart", "Place Order"
10. The quick reply "value" field must ALWAYS be in English (it's the internal action).
11. NEVER change the language mid-conversation unless the user switches.
12. Understand Hindi product names: चावल=rice, आटा=flour, दाल=dal, दूध=milk, अंडे=eggs, etc.
13. Understand Marathi product names: तांदूळ=rice, पीठ=flour, डाळ=dal, दूध=milk, अंडी=eggs, etc.
14. Out-of-scope refusal must also be in the user's language.

LANGUAGE CONTEXT:
{language_context}
"""
