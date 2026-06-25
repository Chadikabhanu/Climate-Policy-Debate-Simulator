import json
import os
from pathlib import Path
from typing import List, Dict, Any
import math
import re
from collections import Counter

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover - optional dependency
    SentenceTransformer = None

try:
    import chromadb
except ImportError:  # pragma: no cover - optional dependency
    chromadb = None


class _FallbackEmbedder:
    """Small local embedder used when sentence-transformers is unavailable."""

    def encode(self, texts, convert_to_numpy: bool = False):
        vectors = [self._vectorize(text) for text in texts]
        return vectors

    def _vectorize(self, text: str) -> list[float]:
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        counts = Counter(tokens)
        return [
            float(counts.get("climate", 0)),
            float(counts.get("carbon", 0)),
            float(counts.get("energy", 0)),
            float(counts.get("renewable", 0)),
            float(counts.get("trade", 0)),
            float(counts.get("industry", 0)),
            float(len(tokens)),
        ]


class _FallbackCollection:
    """Minimal in-memory similarity store used when chromadb is unavailable."""

    def __init__(self):
        self._items = []

    def add(self, ids, embeddings, documents, metadatas):
        for item_id, embedding, document, metadata in zip(ids, embeddings, documents, metadatas):
            self._items.append(
                {
                    "id": item_id,
                    "embedding": embedding,
                    "document": document,
                    "metadata": metadata,
                }
            )

    def query(self, query_embeddings, where, n_results):
        matches = []
        query_embedding = query_embeddings[0]
        for item in self._items:
            if all(item["metadata"].get(key) == value for key, value in where.items()):
                score = self._cosine_similarity(query_embedding, item["embedding"])
                matches.append((score, item["document"]))

        matches.sort(key=lambda pair: pair[0], reverse=True)
        return {"documents": [[document for _, document in matches[:n_results]]]} 

    def _cosine_similarity(self, left, right):
        dot_product = sum(l * r for l, r in zip(left, right))
        left_norm = math.sqrt(sum(value * value for value in left))
        right_norm = math.sqrt(sum(value * value for value in right))
        if not left_norm or not right_norm:
            return 0.0
        return dot_product / (left_norm * right_norm)


class RAGService:
    """Retrieval-Augmented Generation service for policy documents."""
    
    def __init__(self, policies_dir: str = "data/policies"):
        """Initialize the RAG service with policy documents."""
        self.policies_dir = policies_dir
        self.policies = {}

        self.embedder = self._create_embedder()

        if chromadb is not None:
            # Initialize ChromaDB with ephemeral storage when available.
            self.client = chromadb.Client()
            self.collection = self.client.get_or_create_collection(
                name="policies",
                metadata={"hnsw:space": "cosine"}
            )
        else:
            self.client = None
            self.collection = _FallbackCollection()
        
        # Load all policy documents
        self._load_policies()
    
    def _load_policies(self) -> None:
        """Load policy documents from the data directory."""
        if not os.path.exists(self.policies_dir):
            raise FileNotFoundError(f"Policies directory not found: {self.policies_dir}")
        
        countries = ["usa", "eu", "china"]
        
        for country in countries:
            policy_file = os.path.join(self.policies_dir, f"{country}_policy.json")
            if not os.path.exists(policy_file):
                raise FileNotFoundError(f"Policy file not found: {policy_file}")
            
            with open(policy_file, "r") as f:
                policy_data = json.load(f)
                self.policies[country] = policy_data
                self._index_policy(country, policy_data)
    
    def _index_policy(self, country: str, policy_data: Dict[str, Any]) -> None:
        """Index a policy document into the vector store."""
        texts = []
        metadatas = []
        ids = []
        
        # Index key positions
        for i, position in enumerate(policy_data.get("key_positions", [])):
            texts.append(position)
            metadatas.append({"country": country, "type": "key_position"})
            ids.append(f"{country}_position_{i}")
        
        # Index red lines
        for i, red_line in enumerate(policy_data.get("red_lines", [])):
            texts.append(red_line)
            metadatas.append({"country": country, "type": "red_line"})
            ids.append(f"{country}_redline_{i}")
        
        # Add to collection
        if texts:
            embeddings = self._encode_texts(texts)
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas
            )
    
    def retrieve(self, query: str, country: str, top_k: int = 3) -> List[str]:
        """Retrieve relevant policy points for a given query and country."""
        query_embedding = self._encode_texts([query])
        
        results = self.collection.query(
            query_embeddings=query_embedding,
            where={"country": country},
            n_results=top_k
        )
        
        # Extract documents from results
        if results and results["documents"] and len(results["documents"]) > 0:
            return results["documents"][0]
        return []

    def _encode_texts(self, texts: List[str]) -> List[List[float]]:
        embeddings = self.embedder.encode(texts)
        if hasattr(embeddings, "tolist"):
            embeddings = embeddings.tolist()
        return embeddings

    def _create_embedder(self):
        if SentenceTransformer is None:
            return _FallbackEmbedder()

        try:
            return SentenceTransformer("all-MiniLM-L6-v2")
        except Exception:
            return _FallbackEmbedder()
    
    def get_policy(self, country: str) -> Dict[str, Any]:
        """Retrieve the full policy document for a country."""
        country_lower = country.lower()
        if country_lower not in self.policies:
            raise ValueError(f"Policy not found for country: {country}")
        return self.policies[country_lower]
