# Customer Support Agent

AI-powered customer support with RAG (Retrieval Augmented Generation), automatic escalation, and feedback collection.

## Features

- 🤖 **AI-Powered Answers** - Uses Gemini API with your documents as knowledge base
- 📄 **Document Training** - Upload PDF, TXT, DOCX files to train the agent
- 🎯 **Smart Escalation** - Auto-escalates complex issues to humans
- ⭐ **Feedback Collection** - Collect ratings and comments after conversations
- 📊 **Analytics Dashboard** - Track conversations, satisfaction, and more

## Quick Start

### 1. Install Dependencies

```bash
cd d:\agent
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and add your Gemini API key:

```bash
copy .env.example .env
```

Edit `.env`:
```
GEMINI_API_KEY=your_api_key_here
BOSS_USERNAME=admin
BOSS_PASSWORD=admin123
```

Get a Gemini API key from: https://aistudio.google.com/apikey

### 3. Run the Application

```bash
uvicorn backend.main:app --reload --port 8000
```

### 4. Access the Application

- **Landing Page**: http://localhost:8000
- **Client Chat**: http://localhost:8000/chat
- **Boss Dashboard**: http://localhost:8000/boss

## Usage

### For Boss (Admin)

1. Login at `/boss` with credentials from `.env`
2. Upload documents (PDF, TXT, DOCX)
3. View escalated tickets and resolve them
4. Monitor analytics and feedback

### For Clients

1. Open `/chat` to start chatting
2. Ask questions - AI answers from your documents
3. Click "Talk to Human" to escalate
4. Rate your experience after resolution

## Project Structure

```
d:\agent\
├── backend/
│   ├── main.py              # FastAPI app
│   ├── config.py            # Configuration
│   ├── database.py          # SQLite setup
│   ├── models.py            # Data models
│   ├── auth.py              # Authentication
│   ├── rag/                 # RAG system
│   │   ├── document_processor.py
│   │   ├── embeddings.py
│   │   └── retriever.py
│   ├── agent/               # AI agent
│   │   ├── support_agent.py
│   │   ├── escalation.py
│   │   └── feedback.py
│   └── routers/             # API routes
│       ├── boss.py
│       └── client.py
├── frontend/
│   ├── index.html           # Landing page
│   ├── boss/                # Admin dashboard
│   └── client/              # Chat interface
├── uploads/                 # Uploaded documents
├── data/                    # Database & vectors
├── requirements.txt
└── .env
```

## API Endpoints

### Boss Endpoints
- `POST /api/boss/login` - Authenticate
- `GET /api/boss/documents` - List documents
- `POST /api/boss/documents/upload` - Upload document
- `GET /api/boss/escalations` - List escalations
- `POST /api/boss/escalations/{id}/resolve` - Resolve escalation
- `GET /api/boss/analytics` - Dashboard stats

### Client Endpoints
- `POST /api/client/chat` - Send message
- `GET /api/client/chat/history` - Get history
- `POST /api/client/escalate` - Request human support
- `POST /api/client/feedback` - Submit feedback

## License

MIT
