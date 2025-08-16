"""
Semantic Content Validator for Ad Copy Generation
Provides content quality analysis without blocking existing functionality
"""

import json
import re
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from openai import OpenAI
import numpy as np

logger = logging.getLogger(__name__)

@dataclass
class SemanticValidationReport:
    """Report containing semantic validation results"""
    relevance_score: float  # 0.0-1.0: How relevant to business context
    coherence_score: float  # 0.0-1.0: How coherent content sections are
    business_entities: List[str]  # Extracted business-relevant terms
    content_density: float  # 0.0-1.0: Information density vs. noise
    validation_timestamp: datetime = field(default_factory=datetime.now)
    
    def get_quality_summary(self) -> str:
        """Get human-readable quality summary"""
        if self.relevance_score > 0.8 and self.coherence_score > 0.7:
            return "High Quality"
        elif self.relevance_score > 0.6 and self.coherence_score > 0.5:
            return "Medium Quality"
        else:
            return "Low Quality - Consider Re-scraping"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for logging/API responses"""
        return {
            "relevance_score": round(self.relevance_score, 3),
            "coherence_score": round(self.coherence_score, 3),
            "business_entities": self.business_entities,
            "content_density": round(self.content_density, 3),
            "quality_summary": self.get_quality_summary(),
            "timestamp": self.validation_timestamp.isoformat()
        }

class SemanticValidator:
    """Validates content semantics without blocking existing functionality"""
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """Initialize semantic validator"""
        try:
            self.openai_client = OpenAI(api_key=openai_api_key)
            self.enabled = True
            logger.info("Semantic validator initialized successfully")
        except Exception as e:
            logger.warning(f"Semantic validator initialization failed: {e}")
            self.enabled = False
    
    def validate_content_semantics(self, content: str, business_context: str = None) -> SemanticValidationReport:
        """Validate content semantics - non-blocking validation only"""
        if not self.enabled:
            return self._get_default_report()
        
        try:
            return SemanticValidationReport(
                relevance_score=self._calculate_relevance(content, business_context),
                coherence_score=self._calculate_coherence(content),
                business_entities=self._extract_business_entities(content),
                content_density=self._calculate_content_density(content)
            )
        except Exception as e:
            logger.warning(f"Semantic validation failed: {e}")
            return self._get_default_report()
    
    def _calculate_relevance(self, content: str, business_context: str = None) -> float:
        """Calculate how relevant scraped content is to business context"""
        if not business_context or not content:
            return 0.5  # Neutral score if no context
        
        try:
            # Limit content length for cost efficiency
            content_sample = content[:1000] if len(content) > 1000 else content
            
            # Get embeddings for both content and business context
            content_embedding = self.openai_client.embeddings.create(
                model="text-embedding-3-small",
                input=content_sample
            ).data[0].embedding
            
            context_embedding = self.openai_client.embeddings.create(
                model="text-embedding-3-small",
                input=business_context
            ).data[0].embedding
            
            # Calculate cosine similarity
            similarity = self._cosine_similarity(content_embedding, context_embedding)
            return max(0.0, min(1.0, similarity))  # Ensure 0.0-1.0 range
            
        except Exception as e:
            logger.warning(f"Relevance calculation failed: {e}")
            return 0.5  # Neutral score if calculation fails
    
    def _calculate_coherence(self, content: str) -> float:
        """Calculate how coherent different parts of content are"""
        if not content or len(content) < 200:
            return 1.0  # Short content is always coherent
        
        try:
            # Split content into chunks
            chunks = self._split_into_chunks(content, chunk_size=200)
            
            if len(chunks) < 2:
                return 1.0  # Single chunk is always coherent
            
            # Get embeddings for all chunks
            chunk_embeddings = []
            for chunk in chunks:
                try:
                    embedding = self.openai_client.embeddings.create(
                        model="text-embedding-3-small",
                        input=chunk
                    ).data[0].embedding
                    chunk_embeddings.append(embedding)
                except Exception as e:
                    logger.warning(f"Chunk embedding failed: {e}")
                    continue
            
            if len(chunk_embeddings) < 2:
                return 0.5  # Can't calculate coherence with insufficient embeddings
            
            # Calculate average similarity between adjacent chunks
            similarities = []
            for i in range(len(chunk_embeddings) - 1):
                sim = self._cosine_similarity(chunk_embeddings[i], chunk_embeddings[i + 1])
                similarities.append(sim)
            
            coherence = sum(similarities) / len(similarities) if similarities else 0.5
            return max(0.0, min(1.0, coherence))
            
        except Exception as e:
            logger.warning(f"Coherence calculation failed: {e}")
            return 0.5
    
    def _extract_business_entities(self, content: str) -> List[str]:
        """Extract business-relevant entities from content"""
        if not content:
            return []
        
        try:
            # Use OpenAI to extract business entities
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Extract business-relevant entities from the text. Return only a JSON array of strings. Focus on company names, products, services, locations, and business terms."},
                    {"role": "user", "content": f"Extract business entities from: {content[:1000]}"}
                ],
                max_tokens=200,
                temperature=0.1
            )
            
            try:
                entities = json.loads(response.choices[0].message.content)
                if isinstance(entities, list):
                    return [str(entity) for entity in entities if entity]
                else:
                    return []
            except json.JSONDecodeError:
                # Fallback: extract simple business terms
                return self._fallback_entity_extraction(content)
                
        except Exception as e:
            logger.warning(f"Entity extraction failed: {e}")
            return self._fallback_entity_extraction(content)
    
    def _fallback_entity_extraction(self, content: str) -> List[str]:
        """Fallback entity extraction using regex patterns"""
        entities = []
        
        # Extract potential business terms
        business_patterns = [
            r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Inc|Corp|LLC|Ltd|Company|Store|Shop|Market|Service|Delivery)\b',
            r'\b\d+(?:,\d+)*\s+(?:products|stores|cities|locations|users|customers)\b',
            r'\b(?:free|fast|quality|guarantee|delivery|pickup|online|digital|mobile)\b'
        ]
        
        for pattern in business_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            entities.extend(matches)
        
        return list(set(entities))[:10]  # Limit to 10 unique entities
    
    def _calculate_content_density(self, content: str) -> float:
        """Calculate information density vs. noise"""
        if not content:
            return 0.0
        
        try:
            # Remove common noise patterns
            cleaned = re.sub(r'\s+', ' ', content)  # Normalize whitespace
            cleaned = re.sub(r'[^\w\s]', '', cleaned)  # Remove punctuation
            
            words = cleaned.split()
            if not words:
                return 0.0
            
            # Calculate unique word ratio (higher = more diverse information)
            unique_words = set(words)
            density = len(unique_words) / len(words)
            
            # Normalize to 0.0-1.0 scale with better range
            normalized_density = min(1.0, density * 1.5)  # Scale factor for better range
            return max(0.0, min(1.0, normalized_density))
            
        except Exception as e:
            logger.warning(f"Density calculation failed: {e}")
            return 0.5
    
    def _split_into_chunks(self, content: str, chunk_size: int = 200) -> List[str]:
        """Split content into manageable chunks"""
        if not content:
            return []
        
        chunks = []
        words = content.split()
        
        for i in range(0, len(words), chunk_size):
            chunk = ' '.join(words[i:i + chunk_size])
            if chunk.strip():
                chunks.append(chunk)
        
        return chunks
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            vec1 = np.array(vec1)
            vec2 = np.array(vec2)
            
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            logger.warning(f"Cosine similarity calculation failed: {e}")
            return 0.0
    
    def _get_default_report(self) -> SemanticValidationReport:
        """Return default report when validation is disabled or fails"""
        return SemanticValidationReport(
            relevance_score=0.5,
            coherence_score=0.5,
            business_entities=[],
            content_density=0.5
        )

# Convenience function for easy integration
def validate_content_semantics(content: str, business_context: str = None, openai_api_key: str = None) -> SemanticValidationReport:
    """Convenience function to validate content semantics"""
    validator = SemanticValidator(openai_api_key)
    return validator.validate_content_semantics(content, business_context)
