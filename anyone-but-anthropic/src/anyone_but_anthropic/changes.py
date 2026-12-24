"""Local, reversible text edits. The undo journal stays outside the checkout."""

import hashlib
import json
import stat
import tempfile
from pathlib import Path

NAME = "anyone-but-anthropic"
ASSETS = Path(__file__).parent / "assets"


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest() if s is not None else None


def safe(path):
    p = Path(path)
    if (
        p.is_absolute()
        or p.drive
        or not p.parts
        or any(x.lower() in ("..", ".git", ".hg", ".svn") or ":" in x for x in p.parts)
    ):
        raise ValueError(f"Unsafe path: {path}")
    for part in [*p.parents, p]:
        if part.is_symlink() or part.resolve() != Path.cwd().resolve() / part:
            raise ValueError(f"Unsafe link: {part}")
    if p.exists() and (not p.is_file() or p.stat().st_nlink > 1):
        raise ValueError(f"Not an independent file: {p}")
    return p


def read(p):
    p = safe(p)
    if not p.exists():
        return None
    if p.stat().st_size > 4_000_000:
        raise ValueError(f"Too large: {p}")
    s = p.read_bytes().decode()
    if "\0" in s:
        raise ValueError(f"Binary file: {p}")
    return s


def journal():
    return (
        Path.home()
        / (".local/state/" + NAME)
        / (digest(str(Path.cwd().resolve())) + ".json")
    )


def history():
    p = journal()
    return json.loads(p.read_bytes()) if p.exists() else []


def write(p, s):
    if s is None:
        p.unlink()
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(s.encode())
    try:
        if p.exists():
            tmp.chmod(stat.S_IMODE(p.stat().st_mode))
        elif p != journal():
            tmp.chmod(0o644)
        tmp.replace(p)
    finally:
        tmp.unlink(missing_ok=True)


class Plan:
    def __init__(self):
        self.before = {}
        self.after = {}

    def get(self, p):
        key = safe(p).as_posix()
        if key not in self.before:
            self.before[key] = read(key)
        return self.before[key]

    def set(self, p, s, *, replace=False):
        old = self.get(p)
        if old == s:
            return
        if old is not None and not replace:
            raise ValueError(f"Refusing to overwrite {p}. Review or revert first.")
        self.after[safe(p).as_posix()] = s

    def run(self, args):
        undo = args.command == "revert"
        records = history()
        if undo and records:
            for p, item in records[-1].items():
                old = self.get(p)
                if old == item["before"]:
                    continue
                if digest(old) != item["after"]:
                    raise ValueError(
                        f"Edited since apply: {p}. Reconcile manually before revert."
                    )
                self.set(p, item["before"], replace=True)
        print("Proposed changes:", flush=True)
        for p, s in self.after.items():
            print(
                "delete"
                if s is None
                else "create"
                if self.before[p] is None
                else "modify",
                p,
            )
        if not self.after and not (undo and records):
            print("No changes.")
            return
        if args.dry_run:
            return
        if not args.yes and input("Proceed [y/N]? ").strip().lower() not in (
            "y",
            "yes",
        ):
            return
        j = journal()
        j.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        lock = j.with_suffix(".lock")
        with lock.open("x"):
            pass
        try:
            if records != history():
                raise ValueError("History changed. Retry.")
            for p in self.after:
                if read(p) != self.before[p]:
                    raise ValueError(f"Changed during review: {p}")
            if not undo:
                records.append(
                    {
                        p: {"before": self.before[p], "after": digest(s)}
                        for p, s in self.after.items()
                    }
                )
                write(j, json.dumps(records))
            for p, s in self.after.items():
                write(safe(p), s)
            if undo:
                write(j, json.dumps(records[:-1]) if len(records) > 1 else None)
        finally:
            lock.unlink(missing_ok=True)
