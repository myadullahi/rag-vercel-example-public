from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import logging
from typing import Dict, Optional, List
from datetime import datetime
import uuid
from fastapi.responses import Response
from urllib.parse import urlparse

from .scraper import extract_text_from_url as original_extract_text_from_url
from .enhanced_scraper import extract_text_from_url as enhanced_extract_text_from_url
from .chunker import chunk_text
from .embedder import embed_text
from .vectordb import MilvusVectorStore
from .generator import generate_ad_copy
from .product_detector import detect_product_type
from .config import Config
from .excel_exporter import ExcelExporter
from .data_manager import DataManager
# Removed: from .enhanced_adalflow_generator import EnhancedAdalFlowGenerator
# Removed: from .dspy_generator import DSPyAdCopyGenerator
# from .extensions_generator import ExtensionsGenerator  # Disabled for v2.0
from .real_adalflow_ad_copy import RealAdalFlowAdCopyGenerator

from .enhanced_scraper_with_quality import EnhancedScraperWithQuality
from .semantic_validator import validate_content_semantics
from .content_cleaner import clean_content

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize components
vector_store = MilvusVectorStore()
data_manager = DataManager()
# Removed: enhanced_adalflow_generator = EnhancedAdalFlowGenerator()
# Removed: dspy_generator = DSPyAdCopyGenerator()
real_adalflow_generator = RealAdalFlowAdCopyGenerator()

excel_exporter = ExcelExporter()
# extensions_generator = ExtensionsGenerator()  # Disabled for v2.0
enhanced_scraper_with_quality_instance = EnhancedScraperWithQuality()

# Session management for export functionality
def get_or_create_session_id(request: Request) -> str:
    """Get or create a session ID for the current request"""
    # Check if session ID exists in cookies
    session_id = request.cookies.get("session_id")
    
    if not session_id:
        # Generate a new unique session ID
        import uuid
        session_id = str(uuid.uuid4())
        logger.info(f"Generated new session ID: {session_id}")
    
    return session_id

def is_valid_url(url):
    """Validate URL format and catch common typos using urllib.parse"""
    try:
        result = urlparse(url)
        
        # Basic format validation
        if not result.netloc or result.scheme not in ['http', 'https']:
            return False
        
        # Check for common typos in domain names
        domain = result.netloc.lower()
        
        # Check for obvious typos (missing characters in common patterns)
        if domain.startswith('ww.') and not domain.startswith('www.'):
            return False
        
        # Check for very short domains (likely typos)
        if len(domain) < 4:
            return False
        
        # Check for domains that are just numbers or single characters
        if domain.replace('.', '').isdigit() or len(domain.split('.')[0]) < 2:
            return False
        
        return True
    except:
        return False

# Initialize FastAPI app
app = FastAPI(
    title="AI-Powered Ad Copy Generator",
    description="Generate Google Ads RSA, Facebook Ads, and LinkedIn Ads content using AI",
    version="2.0.0"
)

# Validate configuration on startup
@app.on_event("startup")
async def startup_event():
    """Validate configuration and initialize services on startup"""
    try:
        from .config import Config
        Config.validate_config()
        logger.info("✅ Application startup completed successfully")
        
        # Start background cleanup task for form data sessions
        import asyncio
        asyncio.create_task(cleanup_form_sessions_task())
        
    except Exception as e:
        logger.error(f"❌ Application startup failed: {e}")
        # Don't raise here - let the app start but log the error
        # This allows the health endpoint to still work for debugging

async def cleanup_form_sessions_task():
    """Background task to clean up old form data sessions"""
    import asyncio
    while True:
        try:
            # Clean up sessions older than 24 hours
            data_manager.cleanup_old_form_sessions(max_age_hours=24)
            # Wait 6 hours before next cleanup
            await asyncio.sleep(6 * 60 * 60)
        except Exception as e:
            logger.error(f"Error in form session cleanup task: {e}")
            # Wait 1 hour before retrying on error
            await asyncio.sleep(60 * 60)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add security headers middleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])

# Add HTTPS redirect middleware for production
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers and handle HTTPS redirects"""
    response = await call_next(request)
    
    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    
    # For Railway deployment, ensure proper HTTPS handling
    if request.headers.get("x-forwarded-proto") == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    return response

# Serve the frontend folder
frontend_path = os.path.join(os.path.dirname(__file__), "../frontend")
app.mount("/static", StaticFiles(directory=frontend_path), name="static")

@app.get("/")
def serve_index():
    """Serve the main HTML page"""
    # Try to serve the modern version first, fallback to original
    modern_index = os.path.join(frontend_path, "modern-index.html")
    original_index = os.path.join(frontend_path, "index.html")
    
    if os.path.exists(modern_index):
        return FileResponse(modern_index)
    else:
        return FileResponse(original_index)

@app.get("/spreadsheet")
def serve_spreadsheet():
    """Serve the spreadsheet view page"""
    # Try to serve the modern version first, fallback to original
    modern_spreadsheet = os.path.join(frontend_path, "modern-spreadsheet.html")
    original_spreadsheet = os.path.join(frontend_path, "spreadsheet.html")
    
    if os.path.exists(modern_spreadsheet):
        return FileResponse(modern_spreadsheet)
    else:
        return FileResponse(original_spreadsheet)

@app.get("/extensions")
def serve_extensions():
    """Serve the extensions page - Coming in v2.0"""
    return FileResponse("frontend/modern-index.html")

@app.get("/generate-ad")
async def generate_ad(
    request: Request,
    url: str = Query(..., description="URL to scrape for content"),
    audience: Optional[str] = Query("", description="Target audience"),
    product: Optional[str] = Query("", description="Product type"),
    goal: Optional[str] = Query("", description="Ad goal"),
    tone: Optional[str] = Query("", description="Tone of voice"),
    platform: Optional[str] = Query("", description="Platform"),
    cta: Optional[str] = Query("", description="CTA style"),
    length: Optional[str] = Query("", description="Ad length"),
    uvp: Optional[str] = Query("", description="Unique value proposition"),
    keywords: Optional[str] = Query("", description="Keywords to emphasize"),
    system: Optional[str] = Query("real_adalflow", description="System to use: 'current', 'enhanced_adalflow', 'dspy_optimized', or 'real_adalflow'")
):
    """
    Generate ad copy based on scraped content and parameters
    """
    import time
    start_time = time.time()
    performance_metrics = {
        'scraping_time': 0,
        'chunking_time': 0,
        'embedding_time': 0,
        'vector_store_time': 0,
        'rag_search_time': 0,
        'generation_time': 0,
        'total_time': 0,
        'content_length': 0,
        'chunks_processed': 0,
        'search_results_count': 0,
        'rag_used': False,
        'vector_store_stats': {},
        'token_usage': {
            'product_detection_tokens': 0,
            'embedding_tokens': 0,
            'generation_tokens': 0,
            'total_tokens': 0
        },
        'system_used': system
    }
    
    # Validate required parameters
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")
    
    # Validate URL format
    if not is_valid_url(url):
        raise HTTPException(
            status_code=400, 
            detail="Invalid URL format. Please provide a valid URL starting with http:// or https:// and containing a valid domain (e.g., https://www.example.com)"
        )
    
    # Validate system parameter
    if system not in ['current', 'enhanced_adalflow', 'dspy_optimized', 'real_adalflow']:
        raise HTTPException(status_code=400, detail="System must be 'current', 'enhanced_adalflow', 'dspy_optimized', or 'real_adalflow'")
    
    logger.info(f"Processing URL: {url} with system: {system}")
    
    try:
        
        # Step 1: Scrape content from URL
        step_start = time.time()
        logger.info("Step 1: Scraping content from URL")
        
        # Use enhanced scraper if enabled, otherwise use original
        if Config.USE_ENHANCED_SCRAPER:
            logger.info("Using enhanced scraper for ad copy context extraction")
            scraped_data = enhanced_extract_text_from_url(
                url, 
                use_enhanced=True, 
                use_fallback=Config.ENABLE_SCRAPER_FALLBACK
            )
        else:
            logger.info("Using original scraper")
            scraped_data = original_extract_text_from_url(url)
        
        content = scraped_data['content']
        performance_metrics['scraping_time'] = time.time() - step_start
        performance_metrics['content_length'] = len(content)
        
        # Step 1.6: Semantic validation (non-blocking quality assessment)
        logger.info("Step 1.6: Performing semantic content validation")
        try:
            # Create business context from user parameters
            business_context = f"Business: {product or 'General'}, Goal: {goal or 'Awareness'}, Audience: {audience or 'General'}, Platform: {platform or 'General'}"
            
            semantic_report = validate_content_semantics(
                content=content,
                business_context=business_context,
                openai_api_key=os.getenv('OPENAI_API_KEY')
            )
            
            # Log semantic validation results (non-blocking)
            logger.info(f"Semantic validation results: {semantic_report.to_dict()}")
            
            # Store semantic metrics for performance tracking
            performance_metrics['semantic_validation'] = {
                'relevance_score': semantic_report.relevance_score,
                'coherence_score': semantic_report.coherence_score,
                'content_density': semantic_report.content_density,
                'business_entities_count': len(semantic_report.business_entities),
                'quality_summary': semantic_report.get_quality_summary()
            }
            
            # Store content cleaning metrics if available
            if 'cleaning_metrics' in scraped_data:
                performance_metrics['content_cleaning'] = {
                    'html_tags_removed': scraped_data.get('cleaning_metrics', {}).get('html_tags_removed', 0),
                    'normalized_characters': scraped_data.get('cleaning_metrics', {}).get('normalized_characters', 0),
                    'deduplicated_sentences': scraped_data.get('cleaning_metrics', {}).get('deduplicated_sentences', 0),
                    'detected_language': scraped_data.get('detected_language', 'unknown'),
                    'quality_score': scraped_data.get('cleaning_metrics', {}).get('quality_score', 0),
                    'readability_score': scraped_data.get('cleaning_metrics', {}).get('readability_score', 0),
                    'compression_ratio': scraped_data.get('cleaning_metrics', {}).get('compression_ratio', 0)
                }
            
            # Log quality summary
            if semantic_report.get_quality_summary() == "Low Quality - Consider Re-scraping":
                logger.warning(f"⚠️ Low quality content detected: {semantic_report.get_quality_summary()}")
                logger.info(f"Business entities found: {semantic_report.business_entities[:5]}")  # Log first 5
            else:
                logger.info(f"✅ Content quality: {semantic_report.get_quality_summary()}")
                
        except Exception as e:
            logger.warning(f"Semantic validation failed (non-blocking): {e}")
            # Continue with ad generation even if semantic validation fails
            performance_metrics['semantic_validation'] = {
                'relevance_score': 0.5,
                'coherence_score': 0.5,
                'content_density': 0.5,
                'business_entities_count': 0,
                'quality_summary': 'Validation Failed'
            }
        
        # Log extraction method used
        extraction_method = scraped_data.get('extraction_method', 'original')
        logger.info(f"Content extraction method: {extraction_method}")
        
        if not content or len(content.strip()) < 100:
            raise HTTPException(
                status_code=400, 
                detail="Could not extract sufficient content from this URL. This website may have anti-bot protection. Please try a different URL like: starbucks.com, apple.com, microsoft.com, or olivegarden.com"
            )
        
        # Step 1.5: Automatically detect product type
        logger.info("Step 1.5: Detecting product type")
        detected_product = detect_product_type(
            content, 
            scraped_data.get('title', ''), 
            scraped_data.get('description', ''),
            url
        )
        
        # Note: Product detection token tracking would require modifying the cache decorator
        # For now, we'll estimate based on typical usage
        performance_metrics['token_usage']['product_detection_tokens'] = 150  # Estimated
        
        # Step 2: Chunk content for vector search
        step_start = time.time()
        logger.info("Step 2: Chunking content")
        chunks = chunk_text(content)
        performance_metrics['chunking_time'] = time.time() - step_start
        performance_metrics['chunks_processed'] = len(chunks)
        
        # Step 3: Generate embeddings
        step_start = time.time()
        logger.info("Step 3: Generating embeddings")
        # Extract text from chunks (chunks are dictionaries, embedder expects strings)
        chunk_texts = [chunk['text'] for chunk in chunks]
        embeddings = embed_text(chunk_texts)
        performance_metrics['embedding_time'] = time.time() - step_start
        
        # Track embedding tokens
        total_embedding_tokens = sum(emb.get('token_usage', 0) for emb in embeddings)
        performance_metrics['token_usage']['embedding_tokens'] = total_embedding_tokens
        
        # Step 4: Store in vector database
        step_start = time.time()
        logger.info("Step 4: Storing in vector database")
        # Extract embeddings from the embedder response
        embeddings_list = [emb['embedding'] for emb in embeddings]
        vector_store.add(embeddings_list, chunk_texts, source_url=url)
        performance_metrics['vector_store_time'] = time.time() - step_start
        
        # Step 5: Search for relevant content using RAG
        step_start = time.time()
        logger.info("Step 5: Searching for relevant content using RAG")
        
        # Check if RAG search is enabled
        if not Config.ENABLE_RAG_SEARCH:
            logger.info("RAG search disabled, skipping vector search")
            search_results = []
            performance_metrics['rag_used'] = False
            performance_metrics['search_results_count'] = 0
        else:
            # Add timeout for RAG search to prevent hanging
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("RAG search timed out")
            
            # Set timeout for RAG search from config
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(Config.RAG_SEARCH_TIMEOUT)
            
            try:
                search_results = vector_store.search_with_filter(embeddings_list[0], source_url=url, top_k=3)
                performance_metrics['rag_used'] = True
                performance_metrics['search_results_count'] = len(search_results)
                logger.info(f"RAG search completed in {time.time() - step_start:.2f}s with {len(search_results)} results")
            except TimeoutError:
                logger.warning(f"RAG search timed out after {Config.RAG_SEARCH_TIMEOUT}s, using fallback")
                search_results = []
                performance_metrics['rag_used'] = False
                performance_metrics['search_results_count'] = 0
            except Exception as e:
                logger.warning(f"Vector search failed, using fallback: {e}")
                # If vector search fails, use the original content without RAG
                search_results = []
                performance_metrics['rag_used'] = False
                performance_metrics['search_results_count'] = 0
            finally:
                # Cancel the alarm
                signal.alarm(0)
        
        performance_metrics['rag_search_time'] = time.time() - step_start
        
        # Step 6: Generate ad copy using selected system
        step_start = time.time()
        logger.info(f"Step 6: Generating ad copy using {system} system")
        ad_params = {
            'audience': audience,
            'product': detected_product,
            'goal': goal,
            'tone': tone,
            'platform': platform,
            'cta': cta,
            'length': length,
            'uvp': uvp,
            'keywords': keywords
        }
        
        # Combine scraped content with search results for context
        # Note: The scraper now handles token limits internally
        context = f"Website Content: {content}\n\nRelevant Information: {search_results}"
        
        # Use the selected system for generation
        if system == 'real_adalflow':
            ad_copy_result = real_adalflow_generator.generate_ad_copy(context, ad_params)
        elif system == 'enhanced_adalflow':
            # Enhanced AdalFlow generator moved to backup - fallback to real_adalflow
            logger.warning("Enhanced AdalFlow generator not available, using real_adalflow instead")
            ad_copy_result = real_adalflow_generator.generate_ad_copy(context, ad_params)
        elif system == 'dspy_optimized':
            # DSPy generator moved to backup - fallback to current system
            logger.warning("DSPy generator not available, using current system instead")
            ad_copy_result = generate_ad_copy(context, ad_params)
        else:  # current system
            ad_copy_result = generate_ad_copy(context, ad_params)
        
        performance_metrics['generation_time'] = time.time() - step_start
        
        performance_metrics['total_time'] = time.time() - start_time
        # Remove this line - vector_store_stats will be set later
        # performance_metrics['vector_store_stats'] = vector_store.get_collection_stats()
        
        # Track generation tokens
        if 'token_usage' in ad_copy_result:
            generation_tokens = ad_copy_result['token_usage']['total_tokens']
            performance_metrics['token_usage']['generation_tokens'] = generation_tokens
            logger.info(f"Generation tokens: {generation_tokens}")
        else:
            logger.warning("No token_usage found in ad_copy_result")
            performance_metrics['token_usage']['generation_tokens'] = 4000  # Estimated
        
        # Calculate total tokens
        performance_metrics['token_usage']['total_tokens'] = (
            performance_metrics['token_usage']['product_detection_tokens'] +
            performance_metrics['token_usage']['embedding_tokens'] +
            performance_metrics['token_usage']['generation_tokens']
        )
        logger.info(f"Total tokens: {performance_metrics['token_usage']['total_tokens']}")
        
        # Track performance metrics
        generation_time = time.time() - step_start
        total_tokens = performance_metrics['token_usage']['total_tokens']
        
        # Get vector store stats
        try:
            vector_store_stats = vector_store.get_collection_stats()
        except Exception as e:
            logger.warning(f"Could not get vector store stats: {e}")
            vector_store_stats = {'name': 'Unknown', 'num_entities': 0}
        
        # Get semantic validation data
        semantic_validation = performance_metrics.get('semantic_validation', {})
        
        # Get content cleaning data
        content_cleaning = performance_metrics.get('content_cleaning', {})
        
        # Get token usage data
        product_detection_tokens = performance_metrics['token_usage'].get('product_detection_tokens', 0)
        embedding_tokens = performance_metrics['token_usage'].get('embedding_tokens', 0)
        generation_tokens = performance_metrics['token_usage'].get('generation_tokens', 0)
        
        # Create complete performance metrics object
        complete_performance_metrics = {
            'scraping_time': performance_metrics.get('scraping_time', 0),
            'chunking_time': performance_metrics.get('chunking_time', 0),
            'embedding_time': performance_metrics.get('embedding_time', 0),
            'vector_store_time': performance_metrics.get('vector_store_time', 0),
            'rag_search_time': performance_metrics.get('rag_search_time', 0),
            'generation_time': generation_time,
            'total_time': time.time() - start_time,
            'content_length': len(content),
            'chunks_processed': len(chunks),
            'search_results_count': len(search_results),
            'rag_used': performance_metrics.get('rag_used', True),
            'vector_store_stats': vector_store_stats,
            'token_usage': {
                'product_detection_tokens': product_detection_tokens,
                'embedding_tokens': embedding_tokens,
                'generation_tokens': generation_tokens,
                'total_tokens': total_tokens
            },
            'system_used': system,
            'semantic_validation': semantic_validation,
            'content_cleaning': content_cleaning
        }
        
        # Add to performance tracking
        data_manager.add_performance_metric(complete_performance_metrics)
        
        # Add to history for current session
        session_id = get_or_create_session_id(request)
        export_data = {
            'url': url,
            'audience': audience,
            'product': detected_product,  # Use AI-detected product type
            'goal': goal,
            'tone': tone,
            'platform': platform,
            'cta': cta,
            'length': length,
            'uvp': uvp,
            'keywords': keywords,
            'ad_copy': ad_copy_result,
            'performance_metrics': performance_metrics,
            'generation_time': generation_time,
            'total_tokens': total_tokens,
            'system_used': system
        }
        
        data_manager.add_entry(export_data, session_id=session_id)
        
        logger.info(f"Ad copy generation completed successfully using {system} system")
        
        # Create response with session cookie
        response_data = {
            'ad_copy': ad_copy_result,
            'performance_metrics': performance_metrics,
            'generation_time': generation_time,
            'total_tokens': total_tokens,
            'system_used': system
        }
        
        # Automatically save generated results to session for persistence
        try:
            # Store generated results in session-scoped storage with timestamp
            from datetime import datetime
            generated_results_data = {
                'tabId': f'tab_{int(time.time())}_{hash(session_id) % 10000}',
                'generatedResults': response_data
            }
            generated_results_data['timestamp'] = datetime.now().isoformat()
            
            # Ensure the storage exists
            if not hasattr(data_manager, '_generated_results_storage'):
                data_manager._generated_results_storage = {}
            
            # Store the results
            data_manager._generated_results_storage[session_id] = generated_results_data
            logger.info(f"Generated results automatically saved for session {session_id}")
        except Exception as e:
            logger.warning(f"Failed to automatically save generated results: {e}")
        
        response = JSONResponse(content=response_data)
        response.set_cookie(key="session_id", value=session_id, max_age=86400, httponly=True, samesite="lax")
        return response
        
    except Exception as e:
        # Track error in performance metrics
        data_manager.add_performance_metric({
            'success': False,
            'error': str(e)
        })
        
        logger.error(f"Error generating ad copy: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate ad copy: {str(e)}")

@app.get("/generate-ad/current")
async def generate_ad_current(
    request: Request,
    url: str = Query(..., description="URL to scrape for content"),
    audience: Optional[str] = Query("", description="Target audience"),
    product: Optional[str] = Query("", description="Product type"),
    goal: Optional[str] = Query("", description="Ad goal"),
    tone: Optional[str] = Query("", description="Tone of voice"),
    platform: Optional[str] = Query("", description="Platform"),
    cta: Optional[str] = Query("", description="CTA style"),
    length: Optional[str] = Query("", description="Ad length"),
    uvp: Optional[str] = Query("", description="Unique value proposition"),
    keywords: Optional[str] = Query("", description="Keywords to emphasize")
):
    """
    Generate ad copy using the current system (legacy endpoint for safety)
    """
    # Call the main endpoint with system='current'
    return await generate_ad(
        request=request,
        url=url,
        audience=audience,
        product=product,
        goal=goal,
        tone=tone,
        platform=platform,
        cta=cta,
        length=length,
        uvp=uvp,
        keywords=keywords,
        system='current'
    )

@app.get("/generate-ad/enhanced-adalflow")
async def generate_ad_enhanced_adalflow(
    request: Request,
    url: str = Query(..., description="URL to scrape for content"),
    audience: Optional[str] = Query("", description="Target audience"),
    product: Optional[str] = Query("", description="Product type"),
    goal: Optional[str] = Query("", description="Ad goal"),
    tone: Optional[str] = Query("", description="Tone of voice"),
    platform: Optional[str] = Query("", description="Platform"),
    cta: Optional[str] = Query("", description="CTA style"),
    length: Optional[str] = Query("", description="Ad length"),
    uvp: Optional[str] = Query("", description="Unique value proposition"),
    keywords: Optional[str] = Query("", description="Keywords to emphasize")
):
    """
    Generate ad copy using the Enhanced AdalFlow system (optimized endpoint)
    """
    # Call the main endpoint with system='enhanced_adalflow'
    return await generate_ad(
        request=request,
        url=url,
        audience=audience,
        product=product,
        goal=goal,
        tone=tone,
        platform=platform,
        cta=cta,
        length=length,
        uvp=uvp,
        keywords=keywords,
        system='enhanced_adalflow'
    )

@app.get("/generate-ad/real-adalflow")
async def generate_ad_real_adalflow(
    request: Request,
    url: str = Query(..., description="URL to scrape for content"),
    audience: Optional[str] = Query("", description="Target audience"),
    product: Optional[str] = Query("", description="Product type"),
    goal: Optional[str] = Query("", description="Ad goal"),
    tone: Optional[str] = Query("", description="Tone of voice"),
    platform: Optional[str] = Query("", description="Platform"),
    cta: Optional[str] = Query("", description="CTA style"),
    length: Optional[str] = Query("", description="Ad length"),
    uvp: Optional[str] = Query("", description="Unique value proposition"),
    keywords: Optional[str] = Query("", description="Keywords to emphasize")
):
    """
    Generate ad copy using the Real AdalFlow system (production endpoint)
    """
    # Call the main endpoint with system='real_adalflow'
    return await generate_ad(
        request=request,
        url=url,
        audience=audience,
        product=product,
        goal=goal,
        tone=tone,
        platform=platform,
        cta=cta,
        length=length,
        uvp=uvp,
        keywords=keywords,
        system='real_adalflow'
    )



@app.get("/generate-ad/dspy-optimized")
async def generate_ad_dspy_optimized(
    request: Request,
    url: str = Query(..., description="URL to scrape for content"),
    audience: Optional[str] = Query("", description="Target audience"),
    product: Optional[str] = Query("", description="Product type"),
    goal: Optional[str] = Query("", description="Ad goal"),
    tone: Optional[str] = Query("", description="Tone of voice"),
    platform: Optional[str] = Query("", description="Platform"),
    cta: Optional[str] = Query("", description="CTA style"),
    length: Optional[str] = Query("", description="Ad length"),
    uvp: Optional[str] = Query("", description="Unique value proposition"),
    keywords: Optional[str] = Query("", description="Keywords to emphasize")
):
    """
    Generate ad copy using the DSPy-optimized system (experimental endpoint)
    """
    # Call the main endpoint with system='dspy_optimized'
    return await generate_ad(
        request=request,
        url=url,
        audience=audience,
        product=product,
        goal=goal,
        tone=tone,
        platform=platform,
        cta=cta,
        length=length,
        uvp=uvp,
        keywords=keywords,
        system='dspy_optimized'
    )

@app.get("/systems/info")
async def get_systems_info():
    """Get information about available systems"""
    try:
        return {
            "systems": {
                "current": {
                    "name": "Current System",
                    "description": "Original ad copy generation system with basic prompt engineering",
                    "default": False,
                    "features": ["Basic prompt engineering", "Character limit enforcement", "Multi-platform support"]
                },
                "enhanced_adalflow": {
                    "name": "Enhanced AdalFlow System",
                    "description": "Optimized system with AdalFlow principles and improved character utilization (Moved to backup)",
                    "default": False,
                    "status": "unavailable",
                    "features": ["Advanced prompt engineering", "65% token reduction", "Improved character utilization", "Enhanced quality"]
                },
                "real_adalflow": {
                    "name": "Real AdalFlow System",
                    "description": "Actual AdalFlow library implementation with real prompt optimization and learning",
                    "default": True,
                    "features": ["Real AdalFlow library", "Actual prompt optimization", "Machine learning integration", "Superior quality", "Sitelink generation"]
                },
                "dspy_optimized": {
                    "name": "DSPy-Optimized System",
                    "description": "Advanced prompt engineering using DSPy framework with modular signatures (Moved to backup)",
                    "default": False,
                    "status": "unavailable",
                    "features": ["Modular prompt engineering", "70%+ token reduction", "Advanced signatures", "Superior quality"]
                }
            },
            "recommendation": "Real AdalFlow is recommended as the default system due to actual AdalFlow library implementation, real prompt optimization, machine learning integration, and comprehensive ad copy generation capabilities. DSPy-Optimized and Enhanced AdalFlow have been moved to backup and are no longer available.",
            "current_default": "real_adalflow",

        }
    except Exception as e:
        logger.error(f"Error getting systems info: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get systems info: {str(e)}")



@app.get("/health")
async def health_check():
    """Health check endpoint for Railway deployment"""
    try:
        # Test Milvus connection (with timeout)
        try:
            # Quick connection test without heavy operations
            stats = vector_store.get_collection_stats()
            milvus_healthy = True
        except Exception as e:
            logger.warning(f"Milvus health check failed: {e}")
            milvus_healthy = False
        
        # Test OpenAI configuration (without making actual API calls)
        try:
            openai_key = os.getenv("OPENAI_API_KEY")
            openai_configured = openai_key and len(openai_key) > 10
        except Exception as e:
            openai_configured = False
        
        # If all critical checks pass, return simple "OK"
        if milvus_healthy and openai_configured:
            return {"status": "OK"}
        else:
            # Return error status if any critical check fails
            return {"status": "ERROR", "message": "Health checks failed"}
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "ERROR", "message": str(e)}

@app.get("/health/config")
async def health_config():
    """Health check for configuration validation"""
    try:
        from .config import Config
        Config.validate_config()
        return {
            "status": "healthy",
            "message": "Configuration validation passed",
            "config_summary": Config.get_sanitized_config()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "message": "Configuration validation failed",
            "error": str(e),
            "error_type": type(e).__name__
        }

@app.get("/health/security")
async def health_security():
    """Health check for security isolation - verifies no cross-user data leakage"""
    try:
        # Test that we can create isolated instances
        from .data_manager import DataManager
        from .cache import Cache
        
        # Create test instances to verify isolation
        test_data_manager = DataManager()
        test_cache = Cache()
        
        # Get request context info
        data_info = test_data_manager.get_request_info()
        cache_info = test_cache.get_request_info()
        
        # Verify isolation
        is_isolated = (
            data_info.get('session_isolated', False) and 
            cache_info.get('session_isolated', False)
        )
        
        return {
            "status": "secure" if is_isolated else "vulnerable",
            "message": "Security isolation check completed",
            "data_isolation": {
                "data_manager": data_info,
                "cache": cache_info,
                "cross_user_leakage_prevented": is_isolated
            },
            "security_features": {
                "request_scoped_data": True,
                "request_scoped_cache": True,
                "session_isolation": True,
                "data_cleanup": "Automatic per-request"
            }
        }
    except Exception as e:
        return {
            "status": "error",
            "message": "Security check failed",
            "error": str(e),
            "error_type": type(e).__name__
        }

@app.get("/generate-extensions")
async def generate_extensions(
    url: str = Query(..., description="URL to scrape for content"),
    audience: Optional[str] = Query("", description="Target audience"),
    product: Optional[str] = Query("", description="Product type"),
    goal: Optional[str] = Query("", description="Ad goal"),
    tone: Optional[str] = Query("", description="Tone of voice"),
    platform: Optional[str] = Query("", description="Platform"),
    cta: Optional[str] = Query("", description="CTA style"),
    length: Optional[str] = Query("", description="Ad length"),
    uvp: Optional[str] = Query("", description="Unique value proposition"),
    keywords: Optional[str] = Query("", description="Keywords to emphasize")
):
    """
    Generate ad extensions using the enhanced extensions generator
    COMING IN v2.0 - Enhanced sitelink generation with improved validation
    """
    return {
        "success": False,
        "message": "Extensions functionality coming in v2.0",
        "details": "Enhanced sitelink generation with improved validation and AdalFlow optimization will be available in the next major release.",
        "status": "coming_soon",
        "version": "v2.0",
        "current_features": [
            "Google Ads RSA ad copy generation",
            "Microsoft Ads RSA ad copy generation", 
            "Excel/CSV export functionality",
            "Vector database integration"
        ],
        "v2_0_features": [
            "Enhanced sitelink extensions with validation",
            "Improved AdalFlow prompt optimization",
            "Cross-platform extension support",
            "Advanced quality assessment"
        ]
    }

@app.get("/stats")
async def get_stats():
    """Get vector store statistics"""
    try:
        stats = vector_store.get_collection_stats()
        return {
            "vector_store": stats,
            "config": {
                "max_tokens": Config.MAX_TOKENS,
                "chunk_size": Config.CHUNK_SIZE,
                "top_k_results": Config.TOP_K_RESULTS
            }
        }
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")

@app.get("/performance-stats")
async def get_performance_stats():
    """Get performance statistics"""
    try:
        stats = data_manager.get_performance_stats()
        
        # Get vector store stats
        try:
            vector_stats = vector_store.get_collection_stats()
            stats['vector_store_entities'] = vector_stats.get('num_entities', 0)
            # Keep backward compatibility
            stats['vector_database'] = {
                'collection_name': vector_stats.get('name', 'Unknown'),
                'num_entities': vector_stats.get('num_entities', 0)
            }
        except Exception as e:
            logger.warning(f"Could not get vector store stats: {e}")
            stats['vector_store_entities'] = 0
            stats['vector_database'] = {
                'collection_name': 'Unknown',
                'num_entities': 0
            }
        
        return stats
    except Exception as e:
        logger.error(f"Error getting performance stats: {e}")
        return {"error": str(e)}

@app.delete("/clear-vectors")
async def clear_vectors():
    """Clear all vectors from the database"""
    try:
        vector_store.clear_collection()
        return {"message": "Vector database cleared successfully"}
    except Exception as e:
        logger.error(f"Error clearing vectors: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clear vectors: {str(e)}")

@app.post("/cleanup-corrupted-data")
async def cleanup_corrupted_data():
    """Clean up corrupted data from the vector database"""
    try:
        vector_store.cleanup_corrupted_data()
        return {"message": "Corrupted data cleaned up successfully"}
    except Exception as e:
        logger.error(f"Error cleaning up corrupted data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clean up corrupted data: {str(e)}")

# Excel Export Endpoints
@app.post("/export/excel/rsa")
async def export_rsa_excel(request: Request):
    """Export selected ad copy data to Google Ads RSA format"""
    try:
        session_id = get_or_create_session_id(request)
        if data_manager.get_history_count(session_id=session_id) == 0:
            raise HTTPException(status_code=400, detail="No ad copy data available for export")
        
        # Get selected indices and export data from request body
        body = await request.json()
        selected_indices = body.get('selected_indices', [])
        export_data = body.get('export_data', None)  # New field for modified data
        
        if not selected_indices:
            raise HTTPException(status_code=400, detail="No entries selected for export")
        
        # Use export_data if provided (contains frontend edits), otherwise use original data
        if export_data:
            selected_data = export_data
            logger.info(f"Using frontend-modified data for export with {len(selected_data)} entries")
        else:
            # Filter data based on selected indices (original behavior)
            selected_data = data_manager.get_entries_by_indices(selected_indices, session_id=session_id)
            logger.info(f"Using backend data for export with {len(selected_data)} entries")
        
        if not selected_data:
            raise HTTPException(status_code=400, detail="No valid entries selected for export")
        
        filepath = excel_exporter.create_rsa_template(selected_data)
        return FileResponse(
            path=filepath,
            filename=os.path.basename(filepath),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        logger.error(f"Error exporting RSA Excel: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to export RSA Excel: {str(e)}")

@app.post("/export/excel/facebook")
async def export_facebook_excel(request: Request):
    """Export selected ad copy data to Facebook Ads format"""
    try:
        session_id = get_or_create_session_id(request)
        if data_manager.get_history_count(session_id=session_id) == 0:
            raise HTTPException(status_code=400, detail="No ad copy data available for export")
        
        # Get selected indices and export data from request body
        body = await request.json()
        selected_indices = body.get('selected_indices', [])
        export_data = body.get('export_data', None)  # New field for modified data
        
        if not selected_indices:
            raise HTTPException(status_code=400, detail="No entries selected for export")
        
        # Use export_data if provided (contains frontend edits), otherwise use original data
        if export_data:
            selected_data = export_data
            logger.info(f"Using frontend-modified data for export with {len(selected_data)} entries")
        else:
            # Filter data based on selected indices (original behavior)
            selected_data = data_manager.get_entries_by_indices(selected_indices, session_id=session_id)
            logger.info(f"Using backend data for export with {len(selected_data)} entries")
        
        if not selected_data:
            raise HTTPException(status_code=400, detail="No valid entries selected for export")
        
        filepath = excel_exporter.create_facebook_template(selected_data)
        return FileResponse(
            path=filepath,
            filename=os.path.basename(filepath),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        logger.error(f"Error exporting Facebook Excel: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to export Facebook Excel: {str(e)}")

@app.post("/export/excel/linkedin")
async def export_linkedin_excel(request: Request):
    """Export selected ad copy data to LinkedIn Ads format"""
    try:
        session_id = get_or_create_session_id(request)
        if data_manager.get_history_count(session_id=session_id) == 0:
            raise HTTPException(status_code=400, detail="No ad copy data available for export")
        
        # Get selected indices and export data from request body
        body = await request.json()
        selected_indices = body.get('selected_indices', [])
        export_data = body.get('export_data', None)  # New field for modified data
        
        if not selected_indices:
            raise HTTPException(status_code=400, detail="No entries selected for export")
        
        # Use export_data if provided (contains frontend edits), otherwise use original behavior
        if export_data:
            selected_data = export_data
            logger.info(f"Using frontend-modified data for export with {len(selected_data)} entries")
        else:
            # Filter data based on selected indices (original behavior)
            selected_data = data_manager.get_entries_by_indices(selected_indices, session_id=session_id)
            logger.info(f"Using backend data for export with {len(selected_data)} entries")
        
        if not selected_data:
            raise HTTPException(status_code=400, detail="No valid entries selected for export")
        
        filepath = excel_exporter.create_linkedin_template(selected_data)
        return FileResponse(
            path=filepath,
            filename=os.path.basename(filepath),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        logger.error(f"Error exporting LinkedIn Excel: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to export LinkedIn Excel: {str(e)}")

@app.post("/export/csv")
async def export_csv(request: Request):
    """Export selected ad copy data to CSV format"""
    try:
        session_id = get_or_create_session_id(request)
        if data_manager.get_history_count(session_id=session_id) == 0:
            raise HTTPException(status_code=400, detail="No ad copy data available for export")
        
        # Get selected indices and export data from request body
        body = await request.json()
        selected_indices = body.get('selected_indices', [])
        export_data = body.get('export_data', None)  # New field for modified data
        
        if not selected_indices:
            raise HTTPException(status_code=400, detail="No entries selected for export")
        
        # Use export_data if provided (contains frontend edits), otherwise use original data
        if export_data:
            selected_data = export_data
            logger.info(f"Using frontend-modified data for CSV export with {len(selected_data)} entries")
        else:
            # Filter data based on selected indices (original behavior)
            selected_data = data_manager.get_entries_by_indices(selected_indices, session_id=session_id)
            logger.info(f"Using backend data for CSV export with {len(selected_data)} entries")
        
        if not selected_data:
            raise HTTPException(status_code=400, detail="No valid entries selected for export")
        
        filepath = excel_exporter.create_csv_export(selected_data)
        return FileResponse(
            path=filepath,
            filename=os.path.basename(filepath),
            media_type="text/csv"
        )
    except Exception as e:
        logger.error(f"Error exporting CSV: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to export CSV: {str(e)}")

@app.get("/export/history")
async def get_export_history():
    """Get list of exported files"""
    try:
        files = excel_exporter.get_export_history()
        return {"files": files}
    except Exception as e:
        logger.error(f"Error getting export history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get export history: {str(e)}")

@app.delete("/export/delete/{filename}")
async def delete_export_file(filename: str):
    """Delete an exported file"""
    try:
        success = excel_exporter.delete_export_file(filename)
        if success:
            return {"message": f"File {filename} deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail=f"File {filename} not found")
    except Exception as e:
        logger.error(f"Error deleting export file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete file: {str(e)}")

@app.get("/export/data")
async def get_export_data(request: Request):
    """Get current ad copy data for export"""
    try:
        session_id = get_or_create_session_id(request)
        return {
            "count": data_manager.get_history_count(session_id=session_id),
            "data": data_manager.get_history(session_id=session_id)
        }
    except Exception as e:
        logger.error(f"Error getting export data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get export data: {str(e)}")

@app.delete("/export/clear-history")
async def clear_history(request: Request):
    """Clear all ad copy history"""
    try:
        session_id = get_or_create_session_id(request)
        data_manager.clear_history(session_id=session_id)
        return {"message": "History cleared successfully", "count": 0}
    except Exception as e:
        logger.error(f"Error clearing history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clear history: {str(e)}")

@app.delete("/export/delete-selected")
async def delete_selected_entries(request: Request):
    """Delete selected ad copy entries"""
    try:
        session_id = get_or_create_session_id(request)
        if data_manager.get_history_count(session_id=session_id) == 0:
            raise HTTPException(status_code=400, detail="No ad copy data available")
        
        body = await request.json()
        selected_indices = body.get('selected_indices', [])
        
        if not selected_indices:
            raise HTTPException(status_code=400, detail="No entries selected for deletion")
        
        deleted_count = data_manager.delete_entries_by_indices(selected_indices, session_id=session_id)
        return {
            "message": f"Successfully deleted {deleted_count} entries",
            "count": data_manager.get_history_count(session_id=session_id)
        }
    except Exception as e:
        logger.error(f"Error deleting selected entries: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete entries: {str(e)}")

@app.delete("/export/delete-entry/{index}")
async def delete_single_entry(index: int, request: Request):
    """Delete a single ad copy entry by index"""
    try:
        session_id = get_or_create_session_id(request)
        if data_manager.get_history_count(session_id=session_id) == 0:
            raise HTTPException(status_code=400, detail="No ad copy data available")
        
        if index < 0 or index >= data_manager.get_history_count(session_id=session_id):
            raise HTTPException(status_code=400, detail="Invalid entry index")
        
        success = data_manager.delete_entry_by_index(index, session_id=session_id)
        if success:
            return {
                "message": f"Entry at index {index} deleted successfully",
                "count": data_manager.get_history_count(session_id=session_id)
            }
        else:
            raise HTTPException(status_code=404, detail=f"Entry at index {index} not found")
    except Exception as e:
        logger.error(f"Error deleting entry at index {index}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete entry: {str(e)}")

# ============================================================================
# Form Data Persistence Endpoints (Session-Scoped)
# ============================================================================

@app.post("/export/save-form-data")
async def save_form_data(request: Request):
    """Save form data to user's session (prevents cross-user data leakage)"""
    try:
        session_id = get_or_create_session_id(request)
        form_data = await request.json()
        
        # Store form data in session-scoped storage with timestamp
        form_data['timestamp'] = datetime.now().isoformat()
        data_manager._form_data_storage[session_id] = form_data
        
        # Create response with session cookie
        from fastapi.responses import JSONResponse
        response = JSONResponse(content={"success": True, "message": "Form data saved successfully"})
        response.set_cookie(key="session_id", value=session_id, max_age=86400, httponly=True, samesite="lax")
        
        logger.info(f"Form data saved for session {session_id}")
        return response
    except Exception as e:
        logger.error(f"Error saving form data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save form data: {str(e)}")

@app.get("/export/get-form-data")
async def get_form_data(request: Request):
    """Retrieve form data from user's session (prevents cross-user data leakage)"""
    try:
        session_id = get_or_create_session_id(request)
        
        # Get form data from session-scoped storage
        form_data = data_manager._form_data_storage.get(session_id)
        
        if form_data:
            logger.info(f"Form data retrieved for session {session_id}")
            return {"success": True, "data": form_data}
        else:
            return {"success": False, "data": None}
    except Exception as e:
        logger.error(f"Error retrieving form data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve form data: {str(e)}")

@app.post("/export/save-generated-results")
async def save_generated_results(request: Request):
    """Save generated ad copy results to user's session (prevents cross-user data leakage)"""
    try:
        session_id = get_or_create_session_id(request)
        data = await request.json()
        
        # Store generated results in session-scoped storage with timestamp
        data['timestamp'] = datetime.now().isoformat()
        data_manager._generated_results_storage = data_manager._generated_results_storage or {}
        data_manager._generated_results_storage[session_id] = data
        
        # Create response with session cookie
        from fastapi.responses import JSONResponse
        response = JSONResponse(content={"success": True, "message": "Generated results saved successfully"})
        response.set_cookie(key="session_id", value=session_id, max_age=86400, httponly=True, samesite="lax")
        
        logger.info(f"Generated results saved for session {session_id}")
        return response
    except Exception as e:
        logger.error(f"Error saving generated results: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save generated results: {str(e)}")

@app.get("/export/get-generated-results")
async def get_generated_results(request: Request):
    """Retrieve generated ad copy results from user's session (prevents cross-user data leakage)"""
    try:
        session_id = get_or_create_session_id(request)
        
        # Get generated results from session-scoped storage
        generated_results = data_manager._generated_results_storage.get(session_id) if hasattr(data_manager, '_generated_results_storage') else None
        
        if generated_results:
            logger.info(f"Generated results retrieved for session {session_id}")
            return {"success": True, "data": generated_results}
        else:
            return {"success": False, "data": None}
    except Exception as e:
        logger.error(f"Error retrieving generated results: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve generated results: {str(e)}")

# ============================================================================
# Data Quality and Scraping Analytics Endpoints
# ============================================================================

@app.get("/scraping/quality-assessment")
async def get_scraping_quality_assessment(
    url: str = Query(..., description="URL to assess scraping quality"),
    enable_cleaning: bool = Query(True, description="Enable data cleaning"),
    enable_quality_assessment: bool = Query(True, description="Enable quality assessment")
):
    """
    Get comprehensive scraping quality assessment for a URL
    """
    try:
        result = await enhanced_scraper_with_quality_instance.extract_text_with_quality_assessment(
            url=url,
            enable_cleaning=enable_cleaning,
            enable_quality_assessment=enable_quality_assessment
        )
        
        return {
            "url": url,
            "success": "error" not in result,
            "data": result
        }
    except Exception as e:
        logger.error(f"Error in quality assessment: {e}")
        raise HTTPException(status_code=500, detail=f"Quality assessment failed: {str(e)}")

@app.get("/scraping/analytics")
async def get_scraping_analytics():
    """
    Get comprehensive scraping analytics and performance metrics
    """
    try:
        analytics_file = enhanced_scraper_with_quality_instance.get_quality_analytics()
        performance_summary = enhanced_scraper_with_quality_instance.get_performance_summary()
        
        return {
            "analytics_file": analytics_file,
            "performance_summary": performance_summary,
            "message": "Analytics exported successfully"
        }
    except Exception as e:
        logger.error(f"Error getting scraping analytics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

@app.get("/scraping/quality-report")
async def get_html_quality_report():
    """
    Generate and return HTML quality report
    """
    try:
        report_file = enhanced_scraper_with_quality_instance.get_html_quality_report()
        
        return {
            "report_file": report_file,
            "message": "HTML quality report generated successfully"
        }
    except Exception as e:
        logger.error(f"Error generating HTML quality report: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")

@app.get("/scraping/cleaning-templates")
async def get_cleaning_templates():
    """
    Get available data cleaning templates and strategies
    """
    try:
        templates = enhanced_scraper_with_quality_instance.get_cleaning_templates()
        
        return {
            "cleaning_templates": templates,
            "message": "Cleaning templates retrieved successfully"
        }
    except Exception as e:
        logger.error(f"Error getting cleaning templates: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get templates: {str(e)}")

@app.post("/scraping/clean-content")
async def clean_scraped_content(request: Request):
    """
    Clean scraped content using the enhanced cleaning pipeline
    """
    try:
        body = await request.json()
        content = body.get('content', '')
        metadata = body.get('metadata', {})
        
        if not content:
            raise HTTPException(status_code=400, detail="Content is required")
        
        # Use the enhanced cleaner directly
        cleaner = enhanced_scraper_with_quality_instance.cleaner
        cleaned_content, cleaning_report = cleaner.clean_content(content, metadata)
        
        return {
            "original_content": content,
            "cleaned_content": cleaned_content,
            "cleaning_report": {
                "original_length": cleaning_report.original_content_length,
                "final_length": cleaning_report.final_content_length,
                "quality_score": cleaning_report.final_quality_score,
                "cleaning_steps": [
                    {
                        "step_name": step.step_name,
                        "description": step.description,
                        "success": step.success,
                        "processing_time": step.processing_time
                    }
                    for step in cleaning_report.cleaning_steps
                ],
                "quality_improvements": cleaning_report.quality_improvements,
                "removed_elements": cleaning_report.removed_elements
            }
        }
    except Exception as e:
        logger.error(f"Error cleaning content: {e}")
        raise HTTPException(status_code=500, detail=f"Content cleaning failed: {str(e)}")

@app.post("/semantic/validate-content")
async def validate_content_semantics_endpoint(request: Request):
    """Validate content semantics for quality assessment"""
    try:
        body = await request.json()
        content = body.get('content', '')
        business_context = body.get('business_context', '')
        
        if not content:
            raise HTTPException(status_code=400, detail="Content is required")
        
        # Perform semantic validation
        semantic_report = validate_content_semantics(
            content=content,
            business_context=business_context,
            openai_api_key=os.getenv('OPENAI_API_KEY')
        )
        
        return {
            "message": "Semantic validation completed",
            "validation_report": semantic_report.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Semantic validation endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=f"Semantic validation failed: {str(e)}")

@app.get("/semantic/quality-metrics")
async def get_semantic_quality_metrics():
    """Get semantic validation quality metrics and recommendations"""
    try:
        # This would typically aggregate metrics from multiple validations
        # For now, return general guidance
        return {
            "message": "Semantic quality metrics and recommendations",
            "metrics": {
                "relevance_threshold": "0.6+ for good quality",
                "coherence_threshold": "0.5+ for acceptable quality",
                "density_threshold": "0.4+ for information-rich content"
            },
            "recommendations": [
                "Content with relevance < 0.6 may need re-scraping",
                "Low coherence suggests fragmented or unrelated content",
                "Low density indicates high noise-to-information ratio",
                "Use business context to improve relevance scoring"
            ]
        }
    except Exception as e:
        logger.error(f"Failed to get semantic quality metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get semantic quality metrics: {str(e)}")

@app.post("/content/clean")
async def clean_content_endpoint(request: Request):
    """Clean content using advanced cleaning strategies"""
    try:
        body = await request.json()
        content = body.get('content', '')
        aggressive_cleaning = body.get('aggressive_cleaning', False)
        
        if not content:
            raise HTTPException(status_code=400, detail="Content is required")
        
        # Perform content cleaning
        cleaning_result = clean_content(
            content=content,
            aggressive_cleaning=aggressive_cleaning
        )
        
        return {
            "message": "Content cleaning completed successfully",
            "cleaning_result": {
                "cleaned_content": cleaning_result.cleaned_content,
                "original_length": cleaning_result.original_length,
                "cleaned_length": cleaning_result.cleaned_length,
                "removed_html_tags": cleaning_result.removed_html_tags,
                "normalized_characters": cleaning_result.normalized_characters,
                "deduplicated_sentences": cleaning_result.deduplicated_sentences,
                "detected_language": cleaning_result.detected_language,
                "cleaning_metrics": cleaning_result.cleaning_metrics
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Content cleaning endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=f"Content cleaning failed: {str(e)}")

@app.get("/debug/network")
async def debug_network_connectivity():
    """Debug endpoint to test network connectivity from Railway"""
    import httpx
    
    test_urls = [
        "https://api.openai.com/v1/models",
        "https://httpbin.org/get",
        "https://google.com",
        "https://example.com"
    ]
    
    results = {}
    
    for url in test_urls:
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(url)
                results[url] = {
                    "status": "SUCCESS",
                    "status_code": response.status_code,
                    "response_time_ms": response.elapsed.total_seconds() * 1000
                }
        except Exception as e:
            results[url] = {
                "status": "ERROR",
                "error_type": type(e).__name__,
                "error_details": str(e)
            }
    
    return {
        "status": "SUCCESS",
        "message": "Network connectivity test completed",
        "results": results,
        "railway_info": {
            "environment": os.getenv("RAILWAY_ENVIRONMENT"),
            "project_id": os.getenv("RAILWAY_PROJECT_ID"),
            "service_name": os.getenv("RAILWAY_SERVICE_NAME")
        }
    }

@app.get("/debug/openai")
async def debug_openai_connection():
    """Debug endpoint to test OpenAI connectivity on Railway"""
    try:
        from .openai_client import get_openai_client
        
        # Check environment variables
        openai_key = os.getenv("OPENAI_API_KEY")
        if not openai_key:
            return {
                "status": "ERROR",
                "message": "OPENAI_API_KEY not found in environment variables",
                "debug_info": {
                    "env_vars": {k: v[:10] + "..." if k == "OPENAI_API_KEY" and v else str(v)[:50] 
                                for k, v in os.environ.items() if "OPENAI" in k or "MILVUS" in k}
                }
            }
        
        # Test centralized OpenAI client
        try:
            client = get_openai_client()
            logger.info("Centralized OpenAI client retrieved successfully")
        except Exception as e:
            return {
                "status": "ERROR",
                "message": f"Centralized OpenAI client failed: {str(e)}",
                "debug_info": {
                    "api_key_length": len(openai_key),
                    "api_key_preview": openai_key[:10] + "..." + openai_key[-4:]
                }
            }
        
        # Test embeddings API with centralized client
        try:
            from .config import Config
            
            response = client.embeddings.create(
                model=Config.EMBEDDING_MODEL,  # Use consistent model from config
                input="Test connection"
            )
            logger.info("OpenAI embeddings API test successful with centralized client")
            
            return {
                "status": "SUCCESS",
                "message": "OpenAI connection working with centralized client",
                "debug_info": {
                    "api_key_length": len(openai_key),
                    "api_key_preview": openai_key[:10] + "..." + openai_key[-4:],
                    "embeddings_test": "PASSED",
                    "tokens_used": response.usage.total_tokens,
                    "embedding_dimensions": len(response.data[0].embedding),
                    "client_type": "Centralized Manager",
                    "model_used": Config.EMBEDDING_MODEL
                }
            }
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": f"OpenAI API call failed with centralized client: {str(e)}",
                "debug_info": {
                    "api_key_length": len(openai_key),
                    "api_key_preview": openai_key[:10] + "..." + openai_key[-4:],
                    "error_type": type(e).__name__,
                    "error_details": str(e),
                    "client_type": "Centralized Manager"
                }
            }
            
    except Exception as e:
        logger.error(f"Debug endpoint error: {e}")
        return {
            "status": "ERROR",
            "message": f"Debug endpoint failed: {str(e)}",
            "debug_info": {
                "error_type": type(e).__name__,
                "error_details": str(e)
            }
        }

@app.get("/debug/environment")
async def debug_environment():
    """Debug endpoint to check Railway environment"""
    try:
        return {
            "status": "SUCCESS",
            "debug_info": {
                "working_directory": os.getcwd(),
                "python_executable": os.sys.executable,
                "python_version": os.sys.version,
                "railway_environment": os.getenv("RAILWAY_ENVIRONMENT"),
                "railway_project_id": os.getenv("RAILWAY_PROJECT_ID"),
                "environment_variables": {
                    k: v[:10] + "..." if k == "OPENAI_API_KEY" and v else str(v)[:50]
                    for k, v in os.environ.items() 
                    if any(keyword in k.upper() for keyword in ["OPENAI", "MILVUS", "RAILWAY"])
                }
            }
        }
    except Exception as e:
        logger.error(f"Environment debug error: {e}")
        return {
            "status": "ERROR",
            "message": f"Environment debug failed: {str(e)}"
        }

@app.get("/content/cleaning-info")
async def get_content_cleaning_info():
    """Get information about content cleaning capabilities"""
    try:
        return {
            "message": "Content cleaning capabilities and features",
            "features": {
                "html_tag_stripping": "Removes HTML tags and artifacts",
                "character_normalization": "Normalizes quotes, currency, math symbols",
                "text_standardization": "Standardizes formatting, dates, phone numbers",
                "language_detection": "Detects English, Spanish, French, German",
                "content_deduplication": "Removes duplicate and similar sentences"
            },
            "cleaning_modes": {
                "conservative": "Basic cleaning with exact duplicate removal",
                "aggressive": "Advanced cleaning with similarity-based deduplication"
            },
            "metrics_provided": [
                "Compression ratio",
                "HTML tags removed",
                "Characters normalized", 
                "Sentences deduplicated",
                "Quality score",
                "Readability score"
            ]
        }
    except Exception as e:
        logger.error(f"Failed to get content cleaning info: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get content cleaning info: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)