#!/usr/bin/env python3
"""Prepare and verify the authoritative release catalog using release asset metadata.

The repository's tracked docs/catalog.json is historical, not build state.
Never infer an EPUB's content fingerprint from an asset's name or byte count.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import library


def asset_sizes(assets: list[dict]) -> dict[str, int]:
    return {
        asset["name"]: asset["size"]
        for asset in assets
        if asset.get("state", "uploaded") == "uploaded"
    }


def check_catalog_identity(catalog: dict, repo: str) -> None:
    if (
        not isinstance(catalog, dict)
        or catalog.get("repo") != repo
        or catalog.get("release") != library.RELEASE_TAG
        or not isinstance(catalog.get("calendars"), list)
        or not catalog["calendars"]
    ):
        raise ValueError("Invalid catalog or wrong release/repository")


def prepare_catalog(path: Path, assets: list[dict], repo: str) -> dict:
    """Read the actual release state; discard unverifiable freshness stamps."""
    sizes = asset_sizes(assets)
    if "catalog.json" not in sizes:
        if any(asset["name"].endswith(".epub") for asset in assets):
            raise ValueError("Existing release EPUBs have no catalog; recover the catalog first")
        if path.exists():
            raise ValueError("Unexpected local catalog without a release catalog asset")
        # A truly new, empty release may bootstrap from no build state.
        return {}
    if not path.is_file() or path.stat().st_size != sizes["catalog.json"]:
        raise ValueError("Release catalog download missing or size does not match")
    catalog = library.load_catalog(path)
    check_catalog_identity(catalog, repo)
    changed = False
    for calendar in catalog["calendars"]:
        files = []
        for file in calendar.get("files", []):
            name = file["name"]
            size = sizes.get(name)
            if size != file.get("bytes"):
                changed = True
                # The asset may have been replaced before a previous catalog
                # publication failed. Preserve a working link to an existing
                # file, but do not assert it was built from current sources.
                calendar.get("built", {}).pop(str(file["year"]), None)
                print(f"::warning::Release catalog metadata out of sync for {name}; will recheck fingerprint")
                if size is None:
                    continue
                file["bytes"] = size
            files.append(file)
        calendar["files"] = files
    if changed:
        catalog["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return catalog


def verify_catalog(catalog: dict, assets: list[dict], repo: str) -> None:
    """Do not publish any advertised download that is absent or the wrong size."""
    check_catalog_identity(catalog, repo)
    sizes = asset_sizes(assets)
    names = set()
    for calendar in catalog["calendars"]:
        for file in calendar["files"]:
            name = file["name"]
            if name in names:
                raise ValueError(f"Duplicate catalog entry for {name}")
            names.add(name)
            if not file.get("bytes") or sizes.get(name) != file["bytes"]:
                raise ValueError(f"Missing or size-mismatched release asset: {name}")
    print(f"Verified {len(names)} catalog EPUBs against release asset names and sizes")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "verify"))
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    assets = json.loads(args.assets.read_text(encoding="utf-8"))
    if args.command == "prepare":
        catalog = prepare_catalog(args.catalog, assets, args.repo)
        library.write_catalog(args.catalog, catalog)
    else:
        verify_catalog(library.load_catalog(args.catalog), assets, args.repo)


if __name__ == "__main__":
    main()
