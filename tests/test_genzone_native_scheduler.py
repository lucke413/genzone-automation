import sys,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import genzone_native_scheduler as native

class TestNativeNoop(unittest.TestCase):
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
            with patch.object(native,"QUEUE",queue),patch.object(native,"SLOTS",["21:30"]),patch.object(native,"datetime") as clock,patch.object(native,"request",side_effect=fake_request),patch.object(native,"load_queue",return_value=[]),patch.object(native,"load_reserve",return_value=[{"slug":"old"}]),patch.object(native,"combined_queue",return_value=[{"slug":"old"}]),patch.object(native,"already_online",return_value=True) as online,patch.object(native,"archive_inventory") as archive,patch.dict("os.environ",{"GITHUB_STEP_SUMMARY":""}):
                clock.now.return_value=datetime(2026,11,27,20,0,tzinfo=native.ROME)
                clock.fromisoformat.side_effect=datetime.fromisoformat
                output=Path(tmp)/"outputs"
                with patch.dict("os.environ",{"GITHUB_OUTPUT":str(output)}):
                    self.assertEqual(native.run(),0)
                self.assertIn("empty_edition=true",output.read_text())
                online.assert_called_once_with("old")
                archive.assert_not_called()

if __name__=="__main__":unittest.main()
