#!/usr/bin/env python3
"""Read-only connectivity check for GENZONE Altervista WordPress.

No write operations. Never logs WP credentials or article body.
For authenticated checking set WP_USERNAME and WP_APP_PASSWORD as
GitHub Actions secrets, not committed files.
"""
import base64
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urljoin, quote
from urllib.request import HTTPRedirectHandler, Request, build_opener


class DenyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # In particular never forward an Authorization header.
        return None


ROOT = "https://genzone.altervista.org"
MAX_JSON_BYTES = 8 * 1024 * 1024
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
                blob = response.read(MAX_JSON_BYTES + 1)
                content_type = response.headers.get("Content-Type", "not-provided").split(";")[0].strip()[:60]
                if len(blob) > MAX_JSON_BYTES:
                    raise RuntimeError(f"WordPress JSON exceeds safe max length {MAX_JSON_BYTES} bytes on {path}")
            try:
                return json.loads(blob)
            except (ValueError, UnicodeDecodeError):
                page = blob.decode("utf-8", errors="replace")
                title_match = re.search(r"<title[^>]*>(.*?)</title>", page, flags=re.I | re.S)
                title = re.sub(r"[^a-zA-Z0-9À-ÿ .,:;!?-]", " ", title_match.group(1) if title_match else "none")[:90]
                preview = "REDACTED" if credentials else re.sub(r"[^a-zA-Z0-9À-ÿ {}\\[\\]\\\"':,./-]", " ", page[:90])
                raise RuntimeError(f"Non-JSON response on {path}: content_type={content_type}, length={len(blob)}, title={title}, public_preview={preview}") from None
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
            # Display only the REST error code, not the message or any secret.
            # rest_not_logged_in suggests WordPress never authenticated the request;
            # incorrect_password / invalid_username signal credentials.
            wp_code = "unknown"
            try:
                diagnostic = json.loads(ex.read(4096))
                raw_code = diagnostic.get("code", "")
                if isinstance(raw_code, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,80}", raw_code):
                    wp_code = raw_code
            except (ValueError, TypeError, AttributeError, UnicodeDecodeError):
                pass
            raise RuntimeError(f"HTTP {ex.code} on {path}; wordpress_error_code={wp_code}") from None
        except URLError:
            raise RuntimeError(f"Connection error on {path}; check HTTPS/DNS, hosting firewall or server availability") from None
    raise RuntimeError(f"Too many same-origin redirects on {path}")


def main():
    parsed = urlsplit(ROOT)
    if parsed.scheme != "https" or parsed.hostname != "genzone.altervista.org":
        raise RuntimeError("Refusing unexpected WordPress host")
    # Both endpoints are official WordPress REST routes. Some managed hosts
    # disable pretty permalinks yet allow the query-string fallback.
    candidates = [
        ("/wp-json/", "/wp-json/wp/v2/posts?per_page=1",
         "/wp-json/wp/v2/users/me?context=edit"),
        ("/?rest_route=%2F", "/?rest_route=%2Fwp%2Fv2%2Fposts&per_page=1",
         "/?rest_route=%2Fwp%2Fv2%2Fusers%2Fme&context=edit"),
    ]
    errors = []
    selected = None
    for discovery, post_route, user_route in candidates:
        try:
            root = get_json(discovery)
            if not isinstance(root, dict) or not root.get("namespaces"):
                raise RuntimeError("No WordPress REST discovery namespaces")
            posts = get_json(post_route)
            if not isinstance(posts, list):
                raise RuntimeError("Posts endpoint returned non-list JSON")
            print("PUBLIC REST DISCOVERY: OK on", discovery)
            providers = root.get("authentication")
            auth_enabled = isinstance(providers, dict) and "application-passwords" in providers
            print("APPLICATION PASSWORD DISCOVERY:", "ADVERTISED" if auth_enabled else "NOT ADVERTISED (not conclusive)")
            print("PUBLIC POSTS READ: OK")
            selected = user_route
            break
        except RuntimeError as e:
            errors.append(str(e))
    if selected is None:
        raise RuntimeError("All REST routes failed: " + " | ".join(errors))
    # Read public articles without authenticating. Never treat pages, drafts,
    # or a workflow artifact as published WordPress articles.
    recent = get_json("/wp-json/wp/v2/posts?per_page=20&_fields=id,slug,link,date,featured_media,title")
    if not isinstance(recent, list):
        raise RuntimeError("Public article listing is not an array")
    with_media = sum(1 for item in recent if isinstance(item, dict) and
                     isinstance(item.get("featured_media"), int) and item["featured_media"] > 0)
    print("PUBLISHED WORDPRESS POSTS (latest batch):", len(recent))
    print("LATEST POSTS WITH FEATURED IMAGE:", with_media)
    for item in recent[:20]:
        if isinstance(item, dict):
            title = item.get("title", {})
            plain = title.get("rendered", "") if isinstance(title, dict) else ""
            if isinstance(plain, str):
                import html
                plain = html.unescape(re.sub(r"<[^>]+>", "", plain))
                plain = re.sub(r"[\\r\\n]+", " ", plain)[:95]
            url = item.get("link", "")
            if isinstance(url, str) and url.startswith(ROOT):
                print("POST:", item.get("id"), plain, url)
    username = os.getenv("WP_USERNAME", "").strip()
    password = os.getenv("WP_APP_PASSWORD", "")
    if not username and not password:
        print("AUTHENTICATED ACCESS: NOT CONFIGURED (no credentials supplied)")
        print("No posts, pages, drafts, media or settings were modified.")
        return 0
    if not username or not password:
        raise RuntimeError("WP_USERNAME and WP_APP_PASSWORD must both be configured as Actions secrets")
    # Test both equivalent REST paths with the exact same safe GET.
    # Some servers preserve Authorization only when a rewrite is avoided.
    paths = [selected, "/?rest_route=%2Fwp%2Fv2%2Fusers%2Fme&context=edit"]
    paths = list(dict.fromkeys(paths))
    auth_errors = []
    user = None
    for path in paths:
        try:
            candidate_user = get_json(path, (username, password))
            if isinstance(candidate_user, dict) and isinstance(candidate_user.get("id"), int):
                user = candidate_user
                print("APPLICATION PASSWORD AUTH ROUTE: OK on", path)
                break
            auth_errors.append("Unexpected authenticated JSON on " + path)
        except RuntimeError as ex:
            auth_errors.append(str(ex))
    if user is None:
        raise RuntimeError("Application Password authentication failed via both REST paths: " + " | ".join(auth_errors))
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
