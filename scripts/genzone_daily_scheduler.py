#!/usr/bin/env python3
"""GENZONE schedule/one-click publisher: only PRE-APPROVED dossiers.

No AI-generated or unreviewed stories, no WordPress edits to existing posts.
The public WP REST API is used read-only to prevent duplicate publications.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://genzone.altervista.org"
QUEUE = ROOT / "editorial" / "approved" / "queue.json"
ROME = ZoneInfo("Europe/Rome")
SLOTS = (
    "09:30", "10:15", "11:00", "11:45", "12:30",
    "13:15", "14:00", "14:45", "15:30", "16:15",
    "17:30", "18:30", "19:30", "20:30", "21:30",
)
MAX_DAILY = 15


def due_slot(at=None):
    """GitHub schedule is UTC and may arrive late. Handle CET/CEST, never double-trigger."""
    at = (at or datetime.now(ROME)).astimezone(ROME)
    minutes = at.hour * 60 + at.minute
    for s in SLOTS:
        h, m = map(int, s.split(":"))
        offset = minutes - (h * 60 + m)
        if 0 <= offset <= 18:
            return s
    return None


def load_queue():
    if not QUEUE.is_file():
        raise ValueError("Missing approved queue: " + str(QUEUE))
    obj = json.loads(QUEUE.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or not isinstance(obj.get("articles"), list):
        raise ValueError("Invalid approved queue JSON")
    out, seen = [], set()
    # Review must be present in the actual article, not merely in the queue.
    from genzone_publish_pilot import validate_pilot
    for item in obj["articles"]:
        if not isinstance(item, dict) or set(item) - {"manifest", "priority"}:
            raise ValueError("Unexpected fields in approved queue")
        name = item.get("manifest")
        if not isinstance(name, str) or not name.startswith("editorial/pilot/") or not name.endswith(".json"):
            raise ValueError("Queue must use editorial/pilot/*.json manifests")
        path = (ROOT / name).resolve()
        if not path.is_relative_to((ROOT / "editorial" / "pilot").resolve()) or not path.is_file():
            raise ValueError("Manifest missing or outside approved pilot scope")
        doc = json.loads(path.read_text(encoding="utf-8"))
        validate_pilot(doc)
        slug = doc["slug"]
        if slug in seen:
            raise ValueError("Repeated slug in queue: " + slug)
        seen.add(slug)
        priority = item.get("priority", 50)
        if type(priority) is not int or not 0 <= priority <= 100:
            raise ValueError("Priority must be an integer 0..100")
        out.append({"manifest": name, "slug": slug, "priority": priority})
    return sorted(out, key=lambda item: (item["priority"], item["manifest"]))


def public_posts(params):
    query = urlencode(params)
    url = SITE + "/wp-json/wp/v2/posts?" + query
    req = Request(url, headers={"User-Agent": "GENZONE-SafeScheduler/1.0",
                                "Accept": "application/json"})
    with urlopen(req, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError("WordPress read-only API unavailable")
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise RuntimeError("WordPress response unexpectedly large")
    obj = json.loads(raw)
    if not isinstance(obj, list):
        raise RuntimeError("WordPress did not return public posts list")
    return obj


def already_online(slug):
    matches = public_posts({"slug": slug, "per_page": 10, "_fields": "id,slug,status"})
    if any(post.get("slug") == slug for post in matches):
        print("SKIP already published: " + slug, flush=True)
        return True
    return False


def today_count(at):
    day = at.astimezone(ROME).date().isoformat()
    posts = public_posts({"per_page": 100, "after": day + "T00:00:00",
                          "before": day + "T23:59:59", "_fields": "id,date,status"})
    # WordPress 'date' is site-local. Count only actual public posts, not pages.
    count = sum(1 for post in posts
                if isinstance(post.get("date"), str) and post["date"][:10] == day)
    if len(posts) == 100:
        raise RuntimeError("100+ daily results; quota unknown, fail closed")
    return count


def run(mode, max_items=1, manifest=None):
    now = datetime.now(ROME)
    slot = due_slot(now)
    print("GENZONE scheduler:", mode, "Rome:", now.isoformat(),
          "slot:", slot, "target:", MAX_DAILY, "daily articles", flush=True)
    queue = load_queue()
    print("Approved candidate manifests:", len(queue), flush=True)
    if mode == "check":
        for item in queue:
            print("READY FOR READ-ONLY CHECK:", item["slug"])
        return 0
    if mode == "due" and slot is None:
        print("No due slot in Rome; GitHub UTC trigger skipped.")
        return 0
    if not queue:
        print("No reviewed, new content in queue; never invent an article.")
        return 0
    if mode == "single":
        if not manifest:
            raise ValueError("Single mode requires exact queue manifest")
        queue = [item for item in queue if item["manifest"] == manifest]
        if not queue:
            raise ValueError("Manifest not present in the approved queue")
    if not os.environ.get("GENZONE_BRIDGE_SECRET", "").strip():
        raise ValueError("GENZONE_BRIDGE_SECRET missing: live publication blocked")
    count = today_count(now)
    remaining = max(0, MAX_DAILY - count)
    print("Public WP posts dated today:", count, "remaining:", remaining)
    if remaining <= 0:
        print("Daily limit reached. No new publications.")
        return 0
    limit = 1 if mode in ("single", "due", "one") else min(max_items, remaining)
    published = 0
    for item in queue:
        if published >= limit:
            break
        if already_online(item["slug"]):
            continue
        # Validate again within the publisher and verify real Commons licenses before writing.
        cmd = [sys.executable, "scripts/genzone_publish_pilot.py",
               "--manifest", item["manifest"], "--mode", "publish",
               "--confirm-live", "PUBBLICA-UN-ARTICOLO"]
        print("Publishing approved and checked:", item["slug"], flush=True)
        subprocess.run(cmd, cwd=str(ROOT), check=True, timeout=320)
        if not already_online(item["slug"]):
            raise RuntimeError("Publication was not confirmed by WordPress")
        published += 1
    print("NEW ARTICLES CONFIRMED:", published, flush=True)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("check", "due", "one", "ready", "single"), default="check")
    parser.add_argument("--max-items", type=int, default=15)
    parser.add_argument("--manifest", default="")
    args = parser.parse_args()
    try:
        sys.exit(run(args.mode, max(1, min(args.max_items, MAX_DAILY)), args.manifest))
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError,
            subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        print("GENZONE scheduler STOPPED safely:", exc, file=sys.stderr)
        sys.exit(1)
