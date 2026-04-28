"""
run_backend.py — FactGuard-AI Backend Runner
Includes Pre-Flight Dependency Check before starting Uvicorn.
"""
import sys
import os
import traceback
import importlib.util

# Force UTF-8 output on Windows to avoid UnicodeEncodeError in logs
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')


# ═══════════════════════════════════════════════════════════
#  PRE-FLIGHT CHECK — verify all critical imports exist
# ═══════════════════════════════════════════════════════════

CRITICAL_PACKAGES = {
    "fastapi":           "fastapi",
    "uvicorn":           "uvicorn",
    "groq":              "groq",
    "google-generativeai": "google.generativeai",
    "faster-whisper":    "faster_whisper",
    "spacy":             "spacy",
    "sentence-transformers": "sentence_transformers",
    "fastcoref":         "fastcoref",
    "httpx":             "httpx",
    "aiohttp":           "aiohttp",
    "aiofiles":          "aiofiles",
    "python-dotenv":     "dotenv",
    "python-multipart":  "multipart",
    "numpy":             "numpy",
    "requests":          "requests",
    "duckduckgo-search": "duckduckgo_search",
    "transformers":      "transformers",
}


def preflight():
    print("\n" + "=" * 58)
    print("  FactGuard-AI --- Pre-Flight Dependency Check")
    print("=" * 58)
    missing = []
    for pkg, mod in CRITICAL_PACKAGES.items():
        root_mod = mod.split(".")[0]
        spec = importlib.util.find_spec(root_mod)
        status = "[OK]     " if spec else "[MISSING]"
        print(f"  {status}  {pkg:<28}  ({mod})")
        if not spec:
            missing.append(pkg)
    print("=" * 58)

    if missing:
        print(f"\n[FAIL]  {len(missing)} MISSING package(s) detected:")
        for m in missing:
            print(f"     * {m}")
        print("\n  Fix command (run inside active .venv):")
        print(f"  .venv\\Scripts\\pip.exe install {' '.join(missing)}\n")
        return False

    print("\n[PASS]  All dependencies satisfied --- starting Uvicorn...\n")
    return True


# ═══════════════════════════════════════════════════════════
#  MAIN — load .env then start server
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":

    if not preflight():
        sys.exit(1)

    try:
        import uvicorn
        from dotenv import load_dotenv

        # Load .env from backend/ directory
        env_path = os.path.join(os.path.dirname(__file__), "backend", ".env")
        loaded = load_dotenv(env_path)
        print(f"[ENV] Loaded .env from {env_path}: {loaded}")

        # Ensure project root is on sys.path for 'backend.*' imports
        sys.path.insert(0, os.getcwd())

        from backend.main import app

        print("[SERVER] Backend application loaded. Starting Uvicorn on port 8000...")
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
            reload=False,
        )

    except Exception:
        print("\n" + "=" * 58)
        print("  CRITICAL ERROR DURING BACKEND STARTUP")
        print("=" * 58)
        traceback.print_exc()
        print("=" * 58)
        sys.exit(1)
