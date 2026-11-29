"""Publish WordPress excerpts to one WhatsApp Channel with a prepaid request budget."""
import argparse
import json
import os
import re
from datetime import datetime, timedelta
from urllib.error import HTTPError
from urllib.request import Request

from genzone_facebook_publish import OPENER, normalize_url, public_articles
from genzone_social_preview import ROME
from genzone_telegram_publish import Ledger


class ChannelLedger(Ledger):
    filename = "whatsapp-distribution-state.json"
    branch = "social-whatsapp-state"
    service = "WhatsApp"

    def reserve_request(self, now, ceiling):
        counts = self.data.setdefault("requests", {})
        cutoff = (now.date() - timedelta(days=30)).isoformat()
        for day in list(counts):
            if day < cutoff:
                del counts[day]
        if sum(counts.values()) >= ceiling:
            raise RuntimeError("Budget Whapi raggiunto. Invii rinviati.")
        today = now.date().isoformat()
        counts[today] = counts.get(today, 0) + 1
        self.save()


def history_index(messages):
    found = {}
    for msg in messages:
        mid = msg.get("id")
        if not mid:
            continue
        for field in ("link_preview", "text"):
            part = msg.get(field) or {}
            for value in (part.get("url", ""), part.get("body", "")):
                for raw in re.findall(r"https?://[^\s<>]+", value or ""):
                    url = normalize_url(raw)
                    if url:
                        found[url] = str(mid)
    return found


def distribute(state, channel, now, pilot, call):
    start = datetime.fromisoformat(state.data["activated_at"])
    since = datetime.fromisoformat(state.data.get("cursor", start.isoformat()))
    rows = public_articles(since, now)
    entries = state.data["entries"]
    known = {e["url"] for e in entries.values()}
    todo = []
    for row in rows:
        url = normalize_url(row["url"])
        if url and row["id"] not in entries and url not in known:
            todo.append(row)
            known.add(url)
    pending = [key for key, e in entries.items() if e["status"] != "confirmed"]
    if not todo and not pending:
        return
    history = call("newsletters/" + channel + "/messages?count=100")
    receipts = history_index(history["messages"])
    for key in pending:
        e = entries[key]
        if e["url"] in receipts:
            state.set({"id": key, "url": e["url"]}, "confirmed", message_id=receipts[e["url"]])
    if not pilot and not any(e["status"] == "confirmed" for e in entries.values()):
        raise RuntimeError("Prima eseguire il pilot e verificarlo nella cronologia.")
    if pilot and entries:
        return
    batch = todo[:1 if pilot else 20]
    for row in batch:
        url = normalize_url(row["url"])
        if url in receipts:
            state.set(row, "confirmed", message_id=receipts[url])
            continue
        payload = {"to": channel, "title": row["message"].split("\n", 1)[0], "body": row["message"]}
        with OPENER.open(Request(row["url"], method="HEAD"), timeout=20) as page:
            if page.status != 200 or page.headers.get_content_type() != "text/html":
                raise RuntimeError("Pagina pubblica non verificata: " + row["id"])
        # Reserve quota before the delivery intent, persist both before the network write.
        call("messages/link_preview", payload, row)
    if batch:
        state.data["cursor"] = batch[-1]["date"]
        state.save()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("pilot", "publish"), required=True)
    parser.add_argument("--state-dir", required=True)
    args = parser.parse_args()
    token = os.environ["WHAPI_TOKEN"].strip()
    channel = os.environ["WHATSAPP_CHANNEL_ID"].strip()
    if not token or not re.fullmatch(r"[0-9]+@newsletter", channel):
        raise ValueError("Configurare token e identificativo del canale WhatsApp.")
    ceiling = int(os.environ.get("WHAPI_REQUEST_LIMIT") or 850)
    if not 1 <= ceiling <= 850:
        raise ValueError("Il limite richieste deve essere tra 1 e 850.")
    now = datetime.now(ROME)
    # Start with today's edition, never an unsolicited archive backfill.
    ledger = ChannelLedger(args.state_dir, channel, now.replace(hour=0, minute=0, second=0, microsecond=0))

    def call(path, payload=None, row=None):
        ledger.reserve_request(now, ceiling)
        if row:
            ledger.set(row, "pending")
        req = Request("https://gate.whapi.cloud/" + path,
                      data=json.dumps(payload).encode() if payload else None,
                      headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        try:
            with OPENER.open(req, timeout=30) as response:
                result = json.load(response)
        except HTTPError as exc:
            if row and exc.code in (401, 403, 429):
                # Explicit rejection. The next scheduled run can retry with fresh quota or rights.
                del ledger.data["entries"][row["id"]]
                ledger.save()
            raise RuntimeError(f"Whapi HTTP {exc.code}") from None
        if row:
            mid = (result.get("message") or {}).get("id")
            if mid:
                ledger.set(row, "accepted", message_id=str(mid))
        return result

    distribute(ledger, channel, now, args.mode == "pilot", call)
    print("Richieste Whapi registrate:", ledger.data.get("requests", {}))


if __name__ == "__main__":
    main()
