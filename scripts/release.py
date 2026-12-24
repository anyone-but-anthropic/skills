"""Validate the shared version and assemble a portable release without local state."""

import hashlib
from pathlib import Path
import re
import sys
import tomllib
import zipfile

root = Path(__file__).resolve().parents[1]
skill = root / "anyone-but-anthropic"
project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf8"))["project"]
version = project["version"]


def check(condition, message):
    if not condition:
        raise SystemExit(message)


check(re.fullmatch(r"\d+\.\d+\.\d+", version), "Expected a stable semantic version")
check(
    f'version: "{version}"' in (skill / "SKILL.md").read_text(encoding="utf8"),
    "Skill version mismatch",
)
check(
    f'VERSION = "{version}"'
    in (skill / "src/anyone_but_anthropic/cli.py").read_text(encoding="utf8"),
    "CLI version mismatch",
)
check(
    f"## {version}" in (root / "CHANGELOG.md").read_text(encoding="utf8"),
    "Missing changelog",
)
for name in ("LICENSE", "NOTICE"):
    check((skill / name).read_bytes() == (root / name).read_bytes(), name)
for page in [skill / "SKILL.md", skill / "README.md", *skill.glob("references/*.md")]:
    for link in re.findall(r"\]\(([^)#]+)", page.read_text(encoding="utf8")):
        if not link.startswith("https://"):
            check((page.parent / link).is_file(), f"Missing link {link}")
if sys.argv[1:] == ["--check"]:
    sys.exit()
check(sys.argv[1:] == ["v" + version], "Tag mismatch")
dist = root / "dist"
dist.mkdir(exist_ok=True)
with zipfile.ZipFile(dist / f"{skill.name}-{version}.zip", "w") as bundle:
    for p in sorted(skill.rglob("*")):
        if (
            not p.is_file()
            or p.name.startswith(".")
            or any(x.endswith(".egg-info") or x == "__pycache__" for x in p.parts)
        ):
            continue
        info = zipfile.ZipInfo(p.relative_to(root).as_posix())
        info.external_attr = 0o100644 << 16
        bundle.writestr(info, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
files = sorted(
    p for p in dist.iterdir() if p.name.endswith((".whl", ".tar.gz", ".zip"))
)
check(
    len(files) == 3 and all(version in f.name for f in files),
    "Use a clean dist directory with wheel and sdist",
)
(dist / "SHA256SUMS").write_text(
    "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files),
    encoding="ascii",
    newline="\n",
)
