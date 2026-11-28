from databricks import sql
import os
import requests

# Connection details
host = 'adb-6463873122573738.18.azuredatabricks.net'
token = os.environ.get('DATABRICKS_TOKEN')

# First, let's list available SQL warehouses
try:
    response = requests.get(
        f'https://{host}/api/2.0/sql/warehouses',
        headers={'Authorization': f'Bearer {token}'}
    )
    warehouses = response.json().get('warehouses', [])
    
    if not warehouses:
        print("No SQL warehouses found. Please create one or provide the warehouse ID.")
        exit(1)
    
    # Use the first available warehouse
    warehouse_id = warehouses[0]['id']
    print(f"Using warehouse: {warehouse_id}")
    
    # Now connect and get the schema
    http_path = f'/sql/1.0/warehouses/{warehouse_id}'
    
    with sql.connect(
        server_hostname=host,
        http_path=http_path,
        auth_type='pat',
        token=token
    ) as conn:
        cursor = conn.cursor()
        
        # Get table schema
        cursor.execute('DESCRIBE default.retail_weekly_sales')
        schema_rows = cursor.fetchall()
        
        print('\nSchema for default.retail_weekly_sales:')
        print('-' * 100)
        
        # Print header
        print(f"{'Column Name':<30} {'Type':<30} {'Comment':<40}")
        print('-' * 100)
        
        # Print rows
        for row in schema_rows:
            col_name = row[0] if row[0] else ''
            col_type = row[1] if len(row) > 1 and row[1] else ''
            col_comment = row[2] if len(row) > 2 and row[2] else ''
            print(f'{col_name:<30} {col_type:<30} {col_comment:<40}')
            
except Exception as e:
    print(f'Error: {e}')
    print(f'Make sure DATABRICKS_TOKEN is set and you have at least one SQL warehouse')
