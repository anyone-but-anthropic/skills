# Try it without a deployment

Copy one fixture into an empty temporary directory and run the CLI there. No package installation is needed for these detection fixtures.

| Fixture | Before | After training-only apply |
| --- | --- | --- |
| [static](static) | [Shared rule and wildcard](static/robots.txt) | [ClaudeBot isolated, Googlebot unchanged](static/robots.after.txt) |
| [next](next) | Manifest only | public/robots.txt denies ClaudeBot |
| [dynamic](dynamic) | Generated route | Automatic editing stops. Add a ClaudeBot rule in the generator and test its rendered output |

```sh
anyone-but-anthropic audit --json
anyone-but-anthropic apply --dry-run
anyone-but-anthropic apply --yes
anyone-but-anthropic verify
anyone-but-anthropic revert --yes
```

For the static fixture compare robots.txt to robots.after.txt before reverting. To try full exclusion generate configurations separately with `apply --profile full-exclusion --configs-only --host docs.example.org`. Review the generated Worker and WAF JSON locally.
