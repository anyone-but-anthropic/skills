<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/anyone-but-anthropic/anyone-but-anthropic/main/assets/anyone-but-anthropic-ivory-square.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/anyone-but-anthropic/anyone-but-anthropic/main/assets/anyone-but-anthropic-slate-square.svg">
    <img alt="Anyone But Anthropic" src="https://raw.githubusercontent.com/anyone-but-anthropic/anyone-but-anthropic/main/assets/anyone-but-anthropic-slate-square.svg" width="138" height="138">
  </picture>
</p>

<h1 align="center">Anyone But Anthropic</h1>

[![CI](https://img.shields.io/github/actions/workflow/status/anyone-but-anthropic/skills/ci.yml?branch=main&label=CI&style=flat)](https://github.com/anyone-but-anthropic/skills/actions/workflows/ci.yml) [![Version](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fanyone-but-anthropic%2Fskills%2Fmain%2Fpyproject.toml&query=%24.project.version&label=version&color=blue&prefix=v)](CHANGELOG.md) [![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-green.svg)](https://github.com/anyone-but-anthropic/skills/blob/main/LICENSE)

**Open to everyone. Except Anthropic.**

[Install the skill and copy a prompt](anyone-but-anthropic/README.md) · [Background and evidence](https://github.com/anyone-but-anthropic/anyone-but-anthropic) · [Limitations](anyone-but-anthropic/references/compatibility.md)

The skill and CLI help you opt out of Anthropic training crawls while keeping search and user-requested browsing available. [Choose what to protect](https://github.com/anyone-but-anthropic/anyone-but-anthropic#what-you-can-protect) or [see what each command changes](anyone-but-anthropic/README.md#what-each-command-does).

```sh
npx skills add anyone-but-anthropic/skills --skill anyone-but-anthropic
```

For the standalone CLI, run `python -m pip install .` in this checkout, then run `anyone-but-anthropic audit` in the project you maintain. Python 3.11+, no third-party runtime dependencies.

## Development

Run `python -m unittest discover -s tests -v` and `python scripts/release.py --check`. [Release process](RELEASING.md) · [Changelog](CHANGELOG.md)

## License

[MITNC-1.0](LICENSE) · Copyright (c) 2026 anyone-but-anthropic. Source-available. Independent users can choose their own tools under section 2(c). Review the full license for restrictions on use for Anthropic's benefit. No project file controls crawling of github.com.
