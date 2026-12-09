# Vector Search & Semantic Retrieval

Exploration and experimentation with vector search patterns, semantic similarity, and retrieval techniques for building effective RAG (Retrieval-Augmented Generation) systems.

## Overview

This module contains experimental code exploring vector search approaches, embedding strategies, and semantic retrieval patterns. It serves as a testbed for different vector search techniques that can be integrated into production RAG systems.

## Project Structure

```
vector_search/
├── Rag Lab Vector Search  ....py  # Main vector search experiments
└── README.md                      # This file
```

## Files

### Rag Lab Vector Search  ....py

Comprehensive vector search implementation exploring:
- Embedding generation and normalization
- Vector similarity metrics
- Dense and sparse retrieval
- Semantic search patterns
- Performance evaluation
- Integration patterns for RAG

**Key Components:**
- Embedding utilities (various embedding models)
- Similarity functions (cosine, euclidean, dot product)
- Vector database connectors
- Retrieval evaluation metrics
- Benchmark implementations

## Concepts & Techniques

### Vector Representations

#### Dense Embeddings
```python
# Generate dense embeddings from text
embeddings = embedding_model.embed(documents)
# Shape: (n_documents, embedding_dim)
```

**Characteristics:**
- Continuous vector space
- Semantic meaning captured
- Neural network-based
- High-dimensional (768-1536 dims typical)
- Smooth similarity landscape

**Models:**
- Sentence Transformers (all-MiniLM, all-mpnet)
- Databricks BGE embeddings
- OpenAI embeddings
- Cohere embeddings
- Llama 2 embeddings

#### Sparse Embeddings
```python
# BM25 sparse vector representation
sparse_vec = bm25.vectorizer.transform(document)
# High-dimensional, mostly zeros
```

**Characteristics:**
- Interpretable dimensions (token presence)
- Exact term matching
- Efficient for keyword search
- TF-IDF, BM25 based
- Sparse matrix format

### Similarity Metrics

#### Cosine Similarity
```python
# Most common for normalized embeddings
similarity = dot_product(norm_vec1, norm_vec2)
# Range: [-1, 1], typically [0, 1] for embeddings
```

**Use When:**
- Comparing normalized embeddings
- Direction of vectors matters most
- Fast computation needed
- Standard in NLP tasks

**Advantages:**
- Magnitude-invariant
- Computationally efficient
- Geometrically intuitive

#### Euclidean Distance
```python
# L2 distance
distance = sqrt(sum((v1[i] - v2[i])^2))
similarity = 1 / (1 + distance)  # Convert to similarity
```

**Use When:**
- Absolute distance matters
- Clustering is involved
- Space structure important

**Advantages:**
- Geometric interpretation
- Good for spatial analysis
- Useful for k-NN

#### Dot Product
```python
# Inner product, fastest for dense vectors
similarity = sum(v1[i] * v2[i])
```

**Use When:**
- Vectors already normalized
- Maximum speed needed
- Working with specific embeddings

**Advantages:**
- Fastest computation
- Hardware-optimized
- Used in production systems

### Retrieval Patterns

#### Dense-Only Retrieval
```python
# Pure semantic similarity
1. Embed query
2. Compute similarity to all documents
3. Return top-k
```

**Pros:**
- Captures semantic meaning
- Paraphrases handled well
- Single-stage retrieval

**Cons:**
- May miss exact terms
- Requires large embedding model
- Higher computational cost

#### Sparse-Only Retrieval (BM25)
```python
# Keyword matching with TF-IDF weighting
1. Tokenize query
2. Compute BM25 scores
3. Return top-k
```

**Pros:**
- Fast computation
- Exact term matching
- Interpretable
- Low resource usage

**Cons:**
- Misses semantic relationships
- Requires exact keywords
- Paraphrases fail

#### Hybrid Retrieval
```python
# Combine dense and sparse
1. Run both retrievers
2. Combine using RRF (Reciprocal Rank Fusion)
3. Return top-k
```

**Pros:**
- Best of both worlds
- Semantic + keyword matching
- Robust to various queries

**Cons:**
- More complex
- Higher latency
- Requires tuning

**Reciprocal Rank Fusion (RRF):**
```python
rrf_score = sum(1 / (k + rank_i))
# k: constant (typically 60)
# rank_i: rank from each retriever
```

### Performance Considerations

#### Query Latency
- Dense retrieval: 50-500ms (depends on embedding model)
- Sparse retrieval: 10-50ms (BM25)
- Hybrid: 100-600ms (both + fusion)

#### Memory Usage
- Dense vectors: n_docs × embedding_dim × 4 bytes (float32)
- Sparse vectors: sparse matrix format, varies
- Indices: B-Tree, HNSW, or similar structures

#### Accuracy Metrics
- **Recall@k**: Fraction of relevant docs in top-k
- **Mean Reciprocal Rank (MRR)**: Average inverse rank of first relevant
- **NDCG**: Normalized discounted cumulative gain
- **Precision@k**: Fraction of top-k that are relevant

## Implementation Patterns

### Basic Vector Search

```python
# 1. Embedding preparation
embeddings = embedding_model.embed_documents(docs)

# 2. Vector normalization (for cosine similarity)
normalized = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)

# 3. Query embedding
query_emb = embedding_model.embed_query(query)
query_norm = query_emb / np.linalg.norm(query_emb)

# 4. Similarity computation
similarities = normalized @ query_norm  # Batch dot product

# 5. Retrieve top-k
top_k_indices = np.argsort(similarities)[-k:][::-1]
results = [docs[i] for i in top_k_indices]
```

### Hybrid Search with RRF

```python
# Dense retrieval
dense_results = dense_index.search(query_emb, k=10)
dense_ranked = {doc_id: rank for rank, doc_id in enumerate(dense_results)}

# Sparse retrieval
sparse_results = bm25_index.search(query, k=10)
sparse_ranked = {doc_id: rank for rank, doc_id in enumerate(sparse_results)}

# RRF fusion
def rrf_score(doc_id, k=60):
    dense_rank = dense_ranked.get(doc_id, 10001)
    sparse_rank = sparse_ranked.get(doc_id, 10001)
    return 1/(k+dense_rank) + 1/(k+sparse_rank)

final_ranked = sorted(all_docs, key=lambda d: rrf_score(d), reverse=True)
```

### Metadata Filtering

```python
# Pre-filter by metadata
candidates = [doc for doc in docs 
              if doc['metadata']['doc_type'] == 'technical']

# Embed and search
embeddings = embedding_model.embed_documents([doc['text'] for doc in candidates])
# ... similarity search ...
```

## Optimization Strategies

### 1. Vector Dimensionality Reduction
- Use smaller embedding models (768 dims vs 1536)
- Apply PCA or other dimensionality reduction
- Trade-off: Speed gained vs. quality lost

### 2. Approximate Nearest Neighbor (ANN)
- HNSW (Hierarchical Navigable Small World)
- IVF (Inverted File Index)
- Product Quantization
- Sub-linear search time instead of linear

### 3. Quantization
```python
# int8 quantization
quantized = (embeddings * 127).astype(np.int8)
# Save 4x memory, slightly reduced accuracy
```

### 4. Caching
- Cache frequent query embeddings
- Pre-compute similarities for common questions
- LRU cache for embedding lookups

### 5. Indexing
- Use vector databases (Chroma, Weaviate, Milvus)
- Build tree-based indices
- Partition data into shards

## Integration with RAG

### RAG Pipeline
```
Query
  ↓
[Dense Embedding] [BM25 Tokenization]
       ↓                   ↓
  [Search Index]    [Search Index]
       ↓                   ↓
   [Retrieve]         [Retrieve]
       ↓                   ↓
    (RRF Fusion)
       ↓
  [Top Documents]
       ↓
  [LLM Context]
       ↓
  [Generated Answer]
```

### Code Integration
```python
# 1. Initialize retrievers
dense_retriever = DenseRetriever(embedding_model, index)
sparse_retriever = SparseRetriever(bm25_model, index)

# 2. Retrieve documents
dense_docs = dense_retriever.retrieve(query, k=10)
sparse_docs = sparse_retriever.retrieve(query, k=10)

# 3. Combine with RRF
combined_docs = hybrid_retrieve(dense_docs, sparse_docs, k=5)

# 4. Pass to LLM
context = "\n".join([doc['text'] for doc in combined_docs])
response = llm.generate(query, context=context)
```

## Evaluation

### Setting Up Evaluation

```python
# Create evaluation set
eval_set = [
    {
        "query": "What is vector search?",
        "relevant_docs": [doc_id_1, doc_id_2],
        "metadata": {"difficulty": "easy"}
    },
    # ... more queries
]
```

### Computing Metrics

```python
def recall_at_k(retrieved, relevant, k):
    """Fraction of relevant docs in top-k retrieved"""
    return len(set(retrieved[:k]) & set(relevant)) / len(relevant)

def mrr(retrieved, relevant):
    """Mean reciprocal rank of first relevant doc"""
    for rank, doc in enumerate(retrieved):
        if doc in relevant:
            return 1 / (rank + 1)
    return 0.0
```

### Benchmarking

```python
# Compare retrievers
results = {}
for retriever_name in ['dense', 'sparse', 'hybrid']:
    recalls = []
    mrrs = []
    
    for query_set in eval_set:
        retrieved = retriever.retrieve(query_set['query'], k=10)
        recalls.append(recall_at_k(retrieved, query_set['relevant_docs'], 10))
        mrrs.append(mrr(retrieved, query_set['relevant_docs']))
    
    results[retriever_name] = {
        'avg_recall': np.mean(recalls),
        'avg_mrr': np.mean(mrrs)
    }
```

## Best Practices

### 1. Embedding Selection
- Choose model based on domain (general, code, scientific, etc.)
- Consider model size vs. speed tradeoff
- Test on domain-specific evaluation set
- Keep embeddings consistent

### 2. Query Processing
- Normalize query text (lowercase, punctuation)
- Handle special characters
- Consider query expansion for short queries
- Keep query preprocessing consistent

### 3. Retrieval Tuning
- Adjust k based on downstream LLM context window
- Use metadata filtering when available
- Balance recall vs. latency
- Monitor retrieval quality over time

### 4. Reranking
```python
# Simple reranking with LLM
retrieved = retriever.retrieve(query, k=20)
reranked = reranker.rank(query, retrieved)
final_docs = reranked[:k]
```

### 5. Fallback Strategies
- Try hybrid if dense fails
- Increase k if recall low
- Use semantic vs. keyword toggle
- Provide manual override

## Common Use Cases

### Document Search
- FAQ retrieval
- Policy lookup
- Technical documentation
- Contract search

### Code Search
- Codebase navigation
- Example finding
- Bug detection
- API documentation

### Product Search
- E-commerce
- Catalog search
- Recommendation
- Cross-sell/upsell

### Support & Knowledge Base
- Ticket routing
- FAQ matching
- Solution recommendation
- Knowledge discovery

## Related Projects

- **RAG Module** (`../RAG/`) - Full RAG implementation with vector search
- **SQL Agent** (`../unfamiliar_codebase/`) - SQL generation and execution
- **Retail Genie** (`../retail_genie_app/`) - Analytics dashboard

## Learning Resources

- [Databricks Vector Search Docs](https://docs.databricks.com/en/generative-ai/vector-search/index.html)
- [LangChain Retrievers](https://docs.langchain.com/docs/modules/data_connection/retrievers/)
- [Chroma Vector Database](https://docs.trychroma.com/)
- [Understanding Embeddings](https://www.deeplearning.ai/)
- [Vector Similarity Metrics](https://en.wikipedia.org/wiki/Cosine_similarity)

## Troubleshooting

### Poor Retrieval Quality
1. Evaluate on domain-specific test set
2. Try hybrid retrieval
3. Adjust embedding model
4. Increase k to get more candidates
5. Add metadata filtering
6. Use reranking

### High Latency
1. Use ANN indices (HNSW)
2. Reduce embedding dimensionality
3. Try sparse retrieval only
4. Add caching layer
5. Use async retrieval
6. Consider batch queries

### Memory Issues
1. Use quantization
2. Reduce embedding model size
3. Use sparse vectors
4. Shard vector database
5. Stream results instead of loading all

---

**Technology Stack**: Vector embeddings, semantic search, similarity metrics  
**Key Libraries**: numpy, sentence-transformers, rank-bm25, chroma  
**Last Updated**: 2026-12-09
