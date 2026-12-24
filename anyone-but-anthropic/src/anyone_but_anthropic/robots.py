"""Conservative edits to RFC 9309 groups. No wildcard expansion."""

import re

PROFILES = ("training-only", "full-exclusion", "maximum-protection")
ROBOTS = ("ClaudeBot", "Claude-SearchBot", "Claude-User")
AGENT = "Claude-Agent"
CONTROLS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "Googlebot",
    "Google-Extended",
    "Bingbot",
    "PerplexityBot",
    "Mozilla/5.0",
)


def targets(profile, http=False):
    if profile == PROFILES[0]:
        return ROBOTS[:1]
    return (
        ROBOTS
        + ((AGENT,) if http else ())
        + (("CCBot",) if profile == PROFILES[2] else ())
    )


def pattern(names):
    return r"(^|[^A-Za-z0-9_-])(" + "|".join(names) + r")([^A-Za-z0-9_-]|$)"


def groups(body):
    if (
        len(body.encode()) > 512000
        or "\0" in body
        or re.search(r"<(!doctype|html)", body, re.IGNORECASE)
    ):
        raise ValueError("Invalid or oversized robots.txt")
    agents, rules = [], []
    for i, line in enumerate(body.removeprefix("\ufeff").splitlines()):
        raw = line.split("#", 1)[0].strip()
        key, sep, val = raw.partition(":")
        key, val = key.strip().lower(), val.strip()
        if key == "user-agent":
            if not re.fullmatch(r"[\w*-]+", val, re.ASCII):
                raise ValueError(f"Ambiguous agent at line {i + 1}")
            if rules:
                yield agents, rules
                agents, rules = [], []
            agents.append((i, val.lower()))
        elif key in ("allow", "disallow"):
            if not sep or not agents:
                raise ValueError(f"Orphan rule at line {i + 1}")
            rules.append((i, key, val))
        elif re.match(r"(?i)^(user-agent|allow|disallow)\b", raw):
            raise ValueError(f"Malformed rule at line {i + 1}")
    if agents:
        yield agents, rules


def missing(body, names):
    """Require an explicit root denial with no nonempty Allow in any matching group."""
    parsed = list(groups(body))
    result = []
    for name in names:
        rules = [
            (k, v)
            for agents, rs in parsed
            if name.lower() in dict(agents).values()
            for _, k, v in rs
        ]
        if ("disallow", "/") not in rules or any(k == "allow" and v for k, v in rules):
            result.append(name)
    return result


def merge(body, names):
    need = {n.lower() for n in missing(body, names)}
    if not need:
        return body
    nl = "\r\n" if "\r\n" in body else "\n"
    bom = "\ufeff" if body.startswith("\ufeff") else ""
    lines = body.removeprefix(bom).splitlines(keepends=True)

    def comment(i):
        lines[i] = "# superseded: " + lines[i]

    for agents, rules in groups(body):
        selected = [i for i, n in agents if n in need]
        if not selected:
            if not rules:
                lines.append(nl + "Disallow:" + nl)
            continue
        if len(selected) < len(agents):
            for i in selected:
                comment(i)
            if not rules:
                lines.append(nl + "Disallow:" + nl)
        else:
            for i, key, val in rules:
                if key == "allow" and val:
                    comment(i)
            # Keep a rule boundary even when every previous rule was an allow.
            i = agents[-1][0]
            lines[i] = lines[i].rstrip("\r\n") + nl + "Disallow: /" + nl
    result = bom + "".join(lines)
    for n in missing(result, names):
        if result and not result.endswith(("\r", "\n")):
            result += nl
        if result and not result.endswith(nl + nl):
            result += nl
        result += f"User-agent: {n}{nl}Disallow: /{nl}"
    if missing(result, names):
        raise ValueError("Cannot safely merge robots groups")
    return result
