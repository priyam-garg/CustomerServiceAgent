"""Boss (Admin) API endpoints."""
import os
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database import get_db
from backend.models import Document, Escalation, Conversation
from backend.auth import verify_boss_login, get_current_boss, revoke_token
from backend.rag.document_processor import document_processor
from backend.rag.retriever import retriever
from backend.agent.feedback import feedback_manager
from backend.config import UPLOADS_DIR

router = APIRouter(prefix="/boss", tags=["Boss"])


# Request/Response Models
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str


class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_name: str
    file_type: str
    file_size: int
    chunk_count: int
    uploaded_at: str
    is_active: bool


class EscalationResponse(BaseModel):
    id: int
    conversation_id: int
    reason: str
    priority: str
    status: str
    created_at: str
    resolved_at: Optional[str] = None
    resolution_notes: Optional[str] = None


class ResolveRequest(BaseModel):
    resolution_notes: str


# Endpoints
@router.post("/login", response_model=LoginResponse)
async def boss_login(request: LoginRequest):
    """Authenticate boss user."""
    token = verify_boss_login(request.username, request.password)
    
    if not token:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    return LoginResponse(token=token, username=request.username)


@router.post("/logout")
async def boss_logout(boss: dict = Depends(get_current_boss)):
    """Logout and revoke token."""
    return {"message": "Logged out successfully"}


@router.get("/documents", response_model=List[DocumentResponse])
async def list_documents(
    db: Session = Depends(get_db),
    boss: dict = Depends(get_current_boss)
):
    """List all uploaded documents."""
    documents = db.query(Document).filter(Document.is_active == True).all()
    
    return [
        DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            original_name=doc.original_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            chunk_count=doc.chunk_count,
            uploaded_at=doc.uploaded_at.isoformat(),
            is_active=doc.is_active
        )
        for doc in documents
    ]


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    boss: dict = Depends(get_current_boss)
):
    """Upload a new document to the knowledge base."""
    # Validate file type
    if not document_processor.is_supported(file.filename):
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file type. Supported: PDF, TXT, DOCX"
        )
    
    # Generate unique filename
    ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = UPLOADS_DIR / unique_filename
    
    # Save file
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)
    
    try:
        # Process document
        result = document_processor.process_document(str(file_path))
        
        # Add to vector store
        doc_id = str(uuid.uuid4())
        chunk_count = retriever.add_document(
            doc_id, 
            result['chunks'],
            {"filename": file.filename}
        )
        
        # Save to database
        document = Document(
            filename=unique_filename,
            original_name=file.filename,
            file_type=ext.lower().replace('.', ''),
            file_size=len(content),
            chunk_count=chunk_count
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        return {
            "message": "Document uploaded successfully",
            "document_id": document.id,
            "chunks_created": chunk_count,
            "total_characters": result['total_chars']
        }
        
    except Exception as e:
        # Clean up on failure
        if file_path.exists():
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    boss: dict = Depends(get_current_boss)
):
    """Delete a document from the knowledge base."""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Remove from vector store
    retriever.delete_document(str(document.id))
    
    # Mark as inactive
    document.is_active = False
    db.commit()
    
    # Delete file
    file_path = UPLOADS_DIR / document.filename
    if file_path.exists():
        os.remove(file_path)
    
    return {"message": "Document deleted successfully"}


@router.get("/escalations", response_model=List[EscalationResponse])
async def list_escalations(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    boss: dict = Depends(get_current_boss)
):
    """List escalated tickets."""
    query = db.query(Escalation)
    
    if status:
        query = query.filter(Escalation.status == status)
    
    escalations = query.order_by(Escalation.created_at.desc()).all()
    
    return [
        EscalationResponse(
            id=esc.id,
            conversation_id=esc.conversation_id,
            reason=esc.reason,
            priority=esc.priority,
            status=esc.status,
            created_at=esc.created_at.isoformat(),
            resolved_at=esc.resolved_at.isoformat() if esc.resolved_at else None,
            resolution_notes=esc.resolution_notes
        )
        for esc in escalations
    ]


@router.post("/escalations/{escalation_id}/resolve")
async def resolve_escalation(
    escalation_id: int,
    request: ResolveRequest,
    db: Session = Depends(get_db),
    boss: dict = Depends(get_current_boss)
):
    """Resolve an escalated ticket."""
    escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
    
    if not escalation:
        raise HTTPException(status_code=404, detail="Escalation not found")
    
    escalation.status = "resolved"
    escalation.resolution_notes = request.resolution_notes
    escalation.resolved_at = datetime.utcnow()
    
    # Also mark conversation as resolved
    if escalation.conversation:
        escalation.conversation.is_resolved = True
    
    db.commit()
    
    return {"message": "Escalation resolved successfully"}


@router.get("/analytics")
async def get_analytics(
    db: Session = Depends(get_db),
    boss: dict = Depends(get_current_boss)
):
    """Get dashboard analytics."""
    # Document stats
    total_docs = db.query(Document).filter(Document.is_active == True).count()
    rag_stats = retriever.get_stats()
    
    # Conversation stats
    total_conversations = db.query(Conversation).count()
    resolved_conversations = db.query(Conversation).filter(
        Conversation.is_resolved == True
    ).count()
    
    # Escalation stats
    pending_escalations = db.query(Escalation).filter(
        Escalation.status == "pending"
    ).count()
    total_escalations = db.query(Escalation).count()
    
    # Feedback analytics
    feedback_analytics = feedback_manager.get_analytics(db)
    
    return {
        "documents": {
            "total": total_docs,
            "total_chunks": rag_stats['total_chunks']
        },
        "conversations": {
            "total": total_conversations,
            "resolved": resolved_conversations,
            "resolution_rate": round(
                (resolved_conversations / total_conversations * 100) 
                if total_conversations > 0 else 0, 1
            )
        },
        "escalations": {
            "pending": pending_escalations,
            "total": total_escalations
        },
        "feedback": feedback_analytics
    }


@router.get("/feedback")
async def get_feedback(
    limit: int = 20,
    db: Session = Depends(get_db),
    boss: dict = Depends(get_current_boss)
):
    """Get recent customer feedback."""
    return {
        "recent": feedback_manager.get_recent_feedback(db, limit),
        "negative": feedback_manager.get_negative_feedback(db)
    }
