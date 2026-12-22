
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$SCRIPT_DIR/kaavi.py"
DEST="/usr/local/bin/kaavi"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 is required."
    exit 1
fi

if [[ ! -f "$SOURCE" ]]; then
    echo "Error: kaavi.py not found."
    exit 1
fi

echo "[+] Installing KAAVI..."
sudo install -m 755 "$SOURCE" "$DEST"
hash -r

echo "[+] KAAVI installed successfully!"
echo "[+] Starting KAAVI..."
kaavi
