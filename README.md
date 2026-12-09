# FDE - Full Stack Data Engineering Learning Repository

A comprehensive learning repository showcasing modern data engineering, AI/ML, and agent-based systems. This project contains multiple end-to-end implementations demonstrating best practices in conversational analytics, retrieval-augmented generation (RAG), agentic AI, and data processing.

## 📋 Repository Overview

This repository is organized into functional modules, each demonstrating a specific data engineering or AI/ML pattern:

| Module | Purpose | Technologies |
|--------|---------|---------------|
| **[Genie/](#genie)** | Conversational analytics with Databricks Genie | Python, Databricks, REST API |
| **[RAG/](#rag)** | Retrieval-Augmented Generation implementation | Python, LangChain, Chroma, Databricks |
| **[retail_genie_app/](#retail_genie_app)** | Interactive retail analytics dashboard | Streamlit, Databricks SQL, Genie API |
| **[unfamiliar_codebase/](#unfamiliar_codebase)** | LangGraph-based SQL data agent | Python, LangGraph, MySQL, LLMs |
| **[databricks_agent_creation/](#databricks_agent_creation)** | Databricks Mosaic AI Agent Framework tutorials | Jupyter, Databricks, Tool-calling agents |
| **[vector_search/](#vector_search)** | Vector search and semantic retrieval experiments | Python, Vector embeddings |
| **[get_schema.py](#get_schemapy)** | Databricks schema introspection utility | Python, Databricks SQL |
| **[mappings/](#mappings)** | STTM (Source-to-Target Mapping) reference files | Excel, Data transformation |

---

## 🗂️ Module Details

### Genie/

**Databricks Genie Chat Interface**

A Python 3.10+ example that implements a conversational interface to Databricks Genie spaces. This module sends natural language questions to Genie and maintains conversation context for multi-turn interactions.

#### Files:
- `genie_chat.py` - Main chat client
- `test_genie_chat.py` - Unit tests
- `README.md` - Detailed setup and usage

#### Key Features:
- Multi-turn conversation memory
- Text and SQL result handling
- Polling-based result retrieval
- Message and error handling with detailed reporting

#### Quick Start:
```powershell
python -m pip install requests
$env:DATABRICKS_HOST = "https://your-workspace.cloud.databricks.com"
$env:DATABRICKS_TOKEN = "your-token"
$env:GENIE_SPACE_ID = "your-space-id"
python .\genie_chat.py
```

**Example Questions:**
- "What are total weekly sales by market for the latest week?"
- "Break those same results down by store format."

---

### RAG/

**Retrieval-Augmented Generation (RAG) System**

A comprehensive RAG implementation demonstrating offline and Databricks-integrated approaches for question-answering over structured documents. Features hybrid retrieval (keyword + semantic), metadata filtering, and citation grounding.

#### Files:
- `rag_demo.py` - Offline demonstrator with TF-IDF retrieval
- `langchain_rag.py` - LangChain + Databricks integration
- `evaluate_chunk_strategies.py` - Chunking strategy comparison
- `test_*.py` - Comprehensive test suite
- `spec.md` - Synthetic source documents (STTM, DRD, data-quality)
- `documents.json` - Document metadata
- `requirements.txt` - Dependencies

#### Key Features:
- **Chunking:** Overlapping whitespace-token windows (configurable sizes)
- **Vector Retrieval:** Deterministic TF-IDF vectors (local) or Databricks embeddings
- **Hybrid Retrieval:** Keyword overlap + vector similarity with reciprocal-rank fusion
- **Metadata Filtering:** `doc_type` and `sector` on retrieval
- **Citations:** Source document and chunk tracking
- **Evaluation:** Recall@3, MRR (Mean Reciprocal Rank)

#### Quick Start (Offline):
```powershell
python rag_demo.py
python evaluate_chunk_strategies.py
python -m unittest -v
```

#### Quick Start (Databricks):
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

$env:DATABRICKS_HOST = "https://<your-workspace-host>"
$env:DATABRICKS_TOKEN = "<your-token>"

python langchain_rag.py --question "What is the end-to-end ingestion latency target from Kafka commit timestamp to Delta visibility during peak settlement windows?" --doc-type STTM --sector FinOps
```

#### Advanced Options:
- `--hybrid` - Compare BM25 keyword + vector retrieval
- `--chunk-size 600 --overlap 100` - Customize chunking (default shown)
- `--chat-model <model-id>` - Override chat model
- `--embedding-endpoint <endpoint>` - Override embeddings

---

### retail_genie_app/

**Interactive Retail Analytics Dashboard**

A Streamlit-based application for real-time retail market performance analysis and conversational queries using Databricks Genie integration.

#### Files:
- `app.py` - Streamlit dashboard
- `app.yaml` - Databricks Apps configuration
- `requirements.txt` - Dependencies (Streamlit, Databricks SDK)

#### Features:
- Real-time SQL query execution via Databricks SQL Warehouse
- Genie space integration for conversational analytics
- Model serving endpoint integration
- Environment-based configuration

#### Environment Variables:
```
CATALOG_NAME = "workspace"
SCHEMA_NAME = "default"
SQL_WAREHOUSE_ID = "6e720cb4cc81d4b0"
GENIE_SPACE_ID = "01f1ea12a1b81370b14dfefb2ddd2fc1"
MODEL_SERVING_ENDPOINT = "databricks-qwen35-122b-a10b"
```

#### Run:
```powershell
streamlit run app.py
```

---

### unfamiliar_codebase/

**Natural Language SQL Data Agent (LangGraph)**

A production-grade agent that translates natural language questions into safe, read-only MySQL `SELECT` queries, executes them, and summarizes results using LLMs.

#### Files:
- **src/**
  - `app.py` - CLI entry point and main orchestration
  - `config.py` - Configuration and environment setup
  - `llm_client.py` - LLM integration (Tiger AI, OpenAI, Anthropic)
  - `sql_tools.py` - SQL validation, generation, and execution
  - `memory.py` - Conversation memory management
  - `safety.py` - SQL safety validation
  - `user_profile.py` - User information management
  - `date_range.py` - Date range parsing utilities
  - `graph.py` - LangGraph workflow orchestration
  - `tiger_gateway_client.py` - Tiger Analytics gateway client

- **database/**
  - `mysql_schema.sql` - Retail database schema (5 tables)
  - `load_data.py` - CSV data loader
  - `schema_reference.md` - Schema documentation

- **tests/** - pytest test suite (10 test cases, 8 passing)
- **data/** - Sample CSV files (customers, products, sales, returns, stores)
- **outputs/** - Test results and validation logs
- **evidence/** - Architecture diagrams and human review notes

#### Retail Database Schema:
```
customers (10,000 rows)
├── customer_id, segment, region, lifetime_value, signup_date

products (1,000 rows)
├── product_id, category, subcategory, unit_price, stock_level

sales_transactions (50,000 rows)
├── transaction_id, customer_id, product_id, store_id, 
├── quantity, unit_price, total_sale, transaction_date

stores (100 rows)
├── store_id, format (supermarket/convenience/hypermarket), 
├── location, region, annual_revenue

returns (2,500 rows)
├── return_id, transaction_id, return_reason, return_date, 
├── return_amount, restocking_fee
```

#### LangGraph Flow:
```
generate_sql → execute_sql → summarize → memory update
```

#### Setup:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# Configure .env file with:
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=retail_agent_assignment

LLM_PROVIDER=tiger
TIGER_AI_GATEWAY_URL=https://api.ai-gateway.tigeranalytics.com/v1/chat/completions
TIGER_AI_GATEWAY_API_KEY=your_api_key
TIGER_AI_GATEWAY_MODEL=your_model

# Create database
Get-Content .\database\mysql_schema.sql | mysql -u root -p

# Load data
python .\database\load_data.py
```

#### Run:
```powershell
# Single question
python -m src.app "What are the top five products by revenue?"

# Interactive mode
python -m src.app

# Run tests
pytest tests/ -v
```

#### Example Questions:
- How many stores are in each region?
- What are the top five products by revenue?
- How many returns occurred by return reason?
- Which customer segment generated the most sales?
- What were total sales by channel?

---

### databricks_agent_creation/

**Databricks Mosaic AI Agent Framework Tutorials**

A collection of Jupyter notebooks demonstrating the Databricks Mosaic AI Agent Framework for building tool-calling agents.

#### Notebooks:
1. **First tool-calling agent.ipynb** - Introduction to basic tool-calling agent patterns
2. **Multi-tool composition.ipynb** - Combining multiple tools in a single agent
3. **Evaluation before trust.ipynb** - Testing and validating agent behavior
4. **Tracing and root-cause.ipynb** - Debugging and monitoring agent execution
5. **Deployment and monitoring.ipynb** - Production deployment patterns

#### Key Topics:
- Tool definition and registration
- Agent orchestration with LangGraph
- Multi-step reasoning chains
- Error handling and retries
- Evaluation frameworks
- Deployment best practices

---

### vector_search/

**Vector Search and Semantic Retrieval Experiments**

Exploration of vector search patterns and semantic similarity approaches for RAG systems.

#### Files:
- `Rag Lab Vector Search  ....py` - Vector search implementation and experiments

#### Focus Areas:
- Embedding generation
- Vector similarity scoring
- Semantic search patterns
- Performance evaluation

---

### get_schema.py

**Databricks Schema Introspection Utility**

Standalone utility to programmatically retrieve and display table schemas from a Databricks workspace using the Python SQL connector.

#### Usage:
```python
from databricks import sql
import os

host = 'your-workspace.azuredatabricks.net'
token = os.environ.get('DATABRICKS_TOKEN')

with sql.connect(
    server_hostname=host,
    http_path='/sql/1.0/warehouses/warehouse_id',
    auth_type='pat',
    token=token
) as conn:
    cursor = conn.cursor()
    cursor.execute('DESCRIBE your_table')
    # Inspect schema...
```

---

### mappings/

**Data Transformation Reference Files**

Contains mapping specifications and reference documents for data transformation pipelines.

#### Files:
- `xtnproductionplatform.xlsx` - STTM (Source-to-Target Mapping) reference

---

## 🔧 Installation & Setup

### Prerequisites
- Python 3.10+ (Python 3.12 recommended for some modules)
- PowerShell 5.1+ (Windows) or Bash (Unix)
- Git
- Databricks workspace access (for Databricks-dependent modules)
- MySQL 8.0+ (for unfamiliar_codebase)
- pip or conda for package management

### Common Setup Pattern

Most modules follow this pattern:

```powershell
# Create virtual environment
python -m venv .venv

# Activate (PowerShell)
.\.venv\Scripts\Activate.ps1

# Or activate (Bash)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
$env:VARIABLE_NAME = "value"

# Run tests
pytest tests/ -v
# or
python -m unittest -v
```

### Module-Specific Setup

Each module's README contains detailed setup instructions:
- **Genie/README.md** - Genie space and token configuration
- **RAG/README.md** - Virtual environment and Databricks setup
- **unfamiliar_codebase/README.md** - MySQL, LLM provider, and .env configuration
- **retail_genie_app/README.md** - Streamlit and Databricks Apps setup

---

## 🚀 Usage Examples

### Ask a Multi-turn Question to Databricks Genie

```powershell
cd Genie
python genie_chat.py
# Interactive prompt: "What are total weekly sales by market?"
# Follow-up: "Break those down by store format."
```

### Run RAG Evaluation

```powershell
cd RAG
python evaluate_chunk_strategies.py --output evaluation_report.md
# Compares 200/40 and 800/0 chunking strategies
# Reports Q1-Q4 source pinpointing and Q5 fact coverage
```

### Query Retail Data via Natural Language

```powershell
cd unfamiliar_codebase
python -m src.app "How many stores are in each region?"
# Returns: Generated SQL, executed query, business summary
```

### Launch Retail Analytics Dashboard

```powershell
cd retail_genie_app
streamlit run app.py
# Opens interactive dashboard at http://localhost:8501
```

---

## 📊 Testing & Validation

### Unit Tests

Each module includes comprehensive tests:

```powershell
# Genie tests
cd Genie && python -m unittest -v

# RAG tests
cd RAG && python -m unittest -v

# unfamiliar_codebase tests
cd unfamiliar_codebase && pytest tests/ -v

# Or run all tests from repo root
pytest . -v
```

### Test Coverage

- **Genie**: REST API mocking and response parsing
- **RAG**: Chunking strategies, retrieval, citation extraction
- **unfamiliar_codebase**: SQL validation, safety checks, agent workflow
- **RAG evaluation**: Source pinpointing (Q1-Q4), fact coverage (Q5), architectural knowledge

### Validation Evidence

- `unfamiliar_codebase/outputs/test_case_results.csv` - 10 evaluation prompts with results
- `unfamiliar_codebase/evidence/architecture_diagram.md` - System architecture
- `RAG/results.md` - RAG demo results (5 cited answers, comparisons)

---

## 📚 Key Technologies & Patterns

### AI/ML & LLMs
- **LangChain** - LLM orchestration and RAG pipelines
- **LangGraph** - Stateful agent workflows
- **Databricks Mosaic AI** - Agent framework and model serving
- **Vector Embeddings** - Semantic search and retrieval

### Data Processing
- **Databricks** - Data warehouse, Genie, SQL warehouse
- **MySQL** - Relational database for retail data
- **Pandas** - Data manipulation and analysis
- **Chroma** - Vector database for RAG
- **LangChain TextSplitter** - Document chunking

### APIs & Integration
- **Databricks REST API** - Genie, SQL warehouse, model serving
- **Streamlit** - Interactive web interfaces
- **Databricks Apps** - Deployment platform
- **Tiger AI Gateway** - LLM provider integration

### Web & Deployment
- **Streamlit** - Interactive dashboards
- **Databricks Apps** - Serverless deployment
- **REST APIs** - Microservice communication

### Development & Testing
- **pytest** - Python testing framework
- **unittest** - Standard library testing
- **Git** - Version control
- **PowerShell/Bash** - Scripting

---

## 🔐 Security & Best Practices

### Credential Management
- **Never commit secrets** to the repository
- Use environment variables for all credentials:
  - `DATABRICKS_HOST`, `DATABRICKS_TOKEN`
  - `MYSQL_PASSWORD`
  - `LLM_API_KEY`
- Use `.env` files locally (included in `.gitignore`)
- Databricks Apps credentials are injected at runtime

### SQL Safety
- **Read-only queries only** (`SELECT` statements)
- SQL validation before execution
- Parameterized queries to prevent injection
- Error handling and retry logic

### RAG & LLM Safety
- Citation grounding (extractive answers)
- Metadata filtering for access control
- Prompt engineering for safety constraints
- Offline mode available (no LLM required)

---

## 📈 Performance Considerations

### RAG System
- **Chunking**: 200–800 tokens (configurable)
- **Retrieval**: Top-K=3 (default)
- **Embedding**: Databricks BGE-Large-EN or local TF-IDF
- **Latency**: <2 seconds for local TF-IDF, varies with Databricks endpoints

### SQL Agent
- **Query timeout**: 30 seconds per execution
- **Retry logic**: 1 retry on SQL error
- **Memory**: Conversation history persisted in `.conversation_memory.json`
- **Database**: 63.5K rows across 5 tables

### Genie Interface
- **Polling**: Up to 5 minutes (configurable)
- **HTTP timeout**: Per-request timeouts
- **Connection**: Single session per chat instance

---

## 📝 Project Structure

```
FDE/
├── Genie/                              # Databricks Genie chat interface
│   ├── genie_chat.py
│   ├── test_genie_chat.py
│   └── README.md
├── RAG/                                # Retrieval-Augmented Generation
│   ├── rag_demo.py
│   ├── langchain_rag.py
│   ├── evaluate_chunk_strategies.py
│   ├── test_*.py
│   ├── spec.md
│   ├── documents.json
│   ├── requirements.txt
│   └── README.md
├── retail_genie_app/                   # Streamlit analytics dashboard
│   ├── app.py
│   ├── app.yaml
│   └── requirements.txt
├── unfamiliar_codebase/                # LangGraph SQL agent
│   ├── src/
│   │   ├── app.py
│   │   ├── config.py
│   │   ├── llm_client.py
│   │   ├── sql_tools.py
│   │   ├── memory.py
│   │   ├── safety.py
│   │   ├── user_profile.py
│   │   ├── date_range.py
│   │   ├── graph.py
│   │   └── tiger_gateway_client.py
│   ├── database/
│   │   ├── mysql_schema.sql
│   │   ├── load_data.py
│   │   └── schema_reference.md
│   ├── tests/
│   │   ├── test_*.py (8 test files)
│   │   └── ...
│   ├── data/ (CSV files)
│   ├── outputs/ (Results)
│   ├── evidence/
│   ├── requirements.txt
│   └── README.md
├── databricks_agent_creation/          # Mosaic AI Agent Framework tutorials
│   ├── First tool-calling agent.ipynb
│   ├── Multi-tool composition.ipynb
│   ├── Evaluation before trust.ipynb
│   ├── Tracing and root-cause.ipynb
│   └── Deployment and monitoring.ipynb
├── vector_search/                      # Vector search experiments
│   └── Rag Lab Vector Search  ....py
├── mappings/                           # Data transformation mappings
│   └── xtnproductionplatform.xlsx
├── get_schema.py                       # Databricks schema utility
├── screenshots of the assignments/     # Reference materials
└── README.md                           # This file
```

---

## 🎯 Learning Outcomes

This repository demonstrates proficiency in:

1. **Conversational AI**
   - Multi-turn conversation management
   - SQL generation and execution through natural language
   - Genie space integration

2. **Retrieval-Augmented Generation**
   - Document chunking and embedding strategies
   - Hybrid retrieval (keyword + semantic)
   - Citation grounding and answer quality evaluation
   - LangChain workflows

3. **Agentic AI & LangGraph**
   - Tool definition and composition
   - Stateful workflows with memory
   - Multi-step reasoning chains
   - Error handling and retries

4. **Data Engineering**
   - Database schema design and documentation
   - ETL/ELT pipeline creation
   - Data quality validation
   - SQL optimization

5. **Databricks Ecosystem**
   - Genie conversational analytics
   - SQL warehouse management
   - Model serving endpoints
   - Apps platform deployment

6. **Backend & API Integration**
   - REST API client design
   - LLM provider integration (Tiger AI, OpenAI, Anthropic)
   - SQL safety validation
   - Database connectivity

7. **Full-Stack Development**
   - Streamlit dashboards
   - Command-line interfaces
   - Jupyter notebooks
   - Configuration management

---

## 🤝 Contributing

This repository serves as a learning resource and reference implementation. Each module is self-contained and can be used independently for reference or as a starting point for similar projects.

---

## 📄 License

This repository contains learning materials and example implementations. Use for educational purposes, following any applicable Databricks, cloud provider, and LLM service licensing terms.

---

## 📞 Support & Resources

### Documentation
- **Databricks Docs**: https://docs.databricks.com
- **LangChain Docs**: https://docs.langchain.com
- **LangGraph Docs**: https://docs.langchain.com/langgraph
- **Streamlit Docs**: https://docs.streamlit.io

### Key Files for Each Module
- **Genie**: See `Genie/README.md` and `Genie/genie_chat.py`
- **RAG**: See `RAG/README.md`, `RAG/rag_demo.py`, `RAG/langchain_rag.py`
- **SQL Agent**: See `unfamiliar_codebase/README.md`, `unfamiliar_codebase/src/app.py`
- **Dashboard**: See `retail_genie_app/app.py`, `app.yaml`
- **Agents**: See `databricks_agent_creation/` Jupyter notebooks

---

**Last Updated**: 2026-12-09  
**Repository**: [bikashnahata-ai/FDE](https://github.com/bikashnahata-ai/FDE)
