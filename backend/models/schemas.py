from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date, time


class ChatMessage(BaseModel):
    """User message input"""
    message: str = Field(..., description="User's message")
    conversation_history: Optional[List[Dict[str, str]]] = Field(default=[], description="Previous conversation messages")
    session_id: Optional[str] = Field(None, description="Session ID to continue existing conversation")


class ChatResponse(BaseModel):
    """Agent response"""
    response: str = Field(..., description="Agent's response")
    intent: str = Field(..., description="Detected intent: scheduling, faq, or general")
    action_needed: Optional[str] = Field(None, description="Next action if any")
    session_id: Optional[str] = Field(None, description="Session ID for continuing conversation")


class AvailabilityRequest(BaseModel):
    """Request for checking availability"""
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    appointment_type: str = Field(..., description="Type: consultation, followup, physical, specialist")


class TimeSlot(BaseModel):
    """Time slot information"""
    start_time: str
    end_time: str
    available: bool


class AvailabilityResponse(BaseModel):
    """Available slots response"""
    date: str
    available_slots: List[TimeSlot]


class PatientInfo(BaseModel):
    """Patient information"""
    name: str = Field(..., min_length=2)
    email: EmailStr
    phone: str = Field(..., pattern=r'^\+?1?\d{9,15}$')


class BookingRequest(BaseModel):
    """Appointment booking request"""
    appointment_type: str = Field(..., description="consultation, followup, physical, or specialist")
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    start_time: str = Field(..., description="Time in HH:MM format")
    patient: PatientInfo
    reason: str = Field(..., min_length=5)


class BookingResponse(BaseModel):
    """Booking confirmation response"""
    booking_id: str
    status: str
    confirmation_code: str
    details: Dict[str, Any]


class FAQRequest(BaseModel):
    """FAQ query request"""
    question: str = Field(..., min_length=3)
    context: Optional[str] = Field(None, description="Previous conversation context")


class FAQResponse(BaseModel):
    """FAQ answer response"""
    answer: str
    sources: List[str] = Field(default=[], description="Source information used")
    confidence: float = Field(..., ge=0.0, le=1.0)
