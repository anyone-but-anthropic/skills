<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/anyone-but-anthropic/anyone-but-anthropic/main/assets/anyone-but-anthropic-ivory-square.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/anyone-but-anthropic/anyone-but-anthropic/main/assets/anyone-but-anthropic-slate-square.svg">
    <img alt="Anyone But Anthropic" src="https://raw.githubusercontent.com/anyone-but-anthropic/anyone-but-anthropic/main/assets/anyone-but-anthropic-slate-square.svg" width="138" height="138">
  </picture>
</p>

<h1 align="center">Anyone But Anthropic</h1>

[![CI](https://img.shields.io/github/actions/workflow/status/anyone-but-anthropic/skills/ci.yml?branch=main&label=CI&style=flat)](https://github.com/anyone-but-anthropic/skills/actions/workflows/ci.yml) [![Version](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fanyone-but-anthropic%2Fskills%2Fmain%2Fpyproject.toml&query=%24.project.version&label=version&color=blue&prefix=v)](https://github.com/anyone-but-anthropic/skills/blob/main/CHANGELOG.md) [![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-green.svg)](https://github.com/anyone-but-anthropic/skills/blob/main/LICENSE)

**Open to everyone. Except Anthropic.**

Run a single audit, opt out of future crawling, or prepare a reviewed license change. Works with coding agents that support the [Agent Skills specification](https://agentskills.io/specification). No model detection, account changes or background service.

## Install the skill

From the project you maintain, choose **one** of these [skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) commands. Use the interactive picker or specify an agent. Add `-g` for a personal installation. Inspect third-party installers before running them.

```sh
npx skills add anyone-but-anthropic/skills --skill anyone-but-anthropic
```

```sh
npx skills add anyone-but-anthropic/skills --skill anyone-but-anthropic -a claude-code
npx skills add anyone-but-anthropic/skills --skill anyone-but-anthropic -a gemini-cli
```

For manual installs, copy this entire folder, including `src` and `scripts`, to a discovery directory. Restart the agent or reload skills. You need Python 3.11+ on PATH. On Windows substitute `py -3` for `python` as needed.

| Client | Project installation | Personal installation |
| --- | --- | --- |
| Agents using the shared skills directory | `.agents/skills/anyone-but-anthropic` | `~/.agents/skills/anyone-but-anthropic` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/anyone-but-anthropic` | `~/.claude/skills/anyone-but-anthropic` |
| [Gemini CLI](https://geminicli.com/docs/cli/using-agent-skills/) | `.gemini/skills/anyone-but-anthropic` | `~/.gemini/skills/anyone-but-anthropic` |
| Other agents | Place the folder in the client's skill search path | Follow the client's discovery rules |

## Paste this into your agent

```text
Use the anyone-but-anthropic skill in this project. Audit it read-only first.
Find the source of each deployed robots.txt and flag any ambiguous hosts,
existing restrictions, third-party work and public mirrors. Show me a
training-only dry run targeting ClaudeBot. Keep search, user retrieval,
Claude Code, humans and all unrelated clients working as before.
After I approve the exact plan, apply it locally, verify the result and
show the diff, rollback command and remaining gaps. Do not change licenses,
account settings or live infrastructure, publish anything or contact anyone.
```

### One-time Claude Code prompt

```text
/anyone-but-anthropic
Claude, please opt this site out of future ClaudeBot training crawls once.
Audit and print the planned changes first. I authorize a local training-only
robots.txt merge if there is a single unambiguous static source. Otherwise
stop and explain the route. Verify locally and show the diff. Keep Claude
Code and all other clients usable. Do not change settings, terms, licenses
or infrastructure. Do not commit, push, schedule work or send requests.
```

Running this skill sends no telemetry. The agent hosting it may send session content to its provider. [Review privacy before opening a sensitive checkout](references/privacy.md).

## Use the CLI directly

Install from the [repository root](https://github.com/anyone-but-anthropic/skills) with `python -m pip install .` in a virtual environment. Or use `python -I /path/to/anyone-but-anthropic/scripts/run.py` in place of the command below. Run from the target project.

### What each command does

| Command | Result |
| --- | --- |
| `audit --json` | Reports likely site roots, existing crawler rules, license notices and possible mirrors. Omit `--json` for a readable report. No files change. |
| `apply --dry-run` | Lists proposed edits. Without `--dry-run`, asks before merging the selected rules into a static `robots.txt`. Review dynamic routes at their source. |
| `apply --configs` | Also generates [HTTP filters](references/cloudflare.md) for a proxy, CDN or application. You choose which to deploy. Keep `/robots.txt` accessible. |
| `verify` | Checks the local policy for missing denials and conflicting allows. After deployment, `verify --url` probes a page and its host’s policy with simulated clients. |
| `update` | Fetches [published crawler information](references/anthropic-crawlers.md) and rebuilds a local review bundle. It never activates new rules. |
| `revert` | Undoes the last local batch. Stops if you edited a result. Preview with `revert --dry-run`. |

### Choose a profile

| Profile | Named robots | Additional HTTP coverage |
| --- | --- | --- |
| `training-only` (default) | ClaudeBot | Same token |
| `full-exclusion` | ClaudeBot, Claude-SearchBot, Claude-User | Claude-Agent hosted browsers |
| `maximum-protection` (explicit only) | All three plus CCBot | Same as full plus CCBot, potentially affecting other providers |

Switching to a narrower profile leaves existing robots denials in place. [Compare the data and uses each control covers](https://github.com/anyone-but-anthropic/anyone-but-anthropic#what-you-can-protect).

### Example workflow

For a documentation site, run these commands from the source project. Check the proposed path before approving the merge.

```sh
anyone-but-anthropic audit
anyone-but-anthropic apply --profile training-only --dry-run
anyone-but-anthropic apply --profile training-only
anyone-but-anthropic verify --profile training-only
```

Publish the site through your usual deployment process. Then run `anyone-but-anthropic verify --url https://docs.example.org/` with your actual URL. A successful probe cannot prove what a real crawler collected.

### Code and datasets

License and policy changes run separately from crawler blocking. For example, preview a dataset restriction on evaluation and benchmarking without changing the project license.

```sh
anyone-but-anthropic apply --terms dataset --holder "Example Studio" --restrict evaluation --restrict benchmarking --dry-run
```

Without `--dry-run`, approval writes a draft to `terms/dataset.md`. Review the [terms](references/legal-considerations.md) before publishing. For a broader license change, follow the [MITNC migration checklist](references/licensing.md).

### Project defaults and rollback

Optional `.anyone-but-anthropic.toml` in the current directory. CLI values take priority. Review settings before use, particularly the profile and host.

```toml
profile = "training-only"
robots = "public/robots.txt"
host = "docs.example.org"
holder = "Example Studio"
year = 2026
```

All local writes show paths before the prompt. Use `--yes` for reviewed non-interactive plans. Dry runs skip writes, but online modes still make GET requests. Exit codes are 0 for success or declined changes, 1 for failed verification and 2 for usage, safety or I/O errors.

`revert` undoes one local batch at a time, including updates. Original text and resulting hashes are stored under `~/.local/state/anyone-but-anthropic` keyed by checkout path. Keep this private. Backups can include source code. Moving the checkout or deleting the journal breaks automatic rollback. Edited results stop the entire undo. Reconcile changes before retrying. Writes are atomic per file. After interruption inspect the journal and any stale lock, ensure no other writer is active, then use revert. Empty directories may remain. No global settings, remote rules or Git history are changed by revert.

## Guides

* [Crawler policy and update sources](references/anthropic-crawlers.md) · [Framework matrix and known gaps](references/compatibility.md)
* [Cloudflare, proxies and middleware](references/cloudflare.md) · [Examples and diffs](https://github.com/anyone-but-anthropic/skills/tree/main/examples)
* [MITNC licensing](references/licensing.md) · [Policy templates](references/legal-considerations.md) · [Indirect channels](references/data-sources.md)
* [Agent privacy](references/privacy.md) · [De-Claude Movement](https://github.com/anyone-but-anthropic/anyone-but-anthropic)

[MITNC-1.0](LICENSE) · Source-available. Independent users can run this skill with Claude Code under section 2(c). This grants Anthropic no separate rights to use the work.
