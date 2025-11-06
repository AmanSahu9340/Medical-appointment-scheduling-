from openai import OpenAI
from typing import List, Tuple, Dict
import os
from .vector_store import FAISSVectorStore


class FAQRAG:
    """FAQ system using Retrieval Augmented Generation"""
    
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = os.getenv("LLM_MODEL", "gpt-4-turbo")
        self.vector_store = FAISSVectorStore()
    
    def answer_question(self, question: str, context: str = None) -> Tuple[str, List[str], float]:
        """
        Answer a question using RAG
        
        Returns:
            answer: The generated answer
            sources: List of source documents used
            confidence: Confidence score (0-1)
        """
        # Retrieve relevant documents
        results = self.vector_store.search(question, k=3)
        
        if not results:
            return "I don't have information about that. Please call our office at +1-555-123-4567 for assistance.", [], 0.0
        
        # Prepare context from retrieved documents
        retrieved_context = "\n\n".join([f"Source {i+1}: {doc}" for i, (doc, _, _) in enumerate(results)])
        sources = [doc for doc, _, _ in results]
        
        # Calculate confidence based on distances (lower distance = higher confidence)
        avg_distance = sum([dist for _, _, dist in results]) / len(results)
        confidence = max(0.0, min(1.0, 1.0 - (avg_distance / 10.0)))
        
        # Build prompt
        system_prompt = """You are a helpful medical clinic assistant. Answer questions based ONLY on the provided context.
Be accurate, concise, and friendly. If the context doesn't contain enough information, say so and suggest calling the clinic.
Do not make up information."""

        user_prompt = f"""Context from clinic information:
{retrieved_context}

{"Previous conversation context: " + context if context else ""}

Question: {question}

Please provide a helpful answer based only on the context above."""

        # Generate answer using LLM
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            answer = response.choices[0].message.content.strip()
            return answer, sources, confidence
            
        except Exception as e:
            print(f"Error generating answer: {e}")
            return "I'm having trouble accessing information right now. Please call our office at +1-555-123-4567.", [], 0.0
