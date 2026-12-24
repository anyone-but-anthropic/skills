import json
import re

from .changes import ASSETS, NAME
from .robots import AGENT, pattern, targets


def dump(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def waf(host, profile, inventory=None):
    if (
        len(host) > 253
        or "." not in host
        or not all(
            re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x)
            for x in host.split(".")
        )
    ):
        raise ValueError("Use a lowercase DNS hostname")
    names = targets(profile, True)

    def match(ns):
        return f'http.user_agent matches r"(?i){pattern(ns)}"'

    if inventory:
        clauses = []
        for name in names:
            clause = match([name])
            if name != "CCBot":
                clause += (
                    " and ip.src in {" + " ".join(inventory["services"][name]) + "}"
                )
            clauses.append("(" + clause + ")")
        cond = " or ".join(clauses)
    else:
        cond = match(names)
    expr = f'(http.host eq "{host}" and http.request.uri.path ne "/robots.txt" and ({cond}))'
    if len(expr) > 4096:
        raise ValueError("Expression too long. Use a managed IP list.")
    return {
        "action": "block",
        "description": f"{NAME} {host}",
        "expression": expr,
        "enabled": True,
    }


def render(args, inventory=None):
    host = args.host or "example.com"
    rule = waf(host, args.profile, inventory)
    names = targets(args.profile, True)
    message = (
        (ASSETS / "templates/403.txt").read_text(encoding="utf8")
        if args.humor
        else "403 Forbidden"
    )
    output = {}
    for path in sorted((ASSETS / "configurations").iterdir()):
        if not path.is_file() or path.suffix != ".in":
            continue
        output[path.stem] = (
            path.read_text(encoding="utf8")
            .replace("@@PATTERN@@", pattern(names))
            .replace("@@HOST@@", host)
            .replace("@@MESSAGE@@", json.dumps(message))
            .replace("@@NAMES@@", json.dumps(names)[1:-1])
        )
    output["waf.json"] = dump(rule)
    output["main.tf.json"] = dump(
        {
            "terraform": {
                "required_providers": {
                    "cloudflare": {
                        "source": "cloudflare/cloudflare",
                        "version": "~> 5.0",
                    }
                }
            },
            "variable": {"zone_id": {"type": "string"}},
            "resource": {
                "cloudflare_ruleset": {
                    "crawler_filter": {
                        "zone_id": "${var.zone_id}",
                        "name": "Custom rules",
                        "kind": "zone",
                        "phase": "http_request_firewall_custom",
                        "rules": [rule],
                    }
                }
            },
        }
    )
    output["ai-crawl-control.md"] = (
        f"# AI Crawl Control for {host}\n\nIn Crawlers, select Block only for these individual entries where present. Leave other actions unchanged. Verify /robots.txt remains readable before rollout. Use scoped WAF rules if zone-wide blocking would affect other hosts or the policy file.\n\n"
        + "".join(f"- {n}\n" for n in names if n != AGENT)
    )
    if AGENT in names:
        output["ai-crawl-control.md"] += (
            "\nHandle Claude-Agent separately with the HTTP filter.\n"
        )
    return output
