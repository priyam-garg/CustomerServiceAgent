"""Escalation logic for detecting when to hand off to humans."""
from typing import Tuple, Optional
from backend.config import ESCALATION_KEYWORDS, CONFIDENCE_THRESHOLD


class EscalationManager:
    """Manage escalation decisions and triggers."""
    
    def __init__(self):
        self.escalation_keywords = [kw.lower() for kw in ESCALATION_KEYWORDS]
        self.confidence_threshold = CONFIDENCE_THRESHOLD
        
        # Frustration indicators
        self.frustration_signals = [
            "this is ridiculous", "not helpful", "useless", "waste of time",
            "frustrated", "angry", "unacceptable", "terrible", "worst",
            "speak to manager", "supervisor", "complaint", "sue", "lawyer"
        ]
        
        # Critical topic keywords (always escalate)
        self.critical_topics = [
            "billing", "refund", "charge", "payment", "invoice",
            "legal", "lawsuit", "attorney", "court",
            "security", "breach", "hack", "compromise", "leak",
            "cancel", "terminate", "close account",
            "urgent", "emergency", "critical", "asap"
        ]
    
    def check_keyword_escalation(self, message: str) -> Tuple[bool, Optional[str]]:
        """Check if message contains escalation keywords."""
        message_lower = message.lower()
        
        # Check critical topics
        for keyword in self.critical_topics:
            if keyword in message_lower:
                return True, f"Critical topic detected: {keyword}"
        
        # Check explicit escalation requests
        for keyword in self.escalation_keywords:
            if keyword in message_lower:
                return True, f"Escalation keyword detected: {keyword}"
        
        return False, None
    
    def check_frustration(self, message: str) -> Tuple[bool, Optional[str]]:
        """Check if customer is showing frustration."""
        message_lower = message.lower()
        
        for signal in self.frustration_signals:
            if signal in message_lower:
                return True, f"Customer frustration detected: {signal}"
        
        # Check for shouting (all caps with >5 words)
        words = message.split()
        caps_words = [w for w in words if w.isupper() and len(w) > 1]
        if len(caps_words) >= 3:
            return True, "Customer appears upset (message contains significant caps)"
        
        return False, None
    
    def check_confidence(self, confidence_score: float) -> Tuple[bool, Optional[str]]:
        """Check if AI confidence is too low."""
        if confidence_score < self.confidence_threshold:
            return True, f"Low confidence response ({confidence_score:.2f} < {self.confidence_threshold})"
        return False, None
    
    def check_no_context(self, retrieved_docs: list) -> Tuple[bool, Optional[str]]:
        """Check if no relevant context was found."""
        if not retrieved_docs:
            return True, "No relevant information found in knowledge base"
        
        # Check if all results have low relevance
        avg_score = sum(d.get('relevance_score', 0) for d in retrieved_docs) / len(retrieved_docs)
        if avg_score < 0.3:
            return True, f"Retrieved context has low relevance (avg score: {avg_score:.2f})"
        
        return False, None
    
    def should_escalate(self, message: str, retrieved_docs: list = None, 
                       confidence_score: float = None) -> Tuple[bool, Optional[str]]:
        """Main method to determine if escalation is needed."""
        
        # Check for keyword-based escalation
        should_escalate, reason = self.check_keyword_escalation(message)
        if should_escalate:
            return True, reason
        
        # Check for frustration
        should_escalate, reason = self.check_frustration(message)
        if should_escalate:
            return True, reason
        
        # Check for no context
        if retrieved_docs is not None:
            should_escalate, reason = self.check_no_context(retrieved_docs)
            if should_escalate:
                return True, reason
        
        # Check confidence
        if confidence_score is not None:
            should_escalate, reason = self.check_confidence(confidence_score)
            if should_escalate:
                return True, reason
        
        return False, None
    
    def get_priority(self, reason: str) -> str:
        """Determine escalation priority based on reason."""
        reason_lower = reason.lower()
        
        if any(kw in reason_lower for kw in ['security', 'breach', 'hack', 'urgent', 'emergency']):
            return "urgent"
        elif any(kw in reason_lower for kw in ['legal', 'lawsuit', 'billing', 'refund']):
            return "high"
        elif any(kw in reason_lower for kw in ['frustration', 'upset', 'angry']):
            return "high"
        else:
            return "normal"


# Singleton instance
escalation_manager = EscalationManager()
