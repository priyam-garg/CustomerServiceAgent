# Customer Support Agent - Implementation Plan

A RAG-powered customer support agent with document training, automatic FAQ answering, human escalation, and feedback collection.

## Architecture Overview

```mermaid
graph TB
    subgraph Frontend
        BD[Boss Dashboard]
        CC[Client Chat]
    end
    
    subgraph Backend["Backend (FastAPI)"]
        API[REST API]
        AUTH[Authentication]
    end
    
    subgraph RAG["RAG System"]
        DP[Document Processor]
        VS[Vector Store - ChromaDB]
        EMB[Embeddings]
    end
    
    subgraph AI["AI Engine"]
        GEMINI[Gemini API]
        ESC[Escalation Logic]
        FB[Feedback System]
    end
    
    subgraph Storage
        DB[(SQLite Database)]
        FILES[File Storage]
    end
    
    BD --> API
    CC --> API
    API --> AUTH
    API --> DP
    API --> GEMINI
    DP --> VS
    VS --> EMB
    GEMINI --> ESC
    ESC --> FB
    API --> DB
    DP --> FILES
```

## User Review Required

> [!IMPORTANT]
> **API Key Required**: You'll need a Google Gemini API key. Get one from [Google AI Studio](https://aistudio.google.com/apikey)

> [!NOTE]
> **Technology Choices**:
> - **Backend**: FastAPI (async, modern Python)
> - **Vector DB**: ChromaDB (lightweight, no server needed)
> - **Database**: SQLite (simple, can migrate to PostgreSQL later)
> - **Frontend**: HTML/CSS/JavaScript (no framework, lightweight)

---

## Proposed Changes

### Core Project Structure

```
d:\agent\
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration & environment
│   ├── database.py             # SQLite setup
│   ├── models.py               # SQLAlchemy models
│   ├── auth.py                 # Authentication logic
│   ├── rag/
│   │   ├── document_processor.py   # PDF/TXT parsing
│   │   ├── embeddings.py          # Gemini embeddings
│   │   └── retriever.py           # Vector search
│   ├── agent/
│   │   ├── support_agent.py       # Main AI agent
│   │   ├── escalation.py          # Escalation logic
│   │   └── feedback.py            # Feedback collection
│   └── routers/
│       ├── boss.py               # Boss endpoints
│       └── client.py             # Client endpoints
├── frontend/
│   ├── index.html               # Landing page
│   ├── boss/
│   │   ├── dashboard.html       # Boss dashboard
│   │   └── dashboard.js
│   ├── client/
│   │   ├── chat.html            # Chat interface
│   │   └── chat.js
│   └── styles/
│       └── main.css             # Global styles
├── uploads/                     # Uploaded documents
├── data/                        # ChromaDB & SQLite storage
├── requirements.txt
├── .env.example
└── README.md
```

---

### Backend Components

#### [NEW] [main.py](file:///d:/agent/backend/main.py)
FastAPI application with CORS, static file serving, and router mounting.

#### [NEW] [config.py](file:///d:/agent/backend/config.py)
Environment configuration loading (Gemini API key, paths, settings).

#### [NEW] [database.py](file:///d:/agent/backend/database.py)
SQLite database setup with SQLAlchemy.

#### [NEW] [models.py](file:///d:/agent/backend/models.py)
Data models:
- **User**: Boss/Client accounts
- **Document**: Uploaded training documents
- **Conversation**: Chat history
- **Message**: Individual messages
- **Escalation**: Escalated tickets
- **Feedback**: Customer feedback

#### [NEW] [auth.py](file:///d:/agent/backend/auth.py)
Simple token-based authentication for Boss vs Client roles.

---

### RAG System

#### [NEW] [document_processor.py](file:///d:/agent/backend/rag/document_processor.py)
- Parse PDF, TXT, DOCX files
- Chunk documents into smaller pieces
- Extract metadata

#### [NEW] [embeddings.py](file:///d:/agent/backend/rag/embeddings.py)
- Generate embeddings using Gemini `text-embedding-004` model
- Store embeddings in ChromaDB

#### [NEW] [retriever.py](file:///d:/agent/backend/rag/retriever.py)
- Semantic search on user queries
- Return top-k relevant document chunks

---

### AI Agent

#### [NEW] [support_agent.py](file:///d:/agent/backend/agent/support_agent.py)
- Query Gemini with context from RAG
- Generate helpful responses
- Detect when escalation is needed

#### [NEW] [escalation.py](file:///d:/agent/backend/agent/escalation.py)
Escalation triggers:
- Low confidence responses
- Customer frustration signals
- Explicit escalation requests
- Complex multi-step issues

#### [NEW] [feedback.py](file:///d:/agent/backend/agent/feedback.py)
- Collect ratings (1-5 stars)
- Collect text feedback
- Store for analytics

---

### API Endpoints

#### [NEW] [boss.py](file:///d:/agent/backend/routers/boss.py)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/boss/login` | POST | Boss authentication |
| `/boss/documents` | GET | List uploaded documents |
| `/boss/documents/upload` | POST | Upload new document |
| `/boss/documents/{id}` | DELETE | Remove document |
| `/boss/escalations` | GET | View escalated tickets |
| `/boss/escalations/{id}/resolve` | POST | Resolve escalation |
| `/boss/analytics` | GET | Dashboard analytics |
| `/boss/feedback` | GET | View all feedback |

#### [NEW] [client.py](file:///d:/agent/backend/routers/client.py)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/client/chat` | POST | Send message, get AI response |
| `/client/chat/history` | GET | Get conversation history |
| `/client/escalate` | POST | Request human support |
| `/client/feedback` | POST | Submit feedback |

---

### Frontend

#### [NEW] [dashboard.html](file:///d:/agent/frontend/boss/dashboard.html)
Boss dashboard with:
- Document upload/management
- Escalation queue
- Analytics overview
- Feedback viewer

#### [NEW] [chat.html](file:///d:/agent/frontend/client/chat.html)
Client chat interface with:
- Modern chat UI
- Message history
- Escalation button
- Feedback modal after resolution

#### [NEW] [main.css](file:///d:/agent/frontend/styles/main.css)
Premium dark theme with:
- Glassmorphism effects
- Smooth animations
- Responsive design

---

### Configuration

#### [NEW] [requirements.txt](file:///d:/agent/requirements.txt)
```
fastapi
uvicorn[standard]
python-multipart
google-generativeai
chromadb
PyPDF2
python-docx
sqlalchemy
python-dotenv
pydantic
aiofiles
```

#### [NEW] [.env.example](file:///d:/agent/.env.example)
```
GEMINI_API_KEY=your_api_key_here
BOSS_PASSWORD=admin123
```

---

## Verification Plan

### Automated Tests

1. **Backend API Tests**
   ```bash
   cd d:\agent
   python -m pytest tests/ -v
   ```

2. **RAG System Test**
   ```bash
   python -c "from backend.rag.retriever import test_retrieval; test_retrieval()"
   ```

### Manual Verification

1. **Start the Server**
   ```bash
   cd d:\agent
   uvicorn backend.main:app --reload --port 8000
   ```

2. **Boss Flow**
   - Open `http://localhost:8000/boss/dashboard.html`
   - Login with boss credentials
   - Upload a sample FAQ document
   - Verify document appears in list

3. **Client Flow**
   - Open `http://localhost:8000/client/chat.html`
   - Ask a question related to uploaded document
   - Verify AI responds with relevant answer
   - Request escalation → verify it appears in boss dashboard
   - Submit feedback after conversation

4. **Escalation Test**
   - As client, ask something the AI can't answer
   - Verify automatic escalation triggers
   - As boss, resolve the escalation
   - Verify client sees resolution

---

## Key Features Summary

| Feature | Description |
|---------|-------------|
| **RAG-Powered Answers** | Documents are embedded and used as context for answers |
| **Smart Escalation** | Auto-escalates when confidence is low or customer frustrated |
| **Role-Based Access** | Boss manages docs/escalations, Client chats |
| **Feedback Collection** | Star ratings + text feedback after each conversation |
| **Analytics Dashboard** | Track common questions, resolution times, satisfaction |
