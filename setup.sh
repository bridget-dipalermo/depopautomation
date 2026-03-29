#!/bin/bash
# depop-autolist setup script
# Run once to configure everything. Safe to re-run.

set -e

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
ICLOUD_DEPOP="$HOME/Library/Mobile Documents/com~apple~CloudDocs/Depop"
ENV_FILE="$REPO_DIR/.env"
PLIST_LABEL="com.depop-autolist.daemon"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_LABEL.plist"
LOG_PATH="$REPO_DIR/data/daemon.log"

BOLD="\033[1m"
GREEN="\033[0;32m"
YELLOW="\033[0;33m"
RED="\033[0;31m"
RESET="\033[0m"

info()    { echo -e "${BOLD}▶ $1${RESET}"; }
success() { echo -e "${GREEN}✓ $1${RESET}"; }
warn()    { echo -e "${YELLOW}⚠ $1${RESET}"; }
error()   { echo -e "${RED}✗ $1${RESET}"; exit 1; }
prompt()  { echo -e "${BOLD}$1${RESET}"; }

echo ""
echo -e "${BOLD}depop-autolist setup${RESET}"
echo "────────────────────────────────────────"
echo ""

# ── 1. Check Python ──────────────────────────────────────────────────────────
info "Checking Python version..."
PYTHON=""
for cmd in python3.13 python3.12 python3.11 python3; do
    if command -v "$cmd" &>/dev/null; then
        version=$("$cmd" -c 'import sys; print(sys.version_info[:2])')
        if "$cmd" -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' 2>/dev/null; then
            PYTHON="$cmd"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    error "Python 3.11+ is required but not found.\nInstall it from https://www.python.org/downloads/ and re-run this script."
fi
success "Found $($PYTHON --version)"

# ── 2. Install package ───────────────────────────────────────────────────────
info "Installing depop-autolist..."
cd "$REPO_DIR"
$PYTHON -m pip install -e . -q
success "Package installed"

# Find the installed CLI
DAEMON_CMD=$(command -v depop-autolist 2>/dev/null || $PYTHON -m pip show depop-autolist 2>/dev/null | grep Location | awk '{print $2}' | xargs -I{} echo "{}/bin/depop-autolist")
if [ ! -f "$DAEMON_CMD" ]; then
    # Try common pip script locations
    for loc in "$HOME/.local/bin/depop-autolist" "/usr/local/bin/depop-autolist" "/opt/homebrew/bin/depop-autolist"; do
        if [ -f "$loc" ]; then DAEMON_CMD="$loc"; break; fi
    done
fi
if [ -z "$DAEMON_CMD" ] || [ ! -f "$DAEMON_CMD" ]; then
    DAEMON_CMD=$(command -v depop-autolist)
fi

# ── 3. Create iCloud watch folder ────────────────────────────────────────────
info "Setting up iCloud watch folder..."
mkdir -p "$ICLOUD_DEPOP"
success "iCloud Drive → Depop folder ready"
echo "   On your iPhone: Files app → iCloud Drive → Depop"
echo ""

# ── 4. Configure .env ────────────────────────────────────────────────────────
info "Configuring .env..."
echo ""

if [ -f "$ENV_FILE" ]; then
    warn ".env already exists."
    read -r -p "   Overwrite it? (y/N): " overwrite
    if [[ ! "$overwrite" =~ ^[Yy]$ ]]; then
        echo "   Keeping existing .env."
        SKIP_ENV=true
    fi
fi

if [ -z "$SKIP_ENV" ]; then
    echo ""
    prompt "Anthropic API key (get one at console.anthropic.com):"
    read -r -p "  sk-ant-... : " ANTHROPIC_KEY
    [ -z "$ANTHROPIC_KEY" ] && error "Anthropic API key is required."

    echo ""
    prompt "Depop email address:"
    read -r -p "  Email: " DEPOP_EMAIL
    [ -z "$DEPOP_EMAIL" ] && error "Depop email is required."

    echo ""
    prompt "Depop username (your @handle, without the @):"
    read -r -p "  Username: " DEPOP_USERNAME
    [ -z "$DEPOP_USERNAME" ] && error "Depop username is required."

    echo ""
    warn "Gmail setup is optional but recommended."
    echo "   The tool logs into Depop via a magic link sent to your email."
    echo "   Gmail lets it fetch that link automatically — no manual copy/paste."
    echo "   Without it, you'll need to manually click the link each time your session expires."
    echo ""
    echo "   ── Step 1: Enable IMAP in Gmail ──────────────────────────────────"
    echo "   1. Open Gmail in your browser"
    echo "   2. Click the gear icon (top right) → 'See all settings'"
    echo "   3. Go to the 'Forwarding and POP/IMAP' tab"
    echo "   4. Under 'IMAP access', select 'Enable IMAP'"
    echo "   5. Click 'Save Changes'"
    echo ""
    echo "   ── Step 2: Create a Gmail App Password ───────────────────────────"
    echo "   1. Go to myaccount.google.com/apppasswords"
    echo "      (you may need to sign in)"
    echo "   2. Under 'App name', type anything (e.g. depop-autolist)"
    echo "   3. Click Create"
    echo "   4. Google gives you a 16-character password like: abcd efgh ijkl mnop"
    echo "   5. Copy it — you'll paste it below"
    echo ""
    echo "   Note: If you don't see App Passwords, enable 2-Step Verification first:"
    echo "   myaccount.google.com/signinoptions/twosv"
    echo ""
    read -r -p "   Set up Gmail auto-login? (y/N): " setup_gmail
    GMAIL_ADDRESS=""
    GMAIL_APP_PASSWORD=""
    if [[ "$setup_gmail" =~ ^[Yy]$ ]]; then
        echo ""
        prompt "Gmail address (the one your Depop magic link emails go to):"
        read -r -p "  Email: " GMAIL_ADDRESS
        echo ""
        prompt "Gmail App Password (the 16-character code from myaccount.google.com/apppasswords):"
        echo "   It looks like: abcd efgh ijkl mnop — spaces are fine, paste it exactly"
        read -r -p "  App password: " GMAIL_APP_PASSWORD
    fi

    # Write .env
    WATCH_DIR_ESCAPED="${ICLOUD_DEPOP// /\\ }"
    cat > "$ENV_FILE" <<EOF
# depop-autolist — generated by setup.sh

WATCH_DIR=$ICLOUD_DEPOP
ANTHROPIC_API_KEY=$ANTHROPIC_KEY
DEPOP_EMAIL=$DEPOP_EMAIL
DEPOP_USERNAME=$DEPOP_USERNAME

# Gmail (optional — only used if session expires)
GMAIL_ADDRESS=$GMAIL_ADDRESS
GMAIL_APP_PASSWORD=$GMAIL_APP_PASSWORD

# Defaults (change if needed)
CLAUDE_MODEL=claude-haiku-4-5-20251001
CONVERTED_DIR=./data/converted
CHROME_PROFILE_DIR=./data/chrome_profile
STATE_DB_PATH=./data/state.db
ANALYTICS_PATH=./data/analytics.json
INSIGHTS_PATH=./data/insights.json
GROUPING_STRATEGY=sequential
PHOTOS_PER_ITEM_MIN=2
PHOTOS_PER_ITEM_MAX=6
PRICE_FLOOR=10
SEARCH_RESULT_COUNT=15
AUTO_SUBMIT=true
MAGIC_LINK_TIMEOUT_SECONDS=300
REFRESH_AFTER_DAYS=7
REFRESH_MAX_COUNT=3
ANALYTICS_INTERVAL_HOURS=24
DAEMON_POLL_SECONDS=30
EOF
    success ".env written"
fi

echo ""

# ── 5. First login ───────────────────────────────────────────────────────────
info "Logging into Depop..."
echo "   A Chrome window will open. Log into your Depop account."
echo "   The session will be saved so you won't need to log in again."
echo ""
read -r -p "   Press Enter to open Chrome and log in... "
cd "$REPO_DIR"

# Write login script to a temp file so stdin stays connected to the terminal
# (heredoc would hijack stdin and break input() prompts)
TMPPY=/tmp/depop_login_setup.py
rm -f "$TMPPY"
cat > "$TMPPY" <<'PYEOF'
import sys, os
sys.path.insert(0, os.getcwd())
from config import cfg
from depop_autolist.browser.driver import make_driver
from depop_autolist.browser.auth import ensure_logged_in
driver = make_driver(cfg.chrome_profile_dir)
ensure_logged_in(driver, cfg.depop_email, cfg.gmail_address, cfg.gmail_app_password, cfg.magic_link_timeout)
driver.quit()
print("Session saved.")
PYEOF
$PYTHON "$TMPPY"
rm -f "$TMPPY"
success "Logged in — session saved to data/chrome_profile/"
echo ""

# ── 6. Auto-start on Mac login ───────────────────────────────────────────────
info "Auto-start daemon on Mac login..."
echo "   This makes the daemon start automatically when you turn on your Mac."
echo "   You'll never need to open a terminal to run it."
echo ""
read -r -p "   Set up auto-start? (Y/n): " setup_autostart

if [[ ! "$setup_autostart" =~ ^[Nn]$ ]]; then
    mkdir -p "$HOME/Library/LaunchAgents"
    mkdir -p "$REPO_DIR/data"

    cat > "$PLIST_PATH" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$PLIST_LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>$DAEMON_CMD</string>
        <string>daemon</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$REPO_DIR</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>$LOG_PATH</string>
    <key>StandardErrorPath</key>
    <string>$LOG_PATH</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin:$HOME/.local/bin</string>
    </dict>
</dict>
</plist>
EOF

    # Unload existing if running, then load
    launchctl unload "$PLIST_PATH" 2>/dev/null || true
    launchctl load "$PLIST_PATH"
    success "Daemon will start automatically on Mac login"
    echo "   Logs: $LOG_PATH"
    echo "   To stop:  launchctl unload \"$PLIST_PATH\""
    echo "   To start: launchctl load \"$PLIST_PATH\""
else
    echo "   Skipped. Run manually with: depop-autolist daemon"
fi

echo ""
echo "────────────────────────────────────────"
echo -e "${GREEN}${BOLD}Setup complete!${RESET}"
echo ""
echo "Your daily workflow:"
echo "  1. Take photos on iPhone"
echo "  2. Files app → iCloud Drive → Depop → add photos"
echo "  3. Done — listings post automatically"
echo ""
echo "Useful commands:"
echo "  depop-autolist status    # see what's been posted"
echo "  tail -f $LOG_PATH  # watch daemon logs"
echo ""
