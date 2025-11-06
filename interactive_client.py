"""
Simple interactive client for testing the Medical Appointment Scheduling Agent
"""

import requests
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api"


def chat_conversation():
    """Interactive chat conversation"""
    print("\n" + "=" * 80)
    print("Medical Appointment Scheduling Agent - Interactive Chat")
    print("=" * 80)
    print("\nType your message and press Enter. Type 'quit' to exit.\n")
    
    # Start new session
    session_id = None
    
    while True:
        user_input = input("You: ").strip()
        
        if user_input.lower() in ['quit', 'exit', 'q']:
            if session_id:
                print(f"\n💾 Your conversation was saved (Session ID: {session_id})")
                print("You can continue it later by loading this session!")
            print("Goodbye!")
            break
        
        if not user_input:
            continue
        
        try:
            # Prepare request
            request_data = {"message": user_input}
            if session_id:
                request_data["session_id"] = session_id
            
            response = requests.post(
                f"{BASE_URL}/chat",
                json=request_data,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Save session_id from first response
                if not session_id and data.get('session_id'):
                    session_id = data['session_id']
                    print(f"\n[Session started: {session_id[:8]}...]")
                
                print(f"\nAgent [{data['intent'].upper()}]: {data['response']}\n")
                
                # Show action needed
                if data.get('action_needed'):
                    print(f"[System: Action needed - {data['action_needed']}]\n")
            else:
                print(f"Error: {response.status_code} - {response.text}")
        
        except requests.exceptions.ConnectionError:
            print("❌ Error: Cannot connect to server. Is it running?")
            print("Start server with: python backend/main.py")
            break
        except Exception as e:
            print(f"Error: {e}")


def quick_faq_test():
    """Quick test of FAQ system"""
    print("\n" + "=" * 80)
    print("Quick FAQ Test")
    print("=" * 80 + "\n")
    
    questions = [
        "What insurance do you accept?",
        "Where is the clinic?",
        "What should I bring for my first visit?",
    ]
    
    for q in questions:
        print(f"Q: {q}")
        try:
            response = requests.post(
                f"{BASE_URL}/ask-faq",
                json={"question": q},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"A: {data['answer'][:200]}...")
                print(f"   (Confidence: {data['confidence']:.2f})\n")
            else:
                print(f"Error: {response.status_code}\n")
        except Exception as e:
            print(f"Error: {e}\n")


def quick_availability_test():
    """Quick test of availability checking"""
    print("\n" + "=" * 80)
    print("Quick Availability Test")
    print("=" * 80 + "\n")
    
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    print(f"Checking availability for {tomorrow}...\n")
    
    try:
        response = requests.get(
            f"{BASE_URL}/calendly/availability",
            params={
                "date": tomorrow,
                "appointment_type": "consultation"
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            available_slots = [s for s in data['available_slots'] if s['available']]
            print(f"Found {len(available_slots)} available slots:")
            for slot in available_slots[:5]:
                print(f"  - {slot['start_time']} to {slot['end_time']}")
        else:
            print(f"Error: {response.status_code}")
    except Exception as e:
        print(f"Error: {e}")


def main_menu():
    """Main menu"""
    while True:
        print("\n" + "=" * 80)
        print("Medical Appointment Scheduling Agent - Test Client")
        print("=" * 80)
        print("\n1. Interactive Chat (Recommended)")
        print("2. Quick FAQ Test")
        print("3. Quick Availability Test")
        print("4. View Saved Sessions")
        print("5. Resume Previous Session")
        print("6. Exit")
        
        choice = input("\nSelect option (1-6): ").strip()
        
        if choice == "1":
            chat_conversation()
        elif choice == "2":
            quick_faq_test()
        elif choice == "3":
            quick_availability_test()
        elif choice == "4":
            view_sessions()
        elif choice == "5":
            resume_session()
        elif choice == "6":
            print("Goodbye!")
            break
        else:
            print("Invalid option. Please choose 1-6.")


def view_sessions():
    """View all saved sessions"""
    print("\n" + "=" * 80)
    print("Saved Sessions")
    print("=" * 80 + "\n")
    
    try:
        response = requests.get(f"{BASE_URL}/sessions", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data['count'] == 0:
                print("No saved sessions found.")
            else:
                print(f"Found {data['count']} conversation(s):\n")
                for i, session_id in enumerate(data['sessions'], 1):
                    print(f"{i}. {session_id}")
                    
                    # Get session details
                    session_response = requests.get(f"{BASE_URL}/sessions/{session_id}", timeout=10)
                    if session_response.status_code == 200:
                        session_data = session_response.json()
                        print(f"   Messages: {session_data['message_count']}")
                        if session_data['conversation_history']:
                            first_msg = session_data['conversation_history'][0]
                            print(f"   Started with: {first_msg['content'][:50]}...")
                    print()
        else:
            print(f"Error: {response.status_code}")
    except Exception as e:
        print(f"Error: {e}")


def resume_session():
    """Resume a previous session"""
    print("\n" + "=" * 80)
    print("Resume Previous Session")
    print("=" * 80 + "\n")
    
    try:
        # Get sessions
        response = requests.get(f"{BASE_URL}/sessions", timeout=10)
        
        if response.status_code != 200:
            print("Error loading sessions")
            return
        
        data = response.json()
        if data['count'] == 0:
            print("No saved sessions found.")
            return
        
        # Display sessions
        print(f"Available sessions:\n")
        for i, session_id in enumerate(data['sessions'], 1):
            session_response = requests.get(f"{BASE_URL}/sessions/{session_id}", timeout=10)
            if session_response.status_code == 200:
                session_data = session_response.json()
                print(f"{i}. Session {session_id[:16]}...")
                print(f"   Messages: {session_data['message_count']}")
                if session_data['conversation_history']:
                    first_msg = session_data['conversation_history'][0]
                    print(f"   Started: {first_msg['content'][:50]}...")
            print()
        
        # Select session
        choice = input(f"Select session (1-{data['count']}) or 'q' to cancel: ").strip()
        
        if choice.lower() == 'q':
            return
        
        try:
            idx = int(choice) - 1
            if 0 <= idx < data['count']:
                session_id = data['sessions'][idx]
                
                # Load conversation
                session_response = requests.get(f"{BASE_URL}/sessions/{session_id}", timeout=10)
                if session_response.status_code == 200:
                    session_data = session_response.json()
                    
                    print(f"\n📜 Loading conversation ({session_data['message_count']} messages)...\n")
                    
                    # Display history
                    for msg in session_data['conversation_history']:
                        role = "You" if msg['role'] == "user" else "Agent"
                        print(f"{role}: {msg['content']}")
                    
                    print("\n" + "=" * 80)
                    print("Continue the conversation below (type 'quit' to exit):")
                    print("=" * 80 + "\n")
                    
                    # Continue conversation
                    while True:
                        user_input = input("You: ").strip()
                        
                        if user_input.lower() in ['quit', 'exit', 'q']:
                            print("Session saved. Goodbye!")
                            break
                        
                        if not user_input:
                            continue
                        
                        response = requests.post(
                            f"{BASE_URL}/chat",
                            json={"message": user_input, "session_id": session_id},
                            timeout=30
                        )
                        
                        if response.status_code == 200:
                            data = response.json()
                            print(f"\nAgent [{data['intent'].upper()}]: {data['response']}\n")
                        else:
                            print(f"Error: {response.status_code}")
                            break
            else:
                print("Invalid selection")
        except ValueError:
            print("Invalid input")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    # Check if server is running
    try:
        response = requests.get("http://localhost:8000/health", timeout=2)
        print("✓ Server is running")
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Server is not running!")
        print("Please start the server first:")
        print("  python backend/main.py")
        print("\nThen run this script again.")
        exit(1)
    
    main_menu()
