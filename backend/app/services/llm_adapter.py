import os
import hashlib
from abc import ABC, abstractmethod
from django.core.cache import cache

class BaseLLMProvider(ABC):
    @abstractmethod
    def select_best_candidate(self, text, candidates):
        """
        candidates: List of dicts {'code': str, 'description': str}
        Returns: selected_code (str) or None
        """
        pass

class OpenAIProvider(BaseLLMProvider):
    def __init__(self, api_key):
        self.api_key = api_key
        # Initialize OpenAI client here
        # self.client = OpenAI(api_key=api_key)

    def select_best_candidate(self, text, candidates):
        print(f"OpenAI: Selecting best from {len(candidates)} candidates for text: {text[:30]}...")
        # Stub: Implement actual API call here
        # Prompt: "Given text X and candidates Y, select best code."
        return candidates[0]['code'] if candidates else None

class GeminiProvider(BaseLLMProvider):
    def __init__(self, api_key):
        self.api_key = api_key
        # Initialize Gemini client here

    def select_best_candidate(self, text, candidates):
        print(f"Gemini: Selecting best from {len(candidates)} candidates.")
        # Stub
        return candidates[0]['code'] if candidates else None

class MockProvider(BaseLLMProvider):
    def select_best_candidate(self, text, candidates):
        print("MockLLM: Returning first candidate.")
        return candidates[0]['code'] if candidates else None

class LLMService:
    def __init__(self):
        self.provider_name = os.environ.get('LLM_PROVIDER', 'mock').lower()
        self.api_key = os.environ.get('LLM_API_KEY')
        
        if self.provider_name == 'openai':
            self.provider = OpenAIProvider(self.api_key)
        elif self.provider_name == 'gemini':
            self.provider = GeminiProvider(self.api_key)
        else:
            self.provider = MockProvider()

    def _get_cache_key(self, text):
        return f"llm_selection_{hashlib.md5(text.encode()).hexdigest()}"

    def select_best_node(self, text, candidates):
        """
        Orchestrates the selection process with caching.
        candidates: List of {'code': ..., 'topic': ..., 'subtopic': ...}
        """
        if not candidates:
            return None

        cache_key = self._get_cache_key(text)
        cached_result = cache.get(cache_key)
        
        if cached_result:
            print("LLMService: Returning cached result.")
            return cached_result

        # Format candidates for the provider
        # Combining topic+subtopic for better context
        formatted_candidates = [
            {
                'code': c['code'],
                'description': f"{c['topic']} - {c['subtopic']}"
            } 
            for c in candidates
        ]

        selected_code = self.provider.select_best_candidate(text, formatted_candidates)

        if selected_code:
            # Cache for 24 hours
            cache.set(cache_key, selected_code, 60*60*24)
            
        return selected_code

# Singleton
llm_service = LLMService()
