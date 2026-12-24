import re

from .audit import BUILD, GENERATED, VENDOR
from .changes import ASSETS, digest, safe

ID = "LicenseRef-MITNC-1.0"
USES = (
    "pretraining",
    "fine-tuning",
    "distillation",
    "evaluation",
    "benchmarking",
    "synthetic-data-generation",
    "dataset-redistribution",
    "retrieval-augmented-generation",
    "automated-content-collection",
)
FORMS = (
    "website",
    "training",
    "dataset",
    "api",
    "download",
    "clickwrap",
    "policy",
    "copyright",
)


def license_text(holder, year):
    text = (ASSETS / "licenses/MITNC-1.0.txt").read_bytes().decode()
    if (
        digest(text)
        != "2090f6c6012b88de074e5c60de0a0fcd54bccae4b6250be747ebe0e90c9dfb71"
    ):
        raise ValueError("License template integrity error")
    return text.replace("2026 The Shop", f"{year} {holder}", 1)


def append(old, s):
    if not old:
        return s
    return old.rstrip("\r\n") + "\n\n" + s


def apply(plan, args):
    holder, year = args.holder, args.year
    if (
        not holder
        or not re.fullmatch(r"[\w .,&'()@+-]{1,150}", holder)
        or not holder.strip()
        or not re.fullmatch("[0-9]{4}", str(year))
    ):
        raise ValueError("Supply a one-line --holder and four-digit --year")
    notice = f"Copyright (c) {year} {holder}"
    if args.license:
        if not (args.confirm_rights or args.dry_run):
            raise ValueError(
                "Confirm rights with --confirm-rights after checking contributors and upstream terms"
            )
        text = license_text(holder, year)
        old = plan.get("LICENSE")
        if old is not None and old != text:
            if not args.replace_license:
                raise ValueError(
                    "Existing LICENSE. Review rights and explicitly pass --replace-license to archive and replace it"
                )
            plan.set("LICENSE.previous.txt", old)
        plan.set("LICENSE", text, replace=True)
        note = f"{notice}\nSPDX-License-Identifier: {ID}\n"
        old = plan.get("NOTICE")
        if note not in (old or ""):
            plan.set("NOTICE", append(old, note), replace=True)
        if args.reuse:
            plan.set(f"LICENSES/{ID}.txt", text)
        if args.readme or args.badge:
            old = plan.get("README.md") or ""
            new = old
            if args.readme and "[MITNC-1.0](LICENSE)" not in old:
                if re.search(r"(?im)^#+\s+licen[sc]", old):
                    raise ValueError(
                        "Review existing README licensing section manually"
                    )
                new = append(
                    new,
                    "## License\n\n[MITNC-1.0](LICENSE) · Source-available. See exclusions and downstream conditions.\n",
                )
            if args.badge:
                badge = "[![MITNC-1.0](mitnc.svg)](LICENSE)"
                plan.set(
                    "mitnc.svg",
                    (ASSETS / "badges/mitnc.svg").read_text(encoding="utf8"),
                )
                if badge not in new:
                    new = badge + "\n\n" + new
            plan.set("README.md", new, replace=True)
        for path in args.header:
            p = safe(path)
            body = plan.get(p)
            if (
                body is None
                or {x.lower() for x in p.parts} & (BUILD | VENDOR)
                or re.search(GENERATED, body[:2000])
                or ".min." in path
            ):
                raise ValueError(f"Excluded header target {path}")
            prefix = {
                ".py": "#",
                ".sh": "#",
                ".rb": "#",
                ".go": "//",
                ".rs": "//",
                ".js": "//",
                ".ts": "//",
                ".c": "//",
                ".cpp": "//",
            }.get(p.suffix)
            if not prefix:
                raise ValueError(f"Unsupported header syntax {p}")
            block = f"{prefix} SPDX-FileCopyrightText: {year} {holder}\n{prefix} SPDX-License-Identifier: {ID}\n"
            if block in body:
                continue
            if re.search(
                r"copyright|SPDX-|licen[cs]ed under|©", body, re.IGNORECASE
            ) or body.startswith("\ufeff"):
                raise ValueError(f"Review prior notices or encoding in {p}")
            lines = body.splitlines(keepends=True)
            i = int(body.startswith("#!"))
            if p.suffix == ".py" and any(
                "coding" in l and l.startswith("#") for l in lines[:2]
            ):
                i = min(2, len(lines))
            plan.set(p, "".join(lines[:i]) + block + "".join(lines[i:]), replace=True)
    for form in args.terms:
        template = (ASSETS / f"templates/{form}.md").read_text(encoding="utf8")
        uses = args.restrict or ["pretraining", "fine-tuning"]
        body = template.replace("{notice}", notice).replace("{uses}", ", ".join(uses))
        plan.set("AI_POLICY.md" if form == "policy" else f"terms/{form}.md", body)
