# Releases

The skill and CLI share a semantic version. Update pyproject.toml, SKILL.md metadata, cli.py VERSION and CHANGELOG.md together. Keep the skill's LICENSE and NOTICE synchronized with the root. Run the checks in the README and build from a clean checkout with `python -m build` followed by `python scripts/release.py v0.1.0` (substitute your version).

After review, a maintainer can push a matching `vMAJOR.MINOR.PATCH` tag. Release runs the CI matrix and publishes the skill ZIP, wheel, source distribution and SHA256SUMS to GitHub Releases. No PyPI upload or infrastructure deployment. Protect release tags and restrict tag creation to maintainers. Verify the checksums and unpack the ZIP in an agent skills directory.

## Feedback instructions

CI and the release workflow check the embedded footer against
[the reviewed template](.github/templates/feedback.md). The
[helper and template source](https://github.com/zydo/skills/tree/7b54e187e263824e4d3e1caec108adf30027bf3c/skills/skill-feedback-loop)
is licensed under [MITNC-1.0](.github/scripts/LICENSE). Both maintenance
files stay outside the installable skill. No network access is required.

Run from the repository root. To add a missing footer, review the first
command’s preview and repeat it without `--dry-run`. Then run the audit.

```sh
python .github/scripts/feedback.py install anyone-but-anthropic --template .github/templates/feedback.md --repo anyone-but-anthropic/skills --dry-run
python .github/scripts/feedback.py audit anyone-but-anthropic --template .github/templates/feedback.md --repo anyone-but-anthropic/skills
```

For an intentional change, save the previous reviewed template first.
Use `update --previous PATH` in place of `install`, preview the diff, then
repeat without `--dry-run`. Review the destination and consent language
before committing both files. The audit checks text consistency. The host
agent remains responsible for honoring consent.
