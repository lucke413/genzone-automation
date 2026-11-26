"""GENZONE V16 requires actual sources, cleared photography and safe affiliate cards."""
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from v16_editorial_gate import fail_reasons
from article_amazon import validate_amazon, amazon_blocks

class V16EditorialTests(unittest.TestCase):
    def test_empty_and_rumor_without_sources_are_blocked(self):
        article={"headline":"Due creator sono insieme? Ecco cosa sappiamo della nuova coppia",
                 "type":"news","category":"People & Gossip","body":"Frase. "*280,
                 "sources":[],"photo":{"status":"none"},"media":[],
                 "publication":{"status":"approved"},"review":{"editor_approved":True}}
        failures=fail_reasons(article)
        self.assertTrue(any("source" in x for x in failures))
        self.assertTrue(any("cover" in x for x in failures))
        self.assertTrue(any("subject_people" in x for x in failures))
    def test_rumor_flagged_when_missing_disclaimer(self):
        article={"headline":"Amici, un video fa discutere la nuova possibile coppia",
                 "type":"news","category":"People & Gossip","body":"Esempio. "*280,
                 "sources":[{"url":"https://example.org/news","role":"primary"}],
                 "subject_people":["Esempio"],"rumor":True,
                 "photo":{"status":"none"},"media":[],
                 "publication":{"status":"approved"},"review":{"editor_approved":True}}
        self.assertIn("unconfirmed relationship rumours must be clearly identified as unconfirmed",
                      fail_reasons(article))
    def test_amazon_requires_clearance_and_no_fake_prices(self):
        item={"asin":"B012345678","title":"Album dell'artista",
              "context":"Il disco citato nell'articolo musicale originale",
              "affiliate_disclosure":True,"relevance_confirmed":True}
        self.assertFalse(validate_amazon([item]))
        html=amazon_blocks([item])
        self.assertIn("gz_amazon_pick",html)
        self.assertIn('approved="yes"',html)
        self.assertTrue(validate_amazon([{**item,"price":"9,99"}]))
        self.assertTrue(validate_amazon([{**item,"relevance_confirmed":False}]))
    def test_reset_requires_wpcli_confirm_and_verified_backup(self):
        text=(ROOT/"tools/RESET-GENZONE-V16.ps1").read_text(encoding="utf-8")
        for expected in ("CANCELLA TUTTO GENZONE","wp-config.php",
                         "genzone-test.local","dbBackup","uploads-originali.zip",
                         "ZipFile]::OpenRead","Get-FileHash",
                         "'post','delete',$id,'--force'"):
            self.assertIn(expected,text)
        self.assertIn("if (-not $Execute)",text)
        self.assertIn("function Invoke-GzWpCli",text)
        self.assertIn("function Resolve-GzWpRuntime",text)
        self.assertIn("wp-cli.phar",text)
        self.assertIn("lightning-services",text)
        self.assertIn("$script:WpCliPhar",text)
        self.assertIn("Resolve-GzWpRuntime",text)
        self.assertIn("-CommandType Application",text)
        self.assertIn("& $script:WpCliExecutable",text)
        self.assertNotIn("function WP(",text)
        self.assertNotIn("& wp ",text)
        self.assertNotIn(" WP @(",text)
    def test_workflow_explicit_and_no_automatic_delete(self):
        workflow=(ROOT/"docs/archive/workflows/build-genzone-v16-relaunch.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:",workflow)
        self.assertNotIn("powershell.exe -File tools/RESET-GENZONE-V16.ps1 -Execute",workflow)
        self.assertIn("GENZONE-V16-RELAUNCH-LOCALWP",workflow)
    def test_editorial_mix(self):
        data=json.loads((ROOT/"config/genzone_editorial_v16.json").read_text(encoding="utf-8"))
        self.assertEqual(data["version"],16)
        share=sum(x["target_share"] for x in data["sections"])
        self.assertAlmostEqual(share,1)
        self.assertGreaterEqual(sum(x["target_share"] for x in data["sections"][:3]),.70)
if __name__=="__main__":
    unittest.main()
