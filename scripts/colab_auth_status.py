#!/usr/bin/env python3
"""Print Colab auth status. Do not allocate a GPU here — that burns Google AI Pro CU."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    colab = shutil.which("colab") or str(ROOT / ".venv" / "bin" / "colab")
    if not Path(colab).is_file():
        print("COLAB_CLI=missing")
        return 1
    print("colab_bin", colab)
    r = subprocess.run(
        [colab, "--auth=adc", "sessions"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    out = (r.stdout or "") + (r.stderr or "")
    if "authorize" in out.lower() or "authorization code" in out.lower():
        print("COLAB_AUTH=needed")
        print(
            "In a local terminal (browser login), using this repo's Cloud SDK:\n"
            "  export PATH=\"$PWD/vendor/google-cloud-sdk/bin:$PATH\"\n"
            "  gcloud auth application-default login --scopes="
            "openid,https://www.googleapis.com/auth/cloud-platform,"
            "https://www.googleapis.com/auth/userinfo.email,"
            "https://www.googleapis.com/auth/colaboratory\n"
            "Then: colab --auth=adc new -s gemma-eval --gpu L4"
        )
        return 1
    print(out.strip() or f"exit {r.returncode}")
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
