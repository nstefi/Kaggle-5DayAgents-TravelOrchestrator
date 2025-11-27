"""
In-Memory Session Service for managing booking state
Tracks multi-step conversations and approvals
"""
import uuid
from datetime import datetime
from typing import Dict, Optional, Any
import structlog

logger = structlog.get_logger()

class InMemorySessionService:
    """Manages agent session state in memory"""
    
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}
        logger.info("session_service_initialized")
    
    def create_session(self, user_id: str, query: Dict[str, Any]) -> str:
        """Create new session for travel request"""
        session_id = str(uuid.uuid4())[:8]  # Short ID for demo
        self.sessions[session_id] = {
            "user_id": user_id,
            "query": query,
            "state": "researching",  # researching, awaiting_approval, booking, completed, failed
            "results": {
                "flights": [],
                "hotels": []
            },
            "selected": {
                "flight": None,
                "hotel": None
            },
            "created_at": datetime.utcnow(),
            "requires_approval": True,
            "approval_granted": False
        }
        logger.info("session_created", session_id=session_id, user_id=user_id)
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve session state"""
        return self.sessions.get(session_id)
    
    def update_state(self, session_id: str, new_state: str, data: Dict[str, Any] = None):
        """Update session state"""
        if session_id in self.sessions:
            self.sessions[session_id]["state"] = new_state
            if data:
                self.sessions[session_id].update(data)
            logger.debug("session_state_updated", session_id=session_id, state=new_state)
    
    def grant_approval(self, session_id: str):
        """Human approves the booking plan"""
        if session_id in self.sessions:
            self.sessions[session_id]["approval_granted"] = True
            self.sessions[session_id]["state"] = "approved"
            logger.info("approval_granted", session_id=session_id)
    
    def get_pending_approvals(self) -> Dict[str, Any]:
        """Get all sessions awaiting approval"""
        return {
            sid: s for sid, s in self.sessions.items() 
            if s["state"] == "awaiting_approval"
        }