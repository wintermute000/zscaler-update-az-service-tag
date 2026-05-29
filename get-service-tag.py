#!/usr/bin/env python3
"""
Fetch IPv4 address prefixes for a given Azure service tag from
Microsoft's weekly public ServiceTags JSON, and write them to a JSON file.

Usage:
    python service_tag_ipv4.py Sql.AustraliaEast
    python service_tag_ipv4.py Storage.WestUS2 -o storage-wus2.json
    python service_tag_ipv4.py                       # defaults to Sql.AustraliaEast
"""

import argparse
import json
import re
import sys
from pathlib import Path

import requests


def get_service_tag_ipv4_prefixes(tag_name: str) -> list[str]:
    """Return IPv4 address prefixes for the given Azure service tag."""
    # 1. Scrape the download confirmation page to find the current weekly JSON URL
    confirm_url = "https://www.microsoft.com/en-us/download/confirmation.aspx?id=56519"
    html = requests.get(confirm_url, timeout=30).text
    match = re.search(
        r"https://download\.microsoft\.com/download/[^\"']*ServiceTags_Public_\d+\.json",
        html,
    )
    if not match:
        raise RuntimeError("Could not locate ServiceTags_Public JSON URL")
    json_url = match.group(0)

    # 2. Download & parse the JSON
    data = requests.get(json_url, timeout=60).json()

    # 3. Locate the tag (case-insensitive)
    entry = next(
        (v for v in data["values"] if v["name"].lower() == tag_name.lower()),
        None,
    )
    if not entry:
        raise ValueError(f"Service tag {tag_name!r} not found")

    # 4. Filter to IPv4 only (IPv6 prefixes contain ':')
    prefixes = entry["properties"]["addressPrefixes"]
    return [p for p in prefixes if ":" not in p]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fetch IPv4 prefixes for an Azure service tag and write to a JSON file."
    )
    parser.add_argument(
        "tag_name",
        nargs="?",
        default="Sql.AustraliaEast",
        help="Azure service tag name (e.g. Sql.AustraliaEast). Default: Sql.AustraliaEast",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output JSON file path. Default: <tag_name>.json (e.g. Sql.AustraliaEast.json)",
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Write compact JSON on a single line (default: pretty-printed).",
    )
    args = parser.parse_args()

    try:
        ipv4 = get_service_tag_ipv4_prefixes(args.tag_name)
    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    output_path: Path = args.output or Path(f"{args.tag_name}.json")

    with output_path.open("w", encoding="utf-8") as f:
        if args.compact:
            json.dump(ipv4, f)
        else:
            json.dump(ipv4, f, indent=2)
            f.write("\n")  # trailing newline for POSIX-friendly files

    print(f"Wrote {len(ipv4)} IPv4 prefixes for {args.tag_name} -> {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
