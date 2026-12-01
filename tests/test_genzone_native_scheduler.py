import sys,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import genzone_native_scheduler as native

class TestNativeNoop(unittest.TestCase):
    def test_topic_rotation_uses_inventory_and_keeps_overflow(self):
        topics = ["game-tech", "game-tech", "moda", "people-gossip", "people-gossip", "trend-viral"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(native, "ROOT", Path(tmp)):
            queue = []
            for i, topic in enumerate(topics):
                name = f"{i}.json"
                (Path(tmp) / name).write_text(json.dumps({"category_slug": topic}))
                queue.append({"slug": str(i), "manifest": name})
            today = [{"slug": "3"}]
            ordered = native.editorial_order(queue, today, datetime(2026, 11, 29).date())
            slugs = [row["slug"] for row in ordered]
            self.assertCountEqual(slugs, ["2", "4", "5", "0", "1"])
            self.assertLess(slugs.index("0"), slugs.index("1"))
            self.assertLess(slugs.index("2"), slugs.index("1"))

    def test_rotation_and_daily_priority(self):
        from collections import Counter
        from datetime import date, timedelta
        rotation = Counter()
        for offset in range(3):
            counts = Counter(native.edition_topics(date(2026, 11, 29) + timedelta(days=offset)))
            self.assertEqual(sum(counts.values()), 15)
            for slug, target in [("people-gossip", 6), ("reality-talent", 4), ("moda", 2)]:
                self.assertEqual(counts.pop(slug), target)
            rotation.update(counts)
        self.assertEqual(len(rotation), 9)
        self.assertEqual(set(rotation.values()), {1})

    def test_already_online_does_not_scan_media_archive(self):
        inv={"ok":True,"rows":[],"pending":[]}
        def fake_request(action,*args):
            if action=="ping":return {"schedule_revision":2}
            if action=="release-due-future":return {"ok":True,"published_ids":[]}
            if action=="schedule-inventory":return inv
            raise AssertionError(action)
        with tempfile.TemporaryDirectory() as tmp:
            queue=Path(tmp)/"queue.json"
            queue.write_text(json.dumps({"edition_date":"2026-11-27","articles":[]}))
            with patch.object(native,"QUEUE",queue),patch.object(native,"edition_slots",return_value=["21:30"]),patch.object(native,"datetime") as clock,patch.object(native,"request",side_effect=fake_request),patch.object(native,"load_queue",return_value=[]),patch.object(native,"load_reserve",return_value=[{"slug":"old"}]),patch.object(native,"combined_queue",return_value=[{"slug":"old"}]),patch.object(native,"already_online",return_value=True) as online,patch.object(native,"archive_inventory") as archive,patch.dict("os.environ",{"GITHUB_STEP_SUMMARY":""}):
                clock.now.return_value=datetime(2026,11,27,20,0,tzinfo=native.ROME)
                clock.fromisoformat.side_effect=datetime.fromisoformat
                output=Path(tmp)/"outputs"
                with patch.dict("os.environ",{"GITHUB_OUTPUT":str(output)}):
                    self.assertEqual(native.run(),0)
                self.assertIn("empty_edition=true",output.read_text())
                online.assert_called_once_with("old")
                archive.assert_not_called()

if __name__=="__main__":unittest.main()
