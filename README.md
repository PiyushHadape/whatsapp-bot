# WhatsApp-Style AI Bot Application

A full-stack WhatsApp clone with AI-powered chatbots. Built with React, FastAPI, and local NLP (no OpenAI).

![WhatsApp Clone](https://img.shields.io/badge/WhatsApp-Clone-25D366?style=for-the-badge&logo=whatsapp)
![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?style=for-the-badge&logo=fastapi)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python)

## ✨ Features

### Frontend (React + Vite + Tailwind)
- 📱 **WhatsApp Web UI** - Pixel-perfect clone of WhatsApp Web
- 🔐 **Authentication** - Login & Registration with validation
- 💬 **Real-time Chat** - Smooth messaging experience
- 📱 **Responsive** - Works on desktop, tablet, and mobile
- 🎨 **Dark Theme** - Beautiful WhatsApp-style dark mode

### Backend (FastAPI + SQLAlchemy)
- 🤖 **Three AI Bots** - Gym, Restaurant, and Grocery assistants
- 🧠 **Local NLP** - Intent detection using scikit-learn & fuzzy matching
- 💾 **Chat Persistence** - All messages saved in database
- 🔒 **Secure Auth** - bcrypt password hashing
- 📊 **Business Logic** - Real operations (orders, memberships, etc.)

### AI Capabilities
- 🎯 **Intent Detection** - TF-IDF + fuzzy matching
- 🔍 **Entity Extraction** - Quantities, dates, products
- 🧠 **Context Memory** - Remembers conversation flow
- 📝 **User Memory** - Stores preferences and history

## 🚀 Quick Start

### Prerequisites
- Node.js 18+
- Python 3.10+
- pip

### 1. Clone & Install Frontend
```bash
npm install
```

### 2. Install Backend
```bash
cd backend
pip install -r requirements.txt
```

### 3. Create .env file (if not exists)
```bash
cd backend
cp .env.example .env
```

### 4. Initialize Database with Seed Data
```bash
cd backend
python seed.py
```

This creates the SQLite database and populates it with:
- Gym membership plans & trainers
- Restaurant menu items
- Grocery products

### 5. Start Backend Server
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

The backend API will be available at `http://localhost:8000`
- API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

### 5. Start Frontend (separate terminal)
```bash
npm run dev
```

### 6. Open the App
Visit `http://localhost:5173`

## 📖 Usage Guide

### Creating an Account
1. Click "Create one" on the login page
2. Enter username, email, and password
3. Password must have:
   - At least 8 characters
   - 1 uppercase letter
   - 1 lowercase letter
   - 1 number
4. Click "Create Account"

### Chatting with Bots

#### 🏋️ Gym Bot
```
"I want to join the gym"
"Show membership plans"
"Monthly plan please"  
"What's my membership status?"
"Create a workout plan"
"I need a personal trainer"
"What are the gym timings?"
```

#### 🍽️ Restaurant Bot
```
"Show me the menu"
"What vegetarian options do you have?"
"I want to order 2 pizzas"
"Book a table for 4 tomorrow at 7pm"
"Where is my order?"
"Cancel my order"
```

#### 🛒 Grocery Bot
```
"Do you have rice?"
"Add 2kg rice to my cart"
"Show my cart"
"Remove milk from cart"
"Place my order"
"Repeat my last order"
```

## 🏗️ Architecture

### Frontend Structure
```
src/
├── components/
│   └── Loading.tsx
├── context/
│   └── AuthContext.tsx
├── pages/
│   ├── Login.tsx
│   ├── Register.tsx
│   └── Chat.tsx
├── services/
│   └── api.ts
├── types/
│   └── index.ts
└── App.tsx
```

### Backend Structure
```
backend/
├── app/
│   ├── main.py              # FastAPI app
│   ├── config.py            # Settings
│   ├── database.py          # SQLAlchemy
│   ├── models/              # DB models
│   ├── schemas/             # Pydantic schemas
│   ├── routers/             # API endpoints
│   ├── services/            # Business logic
│   ├── ai/                  # NLP engine
│   │   ├── intent_engine.py
│   │   ├── entity_extractor.py
│   │   ├── context_manager.py
│   │   └── training_data/
│   └── bots/                # Bot implementations
├── seed.py                  # Database seeder
└── requirements.txt
```

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/auth/me` | Get current user |

### Conversations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/conversations` | List all conversations |
| POST | `/api/conversations` | Create conversation |
| GET | `/api/conversations/{id}` | Get conversation |
| DELETE | `/api/conversations/{id}` | Delete conversation |

### Bots
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/bots/gym/message` | Send to Gym Bot |
| POST | `/api/bots/restaurant/message` | Send to Restaurant Bot |
| POST | `/api/bots/grocery/message` | Send to Grocery Bot |
| GET | `/api/bots/info` | Get bots info |

## 🧠 AI System

### Intent Detection Pipeline
```
User Message
     ↓
Text Preprocessing (lowercase, remove punctuation)
     ↓
TF-IDF Vectorization
     ↓
Cosine Similarity + Fuzzy Matching
     ↓
Intent Classification with Confidence
     ↓
Entity Extraction
     ↓
Context Resolution
     ↓
Business Logic Execution
     ↓
Response Generation
```

### Training Data
Located in `backend/app/ai/training_data/`:
- `gym_intents.json` - Gym-related intents
- `restaurant_intents.json` - Restaurant intents
- `grocery_intents.json` - Grocery intents

## 🔐 Security

- ✅ Password hashing with bcrypt
- ✅ Input validation (frontend + backend)
- ✅ SQL injection protection (SQLAlchemy ORM)
- ✅ CORS configured
- ✅ User data isolation
- ⏳ JWT authentication (ready to implement)

## 📝 Notes

- **No OpenAI**: All AI is local using scikit-learn
- **JWT Ready**: Auth layer is modular for easy JWT integration
- **PostgreSQL Ready**: Just change DATABASE_URL
- **Seed Data**: Run `python seed.py` to populate test data

## 🐛 Troubleshooting

### Backend won't start
```bash
# Make sure you're in the backend directory
cd backend
# Install dependencies
pip install -r requirements.txt
# Run the server
uvicorn app.main:app --reload --port 8000
```

### CORS errors
Make sure the backend is running on port 8000 and frontend on port 5173.

### Database errors
```bash
# Re-initialize the database
cd backend
rm app.db  # Remove old database
python seed.py  # Create fresh database with seed data
```

## 📄 License

MIT License - feel free to use this project for learning!
