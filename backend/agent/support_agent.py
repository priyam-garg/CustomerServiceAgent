"""Main Support Agent using Gemini API with RAG."""
import google.generativeai as genai
from typing import Dict, Any, List, Optional, Tuple
from backend.config import GEMINI_API_KEY, SYSTEM_PROMPT, ESCALATION_RESPONSE, FEEDBACK_PROMPT
from backend.rag.retriever import retriever
from backend.agent.escalation import escalation_manager


class SupportAgent:
    """AI-powered customer support agent using RAG and Gemini."""
    
    def __init__(self):
        self.model_name = "gemini-1.5-flash"
        self._configure_api()
        self.conversation_history = {}  # session_id -> list of messages
    
    def _configure_api(self):
        """Configure the Gemini API."""
        if GEMINI_API_KEY:
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel(self.model_name)
        else:
            print("Warning: GEMINI_API_KEY not set. Agent will not work.")
            self.model = None
    
    def _get_context(self, query: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Retrieve relevant context from the knowledge base."""
        try:
            results = retriever.search(query)
            
            if not results:
                return "", []
            
            # Format context
            context_parts = []
            for i, result in enumerate(results):
                context_parts.append(f"[Source {i+1}]:\n{result['content']}")
            
            context = "\n\n".join(context_parts)
            return context, results
            
        except Exception as e:
            print(f"Error retrieving context: {e}")
            return "", []
    
    def _build_prompt(self, query: str, context: str, chat_history: List[Dict] = None) -> str:
        """Build the prompt for the AI model."""
        prompt_parts = [SYSTEM_PROMPT]
        
        # Add context
        if context:
            prompt_parts.append(f"\n📄 RETRIEVED CONTEXT:\n{context}")
        else:
            prompt_parts.append("\n📄 RETRIEVED CONTEXT:\nNo relevant information found in the knowledge base.")
        
        # Add chat history
        if chat_history:
            history_text = "\n💬 CONVERSATION HISTORY:\n"
            for msg in chat_history[-5:]:  # Last 5 messages
                role = "Customer" if msg['role'] == 'user' else "Assistant"
                history_text += f"{role}: {msg['content']}\n"
            prompt_parts.append(history_text)
        
        # Add current query
        prompt_parts.append(f"\n❓ CUSTOMER QUERY:\n{query}")
        prompt_parts.append("\n📝 YOUR RESPONSE:")
        
        return "\n".join(prompt_parts)
    
    def _estimate_confidence(self, response: str, retrieved_docs: List[Dict]) -> float:
        """Estimate confidence based on context relevance and response markers."""
        if not retrieved_docs:
            return 0.2
        
        # Base confidence from retrieval scores
        avg_relevance = sum(d.get('relevance_score', 0) for d in retrieved_docs) / len(retrieved_docs)
        confidence = avg_relevance * 0.7  # Weight retrieval score
        
        # Adjust based on response content
        response_lower = response.lower()
        
        # Reduce confidence if response shows uncertainty
        uncertainty_markers = [
            "i'm not sure", "i don't have", "i cannot find",
            "i'm unable", "not available", "no information",
            "i apologize", "unfortunately"
        ]
        
        for marker in uncertainty_markers:
            if marker in response_lower:
                confidence -= 0.15
        
        # Increase confidence if response is specific
        if len(response) > 200:
            confidence += 0.1
        
        return max(0.0, min(1.0, confidence))
    
    def process_message(self, session_id: str, message: str) -> Dict[str, Any]:
        """Process a customer message and generate a response."""
        if not self.model:
            return {
                "response": "I apologize, but I'm currently unavailable. Please try again later.",
                "escalated": True,
                "escalation_reason": "API not configured",
                "confidence": 0
            }
        
        # Initialize conversation history if needed
        if session_id not in self.conversation_history:
            self.conversation_history[session_id] = []
        
        chat_history = self.conversation_history[session_id]
        
        # Retrieve context
        context, retrieved_docs = self._get_context(message)
        
        # Check for pre-response escalation triggers
        should_escalate, escalation_reason = escalation_manager.should_escalate(
            message, retrieved_docs
        )
        
        if should_escalate:
            # Add to history
            chat_history.append({"role": "user", "content": message})
            chat_history.append({"role": "assistant", "content": ESCALATION_RESPONSE})
            
            return {
                "response": ESCALATION_RESPONSE,
                "escalated": True,
                "escalation_reason": escalation_reason,
                "priority": escalation_manager.get_priority(escalation_reason),
                "confidence": 0
            }
        
        # Build prompt and generate response
        prompt = self._build_prompt(message, context, chat_history)
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Estimate confidence
            confidence = self._estimate_confidence(response_text, retrieved_docs)
            
            # Check if response indicates escalation needed
            if "escalation required" in response_text.lower() or confidence < 0.4:
                should_escalate = True
                escalation_reason = "AI determined escalation necessary"
                response_text = ESCALATION_RESPONSE
            
            # Add to history
            chat_history.append({"role": "user", "content": message})
            chat_history.append({"role": "assistant", "content": response_text})
            
            return {
                "response": response_text,
                "escalated": should_escalate,
                "escalation_reason": escalation_reason if should_escalate else None,
                "priority": escalation_manager.get_priority(escalation_reason) if should_escalate else None,
                "confidence": round(confidence, 2),
                "sources_used": len(retrieved_docs)
            }
            
        except Exception as e:
            print(f"Error generating response: {e}")
            return {
                "response": ESCALATION_RESPONSE,
                "escalated": True,
                "escalation_reason": f"Error processing request: {str(e)}",
                "confidence": 0
            }
    
    def get_feedback_prompt(self) -> str:
        """Get the feedback collection prompt."""
        return FEEDBACK_PROMPT
    
    def clear_session(self, session_id: str):
        """Clear conversation history for a session."""
        if session_id in self.conversation_history:
            del self.conversation_history[session_id]
    
    def get_session_history(self, session_id: str) -> List[Dict]:
        """Get conversation history for a session."""
        return self.conversation_history.get(session_id, [])


# Singleton instance
support_agent = SupportAgent()
