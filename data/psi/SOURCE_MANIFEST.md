# PSI dataset local source manifest

Downloaded for local archival only. Do not commit this directory. Do not upload the JSON to LLM APIs or run simulation against it until usage terms are satisfied.

## Final paths

- Dataset JSON: `/Users/shaneson/Github/BenchmarkForSimulation2/data/psi/PSI_dataset.json`
- Placement action: `saved_new`
- Upstream README copy: `/Users/shaneson/Github/BenchmarkForSimulation2/data/psi/upstream_README.md`
- Structure stats (keys/counts only): `/Users/shaneson/Github/BenchmarkForSimulation2/data/psi/structure_stats.json`
- This manifest: `/Users/shaneson/Github/BenchmarkForSimulation2/data/psi/SOURCE_MANIFEST.md`

## Source

- Preferred repository: https://github.com/isle-dev/PSI
- Alternate repository (not used as download source): https://github.com/wpengda/PSI
- Default branch (isle-dev/PSI): `main`
- Pinned commit (isle-dev/PSI `main` HEAD at download time): `0f9f72a75455eb9c7d5d03b27f4afd4ebb9fb45a`
- Commit URL: https://github.com/isle-dev/PSI/commit/0f9f72a75455eb9c7d5d03b27f4afd4ebb9fb45a
- File path in repo: `PSI_dataset.json` (repository root)
- Commit-pinned raw URL: https://raw.githubusercontent.com/isle-dev/PSI/0f9f72a75455eb9c7d5d03b27f4afd4ebb9fb45a/PSI_dataset.json
- GitHub contents blob SHA-1 (API, not SHA-256): `192507b771d08abbc9b67adce23d2dd379ce851e`
- GitHub API reported size: 2165378 bytes
- Upstream README commit-pinned raw URL: https://raw.githubusercontent.com/isle-dev/PSI/0f9f72a75455eb9c7d5d03b27f4afd4ebb9fb45a/README.md

### Alternate repo note

- wpengda/PSI default branch: `main`
- wpengda/PSI `main` HEAD at check time: `a5084ed5afadfb164feb8782572a106978ae9d32`
- `PSI_dataset.json` GitHub blob SHA-1 is identical in both repos (`192507b771d08abbc9b67adce23d2dd379ce851e`, 2165378 bytes).
- `README.md` blob SHA-1 differs: isle-dev `7016f895d94c85d73729d98a2291f5dcb659d307` (14784 bytes) vs wpengda `493a4d0da20d1c45103f5400fab2fe0cb6280399` (15002 bytes).
- Neither repository lists a LICENSE file. GitHub `license` field is null for both.

## Download integrity

- Downloaded at (Asia/Shanghai): 2026-11-25 18:50:22 CST
- Local SHA-256 of JSON: `320240b6f55c926fc0c5c597e39e1a73a132468068e5af65915c46aab6f96df5`
- Local byte count of JSON: 2165378
- Local SHA-256 of upstream README copy: `8502c5cf278280fb1c8d3965116e9cbe0a5717567a41309869ff11d2a11c69e4`
- Local byte count of upstream README copy: 14784
- JSON parses: yes
- Empirical record count: 357
- Top-level structure: list list
- Paper's stated analytic sample / release size: 357 structured interview transcripts / 357 participants after exclusions (arXiv:2502.12109v2). This manifest records the empirical count above; it does not assume equality.

## License and use restrictions

### Repository

- isle-dev/PSI and wpengda/PSI: no LICENSE file in the repository root; GitHub reports `license: null`.
- Upstream README (pinned commit above) has sections Abstract, About, PSI Questions, PSI Dataset Structure, PSI Dataset Example, and BibTex. It does **not** state a data license, commercial-use terms, or an approval process.

### Paper (data terms — these govern the dataset, not the PDF license)

Source: arXiv:2502.12109v2, https://arxiv.org/abs/2502.12109 (HTML/text extract of the paper body).

In the appendix/section describing the Personality Structured Interview dataset and data collection, the paper states:

> "We will share the dataset that we have obtained permission to share, which also excludes any personally identifiable information. This portion of the data is available upon request and may not be used for any commercial purposes. Academic use is permitted only with prior approval."

Ethics text in the paper also says participants gave informed consent, IRB approval was obtained, and "the publicly shared dataset was carefully screened to remove any personally identifiable information." Open-ended answers (including Q1 about where the participant is from) may still contain identifying details; this archive was not scanned for PII and must be treated as potentially identifying.

### Paper PDF / abstract license (does **not** automatically license the data)

- arXiv abstract page https://arxiv.org/abs/2502.12109 (retrieved 2026-11-25) shows article rights as Creative Commons Attribution-NonCommercial-ShareAlike 4.0: http://creativecommons.org/licenses/by-nc-sa/4.0/
- A CC license on the paper PDF/article is not a data license for `PSI_dataset.json`. Public downloadability from GitHub is not prior academic approval and is not permission for commercial use.
- No author contact or approval request was made as part of this download.

## Handling rules for this copy

- Archive only; no simulation, no LLM API upload, no git commit of the raw JSON.
- Do not print or share subject responses, names, or other record values.
- Project shared `.gitignore` was left unchanged. This directory is listed in local `.git/info/exclude` only.
