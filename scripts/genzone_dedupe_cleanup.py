#!/usr/bin/env python3
"""Remove already-scheduled GENZONE duplicates safely (17/12/2026).

Dry-run is the default and writes nothing to WordPress. Apply requires
ALL of: --mode apply, the exact --ids taken from a dry-run plan,
--confirm RIMUOVI-DUPLICATI-PROGRAMMATI, and a backup JSON written
(and fsynced) before the bridge call. The bridge re-validates every id
server-side: only a ``future`` post that is an exact normalized-title
duplicate of a keeper (published, or the earliest scheduled copy) is
moved to the WordPress trash (recoverable, cron cleared, backup meta
stored on the post). A published post can never be removed: passing a
published id refuses the whole request. Secret only from the
GENZONE_BRIDGE_SECRET environment variable, never printed.

Known 17/12 cases (verify ids/slots in the dry-run output first):
  Cinzia/Marco: scheduled copy of the title already published as id 723
    -> dry-run, then apply only the scheduled id with keeper 723.
  Young People: scheduled twice (18:10 and 18:30), keep the 18:10 one
    -> dry-run, then apply only the 18:30 id.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from genzone_bridge import request
from genzone_dedupe import ROME, normalize_text, plan_removals

CONFIRM = "RIMUOVI-DUPLICATI-PROGRAMMATI"


def fetch_rows(secret, request_fn=request):
    ping = request_fn("ping", {}, secret)
    if not isinstance(ping, dict) or ping.get("dedupe_revision") != 1:
        raise RuntimeError(
            "Installed bridge has no dedupe_revision=1: install the updated "
            "bridge first (scheduled titles are not visible before that). "
            "No WordPress write attempted.")
    data = request_fn("dedupe-inventory", {}, secret, timeout=25)
    if not isinstance(data, dict) or data.get("ok") is not True \
            or not isinstance(data.get("rows"), list):
        raise RuntimeError("Dedupe inventory not verified; nothing removed.")
    return data["rows"]


def select_plan(plan, title_contains="", keeper_id=None):
    out = []
    for item in plan:
        if keeper_id and int(item["keeper"].get("id") or 0) != keeper_id:
            continue
        if title_contains and normalize_text(title_contains) not in \
                normalize_text(item["remove"].get("title")):
            continue
        out.append(item)
    return out


def show(plan):
    if not plan:
        print("DEDUPE PLAN: no scheduled duplicates found.")
    for item in plan:
        r, k = item["remove"], item["keeper"]
        print("DEDUPE PLAN remove_id=%s status=%s rome=%s slug=%s title=%r "
              "| keeper_id=%s keeper_status=%s keeper_rome=%s reason=%s"
              % (r.get("id"), r.get("status"), r.get("rome"), r.get("slug"),
                 r.get("title"), k.get("id"), k.get("status"), k.get("rome"),
                 item["reason"]), flush=True)


def write_backup(path, plan):
    payload = {"created_rome": datetime.now(ROME).isoformat(),
               "action": "trash future duplicates only; published never removed",
               "plan": plan}
    path = Path(path)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    print("DEDUPE BACKUP WRITTEN:", path, flush=True)
    return path


def run(args, request_fn=request, secret=None):
    secret = (secret if secret is not None
              else os.environ.get("GENZONE_BRIDGE_SECRET", "")).strip()
    if not secret:
        raise RuntimeError("GENZONE_BRIDGE_SECRET missing; nothing removed.")
    rows = fetch_rows(secret, request_fn)
    plan = select_plan(plan_removals(rows), args.title_contains, args.keeper_id)
    show(plan)
    if args.mode == "dry-run":
        print("DRY-RUN ONLY: no WordPress write. Re-run with --mode apply "
              "--ids <ids above> --confirm " + CONFIRM, flush=True)
        return 0
    if args.confirm != CONFIRM:
        raise RuntimeError("Apply requires --confirm " + CONFIRM)
    try:
        ids = [int(x) for x in args.ids.split(",") if x.strip()]
    except ValueError:
        raise RuntimeError("--ids must be comma-separated post ids from the dry-run")
    planned = {int(p["remove"]["id"]): p for p in plan}
    if not ids or len(set(ids)) != len(ids) or any(i not in planned for i in ids):
        raise RuntimeError(
            "Every --ids value must be a removable scheduled duplicate in the "
            "current plan (published/keeper/unknown ids refuse everything). "
            "Nothing removed.")
    chosen = [planned[i] for i in ids]
    backup = args.backup or "dedupe-backup-%s.json" % datetime.now(ROME).strftime("%Y%m%d-%H%M%S")
    write_backup(backup, chosen)
    result = request_fn("dedupe-remove-scheduled",
                        {"ids": ids, "confirm": "trash-future-duplicates",
                         "keeper_ids": [int(p["keeper"]["id"]) for p in chosen]},
                        secret, timeout=30)
    removed = result.get("removed_ids") if isinstance(result, dict) else None
    if not isinstance(result, dict) or result.get("ok") is not True \
            or sorted(removed or []) != sorted(ids):
        raise RuntimeError("Bridge removal not fully confirmed: %r "
                           "(backup kept at %s)" % (result, backup))
    for keeper in result.get("keepers") or []:
        print("KEEPER UNTOUCHED id=%s status=%s slug=%s"
              % (keeper.get("id"), keeper.get("status"), keeper.get("slug")),
              flush=True)
    print("DEDUPE REMOVED (trashed, recoverable):", removed, "backup:", backup,
          flush=True)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("dry-run", "apply"), default="dry-run")
    parser.add_argument("--ids", default="")
    parser.add_argument("--confirm", default="")
    parser.add_argument("--backup", default="")
    parser.add_argument("--title-contains", default="")
    parser.add_argument("--keeper-id", type=int, default=None)
    try:
        sys.exit(run(parser.parse_args()))
    except (RuntimeError, ValueError, OSError) as exc:
        print("DEDUPE CLEANUP STOPPED safely:", exc, file=sys.stderr)
        sys.exit(1)
