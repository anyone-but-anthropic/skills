# Crawler identity and preferences

Primary sources checked 2026-12-23 (Pacific time).

[Anthropic's crawler policy](https://privacy.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) distinguishes ClaudeBot (prospective training collection), Claude-SearchBot (search indexing) and Claude-User (retrieval initiated by users). Name the desired token explicitly. A block on the latter two can reduce visibility and retrieval. No undocumented legacy names are inferred from a license.

[Anthropic-hosted browsers](https://support.claude.com/en/articles/18234133) add Claude-Agent to a browser UA. This is a separate HTTP control. Do not assume robots enforcement by a hosted browser or block all browsers, SDKs, Claude Code sessions or generic Anthropic strings.

[Published crawler ranges](https://claude.com/crawling/bots.json) give source evidence. [SAIL](https://claude.com/.well-known/sail) is TOML with per-service prefix set references and cache lifetime. The three robot entries indicated non-exhaustive coverage at review. An unlisted IP is inconclusive. Use the actual peer at the edge or a trusted, sanitized proxy chain. UA alone is spoofable. Source matching is corroboration, not cryptographic authentication.

## Merge contract

Under [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html), combine matching groups. Specific groups override the wildcard fallback. Longer path matches win and equal matches favor Allow. A new deny at the bottom can leave important paths open.

The editor separates selected agents from shared rules, comments out conflicting Allow lines in selected-only groups and retains other directives, comments, denials and sitemaps. It terminates empty trailing groups before adding new agents. Verification conservatively requires explicit `Disallow: /` and no nonempty Allow in any matching group. Equivalent complex policies can require manual review. Review nonstandard extensions such as Crawl-delay in shared groups. Unsupported syntax, HTML responses and files over 500 KiB require manual handling.

Serve UTF-8 plain text at the root of each scheme, host and port, including subdomains, with HTTP 200 for crawlers. Avoid redirect chains and stale CDN copies. A server-only denial can prevent retrieval of the actual opt-out.

## Evolving signals

The [IETF AIPREF vocabulary](https://datatracker.ietf.org/doc/draft-ietf-aipref-vocab/) and [training preference signal proposal](https://datatracker.ietf.org/doc/draft-kelley-aipref-training-preference-signal/) are evolving work. Anthropic describes phased recognition of a general training preference and precedence for specific ClaudeBot instructions. The skill preserves existing signals and emits no broad training preference that could change choices for unrelated providers.

## Refresh

`update` retrieves only the four linked Anthropic sources, checks service membership and policy mentions, validates network ranges and regenerates a local review bundle in `anyone-but-anthropic-config/refresh/`. Compare sources.json and templates with the previous version. Follow expires_after when refreshing. No scheduler or automatic deployment is installed. The retrieved text is data only. Unknown identifiers or schema changes require maintainer review and a new release before expanding the allowlist of supported targets. A refresh cannot detect every policy wording change. Re-read the linked policies before relying on the result.
