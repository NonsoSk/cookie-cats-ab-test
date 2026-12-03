"""Download the raw experiment file and verify its checksum.

Usage:
    uv run python scripts/download_data.py
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

from abtest.data import RAW_SHA256, sha256

URL = "https://assets.datacamp.com/production/project_184/datasets/cookie_cats.csv"
TARGET = Path(__file__).resolve().parents[1] / "data" / "raw" / "cookie_cats.csv"


def main() -> None:
    if TARGET.exists() and sha256(TARGET) == RAW_SHA256:
        print(f"{TARGET.name} already present and verified.")
        return

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(URL, TARGET)  # noqa: S310
    digest = sha256(TARGET)
    if digest != RAW_SHA256:
        TARGET.unlink()
        raise SystemExit(f"Checksum mismatch: got {digest}. File removed.")
    print(f"Downloaded and verified {TARGET.name}.")


if __name__ == "__main__":
    main()
