#!/usr/bin/env python3
"""Apply custom app name to the Windows executable version info.

Reads custom-config/custom.txt (base64: 64-byte Ed25519 signature + JSON),
takes its app-name and rewrites the Flutter Runner.rc VERSIONINFO block so
the built rustdesk.exe reports the customer's name instead of RustDesk.
FileVersion/ProductVersion are left untouched (used by update checks).
"""
import base64
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

CUSTOM_TXT = Path("./custom-config/custom.txt")
RUNNER_RC = Path("flutter/windows/runner/Runner.rc")


def read_app_name() -> str:
    if not CUSTOM_TXT.exists():
        return ""
    try:
        raw = base64.b64decode(CUSTOM_TXT.read_text().strip())
        return json.loads(raw[64:]).get("app-name") or ""
    except Exception:
        return ""


def sanitize(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip(" .")[:50]


def main() -> int:
    name = sanitize(read_app_name())
    if not name:
        print("No custom app name; keep default Windows version info")
        return 0
    if not RUNNER_RC.exists():
        print(f"WARN: {RUNNER_RC} not found; skip version info")
        return 0

    text = RUNNER_RC.read_text(encoding="utf-8")
    values = {
        "CompanyName": name,
        "FileDescription": f"{name} Remote Desktop",
        "InternalName": name,
        "LegalCopyright": f"Copyright © {datetime.now(timezone.utc).year} {name}. All rights reserved.",
        "OriginalFilename": f"{name}.exe",
        "ProductName": name,
    }
    for key, value in values.items():
        text, count = re.subn(
            rf'(VALUE "{key}",\s*)"[^"]*"',
            lambda m, v=value: m.group(1) + '"' + v + '"',
            text,
            count=1,
        )
        if count == 0:
            print(f"WARN: {key} not found in Runner.rc")
    RUNNER_RC.write_text(text, encoding="utf-8")
    print(
        "Patched Runner.rc: "
        + ", ".join(f"{k}={v}" for k, v in values.items())
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
