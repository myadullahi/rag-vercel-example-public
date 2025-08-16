"""
Enhanced Web Scraper for Ad Copy Context Extraction
==================================================

This module provides enhanced web scraping capabilities specifically designed
to extract content that's most relevant for ad copy generation. It includes
fallback to the original scraper if the enhanced approach fails.
"""

import requests
from bs4 import BeautifulSoup
import re
import time
from typing import Dict, Optional, List, Tuple
from urllib.parse import urlparse
import logging
from .config import Config
import time
import random
import json
from urllib.parse import urljoin

# Import the original scraper for fallback
from .scraper import WebScraper as OriginalWebScraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedWebScraper:
    """
    Enhanced web scraper specifically designed for ad copy context extraction.
    Falls back to original scraper if enhanced approach fails.
    """
    
    def __init__(self):
        self.original_scraper = OriginalWebScraper()
        self.session = requests.Session()
        
        # Extended user agents for better compatibility
        self.user_agents = [
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (Linux; Android 14; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'
        ]
        
        # Ad copy specific content selectors
        self.ad_copy_selectors = {
            'product_descriptions': [
                '.product-description', '.product-info', '.product-details',
                '[data-product-description]', '.item-description', '.product-summary',
                '.description', '.product-text', '.product-content',
                'p[class*="description"]', 'div[class*="description"]',
                'section[class*="product"]', 'article[class*="product"]'
            ],
            'value_propositions': [
                '.value-prop', '.value-proposition', '.benefits', '.features',
                '.why-choose', '.advantages', '.selling-points', '.highlights',
                '.benefit', '.feature', '.advantage', '.selling-point',
                '[class*="benefit"]', '[class*="feature"]', '[class*="advantage"]',
                'h2[class*="benefit"]', 'h3[class*="benefit"]', 'h4[class*="benefit"]'
            ],
            'target_audience': [
                '.audience', '.target-audience', '.for-you', '.perfect-for',
                '.ideal-for', '.designed-for', '.made-for', '.created-for',
                '[class*="audience"]', '[class*="target"]', '[class*="customer"]',
                'p[class*="audience"]', 'div[class*="audience"]'
            ],
            'marketing_copy': [
                '.marketing', '.ad-copy', '.promotional', '.campaign',
                '.hero-text', '.banner-text', '.promo-text', '.ad-text',
                '[class*="marketing"]', '[class*="promo"]', '[class*="ad"]',
                '.cta', '.call-to-action', '.action', '.button-text'
            ],
            'brand_messaging': [
                '.brand', '.brand-message', '.brand-story', '.about-us',
                '.our-story', '.mission', '.vision', '.values',
                '[class*="brand"]', '[class*="story"]', '[class*="mission"]',
                'section[class*="about"]', 'article[class*="about"]'
            ],
            'testimonials_reviews': [
                '.testimonial', '.review', '.customer-review', '.user-review',
                '.feedback', '.rating', '.stars', '.customer-feedback',
                '[class*="testimonial"]', '[class*="review"]', '[class*="rating"]',
                '.social-proof', '.proof', '.evidence'
            ],
            'cta_buttons': [
                '.cta', '.call-to-action', '.action-button', '.button',
                '.btn', '.cta-button', '.action-btn', '.primary-button',
                '[class*="cta"]', '[class*="action"]', '[class*="button"]',
                'a[class*="cta"]', 'button[class*="cta"]'
            ]
        }
        
        # Content priority weights for scoring
        self.content_weights = {
            'product_descriptions': 0.25,
            'value_propositions': 0.20,
            'target_audience': 0.15,
            'marketing_copy': 0.20,
            'brand_messaging': 0.10,
            'testimonials_reviews': 0.05,
            'cta_buttons': 0.05
        }
        
        self._update_headers()
    
    def _update_headers(self):
        """Update session headers with random user agent"""
        user_agent = random.choice(self.user_agents)
        self.session.headers.update({
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
    
    def extract_ad_copy_context(self, url: str, use_fallback: bool = True) -> Dict[str, str]:
        """
        Extract content specifically optimized for ad copy generation.
        Falls back to original scraper if enhanced approach fails.
        """
        try:
            logger.info(f"Enhanced scraper: Extracting ad copy context from {url}")
            
            # Try enhanced extraction first
            enhanced_result = self._extract_enhanced_content(url)
            
            if enhanced_result and self._validate_enhanced_content(enhanced_result):
                logger.info("Enhanced scraper: Successfully extracted ad copy context")
                return enhanced_result
            else:
                logger.warning("Enhanced scraper: Enhanced extraction failed, using fallback")
                
                if use_fallback:
                    # Fallback to original scraper
                    fallback_result = self.original_scraper.extract_text_from_url(url)
                    logger.info("Enhanced scraper: Using original scraper fallback")
                    return fallback_result
                else:
                    raise Exception("Enhanced extraction failed and fallback disabled")
                    
        except Exception as e:
            logger.error(f"Enhanced scraper error: {e}")
            if use_fallback:
                logger.info("Enhanced scraper: Falling back to original scraper due to error")
                return self.original_scraper.extract_text_from_url(url)
            else:
                raise
    
    def _extract_enhanced_content(self, url: str) -> Optional[Dict[str, str]]:
        """Extract content using ad copy specific selectors"""
        try:
            # Get page content
            response = self.session.get(url, timeout=30, allow_redirects=True)
            response.raise_for_status()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract ad copy relevant content
            ad_copy_content = self._extract_ad_copy_sections(soup)
            
            # Extract metadata
            title = self._extract_title(soup)
            description = self._extract_description(soup)
            keywords = self._extract_keywords(soup)
            
            # Combine and clean content
            combined_content = self._combine_ad_copy_content(ad_copy_content, soup)
            cleaned_content = self._clean_ad_copy_content(combined_content)
            
            # Truncate if needed
            if len(cleaned_content) > Config.MAX_CONTENT_LENGTH:
                cleaned_content = cleaned_content[:Config.MAX_CONTENT_LENGTH]
            
            domain = urlparse(url).netloc.lower()
            
            return {
                'content': cleaned_content,
                'title': title,
                'description': description,
                'keywords': keywords,
                'url': url,
                'domain': domain,
                'extraction_method': 'enhanced_ad_copy'
            }
            
        except Exception as e:
            logger.error(f"Enhanced content extraction failed: {e}")
            return None
    
    def _extract_ad_copy_sections(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """Extract content from ad copy relevant sections"""
        sections = {}
        
        for section_name, selectors in self.ad_copy_selectors.items():
            sections[section_name] = []
            
            for selector in selectors:
                try:
                    elements = soup.select(selector)
                    for element in elements:
                        text = element.get_text(separator=' ', strip=True)
                        if len(text) > 20:  # Only keep substantial content
                            sections[section_name].append(text)
                except Exception as e:
                    logger.debug(f"Selector {selector} failed: {e}")
                    continue
        
        return sections
    
    def _combine_ad_copy_content(self, sections: Dict[str, List[str]], soup: BeautifulSoup = None) -> str:
        """Combine ad copy sections with intelligent prioritization"""
        combined_parts = []
        
        # Add content in order of importance
        for section_name in self.content_weights.keys():
            if section_name in sections and sections[section_name]:
                # Add section header for context
                section_header = f"\n--- {section_name.replace('_', ' ').title()} ---\n"
                combined_parts.append(section_header)
                
                # Add content from this section
                for content in sections[section_name][:3]:  # Limit to top 3 items per section
                    combined_parts.append(content)
        
        # If no ad copy specific content found, fall back to general content
        if not combined_parts and soup:
            logger.warning("No ad copy specific content found, using general content")
            # Extract general content as fallback
            general_content = self._extract_general_content(soup)
            combined_parts.append(general_content)
        
        return '\n\n'.join(combined_parts)
    
    def _extract_general_content(self, soup: BeautifulSoup) -> str:
        """Extract general content as fallback"""
        content_parts = []
        
        # Look for main content areas
        main_selectors = [
            'main', 'article', '[role="main"]', '.main-content', '.content',
            '.post-content', '.entry-content', '.article-content'
        ]
        
        for selector in main_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text(separator=' ', strip=True)
                if len(text) > 100:
                    content_parts.append(text)
        
        # If still no content, get all text
        if not content_parts:
            content_parts.append(soup.get_text(separator=' ', strip=True))
        
        return '\n\n'.join(content_parts)
    
    def _clean_ad_copy_content(self, content: str) -> str:
        """Clean and normalize ad copy content"""
        # Remove extra whitespace
        content = re.sub(r'\s+', ' ', content)
        
        # Remove common unwanted patterns
        unwanted_patterns = [
            r'cookie|privacy|terms|conditions',
            r'subscribe|newsletter|sign up',
            r'©|copyright|all rights reserved',
            r'loading|please wait|javascript',
            r'error|not found|page unavailable',
            r'blocked|access denied|forbidden',
            r'menu|navigation|search|skip to'
        ]
        
        for pattern in unwanted_patterns:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)
        
        # Remove excessive punctuation
        content = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)]', '', content)
        
        # Remove multiple newlines
        content = re.sub(r'\n\s*\n', '\n', content)
        
        return content.strip()
    
    def _validate_enhanced_content(self, result: Dict[str, str]) -> bool:
        """Validate that enhanced content is useful for ad copy generation"""
        content = result.get('content', '')
        
        if not content or len(content) < 100:
            return False
        
        # Check for ad copy relevant keywords
        ad_copy_keywords = [
            'benefit', 'feature', 'advantage', 'value', 'quality',
            'premium', 'exclusive', 'limited', 'offer', 'deal',
            'experience', 'enjoy', 'discover', 'explore', 'try',
            'best', 'top', 'leading', 'trusted', 'loved',
            'customer', 'user', 'review', 'rating', 'testimonial'
        ]
        
        content_lower = content.lower()
        keyword_matches = sum(1 for keyword in ad_copy_keywords if keyword in content_lower)
        
        # If we find at least 3 ad copy relevant keywords, consider it valid
        return keyword_matches >= 3
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        title = soup.find('title')
        if title:
            return title.get_text(strip=True)
        
        # Fallback to h1
        h1 = soup.find('h1')
        if h1:
            return h1.get_text(strip=True)
        
        return ""
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract page description"""
        # Try meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            return meta_desc['content']
        
        # Try Open Graph description
        og_desc = soup.find('meta', attrs={'property': 'og:description'})
        if og_desc and og_desc.get('content'):
            return og_desc['content']
        
        return ""
    
    def _extract_keywords(self, soup: BeautifulSoup) -> str:
        """Extract page keywords"""
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords and meta_keywords.get('content'):
            return meta_keywords['content']
        
        return ""

# Convenience function for easy switching between scrapers
def extract_text_from_url(url: str, use_enhanced: bool = True, use_fallback: bool = True) -> Dict[str, str]:
    """
    Extract text from URL with option to use enhanced scraper or original scraper.
    
    Args:
        url: URL to scrape
        use_enhanced: Whether to use enhanced scraper (default: True)
        use_fallback: Whether to fallback to original scraper if enhanced fails (default: True)
    
    Returns:
        Dictionary with extracted content and metadata
    """
    if use_enhanced:
        enhanced_scraper = EnhancedWebScraper()
        return enhanced_scraper.extract_ad_copy_context(url, use_fallback=use_fallback)
    else:
        original_scraper = OriginalWebScraper()
        return original_scraper.extract_text_from_url(url) 