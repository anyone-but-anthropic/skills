import ast
import contextlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "anyone-but-anthropic/src"))
from anyone_but_anthropic import cli, network, policy, robots, config, changes, audit


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(contextlib.chdir(tmp.name))
        Path("site").mkdir()
        self.enterContext(contextlib.chdir("site"))
        self.enterContext(patch.object(Path, "home", return_value=Path(tmp.name)))

    def call(self, *args, code=0):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            actual = cli.main(list(args))
        self.assertEqual(code, actual, output.getvalue())
        return output.getvalue()

    def test_audit(self):
        Path("vendor").mkdir()
        Path("LICENSE").write_text("Apache License\nCopyright Other")
        Path("nginx.conf").write_text("ClaudeBot")
        Path("package.json").write_text('{"dependencies":{"next":"*"}}')
        data = json.loads(self.call("audit", "--json"))
        self.assertEqual(["vendor"], data["vendored"])
        self.assertIn("nginx.conf", data["infrastructure"])
        self.assertIn("Apache", data["licenses"][0][1])
        self.assertTrue(data["copyright"])
        self.assertEqual(data["target"], "public/robots.txt")
        self.assertFalse(changes.journal().exists())

    def test_frameworks(self):
        for label, (dep, folder) in audit.FRAMEWORKS.items():
            with self.subTest(label=label):
                Path("package.json").write_text(
                    json.dumps({"dependencies": {dep: "*"}})
                )
                self.call("apply", "-y")
                self.assertTrue((Path(folder) / "robots.txt").is_file())
                self.call("revert", "-y")

    def test_dry_run(self):
        self.call("apply", "--dry-run", "--configs")
        self.assertEqual([], list(Path(".").iterdir()))
        self.assertFalse(changes.journal().exists())

    def test_decline(self):
        with patch("builtins.input", return_value="n"):
            self.call("apply")
        self.assertFalse(Path("robots.txt").exists())

    def test_monorepo(self):
        site = Path("apps/site")
        site.mkdir(parents=True)
        (site / "package.json").write_text('{"dependencies":{"next":"*"}}')
        self.call("apply", "-y", code=2)
        self.assertFalse(Path("robots.txt").exists())
        self.call("apply", "--robots", "apps/site/public/robots.txt", "-y")
        self.call("verify", "--robots", "apps/site/public/robots.txt")

    def test_dynamic(self):
        Path("robots.ts").touch()
        self.call("apply", "-y", code=2)
        self.assertFalse(Path("robots.txt").exists())

    def test_toml(self):
        Path(".anyone-but-anthropic.toml").write_text(
            'profile="full-exclusion"\nrobots="docs/robots.txt"'
        )
        self.call("apply", "-y")
        self.call("verify")
        self.assertIn("Claude-User", Path("docs/robots.txt").read_text())

    def test_paths(self):
        for path in (
            "../robots.txt",
            "./.git/robots.txt",
            "vendor/robots.txt",
            "LICENSE",
        ):
            self.call("apply", "--robots", path, "-y", code=2)

    def test_link(self):
        try:
            Path("robots.txt").symlink_to("../outside")
        except OSError:
            self.skipTest("No symlink privileges")
        self.call("apply", "-y", code=2)
        self.assertFalse(Path("../outside").exists())

    def test_revert(self):
        p = Path("robots.txt")
        original = b"# hello\r\nUser-agent: *\r\nDisallow: /old"
        p.write_bytes(original)
        self.call("apply", "--configs", "-y")
        self.call("verify")
        self.call("verify", "--configs")
        self.assertIn("No changes", self.call("apply", "--configs", "-y"))
        updated = p.read_bytes()
        p.write_bytes(updated + b"# later edit")
        self.call("revert", "-y", code=2)
        self.assertTrue(p.read_bytes().endswith(b"later edit"))
        self.assertTrue(Path(cli.OUT, "waf.json").exists())
        p.write_bytes(updated)
        self.call("revert", "-y")
        self.assertEqual(p.read_bytes(), original)
        self.assertFalse(Path(cli.OUT, "waf.json").exists())

    def test_license(self):
        p = Path("LICENSE")
        p.write_text("MIT License\nCopyright Other")
        base = [
            "apply",
            "--license",
            "MITNC-1.0",
            "--holder",
            "Example",
            "--year",
            "2026",
            "-y",
        ]
        self.call(*base, code=2)
        self.call(*base, "--confirm-rights", code=2)
        self.assertEqual(p.read_text(), "MIT License\nCopyright Other")
        Path("NOTICE").write_text("preserve this")
        Path("app.py").write_text("#!/usr/bin/python\nprint(1)\n")
        flags = [
            "--confirm-rights",
            "--replace-license",
            "--reuse",
            "--readme",
            "--badge",
            "--header",
            "app.py",
        ]
        self.call(*base, *flags)
        self.call("verify", "--license", "MITNC-1.0")
        self.assertTrue(
            Path("app.py").read_text().startswith("#!/usr/bin/python\n# SPDX")
        )
        self.assertTrue(Path("NOTICE").read_text().startswith("preserve this"))
        self.assertEqual(p.read_bytes(), Path(f"LICENSES/{policy.ID}.txt").read_bytes())
        self.assertFalse(Path("robots.txt").exists())
        self.assertIn("No changes", self.call(*base, *flags))
        self.call("revert", "-y")
        self.assertEqual(p.read_text(), "MIT License\nCopyright Other")

    def test_generated_headers(self):
        for body in ["# generated file", "# Copyright other"]:
            Path("foo.py").write_text(body)
            self.call(
                "apply",
                "--license",
                "MITNC-1.0",
                "--holder",
                "Test",
                "--confirm-rights",
                "--header",
                "foo.py",
                "-y",
                code=2,
            )
            self.assertFalse(Path("LICENSE").exists())

    def test_terms(self):
        for form in policy.FORMS:
            self.call(
                "apply",
                "--holder",
                "Test",
                "--terms",
                form,
                "--restrict",
                "evaluation",
                "-y",
            )
        text = Path("AI_POLICY.md").read_text()
        self.assertIn("evaluation", text)
        self.assertNotIn("fine-tuning", text)

    def test_configs(self):
        for prof in robots.PROFILES:
            self.call("apply", "--configs-only", "--profile", prof, "--humor", "-y")
            for p in Path(cli.OUT).iterdir():
                s = p.read_text()
                self.assertNotIn("@@", s)
                if p.suffix == ".py":
                    ast.parse(s)
                if p.suffix == ".json":
                    json.loads(s)
                if p.suffix == ".mjs" and shutil.which("node"):
                    subprocess.run(["node", "--check", str(p)], check=True)
                if p.suffix == ".go" and shutil.which("gofmt"):
                    subprocess.run(["gofmt", str(p)], check=True, capture_output=True)
                if p.suffix == ".rs" and shutil.which("rustfmt"):
                    subprocess.run(
                        ["rustfmt", "--edition", "2021", "--emit", "stdout", str(p)],
                        capture_output=True,
                        check=True,
                    )

    @unittest.skipUnless(shutil.which("node"), "node required")
    def test_worker(self):
        self.call("apply", "--configs-only", "-y")
        subprocess.run(
            [
                "node",
                "--input-type=module",
                "-e",
                """
import worker from './anyone-but-anthropic-config/worker.mjs';
globalThis.fetch=()=>new Response('ok');
for(const [ua,path,expected] of [['ClaudeBot/1','/',403],['ClaudeBot','/robots.txt?x',200],['Claude-User','/',200],['GPTBot','/',200],['FakeClaudeBot','/',200]]){
 const res=await worker.fetch(new Request('https://example.org'+path,{headers:{'User-Agent':ua}}));
 if(res.status!==expected)throw Error(ua);
}
""",
            ],
            check=True,
        )

    def test_http(self):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                ua = self.headers["User-Agent"]
                policy = self.path == "/robots.txt"
                status = 403 if ua == "ClaudeBot" and not policy else 200
                seen[ua, self.path] = status
                self.send_response(status)
                self.end_headers()
                if policy:
                    self.wfile.write(b"User-agent: ClaudeBot\nDisallow: /\n")

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            t = threading.Thread(target=server.serve_forever)
            t.start()
            try:
                self.call(
                    "verify",
                    "--url",
                    f"http://127.0.0.1:{server.server_port}/",
                    "--expect-403",
                )
            finally:
                server.shutdown()
                t.join()
        for ua in robots.CONTROLS:
            self.assertEqual(seen[ua, "/"], 200)
        self.assertEqual(seen["ClaudeBot", "/robots.txt"], 200)

    def test_cf(self):
        env = {"CLOUDFLARE_ZONE_ID": "a" * 32, "CLOUDFLARE_API_TOKEN": "mock"}
        args = ["apply", "--live-cloudflare", "--host", "example.org", "-y"]
        with (
            patch.dict(os.environ, env),
            patch.object(
                network,
                "fetch",
                return_value=(
                    200,
                    json.dumps({"success": True, "result": {"id": "b" * 32}}),
                ),
            ) as request,
        ):
            self.call(*args, "--dry-run")
            self.assertEqual(request.call_count, 1)
            self.call(*args)
            self.assertEqual(request.call_count, 3)
            self.assertEqual(request.call_args.kwargs["data"]["action"], "block")
            self.assertFalse(Path("robots.txt").exists())

    def test_source_ip(self):
        inv = {"services": {"ClaudeBot": ["192.0.2.1/32"]}}
        with patch.object(network, "refresh", return_value=inv):
            self.call("update", "--yes")
            rule = json.loads(Path(cli.OUT, "refresh/waf.json").read_text())
            self.assertIn("ip.src in {192.0.2.1/32}", rule["expression"])
            self.assertIn('ne "/robots.txt"', rule["expression"])
        with self.assertRaises(ValueError):
            config.waf('example.org" or true', "training-only")


class Robots(unittest.TestCase):
    def test_preservation(self):
        original = "# header\nUser-agent: *\nDisallow: /private\nUser-agent: GPTBot\nUser-agent: claudeBOT # keep note\nAllow: /public\nDisallow: /secrets\nSitemap: https://example.org/map\nUser-agent: ClaudeBot\nAllow: /path\nDisallow: /\n"
        body = robots.merge(original, ["ClaudeBot"])
        self.assertIn("Allow: /public\nDisallow: /secrets\nSitemap:", body)
        self.assertIn("keep note", body)
        self.assertTrue(body.startswith("# header\nUser-agent: *\nDisallow: /private"))
        self.assertEqual([], robots.missing(body, ["ClaudeBot"]))
        self.assertEqual(body, robots.merge(body, ["ClaudeBot"]))

    def test_empty_group(self):
        body = robots.merge("User-agent: Googlebot", ["ClaudeBot"])
        self.assertEqual(len(list(robots.groups(body))), 2)
        self.assertEqual(robots.missing(body, ["Googlebot"]), ["Googlebot"])

    def test_profiles(self):
        for p in robots.PROFILES:
            names = robots.targets(p, True)
            match = re.compile(robots.pattern(names), re.I)
            for n in names:
                self.assertRegex("Mozilla/5.0 (" + n.lower() + "/1.0)", match)
            for n in robots.CONTROLS + (
                "NotClaudeBot",
                "ClaudeBot-test",
                "ClaudeBot2",
                "Claude Code",
                "Anthropic",
            ):
                self.assertNotRegex(n, match)
            self.assertNotIn("Claude-Agent", robots.targets(p))
        self.assertEqual(robots.targets("training-only", True), ("ClaudeBot",))
        self.assertNotIn("CCBot", robots.targets("full-exclusion"))

    def test_conflict(self):
        body = "User-agent: ClaudeBot\nDisallow: /\nUser-agent: CLAUDEBOT\nAllow: /x"
        self.assertTrue(robots.missing(body, ["ClaudeBot"]))
        self.assertFalse(
            robots.missing(robots.merge(body, ["ClaudeBot"]), ["ClaudeBot"])
        )

    def test_invalid(self):
        for body in (
            "Disallow: /",
            "User-agent: ClaudeBot/1.0",
            "<html>",
            "x" * 512001,
        ):
            with self.assertRaises(ValueError):
                robots.merge(body, ["ClaudeBot"])
