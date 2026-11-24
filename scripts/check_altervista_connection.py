#!/usr/bin/env python3
"""Read-only connectivity check for GENZONE Altervista WordPress.

No write operations. Never logs WP credentials or article body.
For authenticated checking set WP_USERNAME and WP_APP_PASSWORD as
GitHub Actions secrets, not committed files.
"""
import base64
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener


class DenyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # In particular never forward an Authorization header.
        return None


ROOT = "https://genzone.altervista.org"
CLIENT = build_opener(DenyRedirect())


def get_json(path, credentials=None):
    headers = {"Accept": "application/json", "User-Agent": "GENZONE-GitHub-ConnectivityCheck/1.0"}
    if credentials:
        username, app_password = credentials
        token = base64.b64encode((username + ":" + app_password).encode("utf-8")).decode("ascii")
        headers["Authorization"] = "Basic " + token
    url = ROOT + path
    for redirect_count in range(4):
        try:
            with CLIENT.open(Request(url, headers=headers, method="GET"), timeout=20) as response:
                blob = response.read(192000)
            try:
                return json.loads(blob)
            except (ValueError, UnicodeDecodeError):
                raise RuntimeError(f"Unexpected non-JSON response on {path}") from None
        except HTTPError as ex:
            if ex.code in (301, 302, 303, 307, 308) and ex.headers.get("Location"):
                target = urljoin(url, ex.headers.get("Location"))
                parsed = urlsplit(target)
                if (parsed.scheme != "https" or parsed.hostname != "genzone.altervista.org"
                    or parsed.username or parsed.password or parsed.port not in (None, 443)):
                    raise RuntimeError(
                        f"HTTP {ex.code} redirect refused: {parsed.scheme}://{parsed.hostname or 'unknown'}:{parsed.port or 'default'}{parsed.path} "
                        "is not the expected HTTPS WordPress host"
                    ) from None
                if target == url:
                    raise RuntimeError("WordPress REST returned a redirect loop") from None
                url = target
                continue
            raise RuntimeError(f"HTTP {ex.code} on {path}; check REST and hosting settings") from None
        except URLError:
            raise RuntimeError(f"Connection error on {path}; check HTTPS/DNS, hosting firewall or server availability") from None
    raise RuntimeError(f"Too many same-origin redirects on {path}")


def main():
    parsed = urlsplit(ROOT)
    if parsed.scheme != "https" or parsed.hostname != "genzone.altervista.org":
        raise RuntimeError("Refusing unexpected WordPress host")
    root = get_json("/wp-json/")
    if not isinstance(root, dict) or not root.get("namespaces"):
        raise RuntimeError("Site did not return the expected WordPress REST discovery document")
    print("PUBLIC REST DISCOVERY: OK")
    posts = get_json("/wp-json/wp/v2/posts?per_page=1")
    if not isinstance(posts, list):
        raise RuntimeError("Posts endpoint returned unexpected response")
    print("PUBLIC POSTS READ: OK")
    username = os.getenv("WP_USERNAME", "").strip()
    password = os.getenv("WP_APP_PASSWORD", "")
    if not username and not password:
        print("AUTHENTICATED ACCESS: NOT CONFIGURED (no credentials supplied)")
        print("No posts, pages, drafts, media or settings were modified.")
        return 0
    if not username or not password:
        raise RuntimeError("WP_USERNAME and WP_APP_PASSWORD must both be configured as Actions secrets")
    user = get_json("/wp-json/wp/v2/users/me?context=edit", (username, password))
    if not isinstance(user, dict) or not isinstance(user.get("id"), int):
        raise RuntimeError("WordPress authentication did not return an expected user response")
    capabilities = user.get("capabilities", {})
    can_edit = isinstance(capabilities, dict) and (
        bool(capabilities.get("edit_posts")) or bool(capabilities.get("edit_others_posts"))
    )
    print("APPLICATION PASSWORD AUTH: OK")
    print("USER CAN EDIT POSTS:", "YES" if can_edit else "NO")
    print("No posts, pages, drafts, media or settings were modified.")
    if not can_edit:
        raise RuntimeError("Connected account lacks edit_posts capability")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as ex:
        print("GENZONE CONNECTIVITY FAILED:", str(ex), file=sys.stderr)
        sys.exit(1)
