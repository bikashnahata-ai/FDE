# Retail Agent Assignment Database Schema

## Database

- **Database:** `retail_agent_assignment`
- **Engine:** MySQL
- **Source definition:** [`mysql_schema.sql`](mysql_schema.sql)

The database stores retail locations, products, customers, sales transactions,
and returns. The data loader inserts parent tables before child tables in this
order: `stores`, `products`, `customers`, `sales_transactions`, `returns`.

## Tables

### `stores`

One row per retail store.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `store_id` | `VARCHAR(20)` | PK | Unique store identifier. |
| `store_name` | `VARCHAR(100)` |  | Store name. |
| `region` | `VARCHAR(50)` |  | Geographic region. |
| `city` | `VARCHAR(50)` |  | Store city. |
| `store_type` | `VARCHAR(50)` |  | Store format or type. |

### `products`

One row per product.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `product_id` | `VARCHAR(20)` | PK | Unique product identifier. |
| `product_name` | `VARCHAR(100)` |  | Product name. |
| `category` | `VARCHAR(50)` |  | Product category. |
| `sub_category` | `VARCHAR(50)` |  | Product sub-category. |
| `base_price` | `DECIMAL(10,2)` |  | Product list or base price. |

### `customers`

One row per customer.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `customer_id` | `VARCHAR(20)` | PK | Unique customer identifier. |
| `customer_segment` | `VARCHAR(50)` |  | Customer segment. |
| `signup_date` | `DATE` |  | Date the customer signed up. |
| `preferred_channel` | `VARCHAR(50)` |  | Customer's preferred sales or communication channel. |
| `city` | `VARCHAR(50)` |  | Customer city. |

### `sales_transactions`

One row per sales order. This is the central fact table for sales activity.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `order_id` | `VARCHAR(50)` | PK | Unique order identifier. |
| `order_date` | `DATE` |  | Date the order was placed. |
| `store_id` | `VARCHAR(20)` | FK | References `stores.store_id`. |
| `product_id` | `VARCHAR(20)` | FK | References `products.product_id`. |
| `customer_id` | `VARCHAR(20)` | FK | References `customers.customer_id`. |
| `sales_channel` | `VARCHAR(50)` |  | Channel through which the sale was made. |
| `units_sold` | `INT` |  | Number of units in the order. |
| `unit_price` | `DECIMAL(10,2)` |  | Selling price per unit. |
| `discount_pct` | `DECIMAL(5,2)` |  | Discount percentage applied to the sale. |
| `payment_status` | `VARCHAR(50)` |  | Payment state for the order. |
| `delivery_status` | `VARCHAR(50)` |  | Delivery or fulfillment state. |

### `returns`

One row per return record. An order may have zero or more return records.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `return_id` | `VARCHAR(50)` | PK | Unique return identifier. |
| `order_id` | `VARCHAR(50)` | FK | References `sales_transactions.order_id`. |
| `return_date` | `DATE` |  | Date the return was recorded. |
| `return_reason` | `VARCHAR(100)` |  | Reason given for the return. |

## Relationships

| Parent table | Child table | Relationship |
| --- | --- | --- |
| `stores` | `sales_transactions` | `stores.store_id` -> `sales_transactions.store_id` |
| `products` | `sales_transactions` | `products.product_id` -> `sales_transactions.product_id` |
| `customers` | `sales_transactions` | `customers.customer_id` -> `sales_transactions.customer_id` |
| `sales_transactions` | `returns` | `sales_transactions.order_id` -> `returns.order_id` |

All foreign keys are defined in the child table. The DDL does not specify
cascade actions, so MySQL's default foreign-key behavior applies.

## Querying Notes

- Join sales to store, product, or customer details using the corresponding
	foreign-key columns in `sales_transactions`.
- Join returns to sales using `returns.order_id = sales_transactions.order_id`.
- Common sales value calculations can use `units_sold * unit_price`; apply
	`discount_pct` when calculating a discounted net value.
- `base_price` is the product reference price, while `unit_price` is the price
	recorded for a specific transaction.
- Primary keys are implicitly non-null. Other columns are nullable under the
	current DDL because they are not declared `NOT NULL`.
