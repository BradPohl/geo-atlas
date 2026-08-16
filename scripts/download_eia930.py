import os
import time

import requests

BASE_URL = "https://www.eia.gov/opendata/bulk"
EMAIL = "bpohlman54@gmail.com"

# EIA-930 raw data, published as bulk newline-delimited JSON inside a zip.
# "current" = 2019-present (~682MB zip / ~4.3GB uncompressed), updated twice
# daily. "pre2019" is a separate historical archive back to 2015.
DATASETS = {
    "current": "EBA.zip",
    "pre2019": "EBA-pre2019.zip",
}

HEADERS = {
    "User-Agent": "geo-atlas data pipeline 1.0",
    "From": EMAIL,
}

CHUNK_SIZE = 1024 * 1024  # 1 MiB
MAX_RETRIES = 5


def download(dataset="current", destination_dir="data/eia930"):
    """Download an EIA-930 bulk file, resuming/retrying on connection drops."""
    filename = DATASETS[dataset]
    uri = f"{BASE_URL}/{filename}"

    os.makedirs(destination_dir, exist_ok=True)
    filepath = os.path.join(destination_dir, filename)

    for attempt in range(1, MAX_RETRIES + 1):
        resume_from = os.path.getsize(filepath) if os.path.exists(filepath) else 0
        headers = dict(HEADERS)
        mode = "wb"
        if resume_from:
            headers["Range"] = f"bytes={resume_from}-"
            mode = "ab"

        try:
            with requests.get(uri, headers=headers, stream=True, timeout=30) as r:
                if r.status_code == 416:
                    print(f"{filepath} already fully downloaded.")
                    return filepath
                if r.status_code not in (200, 206):
                    print(f"Status Code: {r.status_code} | {uri}")
                    return None

                total = int(r.headers.get("Content-Length", 0)) + resume_from
                downloaded = resume_from
                with open(filepath, mode) as file:
                    for chunk in r.iter_content(chunk_size=CHUNK_SIZE):
                        if not chunk:
                            continue
                        file.write(chunk)
                        downloaded += len(chunk)
                        if total:
                            pct = downloaded / total
                            print(
                                f"\r{filename}: {pct:.1%} "
                                f"({downloaded // (1024 * 1024)} MiB / {total // (1024 * 1024)} MiB)",
                                end="",
                                flush=True,
                            )
            print()
            return filepath

        except (requests.exceptions.ChunkedEncodingError, requests.exceptions.ConnectionError) as e:
            wait = min(2 ** attempt, 60)
            print(f"\nDownload interrupted ({e}); retrying in {wait}s (attempt {attempt}/{MAX_RETRIES})...")
            time.sleep(wait)

    raise RuntimeError(f"Failed to download {uri} after {MAX_RETRIES} attempts")


def main():
    download("current")


if __name__ == "__main__":
    main()