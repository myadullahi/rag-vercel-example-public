from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility
import numpy as np
from typing import List, Dict, Optional
import logging
from urllib.parse import urlparse
from .config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MilvusVectorStore:
    def __init__(self):
        self.collection_name = Config.COLLECTION_NAME
        self.dimension = 1536  # OpenAI text-embedding-3-small dimension
        
        # Parse the serverless endpoint URL
        self._parse_serverless_url()
        
        # Connect to Milvus (Zilliz Cloud)
        try:
            # Connect with token-based authentication for serverless
            # For Zilliz Cloud serverless, we need to use the full URI
            connections.connect(
                alias="default",
                uri=Config.MILVUS_HOST,
                token=Config.MILVUS_TOKEN,
                secure=True  # Enable SSL for serverless
            )
            logger.info("Connected to Zilliz Cloud serverless endpoint successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Zilliz Cloud: {e}")
            raise Exception(f"Zilliz Cloud connection failed: {str(e)}")
        
        self._create_collection_if_not_exists()
    
    def _parse_serverless_url(self):
        """Parse the serverless endpoint URL to extract host"""
        try:
            # Parse the HTTPS URL
            parsed_url = urlparse(Config.MILVUS_HOST)
            
            # Extract hostname from the URL
            self.host = parsed_url.netloc
            
            logger.info(f"Parsed serverless endpoint: {self.host}")
            
        except Exception as e:
            logger.error(f"Failed to parse serverless URL: {e}")
            # Fallback to using the host as-is
            self.host = Config.MILVUS_HOST.replace('https://', '').replace('http://', '')
    
    def _create_collection_if_not_exists(self):
        """Create the collection if it doesn't exist"""
        if utility.has_collection(self.collection_name):
            logger.info(f"Collection {self.collection_name} already exists")
            self.collection = Collection(self.collection_name)
            return
        
        # Try to find an existing collection to use
        existing_collections = utility.list_collections()
        if existing_collections:
            # Use the first available collection
            self.collection_name = existing_collections[0]
            logger.info(f"Using existing collection: {self.collection_name}")
            self.collection = Collection(self.collection_name)
            return
        
        # Define collection schema
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self.dimension),
            FieldSchema(name="metadata", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="source_url", dtype=DataType.VARCHAR, max_length=2048),
            FieldSchema(name="created_at", dtype=DataType.VARCHAR, max_length=64)
        ]
        
        schema = CollectionSchema(fields=fields, description="Ad copy vector store")
        
        try:
            # Create collection
            self.collection = Collection(name=self.collection_name, schema=schema)
            
            # Create index
            index_params = {
                "metric_type": "COSINE",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128}
            }
            
            self.collection.create_index(field_name="embedding", index_params=index_params)
            logger.info(f"Created collection {self.collection_name} with index")
        except Exception as e:
            if "exceeded the limit number of collections" in str(e):
                logger.warning(f"Collection limit reached. Using first available collection.")
                existing_collections = utility.list_collections()
                if existing_collections:
                    self.collection_name = existing_collections[0]
                    logger.info(f"Using existing collection: {self.collection_name}")
                    self.collection = Collection(self.collection_name)
                else:
                    raise Exception("No collections available and cannot create new one")
            else:
                raise e
    
    def add(self, embeddings: List[List[float]], texts: List[str], metadata: List[Dict] = None, source_url: str = None):
        """
        Add embeddings and texts to the vector store
        """
        try:
            from datetime import datetime
            import json
            
            # Prepare data in column format for Milvus
            texts_list = []
            embeddings_list = []
            metadata_list = []
            source_urls_list = []
            created_at_list = []
            
            for i, (embedding, text) in enumerate(zip(embeddings, texts)):
                meta = metadata[i] if metadata and i < len(metadata) else {}
                texts_list.append(text)
                embeddings_list.append(embedding)
                metadata_list.append(json.dumps(meta))
                source_urls_list.append(source_url or "")
                created_at_list.append(datetime.now().isoformat())
            
            # Insert data in column format
            data = [
                texts_list,
                embeddings_list,
                metadata_list,
                source_urls_list,
                created_at_list
            ]
            
            self.collection.insert(data, fields=["text", "embedding", "metadata", "source_url", "created_at"])
            self.collection.flush()
            logger.info(f"Added {len(data)} vectors to collection")
            
        except Exception as e:
            logger.error(f"Error adding vectors to Zilliz Cloud: {e}")
            raise Exception(f"Failed to add vectors: {str(e)}")
    
    def search(self, query_embedding: List[float], top_k: int = None) -> List[Dict]:
        """
        Search for similar vectors
        Returns list of dictionaries with 'text', 'score', and 'metadata'
        """
        if top_k is None:
            top_k = Config.TOP_K_RESULTS
        
        try:
            # Load collection
            self.collection.load()
            
            # Search
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 10}
            }
            
            results = self.collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                output_fields=["text", "metadata", "source_url"]
            )
            
            # Format results
            formatted_results = []
            for hits in results:
                for hit in hits:
                    # Get text and metadata safely
                    text = getattr(hit.entity, 'text', '') or ''
                    metadata = getattr(hit.entity, 'metadata', '{}') or '{}'
                    source_url = getattr(hit.entity, 'source_url', '') or ''
                    
                    formatted_results.append({
                        'text': text,
                        'score': hit.score,
                        'metadata': metadata,
                        'source_url': source_url
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching vectors in Zilliz Cloud: {e}")
            raise Exception(f"Failed to search vectors: {str(e)}")
        finally:
            # Release collection
            self.collection.release()
    
    def search_with_filter(self, query_embedding: List[float], source_url: str = None, top_k: int = None) -> List[Dict]:
        """
        Search for similar vectors with source URL filtering
        Returns list of dictionaries with 'text', 'score', and 'metadata'
        """
        if top_k is None:
            top_k = Config.TOP_K_RESULTS
        
        try:
            # Load collection
            self.collection.load()
            
            # Optimized search parameters
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": Config.RAG_SEARCH_NPROBE}
            }
            
            # Search with source URL filter if specified
            if source_url:
                results = self.collection.search(
                    data=[query_embedding],
                    anns_field="embedding",
                    param=search_params,
                    limit=top_k,
                    output_fields=["text", "metadata", "source_url"],
                    expr=f'source_url == "{source_url}"'
                )
            else:
                # General search without filter
                results = self.collection.search(
                    data=[query_embedding],
                    anns_field="embedding",
                    param=search_params,
                    limit=top_k,
                    output_fields=["text", "metadata", "source_url"]
                )
            
            # Format results
            formatted_results = []
            for hits in results:
                for hit in hits:
                    text = getattr(hit.entity, 'text', '') or ''
                    metadata = getattr(hit.entity, 'metadata', '{}') or '{}'
                    source_url = getattr(hit.entity, 'source_url', '') or ''
                    
                    formatted_results.append({
                        'text': text,
                        'score': hit.score,
                        'metadata': metadata,
                        'source_url': source_url
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching vectors in Zilliz Cloud: {e}")
            return []
        finally:
            self.collection.release()
    
    def clear_collection(self):
        """Clear all data from the collection"""
        try:
            if utility.has_collection(self.collection_name):
                utility.drop_collection(self.collection_name)
                logger.info(f"Dropped collection {self.collection_name}")
        except Exception as e:
            logger.error(f"Error clearing collection: {e}")
    
    def get_collection_stats(self) -> Dict:
        """Get collection statistics"""
        try:
            if utility.has_collection(self.collection_name):
                try:
                    # Try to get stats using the newer API
                    stats = self.collection.get_statistics()
                    return {
                        'name': self.collection_name,
                        'num_entities': stats.get('row_count', 0)
                    }
                except AttributeError:
                    # Fallback: count records by querying
                    try:
                        self.collection.load()
                        # Query all records to count them
                        results = self.collection.query(
                            expr="id >= 0",
                            output_fields=["id"],
                            limit=10000  # Large limit to get all records
                        )
                        count = len(results)
                        self.collection.release()
                        return {
                            'name': self.collection_name,
                            'num_entities': count
                        }
                    except Exception as query_error:
                        logger.warning(f"Could not count records: {query_error}")
                        return {
                            'name': self.collection_name,
                            'num_entities': 'Unknown (collection exists)'
                        }
            return {'name': self.collection_name, 'num_entities': 0}
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {'name': self.collection_name, 'num_entities': 0}

# Global vector store instance
vector_store = MilvusVectorStore()

class VectorStore:
    """Backward compatibility wrapper"""
    def __init__(self):
        self.store = vector_store
    
    def add(self, embeddings: List[List[float]], texts: List[str], source_url: str = None):
        self.store.add(embeddings, texts, source_url=source_url)
    
    def search(self, query_embedding: List[float], top_k: int = None) -> List[str]:
        results = self.store.search(query_embedding, top_k)
        return [result['text'] for result in results]