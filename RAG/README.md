# RAG Assignment Demo

This project runs a small end-to-end retrieval-augmented question-answering exercise over synthetic STTM, DRD, and data-quality documents. It is intentionally offline and uses only the Python standard library.

## Run

```powershell
python rag_demo.py
python evaluate_chunk_strategies.py
python -m unittest -v
```

`evaluate_chunk_strategies.py` compares the 200/40 and 800/0 whitespace-token chunking strategies against a source-labeled evaluation set using the offline hybrid TF-IDF retriever. It reports chunk/token budgets, Q1-Q4 source pinpointing, Q5 architectural-fact coverage, and header/boundary indicators. It does not call Databricks or measure generated LLM answer quality. Use `--output evaluation_report.md` to save the Markdown report.

## LangChain + Databricks

The LangChain implementation is in `langchain_rag.py`. It reads `spec.md` by default, keeps the `DOC_START` metadata on each LangChain `Document`, splits with `RecursiveCharacterTextSplitter`, indexes with Chroma and `DatabricksEmbeddings`, then answers through a Unity Gateway chat model using a citation-constrained prompt.

Create a Python 3.12 virtual environment and install the dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Configure Databricks authentication in the current PowerShell session. For token-based authentication:

```powershell
$env:DATABRICKS_HOST = "https://<your-workspace-host>"
$env:DATABRICKS_TOKEN = "<your-token>"
```

Then ask one question:

```powershell
python langchain_rag.py --question "What is the end-to-end ingestion latency target from Kafka commit timestamp to Delta visibility during peak settlement windows?" --doc-type STTM --sector FinOps
```

Add `--hybrid` to compare BM25 keyword retrieval plus vector retrieval against the default pure-vector mode. Both runs use the same question, filters, chunking, and final `--top-k`; hybrid uses equal-weight reciprocal-rank fusion.

```powershell
python langchain_rag.py --question "What is the end-to-end ingestion latency target from Kafka commit timestamp to Delta visibility during peak settlement windows?" --doc-type STTM --sector FinOps --hybrid
```

Run without `--question` for an interactive prompt. The LangChain app uses 600-character chunks with 100-character overlap by default, keeping the latency SLA statement together. Override these with `--chunk-size` and `--overlap`. The default chat model is the Unity Gateway service `workspace.default.meta_llama_70b`; override it with `--chat-model` if your service has a different model ID. Embeddings still use the Databricks endpoint `databricks-bge-large-en`; override it with `--embedding-endpoint` if needed. Your identity must be authorized to query both services. Credentials are read from the environment and are not stored in the repository.

The demo writes `results.md`, containing five cited answers, a small-versus-large chunking comparison, one metadata-filtered query, and a semantic-versus-hybrid exact-ID comparison.

To query a Markdown file such as `spec.md`, run:

```powershell
python rag_demo.py --file spec.md
```

That starts an interactive question prompt. For one question, add `--question "What event-time watermark is maintained for settlement events?"`. Files with `DOC_START` headers are split into separate source documents and retain their `doc_id`, `doc_type`, and `sector` metadata. You can filter with `--doc-type STTM --sector FinOps`; tune chunking with `--chunk-size 200 --overlap 40`.

## What the implementation demonstrates

- **Chunking:** overlapping whitespace-token windows. The comparison uses 80/16 and 240/48 token/overlap settings so the small corpus produces meaningfully different chunks. These are illustrative sizes, not production recommendations.
- **Vector retrieval:** normalized TF-IDF sparse vectors provide a deterministic local stand-in for an embedding index. They are not neural semantic embeddings and will not capture paraphrases as well as a foundation model.
- **Hybrid retrieval:** keyword overlap is added to vector similarity. Code-shaped identifiers are omitted from vector features so the `CUST-017` lookup makes the exact-match benefit visible.
- **Metadata:** chunks inherit `doc_type` and `sector`; retrieval applies those filters before scoring.
- **Grounding and citations:** the local answerer extracts a sentence from retrieved context and cites its source document and chunk. It abstains when no evidence sentence overlaps the question. This is an extractive demo, not an LLM.
- **Evaluation:** Recall@3 and mean reciprocal rank (MRR) use the expected source document for the four answerable questions; the unsupported fifth question checks abstention.

## How to make it production-like

Replace `TfidfIndex.semantic_scores` with embeddings from your approved model endpoint, persist chunk vectors in a vector database, and replace `_best_evidence_sentence` with an LLM call. Keep the metadata filters and citation IDs in the prompt/context contract. Add a retrieval evaluation set with expected chunk IDs, not only expected document IDs, and measure answer groundedness separately from retrieval relevance. Do not put workspace credentials in source files; use the platform's secret manager/environment configuration.

The source corpus is synthetic and for learning only; it contains no internal business data.