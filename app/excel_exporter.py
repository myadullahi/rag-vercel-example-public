#!/usr/bin/env python3
"""
Excel Export Module
Handles exporting ad copy data to Excel format compatible with Google Ads RSA templates.
"""

import pandas as pd
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from datetime import datetime
import os
import json
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class ExcelExporter:
    """Handles Excel export functionality for ad copy data"""
    
    def __init__(self):
        self.output_dir = "output"
        self.ensure_output_dir()
    
    def ensure_output_dir(self):
        """Ensure output directory exists"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
    
    def create_rsa_template(self, ad_data: List[Dict]) -> str:
        """
        Create a Google Ads Responsive Search Ad (RSA) Excel file
        
        Args:
            ad_data: List of dictionaries containing ad copy data
            
        Returns:
            Path to the generated Excel file
        """
        try:
            # Create workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Generated Ad Copy"
            
            # Define headers based on Google Ads RSA template
            headers = [
                'Action', 'Ad status', 'Customer ID', 'Campaign', 'Ad group', 
                'Ad type', 'Headline 1', 'Headline 2', 'Headline 3', 'Headline 4', 
                'Headline 5', 'Headline 6', 'Headline 7', 'Headline 8', 'Headline 9', 
                'Headline 10', 'Headline 11', 'Headline 12', 'Headline 13', 'Headline 14', 
                'Headline 15', 'Description', 'Description 2', 'Description 3', 'Description 4',
                'Final URL', 'Generated At', 'Product Type', 'Audience', 'Goal', 'Tone', 
                'Platform', 'CTA', 'Length', 'Keywords'
            ]
            
            # Write headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                cell.font = Font(color="FFFFFF", bold=True)
            
            # Process ad data and write rows
            for row_idx, ad in enumerate(ad_data, 2):
                # Extract headlines and descriptions from structured ad copy
                ad_copy = ad.get('ad_copy', {})
                
                # Handle new JSON structure with headlines and descriptions arrays
                if isinstance(ad_copy, dict):
                    headlines = ad_copy.get('headlines', [])
                    descriptions = ad_copy.get('descriptions', [])
                    
                    # Validate character limits
                    validation_errors = []
                    for i, headline in enumerate(headlines):
                        if headline and len(headline) > 30:
                            validation_errors.append(f"Headline {i+1}: {len(headline)}/30 chars")
                            headlines[i] = headline[:30]  # Truncate to limit
                    
                    for i, description in enumerate(descriptions):
                        if description and len(description) > 90:
                            validation_errors.append(f"Description {i+1}: {len(description)}/90 chars")
                            descriptions[i] = description[:90]  # Truncate to limit
                    
                    if validation_errors:
                        logger.warning(f"Character limits exceeded for entry {row_idx-1}: {', '.join(validation_errors)}")
                        
                elif isinstance(ad_copy, str):
                    # Fallback to old text-based extraction
                    headlines = self.extract_headlines(ad_copy)
                    descriptions = self.extract_descriptions(ad_copy)
                else:
                    # Handle case where ad_copy might be other type
                    ad_copy_str = str(ad_copy) if ad_copy else ''
                    headlines = self.extract_headlines(ad_copy_str)
                    descriptions = self.extract_descriptions(ad_copy_str)
                
                # Prepare row data
                row_data = [
                    'Add',  # Action
                    'Enabled',  # Ad status
                    '',  # Customer ID
                    f"{ad.get('product', 'General')} Campaign",  # Campaign
                    f"{ad.get('product', 'General')} Ad Group",  # Ad group
                    'Responsive search ad',  # Ad type
                    headlines[0] if len(headlines) > 0 else '',
                    headlines[1] if len(headlines) > 1 else '',
                    headlines[2] if len(headlines) > 2 else '',
                    headlines[3] if len(headlines) > 3 else '',
                    headlines[4] if len(headlines) > 4 else '',
                    headlines[5] if len(headlines) > 5 else '',
                    headlines[6] if len(headlines) > 6 else '',
                    headlines[7] if len(headlines) > 7 else '',
                    headlines[8] if len(headlines) > 8 else '',
                    headlines[9] if len(headlines) > 9 else '',
                    headlines[10] if len(headlines) > 10 else '',
                    headlines[11] if len(headlines) > 11 else '',
                    headlines[12] if len(headlines) > 12 else '',
                    headlines[13] if len(headlines) > 13 else '',
                    headlines[14] if len(headlines) > 14 else '',
                    descriptions[0] if len(descriptions) > 0 else '',
                    descriptions[1] if len(descriptions) > 1 else '',
                    descriptions[2] if len(descriptions) > 2 else '',
                    descriptions[3] if len(descriptions) > 3 else '',
                    ad.get('url', ''),  # Final URL
                    ad.get('session_metadata', {}).get('generated_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),  # Generated At
                    ad.get('product', ''),  # Product Type
                    ad.get('audience', ''),  # Audience
                    ad.get('goal', ''),  # Goal
                    ad.get('tone', ''),  # Tone
                    ad.get('platform', ''),  # Platform
                    ad.get('cta', ''),  # CTA
                    ad.get('length', ''),  # Length
                    ad.get('keywords', '')  # Keywords
                ]
                
                # Write row data
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.alignment = Alignment(wrap_text=True, vertical='top')
            
            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"ad_copy_export_{timestamp}.xlsx"
            filepath = os.path.join(self.output_dir, filename)
            
            # Save workbook
            wb.save(filepath)
            logger.info(f"Excel file created: {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating Excel file: {e}")
            raise
    
    def create_facebook_template(self, ad_data: List[Dict]) -> str:
        """
        Create a Facebook Ads Excel file
        
        Args:
            ad_data: List of dictionaries containing ad copy data
            
        Returns:
            Path to the generated Excel file
        """
        try:
            # Create workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Facebook Ads"
            
            # Define headers for Facebook Ads
            headers = [
                'Action', 'Ad Set Name', 'Ad Name', 'Ad Type', 'Ad Creative',
                'Primary Text', 'Headline', 'Description', 'Call to Action',
                'URL', 'Generated At', 'Product Type', 'Audience', 'Goal', 
                'Tone', 'Platform', 'CTA', 'Length', 'Keywords'
            ]
            
            # Write headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="1877F2", end_color="1877F2", fill_type="solid")
                cell.font = Font(color="FFFFFF", bold=True)
            
            # Process ad data and write rows
            for row_idx, ad in enumerate(ad_data, 2):
                ad_copy = ad.get('ad_copy', {})
                
                # Handle new JSON structure with headlines and descriptions arrays
                if isinstance(ad_copy, dict):
                    headlines = ad_copy.get('headlines', [])
                    descriptions = ad_copy.get('descriptions', [])
                    primary_text = ad_copy.get('primary_text', '')
                elif isinstance(ad_copy, str):
                    # Fallback to old text-based extraction
                    headlines = self.extract_headlines(ad_copy, 1)  # Facebook typically uses 1 headline
                    descriptions = self.extract_descriptions(ad_copy, 1)  # Facebook uses 1 description
                    primary_text = ad_copy
                else:
                    # Handle case where ad_copy might be other type
                    ad_copy_str = str(ad_copy) if ad_copy else ''
                    headlines = self.extract_headlines(ad_copy_str, 1)
                    descriptions = self.extract_descriptions(ad_copy_str, 1)
                    primary_text = ad_copy_str
                
                # Prepare row data for Facebook
                row_data = [
                    'Add',  # Action
                    f"{ad.get('product', 'General')} Ad Set",  # Ad Set Name
                    f"{ad.get('product', 'General')} Ad",  # Ad Name
                    'Single image or video',  # Ad Type
                    primary_text[:100] + '...' if len(primary_text) > 100 else primary_text,  # Ad Creative
                    primary_text,  # Primary Text
                    headlines[0] if headlines else '',  # Headline
                    descriptions[0] if descriptions else '',  # Description
                    ad.get('cta', 'Learn More'),  # Call to Action
                    ad.get('url', ''),  # URL
                    ad.get('session_metadata', {}).get('generated_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),  # Generated At
                    ad.get('product', ''),  # Product Type
                    ad.get('audience', ''),  # Audience
                    ad.get('goal', ''),  # Goal
                    ad.get('tone', ''),  # Tone
                    ad.get('platform', ''),  # Platform
                    ad.get('cta', ''),  # CTA
                    ad.get('length', ''),  # Length
                    ad.get('keywords', '')  # Keywords
                ]
                
                # Write row data
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.alignment = Alignment(wrap_text=True, vertical='top')
            
            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"facebook_ads_export_{timestamp}.xlsx"
            filepath = os.path.join(self.output_dir, filename)
            
            # Save workbook
            wb.save(filepath)
            logger.info(f"Facebook Excel file created: {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating Facebook Excel file: {e}")
            raise
    
    def create_linkedin_template(self, ad_data: List[Dict]) -> str:
        """
        Create a LinkedIn Ads Excel file
        
        Args:
            ad_data: List of dictionaries containing ad copy data
            
        Returns:
            Path to the generated Excel file
        """
        try:
            # Create workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "LinkedIn Ads"
            
            # Define headers for LinkedIn Ads
            headers = [
                'Action', 'Campaign Name', 'Ad Name', 'Ad Type', 'Ad Creative',
                'Intro Text', 'Headline', 'Description', 'Call to Action',
                'URL', 'Generated At', 'Product Type', 'Audience', 'Goal', 
                'Tone', 'Platform', 'CTA', 'Length', 'Keywords'
            ]
            
            # Write headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="0077B5", end_color="0077B5", fill_type="solid")
                cell.font = Font(color="FFFFFF", bold=True)
            
            # Process ad data and write rows
            for row_idx, ad in enumerate(ad_data, 2):
                ad_copy = ad.get('ad_copy', {})
                
                # Handle new JSON structure with headlines and descriptions arrays
                if isinstance(ad_copy, dict):
                    headlines = ad_copy.get('headlines', [])
                    descriptions = ad_copy.get('descriptions', [])
                    intro_text = ad_copy.get('intro_text', '')
                elif isinstance(ad_copy, str):
                    # Fallback to old text-based extraction
                    headlines = self.extract_headlines(ad_copy, 1)  # LinkedIn typically uses 1 headline
                    descriptions = self.extract_descriptions(ad_copy, 1)  # LinkedIn uses 1 description
                    intro_text = ad_copy
                else:
                    # Handle case where ad_copy might be other type
                    ad_copy_str = str(ad_copy) if ad_copy else ''
                    headlines = self.extract_headlines(ad_copy_str, 1)
                    descriptions = self.extract_descriptions(ad_copy_str, 1)
                    intro_text = ad_copy_str
                
                # Prepare row data for LinkedIn
                row_data = [
                    'Add',  # Action
                    f"{ad.get('product', 'General')} Campaign",  # Campaign Name
                    f"{ad.get('product', 'General')} Ad",  # Ad Name
                    'Single image ad',  # Ad Type
                    intro_text[:100] + '...' if len(intro_text) > 100 else intro_text,  # Ad Creative
                    intro_text,  # Intro Text
                    headlines[0] if headlines else '',  # Headline
                    descriptions[0] if descriptions else '',  # Description
                    ad.get('cta', 'Learn More'),  # Call to Action
                    ad.get('url', ''),  # URL
                    ad.get('session_metadata', {}).get('generated_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),  # Generated At
                    ad.get('product', ''),  # Product Type
                    ad.get('audience', ''),  # Audience
                    ad.get('goal', ''),  # Goal
                    ad.get('tone', ''),  # Tone
                    ad.get('platform', ''),  # Platform
                    ad.get('cta', ''),  # CTA
                    ad.get('length', ''),  # Length
                    ad.get('keywords', '')  # Keywords
                ]
                
                # Write row data
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.alignment = Alignment(wrap_text=True, vertical='top')
            
            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"linkedin_ads_export_{timestamp}.xlsx"
            filepath = os.path.join(self.output_dir, filename)
            
            # Save workbook
            wb.save(filepath)
            logger.info(f"LinkedIn Excel file created: {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating LinkedIn Excel file: {e}")
            raise
    
    def create_csv_export(self, ad_data: List[Dict]) -> str:
        """
        Create a generic CSV export
        
        Args:
            ad_data: List of dictionaries containing ad copy data
            
        Returns:
            Path to the generated CSV file
        """
        try:
            # Prepare data for CSV
            export_data = []
            
            for ad in ad_data:
                export_data.append({
                    'URL': ad.get('url', ''),
                    'Product Type': ad.get('product', ''),
                    'Audience': ad.get('audience', ''),
                    'Goal': ad.get('goal', ''),
                    'Tone': ad.get('tone', ''),
                    'Platform': ad.get('platform', ''),
                    'CTA': ad.get('cta', ''),
                    'Length': ad.get('length', ''),
                    'Ad Copy': ad.get('ad_copy', ''),
                    'Keywords': ad.get('keywords', ''),
                    'Generated At': ad.get('session_metadata', {}).get('generated_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                    'RAG Used': ad.get('performance_metrics', {}).get('rag_used', False),
                    'Search Results Count': ad.get('performance_metrics', {}).get('search_results_count', 0)
                })
            
            # Create DataFrame
            df = pd.DataFrame(export_data)
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"ad_copy_export_{timestamp}.csv"
            filepath = os.path.join(self.output_dir, filename)
            
            # Export to CSV
            df.to_csv(filepath, index=False)
            
            logger.info(f"CSV file created: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error creating CSV file: {e}")
            raise
    
    def extract_headlines(self, ad_copy: str, max_headlines: int = 15) -> List[str]:
        """Extract headlines from ad copy text"""
        headlines = []
        
        # Split by lines and look for headline patterns
        lines = ad_copy.split('\n')
        for line in lines:
            line = line.strip()
            if line and len(headlines) < max_headlines:
                # Clean up the line
                headline = line.replace('"', '').replace("'", "").strip()
                if headline:
                    # Enforce 30 character limit
                    if len(headline) > 30:
                        headline = headline[:30]
                        logger.warning(f"Truncated headline to 30 characters: {headline}")
                    headlines.append(headline)
        
        # Ensure we have exactly max_headlines
        while len(headlines) < max_headlines:
            headlines.append('')
        
        return headlines[:max_headlines]
    
    def extract_descriptions(self, ad_copy: str, max_descriptions: int = 4) -> List[str]:
        """Extract descriptions from ad copy text"""
        descriptions = []
        
        # Split by lines and look for description patterns
        lines = ad_copy.split('\n')
        for line in lines:
            line = line.strip()
            if line and len(descriptions) < max_descriptions:
                # Clean up the line
                description = line.replace('"', '').replace("'", "").strip()
                if description:
                    # Enforce 90 character limit
                    if len(description) > 90:
                        description = description[:90]
                        logger.warning(f"Truncated description to 90 characters: {description}")
                    descriptions.append(description)
        
        # Ensure we have exactly max_descriptions
        while len(descriptions) < max_descriptions:
            descriptions.append('')
        
        return descriptions[:max_descriptions]
    

    
    def get_export_history(self) -> List[Dict]:
        """
        Get list of exported files
        
        Returns:
            List of export file information
        """
        try:
            files = []
            if os.path.exists(self.output_dir):
                for filename in os.listdir(self.output_dir):
                    if filename.endswith('.xlsx'):
                        filepath = os.path.join(self.output_dir, filename)
                        stat = os.stat(filepath)
                        files.append({
                            'filename': filename,
                            'filepath': filepath,
                            'size': stat.st_size,
                            'created_at': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
                        })
            
            # Sort by creation time (newest first)
            files.sort(key=lambda x: x['created_at'], reverse=True)
            return files
            
        except Exception as e:
            logger.error(f"Error getting export history: {e}")
            return []
    
    def delete_export_file(self, filename: str) -> bool:
        """
        Delete an exported file
        
        Args:
            filename: Name of the file to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            filepath = os.path.join(self.output_dir, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
                logger.info(f"Deleted export file: {filepath}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting export file: {e}")
            return False 