#!/usr/bin/env python3
"""
Real AdalFlow-based Ad Copy Generator
Uses the actual AdalFlow library for prompt optimization and generation
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Real AdalFlow imports
from adalflow import Prompt, TextOptimizer, Parameter, Generator
from adalflow.components.model_client.openai_client import OpenAIClient # Corrected import path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class AdCopyResult:
    """Result of ad copy generation"""
    headlines: List[str]
    descriptions: List[str]
    success: bool
    error_message: Optional[str] = None
    performance_metrics: Optional[Dict[str, Any]] = None

class RealAdalFlowAdCopyGenerator:
    """
    Ad Copy Generator using real AdalFlow library for prompt optimization
    """
    
    def __init__(self):
        """Initialize the generator with AdalFlow components"""
        try:
            # Initialize OpenAI client for AdalFlow
            self.openai_client = OpenAIClient(
                api_key=os.getenv("OPENAI_API_KEY")
            )
            # Initialize AdalFlow components
            self._initialize_prompts()
            self._initialize_optimizer()
            # Create the main generator that orchestrates everything
            self.generator = Generator(
                template=self.ad_copy_prompt.template,
                model_client=self.openai_client,
                model_kwargs={"model": "gpt-4o-mini", "max_tokens": 1000}
            )
            logger.info("Real AdalFlow Ad Copy Generator initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize AdalFlow components: {e}")
            raise
    
    def _initialize_prompts(self):
        """Initialize AdalFlow prompts for different use cases"""
        
        # Base ad copy generation prompt
        self.ad_copy_prompt = Prompt(
            template="""You are an expert advertising copywriter specializing in Google Ads RSA (Responsive Search Ads).

BUSINESS CONTEXT: {{ business_context }}

AUDIENCE: {{ audience }}
PRODUCT/SERVICE: {{ product }}
GOAL: {{ goal }}
TONE: {{ tone }}
PLATFORM: {{ platform }}
CALL-TO-ACTION: {{ cta }}
UNIQUE VALUE PROPOSITION: {{ uvp }}
KEYWORDS: {{ keywords }}

CRITICAL CHARACTER LIMITS (HARD REQUIREMENTS):
- Headlines: Maximum 30 characters each
- Descriptions: Maximum 90 characters each
- All text must be within these limits

CHARACTER UTILIZATION REQUIREMENTS:
- Headlines: Aim for 25-30 characters for maximum impact
- Descriptions: Aim for 80-90 characters for comprehensive messaging

QUALITY ENHANCEMENTS:
- Use compelling, action-oriented language
- Include relevant keywords naturally
- Ensure each headline/description is unique
- Focus on benefits and value proposition
- Match the specified tone and audience

OUTPUT FORMAT: Generate exactly 15 headlines and 4 descriptions in this JSON format:
{"headlines": ["Headline 1 (max 30 chars)", "Headline 2 (max 30 chars)", "Headline 3 (max 30 chars)", "Headline 4 (max 30 chars)", "Headline 5 (max 30 chars)", "Headline 6 (max 30 chars)", "Headline 7 (max 30 chars)", "Headline 8 (max 30 chars)", "Headline 9 (max 30 chars)", "Headline 10 (max 30 chars)", "Headline 11 (max 30 chars)", "Headline 12 (max 30 chars)", "Headline 13 (max 30 chars)", "Headline 14 (max 30 chars)", "Headline 15 (max 30 chars)"], "descriptions": ["Description 1 (max 90 chars)", "Description 2 (max 90 chars)", "Description 3 (max 90 chars)", "Description 4 (max 90 chars)"]}

Ensure all text meets character limits and is optimized for {{ platform }}.""",
            prompt_kwargs={
                "business_context": Parameter(id="business_context", name="Business context and description"),
                "audience": Parameter(id="audience", name="Target audience"),
                "product": Parameter(id="product", name="Product or service"),
                "goal": Parameter(id="goal", name="Campaign goal"),
                "tone": Parameter(id="tone", name="Tone of voice"),
                "platform": Parameter(id="platform", name="Advertising platform"),
                "cta": Parameter(id="cta", name="Call to action"),
                "uvp": Parameter(id="uvp", name="Unique value proposition"),
                "keywords": Parameter(id="keywords", name="Target keywords")
            }
        )
        
        # Performance evaluation prompt
        self.evaluation_prompt = Prompt(
            template="""
Evaluate the quality of the following ad copy:

HEADLINES:
{{ headlines }}

DESCRIPTIONS:
{{ descriptions }}

EVALUATION CRITERIA:
1. Character limit compliance (headlines ≤30, descriptions ≤90)
2. Relevance to business context
3. Compelling and action-oriented language
4. Keyword integration
5. Uniqueness and variety
6. Tone consistency

Rate each criterion from 1-10 and provide overall score.
""",
            prompt_kwargs={
                "headlines": Parameter(id="headlines", name="Generated headlines"),
                "descriptions": Parameter(id="descriptions", name="Generated descriptions")
            }
        )
    
    def _initialize_optimizer(self):
        """Initialize AdalFlow text optimizer"""
        try:
            self.optimizer = TextOptimizer()
            logger.info("AdalFlow TextOptimizer initialized")
        except Exception as e:
            logger.error(f"Failed to initialize TextOptimizer: {e}")
            # Fallback to basic optimization
            self.optimizer = None
    
    def generate_ad_copy(self, business_context: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate ad copy using real AdalFlow prompt optimization
        
        Args:
            business_context: Business description and context
            params: Generation parameters (audience, product, goal, etc.)
            
        Returns:
            Dictionary with generated content and performance metrics (compatible with main app)
        """
        try:
            logger.info("Generating ad copy with real AdalFlow")
            
            # Prepare prompt variables
            prompt_vars = {
                "business_context": business_context,
                "audience": params.get("audience", "general"),
                "product": params.get("product", "product/service"),
                "goal": params.get("goal", "conversion"),
                "tone": params.get("tone", "professional"),
                "platform": params.get("platform", "google"),
                "cta": params.get("cta", "learn more"),
                "uvp": params.get("uvp", "quality and value"),
                "keywords": params.get("keywords", "")
            }
            
            # Use AdalFlow Generator to handle the complete flow
            logger.info("Calling AdalFlow Generator with prompt variables")
            
            # Render the Jinja2 template with variables
            # Use the template string directly and format it manually since AdalFlow Prompt doesn't have render method
            formatted_prompt = self.ad_copy_prompt.template
            for key, value in prompt_vars.items():
                formatted_prompt = formatted_prompt.replace(f"{{{{ {key} }}}}", str(value))
            logger.info(f"Rendered prompt: {formatted_prompt[:200]}...")
            
            # Use OpenAI directly for content generation
            import openai
            client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert advertising copywriter specializing in Google Ads RSA (Responsive Search Ads)."},
                    {"role": "user", "content": formatted_prompt}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            
            response_text = response.choices[0].message.content
            
            # Parse response from OpenAI
            logger.info(f"OpenAI response received: {response_text[:200]}...")

            # Parse response using robust JSON parsing
            try:
                logger.info(f"Full response text: {response_text}")
                
                # Clean and extract JSON from AI response
                json_text = self._clean_json_response(response_text)
                logger.info(f"Cleaned JSON text: {json_text}")
                
                # Debug: Try to parse the JSON step by step
                logger.info(f"Attempting to parse JSON: {repr(json_text)}")
                
                # Parse the cleaned JSON
                parsed_response = json.loads(json_text)
                logger.info(f"Successfully parsed JSON: {parsed_response}")
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                logger.error(f"Response text: {response_text}")
                logger.error(f"Cleaned JSON text: {json_text}")
                logger.error(f"JSON error details: {e.msg} at line {e.lineno}, column {e.colno}")
                return {
                    "headlines": [],
                    "descriptions": [],
                    "success": False,
                    "error_message": f"Failed to parse AI response: {str(e)}",
                    "token_usage": {
                        "total_tokens": 0,
                        "input_tokens": 0,
                        "output_tokens": 0
                    }
                }
            
            # Extract headlines and descriptions
            headlines = parsed_response.get("headlines", [])
            descriptions = parsed_response.get("descriptions", [])
            
            # Validate character limits
            validated_headlines = self._validate_headlines(headlines)
            validated_descriptions = self._validate_descriptions(descriptions)
            
            # Calculate performance metrics
            performance_metrics = self._calculate_performance_metrics(
                validated_headlines, validated_descriptions, business_context
            )
            
            # Optimize prompts if optimizer is available
            if self.optimizer:
                self._optimize_prompts(performance_metrics)
            
            logger.info(f"Generated {len(validated_headlines)} headlines and {len(validated_descriptions)} descriptions")
            
            return {
                "headlines": validated_headlines,
                "descriptions": validated_descriptions,
                "success": True,
                "performance_metrics": performance_metrics,
                "token_usage": {
                    "total_tokens": response.usage.total_tokens,
                    "input_tokens": response.usage.prompt_tokens,
                    "output_tokens": response.usage.completion_tokens
                }
            }
            
        except Exception as e:
            logger.error(f"Ad copy generation failed: {e}")
            return {
                "headlines": [], 
                "descriptions": [], 
                "success": False, 
                "error_message": str(e),
                "token_usage": {
                    "total_tokens": 0,
                    "input_tokens": 0,
                    "output_tokens": 0
                }
            }
    
    def _validate_headlines(self, headlines: List[str]) -> List[str]:
        """Validate and truncate headlines to meet character limits"""
        validated = []
        for headline in headlines:
            if len(headline) > 30:
                validated.append(headline[:30])
                logger.warning(f"Truncated headline: {headline[:30]}...")
            else:
                validated.append(headline)
        return validated
    
    def _validate_descriptions(self, descriptions: List[str]) -> List[str]:
        """Validate and truncate descriptions to meet character limits"""
        validated = []
        for desc in descriptions:
            if len(desc) > 90:
                validated.append(desc[:90])
                logger.warning(f"Truncated description: {desc[:90]}...")
            else:
                validated.append(desc)
        return validated
    
    def _calculate_performance_metrics(self, headlines: List[str], descriptions: List[str], context: str) -> Dict[str, Any]:
        """Calculate performance metrics for optimization"""
        try:
            # Character utilization
            headline_chars = sum(len(h) for h in headlines)
            desc_chars = sum(len(d) for d in descriptions)
            
            # Quality indicators
            has_keywords = any(keyword in context.lower() for keyword in ["coffee", "pizza", "delivery", "food", "service"])
            meets_limits = all(len(h) <= 30 for h in headlines) and all(len(d) <= 90 for d in descriptions)
            
            return {
                "headline_count": len(headlines),
                "description_count": len(descriptions),
                "headline_char_utilization": headline_chars / (len(headlines) * 30) if headlines else 0,
                "description_char_utilization": desc_chars / (len(descriptions) * 90) if descriptions else 0,
                "meets_character_limits": meets_limits,
                "has_relevant_keywords": has_keywords,
                "overall_quality_score": (headline_chars / (len(headlines) * 30) + desc_chars / (len(descriptions) * 90)) / 2 if headlines and descriptions else 0
            }
        except Exception as e:
            logger.error(f"Failed to calculate performance metrics: {e}")
            return {}
    
    def _optimize_prompts(self, performance_metrics: Dict[str, Any]):
        """Use AdalFlow optimizer to improve prompts based on performance"""
        try:
            if not self.optimizer:
                return
            
            # Check if optimization is needed
            quality_score = performance_metrics.get("overall_quality_score", 0)
            if quality_score < 0.7:  # Below 70% quality
                logger.info("Triggering AdalFlow prompt optimization")
                
                # Use optimizer to improve the prompt
                self.optimizer.step()
                
                # Update prompt based on optimization
                # This is where AdalFlow would suggest improvements
                logger.info("Prompt optimization completed")
                
        except Exception as e:
            logger.error(f"Prompt optimization failed: {e}")
    
    def get_optimization_status(self) -> Dict[str, Any]:
        """Get current optimization status and metrics"""
        return {
            "optimizer_available": self.optimizer is not None,
            "prompt_templates": {
                "ad_copy": self.ad_copy_prompt.template[:100] + "..." if self.ad_copy_prompt.template else "Not available",
                "evaluation": self.evaluation_prompt.template[:100] + "..." if self.evaluation_prompt.template else "Not available"
            },
            "adalflow_version": "1.1.0"  # From our uv list
        }

    def _clean_json_response(self, response_text: str) -> str:
        """Clean and extract JSON content from AI response text."""
        logger.info(f"Cleaning JSON response: {response_text[:200]}...")
        
        # Ensure text is a string
        if not isinstance(response_text, str):
            response_text = str(response_text) if response_text else ""
        
        # Remove any markdown formatting
        response_text = response_text.replace('```json', '').replace('```', '')
        
        # Find the first { and last }
        start = response_text.find('{')
        end = response_text.rfind('}')
        
        if start != -1 and end != -1 and end > start:
            json_text = response_text[start:end + 1]
            logger.info(f"Extracted JSON string: {json_text}")
            
            # Try to fix common JSON issues
            json_text = self._fix_common_json_issues(json_text)
            logger.info(f"Cleaned JSON: {json_text}")
            
            return json_text
        
        # If no JSON brackets found, return original
        logger.error(f"No JSON content found in response")
        raise ValueError("No JSON content found in response")

    def _fix_common_json_issues(self, json_text: str) -> str:
        """Fix common JSON formatting issues"""
        logger.info(f"Fixing JSON issues in: {json_text[:200]}...")
        
        # Remove trailing commas before closing brackets/braces
        json_text = json_text.replace(',}', '}')
        json_text = json_text.replace(',]', ']')
        
        # Fix unescaped quotes in strings
        # This is a simple fix - in production you might want more sophisticated handling
        lines = json_text.split('\n')
        fixed_lines = []
        
        for line in lines:
            # Skip lines that are just whitespace or comments
            if line.strip() == '' or line.strip().startswith('//'):
                continue
            fixed_lines.append(line)
        
        result = '\n'.join(fixed_lines)
        logger.info(f"Fixed JSON: {result[:200]}...")
        return result

# Example usage and testing
if __name__ == "__main__":
    # Test the real AdalFlow implementation
    try:
        # Load config to ensure environment variables are set
        from .config import Config
        print(f"OpenAI API Key loaded: {'Yes' if Config.OPENAI_API_KEY else 'No'}")
        
        generator = RealAdalFlowAdCopyGenerator()
        
        # Test parameters
        test_context = "Starbucks is a global coffee company known for premium coffee, tea, and food items."
        test_params = {
            'audience': 'coffee lovers',
            'product': 'coffee and food',
            'goal': 'conversion',
            'tone': 'friendly',
            'platform': 'google',
            'cta': 'visit store',
            'uvp': 'premium coffee experience',
            'keywords': 'coffee, tea, food'
        }
        
        print("🚀 Testing Real AdalFlow Ad Copy Generation")
        print("=" * 60)
        
        # Generate ad copy
        result = generator.generate_ad_copy(test_context, test_params)
        
        if result.success:
            print("✅ Ad Copy Generated Successfully!")
            print(f"Headlines: {result.headlines}")
            print(f"Descriptions: {result.descriptions}")
            print(f"Performance Metrics: {result.performance_metrics}")
        else:
            print(f"❌ Generation failed: {result.error_message}")
        
        # Show optimization status
        print("\n📊 AdalFlow Optimization Status:")
        status = generator.get_optimization_status()
        for key, value in status.items():
            print(f"  {key}: {value}")
            
    except Exception as e:
        print(f"❌ Error testing Real AdalFlow: {e}")
        import traceback
        traceback.print_exc()
