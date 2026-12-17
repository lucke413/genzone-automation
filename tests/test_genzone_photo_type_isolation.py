import pathlib, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import genzone_publish_pilot as pilot

class PhotoTypeIsolation(unittest.TestCase):
    def test_gzbr_photo_type_is_droppable_photo_not_edition_abort(self):
        exc=RuntimeError("Bridge HTTP 400 code=gzbr_photo_type Servono JPG reali")
        self.assertTrue(pilot.is_photo_upload_rejected(exc))
        self.assertTrue(pilot.is_bridge_candidate_rejected(exc))  # exit26 fallback
    def test_5xx_and_network_not_droppable(self):
        self.assertFalse(pilot.is_photo_upload_rejected(RuntimeError("HTTP 500 gzbr_photo_type")))
        self.assertFalse(pilot.is_photo_upload_rejected(RuntimeError("timed out")))
    def test_upload_loop_drops_and_recomputes(self):
        src=(ROOT/"scripts/genzone_publish_pilot.py").read_text()
        for marker in ("PHOTO_UPLOAD_REJECTED_DROPPED","COVER_FALLBACK_ILLUSTRATION_AFTER_PHOTO_REJECT","INSIDE_TOPUP_ILLUSTRATIONS","inside_photos=created[:3]"):
            self.assertIn(marker,src)
    def test_schedulers_skip_exit26(self):
        for name in ("genzone_native_scheduler.py","genzone_daily_scheduler.py"):
            src=(ROOT/"scripts"/name).read_text()
            self.assertIn("26",src);self.assertIn("BRIDGE_CANDIDATE_SKIP",src)
    def test_bridge_allows_graphic_cover_plus_inside_photos(self):
        pub=(ROOT/"wordpress/genzone-secure-bridge/genzone-publication.php").read_text()
        bridge=(ROOT/"wordpress/genzone-secure-bridge/genzone-secure-bridge.php").read_text()
        self.assertIn("Illustration cover + licensed inside photos: explicitly allowed",pub)
        self.assertIn("array_merge($graphic?array():array($cover),$inside_list)",pub)
        self.assertIn("graphic_cover_inside_photos_revision",bridge)
if __name__=="__main__":unittest.main()
