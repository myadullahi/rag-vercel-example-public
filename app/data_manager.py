import json
import os
from typing import List, Dict, Optional
from datetime import datetime
import logging
import uuid
import hashlib

logger = logging.getLogger(__name__)

class DataManager:
    """Manages ad copy data storage with simple global access"""
    
    def __init__(self, max_entries: int = 10):
        self.max_entries = max_entries
        # Simple global storage for ad copy data
        self._history = []
        # Global performance metrics (non-user-specific)
        self._performance_metrics = {}
        # Session-scoped form data storage (prevents cross-user leakage)
        self._form_data_storage = {}
        # Session-scoped generated results storage (prevents cross-user leakage)
        self._generated_results_storage = {}
        logger.info(f"Initialized DataManager with max {max_entries} entries")
    
    def add_entry(self, entry: Dict, session_id: str = None) -> None:
        """Add entry to history (session_id ignored for backward compatibility)"""
        try:
            # Add timestamp if not present
            if 'session_metadata' not in entry:
                entry['session_metadata'] = {
                    'generated_at': datetime.now().isoformat(),
                    'storage_type': 'global'
                }
            
            self._history.append(entry)
            
            # Keep only the last max_entries
            if len(self._history) > self.max_entries:
                self._history = self._history[-self.max_entries:]
            
            logger.info(f"Added entry to history, total entries: {len(self._history)}")
        except Exception as e:
            logger.error(f"Error adding entry: {e}")
    
    def get_history(self, session_id: str = None) -> List[Dict]:
        """Get all history entries (session_id ignored for backward compatibility)"""
        return self._history.copy()
    
    def get_history_count(self, session_id: str = None) -> int:
        """Get count of history entries (session_id ignored for backward compatibility)"""
        return len(self._history)
    
    def clear_history(self, session_id: str = None) -> None:
        """Clear all history (session_id ignored for backward compatibility)"""
        self._history.clear()
        logger.info("History cleared")
    
    def delete_entry_by_index(self, index: int, session_id: str = None) -> bool:
        """Delete entry by index (session_id ignored for backward compatibility)"""
        try:
            if 0 <= index < len(self._history):
                del self._history[index]
                logger.info(f"Deleted entry at index {index}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting entry: {e}")
            return False
    
    def delete_entries_by_indices(self, indices: List[int], session_id: str = None) -> bool:
        """Delete entries by indices (session_id ignored for backward compatibility)"""
        try:
            # Sort indices in descending order to avoid index shifting
            for index in sorted(indices, reverse=True):
                if 0 <= index < len(self._history):
                    del self._history[index]
            logger.info(f"Deleted {len(indices)} entries")
            return True
        except Exception as e:
            logger.error(f"Error deleting entries: {e}")
            return False
    
    def get_entries_by_indices(self, indices: List[int], session_id: str = None) -> List[Dict]:
        """Get entries by indices (session_id ignored for backward compatibility)"""
        try:
            return [self._history[i] for i in indices if 0 <= i < len(self._history)]
        except Exception as e:
            logger.error(f"Error getting entries by indices: {e}")
            return []
    
    def add_performance_metric(self, metric_data: Dict) -> None:
        """Add performance metric to global store"""
        try:
            timestamp = datetime.now().isoformat()
            self._performance_metrics[timestamp] = metric_data
            logger.info(f"Added performance metric at {timestamp}")
        except Exception as e:
            logger.error(f"Error adding performance metric: {e}")
    
    def get_performance_stats(self) -> Dict:
        """Get aggregated performance statistics"""
        try:
            if not self._performance_metrics:
                # Return empty stats with all required fields for CI/CD compatibility
                return {
                    "total_requests": 0,
                    "total_tokens": 0,
                    "average_generation_time": 0.0,
                    "total_generations": 0,
                    "success_rate": 100.0,
                    "vector_store_entities": 0,
                    "last_updated": None
                }
            
            # Calculate aggregated stats
            total_requests = len(self._performance_metrics)
            total_tokens = sum(
                metric.get('token_usage', {}).get('total_tokens', 0) 
                for metric in self._performance_metrics.values()
            )
            avg_generation_time = sum(
                metric.get('generation_time', 0) 
                for metric in self._performance_metrics.values()
            ) / total_requests if total_requests > 0 else 0
            
            return {
                "total_requests": total_requests,
                "total_tokens": total_tokens,
                "average_generation_time": round(avg_generation_time, 2),
                "total_generations": total_requests,  # Add missing field
                "success_rate": 100.0,  # Add missing field (assuming 100% success for now)
                "vector_store_entities": 0,  # Will be updated by main.py
                "last_updated": max(self._performance_metrics.keys()) if self._performance_metrics else None
            }
        except Exception as e:
            logger.error(f"Error getting performance stats: {e}")
            return {"error": str(e)}
    
    def cleanup_old_form_sessions(self, max_age_hours: int = 24) -> None:
        """Clean up old form data sessions to prevent memory leaks"""
        try:
            current_time = datetime.now()
            expired_sessions = []
            
            for session_id, form_data in self._form_data_storage.items():
                # Check if form data has a timestamp and is old
                if isinstance(form_data, dict) and 'timestamp' in form_data:
                    try:
                        session_time = datetime.fromisoformat(form_data['timestamp'])
                        if (current_time - session_time).total_seconds() > (max_age_hours * 3600):
                            expired_sessions.append(session_id)
                    except (ValueError, TypeError):
                        # If timestamp is invalid, mark for cleanup
                        expired_sessions.append(session_id)
                else:
                    # If no timestamp, add timestamp and keep for now
                    if isinstance(form_data, dict):
                        form_data['timestamp'] = current_time.isoformat()
            
            # Remove expired sessions
            for session_id in expired_sessions:
                del self._form_data_storage[session_id]
                logger.info(f"Cleaned up expired form data session: {session_id}")
            
            # Also clean up expired generated results sessions
            if hasattr(self, '_generated_results_storage'):
                expired_generated_sessions = []
                for session_id, generated_data in self._generated_results_storage.items():
                    if isinstance(generated_data, dict) and 'timestamp' in generated_data:
                        try:
                            session_time = datetime.fromisoformat(generated_data['timestamp'])
                            if (current_time - session_time).total_seconds() > (max_age_hours * 3600):
                                expired_generated_sessions.append(session_id)
                        except (ValueError, TypeError):
                            expired_generated_sessions.append(session_id)
                
                for session_id in expired_generated_sessions:
                    del self._generated_results_storage[session_id]
                    logger.info(f"Cleaned up expired generated results session: {session_id}")
                    
        except Exception as e:
            logger.error(f"Error cleaning up old form sessions: {e}") 