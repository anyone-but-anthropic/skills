# Compatibility and known gaps

| Site | Typical source | Check before deploying |
| --- | --- | --- |
| Static HTML | robots.txt beside index.html | Confirm the publish directory |
| Next.js | public/robots.txt | app/robots.ts, app/robots.txt and route handlers take precedence in review |
| Astro, Vite | public/robots.txt | Check publicDir and integration output |
| Nuxt | public/robots.txt | Review robots modules and server routes |
| Hugo | static/robots.txt | Check enableRobotsTXT and layouts/robots.txt |
| Jekyll | robots.txt | Keep Liquid and front matter in the generator |
| Gatsby, Docusaurus | static/robots.txt | Review robots plugins |
| SvelteKit | static/robots.txt | Check routes/robots.txt/+server.ts |
| GitHub Pages | source root or docs/robots.txt | A project subpath cannot set the origin policy |
| Cloudflare Pages | framework source | Check Functions, redirects and managed robots settings |
| Vercel, Netlify | framework source | Check rewrites, edge functions and publish directory |

Use `--robots docs/robots.txt` to select a known static file. For workspaces run from the deployed package or specify its source. For dynamic routes apply equivalent changes in generator code manually, render, then verify the deployed URL. Do not create a competing static file. Framework detection uses filenames and selected manifest keys. Custom roots, plugins, hidden routes, build-time transforms and platform dashboards can defeat detection.

The audit reads at most 512001 bytes per candidate, skips known dependency/build directories and reports signals, including possible false positives in examples. Dependency manifests and npm names are leads, not a complete SBOM. Git history may be shallow. Remote names cannot prove publication, authorship, licensing authority or fork status. Run in a trusted checkout, review symlinks and avoid concurrent writers.

Local verification covers the selected source, license text or generated bundle, never a deployment by implication. Supply the same profile, host and humor flags. Online verification performs a policy GET and page GET per simulated client without cookies, login or redirects. Use an authorized public, read-only endpoint. Page denials for control clients need comparison to pre-change results. The tool reports them and never auto-allows them. Require `--expect-403` only for UA rules. Source-gated rules require real traffic logs.

No guarantee against spoofing, other datasets, earlier copies, cached responses, collection through people or use under statutory exceptions. No retroactive deletion, fingerprinting, deceptive responses or model-specific execution restrictions.
