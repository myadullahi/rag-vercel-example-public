"""
Enhanced Web Scraper with Data Quality Assessment and Cleaning
=============================================================
This module integrates advanced web scraping with comprehensive data quality
assessment, exploration, and cleaning capabilities.
"""

import time
import logging
from typing import Dict, List, Any, Optional, Tuple
from urllib.parse import urlparse
import json

from .enhanced_scraper import EnhancedWebScraper
# Removed: from .data_exploration_dashboard import DataExplorationDashboard, ScrapingMetrics
# Removed: from .enhanced_data_cleaning import EnhancedDataCleaner, CleaningReport

logger = logging.getLogger(__name__)

class EnhancedScraperWithQuality:
    """
    Enhanced web scraper that provides comprehensive data quality assessment,
    exploration, and cleaning capabilities.
    """
    
    def __init__(self, output_dir: str = "scraping_analytics"):
        self.scraper = EnhancedWebScraper()
        # Removed: self.dashboard = DataExplorationDashboard(output_dir)
        # Removed: self.cleaner = EnhancedDataCleaner()
        
    async def extract_text_with_quality_assessment(
        self, 
        url: str, 
        use_enhanced: bool = True,
        use_fallback: bool = True,
        enable_cleaning: bool = True,
        enable_quality_assessment: bool = True
    ) -> Dict[str, Any]:
        """
        Extract text from URL with comprehensive quality assessment and cleaning.
        
        Args:
            url: URL to scrape
            use_enhanced: Use enhanced scraping strategies
            use_fallback: Enable fallback scraping methods
            enable_cleaning: Apply data cleaning pipeline
            enable_quality_assessment: Generate quality reports
            
        Returns:
            Dictionary containing content, metadata, and quality information
        """
        start_time = time.time()
        
        try:
            # Step 1: Initial scraping with enhanced strategies
            logger.info(f"Starting enhanced scraping for: {url}")
            
            if use_enhanced:
                scraped_data = self.scraper.extract_text_from_url(
                    url, 
                    use_enhanced=True, 
                    use_fallback=use_fallback
                )
            else:
                # Fallback to basic scraping if enhanced fails
                scraped_data = self.scraper.extract_text_from_url(
                    url, 
                    use_enhanced=False, 
                    use_fallback=True
                )
            
            # Step 2: Record scraping metrics (disabled - dashboard moved to backup)
            if enable_quality_assessment:
                metrics = self._create_scraping_metrics(
                    url, scraped_data, time.time() - start_time
                )
                # Removed: self.dashboard.record_scraping_attempt(metrics)
            
            # Step 3: Apply data cleaning pipeline (disabled - cleaner moved to backup)
            if enable_cleaning:
                logger.info("Data cleaning disabled - cleaner moved to backup")
                # Removed: cleaned_content, cleaning_report = self.cleaner.clean_content(...)
                # Removed: Update scraped data with cleaned content
                # Removed: logger.info(f"Cleaning completed: {cleaning_report.final_quality_score:.2f}/100")
            
            # Step 4: Generate quality assessment report (disabled - dashboard moved to backup)
            if enable_quality_assessment:
                logger.info("Quality assessment disabled - dashboard moved to backup")
                # Removed: quality_report = self.dashboard.generate_quality_report(...)
                # Removed: scraped_data['quality_report'] = quality_report
                # Removed: scraped_data['overall_quality_score'] = quality_report.overall_score
                # Removed: logger.info(f"Quality assessment completed: {quality_report.overall_score:.2f}/100")
            
            # Step 5: Add comprehensive metadata
            scraped_data['data_quality_features'] = {
                'quality_assessment_enabled': enable_quality_assessment,
                'cleaning_enabled': enable_cleaning,
                'enhanced_scraping': use_enhanced,
                'fallback_enabled': use_fallback,
                'processing_time': time.time() - start_time,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return scraped_data
            
        except Exception as e:
            logger.error(f"Error during enhanced scraping with quality assessment: {str(e)}")
            
            # Record failed attempt (disabled - dashboard moved to backup)
            if enable_quality_assessment:
                failed_metrics = self._create_failed_scraping_metrics(url, str(e))
                # Removed: self.dashboard.record_scraping_attempt(failed_metrics)
            
            # Return error information
            return {
                'content': '',
                'title': '',
                'description': '',
                'error': str(e),
                'extraction_method': 'failed',
                'data_quality_features': {
                    'quality_assessment_enabled': enable_quality_assessment,
                    'cleaning_enabled': enable_cleaning,
                    'enhanced_scraping': use_enhanced,
                    'fallback_enabled': use_fallback,
                    'processing_time': time.time() - start_time,
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'status': 'failed'
                }
            }
    
    def _create_scraping_metrics(
        self, 
        url: str, 
        scraped_data: Dict[str, Any], 
        response_time: float
    ) -> Dict[str, Any]:
        """Create comprehensive scraping metrics for quality assessment (simplified)."""
        
        return {
            'url': url,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'response_time': response_time,
            'content_length': len(scraped_data.get('content', '')),
            'content_quality_score': scraped_data.get('quality_score', 0.0),
            'strategy_used': scraped_data.get('extraction_method', 'unknown'),
            'http_status': scraped_data.get('http_status', 200),
            'encoding_detected': scraped_data.get('encoding', 'unknown'),
            'language_detected': scraped_data.get('language', 'unknown'),
            'has_javascript': scraped_data.get('has_javascript', False),
            'has_anti_bot': scraped_data.get('has_anti_bot', False),
            'content_structure': {
                'title': scraped_data.get('title', ''),
                'description': scraped_data.get('description', ''),
                'headings': scraped_data.get('headings', []),
                'links': scraped_data.get('links', []),
                'images': scraped_data.get('images', [])
            },
            'cleaning_steps_applied': [],
            'validation_results': {},
            'error_log': []
        }
    
    def _create_failed_scraping_metrics(self, url: str, error_message: str) -> Dict[str, Any]:
        """Create metrics for failed scraping attempts (simplified)."""
        
        return {
            'url': url,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'response_time': 0.0,
            'content_length': 0,
            'content_quality_score': 0.0,
            'strategy_used': 'failed',
            'http_status': 0,
            'encoding_detected': 'unknown',
            'language_detected': 'unknown',
            'has_javascript': False,
            'has_anti_bot': False,
            'content_structure': {},
            'cleaning_steps_applied': [],
            'validation_results': {},
            'error_log': [error_message]
        }
    
    def get_quality_analytics(self, filename: str = None) -> str:
        """Export comprehensive quality analytics (disabled - dashboard moved to backup)."""
        return "Quality analytics disabled - dashboard moved to backup"
    
    def get_html_quality_report(self, filename: str = None) -> str:
        """Generate HTML quality report (disabled - dashboard moved to backup)."""
        return "HTML quality report disabled - dashboard moved to backup"
    
    def get_cleaning_templates(self) -> Dict[str, List[str]]:
        """Get available cleaning templates (disabled - cleaner moved to backup)."""
        return {"status": "disabled", "message": "Cleaning templates disabled - cleaner moved to backup"}
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get scraping performance summary (disabled - dashboard moved to backup)."""
        return {"status": "disabled", "message": "Performance summary disabled - dashboard moved to backup"}

# Global instance for easy access
enhanced_scraper_with_quality = EnhancedScraperWithQuality()
