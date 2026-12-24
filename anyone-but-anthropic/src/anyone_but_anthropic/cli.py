import argparse
import datetime
import json
import sys
import tomllib

from . import network, policy
from .audit import BUILD, VENDOR, inspect
from .changes import NAME, Plan, read, safe
from .config import dump, render, waf
from .robots import PROFILES, merge, missing, targets

VERSION = "0.1.0"
OUT = NAME + "-config"


def parser():
    p = argparse.ArgumentParser(prog=NAME)
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True)
    for cmd in ("audit", "apply", "verify", "revert", "update"):
        s = sub.add_parser(cmd)
        if cmd != "revert":
            s.add_argument("--profile", choices=PROFILES)
            s.add_argument("--robots", metavar="PATH")
        if cmd in ("apply", "revert", "update"):
            s.add_argument("--dry-run", action="store_true")
            s.add_argument(
                "-y",
                "--yes",
                action="store_true",
                help="accept the printed plan without prompting",
            )
        if cmd in ("apply", "update", "verify"):
            s.add_argument("--host", help="DNS hostname for rule generation")
            s.add_argument(
                "--configs",
                action="store_true",
                help="include local edge and middleware templates",
            )
            s.add_argument("--humor", action="store_true")
        if cmd == "audit":
            s.add_argument("--json", action="store_true")
        if cmd == "apply":
            s.add_argument("--license", choices=["MITNC-1.0"])
            s.add_argument("--holder")
            s.add_argument("--year", type=int)
            for flag in (
                "replace-license",
                "confirm-rights",
                "reuse",
                "readme",
                "badge",
                "configs-only",
                "live-cloudflare",
                "source-ip",
            ):
                s.add_argument("--" + flag, action="store_true")
            s.add_argument("--header", action="append", default=[], metavar="PATH")
            s.add_argument("--terms", choices=policy.FORMS, action="append", default=[])
            s.add_argument(
                "--restrict", choices=policy.USES, action="append", default=[]
            )
        if cmd == "verify":
            s.add_argument("--source-ip", action="store_true")
            s.add_argument("--url")
            s.add_argument("--expect-403", action="store_true")
            s.add_argument("--license", choices=["MITNC-1.0"])
    return p


def options(argv):
    a = parser().parse_args(argv)
    if a.command == "revert":
        return a
    cfg = tomllib.loads(read("." + NAME + ".toml") or "")
    if set(cfg) - {"profile", "robots", "host", "holder", "year"}:
        raise ValueError("Unknown configuration key")
    for k, v in cfg.items():
        if not isinstance(v, int if k == "year" else str):
            raise TypeError(f"Invalid {k}")
        if k == "robots" and (
            getattr(a, "license", None)
            or getattr(a, "terms", None)
            or getattr(a, "url", None)
            or getattr(a, "configs", False)
            and a.command == "verify"
        ):
            continue
        if hasattr(a, k) and getattr(a, k) is None:
            setattr(a, k, v)
    a.profile = a.profile or PROFILES[0]
    if a.profile not in PROFILES:
        raise ValueError("Unknown profile")
    if a.profile == PROFILES[2]:
        print(
            "Maximum protection also targets Common Crawl. This can affect other providers.",
            file=sys.stderr,
        )
    return a


def route(a, report):
    if report["dynamic"] and not a.robots:
        raise ValueError(
            "Dynamic robots detected. Edit the generator or specify a separate static --robots path."
        )
    if report["ambiguous"] and not a.robots:
        raise ValueError("Ambiguous project. Specify --robots PATH")
    p = safe(a.robots or report["target"])
    if (
        p.name != "robots.txt"
        or p.as_posix() in report["dynamic"] + report["generated"]
        or set(p.parts) & (VENDOR | BUILD)
    ):
        raise ValueError(
            "Choose a static source robots.txt outside vendor/build directories"
        )
    return p


def verify(a):
    ok = True
    if a.expect_403 and not a.url:
        raise ValueError("--expect-403 requires --url")
    if a.url:
        ok = network.remote(a.url, a.profile, a.expect_403)
    if a.license:
        import re

        text = read("LICENSE") or ""
        match = re.search(r"^Copyright \(c\) (\d{4}) (.+)$", text, re.MULTILINE)
        if not match or text != policy.license_text(match[2], match[1]):
            print("LICENSE differs from canonical MITNC-1.0")
            ok = False
    if a.configs:
        for name, body in render(a, network.refresh() if a.source_ip else None).items():
            if read(f"{OUT}/{name}") != body:
                print("Missing or changed", name)
                ok = False
    if not (a.license or a.url or a.configs) or a.robots:
        p = route(a, inspect(a.profile))
        failures = missing(read(p) or "", targets(a.profile))
        if failures:
            print("Missing denial or conflicting Allow:", *failures)
            ok = False
    print("Selected checks passed." if ok else "Review failed checks.")
    return int(not ok)


def run(argv):
    a = options(argv)
    plan = Plan()
    if a.command == "verify":
        return verify(a)
    if a.command == "audit":
        report = inspect(a.profile)
        if a.robots:
            report["target"] = str(route(a, report))
        report["profile"] = a.profile
        if a.json:
            print(json.dumps(report, indent=2))
        else:
            for k, v in report.items():
                print(k.replace("_", " ").capitalize(), ":", v)
        return
    if a.command == "update":
        inventory = network.refresh()
        print(
            "Refreshed published identities. Review expiry and provider documentation before deployment."
        )
        for name, body in {
            **render(a, inventory),
            "sources.json": dump(inventory),
        }.items():
            plan.set(
                f"{OUT}/refresh/{name}",
                body,
                replace=managed(f"{OUT}/refresh/{name}"),
            )
    if a.command == "apply":
        if (
            a.header
            or a.reuse
            or a.badge
            or a.readme
            or a.replace_license
            or a.confirm_rights
        ) and not a.license:
            raise ValueError("License options require --license")
        if a.restrict and not a.terms:
            raise ValueError("Select --terms before --restrict")
        legal = a.license or a.terms
        if legal and (
            a.robots or a.configs or a.configs_only or a.live_cloudflare or a.source_ip
        ):
            raise ValueError("Run policy and technical changes separately")
        if a.source_ip and not (a.live_cloudflare or a.configs or a.configs_only):
            raise ValueError(
                "Select --configs or --live-cloudflare for source matching"
            )
        if a.live_cloudflare:
            if not a.host or a.configs or a.configs_only:
                raise ValueError(
                    "Live operation requires a hostname and runs separately"
                )
            return network.cloudflare(
                waf(a.host, a.profile, network.refresh() if a.source_ip else None), a
            )
        if legal:
            if a.year is None:
                a.year = datetime.date.today().year
            report = inspect(a.profile)
            print(
                "Rights review:",
                report["licenses"],
                report["copyright"],
                *report["warnings"],
                sep="\n",
            )
            print(
                "MITNC excludes more than training. Check prior releases, forks and contributor permissions."
            )
            policy.apply(plan, a)
        else:
            print("Profile", a.profile, "HTTP targets", *targets(a.profile, True))
            if not a.configs_only:
                p = route(a, inspect(a.profile))
                plan.set(p, merge(plan.get(p) or "", targets(a.profile)), replace=True)
            if a.configs or a.configs_only:
                for name, body in render(
                    a, network.refresh() if a.source_ip else None
                ).items():
                    path = f"{OUT}/{name}"
                    plan.set(path, body, replace=managed(path))
    plan.run(a)


def managed(path):
    from .changes import digest, history

    for record in reversed(history()):
        if path in record:
            return digest(read(path)) == record[path]["after"]
    return False


def main(argv=None):
    try:
        return run(argv) or 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError) as e:
        print("Error:", e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
