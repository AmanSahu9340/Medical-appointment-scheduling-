# System Architecture

This document provides a technical overview of the Medical Appointment Scheduling Agent, its components, and data flow. The system is designed with modularity, clarity, and production readiness in mind.

## High-Level Overview

Goal: Enable patients to interact naturally to either get clinic information or schedule an appointment.

### Core Flow

```
User Message
     ↓
FastAPI Application
     ↓
Intent Detection (GPT-4)
     ↓
 ┌───────────────┬─────────────────┐
 │               │                 │
 FAQ Handler     Scheduling Handler General Chat
 │               │
 ↓               ↓
RAG System       Calendly API
 ↓               ↓
Final Response to User
```

## Components

### 1. API Layer (`backend/api`)

* `chat.py`: Main chat endpoint, handles incoming user messages.
* `calendly_integration.py`: Interfaces with Calendly API to check availability and create bookings.

### 2. Agent Layer (`backend/agent`)

* `scheduling_agent.py`: Central orchestrator for intent detection and routing.
* `prompts.py`: Stores reusable LLM prompt templates.

### 3. RAG Layer (`backend/rag`)

* `faq_rag.py`: Coordinates retrieval and answer generation.
* `embeddings.py`: Generates text embeddings using OpenAI API.
* `vector_store.py`: Manages FAISS index for semantic search.

### 4. Models (`backend/models`)

* `schemas.py`: Defines Pydantic models for request and response validation.

### 5. Data Layer (`data`)

* `clinic_info.json`: Contains structured clinic data for FAQ retrieval.
* `vectordb/`: Stores FAISS index files generated automatically.

## Data Flow

### FAQ Query

1. The agent identifies the query as an FAQ.
2. The system generates an embedding for the question.
3. FAISS searches the vector store for top matches.
4. Retrieved content is provided to GPT-4 to construct a grounded answer.
5. Response includes answer text, sources, and confidence score.

### Scheduling Flow

1. The user requests an appointment.
2. The system extracts key details (reason, type, date, patient info).
3. Calendly API is called to fetch available slots.
4. The agent confirms time and books the appointment.
5. Response includes confirmation details and booking ID.

### Context Switching

The agent maintains conversation history.
Users can ask FAQs during scheduling, and the system returns to booking seamlessly.

## Technology Stack

| Layer           | Technology                    |
| --------------- | ----------------------------- |
| Web Framework   | FastAPI                       |
| LLM             | OpenAI GPT-4 Turbo            |
| Embeddings      | OpenAI text-embedding-3-small |
| Vector Database | FAISS (CPU)                   |
| Calendar API    | Calendly                      |
| Validation      | Pydantic                      |
| HTTP Client     | Requests                      |
| Environment     | Python 3.10+                  |

## Error Handling and Resilience

* All API calls wrapped with error handling.
* Automatic fallback to mock data if Calendly fails.
* FAISS reindexing if data is missing.
* Graceful responses for missing or ambiguous information.

## Scalability and Deployment

### Current Implementation

* In-memory session handling.
* FAISS CPU index.
* Single-process FastAPI server.

### Recommended Production Setup

* Use Redis or a database for session and context storage.
* Run FAISS on GPU or use Pinecone for large datasets.
* Containerize with Docker and deploy via a load balancer.
* Add monitoring, caching, and rate limiting.

## Security Considerations

* API keys handled through environment variables.
* Input validated via Pydantic.
* CORS enabled for client integration.
* For production, implement authentication, encryption, and audit logging.

## Summary

The system provides a complete backend for intelligent appointment scheduling and FAQ answering. It integrates real Calendly booking, OpenAI-based intent detection, and a FAISS-powered retrieval pipeline in a clean, modular, and extensible architecture.
