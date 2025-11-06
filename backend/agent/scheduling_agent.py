from openai import OpenAI
import os
from typing import Dict, List, Tuple, Optional
from ..rag.faq_rag import FAQRAG
from ..api.calendly_integration import CalendlyIntegration
from .prompts import INTENT_DETECTION_PROMPT, SCHEDULING_AGENT_PROMPT, GENERAL_AGENT_PROMPT
import json
import re


class SchedulingAgent:
    """Main agent that handles both FAQ and scheduling using LLM routing"""
    
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = os.getenv("LLM_MODEL", "gpt-4-turbo")
        self.faq_rag = FAQRAG()
        self.calendly = CalendlyIntegration()
        
        # Track conversation state
        self.conversation_state = {}
    
    def detect_intent(self, message: str, history: List[Dict[str, str]]) -> str:
        """Use LLM to detect user intent: scheduling, faq, or general"""
        
        # Format history
        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}" 
            for msg in history[-3:]  # Last 3 messages
        ]) if history else "No previous conversation"
        
        prompt = INTENT_DETECTION_PROMPT.format(
            message=message,
            history=history_text
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=10
            )
            
            intent = response.choices[0].message.content.strip().lower()
            
            # Validate intent
            if intent not in ["scheduling", "faq", "general"]:
                intent = "general"
            
            return intent
            
        except Exception as e:
            print(f"Error detecting intent: {e}")
            return "general"
    
    def process_message(self, message: str, conversation_history: List[Dict[str, str]] = None,
                       session_id: str = "default") -> Tuple[str, str, Optional[str]]:
        """
        Process user message and return response
        
        Returns:
            response: Agent's response
            intent: Detected intent
            action_needed: Next action if any
        """
        if conversation_history is None:
            conversation_history = []
        
        # Detect intent
        intent = self.detect_intent(message, conversation_history)
        
        print(f"Detected intent: {intent}")
        
        # Route to appropriate handler
        if intent == "faq":
            return self.handle_faq(message, conversation_history)
        elif intent == "scheduling":
            return self.handle_scheduling(message, conversation_history, session_id)
        else:
            return self.handle_general(message, conversation_history)
    
    def handle_faq(self, message: str, history: List[Dict[str, str]]) -> Tuple[str, str, None]:
        """Handle FAQ questions using RAG"""
        
        # Extract context from recent conversation
        context = None
        if len(history) > 0:
            recent = history[-2:]
            context = " ".join([msg['content'] for msg in recent])
        
        # Get answer from RAG
        answer, sources, confidence = self.faq_rag.answer_question(message, context)
        
        # Add helpful ending
        if confidence > 0.7:
            answer += "\n\nIs there anything else you'd like to know, or would you like to schedule an appointment?"
        
        return answer, "faq", None
    
    def handle_scheduling(self, message: str, history: List[Dict[str, str]], 
                         session_id: str) -> Tuple[str, str, Optional[str]]:
        """Handle appointment scheduling"""
        
        # Get or initialize session state
        if session_id not in self.conversation_state:
            self.conversation_state[session_id] = {
                "stage": "initial",
                "data": {}
            }
        
        state = self.conversation_state[session_id]
        
        # Extract information from message
        self._extract_scheduling_info(message, state)
        
        # Format history
        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}" 
            for msg in history[-5:]
        ]) if history else "No previous conversation"
        
        # Build context
        context = f"Current booking information collected:\n{json.dumps(state['data'], indent=2)}\nStage: {state['stage']}"
        
        # Generate response based on what we have
        response = self._generate_scheduling_response(message, history_text, context, state)
        
        return response, "scheduling", state["stage"]
    
    def handle_general(self, message: str, history: List[Dict[str, str]]) -> Tuple[str, str, None]:
        """Handle general conversation"""
        
        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}" 
            for msg in history[-3:]
        ]) if history else "No previous conversation"
        
        prompt = GENERAL_AGENT_PROMPT.format(
            history=history_text,
            message=message
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=200
            )
            
            answer = response.choices[0].message.content.strip()
            return answer, "general", None
            
        except Exception as e:
            print(f"Error in general conversation: {e}")
            return "Hello! I'm here to help you schedule an appointment or answer questions about our clinic. How can I assist you today?", "general", None
    
    def _extract_scheduling_info(self, message: str, state: Dict):
        """Extract scheduling information from message"""
        
        msg_lower = message.lower()
        data = state["data"]
        
        # Extract reason if mentioned
        if "reason" not in data:
            reason_keywords = ["headache", "checkup", "pain", "sick", "fever", "cough", "exam"]
            for keyword in reason_keywords:
                if keyword in msg_lower:
                    data["reason"] = message
                    break
        
        # Extract appointment type
        if "appointment_type" not in data:
            if "follow" in msg_lower or "followup" in msg_lower:
                data["appointment_type"] = "followup"
            elif "physical" in msg_lower or "exam" in msg_lower:
                data["appointment_type"] = "physical"
            elif "specialist" in msg_lower:
                data["appointment_type"] = "specialist"
            elif "consultation" in msg_lower or "checkup" in msg_lower:
                data["appointment_type"] = "consultation"
        
        # Extract date preferences
        if "date" not in data:
            if "today" in msg_lower:
                from datetime import datetime
                data["date_preference"] = "today"
            elif "tomorrow" in msg_lower:
                data["date_preference"] = "tomorrow"
            elif "next week" in msg_lower:
                data["date_preference"] = "next_week"
            elif "this week" in msg_lower:
                data["date_preference"] = "this_week"
            
            # Try to extract specific date (YYYY-MM-DD or variations)
            date_pattern = r'\d{4}-\d{2}-\d{2}'
            date_match = re.search(date_pattern, message)
            if date_match:
                data["date"] = date_match.group(0)
        
        # Extract time preferences
        if "time_preference" not in data:
            if "morning" in msg_lower:
                data["time_preference"] = "morning"
            elif "afternoon" in msg_lower:
                data["time_preference"] = "afternoon"
            elif "evening" in msg_lower:
                data["time_preference"] = "evening"
        
        # Extract patient details
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, message)
        if email_match and "email" not in data:
            data["email"] = email_match.group(0)
        
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phone_match = re.search(phone_pattern, message)
        if phone_match and "phone" not in data:
            data["phone"] = phone_match.group(0)
        
        # Update stage based on collected info
        if all(k in data for k in ["reason", "appointment_type", "date", "email", "phone"]):
            state["stage"] = "ready_to_book"
        elif "appointment_type" in data and ("date" in data or "date_preference" in data):
            state["stage"] = "collecting_patient_info"
        elif "appointment_type" in data:
            state["stage"] = "selecting_date"
        elif "reason" in data:
            state["stage"] = "determining_type"
        else:
            state["stage"] = "initial"
    
    def _generate_scheduling_response(self, message: str, history: str, 
                                     context: str, state: Dict) -> str:
        """Generate appropriate scheduling response based on state"""
        
        prompt = SCHEDULING_AGENT_PROMPT.format(
            context=context,
            history=history,
            message=message
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=300
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"Error generating scheduling response: {e}")
            return "I'd be happy to help you schedule an appointment. What brings you in today?"
    
    def get_availability(self, date: str, appointment_type: str) -> Dict:
        """Get available slots from Calendly"""
        return self.calendly.get_availability(date, appointment_type)
    
    def book_appointment(self, appointment_type: str, date: str, start_time: str,
                        patient_name: str, patient_email: str, patient_phone: str,
                        reason: str) -> Dict:
        """Book appointment through Calendly"""
        return self.calendly.create_booking(
            appointment_type, date, start_time,
            patient_name, patient_email, patient_phone, reason
        )
    
    def clear_session(self, session_id: str):
        """Clear conversation state for a session"""
        if session_id in self.conversation_state:
            del self.conversation_state[session_id]
