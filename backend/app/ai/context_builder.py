"""
Context Builder — constructs the full AI context from:
  1. Master prompt (from prompt_loader)
  2. Vendor configuration (from PostgreSQL via _vendor_context)
  3. User context
  4. Conversation history
  5. Backend result data

This module does NOT call OpenAI. It only builds the context.
"""

import logging
from typing import Dict, Any, List, Optional

from .prompt_loader import get_master_prompt

logger = logging.getLogger(__name__)


def build_system_prompt(
    category: str,
    vendor_context: Dict[str, Any],
    language: str = None,
) -> str:
    """
    Build the final system prompt by composing:
      Master Prompt + Vendor Configuration + Language Instructions

    Vendor-specific data is injected into template placeholders.
    The master prompt file is NEVER modified.
    """
    from .prompts._language_block import LANGUAGE_INSTRUCTIONS

    template = get_master_prompt(category)
    if not template:
        return (
            f"You are an AI assistant for a {category} business. "
            f"Answer questions about the business services. "
            f"Use only the data provided in the RESULT block. "
            f"Respond in the user's language."
        )

    # Extract vendor config for template placeholders
    bot_name = vendor_context.get("vendor_bot_name", f"{category.title()} Assistant")
    business_name = vendor_context.get("vendor_business_name", f"{category.title()} Store")
    location = vendor_context.get("vendor_location", "")
    tone = vendor_context.get("vendor_bot_tone", "friendly")
    greeting = vendor_context.get("vendor_bot_greeting", "")
    description = vendor_context.get("vendor_bot_description", "")

    # Build vendor-specific instructions block
    instructions_parts = []
    if tone and tone != "friendly":
        instructions_parts.append(f"• Speak in a {tone} tone.")
    if greeting:
        instructions_parts.append(f'• Use this greeting for new conversations: "{greeting}"')
    if description:
        instructions_parts.append(f"• About this business: {description}")

    vendor_instructions = "\n".join(instructions_parts) if instructions_parts else ""

    # Build language context
    lang_names = {"en": "English", "hi": "Hindi", "mr": "Marathi", "hinglish": "Hinglish"}
    if language and language in lang_names:
        language_context = f"User's preferred language: {lang_names[language]}. Respond in {lang_names[language]}."
    else:
        language_context = "No language preference set. Auto-detect from the user's message and respond in the same language."

    # Build the language block
    lang_block = LANGUAGE_INSTRUCTIONS.format(language_context=language_context)

    # Fill template placeholders
    try:
        prompt = template.format(
            bot_name=bot_name,
            business_name=business_name,
            location=location or "Not specified",
            vendor_instructions=vendor_instructions,
            language_block=lang_block,
        )
    except KeyError as e:
        logger.error(f"Prompt template placeholder error: {e}")
        prompt = template

    return prompt


def build_ai_messages(
    system_prompt: str,
    user_message: str,
    backend_result: str,
    conversation_history: List[Dict[str, str]] = None,
    intent: str = None,
    language: str = None,
) -> List[Dict[str, str]]:
    """
    Build the full messages array for the OpenAI API call.

    Structure:
      [system] Master prompt + vendor config
      [history] Recent conversation turns (for context)
      [user] Current request with backend RESULT injected
    """
    # Response format instruction (appended to system prompt)
    lang_names = {"en": "English", "hi": "Hindi", "mr": "Marathi", "hinglish": "Hinglish"}
    lang_note = ""
    if language and language in lang_names:
        lang_note = f' The "message" and quick reply "label" must be in {lang_names[language]}. The "value" must ALWAYS be in English.'
    else:
        lang_note = ' Respond in the same language as the user. Quick reply "label" should match the response language. "value" must ALWAYS be in English.'

    format_instruction = (
        '\n\nRESPONSE FORMAT — reply with ONLY this JSON, nothing else:\n'
        '{"message": "your reply text", "quick_replies": [{"label": "Button Label", "value": "english action"}]}\n'
        f'Include 2-4 relevant quick_replies.{lang_note}\n'
        'Return ONLY the JSON object.\n'
    )

    messages = [{"role": "system", "content": system_prompt + format_instruction}]

    # Add conversation history (last N turns, excluding current message)
    if conversation_history:
        for msg in conversation_history[-6:]:
            messages.append(msg)

    # Build the user turn with backend data injected
    user_content = f'The user said: "{user_message}"\n'
    if intent:
        user_content += f"Detected intent: {intent}\n"
    if backend_result:
        if intent:
            # High confidence — backend already processed, rephrase the result
            user_content += (
                f"\nRESULT (this is what the backend ACTUALLY did — rephrase faithfully):\n"
                f"---\n{backend_result}\n---\n\n"
                f"Rephrase the RESULT naturally. Do NOT add, change, or invent any data. "
                f"Preserve all ₹ amounts exactly. Reply in JSON format."
            )
        else:
            # Low confidence / AI-direct mode — AI understands and responds
            user_content += (
                f"\nCONTEXT:\n---\n{backend_result}\n---\n\n"
                f"Understand the user's message using conversation history and context above. "
                f"Respond helpfully within your business scope. "
                f"If they're asking about products/services, provide guidance. "
                f"If they want to take an action, tell them what to say (e.g. 'add 2 bananas'). "
                f"Do NOT invent prices or data. Reply in JSON format."
            )

    messages.append({"role": "user", "content": user_content})

    return messages


def build_conversation_history(last_messages: list) -> List[Dict[str, str]]:
    """Convert internal message format to OpenAI-compatible history."""
    history = []
    for msg in last_messages[-6:]:
        role = "user" if msg.get("sender") == "user" else "assistant"
        history.append({"role": role, "content": msg.get("message", "")})
    return history
