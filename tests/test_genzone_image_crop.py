import io,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from PIL import Image
from genzone_image_crop import crop_to_ratio
def img(w,h):
    b=io.BytesIO();Image.new("RGB",(w,h),(120,80,40)).save(b,"JPEG");return b.getvalue()
class CropTests(unittest.TestCase):
    def test_vertical_internal_becomes_4_3(self):
        out=Image.open(io.BytesIO(crop_to_ratio(img(1280,1920),"inside")))
        self.assertAlmostEqual(out.size[0]/out.size[1],4/3,places=2)
    def test_cover_becomes_16_9(self):
        out=Image.open(io.BytesIO(crop_to_ratio(img(1000,1500),"cover")))
        self.assertAlmostEqual(out.size[0]/out.size[1],16/9,places=2)
    def test_bad_bytes_unchanged(self):
        self.assertEqual(crop_to_ratio(b"nope","inside"),b"nope")
if __name__=="__main__":unittest.main()
