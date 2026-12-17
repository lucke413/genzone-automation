#!/usr/bin/env python3
"""GENZONE Secure Bridge client. Only exact HTTPS domain, signed requests.

Run --mode ping to validate bridge without writing to WordPress.
Use --mode create-draft only after editorial manifest validation.
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = "https://genzone.altervista.org"
PREFIX = ROOT + "/wp-json/genzone-bridge/v1"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def sign(body: bytes, key: str, stamp: str, nonce: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise ValueError("GENZONE_BRIDGE_SECRET missing or invalid (64 hex characters)")
    data = stamp.encode("ascii") + b"\n" + nonce.encode("ascii") + b"\n" + body
    return "sha256=" + hmac.new(key.encode("ascii"), data, hashlib.sha256).hexdigest()


def request(endpoint: str, payload: dict, key: str, timeout: float = 25) -> dict:
    if endpoint not in ("ping", "create-draft", "upload-commons-photo", "publish-approved", "repair-social", "repair-inside-photos", "repair-duplicate-photo", "schedule-approved", "schedule-inventory", "recover-xfactor", "release-due-future", "seo-keyword-inventory", "upload-editorial-graphic", "real-cover-inventory", "replace-original-cover", "replace-rejected-cover", "repair-cover", "repair-product", "repair-cover-illustration", "dedupe-inventory", "dedupe-remove-scheduled"):
        raise ValueError("Unsupported GENZONE bridge endpoint")
    if not isinstance(payload, dict):
        raise ValueError("Payload must be JSON object")
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    max_size = 4_800_000 if endpoint in {"upload-commons-photo","upload-editorial-graphic"} else 120_000
    if len(body) > max_size:
        raise ValueError("GENZONE Bridge request exceeds safe per-endpoint maximum")
    stamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(25)
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
        "X-GZ-Timestamp": stamp,
        "X-GZ-Nonce": nonce,
        "X-GZ-Signature": sign(body, key, stamp, nonce),
        "User-Agent": "GENZONE-GitHub-SignedBridge/1.0",
    }
    url = PREFIX + "/" + endpoint
    try:
        with build_opener(NoRedirect()).open(
            Request(url, headers=headers, data=body, method="POST"), timeout=max(2.0,min(60.0,float(timeout)))
        ) as resp:
            response_data = resp.read(2 * 1024 * 1024 + 1)
            if len(response_data) > 2 * 1024 * 1024:
                raise RuntimeError("Unexpectedly large WordPress bridge response")
            return json.loads(response_data)
    except HTTPError as ex:
        code = "unknown"
        try:
            error = json.loads(ex.read(4096))
            raw = error.get("code", "")
            if isinstance(raw, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,80}", raw):
                code = raw
        except (ValueError, AttributeError, TypeError, UnicodeDecodeError):
            pass
        raise RuntimeError(f"GENZONE Bridge HTTP {ex.code}, WordPress code={code}") from None
    except URLError:
        raise RuntimeError("GENZONE Bridge HTTPS connection failed") from None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("ping",), default="ping")
    args = parser.parse_args()
    key = os.getenv("GENZONE_BRIDGE_SECRET", "").strip()
    data = request("ping", {}, key)
    if not isinstance(data, dict) or data.get("ok") is not True or data.get("mode") != "signed-read-only":
        raise RuntimeError("GENZONE Bridge ping returned unexpected data")
    print("SIGNED BRIDGE AUTH: OK")
    print("SITE:", ROOT)
    print("MODE: READ ONLY (no posts, media or pages created)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, ValueError) as ex:
        print("GENZONE BRIDGE CHECK FAILED:", str(ex), file=sys.stderr)
        sys.exit(1)
