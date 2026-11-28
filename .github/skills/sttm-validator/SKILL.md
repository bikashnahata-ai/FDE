---
name: sttm-validator
description: Validates Source-to-Target Mapping (STTM) files for missing source/target columns, unmapped required fields, type mismatches, and duplicate target mappings. Use whenever the user asks to check, audit, or validate an STTM mapping file or table mapping spec.
---

# STTM Validation Workflow

1. Locate and read the STTM file (CSV, JSON, YAML, or Markdown table).
2. Check every row for:
   - Non-empty source table/column and target table/column
   - Data type compatibility between source and target
   - Duplicate target column mappings
   - Unmapped required/non-nullable target columns
3. Report findings grouped by **Errors (blocking)** and **Warnings**, with row numbers and suggested fixes.