"""Feedback collection and analysis."""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.models import Feedback, Conversation


class FeedbackManager:
    """Manage customer feedback collection and analysis."""
    
    def __init__(self):
        self.rating_labels = {
            1: "Very Dissatisfied",
            2: "Dissatisfied", 
            3: "Neutral",
            4: "Satisfied",
            5: "Very Satisfied"
        }
    
    def create_feedback(self, db: Session, conversation_id: int, 
                       rating: int, comment: str = None) -> Feedback:
        """Store customer feedback."""
        # Validate rating
        if rating < 1 or rating > 5:
            raise ValueError("Rating must be between 1 and 5")
        
        feedback = Feedback(
            conversation_id=conversation_id,
            rating=rating,
            comment=comment
        )
        
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        
        return feedback
    
    def get_analytics(self, db: Session, days: int = 30) -> Dict[str, Any]:
        """Get feedback analytics for the specified period."""
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get all feedback in period
        feedbacks = db.query(Feedback).filter(
            Feedback.created_at >= since
        ).all()
        
        if not feedbacks:
            return {
                "period_days": days,
                "total_feedback": 0,
                "average_rating": 0,
                "rating_distribution": {1: 0, 2: 0, 3: 0, 4: 0, 5: 0},
                "satisfaction_rate": 0
            }
        
        # Calculate metrics
        ratings = [f.rating for f in feedbacks]
        avg_rating = sum(ratings) / len(ratings)
        
        # Rating distribution
        distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for rating in ratings:
            distribution[rating] += 1
        
        # Satisfaction rate (4 or 5 stars)
        satisfied = sum(1 for r in ratings if r >= 4)
        satisfaction_rate = (satisfied / len(ratings)) * 100
        
        return {
            "period_days": days,
            "total_feedback": len(feedbacks),
            "average_rating": round(avg_rating, 2),
            "rating_distribution": distribution,
            "satisfaction_rate": round(satisfaction_rate, 1)
        }
    
    def get_recent_feedback(self, db: Session, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent feedback entries."""
        feedbacks = db.query(Feedback).order_by(
            Feedback.created_at.desc()
        ).limit(limit).all()
        
        result = []
        for fb in feedbacks:
            result.append({
                "id": fb.id,
                "rating": fb.rating,
                "rating_label": self.rating_labels.get(fb.rating, "Unknown"),
                "comment": fb.comment,
                "created_at": fb.created_at.isoformat(),
                "conversation_id": fb.conversation_id
            })
        
        return result
    
    def get_negative_feedback(self, db: Session, limit: int = 20) -> List[Dict[str, Any]]:
        """Get negative feedback (1-2 stars) for review."""
        feedbacks = db.query(Feedback).filter(
            Feedback.rating <= 2
        ).order_by(Feedback.created_at.desc()).limit(limit).all()
        
        result = []
        for fb in feedbacks:
            result.append({
                "id": fb.id,
                "rating": fb.rating,
                "comment": fb.comment,
                "created_at": fb.created_at.isoformat(),
                "conversation_id": fb.conversation_id
            })
        
        return result


# Singleton instance
feedback_manager = FeedbackManager()
