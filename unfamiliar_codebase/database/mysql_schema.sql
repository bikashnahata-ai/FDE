CREATE DATABASE IF NOT EXISTS retail_agent_assignment; 
USE retail_agent_assignment; 

--  Stores Table 
CREATE TABLE IF NOT EXISTS stores 
( store_id VARCHAR(20) PRIMARY KEY, 
store_name VARCHAR(100), 
region VARCHAR(50), 
city VARCHAR(50) ,
store_type VARCHAR(50)); 

-- Products Table 
CREATE TABLE IF NOT EXISTS products 
( product_id VARCHAR(20) PRIMARY KEY, 
product_name VARCHAR(100), 
category VARCHAR(50), 
sub_category VARCHAR(50), 
base_price DECIMAL(10, 2) );

--  Customers Table 
CREATE TABLE IF NOT EXISTS customers 
( customer_id VARCHAR(20) PRIMARY KEY, 
customer_segment VARCHAR(50), 
signup_date DATE, 
preferred_channel VARCHAR(50), 
city VARCHAR(50) ); 

--  Sales Transactions Table 
CREATE TABLE IF NOT EXISTS sales_transactions 
( order_id VARCHAR(50) PRIMARY KEY, 
order_date DATE, store_id VARCHAR(20), 
product_id VARCHAR(20), 
customer_id VARCHAR(20), 
sales_channel VARCHAR(50), 
units_sold INT, unit_price DECIMAL(10, 2), 
discount_pct DECIMAL(5, 2), 
payment_status VARCHAR(50), 
delivery_status VARCHAR(50), 
FOREIGN KEY (store_id) REFERENCES stores(store_id), 
FOREIGN KEY (product_id) REFERENCES products(product_id), 
FOREIGN KEY (customer_id) REFERENCES customers(customer_id) );

--  Returns Table 
CREATE TABLE IF NOT EXISTS returns 
( return_id VARCHAR(50) PRIMARY KEY, 
order_id VARCHAR(50), 
return_date DATE, 
return_reason VARCHAR(100), 
FOREIGN KEY (order_id) REFERENCES sales_transactions(order_id) );