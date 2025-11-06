# Medical Appointment Scheduling Agent

A production-ready backend system that enables patients to schedule medical appointments and get answers to clinic-related FAQs through natural conversation. The system uses FastAPI, integrates with the real Calendly API for booking, and employs a FAISS-based Retrieval-Augmented Generation (RAG) pipeline for accurate FAQ responses.

## Quick Start

### Requirements

* Python 3.10 or higher
* OpenAI API key
* Calendly account and API key

### Setup Steps

1. Clone the repository:

   ```bash
   git clone https://github.com/AmanSahu9340/Medical-appointment-scheduling-
   cd appointment-scheduling-agent
   ```
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```
3. Create and configure your `.env` file:

   ```bash
   cp .env.example .env
   ```

   Update with your keys:

   ```
   OPENAI_API_KEY=sk-your-key
   CALENDLY_API_KEY=your-calendly-token
   CALENDLY_USER_URL=https://calendly.com/your-username
   CALENDLY_EVENT_TYPE_UUID=your-event-uuid
   ```
4. Verify setup:

   ```bash
   python setup_check.py
   ```
5. Start the application:

   ```bash
   python backend/main.py
   ```

   Server runs at: `http://localhost:8000`
6. Test the system:

   ```bash
   python interactive_client.py
   ```

## Overview

The Medical Appointment Scheduling Agent combines conversational AI, vector-based search, and calendar automation to handle two key functions:

1. **Appointment Scheduling**

   * Uses the real Calendly API for checking availability and booking appointments.
   * Supports multiple appointment types (consultation, follow-up, physical, specialist).

2. **FAQ Answering**

   * Uses a FAISS vector database to search and retrieve relevant clinic information.
   * Generates responses based on actual clinic data to ensure accuracy.

The system intelligently detects user intent (FAQ or scheduling) using GPT-4 and maintains conversation context throughout multi-turn dialogue.

## How It Works

1. A user message is received at `/api/chat`.
2. The system runs intent detection to classify the request as:

   * Scheduling
   * FAQ
   * General conversation
3. For FAQ queries:

   * Generates an embedding using OpenAI.
   * Searches FAISS for the most relevant documents.
   * Constructs a grounded answer using retrieved context.
4. For scheduling:

   * Extracts appointment details from the conversation.
   * Queries Calendly for available slots.
   * Collects patient information.
   * Confirms and books the appointment.
5. The agent responds naturally, preserving prior context even when the user switches topics.

## API Reference

### POST `/api/chat`

Main endpoint. Detects user intent and routes automatically.

Example:

```json
{
  "message": "I need to schedule an appointment",
  "conversation_history": []
}
```

### POST `/api/ask-faq`

For direct FAQ questions.
Returns the answer, relevant sources, and confidence score.

### GET `/api/calendly/availability`

Checks available slots for a given date and appointment type.
Example:

```
/api/calendly/availability?date=2024-01-15&appointment_type=consultation
```

### POST `/api/calendly/book`

Creates an appointment booking with patient details.

## Verification Summary

| Area             | Status      | Notes                                            |
| ---------------- | ----------- | ------------------------------------------------ |
| Core Features    | Complete    | Calendly and RAG fully integrated                |
| Intent Detection | Complete    | FAQ vs Scheduling routing                        |
| API Endpoints    | Complete    | `/api/chat`, `/api/ask-faq`, `/api/calendly/*`   |
| Tests            | Complete    | Includes full suite in `tests/test_agent.py`     |
| Documentation    | Complete    | Unified into this file and architecture overview |
| Error Handling   | Implemented | Handles missing data, API errors, no-slot cases  |
| Deployment       | Ready       | Verified with setup_check.py                     |

## Troubleshooting

**Server fails to start**
Check Python version (3.10+) and run `python setup_check.py`.

**FAISS index not created**
Ensure `data/clinic_info.json` exists. The index auto-generates on first run.

**Calendly API errors**
Confirm API key, event type UUID, and URL are valid. The system will fall back to mock data if the API fails.
