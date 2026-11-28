"""
database/load_data.py

Script to load data from five retail CSV files into the MySQL database:
1. stores.csv -> stores
2. products.csv -> products
3. customers.csv -> customers
4. sales_transactions.csv -> sales_transactions
5. returns.csv -> returns

Follows foreign key relationship order: stores, products, customers -> sales_transactions -> returns.
"""

import os
import sys
import pandas as pd
import mysql.connector
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def get_db_connection():
    """Establish and return connection to MySQL database using environment variables."""
    try:
        connection = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", 3306)),
            database=os.getenv("MYSQL_DATABASE", "retail_agent_assignment"),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", "")
        )
        return connection
    except mysql.connector.Error as err:
        print(f"Error connecting to MySQL database: {err}")
        sys.exit(1)

def load_table_data(cursor, conn, csv_filename, table_name, columns):
    """
    Read CSV file and insert records into MySQL table.
    Captures and displays the total row count loaded.
    """
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    file_path = os.path.normpath(os.path.join(data_dir, csv_filename))

    if not os.path.exists(file_path):
        # Fallback to local data folder if relative path differs
        file_path = os.path.join("data", csv_filename)
        if not os.path.exists(file_path):
            print(f"⚠ Warning: {csv_filename} not found at {file_path}. Skipping...")
            return 0

    print(f"Reading {csv_filename}...")
    df = pd.read_csv(file_path)

    # Ensure column matching
    if not all(col in df.columns for col in columns):
        print(f"❌ Error: {csv_filename} does not contain all expected columns: {columns}")
        return 0

    # Select only required columns in matching order
    df = df[columns]

    # Convert NaN to None for SQL NULL compatibility
    df = df.where(pd.notnull(df), None)

    # Construct parameterized INSERT IGNORE statement
    col_names = ", ".join([f"`{col}`" for col in columns])
    placeholders = ", ".join(["%s"] * len(columns))
    sql_query = f"INSERT IGNORE INTO `{table_name}` ({col_names}) VALUES ({placeholders})"

    # Prepare data rows
    records = [tuple(row) for row in df.itertuples(index=False)]

    try:
        cursor.executemany(sql_query, records)
        conn.commit()
        loaded_count = cursor.rowcount
        print(f"✅ Successfully loaded {loaded_count} rows into `{table_name}` from {csv_filename}.")
        return loaded_count
    except mysql.connector.Error as err:
        print(f"❌ Database error loading `{table_name}`: {err}")
        conn.rollback()
        return 0

def main():
    """Main execution function to load all 5 retail datasets into MySQL."""
    print("=" * 60)
    print("Starting Retail SQL Data Loader...")
    print("=" * 60)

    conn = get_db_connection()
    cursor = conn.cursor()

    # Define execution order and column mappings according to schema and CSV structure
    files_to_load = [
        ("stores.csv", "stores", ["store_id", "store_name", "region", "city", "store_type"]),
        ("products.csv", "products", ["product_id", "product_name", "category", "sub_category", "base_price"]),
        ("customers.csv", "customers", ["customer_id", "customer_segment", "signup_date", "preferred_channel", "city"]),
        ("sales_transactions.csv", "sales_transactions", [
            "order_id", "order_date", "store_id", "product_id", "customer_id",
            "sales_channel", "units_sold", "unit_price", "discount_pct", "payment_status", "delivery_status"
        ]),
        ("returns.csv", "returns", ["return_id", "order_id", "return_date", "return_reason"])
    ]

    summary_counts = {}

    for csv_file, table, cols in files_to_load:
        count = load_table_data(cursor, conn, csv_file, table, cols)
        summary_counts[table] = count

    cursor.close()
    conn.close()

    print("\n" + "=" * 60)
    print("DATA LOADING SUMMARY")
    print("=" * 60)
    for table_name, count in summary_counts.items():
        print(f" • {table_name:<20}: {count} rows loaded")
    print("=" * 60)
    print("Data loading completed successfully!")

if __name__ == "__main__":
    main()
