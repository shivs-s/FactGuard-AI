"""
Pre-Flight Check Script — FactGuard-AI
Verifies all required packages are importable before Uvicorn starts.
"""
import sys
import importlib.util

REQUIRED = {
    # package_name : import_name
    "groq":                  "groq",
    "google-generativeai":   "google.generativeai",
    "fastapi":               "fastapi",
    "uvicorn":               "uvicorn",
    "faster-whisper":        "faster_whisper",
    "spacy":                 "spacy",
    "sentence-transformers": "sentence_transformers",
    "fastcoref":             "fastcoref",
    "httpx":                 "httpx",
    "aiohttp":               "aiohttp",
    "aiofiles":              "aiofiles",
    "websockets":            "websockets",
    "python-dotenv":         "dotenv",
    "python-multipart":      "multipart",
    "numpy":                 "numpy",
    "requests":              "requests",
    "duckduckgo-search":     "duckduckgo_search",
    "transformers":          "transformers",
}

missing = []

print("=" * 55)
print("  FactGuard-AI — Pre-Flight Dependency Check")
print("=" * 55)

for pkg, mod in REQUIRED.items():
    spec = importlib.util.find_spec(mod.split(".")[0])
    status = "✅ OK " if spec else "❌ MISSING"
    print(f"  {status}  {pkg:<30}  ({mod})")
    if not spec:
        missing.append(pkg)

print("=" * 55)

if missing:
    print(f"\n⛔  {len(missing)} package(s) missing:")
    for m in missing:
        print(f"     pip install {m}")
    print("\nRun this to fix all at once:")
    print(f"     pip install {' '.join(missing)}")
    sys.exit(1)
else:
    print("\n🚀  All dependencies satisfied — safe to start Uvicorn.\n")
    sys.exit(0)
