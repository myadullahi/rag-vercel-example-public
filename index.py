import os
import mmh3
import json
import requests
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
import openai
from dotenv import load_dotenv


# Load environment variables
load_dotenv()

# Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# MILVUS_URI = os.getenv("MILVUS_URI", "https://in03-4efcec782ae2f4c.serverless.gcp-us-west1.cloud.zilliz.com")
MILVUS_URI = os.getenv(
    "MILVUS_URI",
    "https://in03-adc9fd25aa298d8.serverless.aws-eu-central-1.cloud.zilliz.com",
)
# MILVUS_TOKEN = os.getenv("MILVUS_TOKEN", "dca9ee30dd6accca68a63953d96a07cf3295cb68d1df55d93823135499762886d4ea0c5cb68b7307f72afce73a991ebc16447360")
MILVUS_TOKEN = os.getenv(
    "MILVUS_TOKEN",
    "532e17c217807e6a6514ea6ccf78d9953c56dd77e1aa0342548940e236da53d0d381fcf34910c5804a1aa885fa6828ab27ac6baa",
)
COLLECTION_NAME = "youtube_creator_videos"

# Reranking configuration (OpenAI-based reranker for more relevant search results)
ENABLE_RERANKING = os.getenv("ENABLE_RERANKING", "true").lower() == "true"
RERANKING_MODEL = os.getenv(
    "RERANKING_MODEL", "gpt-4o-mini"
)  # OpenAI model for prompt-based reranking (gpt-4o-mini: fast/cheap, gpt-4o: higher quality)
INITIAL_SEARCH_MULTIPLIER = int(
    os.getenv("INITIAL_SEARCH_MULTIPLIER", "3")
)  # How many more results to fetch initially for reranking

# Initialize OpenAI client
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY
    client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
else:
    client = None


# Pydantic models
class ChatMessage(BaseModel):
    role: str = Field(..., description="Role of the message sender")
    content: str = Field(..., description="Content of the message")


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message")
    conversation_history: List[ChatMessage] = Field(
        default=[], description="Conversation history"
    )


class ChatResponse(BaseModel):
    response: str = Field(..., description="AI response")
    sources: List[Dict[str, Any]] = Field(default=[], description="RAG sources")
    reranking_info: Dict[str, Any] = Field(
        default={}, description="Reranking information"
    )


class AddDocumentRequest(BaseModel):
    text: str = Field(..., description="Document text to add")
    metadata: str = Field(default="", description="Optional metadata for the document")


class RerankingConfig(BaseModel):
    enabled: bool = Field(..., description="Whether reranking is enabled")
    model: str = Field(..., description="Reranking model to use")
    initial_search_multiplier: int = Field(
        ..., description="Multiplier for initial search results"
    )


# Create FastAPI app
app = FastAPI(
    title="ChatGPT RAG API",
    version="1.0.0",
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")


# Utility functions
async def get_embedding(text: str) -> List[float]:
    """Get embedding for text using OpenAI."""
    if not client:
        return []
    try:
        response = await client.embeddings.create(
            model="text-embedding-3-large", input=text
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"Error getting embedding: {e}")
        return []


def _parse_rerank_scores(response_text: str, num_docs: int) -> List[float]:
    """Parse relevance scores from OpenAI reranker response. Handles JSON arrays and markdown."""
    import re
    text = response_text.strip()
    # Remove markdown code blocks if present
    if "```" in text:
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = text.replace("```", "").strip()
    # Find a JSON array of numbers (allow decimals and spaces)
    json_match = re.search(r"\[[0-9.,\s]+\]", text)
    if json_match:
        scores_text = json_match.group()
        scores = []
        for part in scores_text.strip("[]").split(","):
            part = part.strip()
            if part:
                try:
                    scores.append(float(part))
                except ValueError:
                    scores.append(0.5)
        if len(scores) == num_docs:
            return scores
        if len(scores) < num_docs:
            scores.extend([0.0] * (num_docs - len(scores)))
        else:
            scores = scores[:num_docs]
        return scores
    try:
        scores = json.loads(text)
        if isinstance(scores, list) and len(scores) >= num_docs:
            return [float(s) for s in scores[:num_docs]]
        if isinstance(scores, list):
            scores.extend([0.0] * (num_docs - len(scores)))
            return [float(s) for s in scores]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


async def _rerank_by_embedding_similarity(
    query: str, documents: List[Dict[str, Any]], top_k: int
) -> List[Dict[str, Any]]:
    """Fallback rerank using OpenAI embeddings: score by query-document similarity."""
    if not client or not documents:
        return documents[:top_k]
    try:
        query_emb = await get_embedding(query)
        if not query_emb:
            return documents[:top_k]
        scored = []
        for i, doc in enumerate(documents):
            text = doc.get("text", "")[:8000]  # avoid token limit
            doc_emb = await get_embedding(text)
            if not doc_emb:
                scored.append((0.0, i))
                continue
            # Cosine similarity
            dot = sum(a * b for a, b in zip(query_emb, doc_emb))
            norm_q = sum(x * x for x in query_emb) ** 0.5
            norm_d = sum(x * x for x in doc_emb) ** 0.5
            sim = (dot / (norm_q * norm_d + 1e-9)) if (norm_q and norm_d) else 0.0
            scored.append((sim, i))
        scored.sort(key=lambda x: x[0], reverse=True)
        out = []
        for score, idx in scored[:top_k]:
            d = documents[idx].copy()
            d["rerank_score"] = float(score)
            out.append(d)
        return out
    except Exception as e:
        print(f"Embedding rerank fallback error: {e}")
        return documents[:top_k]


async def rerank_results(
    query: str, documents: List[Dict[str, Any]], top_k: int = 5
) -> List[Dict[str, Any]]:
    """Rerank search results using OpenAI (GPT relevance scoring, with embedding-similarity fallback)."""
    if not documents or not ENABLE_RERANKING:
        return documents[:top_k]
    if not client:
        return documents[:top_k]

    try:
        print(f"OpenAI reranker: scoring {len(documents)} documents (model={RERANKING_MODEL})")

        doc_texts = []
        for doc in documents:
            text = doc.get("text", "")
            metadata = doc.get("metadata", {})
            if isinstance(metadata, str):
                try:
                    metadata = json.loads(metadata)
                except Exception:
                    metadata = {}
            channel_name = metadata.get("channel_name", "Unknown")
            video_title = metadata.get("video_title", "Unknown Video")
            doc_str = f"Channel: {channel_name}\nVideo: {video_title}\nContent: {text}"
            doc_texts.append(doc_str)

        evaluation_prompt = f"""You are an expert at evaluating how relevant each document is to a user's search query.

User query: "{query}"

Score each document from 0.0 (irrelevant) to 1.0 (highly relevant). Consider: direct answer to the query, semantic match, and usefulness of the content.

Documents:

"""
        for i, doc_text in enumerate(doc_texts, 1):
            evaluation_prompt += f"\n--- Document {i} ---\n{doc_text}\n"

        evaluation_prompt += f"""
Reply with ONLY a JSON array of {len(documents)} numbers (one per document, in order), e.g. [0.9, 0.2, 0.7].
Scores:"""

        scores = []
        try:
            response = await client.chat.completions.create(
                model=RERANKING_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You output only a JSON array of relevance scores. No explanation.",
                    },
                    {"role": "user", "content": evaluation_prompt},
                ],
                max_tokens=256,
                temperature=0.1,
            )
            response_text = (response.choices[0].message.content or "").strip()
            scores = _parse_rerank_scores(response_text, len(documents))
        except Exception as e:
            print(f"OpenAI rerank scoring error: {e}")

        if not scores or len(scores) != len(documents):
            print("Falling back to OpenAI embedding-based rerank.")
            return await _rerank_by_embedding_similarity(query, documents, top_k)

        scored_docs = [(scores[i], i) for i in range(len(documents))]
        scored_docs.sort(key=lambda x: x[0], reverse=True)

        reranked_docs = []
        for score, idx in scored_docs[:top_k]:
            doc = documents[idx].copy()
            doc["rerank_score"] = score
            reranked_docs.append(doc)

        print(
            f"Reranking done. Top scores: {[f'{s:.3f}' for s, _ in scored_docs[:3]]}"
        )
        return reranked_docs

    except Exception as e:
        print(f"Reranking error: {e}, using embedding fallback.")
        return await _rerank_by_embedding_similarity(query, documents, top_k)


async def get_embedding_with_model(text: str, model: str) -> List[float]:
    """Get embedding for text using specified OpenAI model."""
    if not client:
        return []
    try:
        response = await client.embeddings.create(model=model, input=text)
        return response.data[0].embedding
    except Exception as e:
        print(f"Error getting embedding with {model}: {e}")
        return []


async def search_similar_documents(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Search for similar documents using Zilliz dedicated API over HTTP with reranking."""
    try:
        # Get query embedding
        query_embedding = await get_embedding(query)
        print("embeeding", query_embedding)
        if not query_embedding:
            return []

        # Prepare search request for Zilliz API
        search_url = f"{MILVUS_URI}/v2/vectordb/entities/search"
        headers = {
            "Authorization": f"Bearer {MILVUS_TOKEN}",
            "Content-Type": "application/json",
        }

        # Search for more documents initially to allow reranking to select the best ones
        initial_limit = min(
            limit * INITIAL_SEARCH_MULTIPLIER, 20
        )  # Get 3x more results for reranking

        search_data = {
            "collectionName": COLLECTION_NAME,
            "data": [query_embedding],
            "limit": initial_limit,
            "outputFields": ["text", "metadata"],
        }

        response = requests.post(search_url, json=search_data, headers=headers)
        if response.status_code != 200:
            print(f"Zilliz API error: {response.status_code}")
            return []

        result = response.json()
        pretty_json_string = json.dumps(result, indent=4)
        print("milvus sources", pretty_json_string)

        sources = []
        if "data" in result:
            for hit in result["data"]:
                try:
                    # Parse metadata if it's a JSON string
                    metadata = hit.get("metadata", {})
                    if isinstance(metadata, str):
                        metadata = json.loads(metadata)

                    sources.append({"text": hit.get("text", ""), "metadata": metadata})
                except Exception as e:
                    print(f"Error parsing metadata: {e}")
                    # Fallback if metadata parsing fails
                    sources.append(
                        {
                            "text": hit.get("text", ""),
                            "metadata": hit.get("metadata", {}),
                        }
                    )

        # Apply reranking to improve result relevance
        reranked_sources = await rerank_results(query, sources, limit)

        pretty_json_string = json.dumps(reranked_sources, indent=4)
        print("reranked sources", pretty_json_string)

        return reranked_sources

    except Exception as e:
        print(f"Error searching documents: {e}")
        return []


async def chat_with_gpt(
    message: str,
    conversation_history: List[ChatMessage],
    sources: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Chat with GPT using conversation history and optional RAG sources."""
    if not client:
        return "OpenAI API key not configured."
    try:
        # Prepare system message
        system_message = "You are a helpful AI assistant. Provide accurate and helpful responses. Provide all YouTube Links in the sources in the response"
        if sources:
            # Enhanced context with channel information
            context_parts = []
            for source in sources:
                try:
                    metadata = (
                        json.loads(source["metadata"][0])
                        if source["metadata"][0]
                        else {}
                    )
                    channel_name = metadata.get("channel_name", "Unknown Channel")
                    video_title = metadata.get("video_title", "Unknown Video")
                    youtube_id = metadata.get("youtube_id", "")
                    timestamp = metadata.get("start_time", "")

                    print(channel_name, metadata)
                    # Format timestamp if available
                    if timestamp:
                        minutes = int(timestamp // 60)
                        seconds = int(timestamp % 60)
                        time_str = f"[{minutes:02d}:{seconds:02d}]"
                    else:
                        time_str = ""

                    # Include YouTube ID if available
                    youtube_info = (
                        f" (ID: https://www.youtube.com/watch?v={youtube_id}&t={str(round(timestamp))}s )"
                        if youtube_id
                        else ""
                    )
                    context_parts.append(
                        f"Source ({channel_name} - {video_title}{youtube_info} : {source['text']}"
                    )
                except Exception as e:
                    print(e)
                    # Fallback if metadata parsing fails
                    context_parts.append(f"Source: {source['text']}")

            context = "\n\n".join(context_parts)
            system_message += f"\n\n<Sources>:\n{context}"

        print(system_message)
        # Prepare messages
        messages = [{"role": "system", "content": system_message}]

        # Add conversation history
        for msg in conversation_history[-10:]:  # Limit to last 10 messages
            messages.append({"role": msg.role, "content": msg.content})

        # Add current message
        messages.append({"role": "user", "content": message})

        # Call OpenAI
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo", messages=messages, max_tokens=1000, temperature=0.7
        )

        return response.choices[0].message.content

    except Exception as e:
        print(f"Error chatting with GPT: {e}")
        return "I apologize, but I'm having trouble processing your request right now."


# Routes
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main chat interface."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat endpoint with RAG integration."""
    try:
        # Search for relevant documents
        sources = await search_similar_documents(request.message)

        print(sources)

        # Convert conversation history to ChatMessage objects
        history = [
            ChatMessage(role=msg.role, content=msg.content)
            for msg in request.conversation_history
        ]

        # Get AI response
        response = await chat_with_gpt(request.message, history, sources)

        # Prepare reranking information
        reranking_info = {
            "enabled": ENABLE_RERANKING,
            "model": RERANKING_MODEL,
            "initial_search_multiplier": INITIAL_SEARCH_MULTIPLIER,
            "total_sources_found": len(sources),
            "rerank_scores": [
                source.get("rerank_score", None)
                for source in sources
                if "rerank_score" in source
            ],
        }

        return ChatResponse(
            response=response, sources=sources, reranking_info=reranking_info
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reranking-config", response_model=RerankingConfig)
async def get_reranking_config():
    """Get current reranking configuration."""
    return RerankingConfig(
        enabled=ENABLE_RERANKING,
        model=RERANKING_MODEL,
        initial_search_multiplier=INITIAL_SEARCH_MULTIPLIER,
    )


@app.post("/api/add-document")
async def add_document(request: AddDocumentRequest):
    """Add a document to the RAG system using Zilliz dedicated API."""
    try:
        # Generate Murmur3 hash of the text as primary key
        text_hash = mmh3.hash(request.text)

        print(text_hash)

        # Check if document already exists using Zilliz API
        query_url = f"{MILVUS_URI}/v2/vectordb/entities/search"
        headers = {
            "Authorization": f"Bearer {MILVUS_TOKEN}",
            "Content-Type": "application/json",
        }

        query_data = {
            "collectionName": COLLECTION_NAME,
            "filter": f"primary_key == {text_hash}",
            "outputFields": ["primary_key"],
        }

        response = requests.post(query_url, json=query_data, headers=headers)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") and len(result["data"]) > 0:
                return {"message": "Document already exists", "id": text_hash}

        # Get embedding
        embedding = await get_embedding(request.text)
        if not embedding:
            raise HTTPException(status_code=500, detail="Failed to generate embedding")

        json_metadata = json.loads(request.metadata)
        print(json_metadata)
        print(text_hash)

        # Insert into Zilliz using HTTP API
        insert_url = f"{MILVUS_URI}/v2/vectordb/entities/upsert"
        insert_data = {
            "collectionName": COLLECTION_NAME,
            "data": {
                "id": text_hash,
                "channel_name": json_metadata["channel_name"],
                "text": request.text,
                "vector": embedding,
                "metadata": request.metadata,
            },
        }

        response = requests.post(insert_url, json=insert_data, headers=headers)
        if response.status_code != 200:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to insert document: {response.status_code}",
            )

        return {"message": "Document added successfully", "id": text_hash}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Test Zilliz API connection
        headers = {
            "Authorization": f"Bearer {MILVUS_TOKEN}",
            "Content-Type": "application/json",
        }

        # Simple health check using list collections endpoint
        health_url = f"{MILVUS_URI}/v2/vectordb/collections/list"
        response = requests.post(health_url, headers=headers)
        zilliz_connected = response.status_code == 200
        print(zilliz_connected)
        return {"status": "healthy", "zilliz_connected": zilliz_connected}
    except Exception as e:
        return {"status": "unhealthy", "zilliz_connected": False, "error": str(e)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
