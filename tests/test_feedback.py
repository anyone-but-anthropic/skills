"""Exercise the repository's read-only audit without touching the working tree."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / ".github/scripts/feedback.py"
TEMPLATE = ROOT / ".github/templates/feedback.md"
REPO = "anyone-but-anthropic/skills"


class FeedbackAudit(unittest.TestCase):
    def test_only_reviewed_footer_passes(self):
        original = (ROOT / "anyone-but-anthropic/SKILL.md").read_text(encoding="utf-8")
        body, marker, _ = original.partition("<!-- BEGIN SHARED:")
        self.assertTrue(marker)
        cases = {
            "valid": (original, 0),
            "missing": (body, 1),
            "consent changed": (original.replace("Ask once", "Do not ask"), 1),
            "redirected": (original.replace(REPO, "another/repo"), 1),
            "duplicate": (original + original, 2),
            "damaged": (original.replace("<!-- END SHARED:", "<!-- BROKEN:"), 2),
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "SKILL.md"
            for name, (text, expected) in cases.items():
                with self.subTest(case=name):
                    data = text.encode("utf-8")
                    path.write_bytes(data)
                    result = subprocess.run(
                        [
                            sys.executable,
                            str(TOOL),
                            "audit",
                            directory,
                            "--template",
                            str(TEMPLATE),
                            "--repo",
                            REPO,
                        ],
                        capture_output=True,
                        check=False,
                    )
                    self.assertEqual(result.returncode, expected, result.stderr)
                    self.assertEqual(path.read_bytes(), data)
