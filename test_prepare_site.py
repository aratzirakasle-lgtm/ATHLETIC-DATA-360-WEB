import hashlib
import tempfile
import unittest
from pathlib import Path
from prepare_site import check_release, prepare

class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src = self.root / "incoming"
        self.src.mkdir()
        self.preview = self.root / "preview.html"
        self.preview.write_bytes(b"<h1>Preview</h1>")
        self.html = self.src / "candidate.html"
        self.html.write_bytes(b"<h1>Test release</h1>")
        self.out = self.root / "site"
        self.cfg = dict(mode="release", version=828, run_id=123, artifact="ATHLETIC-DATA-360-V828", sha256=hashlib.sha256(self.html.read_bytes()).hexdigest(), bytes=self.html.stat().st_size, publication_allowed=True)
    def test_preview_ignores_private_files(self):
        prepare({"mode":"preview"}, self.src, self.preview, self.out)
        self.assertEqual(list(self.out.iterdir()), [self.out / "index.html"])
        self.assertEqual((self.out / "index.html").read_bytes(), self.preview.read_bytes())
    def test_release(self):
        prepare(self.cfg, self.src, self.preview, self.out)
        self.assertEqual((self.out / "index.html").read_bytes(), self.html.read_bytes())
    def test_no_approval(self):
        with self.assertRaises(ValueError):
            check_release(dict(self.cfg, publication_allowed=False))
    def test_wrong_hash(self):
        with self.assertRaises(ValueError):
            prepare(dict(self.cfg, sha256="0"*64), self.src, self.preview, self.out)
        self.assertFalse(self.out.exists())
    def test_extra_file(self):
        (self.src / "private.json").write_text("{}")
        with self.assertRaises(ValueError):
            prepare(self.cfg, self.src, self.preview, self.out)
        self.assertFalse(self.out.exists())
    def test_wrong_size(self):
        with self.assertRaises(ValueError):
            prepare(dict(self.cfg, bytes=1), self.src, self.preview, self.out)
    def test_invalid_run(self):
        with self.assertRaises(ValueError):
            check_release(dict(self.cfg, run_id="123"))
    def test_preview_with_extra_fields(self):
        with self.assertRaises(ValueError):
            check_release({"mode":"preview", "publication_allowed":True})

if __name__ == "__main__":
    unittest.main()
