# License migration

Sources verified 2026-12-23. The [canonical MITNC-1.0 text](https://github.com/the-shop/mitnc/blob/5230ebdd3ca877695d18482a0c079fd1074df595/LICENSE) is bundled verbatim under src/anyone_but_anthropic/assets/licenses. SHA-256 `2090f6c6012b88de074e5c60de0a0fcd54bccae4b6250be747ebe0e90c9dfb71`. Only the copyright year and holder change, following [upstream instructions](https://github.com/the-shop/mitnc/blob/5230ebdd3ca877695d18482a0c079fd1074df595/README.md).

MITNC excludes defined parties from use much more broadly than training, includes downstream obligations and expressly addresses independent users' choice of tools in section 2(c). You may run the skill with Claude Code for independent purposes. No execution gate is installed. Consider whether your provider's data handling is compatible with your obligations.

This is a **source-available** license. It does not meet [OSI's nondiscrimination criterion](https://opensource.org/osd). [SPDX custom references](https://spdx.github.io/spdx-spec/latest/annexes/spdx-license-expressions/) use `SPDX-License-Identifier: LicenseRef-MITNC-1.0`. This is a local identifier. [REUSE](https://reuse.software/faq/) workflows should include LICENSES/LicenseRef-MITNC-1.0.txt, per-file attribution and checks with `reuse lint`. The CLI cannot certify compliance.

1. Audit and review repository ancestry, signed contributor grants, employers, contractor assignments, submodules, notices, generated outputs, dependencies and releases. Check GitHub fork status in the UI or `gh repo view --json isFork,parent`. Prior MIT, Apache, BSD, GPL or other terms can survive. Keep upstream grants and notices intact. Never assume additional restrictions are compatible with copyleft. Isolate your contributions or stop if rights are unclear.
2. Preview the migration. The year defaults to the current local year. Supply a fixed year for reproducibility.

   ```sh
   anyone-but-anthropic apply --license MITNC-1.0 --holder "Example Studio" --year 2026 --readme --badge --reuse --header app.py --dry-run
   ```

3. Only after rights review, replace `--dry-run` with `--confirm-rights`. Existing differing LICENSE files additionally require `--replace-license`. This archives the old text as LICENSE.previous.txt. An archive alone does not discharge upstream obligations. NOTICE is extended. Reconcile alternative license filenames, package metadata and preexisting README sections manually. Headers are explicit per path. Review generated changes for shebangs, encodings, build tags and upstream material.
4. Run `verify --license MITNC-1.0` and inspect the diff. It checks the canonical body and format. Verify ownership and related files separately.

[GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) explains public viewing and forking and license detection limits. A custom license may show as Other. A public license change cannot recall copies or eliminate legal exceptions. Get qualified advice before changing terms.
