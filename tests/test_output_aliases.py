import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class OutputAliasTests(unittest.TestCase):
    def run_case(self, script, path_role, output_name, hardlink=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "dist"
            out.mkdir()
            aliased = out / output_name
            aliased.write_bytes(b"ORIGINAL")
            source = root / "source"
            if hardlink:
                try:
                    source.hardlink_to(aliased)
                except OSError:
                    self.skipTest("hardlink unavailable")
            else:
                source = aliased
            inputs = {"pdf": root/"input.pdf", "base": root/"base.ttf", "joyo": root/"joyo.txt"}
            inputs[path_role] = source
            command = [sys.executable, str(ROOT/script), str(inputs["pdf"]),
                       "--base", str(inputs["base"]), "--out", str(out)]
            if script == "build_v2.py":
                command += ["--joyo", str(inputs["joyo"])]
            proc = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Output aliases", proc.stderr)
            self.assertEqual(aliased.read_bytes(), b"ORIGINAL")
            self.assertEqual(source.read_bytes(), b"ORIGINAL")

    def test_build_rejects_original_base(self):
        self.run_case("build.py", "base", "SagaWriting-Regular.ttf")

    def test_build_rejects_pdf_preview_alias(self):
        self.run_case("build.py", "pdf", "preview.png")

    def test_build_v2_rejects_base_alias(self):
        self.run_case("build_v2.py", "base", "SagaWriting-Regular.ttf")

    def test_build_v2_preserves_joyo_list(self):
        self.run_case("build_v2.py", "joyo", "coverage.json")

    def test_hardlink_alias(self):
        self.run_case("build.py", "base", "SagaWriting-Regular.ttf", hardlink=True)
