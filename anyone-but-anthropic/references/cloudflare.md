# Deploy selective HTTP controls

Sources reviewed 2026-12-23. Generate locally with `anyone-but-anthropic apply --configs-only --profile full-exclusion --host docs.example.org`. Output lives under `anyone-but-anthropic-config/`. Supply your real host before deployment. Deploy only the reviewed adapter. Keep the output outside the web root. Apply robots policy separately or use `--configs` alongside the merge.

## Cloudflare

1. [AI Crawl Control](https://developers.cloudflare.com/ai-crawl-control/features/manage-ai-crawlers/) provides per-crawler actions. Use the generated ai-crawl-control.md checklist. Check observed entries, host scope, [WAF interaction](https://developers.cloudflare.com/ai-crawl-control/configuration/ai-crawl-control-with-waf/) and response settings. Avoid blanket AI blocks. If the managed action would intercept /robots.txt or other hosts, use the path-scoped WAF alternative instead. Never create a blanket skip rule.
2. Prefer provider-verified identities where available. The [WAF rule](https://developers.cloudflare.com/waf/custom-rules/create-api/) in waf.json limits the host, excludes /robots.txt and matches delimited UA tokens. The [matches operator](https://developers.cloudflare.com/ruleset-engine/rules-language/operators/) requires Business or Enterprise. For source corroboration add `--source-ip` to generation or live apply. This fetches current service prefixes from [SAIL](https://claude.com/.well-known/sail) for Anthropic WAF and Terraform conditions only. CCBot remains UA-only. Refresh before expiry. Unlisted addresses can pass. Review the rule order, rate limits, normalization, challenges, cache behavior and existing higher-priority blocks.
3. For an isolated new zone the [Terraform v5](https://developers.cloudflare.com/terraform/examples-by-product/security/waf-custom-rules/) main.tf.json defines the zone entry point. Run `terraform init`, `terraform validate` and `terraform plan -var zone_id=YOUR_ZONE_ID`. If a zone ruleset exists import and reconcile it first, preserving all rules and order. Prefer adding the individual rule to the existing managed resource. Never overwrite the whole ruleset as a shortcut.
4. For a Workers route restricted to your host, test worker.mjs with `npx wrangler dev worker.mjs`. It forwards unaffected requests to the origin. Ensure a valid origin and avoid recursive routing. This and the following adapters are UA-only fallbacks.

### Optional live WAF append

Use a token scoped to the specific zone with Zone WAF Edit and required ruleset read access, via `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ZONE_ID` in your process environment. Keep secrets out of files, commands and chat. Confirm the host and zone independently. The CLI reads the existing entry point, checks for an identical named rule, then proposes a single append. It stops on absent entry points or a conflicting named rule. A dry run still reads the API.

```sh
anyone-but-anthropic apply --live-cloudflare --host docs.example.org --source-ip --dry-run
anyone-but-anthropic apply --live-cloudflare --host docs.example.org --source-ip
```

Only run the second command with explicit infrastructure authorization. The prompt precedes the POST. Record the rule ID and ruleset version in the dashboard. Update changed IP conditions through a reviewed dashboard edit. Roll back by removing just that rule after reviewing intervening changes. Local revert never calls the API.

## Reverse proxies

| Output | Placement and validation |
| --- | --- |
| nginx.conf + nginx-server.conf | Include maps in http and guard inside the chosen server. Run `nginx -t` |
| apache.conf | VirtualHost with mod_rewrite, before other rewrites. Run `apachectl configtest` |
| Caddyfile | Import anthropic_filter inside the site and run `caddy validate --config Caddyfile --adapter caddyfile` |
| haproxy.cfg | In the intended HTTP frontend before forwarding. Run `haproxy -c -f haproxy.cfg` against the complete config |
| traefik.yml + deny.mjs | Traefik v3 file provider. Run `node deny.mjs` on the same loopback network. Check port 8743, router priority, TLS entry point and dynamic config logs in staging. Add a corresponding plain HTTP router only if not redirecting to HTTPS |

## Middleware

Mount once, before application routes. Scope to the intended host. Preserve existing authorization and rate limits.

| File | Integration |
| --- | --- |
| express.mjs | Import the default function as filter and call `app.use(filter)` at root |
| middleware.ts | Merge into the existing Next middleware. [Next 16+](https://nextjs.org/docs/app/getting-started/proxy) uses proxy.ts and a proxy export |
| fastapi_filter.py | `app.middleware("http")(filter_agent)` |
| django_filter.py | Add the module's dotted filter_agent path to MIDDLEWARE |
| filter.go | `filter.Filter(handler)` with net/http |
| filter.rs | Axum 0.8 `router.layer(axum::middleware::from_fn(filter_agent))` |

Add `--humor` for the optional rejection letter in app, Worker and Node examples. Native proxy and WAF responses stay professional. Test in staging with `curl -i -A ClaudeBot https://docs.example.org/robots.txt` and the same request to a public page. Expect 200 for policy and 403 for a UA-only rule. Compare control traffic to a baseline. With source conditions, inspect genuine edge logs rather than spoofing IP headers.
