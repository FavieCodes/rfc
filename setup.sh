#!/bin/bash
set -e

echo ""
echo "============================================"
echo "  FitCall Plans Service — Setup"
echo "============================================"
echo ""

# ── Detect python command (Windows Git Bash uses 'python', Linux/Mac uses 'python3') ──
if command -v python3 &>/dev/null; then
  PYTHON=python3
elif command -v python &>/dev/null; then
  # Make sure it's actually Python 3, not Python 2
  PY_VER=$(python -c "import sys; print(sys.version_info.major)")
  if [ "$PY_VER" = "3" ]; then
    PYTHON=python
  else
    echo "ERROR: Python 3 is required but Python 2 was found."
    echo "Please install Python 3.11+ from https://www.python.org/downloads/"
    exit 1
  fi
else
  echo "ERROR: Python not found."
  echo ""
  echo "Install Python 3.11+ from: https://www.python.org/downloads/"
  echo "During installation, check 'Add Python to PATH'"
  echo ""
  echo "On Windows, you can also run:"
  echo "  winget install Python.Python.3.11"
  exit 1
fi

echo "Using Python: $PYTHON ($($PYTHON --version))"
echo ""

# ── Check PostgreSQL ──
if ! command -v psql &>/dev/null; then
  echo "WARNING: psql not found. Make sure PostgreSQL is running."
  echo "         Or set DB_* variables in .env to point at a remote DB."
  echo ""
fi

# ── Virtual environment ──
if [ ! -d "venv" ]; then
  echo "[1/5] Creating virtual environment..."
  $PYTHON -m venv venv
else
  echo "[1/5] Virtual environment already exists — skipping."
fi

# ── Activate venv (cross-platform) ──
if [ -f "venv/Scripts/activate" ]; then
  # Windows (Git Bash / MINGW)
  source venv/Scripts/activate
elif [ -f "venv/bin/activate" ]; then
  # Linux / macOS
  source venv/bin/activate
else
  echo "ERROR: Could not find venv activation script."
  exit 1
fi

echo "[2/5] Installing dependencies..."
pip install -q -r requirements.txt

# ── .env file ──
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "[3/5] Created .env from .env.example — edit DB credentials if needed."
else
  echo "[3/5] .env already exists — skipping."
fi

# ── Migrations ──
echo "[4/5] Running migrations..."
python manage.py migrate

echo "[5/5] Setup complete!"
echo ""
echo "============================================"
echo "  Start the server:"
echo "    (Windows)  venv\\Scripts\\python manage.py runserver"
echo "    (Mac/Linux) venv/bin/python manage.py runserver"
echo ""
echo "  Then open:"
echo "    http://127.0.0.1:8000         <- Interactive Tester"
echo "    http://127.0.0.1:8000/api/docs/  <- Swagger UI"
echo "    http://127.0.0.1:8000/health/    <- Health check"
echo ""
echo "  Run tests:"
echo "    (Windows)  venv\\Scripts\\python -m pytest"
echo "    (Mac/Linux) venv/bin/python -m pytest"
echo "============================================"
echo ""
