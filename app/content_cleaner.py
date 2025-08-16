"""
Content Cleaner for Ad Copy Generation
Implements advanced content cleaning strategies without breaking existing functionality
"""

import re
import html
import unicodedata
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class CleaningResult:
    """Result of content cleaning operations"""
    cleaned_content: str
    original_length: int
    cleaned_length: int
    removed_html_tags: int
    normalized_characters: int
    deduplicated_sentences: int
    detected_language: str
    cleaning_metrics: Dict[str, any]

class ContentCleaner:
    """Advanced content cleaner with multiple cleaning strategies"""
    
    def __init__(self):
        # Common HTML tags to remove
        self.html_tags = [
            'script', 'style', 'nav', 'footer', 'header', 'aside', 'noscript',
            'iframe', 'embed', 'object', 'applet', 'form', 'button', 'input',
            'select', 'textarea', 'label', 'fieldset', 'legend', 'optgroup',
            'option', 'datalist', 'output', 'progress', 'meter', 'details',
            'summary', 'dialog', 'menu', 'menuitem', 'command', 'keygen'
        ]
        
        # Smart quote mappings
        self.quote_mappings = {
            '"': '"', '"': '"', ''': "'", ''': "'",
            '‹': '<', '›': '>', '«': '<<', '»': '>>',
            '–': '-', '—': '--', '…': '...'
        }
        
        # Currency symbol mappings
        self.currency_mappings = {
            '€': 'EUR', '£': 'GBP', '¥': 'JPY', '₹': 'INR',
            '₽': 'RUB', '₩': 'KRW', '₪': 'ILS', '₦': 'NGN'
        }
        
        # Common abbreviations to expand
        self.abbreviations = {
            'mr.': 'Mister', 'mrs.': 'Missus', 'dr.': 'Doctor',
            'prof.': 'Professor', 'inc.': 'Incorporated', 'corp.': 'Corporation',
            'llc': 'Limited Liability Company', 'ltd.': 'Limited',
            'co.': 'Company', 'st.': 'Street', 'ave.': 'Avenue',
            'blvd.': 'Boulevard', 'rd.': 'Road', 'ct.': 'Court'
        }
        
        # Language detection patterns (basic)
        self.language_patterns = {
            'english': {
                'common_words': ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'],
                'threshold': 0.3
            },
            'spanish': {
                'common_words': ['el', 'la', 'los', 'las', 'de', 'del', 'y', 'o', 'en', 'con', 'por', 'para'],
                'threshold': 0.3
            },
            'french': {
                'common_words': ['le', 'la', 'les', 'de', 'du', 'des', 'et', 'ou', 'en', 'avec', 'pour', 'sur'],
                'threshold': 0.3
            },
            'german': {
                'common_words': ['der', 'die', 'das', 'und', 'oder', 'in', 'mit', 'für', 'von', 'zu', 'bei', 'nach'],
                'threshold': 0.3
            }
        }
    
    def clean_content(self, content: str, aggressive_cleaning: bool = False) -> CleaningResult:
        """
        Clean content using all available cleaning strategies
        Returns CleaningResult with metrics and cleaned content
        """
        if not content:
            return CleaningResult(
                cleaned_content="",
                original_length=0,
                cleaned_length=0,
                removed_html_tags=0,
                normalized_characters=0,
                deduplicated_sentences=0,
                detected_language="unknown",
                cleaning_metrics={}
            )
        
        original_length = len(content)
        original_content = content
        
        # Step 1: HTML tag stripping
        content, html_tags_removed = self._strip_html_tags(content)
        
        # Step 2: Character normalization
        content, normalized_chars = self._normalize_characters(content)
        
        # Step 3: Text standardization
        content = self._standardize_text(content)
        
        # Step 4: Language detection
        detected_language = self._detect_language(content)
        
        # Step 5: Content deduplication
        content, deduplicated_count = self._deduplicate_content(content, aggressive=aggressive_cleaning)
        
        # Calculate final metrics
        cleaned_length = len(content)
        compression_ratio = (original_length - cleaned_length) / original_length if original_length > 0 else 0
        
        cleaning_metrics = {
            'compression_ratio': round(compression_ratio, 3),
            'html_tags_removed': html_tags_removed,
            'normalized_characters': normalized_chars,
            'deduplicated_sentences': deduplicated_count,
            'quality_score': self._calculate_quality_score(content),
            'readability_score': self._calculate_readability_score(content)
        }
        
        return CleaningResult(
            cleaned_content=content,
            original_length=original_length,
            cleaned_length=cleaned_length,
            removed_html_tags=html_tags_removed,
            normalized_characters=normalized_chars,
            deduplicated_sentences=deduplicated_count,
            detected_language=detected_language,
            cleaning_metrics=cleaning_metrics
        )
    
    def _strip_html_tags(self, content: str) -> Tuple[str, int]:
        """Remove HTML tags and count removed tags"""
        if not content:
            return content, 0
        
        original_length = len(content)
        
        # First, unescape HTML entities
        content = html.unescape(content)
        
        # Remove HTML tags using regex
        # This regex handles nested tags and malformed HTML
        tag_pattern = r'<[^>]*>'
        content = re.sub(tag_pattern, '', content)
        
        # Remove common HTML artifacts
        html_artifacts = [
            r'&[a-zA-Z0-9#]+;',  # HTML entities
            r'javascript:',       # JavaScript protocol
            r'data:',            # Data URLs
            r'vbscript:',        # VBScript protocol
        ]
        
        for pattern in html_artifacts:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)
        
        # Clean up whitespace after tag removal
        content = re.sub(r'\s+', ' ', content)
        content = content.strip()
        
        removed_tags = original_length - len(content)
        return content, removed_tags
    
    def _normalize_characters(self, content: str) -> Tuple[str, int]:
        """Normalize special characters for consistency"""
        if not content:
            return content, 0
        
        original_length = len(content)
        normalized_chars = 0
        
        # Normalize Unicode characters
        content = unicodedata.normalize('NFKC', content)
        
        # Replace smart quotes with regular quotes
        for smart_quote, regular_quote in self.quote_mappings.items():
            if smart_quote in content:
                content = content.replace(smart_quote, regular_quote)
                normalized_chars += 1
        
        # Normalize currency symbols (convert to text representation)
        for symbol, text in self.currency_mappings.items():
            if symbol in content:
                content = content.replace(symbol, f" {text} ")
                normalized_chars += 1
        
        # Normalize mathematical symbols
        math_mappings = {
            '×': ' x ', '÷': ' / ', '±': ' +/- ', '≤': ' <= ', '≥': ' >= ',
            '≠': ' != ', '≈': ' ~ ', '∞': ' infinity ', '√': ' sqrt ',
            '²': ' squared ', '³': ' cubed ', '¼': ' 1/4 ', '½': ' 1/2 ', '¾': ' 3/4 '
        }
        
        for symbol, text in math_mappings.items():
            if symbol in content:
                content = content.replace(symbol, text)
                normalized_chars += 1
        
        # Normalize common symbols
        symbol_mappings = {
            '©': ' Copyright ', '®': ' Registered ', '™': ' Trademark ',
            '→': ' -> ', '←': ' <- ', '↑': ' up ', '↓': ' down ',
            '♠': ' spades ', '♥': ' hearts ', '♦': ' diamonds ', '♣': ' clubs '
        }
        
        for symbol, text in symbol_mappings.items():
            if symbol in content:
                content = content.replace(symbol, text)
                normalized_chars += 1
        
        # Clean up multiple spaces created by replacements
        content = re.sub(r'\s+', ' ', content)
        content = content.strip()
        
        return content, normalized_chars
    
    def _standardize_text(self, content: str) -> str:
        """Standardize text formatting for better readability"""
        if not content:
            return content
        
        # Expand common abbreviations
        for abbr, full in self.abbreviations.items():
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(abbr) + r'\b'
            content = re.sub(pattern, full, content, flags=re.IGNORECASE)
        
        # Standardize number formatting
        # Add spaces around numbers followed by units
        content = re.sub(r'(\d+)([a-zA-Z]+)', r'\1 \2', content)
        
        # Standardize date formats (basic)
        # Convert MM/DD/YYYY to Month DD, YYYY
        date_pattern = r'(\d{1,2})/(\d{1,2})/(\d{4})'
        months = ['January', 'February', 'March', 'April', 'May', 'June',
                 'July', 'August', 'September', 'October', 'November', 'December']
        
        def date_replacer(match):
            month_idx = int(match.group(1)) - 1
            if 0 <= month_idx < 12:
                month = months[month_idx]
                day = match.group(2)
                year = match.group(3)
                return f"{month} {day}, {year}"
            return match.group(0)
        
        content = re.sub(date_pattern, date_replacer, content)
        
        # Standardize phone number formats
        # Convert (XXX) XXX-XXXX to XXX-XXX-XXXX
        phone_pattern = r'\((\d{3})\)\s*(\d{3})-(\d{4})'
        content = re.sub(phone_pattern, r'\1-\2-\3', content)
        
        # Standardize email addresses (ensure proper spacing)
        email_pattern = r'(\w+@\w+\.\w+)'
        content = re.sub(email_pattern, r' \1 ', content)
        
        # Clean up excessive punctuation
        content = re.sub(r'[!]{2,}', '!', content)  # Multiple exclamation marks
        content = re.sub(r'[?]{2,}', '?', content)  # Multiple question marks
        content = re.sub(r'[.]{3,}', '...', content)  # Multiple periods
        
        # Ensure proper sentence spacing
        content = re.sub(r'([.!?])\s*([A-Z])', r'\1 \2', content)
        
        # Clean up whitespace
        content = re.sub(r'\s+', ' ', content)
        content = content.strip()
        
        return content
    
    def _detect_language(self, content: str) -> str:
        """Detect the primary language of the content"""
        if not content:
            return "unknown"
        
        # Convert to lowercase for analysis
        content_lower = content.lower()
        words = re.findall(r'\b[a-zA-Z]+\b', content_lower)
        
        if not words:
            return "unknown"
        
        # Count matches for each language
        language_scores = {}
        
        for lang, patterns in self.language_patterns.items():
            matches = 0
            for word in patterns['common_words']:
                if word in content_lower:
                    matches += 1
            
            # Calculate score as percentage of common words found
            score = matches / len(patterns['common_words'])
            language_scores[lang] = score
        
        # Find the language with the highest score above threshold
        best_language = "unknown"
        best_score = 0
        
        for lang, score in language_scores.items():
            threshold = self.language_patterns[lang]['threshold']
            if score > threshold and score > best_score:
                best_score = score
                best_language = lang
        
        return best_language
    
    def _deduplicate_content(self, content: str, aggressive: bool = False) -> Tuple[str, int]:
        """Remove duplicate or very similar content"""
        if not content:
            return content, 0
        
        # Split into sentences
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
        
        if len(sentences) <= 1:
            return content, 0
        
        # Remove exact duplicates
        unique_sentences = []
        seen_sentences = set()
        exact_duplicates = 0
        
        for sentence in sentences:
            sentence_lower = sentence.lower().strip()
            if sentence_lower not in seen_sentences:
                unique_sentences.append(sentence)
                seen_sentences.add(sentence_lower)
            else:
                exact_duplicates += 1
        
        # If aggressive cleaning is enabled, also remove similar sentences
        if aggressive and len(unique_sentences) > 1:
            unique_sentences, similar_duplicates = self._remove_similar_sentences(unique_sentences)
            exact_duplicates += similar_duplicates
        else:
            similar_duplicates = 0
        
        # Reconstruct content
        cleaned_content = '. '.join(unique_sentences)
        if cleaned_content and not cleaned_content.endswith('.'):
            cleaned_content += '.'
        
        total_duplicates = exact_duplicates + similar_duplicates
        return cleaned_content, total_duplicates
    
    def _remove_similar_sentences(self, sentences: List[str]) -> Tuple[List[str], int]:
        """Remove sentences that are very similar (aggressive deduplication)"""
        if len(sentences) <= 1:
            return sentences, 0
        
        # Calculate similarity between sentences using word overlap
        def calculate_similarity(sent1: str, sent2: str) -> float:
            words1 = set(re.findall(r'\b\w+\b', sent1.lower()))
            words2 = set(re.findall(r'\b\w+\b', sent2.lower()))
            
            if not words1 or not words2:
                return 0.0
            
            intersection = len(words1.intersection(words2))
            union = len(words1.union(words2))
            
            return intersection / union if union > 0 else 0.0
        
        # Remove similar sentences (similarity > 0.7)
        unique_sentences = [sentences[0]]  # Keep first sentence
        similar_duplicates = 0
        
        for i in range(1, len(sentences)):
            current_sentence = sentences[i]
            is_similar = False
            
            for unique_sentence in unique_sentences:
                similarity = calculate_similarity(current_sentence, unique_sentence)
                if similarity > 0.7:  # High similarity threshold
                    is_similar = True
                    similar_duplicates += 1
                    break
            
            if not is_similar:
                unique_sentences.append(current_sentence)
        
        return unique_sentences, similar_duplicates
    
    def _calculate_quality_score(self, content: str) -> float:
        """Calculate content quality score after cleaning"""
        if not content:
            return 0.0
        
        score = 0.0
        
        # Length score (0-30 points)
        length = len(content)
        if 500 <= length <= 5000:
            score += 30
        elif length > 5000:
            score += 20
        elif length >= 200:
            score += 15
        elif length >= 100:
            score += 10
        
        # Sentence structure score (0-25 points)
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if len(sentences) > 3:
            avg_sentence_length = sum(len(s) for s in sentences) / len(sentences)
            if 10 < avg_sentence_length < 300:
                score += 25
            elif 5 < avg_sentence_length < 500:
                score += 15
            else:
                score += 5
        
        # Readability score (0-25 points)
        proper_sentences = sum(1 for s in sentences if s and s[0].isupper())
        if len(sentences) > 0:
            readability_score = (proper_sentences / len(sentences)) * 25
            score += readability_score
        
        # Cleanliness score (0-20 points)
        special_char_ratio = len(re.findall(r'[^\w\s\.\,\!\?\;\:\-\(\)]', content)) / len(content)
        if special_char_ratio < 0.1:
            score += 20
        elif special_char_ratio < 0.2:
            score += 10
        
        return max(0.0, min(1.0, score / 100))
    
    def _calculate_readability_score(self, content: str) -> float:
        """Calculate readability score using Flesch Reading Ease approximation"""
        if not content:
            return 0.0
        
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
        
        words = re.findall(r'\b\w+\b', content)
        syllables = self._count_syllables(content)
        
        if not words or not sentences:
            return 0.0
        
        # Flesch Reading Ease formula approximation
        avg_sentence_length = len(words) / len(sentences)
        avg_syllables_per_word = syllables / len(words)
        
        # Simplified Flesch score (0-100, higher is easier to read)
        flesch_score = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
        
        # Normalize to 0-1 range
        normalized_score = max(0.0, min(1.0, flesch_score / 100))
        
        return normalized_score
    
    def _count_syllables(self, text: str) -> int:
        """Approximate syllable count for readability calculation"""
        if not text:
            return 0
        
        # Simple syllable counting heuristic
        text = text.lower()
        count = 0
        vowels = 'aeiouy'
        on_vowel = False
        
        for char in text:
            is_vowel = char in vowels
            if is_vowel and not on_vowel:
                count += 1
            on_vowel = is_vowel
        
        # Adjust for common patterns
        if text.endswith('e'):
            count -= 1
        if count == 0:
            count = 1
        
        return count

# Global content cleaner instance
content_cleaner = ContentCleaner()

def clean_content(content: str, aggressive_cleaning: bool = False) -> CleaningResult:
    """Convenience function to clean content"""
    return content_cleaner.clean_content(content, aggressive_cleaning)
