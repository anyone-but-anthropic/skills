import os
import re
import subprocess
from pathlib import Path

from .robots import missing, targets

FRAMEWORKS = {
    "Next.js": ("next", "public"),
    "Astro": ("astro", "public"),
    "Vite": ("vite", "public"),
    "Gatsby": ("gatsby", "static"),
    "Nuxt": ("nuxt", "public"),
    "SvelteKit": ("@sveltejs/kit", "static"),
    "Docusaurus": ("@docusaurus/core", "static"),
    "Hugo": ("hugo", "static"),
    "Jekyll": ("jekyll", ""),
}
VENDOR = {
    "vendor",
    "vendors",
    "node_modules",
    "third_party",
    "third-party",
    "external",
    "deps",
    ".venv",
    "venv",
}
BUILD = {
    "dist",
    "out",
    "build",
    "target",
    "coverage",
    ".next",
    "_site",
    "__pycache__",
    ".tox",
    ".cache",
}
DYNAMIC = r"(^|/)(robots\.(txt\.)?(js|ts|mjs|jsx|tsx|py|xml|liquid|njk)|robots\.txt/(route\.\w+|\+server\.\w+))$"
LICENSE = r"(?i)^(licen[cs]e|copying|notice|copyright|unlicense)([._-].*)?$"
GENERATED = (
    r"(?i)@generated|code generated|generated file|do not edit|automatically generated"
)


def git(*args):
    try:
        return subprocess.run(
            ["git", "--no-pager", *args],
            check=False,
            capture_output=True,
            timeout=8,
            encoding="utf8",
            errors="replace",
            env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"},
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def inspect(profile):
    data = {
        k: []
        for k in (
            "licenses",
            "copyright",
            "manifests",
            "vendored",
            "generated",
            "robots",
            "dynamic",
            "infrastructure",
            "restrictions",
            "channels",
            "warnings",
            "recommendations",
            "skipped",
        )
    }
    deps = set()
    nested = set()
    data["nested_sites"] = []
    files = set()
    for base, dirs, names in os.walk(
        ".", onerror=lambda e: data["skipped"].append(str(e))
    ):
        for name in sorted(dirs.copy()):
            p = Path(base, name)
            if (
                name == "anyone-but-anthropic"
                and p.parent.name == "skills"
                and (p / "SKILL.md").is_file()
            ):
                dirs.remove(name)
                data["skipped"].append(p.as_posix())
                continue
            if name in (
                "anyone-but-anthropic-config",
                ".git",
                ".hg",
                ".svn",
                ".ruff_cache",
                ".pytest_cache",
            ):
                dirs.remove(name)
            elif p.is_symlink() or name.lower() in VENDOR | BUILD:
                key = (
                    "skipped"
                    if p.is_symlink()
                    else "vendored"
                    if name.lower() in VENDOR
                    else "generated"
                )
                data[key].append(p.as_posix())
                dirs.remove(name)
        dirs.sort()
        for name in sorted(names):
            p = Path(base, name)
            path = p.as_posix()
            if p.is_symlink() or not p.is_file():
                data["skipped"].append(path)
                continue
            files.add(path)
            if name.startswith(".env") or p.suffix in (".pem", ".key", ".p12"):
                continue
            try:
                with p.open("rb") as f:
                    raw = f.read(512001)
            except OSError:
                data["skipped"].append(path)
                continue
            if b"\0" in raw:
                continue
            body = raw.decode("utf8", "replace")
            if (
                re.match(LICENSE, name)
                or "LICENSES" in p.parts
                or "SPDX-License-Identifier:" in body
            ):
                tags = re.findall(
                    r"(?im)SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+)", body
                )
                for label, rx in {
                    "MITNC": "MITNC-1.0",
                    "MIT": r"MIT License|permission is hereby granted, free of charge",
                    "Apache": "Apache License",
                    "BSD": "redistribution and use in source",
                    "GPL": "GNU .*General Public License",
                    "MPL": "Mozilla Public License",
                    "ISC": "ISC License",
                }.items():
                    if re.search(rx, body, re.IGNORECASE) and not (
                        label == "MIT" and "MITNC" in tags
                    ):
                        tags.append(label)
                data["licenses"].append([path, sorted(set(tags)) or ["review"]])
            for line in body.splitlines():
                if re.match(
                    r"(?i)^[\s#/*<!-]*(?:SPDX-FileCopyrightText:|copyright\b|\(c\) \d{4}|©)",
                    line,
                ):
                    data["copyright"].append([path, line.strip()[:180]])
            if re.search(GENERATED, body[:2000]) or ".min." in name:
                data["generated"].append(path)
            if re.search(
                r"^(package\.json|pyproject.toml|requirements.*txt|go.mod|Cargo.toml|Gemfile|composer.json|pom.xml|.*\.lock|.*-lock\..*|\.gitmodules)$",
                name,
            ):
                data["manifests"].append(path)
                if name == "package.json":
                    import json

                    try:
                        pkg = json.loads(body)
                        for key in (
                            "dependencies",
                            "devDependencies",
                            "peerDependencies",
                        ):
                            packages = pkg.get(key) or {}
                            if not isinstance(packages, dict):
                                raise ValueError("Invalid package list")
                            if path == "package.json":
                                deps.update(packages)
                            elif any(dep in packages for dep, _ in FRAMEWORKS.values()):
                                nested.add(p.parent.as_posix())
                    except (ValueError, AttributeError, TypeError):
                        data["warnings"].append("Inspect package.json manually")
            if name == "robots.txt":
                data["robots"].append(path)
                try:
                    issue = missing(body, targets(profile))
                    if issue:
                        data["warnings"].append(
                            f"{path} missing or conflicting: {', '.join(issue)}"
                        )
                except ValueError as e:
                    data["warnings"].append(f"{path}: {e}")
            if (
                re.search(DYNAMIC, path)
                or (name == "robots.txt" and ("{{" in body or body.startswith("---")))
                or (
                    p.suffix in (".js", ".ts", ".py", ".go", ".rb")
                    and re.search(r"""['"]/robots\.txt['"]""", body)
                )
            ):
                data["dynamic"].append(path)
            if re.search(
                r"(?i)nginx|httpd|\.htaccess|apache|traefik|haproxy|caddyfile|wrangler|cloudflare|_headers|_redirects|vercel|netlify|\.tf$|CNAME|\.github/workflows/.*pages",
                path,
            ) or re.search("actions/deploy-pages|cloudflare/pages-action", body):
                data["infrastructure"].append(path)
            if re.search(
                r"(?i)ClaudeBot|Claude-User|Claude-Agent|Claude-SearchBot|CCBot|GPTBot|Google-Extended|Content-Signal|AI-Training|anthropic-ai",
                body,
            ):
                data["restrictions"].append(path)
            if re.search(
                r"(?i)huggingface\.co|commoncrawl|bigcode|pypi\.org|npmjs|readthedocs|gitbook|mirror:|npm publish|twine upload",
                body,
            ):
                data["channels"].append(path)
    data["nested_sites"] = sorted(nested)
    frameworks = [
        label
        for label, (dep, _) in FRAMEWORKS.items()
        if dep in deps or any(f.startswith(dep + ".config.") for f in files)
    ]
    if any(f.startswith("hugo.") for f in files) and "Hugo" not in frameworks:
        frameworks.append("Hugo")
    if "_config.yml" in files and "Jekyll" not in frameworks:
        frameworks.append("Jekyll")
    if "Vite" in frameworks and len(frameworks) > 1:
        frameworks.remove("Vite")
    data["frameworks"] = frameworks or ["Static / unknown"]
    roots = {FRAMEWORKS[f][1] for f in frameworks}
    default = (
        next(iter(roots)) + "/" if len(roots) == 1 and "" not in roots else ""
    ) + "robots.txt"
    data["target"] = data["robots"][0] if len(data["robots"]) == 1 else default
    if default in data["robots"]:
        data["target"] = default
    data["ambiguous"] = (
        bool(nested)
        or len(roots) > 1
        or len(data["robots"]) > 1
        or bool(
            data["robots"]
            and default not in data["robots"]
            and data["target"]
            not in ("public/robots.txt", "static/robots.txt", "docs/robots.txt")
        )
        or bool(frameworks and data["robots"] and default not in data["robots"])
    )
    data["dependencies"] = sorted(deps)
    data["platforms"] = [
        key
        for key, rx in {
            "GitHub Pages": r"actions/deploy-pages|CNAME|pages.*yml",
            "Cloudflare Pages": r"wrangler|cloudflare|_routes.json",
            "Vercel": r"vercel",
            "Netlify": r"netlify",
        }.items()
        if any(re.search(rx, path, re.I) for path in data["infrastructure"])
    ]
    data["contributors"] = len(set(git("log", "--format=%ae").splitlines()))
    data["prior_license_changes"] = len(
        git("log", "--format=%H", "--", "LICENSE*", "COPYING*").splitlines()
    )
    data["remotes"] = git("remote").splitlines()
    for condition, msg in [
        (not data["robots"], "No static robots policy found"),
        (
            data["ambiguous"] or data["dynamic"],
            "Confirm the deployed route and edit generated policies at source",
        ),
        (
            data["remotes"],
            "Check for forks, public copies and mirrors. Local git cannot establish fork status",
        ),
        ("upstream" in data["remotes"], "Possible fork with upstream remote"),
        (
            data["contributors"] > 1,
            "Multiple contributor emails. Verify relicensing consent",
        ),
        (
            data["licenses"] or data["copyright"],
            "Review existing licenses and possible third-party copyright claims",
        ),
        (
            data["prior_license_changes"] or git("tag", "--list"),
            "Check previous permissive releases and surviving grants",
        ),
        (
            data["vendored"] or data["generated"] or data["manifests"],
            "Exclude dependencies, generated outputs and vendor trees from relicensing",
        ),
    ]:
        if condition:
            data["warnings"].append(msg)
    data["recommendations"] = [
        "Check each host's /robots.txt for " + ", ".join(targets(profile)),
        "Review registry, dataset and documentation copies separately",
        "Confirm ownership before changing licenses",
    ]
    return data
