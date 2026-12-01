"""Download Fort Bend County (TX, FIPS 48157) HMDA public LAR from the CFPB Data Browser API.

Writes data/fort_bend_<year>.csv plus data/fort_bend_<year>.manifest.json (URL, UTC access time,
SHA-256, byte size, row count) so the exact file used for the audit can be identified later.

Usage:  python fetch_data.py                  # 2023 only (the pilot file)
        python fetch_data.py --years 2024 2025   # extra years for the replication check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

URL_TEMPLATE = (
    "https://ffiec.cfpb.gov/v2/data-browser-api/view/csv"
    "?states=TX&counties=48157&years={year}"
)
DATA_DIR = Path(__file__).parent / "data"
MAX_TRIES = 4
TIMEOUT_S = 120

log = logging.getLogger("fetch")


def download(url: str, dest: Path) -> bytes:
    """Fetch url with retry and exponential backoff. Returns the body bytes."""
    last: Exception | None = None
    for attempt in range(1, MAX_TRIES + 1):
        try:
            # No custom User-Agent on purpose: during the pilot a custom UA string got HTTP 403 from the
            # server while the library default and curl both got 200 (logged in the planning document).
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:  # follows the 301 to files.ffiec.cfpb.gov
                body = resp.read()
            if not body.startswith(b"activity_year,"):
                raise ValueError("response does not look like the HMDA LAR csv (header mismatch)")
            return body
        except urllib.error.HTTPError as exc:
            if exc.code != 429 and 400 <= exc.code < 500:
                raise RuntimeError(f"HTTP {exc.code} from the server; retrying will not help") from exc
            last = exc
            wait = 2**attempt
            log.warning("attempt %d/%d failed: %s (retry in %ds)", attempt, MAX_TRIES, exc, wait)
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last = exc
            wait = 2**attempt
            log.warning("attempt %d/%d failed: %s (retry in %ds)", attempt, MAX_TRIES, exc, wait)
            time.sleep(wait)
    raise RuntimeError(f"download failed after {MAX_TRIES} attempts: {last}")


def fetch_year(year: str) -> None:
    url = URL_TEMPLATE.format(year=year)
    out = DATA_DIR / f"fort_bend_{year}.csv"
    manifest_path = out.with_suffix(".manifest.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    body = download(url, out)
    tmp = out.with_suffix(".tmp")
    tmp.write_bytes(body)
    tmp.replace(out)  # atomic: never leave a half-written csv behind
    rows = body.count(b"\n") - 1
    manifest = {
        "url": url,
        "accessed_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "sha256": hashlib.sha256(body).hexdigest(),
        "bytes": len(body),
        "approx_rows_by_newline": rows,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2))
    log.info("saved %s (%d bytes) sha256=%s", out, len(body), manifest["sha256"][:12])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs="*", default=["2023"])
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for year in args.years:
        fetch_year(year)


if __name__ == "__main__":
    main()
