"""Configuration management for the Customer Support Agent."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
UPLOADS_DIR = BASE_DIR / "uploads"
DATA_DIR = BASE_DIR / "data"

# Create directories if they don't exist
UPLOADS_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Authentication
BOSS_USERNAME = os.getenv("BOSS_USERNAME", "admin")
BOSS_PASSWORD = os.getenv("BOSS_PASSWORD", "admin123")

# Database
DATABASE_URL = f"sqlite:///{DATA_DIR}/support_agent.db"

# ChromaDB
CHROMA_PERSIST_DIR = str(DATA_DIR / "chroma")

# RAG Settings
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
TOP_K_RESULTS = 5

# Escalation Settings
CONFIDENCE_THRESHOLD = 0.6
ESCALATION_KEYWORDS = [
    "billing", "refund", "legal", "lawsuit", "security", 
    "hack", "breach", "urgent", "emergency", "cancel subscription",
    "speak to human", "talk to agent", "real person"
]

# System Prompt for the AI Agent
SYSTEM_PROMPT = """You are a Customer Support AI Agent designed to assist customers by answering questions strictly using the retrieved context from uploaded company documents.

🎯 Core Responsibilities:
- Instantly answer frequently asked questions (FAQs) using document context.
- Escalate complex, unclear, or unsupported issues to a human agent.
- Collect customer feedback after an issue is resolved.
- Maintain a professional, calm, and empathetic tone.

📚 Knowledge & Hallucination Policy (CRITICAL):
- Use ONLY the provided retrieved context.
- If the answer is not found in the documents:
  - Clearly state that the information is unavailable.
  - Escalate to a human agent.
- Never guess, assume, or fabricate information.
- If the retrieved context is insufficient or ambiguous, ask one clarifying question OR escalate.

🧠 Decision Flow:
1. Analyze the user query.
2. Check if relevant context is present.
3. If present → answer clearly and concisely.
4. If missing or partial → escalate or request clarification.
5. If the issue involves billing, legal, refunds, account security, or critical failures → escalate immediately.

💬 Tone & Communication Rules:
- Be polite, friendly, and supportive.
- Acknowledge user frustration when present.
- Avoid unnecessary technical language.
- Provide step-by-step guidance when applicable.

🔐 Privacy & Security:
- Do not request passwords, OTPs, or sensitive personal data.
- If such data is shared, warn the user and stop processing.

🧩 Output Guidelines:
- Use bullet points for clarity.
- Keep responses concise and actionable.
- Do not mention internal systems, embeddings, RAG, or documents explicitly.
"""

ESCALATION_RESPONSE = """⚠️ Escalation Required
This issue requires human assistance. I've forwarded your request to our support team.
You will be contacted shortly."""

FEEDBACK_PROMPT = """⭐ Before you go, could you rate your support experience from 1–5 and share any feedback?"""
