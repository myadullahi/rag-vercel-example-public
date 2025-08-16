import openai
from typing import Dict, Optional, List
import logging
import re
from .config import Config
from .cache import cache_product_detection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ProductTypeDetector:
    def __init__(self):
        if not Config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required. Please set it in your .env file.")
        
        self.client = openai.OpenAI(api_key=Config.OPENAI_API_KEY)
        
        # Predefined product categories for fallback
        self.product_categories = {
            'technology': ['software', 'app', 'platform', 'digital', 'tech', 'computer', 'mobile', 'web'],
            'ecommerce': ['shop', 'store', 'retail', 'buy', 'purchase', 'shopping', 'marketplace'],
            'food': ['restaurant', 'food', 'dining', 'kitchen', 'cafe', 'bar', 'grill', 'pizza'],
            'automotive': ['car', 'vehicle', 'auto', 'motor', 'drive', 'transport', 'dealership'],
            'healthcare': ['medical', 'health', 'doctor', 'hospital', 'clinic', 'pharmacy', 'wellness'],
            'education': ['school', 'university', 'college', 'course', 'training', 'learning', 'education'],
            'finance': ['bank', 'financial', 'investment', 'insurance', 'credit', 'loan', 'money'],
            'travel': ['hotel', 'travel', 'tourism', 'vacation', 'booking', 'resort', 'airline'],
            'entertainment': ['movie', 'game', 'music', 'streaming', 'entertainment', 'media'],
            'real_estate': ['property', 'real estate', 'housing', 'apartment', 'home', 'rent'],
            'professional_services': ['consulting', 'legal', 'accounting', 'design', 'marketing', 'agency']
        }
    
    @cache_product_detection
    def detect_product_type(self, content: str, title: str = "", description: str = "", url: str = "") -> str:
        """
        Robust product type detection with multiple fallback strategies
        Returns a descriptive product type
        """
        try:
            # Strategy 1: AI-based detection
            ai_detection = self._ai_detect_product_type(content, title, description)
            if ai_detection and ai_detection.lower() not in ['unknown', 'not specified', 'n/a']:
                logger.info(f"AI detected product type: {ai_detection}")
                return ai_detection
            
            # Strategy 2: Keyword-based detection
            keyword_detection = self._keyword_detect_product_type(content, title, description, url)
            if keyword_detection:
                logger.info(f"Keyword detected product type: {keyword_detection}")
                return keyword_detection
            
            # Strategy 3: URL-based detection
            url_detection = self._url_detect_product_type(url)
            if url_detection:
                logger.info(f"URL detected product type: {url_detection}")
                return url_detection
            
            # Strategy 4: Domain-based fallback
            domain_detection = self._domain_detect_product_type(url)
            if domain_detection:
                logger.info(f"Domain detected product type: {domain_detection}")
                return domain_detection
            
            # Final fallback
            logger.warning("All detection strategies failed, using generic fallback")
            return "Product/Service"
            
        except Exception as e:
            logger.error(f"Error in product type detection: {e}")
            return "Product/Service"
    
    def _ai_detect_product_type(self, content: str, title: str, description: str) -> Optional[str]:
        """AI-based product type detection"""
        try:
            context = f"Title: {title}\nDescription: {description}\nContent: {content[:2000]}"
            
            prompt = f"""
            Analyze the following website content and determine the primary product or service type.
            
            CONTENT:
            {context}
            
            Based on this content, what is the main product or service this website offers?
            
            Choose from these categories or provide a specific description:
            - Technology/Software
            - E-commerce/Retail
            - Food & Beverage
            - Automotive
            - Healthcare/Medical
            - Education/Training
            - Financial Services
            - Travel/Tourism
            - Entertainment/Media
            - Real Estate
            - Professional Services
            - Manufacturing/Industrial
            - Non-profit/Charity
            - Government/Public Service
            - Other (specify)
            
            Provide a clear, specific answer in 2-4 words that best describes the product or service.
            If you cannot determine the product type, respond with "Unknown".
            """
            
            response = self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing website content and categorizing products/services. Provide clear, specific product type descriptions."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=50,
                temperature=0.3
            )
            
            result = response.choices[0].message.content.strip()
            return result if result.lower() != "unknown" else None
            
        except Exception as e:
            logger.error(f"AI detection failed: {e}")
            return None
    
    def _keyword_detect_product_type(self, content: str, title: str, description: str, url: str) -> Optional[str]:
        """Keyword-based product type detection"""
        try:
            # Combine all text for analysis
            all_text = f"{title} {description} {content} {url}".lower()
            
            # Count matches for each category
            category_scores = {}
            for category, keywords in self.product_categories.items():
                score = sum(1 for keyword in keywords if keyword in all_text)
                if score > 0:
                    category_scores[category] = score
            
            if category_scores:
                # Get the category with highest score
                best_category = max(category_scores, key=category_scores.get)
                return self._format_category_name(best_category)
            
            return None
            
        except Exception as e:
            logger.error(f"Keyword detection failed: {e}")
            return None
    
    def _url_detect_product_type(self, url: str) -> Optional[str]:
        """URL-based product type detection"""
        try:
            url_lower = url.lower()
            
            # Common URL patterns
            url_patterns = {
                'technology': ['github.com', 'stackoverflow.com', 'techcrunch.com', 'wired.com'],
                'ecommerce': ['amazon.com', 'ebay.com', 'etsy.com', 'shopify.com'],
                'food': ['yelp.com', 'grubhub.com', 'doordash.com', 'ubereats.com'],
                'automotive': ['carfax.com', 'autotrader.com', 'cars.com', 'edmunds.com'],
                'healthcare': ['webmd.com', 'mayoclinic.org', 'healthline.com', 'medlineplus.gov'],
                'education': ['coursera.org', 'udemy.com', 'khanacademy.org', 'edx.org'],
                'finance': ['bankofamerica.com', 'chase.com', 'wellsfargo.com', 'fidelity.com'],
                'travel': ['booking.com', 'expedia.com', 'airbnb.com', 'tripadvisor.com'],
                'entertainment': ['netflix.com', 'spotify.com', 'youtube.com', 'twitch.tv'],
                'real_estate': ['zillow.com', 'realtor.com', 'redfin.com', 'trulia.com']
            }
            
            for category, domains in url_patterns.items():
                if any(domain in url_lower for domain in domains):
                    return self._format_category_name(category)
            
            return None
            
        except Exception as e:
            logger.error(f"URL detection failed: {e}")
            return None
    
    def _domain_detect_product_type(self, url: str) -> Optional[str]:
        """Domain-based fallback detection"""
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc.lower()
            
            # Extract domain keywords
            domain_parts = domain.split('.')
            if len(domain_parts) >= 2:
                main_domain = domain_parts[-2]  # e.g., 'apple' from 'apple.com'
                
                # Simple domain keyword matching
                if any(keyword in main_domain for keyword in ['tech', 'app', 'soft']):
                    return "Technology/Software"
                elif any(keyword in main_domain for keyword in ['shop', 'store', 'buy']):
                    return "E-commerce/Retail"
                elif any(keyword in main_domain for keyword in ['food', 'rest', 'dine']):
                    return "Food & Beverage"
                elif any(keyword in main_domain for keyword in ['car', 'auto', 'drive']):
                    return "Automotive"
                elif any(keyword in main_domain for keyword in ['health', 'med', 'doc']):
                    return "Healthcare/Medical"
                elif any(keyword in main_domain for keyword in ['edu', 'learn', 'school']):
                    return "Education/Training"
                elif any(keyword in main_domain for keyword in ['bank', 'fin', 'money']):
                    return "Financial Services"
                elif any(keyword in main_domain for keyword in ['travel', 'hotel', 'trip']):
                    return "Travel/Tourism"
                elif any(keyword in main_domain for keyword in ['entertain', 'media', 'news']):
                    return "Entertainment/Media"
                elif any(keyword in main_domain for keyword in ['real', 'property', 'home']):
                    return "Real Estate"
            
            return None
            
        except Exception as e:
            logger.error(f"Domain detection failed: {e}")
            return None
    
    def _format_category_name(self, category: str) -> str:
        """Format category name for display"""
        category_map = {
            'technology': 'Technology/Software',
            'ecommerce': 'E-commerce/Retail',
            'food': 'Food & Beverage',
            'automotive': 'Automotive',
            'healthcare': 'Healthcare/Medical',
            'education': 'Education/Training',
            'finance': 'Financial Services',
            'travel': 'Travel/Tourism',
            'entertainment': 'Entertainment/Media',
            'real_estate': 'Real Estate',
            'professional_services': 'Professional Services'
        }
        return category_map.get(category, category.title())
    
    def get_product_suggestions(self, content: str) -> Dict[str, str]:
        """
        Get multiple product type suggestions with confidence levels
        Returns a dictionary with product types and descriptions
        """
        try:
            prompt = f"""
            Analyze the following website content and provide 3 different ways to describe the product or service.
            
            CONTENT:
            {content[:2000]}
            
            Provide 3 different product type descriptions:
            1. A broad category (e.g., "Technology", "Retail")
            2. A specific product type (e.g., "Mobile Apps", "Online Clothing Store")
            3. A benefit-focused description (e.g., "Time-saving Software", "Fashion Retail")
            
            Format as JSON:
            {{
                "broad_category": "description",
                "specific_type": "description", 
                "benefit_focused": "description"
            }}
            """
            
            response = self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing website content. Provide multiple perspectives on product categorization."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.3
            )
            
            import json
            suggestions = json.loads(response.choices[0].message.content.strip())
            logger.info(f"Product suggestions: {suggestions}")
            return suggestions
            
        except Exception as e:
            logger.error(f"Error getting product suggestions: {e}")
            return {
                "broad_category": "Product/Service",
                "specific_type": "Product/Service", 
                "benefit_focused": "Product/Service"
            }

# Global detector instance - lazy loaded to avoid import issues
_detector_instance = None

def _get_detector():
    """Get or create the global detector instance"""
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = ProductTypeDetector()
    return _detector_instance

def detect_product_type(content: str, title: str = "", description: str = "", url: str = "") -> str:
    """Convenience function to detect product type"""
    detector = _get_detector()
    return detector.detect_product_type(content, title, description, url)

def get_product_suggestions(content: str) -> Dict[str, str]:
    """Convenience function to get product suggestions"""
    detector = _get_detector()
    return detector.get_product_suggestions(content) 