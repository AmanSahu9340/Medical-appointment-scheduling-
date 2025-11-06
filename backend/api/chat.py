from fastapi import APIRouter, HTTPException
from ..models.schemas import (
    ChatMessage, ChatResponse, 
    AvailabilityRequest, AvailabilityResponse,
    BookingRequest, BookingResponse,
    FAQRequest, FAQResponse
)
from ..agent.scheduling_agent import SchedulingAgent
from typing import Dict, List
import uuid
import json
import os
from pathlib import Path

router = APIRouter()

# Initialize agent
agent = SchedulingAgent()

# Session storage directory
SESSION_DIR = Path("./data/sessions")
SESSION_DIR.mkdir(parents=True, exist_ok=True)

# Store sessions (in production, use Redis or database)
sessions: Dict[str, dict] = {}


def save_session(session_id: str, conversation_history: List[Dict]):
    """Save conversation history to file"""
    try:
        session_file = SESSION_DIR / f"{session_id}.json"
        with open(session_file, 'w') as f:
            json.dump(conversation_history, f, indent=2)
    except Exception as e:
        print(f"Error saving session: {e}")


def load_session(session_id: str) -> List[Dict]:
    """Load conversation history from file"""
    try:
        session_file = SESSION_DIR / f"{session_id}.json"
        if session_file.exists():
            with open(session_file, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading session: {e}")
    return []


def list_user_sessions() -> List[str]:
    """List all available sessions"""
    try:
        return [f.stem for f in SESSION_DIR.glob("*.json")]
    except Exception as e:
        print(f"Error listing sessions: {e}")
        return []


@router.post("/chat", response_model=ChatResponse)
async def chat(message: ChatMessage):
    """
    Main chat endpoint - handles both FAQ and scheduling
    LLM determines intent and routes appropriately
    """
    try:
        # Use provided session_id or generate new one
        session_id = message.session_id if hasattr(message, 'session_id') and message.session_id else str(uuid.uuid4())
        
        # Load conversation history from storage if not provided
        conversation_history = message.conversation_history if message.conversation_history else load_session(session_id)
        
        # Process message through agent
        response, intent, action_needed = agent.process_message(
            message.message,
            conversation_history,
            session_id
        )
        
        # Update conversation history
        conversation_history.append({"role": "user", "content": message.message})
        conversation_history.append({"role": "assistant", "content": response})
        
        # Save to storage
        save_session(session_id, conversation_history)
        
        return ChatResponse(
            response=response,
            intent=intent,
            action_needed=action_needed,
            session_id=session_id
        )
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask-faq", response_model=FAQResponse)
async def ask_faq(request: FAQRequest):
    """
    Direct FAQ endpoint using RAG
    """
    try:
        answer, sources, confidence = agent.faq_rag.answer_question(
            request.question,
            request.context
        )
        
        # Format sources for response
        source_list = [s[:100] + "..." if len(s) > 100 else s for s in sources]
        
        return FAQResponse(
            answer=answer,
            sources=source_list,
            confidence=confidence
        )
        
    except Exception as e:
        print(f"Error in FAQ endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/calendly/availability", response_model=AvailabilityResponse)
async def get_availability(date: str, appointment_type: str = "consultation"):
    """
    Get available time slots from Calendly
    
    Args:
        date: Date in YYYY-MM-DD format
        appointment_type: consultation, followup, physical, or specialist
    """
    try:
        result = agent.get_availability(date, appointment_type)
        return AvailabilityResponse(**result)
        
    except Exception as e:
        print(f"Error fetching availability: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/calendly/book", response_model=BookingResponse)
async def book_appointment(booking: BookingRequest):
    """
    Book an appointment through Calendly
    """
    try:
        result = agent.book_appointment(
            appointment_type=booking.appointment_type,
            date=booking.date,
            start_time=booking.start_time,
            patient_name=booking.patient.name,
            patient_email=booking.patient.email,
            patient_phone=booking.patient.phone,
            reason=booking.reason
        )
        
        return BookingResponse(**result)
        
    except Exception as e:
        print(f"Error booking appointment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions")
async def get_sessions():
    """
    Get list of all stored sessions
    """
    try:
        session_ids = list_user_sessions()
        return {
            "sessions": session_ids,
            "count": len(session_ids)
        }
    except Exception as e:
        print(f"Error listing sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """
    Get conversation history for a specific session
    """
    try:
        history = load_session(session_id)
        if not history:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "session_id": session_id,
            "conversation_history": history,
            "message_count": len(history)
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error loading session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """
    Delete a specific session
    """
    try:
        session_file = SESSION_DIR / f"{session_id}.json"
        if session_file.exists():
            session_file.unlink()
            return {"message": f"Session {session_id} deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting session: {e}")
        raise HTTPException(status_code=500, detail=str(e))
