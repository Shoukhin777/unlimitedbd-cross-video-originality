import copy,json,subprocess,sys,tempfile,unittest,shutil,os
from pathlib import Path
from core import audit
ROOT=Path(__file__).resolve().parent
EX=json.loads((ROOT/"example.json").read_text())
class AuditTests(unittest.TestCase):
    def test_deterministic_no_mutation(self):
        obj=copy.deepcopy(EX); result=audit(obj)
        self.assertEqual(obj,EX);self.assertEqual(result,audit(obj))
    def test_cli_json(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.json")],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout),audit(EX))
    def test_cli_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"invalid.json";path.write_text("[]")
            p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(path)],capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
    def test_mirror(self):
        self.assertEqual(audit(EX)["match_fraction"],1)
    def test_identical(self):
        self.assertEqual(audit(dict(EX,reference=EX["candidate"]))["match_fraction"],1)
    def test_flat(self):
        self.assertEqual(audit(dict(EX,candidate=[[20]*72]))["state"],"insufficient_evidence")
    def test_different(self):
        f=[(i//9)*25 for i in range(72)]
        g=[200 if i%9%2 else 20 for i in range(72)]
        self.assertEqual(audit(dict(EX,candidate=[f],reference=[g]))["match_fraction"],0)
    def test_bad_distance(self):
        with self.assertRaises(ValueError): audit(dict(EX,max_distance=64))

    def test_synthetic_media(self):
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            if os.environ.get("UBD_REQUIRE_FFMPEG")=="1": self.fail("FFmpeg and FFprobe required")
            self.skipTest("external FFmpeg and FFprobe not installed")
        from fixtures import make_fixture
        with tempfile.TemporaryDirectory() as tmp:
            path=make_fixture(tmp,'motion')
            args=[sys.executable,str(ROOT/"tool.py"),"--media",str(path)]
            args+=["--reference",str(path)]
            p=subprocess.run(args,capture_output=True,text=True,timeout=90)
            self.assertEqual(p.returncode,0,p.stderr)
            result=json.loads(p.stdout)
            self.assertEqual(result["state"],"measured")
            self.assertEqual(result["match_fraction"],1)
