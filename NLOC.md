# NLOC Analysis for FactGuard-AI

The project consists of a Python backend and a React (JS/JSX) frontend. The NLOC (Non-Leaving Source Lines of Code) was calculated by excluding comments (`#` for Python, `//` and `/*` for JS/JSX/CSS) and empty lines.

## Summary Table

| Component | Language(s) | NLOC |
| :--- | :--- | :--- |
| **Backend** | Python (`.py`) | 988 |
| **Frontend** | JS, JSX, CSS | 1,318 |
| **Total** | | **2,306** |

## Directory Breakdown

- **Backend**: Includes core logic in `backend/*.py` and tests.
- **Frontend**: Includes source files in `frontend/src/` (components, hooks, and styles).

## Note on Methodology
The NLOC was calculated using a custom Python script that iterates through all source files in the project root, while ignoring environment directories (`.venv`), dependency folders (`node_modules`), and build artifacts (`dist`, `__pycache__`).
