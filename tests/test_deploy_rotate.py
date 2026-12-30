import pathlib, unittest
class T(unittest.TestCase):
 def test_always_rotate(self):
  s=(pathlib.Path(__file__).parents[1]/"scripts/genzone_deploy_recovery.py").read_text()
  self.assertIn("Always rotate",s); self.assertNotIn("if not bindings:\n        api(\"PUT\",\"/secrets\"",s)
if __name__=="__main__": unittest.main()
