# Databricks notebook source
# MAGIC %sql
# MAGIC CREATE SCHEMA IF NOT EXISTS workspace.rag_lab;
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS workspace.rag_lab.kb_docs (
# MAGIC   doc_id STRING NOT NULL,
# MAGIC   market STRING,
# MAGIC   category STRING,
# MAGIC   content STRING,
# MAGIC   CONSTRAINT kb_docs_pk PRIMARY KEY (doc_id)
# MAGIC )
# MAGIC TBLPROPERTIES (delta.enableChangeDataFeed = true);
# MAGIC
# MAGIC INSERT INTO workspace.rag_lab.kb_docs VALUES
# MAGIC   ('doc_01', 'US', 'Billing', 'Invoices are issued on the first business day of each month and are due within 30 days.'),
# MAGIC   ('doc_02', 'EU', 'Privacy', 'Data subject deletion requests under GDPR must be fulfilled within one calendar month.'),
# MAGIC   ('doc_03', 'US', 'Returns', 'Hardware returns are accepted within 14 days of delivery if the seal is unbroken.'),
# MAGIC   ('doc_04', 'APAC', 'Security', 'Multi-factor authentication is mandatory for all production workspace logins.'),
# MAGIC   ('doc_05', 'US', 'Billing', 'Annual plan subscribers receive two months free compared to monthly billing.');

# COMMAND ----------

# MAGIC %pip install databricks-vectorsearch
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

import time
from databricks.vector_search.client import VectorSearchClient

vsc = VectorSearchClient(disable_notice=True)

endpoint_name = "rag_lab_vs_endpoint"
index_name = "workspace.rag_lab.kb_docs_sync_idx"
source_table = "workspace.rag_lab.kb_docs"
embedding_model = "databricks-bge-large-en"  

# COMMAND ----------

# 1. Create endpoint if it does not exist
existing_endpoints = [ep["name"] for ep in (vsc.list_endpoints().get("endpoints") or [])]
if endpoint_name not in existing_endpoints:
    vsc.create_endpoint(name=endpoint_name, endpoint_type="STANDARD")

# Wait for endpoint to become ONLINE
while True:
    ep_info = vsc.get_endpoint(endpoint_name)
    state = (ep_info.get("endpoint_status") or {}).get("state")
    if state == "ONLINE":
        break
    time.sleep(10)

# 2. Create Delta Sync Index with Databricks-managed embeddings
vsc.create_delta_sync_index(
    endpoint_name=endpoint_name,
    index_name=index_name,
    source_table_name=source_table,
    pipeline_type="TRIGGERED",
    primary_key="doc_id",
    embedding_source_column="content",
    embedding_model_endpoint_name=embedding_model,
)

# Wait for index to finish initial sync
idx = vsc.get_index(endpoint_name=endpoint_name, index_name=index_name)
idx.wait_until_ready()

# COMMAND ----------

# Run a basic Similarity Search

idx = vsc.get_index(endpoint_name=endpoint_name, index_name=index_name)
idx.wait_until_ready()

results = idx.similarity_search(
    query_text="When do I have to pay my monthly invoice?",
    columns=["doc_id", "market", "category", "content"],
    num_results=3,
)
for row in results["result"]["data_array"]:
    print(row)

# COMMAND ----------

import time

unique_doc_id = "doc_freshness_test_99"
unique_phrase = "Zephyr-99 credit memos are issued within 48 hours of dispute approval."

# Step 1: Insert new row and start timer
t0 = time.perf_counter()
spark.sql(f"""
    INSERT INTO workspace.rag_lab.kb_docs VALUES
      ('{unique_doc_id}', 'US', 'Billing', '{unique_phrase}')
""")
print(f"Row inserted at t+{time.perf_counter() - t0:.2f}s")

# Step 2: Trigger sync and wait until ready
idx.sync()
idx.wait_until_ready()
t1 = time.perf_counter()
print(f"Index sync reported ready at t+{t1 - t0:.2f}s")

# Step 3: Poll until retrievable
found = False
while time.perf_counter() - t0 < 180:
    res = idx.similarity_search(
        query_text="Zephyr-99 credit memo dispute approval",
        columns=["doc_id", "content"],
        num_results=5,
    )
    ids = [r[0] for r in res["result"]["data_array"]]
    if unique_doc_id in ids:
        t2 = time.perf_counter()
        found = True
        print(f"Retrievable at t+{t2 - t0:.2f}s (post-sync lag: {t2 - t1:.2f}s)")
        break
    time.sleep(2)

if not found:
    print("Row not yet returned within timeout window.")

# COMMAND ----------

filtered_results = idx.similarity_search(
    query_text="What is the policy on billing and refunds?",
    columns=["doc_id", "market", "category", "content"],
    filters={"market": "US", "category": "Billing"},
    num_results=5,
)

for row in filtered_results["result"]["data_array"]:
    print(row)

# COMMAND ----------

from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
EMBEDDING_ENDPOINT = "databricks-bge-large-en"  # Replace if your workspace uses a different endpoint

def compute_embeddings_fn(texts: list[str]) -> list[list[float]]:
    resp = w.serving_endpoints.query(name=EMBEDDING_ENDPOINT, input=texts)
    # Standard OpenAI/Databricks embeddings response format: resp.data[i].embedding
    return [item.embedding for item in resp.data]

# COMMAND ----------

# Check embedding dimension from your embedding model endpoint first (e.g., 1024 for bge-large-en)
sample_emb = idx.similarity_search(
    query_text="sample",
    columns=["doc_id"],
    num_results=1,
)
# Example: suppose your embedding model outputs dimension = 1024
embedding_dim = 1024
direct_index_name = "workspace.rag_lab.kb_docs_direct_idx1"

vsc.create_direct_access_index(
    endpoint_name=endpoint_name,
    index_name=direct_index_name,
    primary_key="doc_id",
    embedding_dimension=embedding_dim,
    embedding_vector_column="embedding",
    schema={
        "doc_id": "string",
        "market": "string",
        "category": "string",
        "content": "string",
        "embedding": "array<float>",
    },
)

idx_direct = vsc.get_index(endpoint_name=endpoint_name, index_name=direct_index_name)
idx_direct.wait_until_ready()

# Compute embeddings outside/explicitly and upsert directly
# Replace `compute_embeddings_fn(texts)` with your external or serving client call
texts = [
    "Invoices are issued on the first business day of each month and are due within 30 days.",
    "Data subject deletion requests under GDPR must be fulfilled within one calendar month.",
]
vectors = compute_embeddings_fn(texts)  # list[list[float]] of length `embedding_dim`

idx_direct.upsert([
    {
        "doc_id": "doc_01",
        "market": "US",
        "category": "Billing",
        "content": texts[0],
        "embedding": vectors[0],
    },
    {
        "doc_id": "doc_02",
        "market": "EU",
        "category": "Privacy",
        "content": texts[1],
        "embedding": vectors[1],
    },
])

# Query Direct Vector Access Index using a query vector
query_vec = compute_embeddings_fn(["When do I have to pay my monthly invoice?"])[0]
direct_hits = idx_direct.similarity_search(
    query_vector=query_vec,
    columns=["doc_id", "market", "content"],
    num_results=3,
)
for row in direct_hits["result"]["data_array"]:
    print(row)

# COMMAND ----------

query = "What is the return and refund policy?"

res_k3 = idx.similarity_search(
    query_text=query,
    columns=["doc_id", "category", "content"],
    num_results=3,
)
res_k15 = idx.similarity_search(
    query_text=query,
    columns=["doc_id", "category", "content"],
    num_results=15,
)

print("--- TOP K = 3 ---")
for rank, row in enumerate(res_k3["result"]["data_array"], 1):
    print(f"{rank}. {row}")

print("\n--- TOP K = 15 ---")
for rank, row in enumerate(res_k15["result"]["data_array"], 1):
    print(f"{rank}. {row}")

# COMMAND ----------

