#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET_DIR="$HOME/Library/Keyboard Layouts"
BUNDLE="OzbekchaQ.bundle"

mkdir -p "$TARGET_DIR"

if [ ! -d "$SCRIPT_DIR/$BUNDLE" ]; then
  echo "Xato: $SCRIPT_DIR/$BUNDLE topilmadi. Avval 'python3 build_layout.py' ni ishga tushiring." >&2
  exit 1
fi

rm -rf "$TARGET_DIR/$BUNDLE"
cp -R "$SCRIPT_DIR/$BUNDLE" "$TARGET_DIR/$BUNDLE"
echo "Oʻrnatildi: $TARGET_DIR/$BUNDLE"

# Register with macOS Text Input Services if swift is available
if command -v swift >/dev/null 2>&1; then
  swift -e "
import Carbon
import Foundation
let url = URL(fileURLWithPath: \"$TARGET_DIR/$BUNDLE\")
_ = TISRegisterInputSource(url as CFURL)
" >/dev/null 2>&1 || true
fi

echo "Keyingi qadam: System Settings → Keyboard → Text Input → Input Sources → Edit → + → Uzbek / Others → Oʻzbekcha Q"
echo "(Agar roʻyxatda darhol koʻrinmasa, tizimdan chiqib qayta kiring / Log Out → Log In.)"
