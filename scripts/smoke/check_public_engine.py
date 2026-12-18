#!/usr/bin/env python3
"""Benign smoke checks against a local Docker engine, never a live site."""
import argparse
import calendar
import csv
import datetime as dt
import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

HOST = "http://127.0.0.1:18080"
ORDO_LANE = Lock()
ROW = re.compile(r"""callbrevi\('(\d\d)-(\d\d)-(\d{4})'\);">\d+</A></TD>(.*?)</TR>""", re.S)
TAG = re.compile(r"<[^>]*>")
ERROR = re.compile(
    r"Unknown (?:version|language):|\b(?:file|Psalm\d+|GABC score)\b[^\n]{0,180}\bnot found\b"
    r"|\bcannot open\b|\bUse of uninitialized value\b|\bWide character in (?:print|say)\b"
    r"|\bat /var/www/[^\n]+ line \d+", re.I)
DATES = {2026: ("02-22", "02-23", "03-29", "04-02", "04-03", "04-04", "04-05", "06-29", "06-30", "12-12", "12-13"),
         2028: ("02-29", "04-09", "04-13", "04-14", "04-15", "04-16")}
HOURS = ("prayMatutinum", "prayLaudes", "prayVesperae", "prayCompletorium")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def get(path, **params):
    req = Request(HOST + "/cgi-bin/" + path + "?" + urlencode(params))
    with build_opener(NoRedirect()).open(req, timeout=120) as resp:
        if resp.status != 200 or resp.headers.get_content_type() != "text/html":
            raise ValueError(f"status={resp.status}, type={resp.headers.get_content_type()}")
        cap = 4 * 1024 * 1024
        raw = resp.read(cap + 1)
    if not 0 < len(raw) <= cap:
        raise ValueError("unexpected response size")
    page = raw.decode("utf-8")
    visible = html.unescape(TAG.sub(" ", page))
    if match := ERROR.search(visible):
        scope = " ".join(f"{key}={params[key]}" for key in ("date", "kyear", "command", "version") if key in params)
        excerpt = re.sub(r"\s+", " ", visible[max(0, match.start()-100):match.end()+160]).strip()
        raise ValueError(f"{path} {scope}: rendering diagnostic: {excerpt}")
    return page, visible

def menu(path):
    content = Path(path).read_text(encoding="utf-8")
    # [versions] is followed by its single comma-separated line.
    line = content.split("[versions]\n", 1)[1].splitlines()[0]
    return {s.strip() for value in line.split(",") for s in value.split("/") if s.strip()}

def versions():
    parents = {}
    for file in ("data.txt", "data.particular.txt"):
        path = Path("web/www/Tabulae") / file
        if not path.is_file() and file == "data.particular.txt":
            continue
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.reader(f):
                if not row or row[0] == "version" or row[0].startswith("#"):
                    continue
                parents[row[0]] = row[4] if len(row) > 4 else None
    office = menu("web/www/horas/horas.dialog")
    missa = menu("web/www/missa/missa.dialog")
    overlay_path = Path("web/www/horas/horas.particular.versions")
    if overlay_path.is_file():
        overlay = {s.strip() for s in overlay_path.read_text(encoding="utf-8").split(",") if s.strip()}
        office |= overlay
        missa |= overlay
    gen = set(json.loads(Path("fssp/generated_manifest.json").read_text())["versions"])
    if not gen:
        raise ValueError("empty generated calendar manifest")
    def lineage(v):
        seen = set()
        while v:
            if v in seen:
                raise ValueError(f"calendar inheritance cycle: {v}")
            seen.add(v)
            v = parents.get(v)
        return seen
    selected = gen | {"Rubrics 1960 - 1960", "Rubrics 1960 - USA 1960"} | {
        v for v in office & parents.keys() if "Rubrics 1960 - FSSP" in lineage(v)
    }
    for label, registered in (("mapping", parents.keys()), ("Office", office), ("Missa", missa)):
        if missing := selected - registered:
            raise ValueError(f"Unregistered {label} calendar(s): {sorted(missing)}")
    return sorted(selected)

def check_year(v, year):
    # The server reserves one lane for costly calendar renders. Keep this
    # correctness test serial for annual renders while ordinary reads overlap.
    with ORDO_LANE:
        page, _ = get("horas/kalendar.pl", kyear=year, kmonth=14,
                      version=v, compare=0, yearlist=1, command="")
    head = re.search(r"<H1>(.*?)</H1>", page, re.S | re.I)
    if not head or v not in html.unescape(TAG.sub(" ", head[1])):
        raise ValueError(f"Ordo {year} did not echo requested calendar in heading")
    expected = {dt.date(year,1,1) + dt.timedelta(days=i) for i in range(365 + calendar.isleap(year))}
    observed = set()
    for m in ROW.finditer(page):
        mo, d, y = map(int, m.groups()[:3])
        day = dt.date(y, mo, d)
        bold = re.search(r"<B>(.*?)</B>", m[4], re.I | re.S)
        if day in observed or not bold or not html.unescape(TAG.sub(" ", bold[1])).strip():
            raise ValueError(f"Duplicate date or missing Ordo winner: {day}")
        observed.add(day)
    if observed != expected:
        raise ValueError(f"Ordo {year}: missing {sorted(expected-observed)[:5]}, extra {sorted(observed-expected)[:5]}")

def exercise(v):
    for year, dates in DATES.items():
        check_year(v, year)
        for md in dates:
            m,d = md.split("-")
            opts = dict(date=f"{m}-{d}-{year}", version=v, lang1="Latin", lang2="Latin")
            for command in HOURS:
                _, body = get("horas/officium.pl", command=command, **opts)
                if not re.search(r"Gloria Patri|Pater noster|D[oó]mine|Or[eé]mus", body, re.I):
                    raise ValueError(f"{opts['date']} {command}: missing Office text")
            # Good Friday has its own service, not an ordinary Mass.
            if (year, md) in ((2026, "04-03"), (2028, "04-14")):
                continue
            _, body = get("missa/missa.pl", command="praySancta Missa", **opts)
            if not re.search(r"Or[eé]mus|Introitus|Gloria Patri|Kyrie", body, re.I):
                raise ValueError(f"{opts['date']}: missing Mass text")
    print(f"OK {v}: 731 Ordo dates plus sampled Hours and Missa", flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--list", action="store_true")
    p.add_argument("--version", help="run a single recognized calendar for preflight")
    p.add_argument("--calendar-shard", default="0/1", help="calendar shards, e.g. 0/4")
    a = p.parse_args()
    n, total = map(int, a.calendar_shard.split("/"))
    if not 0 <= n < total <= 16:
        p.error("invalid shard")
    selected = versions()
    if a.version:
        if a.version not in selected:
            p.error("version is not a recognized calendar")
        selected = [a.version]
    if a.list:
        print(*selected, sep="\n")
        return
    if not selected[n::total]:
        p.error("empty shard")
    failures = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for v, job in [(v, pool.submit(exercise, v)) for v in selected[n::total]]:
            try:
                job.result()
            except Exception as e:
                failures.append(v)
                print(f"FAIL {v}: {e}", flush=True)
    if failures:
        raise SystemExit(f"{len(failures)} calendar(s) failed")
if __name__ == "__main__":
    main()
