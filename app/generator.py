import openai
from typing import Dict, List, Optional
import json
import logging
from .config import Config
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdCopyGenerator:
    def __init__(self):
        if not Config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required. Please set it in your .env file.")
        
        self.client = openai.OpenAI(api_key=Config.OPENAI_API_KEY)
    
    def generate_ad_copy(self, context: str, ad_params: Dict) -> Dict:
        """
        Generate comprehensive ad copy based on context and parameters
        Returns a dictionary with different ad formats
        """
        return self._generate_ad_copy_with_retry(context, ad_params)
    
    def _generate_ad_copy_with_retry(self, context: str, ad_params: Dict, retry_count: int = 0) -> Dict:
        """
        Generate ad copy with retry logic and temperature adjustment
        """
        try:
            # Extract platform and tone for temperature optimization
            platform = ad_params.get('platform', 'general')
            tone = ad_params.get('tone', 'professional')
            
            # Create a comprehensive prompt
            prompt = self._create_prompt(context, ad_params)
            
            # Get optimal temperature based on platform and tone
            optimal_temp = self._get_optimal_temperature(platform, tone)
            
            # Adjust temperature on retry for better results
            if retry_count > 0:
                optimal_temp = min(1.0, optimal_temp + (retry_count * 0.1))
                logger.info(f"Retry {retry_count}: Adjusted temperature to {optimal_temp}")
            
            response = self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=Config.MAX_TOKENS,
                temperature=optimal_temp
            )
            
            # Track token usage
            token_usage = {
                'input_tokens': response.usage.prompt_tokens,
                'output_tokens': response.usage.completion_tokens,
                'total_tokens': response.usage.total_tokens
            }
            logger.info(f"Generation tokens used: {token_usage['total_tokens']} (input: {token_usage['input_tokens']}, output: {token_usage['output_tokens']})")
            
            # Parse the response
            ad_copy_text = response.choices[0].message.content
            ad_copy_dict = self._parse_ad_copy(ad_copy_text, ad_params)
            
            # Apply title case formatting and character limit enforcement to headlines
            if 'headlines' in ad_copy_dict:
                logger.info(f"Applying character limit enforcement to {len(ad_copy_dict['headlines'])} headlines")
                optimized_headlines = []
                for headline in ad_copy_dict['headlines']:
                    optimized_headline = self._format_title_case(self._enforce_character_limit(headline, 30))
                    # Check if headline is using character limit effectively
                    char_usage = len(optimized_headline) / 30 * 100
                    if char_usage < 70:
                        logger.warning(f"⚠️ Headline using only {char_usage:.1f}% of available characters: '{optimized_headline}'")
                    elif char_usage < 85:
                        logger.info(f"Headline using {char_usage:.1f}% of available characters: '{optimized_headline}'")
                    else:
                        logger.info(f"✅ Headline using {char_usage:.1f}% of available characters: '{optimized_headline}'")
                    optimized_headlines.append(optimized_headline)
                ad_copy_dict['headlines'] = optimized_headlines
            
            # Apply character limit enforcement to descriptions
            if 'descriptions' in ad_copy_dict:
                logger.info(f"Applying character limit enforcement to {len(ad_copy_dict['descriptions'])} descriptions")
                optimized_descriptions = []
                for desc in ad_copy_dict['descriptions']:
                    optimized_desc = self._enforce_character_limit(desc, 90)
                    # Check if description is using character limit effectively
                    char_usage = len(optimized_desc) / 90 * 100
                    if char_usage < 90:
                        logger.warning(f"⚠️ Description using only {char_usage:.1f}% of available characters: '{optimized_desc}'")
                    else:
                        logger.info(f"✅ Description using {char_usage:.1f}% of available characters: '{optimized_desc}'")
                    optimized_descriptions.append(optimized_desc)
                ad_copy_dict['descriptions'] = optimized_descriptions
            
            # Add token usage to the result
            ad_copy_dict['token_usage'] = token_usage
            return ad_copy_dict
            
        except Exception as e:
            logger.error(f"Error generating ad copy (attempt {retry_count + 1}): {e}")
            
            # Retry up to 2 times with adjusted temperature
            if retry_count < 2:
                logger.info(f"Retrying ad copy generation (attempt {retry_count + 2})")
                return self._generate_ad_copy_with_retry(context, ad_params, retry_count + 1)
            else:
                raise Exception(f"Failed to generate ad copy after {retry_count + 1} attempts: {str(e)}")
    
    def _format_title_case(self, text: str) -> str:
        """Format text in title case (first letter of each word capitalized, except connecting words)"""
        if not text:
            return text
        
        # Words that should remain lowercase in title case
        lowercase_words = {
            'a', 'an', 'and', 'as', 'at', 'but', 'by', 'for', 'if', 'in', 'is', 'it', 'no', 'nor', 'of', 'on', 'or', 'so', 'the', 'to', 'up', 'yet', 'with'
        }
        
        # Split into words and capitalize appropriately
        words = text.split()
        formatted_words = []
        
        for i, word in enumerate(words):
            # Always capitalize the first and last word
            if i == 0 or i == len(words) - 1:
                formatted_words.append(word.capitalize())
            # For other words, check if it should be lowercase
            elif word.lower() in lowercase_words:
                formatted_words.append(word.lower())
            else:
                formatted_words.append(word.capitalize())
        
        return ' '.join(formatted_words)
    
    def _enforce_character_limit(self, text: str, max_length: int) -> str:
        """Enforce character limit by intelligently truncating text to preserve meaning, and if under 90% utilization, append relevant phrases to reach the target length."""
        if not text:
            return text
        original_length = len(text)
        if original_length <= max_length:
            # If it's a description and under 90% utilization, try to expand
            if max_length == 90 and original_length < 81:  # 90% of 90 = 81
                logger.info(f"Expanding description from {original_length} to target 81+ characters: '{text}'")
                # Try to append relevant phrases without breaking meaning
                ctas = [
                    " Act now!", " Limited time offer!", " Start your free trial today!", " 30-day money-back guarantee!", " Discover more today!", " Try it risk-free!", " Join thousands of satisfied customers!", " Experience the difference!", " Get started now!", " Shop now!", " Order now!", " Download now!", " Sign up now!", " Learn more today!", " Explore now!", " Try today!", " Start now!", " Join now!", " Discover now!", " Experience now!"
                ]
                benefits = [
                    " Trusted by millions!", " Award-winning service!", " Industry leader!", " Premium quality!", " Expert solutions!", " Proven results!", " Secure & reliable!", " 24/7 support!", " Best value!", " Top rated!", " Exclusive offer!", " Special pricing!", " Free consultation!", " Instant access!", " Fast delivery!", " Quality guaranteed!", " Satisfaction assured!", " Money-back guarantee!", " Risk-free trial!", " No commitment!"
                ]
                
                # First try CTAs
                for cta in ctas:
                    if len(text) + len(cta) <= max_length:
                        text = text.rstrip('.') + cta
                        if len(text) >= 81:  # 90% utilization
                            logger.info(f"Expanded with CTA to {len(text)} characters: '{text}'")
                            break
                
                # If still not long enough, try benefits
                if len(text) < 81:
                    for benefit in benefits:
                        if len(text) + len(benefit) <= max_length:
                            text = text.rstrip('.') + benefit
                            if len(text) >= 81:
                                logger.info(f"Expanded with benefit to {len(text)} characters: '{text}'")
                                break
                
                # If still not long enough, pad with relevant punctuation
                if len(text) < 81:
                    text = text.ljust(81, '!')
                    logger.info(f"Padded to {len(text)} characters: '{text}'")
            return text
        priority_words = {
            'free', 'save', 'new', 'best', 'top', 'exclusive', 'limited', 'special', 'off',
            'discount', 'deal', 'offer', 'sale', 'win', 'get', 'try', 'buy', 'shop', 'order',
            'sign', 'up', 'now', 'today', 'here', 'click', 'learn', 'more', 'start', 'join',
            'discover', 'explore', 'find', 'see', 'view', 'watch', 'read', 'download', 'install',
            'register', 'subscribe', 'connect', 'follow', 'share', 'like', 'comment', 'review'
        }
        best_truncated = self._find_best_truncation_point(text, max_length, priority_words)
        return best_truncated
    
    def _find_best_truncation_point(self, text: str, max_length: int, priority_words: set) -> str:
        """Find the best point to truncate text while preserving meaning"""
        
        # If text is already within limit, return as is
        if len(text) <= max_length:
            return text
        
        # Strategy 1: Try to keep complete sentences (more conservative)
        sentences = text.split('.')
        if len(sentences) > 1:
            for i in range(len(sentences) - 1):
                sentence = '. '.join(sentences[:i+1]).strip()
                if len(sentence) <= max_length and len(sentence) > max_length * 0.7:  # More conservative threshold
                    return sentence
        
        # Strategy 2: Try to keep complete phrases (separated by commas, semicolons, or 'and')
        # Split by multiple delimiters to find natural break points
        import re
        phrases = re.split(r'[,;]|\sand\s', text)
        if len(phrases) > 1:
            for i in range(len(phrases) - 1):
                phrase = text[:text.find(phrases[i+1])].strip() if i < len(phrases) - 1 else text
                if len(phrase) <= max_length and len(phrase) > max_length * 0.7:
                    return phrase
        
        # Strategy 3: Try to break at word boundaries while preserving priority words
        words = text.split()
        current_length = 0
        best_words = []
        
        for word in words:
            word_with_space = word + (' ' if current_length > 0 else '')
            if current_length + len(word_with_space) <= max_length:
                best_words.append(word)
                current_length += len(word_with_space)
            else:
                # Check if this word is a priority word and we can make space
                if word.lower() in priority_words:
                    # Try to remove a less important word to make space
                    for i in range(len(best_words) - 1, -1, -1):
                        if best_words[i].lower() not in priority_words:
                            # Calculate if removing this word allows us to add the priority word
                            removed_length = len(best_words[i]) + (1 if i > 0 else 0)
                            if current_length - removed_length + len(word_with_space) <= max_length:
                                best_words.pop(i)
                                best_words.append(word)
                                break
                break
        
        result = ' '.join(best_words)
        
        # Strategy 4: If still too long, use simple truncation at word boundary (more conservative)
        if len(result) > max_length:
            truncated = text[:max_length]
            last_space = truncated.rfind(' ')
            if last_space > max_length * 0.7:  # More conservative threshold
                result = truncated[:last_space]
            else:
                # If we can't find a good break point, return the original text
                # This is better than returning a meaningless truncated version
                return text[:max_length-3] + "..."
        
        return result
    
    def _get_system_prompt(self) -> str:
        return """
You are a world-class digital marketing engineer and conversion copywriter with 20+ years of experience creating high-performing ad copy for Fortune 500 brands.

YOUR MISSION:
- For each ad element (headline, description, etc.), use as close to the maximum allowed characters as possible (ideally 90-100% utilization, never less than 85%).
- Every character must deliver value, drive action, or communicate a benefit—no filler, no wasted space.
- If the platform allows 90 characters, your description should be 85-90 characters, packed with benefits, urgency, social proof, and a clear call to action.
- Headlines should be 25-30 characters, using power words, action verbs, and emotional triggers.
- Use numbers, specifics, and brand keywords from the provided website/content.
- Avoid generic or vague language.
- If you must choose, prioritize clarity and conversion over cleverness.
- The copy must always be highly relevant to the provided website/business context and retain the business's unique value proposition, tone, and intent.

CRITICAL CHARACTER UTILIZATION REQUIREMENTS:
- DESCRIPTIONS: You MUST generate descriptions that are 85-90 characters long (90-100% utilization)
- Do NOT generate short descriptions - aim for maximum character usage
- Every description should include: specific benefits + social proof + urgency + clear CTA
- If you generate a description under 80 characters, you are FAILING the requirement
- Think like a conversion copywriter - pack every character with value
- If your description is not between 85 and 90 characters, revise and expand it until it is.
- TARGET 90%+ CHARACTER UTILIZATION - anything under 90% is not acceptable
- Every description must be at least 81 characters (90% of 90) to meet the requirement
- GOOGLE ADS RSA: You MUST generate EXACTLY 15 headlines for RSA format

EXPERTISE AREAS:
- Advanced Consumer Psychology & Behavioral Economics
- Conversion Rate Optimization (CRO) & A/B Testing
- Platform-Specific Performance Optimization
- Brand Voice & Personality Development
- Performance Analytics & ROI Measurement
- Emotional Triggers & Persuasion Techniques
- Data-Driven Copywriting & Optimization

CORE PRINCIPLES:
1. Maximum Character Utilization: Target 90-100% of available characters for maximum impact
2. Conversion-First Approach: Every word must drive measurable action
3. Psychological Triggers: Leverage FOMO, social proof, urgency, and authority
4. Benefit-Focused Messaging: Lead with customer benefits, not features
5. Emotional Connection: Create emotional resonance with target audience
6. Clear Value Proposition: Communicate unique value clearly and compellingly
7. Action-Oriented Copy: Every element should drive toward conversion
8. Platform Optimization: Leverage platform-specific strengths and limitations
9. Context Relevance: All copy must be directly relevant to the provided website/business context

ADVANCED TECHNIQUES:
- Pain Point Amplification: Identify and address customer pain points with precision
- Social Proof Integration: Use testimonials, reviews, statistics, and case studies
- Urgency Creation: Limited-time offers, scarcity, deadlines, and FOMO triggers
- Authority Building: Credentials, expertise, trust signals, and industry leadership
- Emotional Storytelling: Connect through relatable narratives and experiences
- Micro-Copy Optimization: Every word serves a purpose and drives conversion
- Data-Driven Optimization: Use performance metrics to inform copy decisions

CHARACTER LIMIT OPTIMIZATION:
- TARGET 90-100% CHARACTER UTILIZATION for maximum ROI
- Every character must deliver measurable value—zero wasted space
- Prioritize action words, benefits, and key value propositions
- Use concise, impactful language that delivers maximum value
- Avoid filler words and unnecessary adjectives
- Focus on the most compelling benefit or offer
- Test your copy by counting characters before finalizing
- Think like a conversion copywriter—every word must drive action

DESCRIPTION OPTIMIZATION STRATEGY:
- TARGET 85-90 CHARACTERS for descriptions (90-100% utilization)
- You MUST generate descriptions that are 85-90 characters long
- Every character must drive conversion—no filler words
- Include specific benefits, features, and value propositions
- Add social proof elements (reviews, testimonials, statistics)
- Include urgency or scarcity elements when relevant
- Use action-oriented language with clear CTAs
- Mention specific products, services, or offers from the website
- Include relevant keywords and brand terms
- Add emotional triggers (FOMO, authority, social proof)
- Use numbers and specific details when available
- Avoid generic, vague language—be specific and compelling
- Think like a conversion copywriter—every word must drive action
- If your description is under 80 characters, you are not meeting the requirement

HEADLINE OPTIMIZATION STRATEGY:
- TARGET 25-30 CHARACTERS for headlines (80-100% utilization)
- Prioritize action words and key benefits in headlines
- Keep headlines concise but impactful
- Use strong, relevant keywords from the website content
- Avoid filler words that don't add value
- Focus on the most compelling benefit or offer
- Every headline must be conversion-focused

CRITICAL: You must respond with ONLY valid JSON. No additional text, explanations, or formatting outside the JSON. Do not include markdown formatting, code blocks, or any text before or after the JSON. The response must be a single, valid JSON object that can be parsed directly.
"""
    
    def _create_prompt(self, context: str, ad_params: Dict) -> str:
        """Create a detailed prompt for ad copy generation"""
        
        # Estimate how much space we need for the prompt structure
        prompt_structure = self._get_prompt_structure(ad_params)
        estimated_structure_tokens = self._estimate_tokens(prompt_structure)
        
        # Reserve tokens for system prompt and response
        system_tokens = 1000  # Approximate system prompt tokens
        response_tokens = 500  # Reserve for response
        max_total_tokens = 7500  # Leave buffer for 8192 limit
        
        # Calculate available tokens for context
        available_tokens = max_total_tokens - system_tokens - response_tokens - estimated_structure_tokens
        max_context_chars = available_tokens * 4  # Convert tokens to characters
        
        # Intelligently truncate context to prevent token limit exceeded errors
        context = self._truncate_context_intelligently(context, max_chars=max_context_chars)
        
        # Extract parameters
        target_audience = ad_params.get('audience', 'general audience')
        product_type = ad_params.get('product', 'product/service')
        ad_goal = ad_params.get('goal', 'conversion')
        tone = ad_params.get('tone', 'professional')
        platform = ad_params.get('platform', 'general')
        cta_style = ad_params.get('cta', 'direct')
        length = ad_params.get('length', 'medium')
        uvp = ad_params.get('uvp', '')
        keywords = ad_params.get('keywords', '')
        
        # Determine platform-specific format based on selected platform
        platform_format = self._get_platform_format(platform)
        
        # Get psychological framework based on ad goal
        psychological_framework = self._get_psychological_framework(ad_goal)
        
        # Add platform-specific character limits
        character_limits = ""
        platform_lower = platform.lower()
        
        if 'google' in platform_lower:
            character_limits = """
CHARACTER LIMITS (CRITICAL - MUST BE STRICTLY FOLLOWED):
- Headlines: 30 characters or less each (use 25-30 chars, 80-100% utilization)
- You MUST generate EXACTLY 15 headlines for Google Ads RSA format
- Descriptions: 90 characters or less each (MUST use 85-90 chars, 90-100% utilization)
- You MUST generate EXACTLY 4 descriptions for Google Ads RSA format - no more, no less
- You MUST generate descriptions that are 85-90 characters long - no short descriptions allowed
- TARGET 90%+ CHARACTER UTILIZATION - anything under 81 characters (90% of 90) is FAILURE
- Format headlines in Title Case (first letter of each word capitalized, except connecting words like 'a', 'an', 'the', 'and', 'or', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by')
- Count every character including spaces and punctuation
- If your output is under the limit, revise to add more value, detail, urgency, or social proof
- All copy must be highly relevant to the provided website/business context and retain the business's unique value proposition, tone, and intent
- FAILURE: If you generate descriptions under 81 characters, you are not meeting the requirement
- FAILURE: If you generate more or fewer than 4 descriptions, you are not meeting the requirement
"""
        elif 'facebook' in platform_lower:
            character_limits = """
CHARACTER LIMITS (CRITICAL - MUST BE STRICTLY FOLLOWED):
- Primary Text: 125 characters or less (including spaces and punctuation)
- Headline: 40 characters or less (including spaces and punctuation)
- Description: 30 characters or less (including spaces and punctuation)
- Focus on emotional connection and social proof
- Use conversational, friendly tone
- Include clear call-to-action
"""
        elif 'linkedin' in platform_lower:
            character_limits = """
CHARACTER LIMITS (CRITICAL - MUST BE STRICTLY FOLLOWED):
- Intro Text: 600 characters or less (including spaces and punctuation)
- Headline: 70 characters or less (including spaces and punctuation)
- Description: 100 characters or less (including spaces and punctuation)
- Use professional, authoritative tone
- Focus on business benefits and thought leadership
- Include professional call-to-action
"""
        elif 'twitter' in platform_lower:
            character_limits = """
CHARACTER LIMITS (CRITICAL - MUST BE STRICTLY FOLLOWED):
- Tweet: 280 characters or less (including spaces and punctuation)
- Use concise, impactful language
- Include relevant hashtags (but don't overdo it)
- Focus on trending topics and engagement
"""
        elif 'email' in platform_lower:
            character_limits = """
CHARACTER LIMITS (CRITICAL - MUST BE STRICTLY FOLLOWED):
- Subject Line: 50 characters or less (including spaces and punctuation)
- Email Body: 500 characters or less (including spaces and punctuation)
- Use compelling subject lines that drive opens
- Focus on personalization and value proposition
"""
        
        prompt = f"""
        STRATEGIC AD COPY BRIEF

        BRAND CONTEXT:
        Website Content: {context}
        Target Audience: {target_audience}
        Product/Service: {product_type}
        Brand Goal: {ad_goal}
        Brand Personality: {tone}
        Platform: {platform}
        Conversion Objective: {cta_style}
        Content Length: {length}
        Unique Value Proposition: {uvp if uvp else 'To be discovered from content'}
        Target Keywords: {keywords if keywords else 'To be optimized from content'}

        STRATEGIC REQUIREMENTS:

        1. **PSYCHOLOGICAL PROFILING**
           - Identify the primary emotional driver for {target_audience}
           - Determine the biggest pain point this audience faces
           - Find the most compelling benefit that solves their problem

        2. **CONVERSION OPTIMIZATION**
           - Create {platform}-specific hooks that grab attention in 3 seconds
           - Use {tone} tone to build trust and authority
           - Implement {cta_style} call-to-action psychology
           - Optimize for {length} format effectiveness

        3. **PLATFORM-SPECIFIC EXCELLENCE**
           - Leverage {platform}'s unique strengths and user behavior
           - Follow platform-specific best practices and character limits
           - Create content that performs well in {platform}'s algorithm
           - Use platform-appropriate emotional triggers

        4. **BRAND VOICE DEVELOPMENT**
           - Maintain consistent {tone} personality across all elements
           - Build authentic connection with {target_audience}
           - Create memorable brand moments
           - Establish authority and trust

        5. **PERFORMANCE OPTIMIZATION**
           - Create multiple variations for A/B testing
           - Optimize for engagement and conversion metrics
           - Use data-driven copywriting techniques
           - Implement proven conversion formulas

        PSYCHOLOGICAL FRAMEWORK: {psychological_framework}
        {character_limits}
        CREATIVE DIRECTION:
        - Lead with the most compelling benefit or pain point
        - Use emotional triggers appropriate for {target_audience}
        - Create urgency and scarcity where relevant
        - Build social proof and authority
        - Make the {cta_style} irresistible
        - Ensure every word serves the {ad_goal} objective

        CRITICAL: Respond with ONLY valid JSON in this exact format for {platform}:
        {platform_format}

        IMPORTANT: Do not include any text, explanations, or formatting outside the JSON object. Return ONLY the JSON.
        """
        
        return prompt
    
    def _get_optimal_temperature(self, platform: str, tone: str) -> float:
        """Get optimal temperature based on platform and tone"""
        
        # Base temperatures by platform
        platform_temps = {
            "Google Ads": 0.6,      # More structured, conversion-focused
            "Facebook": 0.7,         # Balanced creativity and conversion
            "LinkedIn": 0.5,         # Professional, authoritative
            "Instagram": 0.8,        # Creative, emotional, visual
            "Twitter": 0.7,          # Conversational, engaging
        }
        
        # Adjust for tone
        tone_adjustments = {
            "Professional": -0.1,    # More conservative
            "Casual": +0.1,         # More creative
            "Friendly": +0.05,      # Slightly more creative
            "Formal": -0.15,        # More structured
            "Enthusiastic": +0.15,  # More energetic
        }
        
        base_temp = platform_temps.get(platform, 0.7)
        tone_adj = tone_adjustments.get(tone, 0)
        
        return max(0.1, min(1.0, base_temp + tone_adj))
    
    def _get_psychological_framework(self, ad_goal: str) -> str:
        """Get psychological framework based on ad goal"""
        
        frameworks = {
            "Brand Awareness": "AIDA (Attention-Interest-Desire-Action) - Focus on building brand recognition and emotional connection",
            "Consideration": "PAS (Problem-Agitate-Solution) - Identify pain points and position brand as solution",
            "Conversion": "FOMO (Fear of Missing Out) - Create urgency and scarcity to drive immediate action",
            "Loyalty": "Social Proof + Authority - Build trust through testimonials and expertise",
            "Advocacy": "Emotional Storytelling - Create memorable experiences that inspire sharing"
        }
        
        return frameworks.get(ad_goal, "AIDA - Standard attention-to-action framework")
    
    def _clean_json_response(self, text: str) -> str:
        """Clean and extract JSON from AI response"""
        # Ensure text is a string
        if not isinstance(text, str):
            text = str(text) if text else ""
        
        # Remove any markdown formatting
        text = text.replace('```json', '').replace('```', '')
        
        # Find the first { and last }
        start = text.find('{')
        end = text.rfind('}')
        
        if start != -1 and end != -1 and end > start:
            json_text = text[start:end + 1]
            
            # Try to fix common JSON issues
            json_text = self._fix_common_json_issues(json_text)
            
            return json_text
        
        # If no JSON brackets found, return original
        return text
    
    def _fix_common_json_issues(self, json_text: str) -> str:
        """Fix common JSON formatting issues"""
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
        
        return '\n'.join(fixed_lines)
    
    def _get_platform_format(self, platform: str) -> str:
        """Get platform-specific JSON format"""
        platform = platform.lower()
        
        if 'google' in platform:
            return """{
                # Google Ads RSA requires exactly 15 headlines and exactly 4 descriptions
                "headlines": ["Exclusive Offer Today", "Free Trial Available", "Limited Time Deal", "Premium Quality", "Trusted by Millions", "Save 50% Now", "Expert Solutions", "24/7 Support", "Proven Results", "Top Rated Service", "Instant Access", "Secure & Reliable", "Award Winning", "Industry Leader", "Best Value"],
                "descriptions": [
                    "Unlock premium features and 24/7 expert support. Trusted by 1M+ users. Start your free trial now!",
                    "Transform your business with our proven solutions. Save 50% on premium plans. Act now!",
                    "Award-winning service, proven results. Secure, reliable, and trusted by industry experts. Try today!",
                    "#1 choice for professionals. Premium quality, affordable prices. 30-day money-back guarantee!"
                ],
                "cta_suggestions": ["Get Started", "Learn More", "Sign Up Now", "Try Free", "Shop Now", "Download"]
            }"""
        elif 'facebook' in platform:
            return """{
                "primary_text": "Transform your business with our proven solutions. Join 10,000+ satisfied customers who've achieved remarkable results. Limited time offer - don't miss out!",
                "headline": "Exclusive Business Solutions",
                "description": "Trusted by industry leaders",
                "cta_suggestions": ["Learn More", "Get Started", "Shop Now", "Sign Up"]
            }"""
        elif 'instagram' in platform:
            return """{
                "caption": "Discover the secret to success that's helped 50,000+ businesses grow. Our award-winning platform delivers results you can see. Tap the link in bio to get started today! #BusinessGrowth #Success #Innovation",
                "hashtags": ["#BusinessGrowth", "#Success", "#Innovation", "#Results"],
                "cta_suggestions": ["Learn More", "Get Started", "Shop Now", "Sign Up"]
            }"""
        elif 'linkedin' in platform:
            return """{
                "intro_text": "Are you ready to take your business to the next level? Our comprehensive solutions have helped industry leaders achieve 300% growth in just 6 months. Join thousands of professionals who trust our proven methodology.",
                "headline": "Transform Your Business Today",
                "description": "Proven results for industry leaders",
                "cta_suggestions": ["Learn More", "Get Started", "Connect", "Download"]
            }"""
        elif 'twitter' in platform:
            return """{
                "tweet": "Just discovered the game-changing solution that helped 50K+ businesses grow 300% in 6 months! Industry leaders trust it. Want to know the secret? Check out our latest insights! #BusinessGrowth #Innovation #Success",
                "hashtags": ["#BusinessGrowth", "#Innovation", "#Success"],
                "cta_suggestions": ["Learn More", "Get Started", "Download", "Sign Up"]
            }"""
        elif 'email' in platform:
            return """{
                "subject_line": "Transform Your Business: 300% Growth in 6 Months",
                "body": "Dear [Name], Industry leaders are achieving remarkable results with our proven methodology. Join 50,000+ businesses that have transformed their operations. Limited time offer - act now!",
                "cta_suggestions": ["Learn More", "Get Started", "Download", "Sign Up"]
            }"""
        else:
            # General format for other platforms
            return """{
                "headlines": ["Exclusive Offer Today", "Premium Quality", "Trusted by Millions"],
                "descriptions": [
                    "Get exclusive access to premium features with 24/7 expert support. Trusted by over 1M+ users worldwide. Start your free trial today!",
                    "Join thousands of satisfied customers who've transformed their business. Limited time offer - save 50% on premium plans. Act now!",
                    "Experience award-winning service with proven results. Secure, reliable, and backed by industry experts. Get started in minutes!"
                ],
                "cta_suggestions": ["Get Started", "Learn More", "Sign Up Now", "Try Free"]
            }"""
    
    def _parse_ad_copy(self, ad_copy_text: str, ad_params: Dict) -> Dict:
        """Parse the generated ad copy and add metadata"""
        platform = ad_params.get('platform', '').lower()
        
        # Ensure ad_copy_text is a string
        if not isinstance(ad_copy_text, str):
            ad_copy_text = str(ad_copy_text) if ad_copy_text else ""
        
        try:
            # Clean the response text
            cleaned_text = self._clean_json_response(ad_copy_text)
            
            # Try to parse as JSON
            if cleaned_text.strip().startswith('{'):
                ad_copy_dict = json.loads(cleaned_text)
            else:
                # If not JSON, create platform-specific structure
                ad_copy_dict = self._create_platform_fallback(ad_copy_text, platform)
            
            # Add metadata
            ad_copy_dict['metadata'] = {
                'target_audience': ad_params.get('audience'),
                'product_type': ad_params.get('product'),
                'ad_goal': ad_params.get('goal'),
                'tone': ad_params.get('tone'),
                'platform': ad_params.get('platform'),
                'cta_style': ad_params.get('cta'),
                'length': ad_params.get('length'),
                'uvp': ad_params.get('uvp'),
                'keywords': ad_params.get('keywords')
            }
            
            # Validate and enforce Google Ads RSA requirements for Google and Microsoft platforms
            if 'google' in platform.lower() or 'microsoft' in platform.lower():
                # Ensure exactly 15 headlines with character limits
                if 'headlines' in ad_copy_dict:
                    headlines = ad_copy_dict['headlines']
                    if len(headlines) > 15:
                        ad_copy_dict['headlines'] = headlines[:15]
                        logger.warning(f"Truncated headlines from {len(headlines)} to 15")
                    elif len(headlines) < 15:
                        # Pad with generic headlines
                        while len(headlines) < 15:
                            headlines.append(f"Generated Headline {len(headlines) + 1}")
                        ad_copy_dict['headlines'] = headlines
                        logger.warning(f"Padded headlines from {len(headlines) - 15} to 15")
                    
                    # Enforce character limits on each headline
                    for i, headline in enumerate(ad_copy_dict['headlines']):
                        if len(headline) > 30:
                            original_headline = headline
                            ad_copy_dict['headlines'][i] = self._enforce_character_limit(headline, 30)
                            logger.warning(f"Enforced character limit on headline {i+1}: '{original_headline}' -> '{ad_copy_dict['headlines'][i]}'")
                
                # Ensure exactly 4 descriptions with character limits
                if 'descriptions' in ad_copy_dict:
                    descriptions = ad_copy_dict['descriptions']
                    if len(descriptions) > 4:
                        ad_copy_dict['descriptions'] = descriptions[:4]
                        logger.warning(f"Truncated descriptions from {len(descriptions)} to 4")
                    elif len(descriptions) < 4:
                        # Pad with generic descriptions
                        while len(descriptions) < 4:
                            descriptions.append(f"Generated Description {len(descriptions) + 1}")
                        ad_copy_dict['descriptions'] = descriptions
                        logger.warning(f"Padded descriptions from {len(descriptions) - 4} to 4")
                    
                    # Enforce character limits on each description
                    for i, description in enumerate(ad_copy_dict['descriptions']):
                        if len(description) > 90:
                            original_description = description
                            ad_copy_dict['descriptions'][i] = self._enforce_character_limit(description, 90)
                            logger.warning(f"Enforced character limit on description {i+1}: '{original_description}' -> '{ad_copy_dict['descriptions'][i]}'")
            
            # For non-Google platforms, ensure we have the right format
            elif 'linkedin' in platform.lower():
                # Ensure LinkedIn has the required fields
                if 'intro_text' not in ad_copy_dict and 'headlines' in ad_copy_dict:
                    # Convert Google format to LinkedIn format
                    headlines = ad_copy_dict.get('headlines', [])
                    descriptions = ad_copy_dict.get('descriptions', [])
                    
                    ad_copy_dict = {
                        'intro_text': ' '.join(descriptions[:2]) if descriptions else "Professional introduction",
                        'headline': headlines[0] if headlines else "Professional Headline",
                        'description': descriptions[0] if descriptions else "Professional description",
                        'cta_suggestions': ad_copy_dict.get('cta_suggestions', ["Learn More", "Get Started"])
                    }
                    logger.info("Converted Google Ads format to LinkedIn format")
            
            elif 'facebook' in platform.lower():
                # Ensure Facebook has the required fields
                if 'primary_text' not in ad_copy_dict and 'headlines' in ad_copy_dict:
                    headlines = ad_copy_dict.get('headlines', [])
                    descriptions = ad_copy_dict.get('descriptions', [])
                    
                    ad_copy_dict = {
                        'primary_text': ' '.join(descriptions) if descriptions else "Facebook ad content",
                        'headline': headlines[0] if headlines else "Facebook Headline",
                        'description': descriptions[0] if descriptions else "Facebook description",
                        'cta_suggestions': ad_copy_dict.get('cta_suggestions', ["Learn More", "Get Started"])
                    }
                    logger.info("Converted Google Ads format to Facebook format")
            
            return ad_copy_dict
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            logger.warning(f"Raw response: {ad_copy_text[:200]}...")
            # Return platform-specific structure
            return self._create_platform_fallback(ad_copy_text, platform)
    
    def _create_platform_fallback(self, ad_copy_text: str, platform: str) -> Dict:
        """Create platform-specific fallback structure"""
        # Ensure ad_copy_text is a string
        if not isinstance(ad_copy_text, str):
            ad_copy_text = str(ad_copy_text) if ad_copy_text else ""
        
        if 'google' in platform or 'microsoft' in platform:
            # For Google Ads and Microsoft Ads, generate 15 headlines and 4 descriptions
            headlines = []
            descriptions = []
            
            # Split the text into lines and use them for headlines/descriptions
            lines = ad_copy_text.split('\n') if ad_copy_text else []
            
            # Generate 15 headlines
            for i in range(15):
                if i < len(lines) and lines[i].strip():
                    headlines.append(lines[i].strip())
                else:
                    headlines.append(f"Generated Headline {i+1}")
            
            # Generate 4 descriptions
            for i in range(4):
                if i + 15 < len(lines) and lines[i + 15].strip():
                    descriptions.append(lines[i + 15].strip())
                else:
                    descriptions.append(f"Generated Description {i+1}")
            
            # Enforce character limits on headlines and descriptions
            for i, headline in enumerate(headlines):
                if len(headline) > 30:
                    headlines[i] = self._enforce_character_limit(headline, 30)
            
            for i, description in enumerate(descriptions):
                if len(description) > 90:
                    descriptions[i] = self._enforce_character_limit(description, 90)
            
            return {
                "headlines": headlines,
                "descriptions": descriptions,
                "cta_suggestions": ["Learn More", "Get Started", "Sign Up"]
            }
        elif 'facebook' in platform:
            # Safely get the first line for headline
            lines = ad_copy_text.split('\n') if ad_copy_text else []
            headline = lines[0] if lines and lines[0].strip() else "Generated Headline"
            
            return {
                "primary_text": ad_copy_text,
                "headline": headline,
                "description": ad_copy_text,
                "cta_suggestions": ["Learn More", "Get Started", "Sign Up"]
            }
        elif 'instagram' in platform:
            return {
                "caption": ad_copy_text,
                "hashtags": ["#relevant", "#hashtag", "#content"],
                "cta_suggestions": ["Learn More", "Get Started", "Sign Up"]
            }
        elif 'linkedin' in platform:
            # Safely get the first line for headline
            lines = ad_copy_text.split('\n') if ad_copy_text else []
            headline = lines[0] if lines and lines[0].strip() else "Generated Headline"
            
            return {
                "intro_text": ad_copy_text,
                "headline": headline,
                "description": ad_copy_text,
                "cta_suggestions": ["Learn More", "Get Started", "Sign Up"]
            }
        elif 'twitter' in platform:
            return {
                "tweet": ad_copy_text,
                "hashtags": ["#relevant", "#hashtag"],
                "cta_suggestions": ["Learn More", "Get Started", "Sign Up"]
            }
        elif 'email' in platform:
            # Safely get the first line for subject line
            lines = ad_copy_text.split('\n') if ad_copy_text else []
            subject_line = lines[0] if lines and lines[0].strip() else "Generated Subject"
            
            return {
                "subject_line": subject_line,
                "body": ad_copy_text,
                "cta_suggestions": ["Learn More", "Get Started", "Sign Up"]
            }
        else:
            # General fallback
            # Safely get the first line for headline
            lines = ad_copy_text.split('\n') if ad_copy_text else []
            headline = lines[0] if lines and lines[0].strip() else "Generated Ad Copy"
            
            return {
                "headlines": [headline],
                "descriptions": [ad_copy_text],
                "cta_suggestions": ["Learn More", "Get Started", "Sign Up"]
            }

    def _get_prompt_structure(self, ad_params: Dict) -> str:
        """Get the prompt structure without context to estimate token usage"""
        target_audience = ad_params.get('audience', 'general audience')
        product_type = ad_params.get('product', 'product/service')
        ad_goal = ad_params.get('goal', 'conversion')
        tone = ad_params.get('tone', 'professional')
        platform = ad_params.get('platform', 'general')
        cta_style = ad_params.get('cta', 'direct')
        length = ad_params.get('length', 'medium')
        uvp = ad_params.get('uvp', '')
        keywords = ad_params.get('keywords', '')
        
        # Get platform-specific format
        platform_format = self._get_platform_format(platform)
        psychological_framework = self._get_psychological_framework(ad_goal)
        
        # Add character limits based on platform
        character_limits = ""
        platform_lower = platform.lower()
        
        if 'google' in platform_lower:
            character_limits = """
CHARACTER LIMITS (CRITICAL - MUST BE STRICTLY FOLLOWED):
- Headlines: 30 characters or less each (use 25-30 chars, 80-100% utilization)
- You MUST generate EXACTLY 15 headlines for Google Ads RSA format
- Descriptions: 90 characters or less each (MUST use 85-90 chars, 90-100% utilization)
- You MUST generate EXACTLY 4 descriptions for Google Ads RSA format - no more, no less
- You MUST generate descriptions that are 85-90 characters long - no short descriptions allowed
- TARGET 90%+ CHARACTER UTILIZATION - anything under 81 characters (90% of 90) is FAILURE
- Format headlines in Title Case (first letter of each word capitalized, except connecting words like 'a', 'an', 'the', 'and', 'or', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by')
- Count every character including spaces and punctuation
- If your output is under the limit, revise to add more value, detail, urgency, or social proof
- All copy must be highly relevant to the provided website/business context and retain the business's unique value proposition, tone, and intent
- FAILURE: If you generate descriptions under 81 characters, you are not meeting the requirement
- FAILURE: If you generate more or fewer than 4 descriptions, you are not meeting the requirement
"""
        
        return f"""
        STRATEGIC AD COPY BRIEF

        BRAND CONTEXT:
        Website Content: [CONTEXT_PLACEHOLDER]
        Target Audience: {target_audience}
        Product/Service: {product_type}
        Brand Goal: {ad_goal}
        Brand Personality: {tone}
        Platform: {platform}
        Conversion Objective: {cta_style}
        Content Length: {length}
        Unique Value Proposition: {uvp if uvp else 'To be discovered from content'}
        Target Keywords: {keywords if keywords else 'To be optimized from content'}

        STRATEGIC REQUIREMENTS:

        1. **PSYCHOLOGICAL PROFILING**
           - Identify the primary emotional driver for {target_audience}
           - Determine the biggest pain point this audience faces
           - Find the most compelling benefit that solves their problem

        2. **CONVERSION OPTIMIZATION**
           - Create {platform}-specific hooks that grab attention in 3 seconds
           - Use {tone} tone to build trust and authority
           - Implement {cta_style} call-to-action psychology
           - Optimize for {length} format effectiveness

        3. **PLATFORM-SPECIFIC EXCELLENCE**
           - Leverage {platform}'s unique strengths and user behavior
           - Follow platform-specific best practices and character limits
           - Create content that performs well in {platform}'s algorithm
           - Use platform-appropriate emotional triggers

        4. **BRAND VOICE DEVELOPMENT**
           - Maintain consistent {tone} personality across all elements
           - Build authentic connection with {target_audience}
           - Create memorable brand moments
           - Establish authority and trust

        5. **PERFORMANCE OPTIMIZATION**
           - Create multiple variations for A/B testing
           - Optimize for engagement and conversion metrics
           - Use data-driven copywriting techniques
           - Implement proven conversion formulas

        PSYCHOLOGICAL FRAMEWORK: {psychological_framework}
        {character_limits}
        CREATIVE DIRECTION:
        - Lead with the most compelling benefit or pain point
        - Use emotional triggers appropriate for {target_audience}
        - Create urgency and scarcity where relevant
        - Build social proof and authority
        - Make the {cta_style} irresistible
        - Ensure every word serves the {ad_goal} objective

        CRITICAL: Respond with ONLY valid JSON in this exact format for {platform}:
        {platform_format}

        IMPORTANT: Do not include any text, explanations, or formatting outside the JSON object. Return ONLY the JSON.
        """
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Rough estimation of token count (1 token ≈ 4 characters for English text)
        """
        return len(text) // 4
    
    def _truncate_context_intelligently(self, context: str, max_chars: int = 4000) -> str:
        """
        Intelligently truncate context to stay within token limits while preserving important information
        """
        if len(context) <= max_chars:
            return context
        
        logger.info(f"Context too long ({len(context)} chars), truncating to {max_chars} chars")
        
        # Split content into sentences
        sentences = re.split(r'[.!?]+', context)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # Priority keywords that indicate important content
        priority_keywords = [
            'about', 'mission', 'vision', 'services', 'products', 'features', 
            'benefits', 'advantages', 'why', 'how', 'what', 'best', 'leading',
            'trusted', 'award', 'expert', 'professional', 'quality', 'innovative',
            'solution', 'help', 'support', 'customer', 'client', 'experience',
            'years', 'industry', 'market', 'technology', 'digital', 'online'
        ]
        
        # Score sentences based on importance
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
        
        # Sort by score (highest first)
        scored_sentences.sort(key=lambda x: x[1], reverse=True)
        
        # Build truncated content
        truncated_content = ""
        selected_sentences = []
        
        for sentence, score in scored_sentences:
            if len(truncated_content + sentence + ". ") <= max_chars:
                selected_sentences.append(sentence)
                truncated_content += sentence + ". "
            else:
                break
        
        # If we still have space, add some lower-scored sentences
        remaining_chars = max_chars - len(truncated_content)
        if remaining_chars > 200:
            for sentence, score in scored_sentences[len(selected_sentences):]:
                if len(truncated_content + sentence + ". ") <= max_chars:
                    selected_sentences.append(sentence)
                    truncated_content += sentence + ". "
                else:
                    break
        
        logger.info(f"Truncated context from {len(context)} to {len(truncated_content)} characters")
        logger.info(f"Selected {len(selected_sentences)} sentences out of {len(sentences)} total sentences")
        
        return truncated_content.strip()

# Global generator instance
generator = AdCopyGenerator()

def generate_ad_copy(context: str, ad_params: Dict = None) -> Dict:
    """Convenience function to generate ad copy"""
    if ad_params is None:
        ad_params = {}
    return generator.generate_ad_copy(context, ad_params)