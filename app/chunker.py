import tiktoken
from typing import List, Dict
import re
from .config import Config

class TextChunker:
    def __init__(self):
        self.encoding = tiktoken.get_encoding("cl100k_base")  # GPT-4 encoding
    
    def chunk_text(self, text: str, max_tokens: int = None) -> List[Dict[str, str]]:
        """
        Chunk text into smaller pieces for vector embedding
        Returns list of dictionaries with 'text' and 'metadata'
        """
        if max_tokens is None:
            max_tokens = Config.CHUNK_SIZE
        
        # Split text into sentences first
        sentences = self._split_into_sentences(text)
        
        chunks = []
        current_chunk = ""
        current_tokens = 0
        
        for sentence in sentences:
            sentence_tokens = len(self.encoding.encode(sentence))
            
            # If adding this sentence would exceed the limit
            if current_tokens + sentence_tokens > max_tokens and current_chunk:
                chunks.append({
                    'text': current_chunk.strip(),
                    'token_count': current_tokens
                })
                current_chunk = sentence
                current_tokens = sentence_tokens
            else:
                current_chunk += " " + sentence if current_chunk else sentence
                current_tokens += sentence_tokens
        
        # Add the last chunk if it exists
        if current_chunk:
            chunks.append({
                'text': current_chunk.strip(),
                'token_count': current_tokens
            })
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences using regex"""
        # Split on sentence endings, but preserve abbreviations
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Clean up sentences
        cleaned_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:  # Filter out very short sentences
                cleaned_sentences.append(sentence)
        
        return cleaned_sentences
    
    def get_token_count(self, text: str) -> int:
        """Get the token count for a given text"""
        return len(self.encoding.encode(text))

# Global chunker instance
chunker = TextChunker()

def chunk_text(text: str, max_tokens: int = None) -> List[Dict[str, str]]:
    """Convenience function to chunk text"""
    return chunker.chunk_text(text, max_tokens)