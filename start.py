#!/usr/bin/env python3
"""HireDesk — One-command startup script.

Usage:
    python start.py              Start backend + React frontend
    python start.py --seed       Seed database first, then start
    python start.py --backend    Start backend only
    python start.py --test       Run test suite (75 cases)
    python start.py --bot        Test the chat bot
    python start.py --mcp        Test the MCP stdio server
    python start.py --install    Install all dependencies
"""
import sys
import os
import subprocess
import time
import signal
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT, "backend")
FRONTEND_DIR = os.path.join(ROOT, "frontend")
BACKEND_PORT = 8000
FRONTEND_PORT = 3000

os.chdir(ROOT)

# Load .env from backend directory
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BACKEND_DIR, ".env"))
    load_dotenv(os.path.join(ROOT, ".env"))
except ImportError:
    pass


def banner(text):
    # Prints a formatted section header banner to the console
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")


def check_deps():
    # Verifies that all required Python packages, React node_modules, and API keys are available
    missing = []
    try:
        import fastapi
    except ImportError:
        missing.append("fastapi")
    try:
        import uvicorn
    except ImportError:
        missing.append("uvicorn")
    try:
        from google import genai
    except ImportError:
        missing.append("google-genai")
    try:
        import sqlalchemy
    except ImportError:
        missing.append("sqlalchemy")
    try:
        import pydantic
    except ImportError:
        missing.append("pydantic")

    if missing:
        print(f"Missing Python packages: {', '.join(missing)}")
        print(f"Run: python start.py --install")
        return False

    if not os.path.exists(os.path.join(FRONTEND_DIR, "node_modules")):
        print("React dependencies not installed.")
        print("Run: python start.py --install")
        return False

    key = os.getenv("GEMINI_API_KEY", "")
    if not key or key == "your-gemini-api-key-here":
        print("WARNING: GEMINI_API_KEY not set in .env — LLM calls will fail (rule-based fallback will work)")

    return True


def install():
    # Installs Python pip packages from requirements.txt and React npm packages
    banner("Installing Dependencies")
    print("[1/2] Installing Python packages...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", os.path.join(BACKEND_DIR, "requirements.txt"), "-q"], cwd=ROOT)
    subprocess.run([sys.executable, "-m", "pip", "install", "python-dotenv", "-q"], cwd=ROOT)

    print("[2/2] Installing React packages...")
    subprocess.run(["npm", "install"], cwd=FRONTEND_DIR, shell=True)
    print("\nAll dependencies installed.")


def seed_db():
    # Runs the seed_db.py script to populate the database with sample data
    banner("Seeding Database")
    subprocess.run([sys.executable, "seed_db.py"], cwd=BACKEND_DIR)


def start_backend():
    # Launches the FastAPI backend server via uvicorn with hot-reload enabled
    print(f"Starting FastAPI backend on port {BACKEND_PORT}...")
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "mcp.server:app", "--host", "0.0.0.0", "--port", str(BACKEND_PORT), "--reload"],
        cwd=BACKEND_DIR,
    )


def start_frontend():
    # Launches the React Vite development server for the frontend UI
    print(f"Starting React frontend on port {FRONTEND_PORT}...")
    return subprocess.Popen(
        ["npm", "run", "dev"],
        cwd=FRONTEND_DIR,
        shell=True,
    )


def run_tests():
    # Executes the full test suite by running tests/test_cases.py
    banner("Running Test Suite (75 cases)")
    subprocess.run([sys.executable, "tests/test_cases.py"], cwd=BACKEND_DIR)


def test_bot():
    # Seeds the database and runs a set of predefined chatbot test messages
    banner("Testing Chat Bot")
    subprocess.run([sys.executable, "-c", """
from dotenv import load_dotenv; load_dotenv()
import seed_db; seed_db.seed()
from src.bot import chat

tests = [
    ("Hello!", "E001"),
    ("How many leave days do I have?", "E001"),
    ("What is the remote work policy?", "E001"),
    ("Check my ticket status", "E002"),
    ("I need to speak to someone", "E003"),
    ("What is my salary?", "E001"),
]
for msg, emp in tests:
    r = chat(msg, emp)
    print(f"[{r['intent']:20s}] {emp}: {msg}")
    print(f"  -> {r['text'][:120]}...")
    print()
print("Bot tests complete!")
"""], cwd=BACKEND_DIR)


def test_mcp():
    # Runs the MCP stdio server self-test to validate tool definitions and responses
    banner("Testing MCP stdio Server")
    subprocess.run([sys.executable, "mcp/mcp_stdio.py", "--test"], cwd=BACKEND_DIR)


def main():
    # Parses CLI arguments and starts the appropriate mode: install, test, bot, mcp, or full app
    args = set(sys.argv[1:])

    if "--install" in args:
        install()
        return

    if "--test" in args:
        run_tests()
        return

    if "--bot" in args:
        test_bot()
        return

    if "--mcp" in args:
        test_mcp()
        return

    if not check_deps():
        return

    if "--seed" in args:
        seed_db()

    # Check if DB exists, seed if not
    db_path = os.path.join(BACKEND_DIR, "hiredesk.db")
    if not os.path.exists(db_path):
        print("Database not found. Seeding...")
        seed_db()

    banner("Starting HireDesk")
    print(f"  Backend:  http://localhost:{BACKEND_PORT}")
    print(f"  Frontend: http://localhost:{FRONTEND_PORT}")
    print(f"  API docs: http://localhost:{BACKEND_PORT}/docs")
    print(f"\n  Press Ctrl+C to stop both servers\n")

    procs = []

    if "--backend" in args:
        backend = start_backend()
        procs.append(backend)
    else:
        backend = start_backend()
        procs.append(backend)
        time.sleep(2)
        frontend = start_frontend()
        procs.append(frontend)
        time.sleep(3)
        webbrowser.open(f"http://localhost:{FRONTEND_PORT}")

    def shutdown(sig=None, frame=None):
        # Gracefully terminates all running backend and frontend subprocesses
        print("\nShutting down...")
        for p in procs:
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:
                p.kill()
        print("Goodbye!")
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        for p in procs:
            p.wait()
    except KeyboardInterrupt:
        shutdown()


if __name__ == "__main__":
    main()
