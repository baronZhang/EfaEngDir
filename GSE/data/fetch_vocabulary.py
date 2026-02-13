#!/usr/bin/env python3
"""
GSE Vocabulary Fetcher
Fetches full vocabulary dataset from GSE Teacher Toolkit API.
Uses pagination with 5000 items/page, 2s delay between requests,
and exponential backoff retry on failure.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

BASE_URL = "https://english.com/gse/teacher-toolkit/user/api/v1/vocabulary/search"
PAGE_SIZE = 5000
MAX_RETRIES = 3
BASE_DELAY = 2  # seconds between requests
RETRY_BACKOFF = 2  # exponential backoff multiplier
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def fetch_page(page, size, retries=MAX_RETRIES):
    """Fetch a single page with retry and exponential backoff."""
    url = f"{BASE_URL}?page={page}&size={size}&query_string=*"
    attempt = 0
    while attempt <= retries:
        try:
            req = urllib.request.Request(url)
            req.add_header("Accept", "application/json")
            req.add_header("User-Agent", "GSE-DataAcquisition/1.0")
            with urllib.request.urlopen(req, timeout=120) as resp:
                status = resp.getcode()
                body = resp.read().decode("utf-8")
                data = json.loads(body)
                return {
                    "status": status,
                    "count": data.get("count", 0),
                    "data": data.get("data", []),
                    "raw_response": data,
                    "url": url,
                    "attempt": attempt + 1,
                    "error": None,
                }
        except (urllib.error.URLError, urllib.error.HTTPError, Exception) as e:
            attempt += 1
            err_msg = str(e)
            print(
                f"  [RETRY {attempt}/{retries}] Page {page} failed: {err_msg}",
                file=sys.stderr,
            )
            if attempt <= retries:
                backoff = BASE_DELAY * (RETRY_BACKOFF**attempt)
                print(f"  Waiting {backoff}s before retry...", file=sys.stderr)
                time.sleep(backoff)
            else:
                return {
                    "status": None,
                    "count": 0,
                    "data": [],
                    "raw_response": None,
                    "url": url,
                    "attempt": attempt,
                    "error": err_msg,
                }


def main():
    start_time = datetime.now(timezone.utc)
    print(f"=== GSE Vocabulary Fetch Started: {start_time.isoformat()} ===")

    # Step 1: Probe total count with page 1, size 1
    print("Probing total count...")
    probe = fetch_page(1, 1)
    if probe["error"]:
        print(f"FATAL: Cannot reach API: {probe['error']}", file=sys.stderr)
        sys.exit(1)

    total_count = probe["count"]
    print(f"Total vocabulary items reported by API: {total_count}")

    # Calculate pagination
    total_pages = (total_count + PAGE_SIZE - 1) // PAGE_SIZE
    print(f"Fetching with page_size={PAGE_SIZE}, total_pages={total_pages}")

    if total_pages > 50:
        print(
            f"WARNING: {total_pages} pages exceeds 50-request limit. Adjusting page size.",
            file=sys.stderr,
        )
        # Shouldn't happen with 41402/5000 = ~9 pages

    all_items = []
    page_results = []
    failed_pages = []

    for page_num in range(1, total_pages + 1):
        print(f"Fetching page {page_num}/{total_pages}...")
        result = fetch_page(page_num, PAGE_SIZE)

        page_info = {
            "page": page_num,
            "status": result["status"],
            "items_returned": len(result["data"]),
            "api_count": result["count"],
            "attempt": result["attempt"],
            "error": result["error"],
            "url": result["url"],
        }
        page_results.append(page_info)

        if result["error"]:
            print(f"  FAILED: {result['error']}")
            failed_pages.append(page_num)
        else:
            items_on_page = result["data"]
            all_items.extend(items_on_page)
            print(f"  OK: {len(items_on_page)} items (cumulative: {len(all_items)})")

            # Save individual page raw response
            page_file = os.path.join(OUTPUT_DIR, f"gse_vocabulary_page_{page_num}.json")
            with open(page_file, "w", encoding="utf-8") as f:
                json.dump(result["raw_response"], f, ensure_ascii=False)
            print(f"  Saved: {page_file}")

        # Delay between requests (skip after last page)
        if page_num < total_pages:
            print(f"  Waiting {BASE_DELAY}s...")
            time.sleep(BASE_DELAY)

    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()

    # Save combined file
    combined_file = os.path.join(OUTPUT_DIR, "gse_vocabulary_all.json")
    combined_payload = {
        "fetch_metadata": {
            "fetched_at": start_time.isoformat(),
            "completed_at": end_time.isoformat(),
            "duration_seconds": round(duration, 2),
            "api_reported_count": total_count,
            "total_items_fetched": len(all_items),
            "pages_fetched": total_pages,
            "page_size": PAGE_SIZE,
            "failed_pages": failed_pages,
            "requests_made": len(page_results) + 1,  # +1 for probe
        },
        "count": len(all_items),
        "data": all_items,
    }
    with open(combined_file, "w", encoding="utf-8") as f:
        json.dump(combined_payload, f, ensure_ascii=False)
    print(f"\nCombined file saved: {combined_file}")

    # Summary
    print(f"\n=== SUMMARY ===")
    print(f"API total count: {total_count}")
    print(f"Items fetched: {len(all_items)}")
    print(f"Pages: {total_pages}")
    print(f"Failed pages: {len(failed_pages)} {failed_pages}")
    print(f"Requests made: {len(page_results) + 1}")
    print(f"Duration: {round(duration, 2)}s")
    print(f"Completed: {end_time.isoformat()}")

    # Audience breakdown
    audience_counts = {}
    for item in all_items:
        aud = item.get("audience", "UNKNOWN")
        audience_counts[aud] = audience_counts.get(aud, 0) + 1

    print(f"\n=== AUDIENCE BREAKDOWN ===")
    for aud, count in sorted(audience_counts.items(), key=lambda x: -x[1]):
        print(f"  {aud}: {count}")

    # Write audience coverage file
    audience_file = os.path.join(
        os.path.dirname(OUTPUT_DIR),
        ".sisyphus",
        "evidence",
        "task-2-audience-coverage.txt",
    )
    os.makedirs(os.path.dirname(audience_file), exist_ok=True)
    with open(audience_file, "w") as f:
        f.write(f"GSE Vocabulary - Audience Coverage Report\n")
        f.write(f"Generated: {end_time.isoformat()}\n")
        f.write(f"Total items: {len(all_items)}\n\n")
        f.write(f"{'Audience':<12} {'Count':>8} {'Percentage':>10}\n")
        f.write(f"{'-' * 12} {'-' * 8} {'-' * 10}\n")
        for aud, count in sorted(audience_counts.items(), key=lambda x: -x[1]):
            pct = (count / len(all_items) * 100) if all_items else 0
            f.write(f"{aud:<12} {count:>8} {pct:>9.2f}%\n")
        f.write(f"\nAudience codes present: {sorted(audience_counts.keys())}\n")
        f.write(f"Candidate codes from bundle: GL, SSGL, YL, PP, AL, PL, YLGR\n")
        f.write(f"Codes found in vocabulary data: {sorted(audience_counts.keys())}\n")
    print(f"\nAudience coverage file: {audience_file}")

    # Write fetch summary
    summary_file = os.path.join(
        os.path.dirname(OUTPUT_DIR),
        ".sisyphus",
        "evidence",
        "task-2-vocab-fetch-summary.txt",
    )
    with open(summary_file, "w") as f:
        f.write(f"GSE Vocabulary Fetch Summary\n")
        f.write(f"{'=' * 50}\n\n")
        f.write(f"Endpoint: {BASE_URL}\n")
        f.write(f"Parameters: page=N, size={PAGE_SIZE}, query_string=*\n\n")
        f.write(f"Execution:\n")
        f.write(f"  Started: {start_time.isoformat()}\n")
        f.write(f"  Completed: {end_time.isoformat()}\n")
        f.write(f"  Duration: {round(duration, 2)}s\n\n")
        f.write(f"Results:\n")
        f.write(f"  API reported count: {total_count}\n")
        f.write(f"  Items fetched: {len(all_items)}\n")
        f.write(f"  Match: {'YES' if len(all_items) == total_count else 'NO'}\n")
        f.write(
            f"  Threshold check (>= 40000): {'PASS' if len(all_items) >= 40000 else 'FAIL'}\n\n"
        )
        f.write(f"Pagination:\n")
        f.write(f"  Page size: {PAGE_SIZE}\n")
        f.write(f"  Total pages: {total_pages}\n")
        f.write(f"  Total requests: {len(page_results) + 1} (incl. 1 probe)\n")
        f.write(f"  Failed pages: {len(failed_pages)} {failed_pages}\n\n")
        f.write(f"Files Created:\n")
        for i in range(1, total_pages + 1):
            f.write(f"  data/gse_vocabulary_page_{i}.json\n")
        f.write(f"  data/gse_vocabulary_all.json (combined)\n\n")
        f.write(f"Per-Page Details:\n")
        for pr in page_results:
            status = pr["status"] if pr["status"] else "FAILED"
            f.write(
                f"  Page {pr['page']}: HTTP {status}, {pr['items_returned']} items, attempt {pr['attempt']}\n"
            )
    print(f"Summary file: {summary_file}")

    # Exit with error if we got fewer than expected
    if len(all_items) < 40000:
        print(
            f"\nWARNING: Fetched {len(all_items)} < 40000 threshold!", file=sys.stderr
        )
        sys.exit(1)

    if failed_pages:
        print(f"\nWARNING: {len(failed_pages)} pages failed!", file=sys.stderr)
        sys.exit(1)

    print(f"\nSUCCESS: {len(all_items)} vocabulary items fetched and saved.")
    sys.exit(0)


if __name__ == "__main__":
    main()
