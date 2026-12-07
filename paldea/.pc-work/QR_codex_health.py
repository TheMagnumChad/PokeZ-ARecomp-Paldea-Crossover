#!/usr/bin/env python3
"""Read-only summary of Codex /responses HTTP status logs."""
import argparse, collections, datetime as dt, json, re, shutil, sqlite3, tempfile
from pathlib import Path

STATUS_RE = re.compile(r"/responses.*?status=(\d{3})")
THREAD_RE = re.compile(r"(?:thread_id|conversation\.id)=([^\s}:]+)")
LENGTH_RE = re.compile(r'content-length["\s:=]+["\']?(\d+)', re.I)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-n", "--minutes", type=int, default=60)
    ap.add_argument("--json", action="store_true", help="print full structured report")
    args = ap.parse_args()
    source = Path.home() / ".codex" / "logs_2.sqlite"
    if args.minutes < 1:
        ap.error("minutes must be positive")
    with tempfile.TemporaryDirectory(prefix="codex-health-") as td:
        dest = Path(td) / source.name
        for suffix in ("", "-wal", "-shm"):
            original = Path(str(source) + suffix)
            if original.exists():
                shutil.copy2(original, Path(str(dest) + suffix))
        db = sqlite3.connect(dest.as_uri() + "?mode=ro", uri=True)
        now = int(dt.datetime.now(dt.timezone.utc).timestamp())
        start = now - args.minutes * 60
        events = []
        for ts, body, logged_thread, size in db.execute(
            "SELECT ts, feedback_log_body, thread_id, estimated_bytes FROM logs "
            "WHERE target='codex_http_client::client' AND feedback_log_body LIKE '%/responses%' AND ts>=? ORDER BY ts", (start,)):
            body = body or ""
            match = STATUS_RE.search(body)
            if not match:
                continue
            status = int(match.group(1))
            threads = THREAD_RE.findall(body)
            thread = threads[-1] if threads else logged_thread
            events.append({"ts": ts, "utc": dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(),
                           "status": status, "thread_id": thread,
                           "content_length": int(LENGTH_RE.search(body).group(1)) if LENGTH_RE.search(body) else None,
                           "estimated_request_bytes": size})
        db.close()
    minute_counts = collections.defaultdict(collections.Counter)
    failures = []
    for e in events:
        minute = dt.datetime.fromtimestamp(e["ts"], dt.timezone.utc).strftime("%Y-%m-%d %H:%MZ")
        minute_counts[minute][str(e["status"])] += 1
        if e["status"] == 400 or e["status"] == 429 or e["status"] >= 500:
            failures.append(e)
    by_thread = collections.Counter(e["thread_id"] for e in failures if e["thread_id"])
    if len(failures) >= 2:
        span = failures[-1]["ts"] - failures[0]["ts"]
    else:
        span = 0
    if len(failures) >= 2 and span <= 60 and len(by_thread) >= 2:
        diagnosis = f"edge-blip pattern: {len(failures)} failures / {len(by_thread)} threads in {span}s"
    elif by_thread and max(by_thread.values()) >= 2:
        diagnosis = "repeat-thread pattern: " + ", ".join(f"{t} ({n})" for t, n in by_thread.most_common())
    elif failures:
        diagnosis = "isolated failures; insufficient evidence to classify"
    else:
        diagnosis = "no 400/429/5xx failures in window"
    report = {"window_minutes": args.minutes, "responses": len(events), "status_counts_per_minute":
              {m: dict(c) for m, c in sorted(minute_counts.items())}, "failures": failures,
              "diagnosis": diagnosis}
    repeats = [t for t, n in by_thread.items() if n >= 2]
    if repeats:
        report["repeated_thread_last_request_bytes"] = {t: next(e["estimated_request_bytes"] for e in reversed(events)
            if e["thread_id"] == t) for t in repeats}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"/responses in last {args.minutes}m: {len(events)}")
        minute_summary = " | ".join(minute + " " + ",".join(f"{k}={v}" for k, v in sorted(counts.items()))
                                   for minute, counts in sorted(minute_counts.items()))
        print("per-minute status counts: " + minute_summary)
        for e in failures:
            print(f"FAIL {e['utc']} status={e['status']} content-length={e['content_length']} thread_id={e['thread_id']}")
        print("diagnosis: " + diagnosis)
        for t in repeats:
            print(f"last logged request size thread {t}: {report['repeated_thread_last_request_bytes'][t]} bytes")

if __name__ == "__main__":
    main()

