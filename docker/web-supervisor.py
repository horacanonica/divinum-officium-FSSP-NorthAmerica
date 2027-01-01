"""Start Starman and recover when all workers stop responding."""
import os
import signal
import subprocess
import time
import urllib.request
from pathlib import Path

PORT = int(os.environ.get("PORT", "8080"))
WORKERS = int(os.environ.get("STARMAN_WORKERS", "3"))
# Recycle workers only after many requests so CGI recompilation stays rare,
# while still bounding any slow leak.
MAX_REQUESTS = int(os.environ.get("STARMAN_MAX_REQUESTS", "1000"))
STARTUP_GRACE = 60
INTERVAL = 30
# `/` is rewritten to the static homepage; a long timeout tolerates a queued
# worker on the shared CPU without treating slowness as death.
TIMEOUT = 25
FAILURE_LIMIT = 10
PROBE_PATH = "/"


def healthy():
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{PORT}{PROBE_PATH}", timeout=TIMEOUT
        ) as response:
            return response.status == 200
    except (OSError, ValueError):
        return False


def monitor(server, probe=healthy, sleep=time.sleep):
    """Return nonzero on sustained unresponsiveness or unexpected exit."""
    sleep(STARTUP_GRACE)
    failures = 0
    while server.poll() is None:
        if probe():
            failures = 0
        else:
            failures += 1
            print(f"[watchdog] HTTP probe failed ({failures}/{FAILURE_LIMIT})", flush=True)
            if failures >= FAILURE_LIMIT:
                print("[watchdog] Sustained failure; exiting for machine recovery", flush=True)
                return 1
        sleep(INTERVAL)
    return server.returncode or 1


def stop(server):
    if server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()


def main():
    subprocess.run(["cron"], check=True)
    server = subprocess.Popen([
        "starman", "--port", str(PORT), "--host", "0.0.0.0",
        "--workers", str(WORKERS), "--max-requests", str(MAX_REQUESTS),
        "--preload-app", "--user", "www-data", "--group", "www-data",
        "/var/www/app.psgi",
    ])

    def shutdown(signum, frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    try:
        # A persistent cache normally survives deployment. Avoid generating
        # all annual calendars at every startup; the nightly job warms them.
        cache_dir = Path("/var/www/web/ordo-cache")
        if os.environ.get("ORDO_WARM_ON_START", "1") == "1" and not any(cache_dir.glob("*.html")):
            with open("/var/log/ordo-cache-warm.log", "a") as log:
                subprocess.Popen(
                    ["sh", "-c", "sleep 60; exec /usr/local/bin/warm-ordo-cache.sh"],
                    stdout=log, stderr=subprocess.STDOUT,
                )
        return monitor(server)
    finally:
        stop(server)


if __name__ == "__main__":
    raise SystemExit(main())
