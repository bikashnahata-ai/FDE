---
applyTo: "src/**/*.py"
---

Follow these team conventions in all code changes and suggestions:
- **Naming:** Use `camelCase` for variables and functions, `PascalCase` for types/interfaces/classes, and prefix boolean variables with `is`, `has`, or `can`.
- **Error handling:** Handle errors explicitly with contextual error messages; never leave empty `catch` blocks or silently ignore rejected promises.
- **Logging:** Use the project `logger` with structured fields rather than `console.log`.