# Keep using Claude deliberately

Checked 2026-12-23 against [Claude Code data usage](https://code.claude.com/docs/en/data-usage) and [model improvement controls](https://privacy.claude.com/en/articles/12109829-how-do-i-change-my-model-improvement-privacy-settings).

* For consumer access including Claude Code, check the signed-in account, open Settings → Privacy and disable model improvement if desired. Check the setting again after switching accounts. This is separate from website crawling.
* Commercial Team, Enterprise and API terms generally exclude training on code and prompts by default, with explicit sharing programs and contract-specific exceptions. Verify the actual account, linked gateway and retention terms. No-training and zero retention are separate commitments.
* Feedback can include transcripts. Anthropic describes five-year retention for transcripts sent via /feedback, /bug and /share. Review the payload, skip unnecessary sharing and consider applicable safety reviews and legal retention.
* A local editor can send context to remote services. Exclude credentials, minimize permissions, inspect tool and connector access, and use an approved local environment when content must stay offline. Do not paste confidential source into prompts. Turning off improvement cannot undo past submissions.

The skill has no vendor gate and never changes global agent settings. A one-time opt-out concerns future crawler activity.
