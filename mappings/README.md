# Mappings & Data Transformation Reference

This directory contains data mapping specifications and transformation reference documents used throughout the FDE project for data integration and ETL/ELT workflows.

## Overview

Data mappings define how source data fields are transformed and mapped to target data models. This directory serves as a centralized reference for all mapping specifications, transformation rules, and data lineage documentation.

## Contents

### xtnproductionplatform.xlsx

**Purpose:** STTM (Source-to-Target Mapping) reference file for the production data platform

**Format:** Excel spreadsheet (.xlsx)

**Key Information:**
- Source-to-Target field mappings
- Transformation rules and logic
- Data type conversions
- Business rule enforcement
- Validation requirements
- Field metadata and descriptions

**Usage:** Referenced in RAG evaluation, data quality assessment, and documentation

## Data Mapping Concepts

### Source-to-Target Mapping (STTM)

A mapping that defines how data moves from source systems to target data models:

```
Source System          Target System
─────────────         ─────────────
customer_id    ──→    cust_id
customer_name  ──→    full_name
email_address  ──→    email
created_date   ──→    signup_date
```

### Transformation Rules

Common transformation patterns:

#### Field Renaming
- Standardize naming conventions
- Align with target schema
- Maintain backwards compatibility

#### Data Type Conversion
```
Source Type    →    Target Type    Example
─────────────      ──────────────   ───────
VARCHAR(50)        STRING           'John Doe'
INT                BIGINT           12345
DECIMAL(10,2)      DOUBLE           99.99
DATE               TIMESTAMP        2026-12-09 00:00:00
```

#### Business Logic Application
```
IF source.status = 'active'
THEN target.is_active = TRUE
ELSE target.is_active = FALSE
```

#### Aggregation & Derivation
```
target.total_sales = SUM(source.sale_amount)
target.avg_rating = AVG(source.rating)
target.days_since_signup = DATEDIFF(TODAY(), source.created_date)
```

### Data Quality Validation

**At the mapping layer:**
- NULL handling (allow/disallow)
- Uniqueness constraints
- Referential integrity
- Range validation
- Format validation
- Consistency checks

## Mapping File Structure

### Typical STTM Sheet Columns

| Column | Purpose | Example |
|--------|---------|---------|
| **Source Field** | Fully qualified source field name | `source_db.customer_tbl.customer_id` |
| **Target Field** | Fully qualified target field name | `target_warehouse.dim_customer.cust_id` |
| **Data Type (Source)** | Source field data type | `INT` |
| **Data Type (Target)** | Target field data type | `BIGINT` |
| **Transformation** | Transformation logic/rule | `CAST(source AS BIGINT)` |
| **Mandatory** | Required field indicator | `YES` / `NO` |
| **Validation Rule** | Validation logic | `NOT NULL, > 0` |
| **Comments** | Additional documentation | `Primary key from legacy system` |
| **Status** | Mapping status | `ACTIVE` / `INACTIVE` |
| **Last Updated** | Last modification date | `2026-12-09` |

## Usage Across the Project

### In RAG System
The STTM document appears in RAG evaluation as a **reference specification** for:
- Understanding data contracts
- Validating data transformations
- Tracing field lineage
- Q&A evaluation (Q5 architectural fact coverage)

**Related Files:**
- `RAG/spec.md` - Contains STTM document as reference material
- `RAG/documents.json` - Metadata for STTM document chunks
- `RAG/results.md` - Retrieval results for STTM queries

### In SQL Agent
Mappings inform the agent's understanding of:
- Available fields and tables
- Transformation capabilities
- Data quality expectations
- Schema relationships

**Related Files:**
- `unfamiliar_codebase/database/schema_reference.md` - Describes retail schema
- `unfamiliar_codebase/src/sql_tools.py` - SQL validation using schema

### In Data Integration
Mappings serve as source of truth for:
- ETL transformation logic
- Data pipeline configuration
- Validation and quality gates
- Documentation and lineage

## Best Practices for Data Mappings

### 1. Documentation
- Document all source and target fields
- Explain non-obvious transformations
- Include business logic rationale
- Maintain version history
- Link to related artifacts

### 2. Transformation Rules
- Keep transformations simple and focused
- Avoid nested complex logic
- Use consistent naming patterns
- Comment complex calculations
- Test edge cases

### 3. Data Quality
- Define validation rules upfront
- Handle NULLs explicitly
- Document known data quality issues
- Create rejection criteria
- Monitor quality metrics

### 4. Maintenance
- Review mappings regularly
- Update when schemas change
- Track all modifications
- Maintain backwards compatibility
- Communicate changes to stakeholders

### 5. Testing
```sql
-- Validation Query Examples

-- Check for missing values
SELECT COUNT(*) FROM target
WHERE cust_id IS NULL;

-- Verify data type conversion
SELECT COUNT(*) FROM target
WHERE cust_id NOT RLIKE '^[0-9]+$';

-- Check referential integrity
SELECT COUNT(*) FROM target t
LEFT JOIN reference_table r ON t.ref_id = r.id
WHERE r.id IS NULL;
```

## Creating New Mappings

### Step 1: Analyze Source
```
1. Identify source system and tables
2. Document source field names and types
3. Review sample data
4. Understand business meaning
5. Note data quality issues
```

### Step 2: Design Target
```
1. Define target table structure
2. Plan naming conventions
3. Determine data types
4. Design keys and relationships
5. Plan for growth/scalability
```

### Step 3: Define Transformations
```
1. Map 1:1 simple fields
2. Plan aggregations/grouping
3. Define derivations/calculations
4. Handle special cases
5. Plan error handling
```

### Step 4: Validation
```
1. Count validation (source vs. target)
2. Sum/aggregate validation
3. Sample data review
4. Business logic verification
5. Performance testing
```

### Step 5: Documentation
```
1. Update STTM spreadsheet
2. Document business rules
3. Create validation queries
4. Record assumptions
5. Plan for maintenance
```

## Mapping Examples

### Simple Field Mapping
```
Source.users.id              → Target.dim_customer.customer_id
Source.users.name            → Target.dim_customer.customer_name
Source.users.email           → Target.dim_customer.email_address
Source.users.signup_date     → Target.dim_customer.signup_timestamp
```

**Transformation Logic:**
```sql
SELECT
    u.id AS customer_id,
    u.name AS customer_name,
    u.email AS email_address,
    CAST(u.signup_date AS TIMESTAMP) AS signup_timestamp
FROM source.users u;
```

### Complex Transformation
```
Source.transactions.amount   → Target.fact_sales.sale_amount
Source.transactions.qty      → Target.fact_sales.quantity_sold
Source.transactions.amount   → Target.fact_sales.revenue
Source.products.cost         → Target.fact_sales.cost_of_goods
                             → Target.fact_sales.gross_profit (derived)
```

**Transformation Logic:**
```sql
SELECT
    t.id AS sale_id,
    t.amount AS sale_amount,
    t.qty AS quantity_sold,
    t.amount AS revenue,
    p.cost AS cost_of_goods,
    (t.amount - p.cost) AS gross_profit
FROM source.transactions t
JOIN source.products p ON t.product_id = p.id;
```

## Tools & Resources

### Spreadsheet Tools
- Excel/LibreOffice - Direct editing
- Google Sheets - Collaborative editing
- Python pandas - Programmatic manipulation

### Mapping Validation
```python
import pandas as pd

# Load mapping specification
mappings = pd.read_excel('xtnproductionplatform.xlsx')

# Validate mappings
print(f"Total mappings: {len(mappings)}")
print(f"Mandatory fields missing: {mappings[mappings['Mandatory']=='YES'].isnull().sum()}")
print(f"Mapping status breakdown:\n{mappings['Status'].value_counts()}")
```

### SQL Generation
```python
# Generate SQL from mapping specification
def generate_insert_select(mapping_df):
    select_clause = []
    for _, row in mapping_df.iterrows():
        source = row['Source Field']
        target = row['Target Field']
        transform = row['Transformation']
        
        if pd.notna(transform):
            select_clause.append(f"{transform} AS {target}")
        else:
            select_clause.append(f"{source} AS {target}")
    
    return f"SELECT {', '.join(select_clause)}\nFROM source_table;"
```

## Related Documentation

### Within FDE Project
- `RAG/spec.md` - Contains STTM as reference document
- `RAG/README.md` - RAG evaluation includes mapping validation
- `unfamiliar_codebase/database/schema_reference.md` - Retail database schema
- `unfamiliar_codebase/database/mysql_schema.sql` - Database definition

### External References
- Databricks Mapping Documentation
- SQL Transformation Standards
- Data Warehouse Best Practices
- ETL Design Patterns

## Maintenance Schedule

### Regular Reviews
- **Weekly**: Check for validation failures
- **Monthly**: Review mapping accuracy
- **Quarterly**: Audit source/target alignment
- **Annually**: Complete mapping refresh

### Update Triggers
- Source schema changes
- Target schema modifications
- Business rule updates
- Data quality issues
- Performance optimization
- New source systems
- System migrations

## Version Control

```
xtnproductionplatform.xlsx
├── v1.0 (Initial mappings)
├── v1.1 (Added validation rules)
├── v1.2 (Updated for new source)
├── v2.0 (Major schema redesign)
└── v2.1 (Current - performance optimizations)
```

## Collaboration Workflow

### Proposing Changes
1. Create a copy: `xtnproductionplatform_[name]_[date].xlsx`
2. Document proposed changes
3. Add comments and justification
4. Request review

### Review Process
1. Data architect reviews
2. Source system owner approves
3. Target system owner approves
4. QA validates transformations
5. Merge to main version

### Deployment
1. Update production mapping version
2. Run validation queries
3. Monitor for issues
4. Update documentation
5. Communicate changes

## Support & Questions

For questions about data mappings:
- Review this README first
- Check the STTM spreadsheet
- Consult related documentation
- Review similar mappings
- Contact data architecture team

---

**File Format**: Excel (.xlsx)  
**Last Updated**: 2026-12-09  
**Maintained By**: Data Architecture Team  
**Related Modules**: RAG, SQL Agent, Data Integration
