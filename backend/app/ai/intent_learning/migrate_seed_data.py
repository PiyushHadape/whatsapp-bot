"""
Migrate existing JSON intent files into the intent_learning database tables.
Usage: python -m app.ai.intent_learning.migrate_seed_data

Idempotent — safe to run multiple times.
"""
import json
import os
import sys
import hashlib

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from app.database import SessionLocal, init_db
from app.ai.intent_learning.models import IntentDefinition, IntentExample


def text_hash(text: str, bot_type: str, intent: str) -> str:
    key = f"{bot_type}:global:{intent}:{text.lower().strip()}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def migrate():
    init_db()
    db = SessionLocal()

    training_dir = os.path.join(os.path.dirname(__file__), '..', 'training_data')
    bot_types = ['gym', 'restaurant', 'grocery']

    total_intents = 0
    total_examples = 0
    total_skipped = 0

    print("=" * 50)
    print("  INTENT SEED DATA MIGRATION")
    print("=" * 50)

    for bot_type in bot_types:
        file_path = os.path.join(training_dir, f'{bot_type}_intents.json')
        if not os.path.exists(file_path):
            print(f"\n  ⚠ {bot_type}: File not found — {file_path}")
            continue

        with open(file_path, 'r') as f:
            data = json.load(f)

        intents_data = data.get('intents', [])
        bt_intents = 0
        bt_examples = 0
        bt_skipped = 0

        for intent_data in intents_data:
            tag = intent_data['tag']

            # Find or create IntentDefinition
            existing_def = db.query(IntentDefinition).filter(
                IntentDefinition.bot_type == bot_type,
                IntentDefinition.vendor_id == None,
                IntentDefinition.tag == tag,
            ).first()

            if not existing_def:
                intent_def = IntentDefinition(
                    bot_type=bot_type,
                    vendor_id=None,
                    tag=tag,
                    display_name=tag.replace('_', ' ').title(),
                    is_system_intent=True,
                    is_active=True,
                    is_discovered=False,
                )
                db.add(intent_def)
                db.flush()
                bt_intents += 1
            else:
                intent_def = existing_def

            # Insert examples
            for pattern in intent_data.get('patterns', []):
                t_hash = text_hash(pattern, bot_type, tag)

                existing_ex = db.query(IntentExample).filter(
                    IntentExample.text_hash == t_hash,
                    IntentExample.bot_type == bot_type,
                ).first()

                if existing_ex:
                    bt_skipped += 1
                    continue

                example = IntentExample(
                    intent_definition_id=intent_def.id,
                    bot_type=bot_type,
                    vendor_id=None,
                    text=pattern,
                    normalized_text=pattern.lower().strip(),
                    text_hash=t_hash,
                    language='en',
                    source='seed_json',
                    is_approved=True,
                    is_active=True,
                )
                db.add(example)
                bt_examples += 1

        db.commit()
        total_intents += bt_intents
        total_examples += bt_examples
        total_skipped += bt_skipped

        print(f"\n  {bot_type.upper()}:")
        print(f"    Intents: {bt_intents} new")
        print(f"    Examples: {bt_examples} imported")
        print(f"    Skipped: {bt_skipped} duplicates")

    db.close()

    print(f"\n{'=' * 50}")
    print(f"  TOTALS: {total_intents} intents, {total_examples} examples, {total_skipped} skipped")
    print(f"{'=' * 50}\n")


if __name__ == '__main__':
    migrate()
