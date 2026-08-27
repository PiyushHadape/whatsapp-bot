"""
Centralized OpenAI service — the ONLY module that talks to the OpenAI API.
Uses the master prompt system via prompt_loader and context_builder.
"""

import json
import logging
from typing import List, Dict, Any, Optional

from ..config import settings

logger = logging.getLogger(__name__)

# ── Module-level state ──────────────────────────────────────────────────────

_api_working: bool = False
_client = None
_openai_import_error: str = ""

try:
    from openai import OpenAI as _OpenAIClass
except ImportError as _e:
    _OpenAIClass = None
    _openai_import_error = (
        f"Cannot import OpenAI SDK. "
        f"Please run: pip install --upgrade openai>=1.51.0\n"
        f"Detail: {_e}"
    )


# ── Public API ──────────────────────────────────────────────────────────────

def is_available() -> bool:
    """Return True only if startup health check passed."""
    return _api_working


def generate_response(
    bot_type: str,
    user_message: str,
    backend_result: str,
    conversation_history: List[Dict[str, str]] = None,
    intent: str = None,
    vendor_context: Dict[str, Any] = None,
    language: str = None,
) -> Optional[Dict[str, Any]]:
    """
    Generate a natural-language response using the master prompt system.
    Supports multilingual responses via the language parameter.
    """
    if not _api_working or not _client:
        return None

    from .context_builder import build_system_prompt, build_ai_messages

    # 1. Build system prompt from master prompt + vendor config + language
    system_prompt = build_system_prompt(
        category=bot_type,
        vendor_context=vendor_context or {},
        language=language,
    )

    # 2. Build full messages array
    messages = build_ai_messages(
        system_prompt=system_prompt,
        user_message=user_message,
        backend_result=backend_result,
        conversation_history=conversation_history,
        intent=intent,
        language=language,
    )

    # 3. Log for debugging (never log API key)
    logger.debug(
        f"OpenAI request — category={bot_type}, "
        f"vendor={vendor_context.get('vendor_business_name', 'default') if vendor_context else 'default'}, "
        f"intent={intent}, model={settings.openai_model}"
    )

    # 4. Call OpenAI
    try:
        completion = _client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            temperature=0.5,
            max_tokens=500,
        )

        raw = completion.choices[0].message.content.strip()

        # Handle ```json wrapping
        if raw.startswith("```"):
            parts = raw.split("```")
            if len(parts) >= 2:
                raw = parts[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

        parsed = json.loads(raw)
        ai_message = parsed.get("message", "")

        if not ai_message or len(ai_message) < 5:
            return None

        return {
            "message": ai_message,
            "quick_replies": parsed.get("quick_replies", []),
        }
    except json.JSONDecodeError:
        # Plain text — strip markdown artifacts
        clean = raw.replace("**", "").replace("__", "").replace("```", "")
        if clean and len(clean) > 5:
            return {"message": clean, "quick_replies": []}
        return None
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        return None


# ── Startup initialization ──────────────────────────────────────────────────

def initialize_and_check() -> Dict[str, Any]:
    """Full startup initialization with real API health check."""
    global _api_working, _client

    result = {
        "key_loaded": False,
        "model": settings.openai_model or "(not set)",
        "api_status": "Not Available",
        "api_error": None,
        "bots_ready": False,
    }

    key = settings.openai_api_key
    if not key or key == "your_openai_api_key_here":
        result["api_error"] = "OPENAI_API_KEY is missing or not set in .env"
        return result

    result["key_loaded"] = True

    if not settings.openai_model:
        result["api_error"] = "OPENAI_MODEL is not set in .env"
        return result

    if _OpenAIClass is None:
        result["api_error"] = _openai_import_error
        return result

    try:
        _client = _OpenAIClass(api_key=key)
    except Exception as e:
        result["api_error"] = f"Failed to create OpenAI client: {e}"
        return result

    try:
        _client.chat.completions.create(
            model=settings.openai_model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=5,
        )
        _api_working = True
        result["api_status"] = "Working"
        result["bots_ready"] = True
    except Exception as e:
        err_msg = str(e)
        if key in err_msg:
            err_msg = err_msg.replace(key, "sk-***")
        result["api_error"] = err_msg
        result["api_status"] = "Failed"

    return result


def print_startup_banner(status: Dict[str, Any]):
    """Print clean status banner to terminal."""
    ok = "✓"
    fail = "✗"
    line = "=" * 54

    # Log prompt system info
    from .prompt_loader import get_supported_categories
    categories = get_supported_categories()

    print(f"\n{line}")
    print("        AI BOT SYSTEM INITIALIZATION")
    print(line)
    print()
    print(f"  {ok} Environment: Loaded")
    print(f"  {ok} Prompt System: Master prompts for {', '.join(categories)}")

    if status["key_loaded"]:
        print(f"  {ok} OpenAI API Key: Initialized")
    else:
        print(f"  {fail} OpenAI API Key: Not Found")

    print(f"  {ok if status['key_loaded'] else fail} Model: {status['model']}")

    if status["api_status"] == "Working":
        print(f"  {ok} OpenAI API Status: Working")
    else:
        print(f"  {fail} OpenAI API Status: {status['api_status']}")

    print()

    if status["bots_ready"]:
        for cat in categories:
            print(f"  {ok} {cat.title()} Master Prompt: Ready")
    else:
        for cat in categories:
            print(f"  {fail} {cat.title()} Master Prompt: Fallback Mode")

    print()

    if status["api_error"]:
        print(f"  Reason: {status['api_error']}")
        print()
        if not status["key_loaded"]:
            print("  Please configure OPENAI_API_KEY in the backend .env file.")
        else:
            print("  Please check:")
            print("  - API key validity")
            print("  - Model name (OPENAI_MODEL)")
            print("  - Internet connection")
            print("  - OpenAI account/billing status")
        print()

    print(line)
    if status["bots_ready"]:
        print("  Status: Working")
        print("  Feel free to chat.")
    else:
        print("  Status: Degraded — Bots using template responses")
        print("  Configure OpenAI to enable AI-powered responses.")
    print(f"{line}\n")
