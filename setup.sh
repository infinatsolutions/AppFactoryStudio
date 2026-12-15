#!/usr/bin/env bash
# ============================================================
# AppFactory - prerequisites checker / installer / configurator
# Usage:
#   ./setup.sh                  check + install + configure
#   ./setup.sh --check-only     report only, install nothing
#   ./setup.sh --run            setup, then start the app
#   ./setup.sh --with-playwright also install Playwright + Chromium
# ============================================================
set -u
cd "$(dirname "$0")"

CHECK_ONLY=0; RUN_APP=0; WITH_PLAYWRIGHT=0
for a in "$@"; do
  case "$a" in
    --check-only) CHECK_ONLY=1 ;;
    --run) RUN_APP=1 ;;
    --with-playwright) WITH_PLAYWRIGHT=1 ;;
    *) echo "Unknown option: $a"; exit 2 ;;
  esac
done

PASS=0; WARN=0; FAIL=0
ok()   { echo "  [PASS] $1"; PASS=$((PASS+1)); }
warn() { echo "  [WARN] $1"; WARN=$((WARN+1)); }
bad()  { echo "  [FAIL] $1"; FAIL=$((FAIL+1)); }
step() { echo; echo "== $1 =="; }

OS="$(uname -s)"
echo "AppFactory setup - OS: $OS - Folder: $(pwd)"

# ---------- 1. app.py ----------
step "Application files"
if [ -f app.py ]; then
  ok "app.py found ($(wc -l < app.py) lines)"
elif [ -f app.txt ]; then
  warn "Only app.txt found - copying it to app.py"
  [ "$CHECK_ONLY" -eq 0 ] && cp app.txt app.py && ok "Created app.py from app.txt"
else
  bad "No app.py or app.txt in this folder. Put the AppFactory code here first."
fi
[ -f m0.py ] && ok "m0.py found (benchmark harness)" || warn "m0.py not present (only needed for corpus benchmarking)"

# ---------- 2. Python ----------
step "Python"
if command -v python3 >/dev/null 2>&1; then
  PYOK=$(python3 -c "import sys;print(1 if sys.version_info>=(3,10) else 0)")
  if [ "$PYOK" = "1" ]; then ok "python3: $(python3 --version)"; else bad "python3 is older than 3.10: $(python3 --version)"; fi
else
  bad "python3 not found"
  if [ "$OS" = "Darwin" ] && command -v brew >/dev/null 2>&1 && [ "$CHECK_ONLY" -eq 0 ]; then
    echo "  Installing Python via Homebrew..."; brew install python@3.11
  fi
fi

# ---------- 3. Virtual environment + packages ----------
step "Python environment and packages"
if [ "$CHECK_ONLY" -eq 0 ]; then
  if [ ! -d .venv ]; then
    python3 -m venv .venv && ok "Created .venv" || bad "Could not create .venv (try: python3 -m pip install virtualenv)"
  else
    ok ".venv already exists"
  fi
fi
if [ -f .venv/bin/activate ]; then
  # shellcheck disable=SC1091
  . .venv/bin/activate
  ok "Virtual environment active: $(python --version)"
  cat > requirements.txt <<'REQ'
fastapi
uvicorn[standard]
pydantic
python-multipart
REQ
  ok "requirements.txt written (fastapi, uvicorn, pydantic, python-multipart)"
  if [ "$CHECK_ONLY" -eq 0 ]; then
    python -m pip install -q --upgrade pip setuptools wheel
    python -m pip install -q -r requirements.txt && ok "Packages installed" || bad "pip install failed"
  fi
  python -c "import fastapi, uvicorn, pydantic, multipart; print('imports-ok')" >/dev/null 2>&1 \
    && ok "Imports verified: fastapi, uvicorn, pydantic, multipart" \
    || bad "Import check failed - run: python -m pip install -r requirements.txt"
else
  bad ".venv/bin/activate missing - virtual environment not usable"
fi

# ---------- 4. FFmpeg / FFprobe (video conversion) ----------
step "FFmpeg (required to convert iPhone HEVC .mov)"
if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then
  ok "ffmpeg:  $(ffmpeg -version 2>/dev/null | head -1)"
  ok "ffprobe: $(ffprobe -version 2>/dev/null | head -1)"
else
  warn "ffmpeg/ffprobe missing"
  if [ "$CHECK_ONLY" -eq 0 ]; then
    if [ "$OS" = "Darwin" ]; then
      if command -v brew >/dev/null 2>&1; then
        echo "  Installing ffmpeg via Homebrew (this can take a few minutes)..."
        brew install ffmpeg && ok "ffmpeg installed" || bad "brew install ffmpeg failed"
      else
        bad "Homebrew not found. Install it from https://brew.sh then re-run this script."
      fi
    elif command -v apt-get >/dev/null 2>&1; then
      echo "  Installing ffmpeg via apt (sudo may ask for your password)..."
      sudo apt-get update -q && sudo apt-get install -y ffmpeg && ok "ffmpeg installed" || bad "apt install ffmpeg failed"
    else
      bad "No supported package manager found - install ffmpeg manually."
    fi
  fi
  command -v ffmpeg >/dev/null 2>&1 || warn "Without ffmpeg: H.264 files play as-is, but HEVC .mov cannot be converted"
fi

# ---------- 5. Folders, config, limits ----------
step "Folders and configuration"
[ "$CHECK_ONLY" -eq 0 ] && mkdir -p media m0_out
[ -d media ]  && ok "media/ upload folder ready" || bad "media/ folder missing"
[ -d m0_out ] && ok "m0_out/ benchmark folder ready" || warn "m0_out/ folder missing"
if [ ! -f .env ]; then
  [ "$CHECK_ONLY" -eq 0 ] && cat > .env <<'ENV'
# AppFactory local configuration (no secrets in this file)
APPFACTORY_MAX_UPLOAD_MB=200
ENV
  ok ".env created (upload cap: 200 MB)"
else
  ok ".env already exists (left unchanged)"
fi
grep -q "appfactory_mvp.json" .gitignore 2>/dev/null || true

# ---------- 6. API key (presence only, never printed) ----------
step "Meta Model API key"
if [ -n "${META_MODEL_API_KEY:-}" ] || [ -n "${META_API_KEY:-}" ]; then
  ok "API key environment variable is set (value not shown)"
else
  warn "No META_MODEL_API_KEY in this shell. AI import is optional, but set it before AI work:"
  echo "       macOS/zsh:  echo 'export META_MODEL_API_KEY=\"your-key\"' >> ~/.zshrc && source ~/.zshrc"
fi

# ---------- 7. Playwright (optional, for JavaScript-heavy sites) ----------
if [ "$WITH_PLAYWRIGHT" -eq 1 ]; then
  step "Playwright (rendered-page capture)"
  if [ "$CHECK_ONLY" -eq 0 ]; then
    python -m pip install -q playwright && python -m playwright install chromium \
      && ok "Playwright + Chromium installed" || bad "Playwright install failed"
  fi
  python -c "import playwright" 2>/dev/null && ok "Playwright import verified" || warn "Playwright not importable"
fi

# ---------- 8. Port and syntax ----------
step "Checks"
[ -f app.py ] && (python -m py_compile app.py && ok "app.py compiles (syntax OK)" || bad "app.py has syntax errors")
[ -f m0.py ] && (python -m py_compile m0.py && ok "m0.py compiles (syntax OK)" || bad "m0.py has syntax errors")
python - <<'PY' && ok "Port 8000 is free" || warn "Port 8000 is already in use (an earlier server may be running)"
import socket, sys
s = socket.socket()
try:
    s.bind(("127.0.0.1", 8000)); s.close()
except OSError:
    sys.exit(1)
PY

# ---------- Summary ----------
echo
echo "============================================================"
echo "SUMMARY: $PASS passed, $WARN warnings, $FAIL failures"
echo "============================================================"
if [ "$FAIL" -gt 0 ]; then
  echo "Fix the [FAIL] items above, then re-run: ./setup.sh"
  exit 1
fi
echo "Start the app with:"
echo "  source .venv/bin/activate"
echo "  python -m uvicorn app:app --reload --port 8000"
echo "Then open http://localhost:8000  and  http://localhost:8000/api/capabilities"

if [ "$RUN_APP" -eq 1 ]; then
  echo; echo "Starting AppFactory..."
  exec python -m uvicorn app:app --reload --port 8000
fi