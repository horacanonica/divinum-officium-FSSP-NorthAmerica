"""Render published Ordo snapshots offline; never request the public server."""
import argparse
from datetime import date
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlencode

ROOT = Path("/var/www")
REGISTRY = ROOT / "web/www/Tabulae"
SCRIPT = ROOT / "web/cgi-bin/horas/kalendar.pl"
DEFAULTS = [
    "Rubrics 1960 - Sacramento",
    "Rubrics 1960 - FSSP USA",
    "Rubrics 1960 - FSSP",
    "Rubrics 1960 - 1960",
]
LIMIT = 4 * 1024 * 1024


def cache_names(registry):
    by_name = {}
    by_key = {}
    for path in (registry / "data.txt", registry / "data.particular.txt"):
        if not path.is_file():
            continue
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                name, sep, _ = line.partition(",")
                if not sep or not name or name.startswith("#") or name == "version":
                    continue
                if name in by_name:
                    continue
                key = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
                by_name[name] = key
                by_key.setdefault(key, set()).add(name)
    return {name: key for name, key in by_name.items() if key and len(by_key[key]) == 1}


def extract_html(data):
    """Accept a complete CGI HTML page, not an error document or partial write."""
    if len(data) > LIMIT:
        raise ValueError("snapshot too large")
    parts = re.split(rb"\r?\n\r?\n", data, maxsplit=1)
    if len(parts) != 2:
        raise ValueError("missing CGI headers")
    headers, html = parts
    lower = headers.lower()
    content = html.lower()
    if (b"content-type: text/html" not in lower
            or re.search(rb"(?im)^status:(?!\s*200(?:\s|$))", headers)
            or b"<table" not in content or b"</html>" not in content):
        raise ValueError("incomplete or non-HTML response")
    html.decode("utf-8")
    return html


def render(parent, year, version, key):
    target = parent / f"{year}-{key}.html"
    if target.is_file() and not target.is_symlink() and target.stat().st_size:
        return
    query = urlencode({"kmonth": 14, "kyear": year, "version": version})
    env = dict(os.environ, GATEWAY_INTERFACE="CGI/1.1", REQUEST_METHOD="GET",
               QUERY_STRING=query, SCRIPT_NAME="/cgi-bin/horas/kalendar.pl",
               PATH_INFO="/cgi-bin/horas/kalendar.pl",
               SERVER_PROTOCOL="HTTP/1.1", SERVER_NAME="localhost",
               PERL5LIB=str(ROOT / "web/cgi-bin"))
    for name in ("HTTP_COOKIE", "CONTENT_LENGTH", "CONTENT_TYPE", "PERL5OPT"):
        env.pop(name, None)
    identity = {"user": "www-data", "group": "www-data", "extra_groups": []} if os.geteuid() == 0 else {}
    with tempfile.TemporaryFile(dir=parent) as out:
        result = subprocess.run(["nice", "-n", "10", "perl", str(SCRIPT)], cwd=SCRIPT.parent,
                                env=env, stdout=out, stderr=subprocess.DEVNULL,
                                timeout=120, check=False, **identity)
        if result.returncode:
            raise ValueError("calendar renderer failed")
        out.seek(0)
        html = extract_html(out.read(LIMIT + 1))
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=parent, prefix=".ordo-", delete=False) as out:
            temp = Path(out.name)
            out.write(html)
            os.fchmod(out.fileno(), 0o644)
        temp.replace(target)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, action="append")
    parser.add_argument("--version", action="append")
    args = parser.parse_args()
    years = args.year or [date.today().year, date.today().year + 1]
    versions = args.version or DEFAULTS
    if any(not 1583 <= year <= 9999 for year in years):
        parser.error("year must be between 1583 and 9999")
    if len(years) * len(versions) > 16:
        parser.error("at most 16 snapshots per run")
    revision = json.loads((ROOT / "web/buildinfo").read_text(encoding="utf-8"))["commit"]
    if not re.fullmatch(r"[0-9a-f]{40,64}", revision):
        raise ValueError("invalid image revision")
    cache = ROOT / "web/ordo-cache"
    cache.mkdir(exist_ok=True)
    with (cache / ".warm.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        keys = cache_names(REGISTRY)
        parent = cache / revision
        parent.mkdir(exist_ok=True, mode=0o755)
        failures = 0
        for year in dict.fromkeys(years):
            for version in dict.fromkeys(versions):
                try:
                    render(parent, year, version, keys[version])
                    print(f"Ordo available: {year} {version}", flush=True)
                except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
                    failures += 1
                    print(f"Ordo snapshot not generated: {year} {version}", flush=True)
    return int(failures != 0)


if __name__ == "__main__":
    raise SystemExit(main())
