---
name: review-checklist
description: Generate a focused code review checklist for a target file or diff
disable-model-invocation: true
argument-hint: Target file path or feature name
---
Review `${input:target}` and produce a concise review checklist covering:
1. Correctness, edge cases, and null/error handling
2. Readability, naming, and modularity
3. Tests and verification gaps

Output only actionable checkboxes (`- [ ]`) grouped by category.