# Retail Genie App

A Streamlit-based interactive dashboard for real-time retail market performance analysis and conversational queries using Databricks Genie integration.

## Overview

This application demonstrates how to build a modern analytics dashboard that leverages Databricks' Genie conversational analytics capabilities combined with direct SQL warehouse access and model serving endpoints. Perfect for exploring retail metrics through both interactive queries and natural language conversations.

## Features

- 📊 **Real-time SQL Dashboard** - Execute queries against Databricks SQL warehouse
- 💬 **Conversational Analytics** - Ask questions in natural language via Genie spaces
- 🤖 **Model Serving** - Integration with Databricks model serving endpoints
- 🔐 **Secure Authentication** - Uses Databricks Apps environment credentials (no hardcoded secrets)
- ⚡ **High Performance** - Cached client connections and optimized query execution
- 🎨 **Interactive UI** - Responsive Streamlit interface

## Project Structure

```
retail_genie_app/
├── app.py           # Main Streamlit application
├── app.yaml         # Databricks Apps configuration
├── requirements.txt # Python dependencies
└── README.md        # This file
```

## Files

### app.py
Main Streamlit application with:
- Workspace client initialization and caching
- SQL query execution against configured warehouse
- Polling for query completion (up to 120 seconds)
- Result rendering and visualization
- Genie space integration
- Model serving endpoint calls

### app.yaml
Databricks Apps deployment configuration:
```yaml
command: ["streamlit", "run", "app.py", "--server.port", "8000", "--server.address", "0.0.0.0"]

env:
  - name: CATALOG_NAME
    value: "workspace"
  - name: SCHEMA_NAME
    value: "default"
  - name: SQL_WAREHOUSE_ID
    value: "6e720cb4cc81d4b0"
  - name: GENIE_SPACE_ID
    value: "01f1ea12a1b81370b14dfefb2ddd2fc1"
  - name: MODEL_SERVING_ENDPOINT
    value: "databricks-qwen35-122b-a10b"
```

## Installation

### Prerequisites
- Python 3.10+
- Streamlit
- Databricks SDK
- Access to a Databricks workspace
- SQL Warehouse configured
- Genie space created (optional)

### Local Setup

1. Create virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:
```powershell
python -m pip install -r requirements.txt
```

3. Configure environment variables:
```powershell
$env:DATABRICKS_HOST = "https://your-workspace.azuredatabricks.net"
$env:DATABRICKS_TOKEN = "your-personal-access-token"
$env:CATALOG_NAME = "workspace"
$env:SCHEMA_NAME = "default"
$env:SQL_WAREHOUSE_ID = "your-warehouse-id"
$env:GENIE_SPACE_ID = "your-genie-space-id"
$env:MODEL_SERVING_ENDPOINT = "your-model-endpoint"
```

## Usage

### Local Development

```powershell
streamlit run app.py
```

The application will be available at `http://localhost:8501`

### Databricks Apps Deployment

Deploy to Databricks Apps using the configuration in `app.yaml`:

```bash
databricks apps create-and-deploy --config app.yaml
```

## Configuration

### Environment Variables

| Variable | Required | Purpose | Example |
|----------|----------|---------|---------|
| `CATALOG_NAME` | No | Unity Catalog name | `workspace` |
| `SCHEMA_NAME` | No | Schema within catalog | `default` |
| `SQL_WAREHOUSE_ID` | Yes | Databricks SQL Warehouse ID | `6e720cb4cc81d4b0` |
| `GENIE_SPACE_ID` | No | Genie space ID for conversational queries | `01f1ea12a1b81370b14dfefb2ddd2fc1` |
| `MODEL_SERVING_ENDPOINT` | No | Model serving endpoint name | `databricks-qwen35-122b-a10b` |
| `DATABRICKS_HOST` | Yes | Databricks workspace URL | `https://workspace.azuredatabricks.net` |
| `DATABRICKS_TOKEN` | Yes | Personal access token | (PAT from workspace) |

## API Integration

### SQL Warehouse Queries

```python
def run_sql_query(sql: str, parameters: list[StatementParameterListItem] | None = None) -> pd.DataFrame:
    """Execute a SQL statement against the configured SQL Warehouse."""
    w = get_workspace_client()
    res = w.statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        statement=sql,
        wait_timeout="30s",
        parameters=parameters,
    )
```

**Features:**
- Parameterized queries to prevent SQL injection
- Configurable timeout (default 30 seconds)
- Polling with 120-second maximum wait
- Dictionary-row result format
- Automatic error handling and reporting

### Genie Space Integration

Connect to Genie spaces for natural language analytics:
- Multi-turn conversation support
- Context retention across questions
- SQL generation and execution
- Result summarization

### Model Serving

Integrate with Databricks model serving endpoints for:
- Real-time predictions
- Text generation
- Semantic embeddings
- Classification tasks

## Security

### Credential Management
- **No hardcoded secrets** - Uses Databricks Apps environment injection
- **Environment variables** - Credentials stored securely outside code
- **Token-based auth** - Personal access tokens for workspace access
- **Read-only operations** - Consider query limits and monitoring

### Best Practices
1. Use Databricks Apps credentials injection instead of .env files
2. Rotate PATs regularly
3. Limit SQL Warehouse permissions to read-only where possible
4. Monitor query execution logs
5. Implement rate limiting for public deployments
6. Use SSL/TLS for all connections

## Performance Optimization

### Connection Caching
```python
@st.cache_resource
def get_workspace_client() -> WorkspaceClient:
    """Authenticate using Databricks Apps environment credentials."""
    cfg = Config()
    return WorkspaceClient(config=cfg)
```

### Query Optimization
- Use WHERE clauses to filter data at source
- Leverage warehouse caching
- Parameterized queries reduce parsing overhead
- Consider materialized views for complex aggregations

### UI Responsiveness
- Use Streamlit's caching decorators
- Lazy load data
- Implement pagination for large result sets
- Show progress indicators for long queries

## Example Queries

```sql
-- Market performance by region
SELECT market, SUM(total_sale) as revenue
FROM default.retail_weekly_sales
GROUP BY market
ORDER BY revenue DESC;

-- Sales by store format
SELECT store_format, COUNT(DISTINCT store_id) as store_count, 
       AVG(annual_revenue) as avg_revenue
FROM default.stores
GROUP BY store_format;

-- Customer segment analysis
SELECT segment, COUNT(*) as customer_count,
       AVG(lifetime_value) as avg_ltv
FROM default.customers
GROUP BY segment
ORDER BY avg_ltv DESC;
```

## Example Genie Questions

- "What are total weekly sales by market for the latest week?"
- "Break those same results down by store format."
- "Show me top 10 products by revenue."
- "Compare sales performance across regions."

## Troubleshooting

### Connection Issues
- Verify `DATABRICKS_HOST` and `DATABRICKS_TOKEN` are set
- Check PAT hasn't expired (regenerate if needed)
- Confirm workspace access permissions
- Test with `databricks workspace get-status`

### Query Timeout
- Increase `wait_timeout` parameter (max 120 seconds typical)
- Optimize SQL query (add filters, use indexes)
- Check SQL Warehouse size and resource allocation
- Review Databricks query history for slow queries

### Model Serving Errors
- Verify endpoint exists and is running
- Check model deployment status
- Confirm endpoint permissions
- Review endpoint logs

### Genie Integration Issues
- Verify Genie space ID is correct
- Confirm space has access to underlying tables
- Check if space is in "ready" state
- Review Genie execution logs

## Development

### Local Testing
```powershell
# Run with verbose logging
streamlit run app.py --logger.level=debug
```

### Dependencies
See `requirements.txt` for complete dependency list:
- streamlit - Web framework
- databricks-sdk - Databricks API client
- pandas - Data manipulation

### Code Style
- Follow PEP 8 conventions
- Use type hints where possible
- Document functions with docstrings
- Keep functions focused and testable

## Deployment

### Databricks Apps
Most recommended for production:
```bash
# Deploy
databricks apps create-and-deploy --config app.yaml

# Update
databricks apps update --config app.yaml
```

### Docker Containerization
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py .
CMD ["streamlit", "run", "app.py"]
```

### Environment Setup for Apps
Databricks Apps automatically inject credentials:
- No need for .env files
- No need for `DATABRICKS_HOST`/`DATABRICKS_TOKEN`
- Uses workspace identity
- Credentials never exposed to user

## Learning Resources

- [Databricks Genie Documentation](https://docs.databricks.com/genie/)
- [Databricks SQL Warehouse API](https://docs.databricks.com/api/warehouse/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Databricks SDK for Python](https://docs.databricks.com/sdk/python/)
- [Model Serving Endpoints](https://docs.databricks.com/en/machine-learning/model-serving/index.html)

## Related Projects

- [Genie Chat](../Genie/) - Conversational Genie interface
- [RAG System](../RAG/) - Retrieval-Augmented Generation
- [SQL Data Agent](../unfamiliar_codebase/) - LangGraph-based SQL agent

---

**Technology Stack**: Streamlit, Databricks SDK, Python 3.10+  
**Last Updated**: 2026-12-09
