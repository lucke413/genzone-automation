import importlib.util, sys, types, unittest
# stub image gate
g=types.ModuleType("genzone_image_gate"); g.audit_article=lambda p,a:{"shareable":True}; g.cover_shareable=lambda *a:True
sys.modules["genzone_image_gate"]=g
spec=importlib.util.spec_from_file_location("ig","scripts/genzone_instagram_publish.py")
ig=importlib.util.module_from_spec(spec); spec.loader.exec_module(ig)
def post(url,w=1080,h=1350):
 return {"id":1,"_embedded":{"wp:featuredmedia":[{"source_url":url,"alt_text":"Soggetto","caption":{"rendered":""},"media_details":{"width":w,"height":h,"sizes":{"full":{"source_url":url,"width":w,"height":h}}}}]}}
class T(unittest.TestCase):
 def test_unified_host(self): self.assertIn("graph.facebook.com",ig.GRAPH)
 def test_external_rejected(self): self.assertEqual(ig.cover(post("https://slay24.it/x.jpg"))[0],"")
 def test_wp_jpeg_ok(self): self.assertIn("genzone.altervista.org",ig.cover(post("https://genzone.altervista.org/x.jpg"))[0])
 def test_png_rejected(self): self.assertEqual(ig.cover(post("https://genzone.altervista.org/x.png"))[0],"")
 def test_error_sanitized(self):
  e=ig.GraphError(400,{"code":100,"message":"bad access_token=SECRET123"})
  self.assertNotIn("SECRET123",str(e))
if __name__=="__main__": unittest.main()
