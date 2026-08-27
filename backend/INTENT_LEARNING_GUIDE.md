# Intent Learning System Guide

## Architecture

```
Customer Message
      ↓
Language Detection & Normalization
      ↓
IntentLearningEngine.detect_intent()
      ↓
┌─ Vendor-specific MLP model (if exists)
├─ Global MLP model (if exists)  
└─ Legacy TF-IDF/fuzzy fallback
      ↓
Intent + Confidence + Margin
      ↓
Record IntentObservation (every message)
      ↓
Route to handler (action = deterministic, info = AI-optional)
```

## Database Tables

| Table | Purpose |
|---|---|
| `intent_definitions` | Canonical intent tags per bot_type + vendor scope |
| `intent_examples` | Training examples with approval status |
| `intent_observations` | Every customer message recorded |
| `intent_feedback` | Corrections and reviews |
| `intent_model_versions` | Trained model versions with metrics |
| `intent_discovery_candidates` | Clustered unknown messages for review |

## Seed Data Migration

```bash
cd backend
python -m app.ai.intent_learning.migrate_seed_data
```

This imports all patterns from `*_intents.json` files into `intent_definitions` and `intent_examples`. Idempotent — safe to run multiple times.

## Environment Variables

```env
INTENT_LEARNING_ENABLED=true          # Enable observation recording
INTENT_MODEL_DIR=./backend/data/intent_models  # Model artifact storage
INTENT_AUTO_RETRAIN_ENABLED=false     # Background retraining
INTENT_AUTO_ACCEPT_HIGH_CONFIDENCE=false  # Auto-label high-confidence messages
INTENT_PSEUDO_LABEL_MIN_CONFIDENCE=0.95  # Threshold for pseudo-labels
INTENT_MIN_EXAMPLES_PER_INTENT=5      # Min examples to include intent in training
INTENT_VENDOR_MODEL_MIN_EXAMPLES=50   # Min examples for vendor-specific model
OPENAI_FINE_TUNING_ENABLED=false      # OpenAI fine-tuning (disabled by default)
```

## Training a Global Model

```python
from app.ai.intent_learning.trainer import train_model
from app.database import SessionLocal
from app.ai.intent_learning.models import IntentExample

db = SessionLocal()
examples = db.query(IntentExample).filter(
    IntentExample.bot_type == "restaurant",
    IntentExample.vendor_id == None,
    IntentExample.is_approved == True,
    IntentExample.is_active == True,
).all()

data = [{"text": e.text, "intent": e.normalized_text or e.text} for e in examples]
# Need intent tag, not text:
from app.ai.intent_learning.models import IntentDefinition
data = []
for e in examples:
    defn = db.query(IntentDefinition).filter(IntentDefinition.id == e.intent_definition_id).first()
    if defn:
        data.append({"text": e.text, "intent": defn.tag})

result = train_model(data, "restaurant")
print(result["metrics"])
```

## How Feedback Becomes Training Data

1. Every message creates an `IntentObservation` (status=unreviewed)
2. Admin reviews via the review queue endpoint
3. If corrected: creates `IntentFeedback` + new `IntentExample` with corrected intent
4. Only examples with `is_approved=True` are used for training
5. Auto-labeling is disabled by default (`INTENT_AUTO_ACCEPT_HIGH_CONFIDENCE=false`)

## Model Artifacts

Stored at:
```
backend/data/intent_models/
  restaurant/
    global/
      v20240115_120000/
        model.joblib
    vendor_5/
      v20240115_130000/
        model.joblib
```

## Vendor Isolation

- Vendor examples are scoped by `vendor_id`
- Vendor models train from vendor + global examples
- Vendor A cannot access Vendor B's observations, examples, or models
- Global intents have `vendor_id=NULL`

## Rolling Back a Model

Set the current active model's status to `retired` and the previous model's status back to `active` in `intent_model_versions`.

## Privacy

- Observations store raw + normalized text
- No API keys or passwords are stored
- Feedback includes reviewer_user_id for audit
- Discovery candidates store representative examples only
- OpenAI fine-tuning export requires explicit admin action

## Why Auto-Training on Every Message is Disabled

Raw customer messages are not reliable labels. A message might be:
- Misclassified by the current model
- Sarcastic or ambiguous
- In a language the model doesn't handle well
- An adversarial input

Only approved, corrected, or carefully validated pseudo-labels should enter training data.
