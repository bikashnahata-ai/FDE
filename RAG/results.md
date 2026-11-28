# RAG Assignment Results

Dataset: synthetic customer STTM/DRD reference documents.
Vector representation: local TF-IDF sparse vectors (offline proxy, not neural embeddings).

## Chunking comparison

| Strategy | Chunk size / overlap (whitespace tokens) | Chunks | Recall@3 | MRR | Unsupported abstained |
|---|---:|---:|---:|---:|---:|
| Small | 80 / 16 | 10 | 1.00 | 1.00 | 1/1 |
| Large | 240 / 48 | 4 | 1.00 | 1.00 | 1/1 |

## Five test questions

**Q:** What target field does mapping CUST-017 populate?
**A:** Mapping CUST-017 maps source field crm.customer_id to target field customer.customer_id.
**Citation:** `customer_sttm`, `customer_sttm-chunk-01`

**Q:** At what time is the customer dataset refreshed?
**A:** The customer master dataset is refreshed daily at 02:00 UTC.
**Citation:** `customer_drd`, `customer_drd-chunk-01`

**Q:** Which values are allowed for customer account status?
**A:** Allowed account status values are ACTIVE, SUSPENDED, and CLOSED.
**Citation:** `customer_sttm`, `customer_sttm-chunk-02`

**Q:** How is the customer email field protected?
**A:** Email addresses are classified as confidential personal information and are masked in non-production environments.
**Citation:** `customer_drd`, `customer_drd-chunk-01`

**Q:** What was the company's 2024 global revenue?
**A:** I could not find evidence for that in the source documents.
**Citation:** none

## Metadata-filtered retrieval

Filter: `doc_type=DRD`, `sector=Retail`. Answer: The customer master dataset is refreshed daily at 02:00 UTC.
Citation: `customer_drd` / `customer_drd-chunk-01`

## Hybrid retrieval: exact identifier

Query: `CUST-044`
Semantic top-1: `customer_sttm` / `customer_sttm-chunk-01`
Hybrid top-1: `customer_sttm` / `customer_sttm-chunk-02`

The vector representation intentionally omits code-shaped IDs; keyword matching preserves exact identifier lookup.

## Chunking note

Both strategies tie on Recall@3 and MRR for this five-question sample, so the measurements do not establish a winner. The smaller strategy is a reasonable fit for precise field-level lookups because it keeps mapping rows more isolated; the larger strategy carries more surrounding context and uses fewer chunks. Use a larger, chunk-level labeled evaluation set before choosing for production.
