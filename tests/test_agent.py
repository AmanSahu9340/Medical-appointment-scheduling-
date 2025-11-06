"""
Test script for the Medical Appointment Scheduling Agent

This script tests:
1. FAQ answering with RAG
2. Intent detection by LLM
3. Scheduling flow
4. Calendly integration
"""

import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api"


def test_faq():
    """Test FAQ functionality"""
    print("\n=== Testing FAQ System ===\n")
    
    questions = [
        "What insurance do you accept?",
        "Where is the clinic located?",
        "What are your hours?",
        "What should I bring for my first visit?",
        "What is your cancellation policy?"
    ]
    
    for question in questions:
        print(f"Q: {question}")
        response = requests.post(
            f"{BASE_URL}/ask-faq",
            json={"question": question}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"A: {data['answer']}")
            print(f"Confidence: {data['confidence']:.2f}")
            print(f"Sources: {len(data['sources'])} documents")
        else:
            print(f"Error: {response.status_code}")
        
        print("-" * 80)


def test_chat_conversation():
    """Test conversational flow with intent detection"""
    print("\n=== Testing Conversational Agent ===\n")
    
    conversation = []
    
    messages = [
        "Hi there!",
        "What insurance do you accept?",
        "I need to schedule an appointment",
        "I've been having headaches",
        "A general consultation sounds good",
        "Afternoon would be better",
    ]
    
    for msg in messages:
        print(f"User: {msg}")
        
        response = requests.post(
            f"{BASE_URL}/chat",
            json={
                "message": msg,
                "conversation_history": conversation
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"Agent: {data['response']}")
            print(f"[Intent: {data['intent']}]")
            if data.get('action_needed'):
                print(f"[Action: {data['action_needed']}]")
            
            # Update conversation history
            conversation.append({"role": "user", "content": msg})
            conversation.append({"role": "assistant", "content": data['response']})
        else:
            print(f"Error: {response.status_code}")
        
        print("-" * 80)


def test_availability():
    """Test availability checking"""
    print("\n=== Testing Availability Check ===\n")
    
    # Get tomorrow's date
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    appointment_types = ["consultation", "followup", "physical", "specialist"]
    
    for apt_type in appointment_types:
        print(f"Checking availability for {apt_type} on {tomorrow}")
        
        response = requests.get(
            f"{BASE_URL}/calendly/availability",
            params={
                "date": tomorrow,
                "appointment_type": apt_type
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"Date: {data['date']}")
            available_count = sum(1 for slot in data['available_slots'] if slot['available'])
            print(f"Available slots: {available_count}/{len(data['available_slots'])}")
            
            # Show first 3 available slots
            available_slots = [s for s in data['available_slots'] if s['available']][:3]
            for slot in available_slots:
                print(f"  - {slot['start_time']} to {slot['end_time']}")
        else:
            print(f"Error: {response.status_code}")
        
        print("-" * 80)


def test_booking():
    """Test booking functionality"""
    print("\n=== Testing Appointment Booking ===\n")
    
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    booking_data = {
        "appointment_type": "consultation",
        "date": tomorrow,
        "start_time": "10:00",
        "patient": {
            "name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "+1-555-0100"
        },
        "reason": "Annual checkup and general health consultation"
    }
    
    print(f"Booking appointment for {booking_data['patient']['name']}")
    print(f"Type: {booking_data['appointment_type']}")
    print(f"Date: {booking_data['date']} at {booking_data['start_time']}")
    
    response = requests.post(
        f"{BASE_URL}/calendly/book",
        json=booking_data
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✓ Booking confirmed!")
        print(f"Booking ID: {data['booking_id']}")
        print(f"Confirmation Code: {data['confirmation_code']}")
        print(f"Status: {data['status']}")
        print(f"\nDetails:")
        for key, value in data['details'].items():
            print(f"  {key}: {value}")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


def test_context_switching():
    """Test switching between FAQ and scheduling"""
    print("\n=== Testing Context Switching (FAQ ↔ Scheduling) ===\n")
    
    conversation = []
    
    messages = [
        "I want to book an appointment",
        "Actually, first - what insurance do you accept?",
        "Great! I have Blue Cross. Now I'd like to schedule a checkup",
        "Where is your clinic located?",
        "Thanks! So for the appointment, tomorrow afternoon works",
    ]
    
    for msg in messages:
        print(f"User: {msg}")
        
        response = requests.post(
            f"{BASE_URL}/chat",
            json={
                "message": msg,
                "conversation_history": conversation
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"Agent [{data['intent'].upper()}]: {data['response'][:150]}...")
            
            conversation.append({"role": "user", "content": msg})
            conversation.append({"role": "assistant", "content": data['response']})
        else:
            print(f"Error: {response.status_code}")
        
        print("-" * 80)


if __name__ == "__main__":
    print("=" * 80)
    print("Medical Appointment Scheduling Agent - Test Suite")
    print("=" * 80)
    
    # Check if server is running
    try:
        requests.get("http://localhost:8000/health")
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Server is not running!")
        print("Please start the server first: python backend/main.py")
        exit(1)
    
    print("\n✓ Server is running\n")
    
    # Run tests
    test_faq()
    test_availability()
    test_booking()
    test_chat_conversation()
    test_context_switching()
    
    print("\n" + "=" * 80)
    print("All tests completed!")
    print("=" * 80)
