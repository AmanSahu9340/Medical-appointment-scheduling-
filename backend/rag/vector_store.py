import faiss
import numpy as np
import json
import os
import pickle
from typing import List, Tuple, Dict
from .embeddings import EmbeddingGenerator


class FAISSVectorStore:
    """FAISS-based vector store for clinic FAQ data"""
    
    def __init__(self, data_path: str = "./data/clinic_info.json", 
                 index_path: str = "./data/vectordb"):
        self.data_path = data_path
        self.index_path = index_path
        self.embedding_gen = EmbeddingGenerator()
        self.index = None
        self.documents = []
        self.metadata = []
        
        os.makedirs(index_path, exist_ok=True)
        
        # Load or create index
        if self._index_exists():
            self._load_index()
        else:
            self._create_index()
    
    def _index_exists(self) -> bool:
        """Check if index files exist"""
        return (os.path.exists(f"{self.index_path}/faiss.index") and 
                os.path.exists(f"{self.index_path}/documents.pkl") and
                os.path.exists(f"{self.index_path}/metadata.pkl"))
    
    def _create_index(self):
        """Create FAISS index from clinic data"""
        print("Creating FAISS index from clinic data...")
        
        # Load clinic data
        with open(self.data_path, 'r') as f:
            clinic_data = json.load(f)
        
        # Prepare documents for indexing
        documents = []
        metadata = []
        
        # Index clinic details
        clinic_details = clinic_data.get('clinic_details', {})
        documents.append(f"Clinic Name: {clinic_details.get('name', '')}")
        metadata.append({'type': 'clinic_name', 'category': 'clinic_details'})
        
        documents.append(f"Address: {clinic_details.get('address', '')}")
        metadata.append({'type': 'address', 'category': 'clinic_details'})
        
        documents.append(f"Phone: {clinic_details.get('phone', '')}")
        metadata.append({'type': 'phone', 'category': 'clinic_details'})
        
        documents.append(f"Hours: {json.dumps(clinic_details.get('hours', {}))}")
        metadata.append({'type': 'hours', 'category': 'clinic_details'})
        
        documents.append(f"Directions: {clinic_details.get('directions', '')}")
        metadata.append({'type': 'directions', 'category': 'clinic_details'})
        
        documents.append(f"Parking: {clinic_details.get('parking', '')}")
        metadata.append({'type': 'parking', 'category': 'clinic_details'})
        
        # Index insurance and billing
        insurance_billing = clinic_data.get('insurance_billing', {})
        documents.append(f"Accepted Insurance: {', '.join(insurance_billing.get('accepted_insurance', []))}")
        metadata.append({'type': 'insurance', 'category': 'insurance_billing'})
        
        documents.append(f"Payment Methods: {', '.join(insurance_billing.get('payment_methods', []))}")
        metadata.append({'type': 'payment', 'category': 'insurance_billing'})
        
        documents.append(f"Billing Policy: {insurance_billing.get('billing_policy', '')}")
        metadata.append({'type': 'billing_policy', 'category': 'insurance_billing'})
        
        # Index visit preparation
        visit_prep = clinic_data.get('visit_preparation', {})
        documents.append(f"First Visit Documents: {', '.join(visit_prep.get('first_visit_documents', []))}")
        metadata.append({'type': 'first_visit', 'category': 'visit_preparation'})
        
        documents.append(f"What to Bring: {', '.join(visit_prep.get('what_to_bring', []))}")
        metadata.append({'type': 'what_to_bring', 'category': 'visit_preparation'})
        
        documents.append(f"Arrival Time: {visit_prep.get('arrival_time', '')}")
        metadata.append({'type': 'arrival_time', 'category': 'visit_preparation'})
        
        # Index policies
        policies = clinic_data.get('policies', {})
        documents.append(f"Cancellation Policy: {policies.get('cancellation_policy', '')}")
        metadata.append({'type': 'cancellation', 'category': 'policies'})
        
        documents.append(f"Late Arrival Policy: {policies.get('late_arrival_policy', '')}")
        metadata.append({'type': 'late_arrival', 'category': 'policies'})
        
        documents.append(f"COVID Protocols: {policies.get('covid_protocols', '')}")
        metadata.append({'type': 'covid', 'category': 'policies'})
        
        # Index appointment types
        apt_types = clinic_data.get('appointment_types', {})
        for apt_type, details in apt_types.items():
            doc = f"Appointment Type - {apt_type.replace('_', ' ').title()}: Duration {details.get('duration', '')}, {details.get('description', '')}"
            documents.append(doc)
            metadata.append({'type': 'appointment_type', 'category': 'appointment_types', 'apt_type': apt_type})
        
        # Index common questions
        for qa in clinic_data.get('common_questions', []):
            doc = f"Q: {qa.get('question', '')} A: {qa.get('answer', '')}"
            documents.append(doc)
            metadata.append({'type': 'qa', 'category': 'common_questions'})
        
        self.documents = documents
        self.metadata = metadata
        
        # Generate embeddings
        print(f"Generating embeddings for {len(documents)} documents...")
        embeddings = self.embedding_gen.generate_embeddings(documents)
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings)
        
        # Save index and data
        self._save_index()
        print(f"FAISS index created with {len(documents)} documents")
    
    def _save_index(self):
        """Save FAISS index and metadata"""
        faiss.write_index(self.index, f"{self.index_path}/faiss.index")
        with open(f"{self.index_path}/documents.pkl", 'wb') as f:
            pickle.dump(self.documents, f)
        with open(f"{self.index_path}/metadata.pkl", 'wb') as f:
            pickle.dump(self.metadata, f)
    
    def _load_index(self):
        """Load existing FAISS index"""
        print("Loading existing FAISS index...")
        self.index = faiss.read_index(f"{self.index_path}/faiss.index")
        with open(f"{self.index_path}/documents.pkl", 'rb') as f:
            self.documents = pickle.load(f)
        with open(f"{self.index_path}/metadata.pkl", 'rb') as f:
            self.metadata = pickle.load(f)
        print(f"Loaded index with {len(self.documents)} documents")
    
    def search(self, query: str, k: int = 3) -> List[Tuple[str, Dict, float]]:
        """Search for relevant documents"""
        # Generate query embedding
        query_embedding = self.embedding_gen.generate_embedding(query)
        query_embedding = np.array([query_embedding])
        
        # Search
        distances, indices = self.index.search(query_embedding, k)
        
        # Prepare results
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.documents):
                doc = self.documents[idx]
                meta = self.metadata[idx]
                distance = float(distances[0][i])
                results.append((doc, meta, distance))
        
        return results
