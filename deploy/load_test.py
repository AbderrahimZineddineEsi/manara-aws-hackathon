"""Simple multi-threaded HTTP load generator for Dar Al-Oud Auto Scaling test.

Stretch Goal #3 (docs/decisions.md §8, §14, §27.5):
Pushes sustained read traffic through CloudFront to the Flask store (dynamic uncached
pages) so average EC2 CPUUtilization exceeds 40% for 5 minutes and Auto Scaling adds
servers automatically, then removes them once load stops.

Usage:
    python3 deploy/load_test.py --url https://d3tpjv12mjgmtd.cloudfront.net --workers 40 --seconds 420
"""
import argparse
import concurrent.futures
import random
import threading
import time
import urllib.error
import urllib.request

PATHS = [
    "/",
    "/?category=Oud+oils",
    "/?category=Dates",
    "/?category=Perfumes",
    "/?category=Bakhoor",
    "/product/1",
    "/product/4",
    "/product/16",
    "/product/23",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="https://d3tpjv12mjgmtd.cloudfront.net")
    parser.add_argument("--workers", type=int, default=40)
    parser.add_argument("--seconds", type=int, default=420)
    args = parser.parse_args()

    base = args.url.rstrip("/")
    stop_at = time.monotonic() + args.seconds
    lock = threading.Lock()
    stats = {"ok": 0, "err": 0, "lat_sum": 0.0}

    def worker():
        while time.monotonic() < stop_at:
            path = random.choice(PATHS)
            t0 = time.monotonic()
            try:
                with urllib.request.urlopen(base + path, timeout=10) as resp:
                    resp.read()
                    code = resp.status
                dt = time.monotonic() - t0
                with lock:
                    if 200 <= code < 400:
                        stats["ok"] += 1
                    else:
                        stats["err"] += 1
                    stats["lat_sum"] += dt
            except Exception:
                with lock:
                    stats["err"] += 1

    print(f"Load testing {base} with {args.workers} workers for {args.seconds}s (Ctrl+C to stop)...")
    t_start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(worker) for _ in range(args.workers)]
        try:
            while time.monotonic() < stop_at:
                time.sleep(15)
                elapsed = time.monotonic() - t_start
                with lock:
                    ok, err, lsum = stats["ok"], stats["err"], stats["lat_sum"]
                total = ok + err
                avg_ms = (lsum / ok * 1000) if ok else 0
                print(
                    f"[{int(elapsed):4d}s] ok={ok:6d}  err={err:4d}  "
                    f"rate={total / elapsed:6.1f} req/s  avg={avg_ms:5.0f} ms"
                )
        except KeyboardInterrupt:
            stop_at = 0
            print("\nStopping load test...")
        for f in futs:
            f.result()

    elapsed = time.monotonic() - t_start
    with lock:
        ok, err, lsum = stats["ok"], stats["err"], stats["lat_sum"]
    print(f"Done in {elapsed:.1f}s: ok={ok}, err={err}, avg_rate={(ok + err)/max(elapsed,1):.1f} req/s")


if __name__ == "__main__":
    main()
