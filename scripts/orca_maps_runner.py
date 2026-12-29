"""Fixed Orca entry point. Emit a framed, compressed report for the Telegram bridge."""
import base64
import gzip
import json
from pathlib import Path
import re
import sys

import maps_tool


def main():
    request_id, payload = sys.argv[1:]
    if not re.fullmatch(r"[0-9a-f]{12}", request_id):
        raise ValueError("Invalid request ID")
    args = json.loads(base64.b64decode(payload, validate=True))
    report = json.loads(maps_tool.consultar(args))
    path = report.pop("csv", None)
    if path:
        report["csv_content"] = Path(path).read_text(encoding="utf-8-sig")
        report["csv_name"] = Path(path).name
    encoded = base64.b64encode(gzip.compress(json.dumps(report).encode())).decode()
    for offset in range(0, len(encoded), 40):
        print(f"MR{request_id}:{offset // 40:04d}:{encoded[offset:offset + 40]}", flush=True)
    print(f"MR{request_id}:END:{(len(encoded) + 39) // 40}", flush=True)


if __name__ == "__main__":
    main()
