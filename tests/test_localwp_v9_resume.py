import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from localwp_v9_resume import (
    resume, submit_and_confirm, is_timeout, is_v9_post,
    PHASE2_MARKER, STATE_PATH,
)
from localwp_v9_apply import CATEGORY_TREE, articles_to_show
from localwp_publish import slugify


def fake_article(id):
    return {
        "id": id,
        "headline": "Articolo di test " + id,
        "excerpt": "Testo di prova",
        "category": CATEGORY_TREE[id][0],
        "media": [],
        "photo": {"status": "none"},
    }


class FakeWP:
    root = "http://genzone-test.local/wp-json/wp/v2"

    def __init__(self, docs, published_four=True, timeout_slug=None):
        self.docs = docs
        self.posts = {}
        self.writes = []
        self.next_id = 220
        self.timeout_slug = timeout_slug
        self.timeout_used = False
        self.by_category = {id: [80 + i, 180 + i]
                            for i, (id, (name, child)) in enumerate(CATEGORY_TREE.items())}
        if published_four:
            for idx, id in enumerate(list(CATEGORY_TREE)[:4]):
                self.posts[id] = self.make_post(id, 157 + idx, "publish",
                                                '<p>Already v9</p><!-- genzone-local-v9 -->')

    def make_post(self, id, wp_id, status, body, categories=None, cover=0):
        return {
            "id": wp_id, "slug": id, "status": status,
            "title": {"raw": self.docs[id]["headline"],
                      "rendered": self.docs[id]["headline"]},
            "excerpt": {"raw": self.docs[id]["excerpt"]},
            "categories": categories or self.by_category[id],
            "featured_media": cover,
            "content": {"raw": body, "rendered": body},
        }

    def request(self, route, params=None, payload=None):
        if route == "settings":
            return {"url": "http://genzone-test.local"}, {}
        if route == "posts" and payload is not None:
            id = payload["slug"]
            if id in self.posts:
                raise AssertionError("Duplicate create:" + id)
            self.next_id += 1
            self.posts[id] = self.make_post(
                id, self.next_id, payload["status"], payload["content"],
                payload["categories"], payload["featured_media"])
            self.writes.append((route, id))
            if id == self.timeout_slug and not self.timeout_used:
                self.timeout_used = True
                raise TimeoutError("timed out")
            return deepcopy(self.posts[id]), {}
        if route.startswith("posts/") and payload is not None:
            wp_id = int(route.rsplit("/", 1)[1])
            matches = [(id, post) for id, post in self.posts.items()
                       if post["id"] == wp_id]
            if len(matches) != 1:
                raise AssertionError("Wrong post ID " + str(wp_id))
            id, post = matches[0]
            for field in ("status", "categories", "featured_media", "slug"):
                if field in payload:
                    post[field] = payload[field]
            if "content" in payload:
                post["content"] = {"raw": payload["content"], "rendered": payload["content"]}
            self.writes.append((route, id))
            if id == self.timeout_slug and not self.timeout_used:
                self.timeout_used = True
                raise TimeoutError("timed out")
            return deepcopy(post), {}
        raise AssertionError("Unexpected REST request: " + route)

    def all_posts(self, params):
        slug, status = params["slug"], params["status"]
        if slug in self.posts and self.posts[slug]["status"] == status:
            return [deepcopy(self.posts[slug])]
        return []


class ResumeTests(unittest.TestCase):
    def docs(self):
        # Production editorial validation must be tested against the ten real
        # source documents, not abbreviated fake article dictionaries.
        return deepcopy(articles_to_show())

    def patched(self, wp):
        return (
            patch("localwp_v9_resume.prepare_categories", return_value=wp.by_category),
            patch("localwp_v9_resume.find_local_media", return_value={}),
            patch("localwp_v9_resume.create_pages"),
            patch("localwp_v9_resume.backup"),
            patch("localwp_v9_resume.prepare_article_media", side_effect=
                  lambda a, manifest, lib, wordp: deepcopy(a)),
            patch("localwp_v9_resume.build_content", return_value="<p>Original magazine copy</p>"),
            patch("localwp_v9_resume.time.sleep", return_value=None),
        )

    def test_resume_after_four_published_and_fifth_timeout(self):
        docs = self.docs()
        fifth = list(CATEGORY_TREE)[4]
        wp = FakeWP(docs, timeout_slug=fifth)
        with TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "state.json"
            with self.patched(wp)[0], self.patched(wp)[1], self.patched(wp)[2], \
                 self.patched(wp)[3], self.patched(wp)[4], self.patched(wp)[5], \
                 self.patched(wp)[6]:
                count = resume(wp, docs, apply=True, ask=lambda _: "RIPRENDI SOLO LOCALWP",
                               state_path=checkpoint)
                self.assertEqual(count, 10)
                self.assertEqual(len(wp.posts), 10)
                self.assertEqual([wp.posts[id]["id"] for id in list(CATEGORY_TREE)[:4]],
                                 [157, 158, 159, 160])
                self.assertTrue(wp.timeout_used)
                self.assertTrue(all(PHASE2_MARKER in p["content"]["raw"]
                                    for p in wp.posts.values()))
                phase_count = len(wp.writes)
                count = resume(wp, docs, apply=True, ask=lambda _: "RIPRENDI SOLO LOCALWP",
                               state_path=checkpoint)
                self.assertEqual(count, 10)
                self.assertEqual(len(wp.writes), phase_count)  # fully resumable
                stored = json.loads(checkpoint.read_text(encoding="utf-8"))
                self.assertEqual(len(stored["posts"]), 10)
                self.assertTrue(all(p["phase"] == "phase2" for p in stored["posts"].values()))

    def test_manual_edit_not_overwritten(self):
        docs = self.docs()
        wp = FakeWP(docs)
        with TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "state.json"
            patches = self.patched(wp)
            with patches[0], patches[1], patches[2], patches[3], patches[4], \
                 patches[5], patches[6]:
                resume(wp, docs, apply=True, ask=lambda _: "RIPRENDI SOLO LOCALWP",
                       state_path=checkpoint)
                count = len(wp.writes)
                first = list(CATEGORY_TREE)[0]
                wp.posts[first]["content"]["raw"] += "MODIFICA MANUALE"
                with self.assertRaisesRegex(RuntimeError, "modificato"):
                    resume(wp, docs, apply=True, ask=lambda _: "RIPRENDI SOLO LOCALWP",
                           state_path=checkpoint)
                self.assertEqual(len(wp.writes), count)

    def test_dry_run_and_decline_no_writes(self):
        docs = self.docs()
        wp = FakeWP(docs)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            self.assertEqual(resume(wp, docs, apply=False, state_path=path), 0)
            self.assertEqual(resume(wp, docs, apply=True,
                                    ask=lambda _: "no", state_path=path), 0)
            self.assertEqual(wp.writes, [])
            self.assertFalse(path.exists())

    def test_unconfirmed_timed_out_create_is_not_retried(self):
        class WPNoSave(FakeWP):
            def request(self, route, params=None, payload=None):
                if route == "posts" and payload:
                    self.writes.append((route, payload["slug"]))
                    raise TimeoutError("timed out")
                return super().request(route, params=params, payload=payload)
        docs = self.docs()
        wp = WPNoSave(docs, published_four=False)
        with patch("localwp_v9_resume.time.sleep", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Nessun tentativo di creazione duplicato"):
                submit_and_confirm(wp, list(docs)[0], "posts",
                                   {"slug": list(docs)[0], "status": "publish"},
                                   lambda p: bool(p))
        self.assertEqual(len(wp.writes), 1)
        self.assertEqual(wp.posts, {})


if __name__ == "__main__":
    unittest.main()
