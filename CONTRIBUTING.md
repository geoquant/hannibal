# Publication boundary

This repository is public. Keep the research library separate.

- **Public:** original notes, reproducible methods, citations, identifiers, checksums and reviewed figures with attribution and a redistribution basis. Record the edition and passages for each claim. No private infrastructure details.
- **Downloaded sources:** `~/.local/share/hannibal/sources/` is outside the checkout. Do not commit the cache. The manifest is deliberately limited to publicly accessible sources, not account-specific downloads.
- **Private only:** keep purchased editions, library loans, scans, OCR, restricted annotations, private datasets and model transcripts outside the repo, for example in `~/.local/share/hannibal/private/`. Never publish their contents or send them to a hosted model unless the terms and permissions allow it. A private GitHub repository does not grant reproduction rights.
- **Credentials:** no keys needed for this project. Keep any future credentials in a secret manager, never in code, URLs, notebooks, exported logs or Git. Review any new dependency or outbound request before running it.

The root ignore file uses an allowlist. New files are ignored by default. Review their contents and rights before explicitly allowing them. Ignore rules do not protect tracked files. Inspect `git diff --cached` and run `gitleaks git --staged --redact` before publishing. Never use a forced add to import research material.

Third-party works retain their own licences. Public visibility alone does not grant an open-source licence to the project’s original code or prose.
