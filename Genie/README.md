# Databricks Genie chat

This Python 3.10+ example sends questions to a Databricks Genie space and keeps
follow-up questions in the same conversation. It prints Genie's text and
generated SQL, but does not fetch the SQL result rows.

Install the dependency in your Python environment:

```powershell
python -m pip install requests
```

Set these variables in PowerShell, using your Databricks workspace URL, an
access token, and your Genie space ID:

```powershell
$env:DATABRICKS_HOST = "https://your-workspace.cloud.databricks.com"
$env:DATABRICKS_TOKEN = "your-token"
$env:GENIE_SPACE_ID = "your-space-id"
python .\genie_chat.py
```

Use an account with access to the Genie space and its data. Treat the token as
a secret; do not save it in this project. Enter a blank line to exit. For
example, ask "What are total weekly sales by market for the latest week?"
followed by "Break those same results down by store format."

The client polls for up to five minutes after submitting a message. If polling
times out, the message may still be running; its IDs are included in the error.
Individual HTTP requests also have timeouts. API and message failures are
reported rather than treated as successful responses.

For result rows, use Databricks' separate
[attachment query-result API](https://docs.databricks.com/api/workspace/genie/getmessageattachmentqueryresult).
