import requests
from bs4 import BeautifulSoup
import re
import time
from typing import Dict, Optional, List
from urllib.parse import urlparse
import logging
from .config import Config
import time
import random
import json
from urllib.parse import urljoin
from .content_cleaner import clean_content, CleaningResult

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebScraper:
    def __init__(self):
        self.session = requests.Session()
        # Extended user agents including mobile and modern browsers
        self.user_agents = [
            # Desktop browsers
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            # Mobile browsers
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (Linux; Android 14; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
            'Mozilla/5.0 (iPad; CPU OS 17_1_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
        ]
        
        # Initialize with random user agent
        self._update_headers()
    
    def _update_headers(self):
        """Update session headers with random user agent and realistic headers"""
        user_agent = random.choice(self.user_agents)
        
        # Different header sets for different strategies
        self.session.headers.update({
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"macOS"'
        })
    
    def extract_text_from_url(self, url: str) -> Dict[str, str]:
        """
        Extract text content and metadata from a URL with advanced anti-bot bypass
        Returns a dictionary with 'content', 'title', 'description', and 'keywords'
        """
        domain = urlparse(url).netloc.lower()
        
        try:
            # Try multiple strategies in order of success probability
            strategies = [
                self._strategy_standard,
                self._strategy_mobile_emulation,
                self._strategy_api_endpoints,
                self._strategy_sitemap_extraction,
                self._strategy_selenium_browser,  # New strategy for anti-bot protection
                self._strategy_aggressive_parsing  # Fallback for difficult sites
            ]
            
            best_content = None
            best_score = 0
            
            for i, strategy in enumerate(strategies):
                try:
                    logger.info(f"Trying strategy {i+1}/{len(strategies)}: {strategy.__name__}")
                    content_data = strategy(url)
                    
                    # Debug: Log content preview
                    content_preview = content_data['content'][:100] if content_data['content'] else "No content"
                    logger.info(f"Strategy {i+1} content preview: {content_preview}")
                    
                    # Score the content based on quality and length
                    # Be more lenient for aggressive strategies
                    is_aggressive = strategy.__name__ in ['_strategy_aggressive_parsing', '_strategy_selenium_browser']
                    score = self._score_content_quality(content_data['content'], aggressive_mode=is_aggressive)
                    logger.info(f"Strategy {i+1} score: {score}")
                    
                    if score > best_score:
                        best_score = score
                        best_content = content_data
                        logger.info(f"Strategy {i+1} produced better content (score: {score})")
                    
                    # If we have good content, we can stop
                    if score > 0.7:
                        break
                        
                except Exception as e:
                    logger.warning(f"Strategy {i+1} failed: {e}")
                    continue
            
            if not best_content:
                raise Exception("Failed to extract any content from the website. The site may be blocking automated access or the content is not accessible.")
            
            # Validate that we have meaningful content
            content = best_content['content']
            if not content or len(content.strip()) < 200:
                raise Exception("Insufficient content extracted. The website may be blocking access or the content is not properly accessible.")
            
            # Check for corrupted or garbled content
            if self._is_content_corrupted(content):
                special_char_ratio = len(re.findall(r'[^\w\s\.\,\!\?\;\:\-\(\)]', content)) / len(content) if content else 1
                logger.error(f"Content appears corrupted. Special char ratio: {special_char_ratio}")
                raise Exception("Content appears to be corrupted or garbled. The website may be using anti-bot protection.")
            
            # Finalize and return content
            final_content = self._finalize_content(best_content)
            
            # Step 1.7: Advanced content cleaning (new enhancement)
            logger.info("Step 1.7: Performing advanced content cleaning")
            try:
                # Apply advanced content cleaning
                cleaning_result = clean_content(
                    content=final_content['content'],
                    aggressive_cleaning=False  # Conservative cleaning by default
                )
                
                # Update content with cleaned version
                final_content['content'] = cleaning_result.cleaned_content
                
                # Log cleaning metrics
                logger.info(f"Content cleaning completed:")
                logger.info(f"  - Original length: {cleaning_result.original_length} chars")
                logger.info(f"  - Cleaned length: {cleaning_result.cleaned_length} chars")
                logger.info(f"  - HTML tags removed: {cleaning_result.removed_html_tags}")
                logger.info(f"  - Characters normalized: {cleaning_result.normalized_characters}")
                logger.info(f"  - Sentences deduplicated: {cleaning_result.deduplicated_sentences}")
                logger.info(f"  - Language detected: {cleaning_result.detected_language}")
                logger.info(f"  - Quality score: {cleaning_result.cleaning_metrics.get('quality_score', 0):.3f}")
                logger.info(f"  - Readability score: {cleaning_result.cleaning_metrics.get('readability_score', 0):.3f}")
                
                # Store cleaning metrics in final content for potential use
                final_content['cleaning_metrics'] = cleaning_result.cleaning_metrics
                final_content['detected_language'] = cleaning_result.detected_language
                
            except Exception as e:
                logger.warning(f"Advanced content cleaning failed (non-blocking): {e}")
                # Continue with original content if cleaning fails
                logger.info("Continuing with original content due to cleaning failure")
            
            # Double-check final content quality
            if len(final_content['content'].strip()) < 200:
                raise Exception("Final content is too short. The website may not be properly accessible.")
            
            logger.info(f"Successfully extracted {len(final_content['content'])} characters from {domain}")
            return final_content
            
        except Exception as e:
            logger.error(f"Failed to extract content from {url}: {e}")
            raise Exception(f"Could not extract meaningful content from {url}. Please try a different URL or check if the website is accessible.")
    
    def _strategy_standard(self, url: str) -> Dict[str, str]:
        """Standard scraping with realistic browser headers"""
        self._update_headers()
        
        response = self.session.get(url, timeout=Config.REQUEST_TIMEOUT)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        return self._extract_content_from_soup(soup, url)
    
    def _strategy_mobile_emulation(self, url: str) -> Dict[str, str]:
        """Mobile browser emulation strategy"""
        # Use mobile user agent
        mobile_agents = [ua for ua in self.user_agents if 'Mobile' in ua or 'iPhone' in ua or 'Android' in ua]
        self.session.headers['User-Agent'] = random.choice(mobile_agents)
        self.session.headers['Sec-Ch-Ua-Mobile'] = '?1'
        
        response = self.session.get(url, timeout=Config.REQUEST_TIMEOUT)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        return self._extract_content_from_soup(soup, url)
    
    def _strategy_api_endpoints(self, url: str) -> Dict[str, str]:
        """Try to find and use API endpoints for content"""
        try:
            # Try common API endpoints
            api_endpoints = [
                f"{url}/api/content",
                f"{url}/api/pages",
                f"{url}/api/site",
                f"{url}/wp-json/wp/v2/pages",
                f"{url}/api/v1/content"
            ]
            
            for api_url in api_endpoints:
                try:
                    headers = self.session.headers.copy()
                    headers['Accept'] = 'application/json'
                    
                    response = self.session.get(api_url, headers=headers, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        content = self._extract_from_json(data)
                        if content:
                            return {
                                'content': content,
                                'title': data.get('title', ''),
                                'description': data.get('description', ''),
                                'keywords': ''
                            }
                except:
                    continue
            
            raise Exception("No API endpoints found")
            
        except Exception as e:
            raise Exception(f"API strategy failed: {e}")
    
    def _strategy_sitemap_extraction(self, url: str) -> Dict[str, str]:
        """Extract content from sitemap and main pages"""
        try:
            # Try to find sitemap
            sitemap_urls = [
                f"{url}/sitemap.xml",
                f"{url}/sitemap_index.xml",
                f"{url}/robots.txt"
            ]
            
            for sitemap_url in sitemap_urls:
                try:
                    response = self.session.get(sitemap_url, timeout=10)
                    if response.status_code == 200:
                        # Extract URLs from sitemap and get content from main pages
                        urls = self._extract_urls_from_sitemap(response.text)
                        if urls:
                            # Get content from first few URLs
                            content_parts = []
                            for page_url in urls[:3]:
                                try:
                                    page_response = self.session.get(page_url, timeout=10)
                                    if page_response.status_code == 200:
                                        soup = BeautifulSoup(page_response.text, 'html.parser')
                                        page_content = self._extract_main_content(soup)
                                        if page_content:
                                            content_parts.append(page_content)
                                except:
                                    continue
                            
                            if content_parts:
                                return {
                                    'content': ' '.join(content_parts),
                                    'title': '',
                                    'description': '',
                                    'keywords': ''
                                }
                except:
                    continue
            
            raise Exception("No sitemap found")
            
        except Exception as e:
            raise Exception(f"Sitemap strategy failed: {e}")
    
    def _strategy_selenium_browser(self, url: str) -> Dict[str, str]:
        """Use Selenium WebDriver to bypass anti-bot protection"""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.common.exceptions import TimeoutException
            from webdriver_manager.chrome import ChromeDriverManager
        except ImportError:
            raise Exception("Selenium not available. Install with: pip install selenium webdriver-manager")
        
        try:
            # Configure Chrome options for headless browsing
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=' + random.choice(self.user_agents))
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Create WebDriver with automatic driver management
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Execute script to remove webdriver property
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            try:
                # Navigate to URL with timeout
                driver.set_page_load_timeout(15)
                driver.get(url)
                
                # Wait for page to load
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                
                # Additional wait for dynamic content
                time.sleep(2)
                
                # Get page source and parse with BeautifulSoup
                page_source = driver.page_source
                soup = BeautifulSoup(page_source, 'html.parser')
                
                # Extract content using existing methods
                content_data = self._extract_content_from_soup(soup, url)
                
                return content_data
                
            except TimeoutException:
                logger.warning(f"Selenium timeout for {url}")
                raise Exception("Page load timeout")
            except Exception as e:
                logger.warning(f"Selenium error for {url}: {e}")
                raise Exception(f"Selenium failed: {e}")
            finally:
                try:
                    driver.quit()
                except:
                    pass
                
        except Exception as e:
            raise Exception(f"Selenium strategy failed: {e}")
    
    def _strategy_aggressive_parsing(self, url: str) -> Dict[str, str]:
        """Aggressive parsing strategy for difficult sites"""
        try:
            # Use more aggressive headers
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'max-age=0'
            }
            
            response = requests.get(url, headers=headers, timeout=30, allow_redirects=True)
            response.raise_for_status()
            
            # Try multiple encoding methods
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            content = None
            
            for encoding in encodings:
                try:
                    content = response.content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if not content:
                content = response.content.decode('utf-8', errors='ignore')
            
            soup = BeautifulSoup(content, 'html.parser')
            
            # Use aggressive content extraction
            return self._extract_content_aggressive(soup, url)
            
        except Exception as e:
            raise Exception(f"Aggressive parsing strategy failed: {e}")
    
    def _score_content_quality(self, content: str, aggressive_mode: bool = False) -> float:
        """Score content quality based on various factors"""
        min_length = 50 if aggressive_mode else 100  # More lenient for aggressive strategies
        if not content or len(content.strip()) < min_length:
            logger.debug(f"Content too short: {len(content.strip()) if content else 0} chars")
            return 0.0
        
        # Check for corrupted/garbled content
        if self._is_content_corrupted(content):
            logger.debug("Content appears corrupted")
            return 0.0
        
        score = 0.0
        length = len(content)
        
        # Length score (0-30 points) - more lenient for aggressive strategies
        if aggressive_mode:
            # More lenient scoring for aggressive strategies
            if 500 <= length <= 5000:
                score += 30
                logger.debug(f"Length score: 30 (length: {length})")
            elif length > 5000:
                score += 20
                logger.debug(f"Length score: 20 (length: {length})")
            elif length >= 100:
                score += 15
                logger.debug(f"Length score: 15 (length: {length})")
            elif length >= 50:
                score += 10
                logger.debug(f"Length score: 10 (length: {length})")
            else:
                logger.debug(f"Length too short: {length}")
                return 0.0  # Too short
        else:
            # Standard scoring
            if 500 <= length <= 5000:
                score += 30
                logger.debug(f"Length score: 30 (length: {length})")
            elif length > 5000:
                score += 20
                logger.debug(f"Length score: 20 (length: {length})")
            elif length >= 200:
                score += 15
                logger.debug(f"Length score: 15 (length: {length})")
            elif length >= 100:
                score += 10
                logger.debug(f"Length score: 10 (length: {length})")
            else:
                logger.debug(f"Length too short: {length}")
                return 0.0  # Too short
        
        # Sentence structure score (0-25 points)
        sentences = content.split('.')
        if len(sentences) > 3:  # Reduced minimum sentences
            avg_sentence_length = sum(len(s.strip()) for s in sentences) / len(sentences)
            if 10 < avg_sentence_length < 300:  # More lenient range
                score += 25
                logger.debug(f"Sentence score: 25 (avg length: {avg_sentence_length:.1f})")
            elif 5 < avg_sentence_length < 500:
                score += 15
                logger.debug(f"Sentence score: 15 (avg length: {avg_sentence_length:.1f})")
            else:
                score += 5
                logger.debug(f"Sentence score: 5 (avg length: {avg_sentence_length:.1f})")
        else:
            logger.debug(f"Too few sentences: {len(sentences)}")
        
        # Keyword density score (0-20 points) - look for business-related terms
        business_words = ['about', 'services', 'products', 'company', 'business', 'features', 'benefits', 'customer', 'service', 'product', 'solution', 'help', 'support', 'learn', 'get', 'find', 'buy', 'shop', 'order', 'delivery', 'online', 'website', 'app', 'mobile', 'web', 'academy', 'course', 'training', 'education', 'learn', 'master', 'expert', 'data', 'engineering', 'technology', 'software', 'platform']
        words = content.lower().split()
        if words:
            business_word_count = sum(1 for word in words if word in business_words)
            if business_word_count > 0:
                keyword_density = business_word_count / len(words)
                if 0.01 < keyword_density < 0.15:  # More lenient range
                    score += 20
                    logger.debug(f"Keyword score: 20 (density: {keyword_density:.3f}, found: {business_word_count})")
                elif 0.005 < keyword_density < 0.2:
                    score += 10
                    logger.debug(f"Keyword score: 10 (density: {keyword_density:.3f}, found: {business_word_count})")
                else:
                    score += 5
                    logger.debug(f"Keyword score: 5 (density: {keyword_density:.3f}, found: {business_word_count})")
            else:
                logger.debug(f"No business keywords found in {len(words)} words")
        else:
            logger.debug("No words found")
        
        # Readability score (0-25 points)
        # Check for proper sentence structure and capitalization
        proper_sentences = sum(1 for s in sentences if s.strip() and s.strip()[0].isupper())
        if len(sentences) > 0:
            readability_score = (proper_sentences / len(sentences)) * 25
            score += readability_score
            logger.debug(f"Readability score: {readability_score:.1f} ({proper_sentences}/{len(sentences)} proper sentences)")
        
        # Penalize excessive special characters or encoding issues
        special_char_ratio = len(re.findall(r'[^\w\s\.\,\!\?\;\:\-\(\)]', content)) / len(content)
        if special_char_ratio > 0.3:  # More lenient threshold
            score -= 20  # Heavy penalty for excessive special characters
            logger.debug(f"Special char penalty: -20 (ratio: {special_char_ratio:.3f})")
        
        final_score = max(0.0, min(1.0, score / 100))
        logger.debug(f"Final score: {final_score:.3f} (raw score: {score})")
        return final_score
    
    def _truncate_for_tokens(self, content: str, max_chars: int = 4000) -> str:
        """Intelligently truncate content to stay within token limits"""
        if len(content) <= max_chars:
            return content
        
        logger.info(f"Content too long ({len(content)} chars), truncating to {max_chars} chars")
        
        # Split into sentences and score them
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # Priority keywords for ad copy relevance
        priority_keywords = [
            'about', 'mission', 'vision', 'services', 'products', 'features', 
            'benefits', 'advantages', 'why', 'how', 'what', 'best', 'leading',
            'trusted', 'award', 'expert', 'professional', 'quality', 'innovative',
            'solution', 'help', 'support', 'customer', 'client', 'experience',
            'years', 'industry', 'market', 'technology', 'digital', 'online',
            'company', 'business', 'team', 'story', 'values', 'goals'
        ]
        
        # Score sentences
        scored_sentences = []
        for sentence in sentences:
            score = 0
            sentence_lower = sentence.lower()
            
            # Score based on priority keywords
            for keyword in priority_keywords:
                if keyword in sentence_lower:
                    score += 2
            
            # Score based on length (prefer medium-length sentences)
            if 20 <= len(sentence) <= 100:
                score += 1
            elif len(sentence) > 100:
                score += 0.5
            
            # Score based on position (prefer earlier content)
            position_score = 1.0 - (sentences.index(sentence) / len(sentences))
            score += position_score
            
            # Bonus for sentences with numbers (often contain important data)
            if re.search(r'\d+', sentence):
                score += 1
            
            scored_sentences.append((sentence, score))
        
        # Sort by score and build truncated content
        scored_sentences.sort(key=lambda x: x[1], reverse=True)
        
        truncated_content = ""
        for sentence, score in scored_sentences:
            if len(truncated_content + sentence + ". ") <= max_chars:
                truncated_content += sentence + ". "
            else:
                break
        
        logger.info(f"Truncated content from {len(content)} to {len(truncated_content)} characters")
        return truncated_content.strip()
    
    def _extract_from_json(self, data: Dict) -> str:
        """Extract content from JSON API response"""
        content_parts = []
        
        # Common JSON fields that might contain content
        content_fields = ['content', 'body', 'text', 'description', 'summary', 'excerpt']
        
        for field in content_fields:
            if field in data and data[field]:
                content_parts.append(str(data[field]))
        
        # Also check nested objects
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, dict):
                    nested_content = self._extract_from_json(value)
                    if nested_content:
                        content_parts.append(nested_content)
        
        return ' '.join(content_parts)
    
    def _extract_urls_from_sitemap(self, sitemap_text: str) -> List[str]:
        """Extract URLs from sitemap XML"""
        urls = []
        
        # Simple regex to find URLs in sitemap
        url_pattern = r'<loc>(.*?)</loc>'
        matches = re.findall(url_pattern, sitemap_text)
        
        for match in matches:
            if match.strip():
                urls.append(match.strip())
        
        return urls
    
    def _parse_robots_txt(self, robots_text: str) -> List[str]:
        """Parse robots.txt and extract allowed paths"""
        allowed_paths = []
        
        lines = robots_text.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('Allow:'):
                path = line[7:].strip()
                if path:
                    allowed_paths.append(path)
        
        return allowed_paths
    
    def _extract_content_from_soup(self, soup: BeautifulSoup, url: str, remove_scripts: bool = True) -> Dict[str, str]:
        """Extract content from BeautifulSoup object"""
        # Remove unwanted elements
        if remove_scripts:
            for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'noscript']):
                element.decompose()
        
        # Extract metadata
        title = self._extract_title(soup)
        description = self._extract_description(soup)
        keywords = self._extract_keywords(soup)
        
        # Extract main content
        content = self._extract_main_content(soup)
        
        # Clean and limit content
        content = self._clean_text(content)
        if len(content) > Config.MAX_CONTENT_LENGTH:
            content = content[:Config.MAX_CONTENT_LENGTH]
        
        domain = urlparse(url).netloc.lower()
        
        return {
            'content': content,
            'title': title,
            'description': description,
            'keywords': keywords,
            'url': url,
            'domain': domain
        }
    
    def _extract_content_aggressive(self, soup: BeautifulSoup, url: str) -> Dict[str, str]:
        """More aggressive content extraction strategy"""
        # Keep all elements but focus on text-rich areas
        content_parts = []
        
        # Look for content in specific areas
        content_selectors = [
            'main', 'article', 'section', '.content', '.main', '.post',
            '[role="main"]', '[role="article"]', '.hero', '.banner',
            'h1', 'h2', 'h3', 'p', 'div[class*="text"]', 'div[class*="content"]'
        ]
        
        for selector in content_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text(separator=' ', strip=True)
                if len(text) > 50:  # Only keep substantial text
                    content_parts.append(text)
        
        # If no substantial content found, get all text
        if not content_parts:
            content_parts = [soup.get_text(separator=' ', strip=True)]
        
        content = ' '.join(content_parts)
        
        # Extract metadata
        title = self._extract_title(soup)
        description = self._extract_description(soup)
        keywords = self._extract_keywords(soup)
        
        # Clean and limit content
        content = self._clean_text(content)
        if len(content) > Config.MAX_CONTENT_LENGTH:
            content = content[:Config.MAX_CONTENT_LENGTH]
        
        domain = urlparse(url).netloc.lower()
        
        return {
            'content': content,
            'title': title,
            'description': description,
            'keywords': keywords,
            'url': url,
            'domain': domain
        }
    
    def _finalize_content(self, content_data: Dict[str, str]) -> Dict[str, str]:
        """Final cleanup and validation of extracted content"""
        try:
            content = content_data.get('content', '')
            
            # Ensure proper UTF-8 encoding
            if isinstance(content, bytes):
                content = content.decode('utf-8', errors='ignore')
            
            # Remove common unwanted patterns
            unwanted_patterns = [
                r'cookie|privacy|terms|conditions',
                r'subscribe|newsletter|sign up',
                r'©|copyright|all rights reserved',
                r'loading|please wait|javascript',
                r'error|not found|page unavailable',
                r'blocked|access denied|forbidden'
            ]
            
            for pattern in unwanted_patterns:
                content = re.sub(pattern, '', content, flags=re.IGNORECASE)
            
            # Clean up excessive whitespace
            content = re.sub(r'\s+', ' ', content)
            content = content.strip()
            
            # Ensure minimum content length
            if len(content) < 100:
                logger.warning(f"Content too short after cleanup: {len(content)} chars")
                content = "Website content could not be fully extracted. Please try a different URL."
            
            # Ensure content doesn't exceed token limits
            if len(content) > 4000:
                content = self._truncate_for_tokens(content, max_chars=4000)
            
            # Final UTF-8 validation
            try:
                content.encode('utf-8')
            except UnicodeEncodeError:
                # Remove problematic characters
                content = content.encode('utf-8', errors='ignore').decode('utf-8')
            
            return {
                'content': content,
                'title': content_data.get('title', ''),
                'description': content_data.get('description', ''),
                'keywords': content_data.get('keywords', '')
            }
            
        except Exception as e:
            logger.error(f"Error in content finalization: {e}")
            return {
                'content': 'Website content could not be extracted. Please try a different URL.',
                'title': '',
                'description': '',
                'keywords': ''
            }
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title with multiple fallbacks"""
        # Try meta title first
        meta_title = soup.find('meta', property='og:title')
        if meta_title:
            return meta_title.get('content', '').strip()
        
        # Try regular title tag
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text().strip()
        
        # Try h1
        h1_tag = soup.find('h1')
        if h1_tag:
            return h1_tag.get_text().strip()
        
        # Try first heading
        for heading in soup.find_all(['h1', 'h2', 'h3']):
            if heading.get_text().strip():
                return heading.get_text().strip()
        
        return ""
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract description with multiple fallbacks"""
        # Try Open Graph description
        og_desc = soup.find('meta', property='og:description')
        if og_desc:
            return og_desc.get('content', '').strip()
        
        # Try regular meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            return meta_desc.get('content', '').strip()
        
        # Try first paragraph
        for p in soup.find_all('p'):
            text = p.get_text().strip()
            if len(text) > 50 and len(text) < 300:
                return text
        
        return ""
    
    def _extract_keywords(self, soup: BeautifulSoup) -> str:
        """Extract keywords"""
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords:
            return meta_keywords.get('content', '').strip()
        return ""
    
    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """Extract main content with multiple strategies"""
        content_parts = []
        
        # Strategy 1: Look for main content areas
        main_selectors = [
            'main', 'article', '[role="main"]', '.main-content', '.content',
            '.post-content', '.entry-content', '.article-content'
        ]
        
        for selector in main_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text(separator='\n', strip=True)
                if len(text) > 100:
                    content_parts.append(text)
        
        # Strategy 2: Look for headings and paragraphs
        if not content_parts:
            for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'div']):
                text = element.get_text(separator=' ', strip=True)
                if len(text) > 50:
                    content_parts.append(text)
        
        # Strategy 3: Fallback to body
        if not content_parts:
            body = soup.find('body')
            if body:
                content_parts.append(body.get_text(separator='\n', strip=True))
        
        # Strategy 4: Last resort - all text
        if not content_parts:
            content_parts.append(soup.get_text(separator='\n', strip=True))
        
        return '\n'.join(content_parts)
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)]', '', text)
        
        # Remove multiple newlines
        text = re.sub(r'\n\s*\n', '\n', text)
        
        # Remove common unwanted text
        unwanted = [
            'cookie', 'privacy', 'terms', 'conditions', 'legal',
            'skip to', 'navigation', 'menu', 'search',
            'loading', 'please wait', 'javascript', 'enable javascript'
        ]
        
        for word in unwanted:
            text = re.sub(rf'\b{word}\b', '', text, flags=re.IGNORECASE)
        
        return text.strip()

    def _is_content_corrupted(self, content: str) -> bool:
        """Check if content appears to be corrupted or garbled"""
        if not content:
            return True
        
        # Check for excessive non-ASCII characters (likely encoding issues)
        non_ascii_ratio = len(re.findall(r'[^\x00-\x7F]', content)) / len(content) if content else 1
        if non_ascii_ratio > 0.1:  # More than 10% non-ASCII characters
            return True
        
        # Check for patterns that indicate garbled content
        # Look for sequences of random characters (not repetitive navigation)
        random_char_patterns = len(re.findall(r'[A-Za-z0-9]{15,}', content))
        if random_char_patterns > 3:
            return True
        
        # Check for very short or very long words (encoding issues)
        words = content.split()
        if words:
            avg_word_length = sum(len(word) for word in words) / len(words)
            if avg_word_length > 15 or avg_word_length < 1:
                return True
        
        # Check for excessive special characters (excluding common punctuation)
        special_char_ratio = len(re.findall(r'[^\w\s\.\,\!\?\;\:\-\(\)]', content)) / len(content) if content else 1
        if special_char_ratio > 0.2:
            return True
        
        # Check for repeated patterns that suggest corruption (but allow for navigation repetition)
        # Look for same character repeated 8+ times (more strict than before)
        repeated_patterns = len(re.findall(r'(.)\1{8,}', content))
        if repeated_patterns > 2:
            return True
        
        # Check for excessive punctuation or symbols
        symbol_ratio = len(re.findall(r'[^\w\s]', content)) / len(content) if content else 1
        if symbol_ratio > 0.4:  # More lenient for navigation elements
            return True
        
        return False

# Global scraper instance
scraper = WebScraper()

def extract_text_from_url(url: str) -> Dict[str, str]:
    """Extract text content from a URL"""
    return scraper.extract_text_from_url(url)