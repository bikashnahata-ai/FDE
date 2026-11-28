# Natural Language SQL Data Agent

A LangGraph-based retail data agent that turns natural-language questions into safe MySQL `SELECT` queries, executes them against the retail schema, and summarizes the results.

## Setup

Run these commands from the project root in PowerShell.

1. Create the virtual environment:

   ```powershell
   python -m venv .venv
   ```

2. If PowerShell blocks activation scripts, allow them for the current user:

   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   ```

3. Activate the virtual environment:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

5. Create the database schema in MySQL:

   ```powershell
   Get-Content .\database\mysql_schema.sql | mysql -u root -p
   ```

   This creates the `retail_agent_assignment` database and its tables. Ensure the MySQL `bin` directory is on `PATH`, or use the full path to `mysql.exe`.

6. Create a `.env` file in the project root and configure it:

   ```text
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_DATABASE=retail_agent_assignment
   MYSQL_USER=root
   MYSQL_PASSWORD=your_password

   LLM_PROVIDER=tiger
   TIGER_AI_GATEWAY_URL=https://api.ai-gateway.tigeranalytics.com/v1/chat/completions
   TIGER_AI_GATEWAY_API_KEY=your_api_key
   TIGER_AI_GATEWAY_MODEL=your_model
   ```

   `anthropic` and `openai` are also supported through their corresponding API key and model settings in `src/config.py`.

   If PowerShell variables from an earlier setup override `.env`, clear them before running:

   ```powershell
   Remove-Item Env:TIGER_AI_GATEWAY_URL, Env:TIGER_AI_GATEWAY_API_KEY, Env:TIGER_AI_GATEWAY_MODEL -ErrorAction SilentlyContinue
   ```

7. Load the CSV data:

   ```powershell
   python .\database\load_data.py
   ```

## Run the agent

Run from the project root with a natural-language question:

```powershell
python -m src.app "What are the top five products by revenue?"
```

The supported command is `python -m src.app` because `src/app.py` uses package-relative imports. To start interactive mode instead, run:

```powershell
python -m src.app
```

The CLI prints the generated SQL and the final business answer. The agent only permits one read-only `SELECT` statement. SQL errors are retried once through the graph before a readable failure is returned.

## Project flow

`generate_sql` -> `execute_sql` -> `summarize` -> memory update

The SQL tool calls `validate_sql` before opening a database cursor. Query results use dictionary rows, and database resources are closed after every request. Recent conversation turns are retained by `ConversationMemory` so follow-up questions can refer to earlier context. The CLI persists those turns in `.conversation_memory.json`; use `clear` in interactive mode to reset them. The schema and relationships are documented in [`database/schema_reference.md`](database/schema_reference.md).

## Tests and evidence

Run the automated tests from the activated virtual environment:

```powershell
pytest tests/ -v
```

If the virtual environment is not activated, use:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

The ten evaluation prompts are listed in [`outputs/test_case_results.csv`](outputs/test_case_results.csv). Architecture and human-review evidence are in [`evidence/`](evidence/).

## Example questions

- How many stores are in each region?
- What are the top five products by revenue?
- How many returns occurred by return reason?
- Which customer segment generated the most sales?
- What were total sales by channel?
