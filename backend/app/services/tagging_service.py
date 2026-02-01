import os
import numpy as np
from openai import OpenAI
from pgvector.django import CosineDistance
from app.models import CurriculumNode

from app.services.llm_adapter import llm_service

class TaggingService:
    def __init__(self):
        self.api_key = os.environ.get('OPENAI_API_KEY')
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        else:
            self.client = None
            print("Warning: OPENAI_API_KEY not found. Using mock embeddings.")

    def get_embedding(self, text):
        if self.client:
            try:
                response = self.client.embeddings.create(
                    input=text,
                    model="text-embedding-ada-002"
                )
                return response.data[0].embedding
            except Exception as e:
                print(f"OpenAI Error: {e}")
                return self._get_mock_embedding()
        else:
            return self._get_mock_embedding()

    def _get_mock_embedding(self):
        return np.random.rand(1536).tolist()

    def predict_tag(self, text):
        """
        Analyzes text and returns (tag_node_id, confidence).
        1. Retrieval: Get top 20 candidates via Vector Search
        2. Reranking: Use LLM to select best candidate
        """
        if not text:
            return None, 0.0

        embedding = self.get_embedding(text)
        
        try:
            # 1. Retrieval
            # Get top 20 nearest nodes
            candidates = CurriculumNode.objects.annotate(
                distance=CosineDistance('embedding', embedding)
            ).order_by('distance')[:20]

            if not candidates:
                return 'UNKNOWN', 0.0

            # Convert to list of dicts for LLM Service
            candidate_list = [
                {
                    'code': node.code,
                    'topic': node.topic,
                    'subtopic': node.subtopic
                }
                for node in candidates
            ]

            # 2. Reranking using LLM Adapter
            # Fallback to vector top-1 if LLM returns None
            best_code = llm_service.select_best_node(text, candidate_list)
            
            if best_code:
                # Calculate confidence (mock calculation or using the vector distance of selected node)
                # For now, let's look up the selected node's distance
                selected_node = next((x for x in candidates if x.code == best_code), None)
                if selected_node:
                    return best_code, float(1 - selected_node.distance)
            
            # Fallback: Top 1 vector match
            top_match = candidates[0]
            return top_match.code, float(1 - top_match.distance)

        except Exception as e:
            print(f"Tagging error: {e}")
            return 'ERROR', 0.0

# Singleton instance
tagging_service = TaggingService()
