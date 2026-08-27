# WhatsApp-Style AI Bot Backend

Full-stack WhatsApp clone with AI-powered chatbots, now with OpenAI integration.

## Architecture

```
React Frontend
      ↓
FastAPI Backend
      ↓
Bot Service (intent detection + business logic)
      ↓
Context / Memory
      ↓
Business Logic / Database (source of truth)
      ↓
OpenAI Service (natural language generation)
      ↓
Configured OpenAI Model
      ↓
Natural Response
      ↓
React Chat UI
```

OpenAI is used for natural-language AI processing and response generation.
The FastAPI backend and database remain the **source of truth** for all application data
(prices, orders, memberships, stock, user info). OpenAI NEVER invents this data.

## Quick Start

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
DATABASE_URL=sqlite:///./app.db
SECRET_KEY=your_secret_key
FRONTEND_URL=http://localhost:5173
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

### 3. Initialize & Seed Database

```bash
python seed.py
```

### 4. Run the Server

```bash
uvicorn app.main:app --reload --port 8000
```

---

## OpenAI API Setup

### Getting an API Key

1. Go to [platform.openai.com](https://platform.openai.com)
2. Create an account or sign in
3. Navigate to API Keys
4. Create a new secret key
5. Copy the key

### Configuration

Open `backend/.env` and set:

```env
OPENAI_API_KEY=sk-your-actual-key-here
OPENAI_MODEL=gpt-4o-mini
```

### Model Configuration

The model is configured through `OPENAI_MODEL` in `.env`.
This allows changing models **without modifying any code**.

Examples:
```env
OPENAI_MODEL=gpt-4o-mini
OPENAI_MODEL=gpt-4o
OPENAI_MODEL=gpt-4-turbo
```

Simply change the value and restart the server.

### Startup Status

When the backend starts, the terminal displays a clear initialization banner
showing the real-time status of the OpenAI integration:

**Working (API key valid, model reachable):**
```
======================================================
        AI BOT SYSTEM INITIALIZATION
======================================================

  ✓ Environment: Loaded
  ✓ OpenAI API Key: Initialized
  ✓ Model: gpt-4o-mini
  ✓ OpenAI API Status: Working

  ✓ Gym Assistant: Ready
  ✓ Restaurant Assistant: Ready
  ✓ Grocery Assistant: Ready

======================================================
  Status: Working
  Feel free to chat.
======================================================
```

**Key missing:**
```
======================================================
        AI BOT SYSTEM INITIALIZATION
======================================================

  ✓ Environment: Loaded
  ✗ OpenAI API Key: Not Found
  ✗ Model: gpt-4o-mini
  ✗ OpenAI API Status: Not Available

  ✗ Gym Assistant: Fallback Mode (template responses)
  ✗ Restaurant Assistant: Fallback Mode (template responses)
  ✗ Grocery Assistant: Fallback Mode (template responses)

  Reason: OPENAI_API_KEY is missing or not set in .env

  Please configure OPENAI_API_KEY in the backend .env file.

======================================================
  Status: Degraded — Bots using template responses
  Configure OpenAI to enable AI-powered responses.
======================================================
```

- **Initialized** — API key loaded from `.env` successfully
- **Working** — A real lightweight OpenAI API call succeeded
- **Failed** — Credentials, model, network, or API could not be verified
- **Fallback Mode** — Bots use built-in template responses (app still works)

The actual API key is **never** printed to the terminal.

### Fallback Behavior

If `OPENAI_API_KEY` is not set or is invalid, the bots automatically
fall back to built-in template responses. The application remains
fully functional without OpenAI — AI just makes responses more natural.

### Bot Personalities

All three bots use the **same API key and model**:

| Bot | Role |
|-----|------|
| 🏋️ Gym Assistant | Fitness advisor, membership management |
| 🍽️ Restaurant Assistant | Indian food expert, order management |
| 🛒 Grocery Assistant | Shopping companion, cart management |

Their behavior is differentiated using separate system prompts.

---

## Security

- ⛔ **NEVER** commit `.env` to Git
- ⛔ **NEVER** put `OPENAI_API_KEY` in frontend code
- ⛔ **NEVER** send API keys from browser to backend
- ✅ `.env` is in `.gitignore`
- ✅ Use `.env.example` as the safe template
- ✅ Only the FastAPI backend communicates with OpenAI
- ✅ The React frontend calls FastAPI, never OpenAI directly

---

## API Documentation

Visit `http://localhost:8000/docs` for Swagger docs.

## Default Vendor Credentials

Login via the **🏢 Vendor Portal** button on the login page.

### New Vendor Portal (Email login)

| Business | Email | Password | Category |
|----------|-------|----------|----------|
| FitLife Gym | gym@vendor.com | Vendor@123 | Gym |
| Tasty Bites | restaurant@vendor.com | Vendor@123 | Restaurant |
| FreshMart | grocery@vendor.com | Vendor@123 | Grocery |

### Legacy Order Management Panel (Username login)

| Vendor | Username | Password |
|--------|----------|----------|
| Gym | gym_vendor | Vendor@123 |
| Restaurant | restaurant_vendor | Vendor@123 |
| Grocery | grocery_vendor | Vendor@123 |

> **Note:** New vendors should register through the Vendor Portal.
> The legacy credentials above are for backward compatibility with the order management panel.

---

## Vendor Portal Features

### Registration
Register a new vendor business at the Vendor Portal with:
- Business Name, Owner Name, Email, Password
- Category (Gym / Restaurant / Grocery)
- Phone, Location

### Bot Management
After login, vendors can:
1. **Create Bot** — Name, description, greeting, tone (starts as Draft)
2. **Deploy Bot** — Changes status from Draft → Active (visible to users)
3. **Deactivate Bot** — Removes bot from user discovery
4. **Manage Orders** — View and manage incoming orders

### Bot Lifecycle
```
Create → DRAFT → Deploy → ACTIVE → Deactivate → INACTIVE → Re-deploy → ACTIVE
```

Only **ACTIVE** bots appear in user search/discovery.
