# Select policy language independently

```sh
anyone-but-anthropic apply --terms policy --terms dataset --holder "Example Studio" --restrict pretraining --restrict distillation --dry-run
```

Repeat `--terms` for website, training, dataset, api, download, clickwrap, policy (AI_POLICY.md) or copyright. Other drafts go to terms/. Repeat `--restrict` to select exactly the following uses independently.

| Flag value | Scope to define in the final agreement |
| --- | --- |
| pretraining | Training a base model |
| fine-tuning | Adjusting weights of a trained model |
| distillation | Transferring model behavior |
| evaluation | Testing model quality or safety |
| benchmarking | Comparative measurement |
| synthetic-data-generation | Creating examples for further use |
| dataset-redistribution | Sharing originals or derivatives |
| retrieval-augmented-generation | Indexing or retrieving context for inference |
| automated-content-collection | Automated harvesting, including non-training uses |

Default draft selections are pretraining and fine-tuning. A narrower list does not narrow MITNC. Replace bracketed fields, identify covered content and entities, define exceptions and reconcile any conflicting grants before publication.

* **Advisory** — robots directives and public preference statements depend on recipients honoring them.
* **Technical** — a 403 blocks matching requests at that layer. It cannot remove existing copies.
* **Contractual** — present versioned terms before access and obtain affirmative assent where required. Keep evidence consistent with privacy law, offer decline and link the applicable terms. Drafting a clickwrap file does not implement the UI or establish assent.
* **Copyright** — authorship, scope, fair use and text/data mining exceptions depend on jurisdiction and facts. A notice cannot override statutory rights. Review with counsel. No template guarantees enforcement.
