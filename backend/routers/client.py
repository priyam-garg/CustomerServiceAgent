"""Client (Customer) API endpoints."""
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database import get_db
from backend.models import Conversation, Message, Escalation, Feedback
from backend.agent.support_agent import support_agent
from backend.agent.escalation import escalation_manager
from backend.agent.feedback import feedback_manager

router = APIRouter(prefix="/client", tags=["Client"])


# Request/Response Models
class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    escalated: bool
    ask_feedback: bool


class MessageResponse(BaseModel):
    role: str
    content: str
    created_at: str


class FeedbackRequest(BaseModel):
    session_id: str
    rating: int  # 1-5
    comment: Optional[str] = None


class EscalateRequest(BaseModel):
    session_id: str
    reason: Optional[str] = None


# Helper functions
def get_or_create_conversation(
    db: Session, 
    session_id: str,
    customer_name: str = None,
    customer_email: str = None
) -> Conversation:
    """Get existing or create new conversation."""
    conversation = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).first()
    
    if not conversation:
        conversation = Conversation(
            session_id=session_id,
            customer_name=customer_name,
            customer_email=customer_email
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    return conversation


# Endpoints
@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """Send a message and get AI response."""
    # Generate session ID if not provided
    session_id = request.session_id or str(uuid.uuid4())
    
    # Get or create conversation
    conversation = get_or_create_conversation(
        db, session_id, 
        request.customer_name, 
        request.customer_email
    )
    
    # Check if conversation is already escalated
    if conversation.is_escalated:
        return ChatResponse(
            session_id=session_id,
            response="This conversation has been escalated to our support team. A human agent will assist you shortly.",
            escalated=True,
            ask_feedback=False
        )
    
    # Process message through AI agent
    result = support_agent.process_message(session_id, request.message)
    
    # Save user message
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.message
    )
    db.add(user_message)
    
    # Save assistant response
    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=result['response'],
        confidence_score=result.get('confidence')
    )
    db.add(assistant_message)
    
    # Handle escalation
    if result.get('escalated'):
        conversation.is_escalated = True
        
        # Create escalation record
        escalation = Escalation(
            conversation_id=conversation.id,
            reason=result.get('escalation_reason', 'Escalation requested'),
            priority=result.get('priority', 'normal')
        )
        db.add(escalation)
    
    db.commit()
    
    # Determine if we should ask for feedback
    ask_feedback = False
    if conversation.is_resolved or result.get('escalated'):
        # Check if feedback already exists
        existing_feedback = db.query(Feedback).filter(
            Feedback.conversation_id == conversation.id
        ).first()
        ask_feedback = existing_feedback is None
    
    return ChatResponse(
        session_id=session_id,
        response=result['response'],
        escalated=result.get('escalated', False),
        ask_feedback=ask_feedback
    )


@router.get("/chat/history")
async def get_chat_history(
    session_id: str,
    db: Session = Depends(get_db)
) -> List[MessageResponse]:
    """Get conversation history."""
    conversation = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).first()
    
    if not conversation:
        return []
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at).all()
    
    return [
        MessageResponse(
            role=msg.role,
            content=msg.content,
            created_at=msg.created_at.isoformat()
        )
        for msg in messages
    ]


@router.post("/escalate")
async def request_escalation(
    request: EscalateRequest,
    db: Session = Depends(get_db)
):
    """Manually request human support."""
    conversation = db.query(Conversation).filter(
        Conversation.session_id == request.session_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    if conversation.is_escalated:
        return {"message": "This conversation is already escalated"}
    
    # Mark as escalated
    conversation.is_escalated = True
    
    # Create escalation record
    escalation = Escalation(
        conversation_id=conversation.id,
        reason=request.reason or "Customer requested human support",
        priority="normal"
    )
    db.add(escalation)
    db.commit()
    
    return {
        "message": "Your request has been escalated to our support team. You will be contacted shortly.",
        "escalation_id": escalation.id
    }


@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db)
):
    """Submit feedback for a conversation."""
    conversation = db.query(Conversation).filter(
        Conversation.session_id == request.session_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Check for existing feedback
    existing = db.query(Feedback).filter(
        Feedback.conversation_id == conversation.id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Feedback already submitted")
    
    # Validate rating
    if request.rating < 1 or request.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    # Create feedback
    feedback = feedback_manager.create_feedback(
        db, conversation.id, request.rating, request.comment
    )
    
    # Mark conversation as resolved
    conversation.is_resolved = True
    conversation.ended_at = datetime.utcnow()
    db.commit()
    
    return {
        "message": "Thank you for your feedback!",
        "feedback_id": feedback.id
    }


@router.post("/end-session")
async def end_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """End a chat session."""
    conversation = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).first()
    
    if conversation:
        conversation.ended_at = datetime.utcnow()
        db.commit()
    
    # Clear agent memory
    support_agent.clear_session(session_id)
    
    return {"message": "Session ended"}
