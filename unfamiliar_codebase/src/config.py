"""Environment-backed configuration for database and LLM integrations."""

import os

import mysql.connector

try:
	from dotenv import load_dotenv
except ImportError:  # Allow configuration to work without python-dotenv installed.
	def load_dotenv() -> bool:
		return False


load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "")
MYSQL_USER = os.getenv("MYSQL_USER", "")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "")
TIGER_AI_GATEWAY_URL = os.getenv("TIGER_AI_GATEWAY_URL", "")
TIGER_AI_GATEWAY_API_KEY = os.getenv("TIGER_AI_GATEWAY_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
TIGER_AI_GATEWAY_MODEL = os.getenv("TIGER_AI_GATEWAY_MODEL", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def get_database_credentials() -> dict[str, str]:
	"""Return MySQL connection settings as a dictionary."""
	return {
		"host": MYSQL_HOST,
		"port": MYSQL_PORT,
		"database": MYSQL_DATABASE,
		"user": MYSQL_USER,
		"password": MYSQL_PASSWORD,
	}


def get_db_connection():
	"""Open and return a connection to the configured MySQL database."""
	return mysql.connector.connect(
		host=MYSQL_HOST,
		port=int(MYSQL_PORT),
		database=MYSQL_DATABASE,
		user=MYSQL_USER,
		password=MYSQL_PASSWORD,
	)


def get_active_api_keys() -> dict[str, str]:
	"""Return configured API keys, excluding empty values."""
	return {
		name: value
		for name, value in {
			"tiger_ai_gateway": TIGER_AI_GATEWAY_API_KEY,
			"anthropic": ANTHROPIC_API_KEY,
			"openai": OPENAI_API_KEY,
		}.items()
		if value
	}
