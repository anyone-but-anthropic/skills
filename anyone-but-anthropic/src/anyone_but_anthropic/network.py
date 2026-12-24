"""Bounded GETs and a separately authorized, append-only Cloudflare operation."""

import ipaddress
import json
import os
import re
import tomllib
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .changes import NAME
from .robots import AGENT, CONTROLS, ROBOTS, missing, targets

SOURCES = {
    "policy": "https://privacy.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler",
    "browser": "https://support.claude.com/en/articles/18234133-how-do-anthropic-hosted-browsers-identify-themselves-when-they-browse-the-web-on-a-user-s-behalf",
    "bots": "https://claude.com/crawling/bots.json",
    "sail": "https://claude.com/.well-known/sail",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, ua=NAME + "/0.1.0", *, api=False, data=None, probe=False):
    headers = {"User-Agent": ua}
    if api:
        headers.update(
            Authorization="Bearer " + os.environ["CLOUDFLARE_API_TOKEN"],
            **{"Content-Type": "application/json"},
        )
    req = Request(
        url, headers=headers, data=json.dumps(data).encode() if data else None
    )
    try:
        with build_opener(NoRedirect).open(req, timeout=12) as r:
            body = b"" if probe else r.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Response too large")
            return r.status, body.decode("utf8", "replace")
    except HTTPError as e:
        e.close()
        if api:
            raise
        return e.code, ""


def refresh():
    responses = {}
    for key, url in SOURCES.items():
        status, body = fetch(url)
        if status != 200:
            raise ValueError(f"{url}: HTTP {status}")
        responses[key] = body
    sail = tomllib.loads(responses["sail"])
    bots = json.loads(responses["bots"])

    def network(value):
        net = ipaddress.ip_network(value)
        if not net.is_global or net.prefixlen < (16 if net.version == 4 else 32):
            raise ValueError("Review unexpected address range")
        return str(net)

    ips = sorted(
        {network(p.get("ipv4Prefix") or p["ipv6Prefix"]) for p in bots["prefixes"]}
    )
    pools = {
        p["name"]: [network(ip) for ip in p["ipv4_prefixes"] + p["ipv6_prefixes"]]
        for p in sail["prefix_sets"]
    }
    services = {}
    for item in sail["services"]:
        name = item["name"]
        if (
            name not in ROBOTS + (AGENT,)
            or name not in responses["browser" if name == AGENT else "policy"]
        ):
            raise ValueError(
                "Service list changed. Review authoritative sources before updating."
            )
        services[name] = sorted({ip for k in item["prefix_sets"] for ip in pools[k]})
    if set(services) != set(ROBOTS + (AGENT,)) or not all(services.values()) or not ips:
        raise ValueError("Incomplete address data")
    return {
        "sources": SOURCES,
        "services": services,
        "bots": ips,
        "bots_created": bots["creationTime"],
        "sail_modified": sail["modified"].isoformat(),
        "expires_after": sail["expires_after"],
    }


def remote(url, profile, enforce):
    parts = urlsplit(url)
    if (
        parts.scheme not in ("http", "https")
        or not parts.hostname
        or parts.username is not None
    ):
        raise ValueError("Supply an HTTP(S) URL without credentials")
    root = f"{parts.scheme}://{parts.netloc}/robots.txt"
    names = targets(profile, True)
    ok = True
    print("Simulated User-Agent requests only. No authenticated crawler identity.")
    for ua in CONTROLS + ROBOTS + (AGENT, "CCBot"):
        status, body = fetch(root, ua)
        page, _ = fetch(url, ua, probe=True)
        failures = missing(body, targets(profile)) if status == 200 else ["unavailable"]
        print(f"{ua}: robots={status} page={page} policy gaps={failures}")
        if failures or (enforce and ua in names and page != 403):
            ok = False
        if ua not in names and page >= 400:
            print("Review existing denial against a baseline. No changes made.")
    return ok


def cloudflare(rule, args):
    zone = os.environ["CLOUDFLARE_ZONE_ID"]
    if not re.fullmatch("[a-fA-F0-9]{32}", zone):
        raise ValueError("Invalid zone ID")
    base = f"https://api.cloudflare.com/client/v4/zones/{zone}/rulesets"

    def request(path, data=None):
        result = json.loads(fetch(base + path, api=True, data=data)[1])
        if not result.get("success"):
            raise ValueError("Cloudflare rejected request")
        return result["result"]

    current = request("/phases/http_request_firewall_custom/entrypoint")
    for old in current.get("rules", []):
        if old.get("description") == rule["description"]:
            if (
                old.get("expression") == rule["expression"]
                and old.get("action") == "block"
                and old.get("enabled", True)
            ):
                print("Already installed.")
                return
            raise ValueError("Review conflicting rule in Cloudflare")
    print("Proposed WAF append", zone, json.dumps(rule, indent=2))
    if args.dry_run:
        return
    if not args.yes and input("Append live rule [y/N]? ").lower() != "y":
        return
    rid = current["id"]
    if not re.fullmatch("[a-fA-F0-9]{32}", rid):
        raise ValueError("Invalid ruleset ID")
    result = request(f"/{rid}/rules", rule)
    print("Review ruleset", rid, "version", result.get("version"))
