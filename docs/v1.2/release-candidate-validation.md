# V1.2.0 release validation

29 December 2026. The live results below describe the independently reviewed candidate.

| Check | Result |
|---|---|
| Python tests and dependency compatibility | 96 passed. `pip check` passed. |
| Frontend | TypeScript and Vite built successfully. Three standard Edge journeys passed, including live Ollama. The separate live OpenAI journey passed twice, with five genuine screenshots and verified PDF and CSV downloads. |
| Scripted conversation regression | 9/9 passed. |
| Extended provider comparison | GPT-5.4 mini 32/35 and Ollama 25/35. Scenario integrity 35/35 on each. All outcomes retained. |
| Cloud budget | USD 0.182727 additional estimated spend out of USD 0.50, including the demonstration and its capture replay. The local cloud flag stayed disabled in `.env`. |
| Analytical inputs | Rebuilt offline into a separate SQLite database and output directory. All 38 baseline and dynamic export hashes matched. Run ID `7c04ee831e1cc471f591`, 54 scenarios, 633,362 ordered player-spell comparisons. |
| Relocated workspace | Installed from the candidate in a clean Windows path containing spaces, with a new virtual environment, a new npm install and a fresh build. Passed the same 96 tests and 9 scripted turns. Confirmed HTTP frontend, baseline, manual criteria, PDF export and cloud disabled. |
| Published tags | Public V1.0.0 remains at `eb5b6a01796b720fc1e79d298260566a57495ed4`. Public V1.1.0 remains at `55307d559bd6daac1bf3927d6056c51ddd51dd1f`. |
| Dependencies | npm audit found zero advisories. pip-audit found Pillow 13.0.0 affected by CVE-2026-137940. The advisory lists no patched version. The API has no image-upload or ImageMath operation. |

[Provider evaluation](extended-provider-evaluation.md) · [Live demonstration](openai-interview-demo.md) · [Security controls](security.md) · [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)

## Final offline checks

- Passed 99 Python tests, 9 scripted turns, two offline Edge journeys and the TypeScript/Vite build. The provider browser journeys were excluded from this run. The confirmation tests exercise correct proposals and proposals with wrong arguments or normalized weights.
- Reverified the 38 historical export hashes, 54 scenarios, 633,362 ordered comparisons and the canonical Parejo ranking. The original live evaluation records, including failed cases, are preserved.
- Rechecked the Pillow package index and advisory. The latest published version was 13.0.0, and the advisory listed no patched release. The service has no image-upload or ImageMath operation.

## Archive contents and reproducibility scope

The packaging script verifies the previously published V1.1 archive SHA-256 before overlaying the approved V1.2 paths. It verifies ZIP integrity, exact file inventory and the SHA-256 and length of every listed member. The editable PBIP/PBIR/TMDL project, standalone PBIX, native five-page PDF and Power BI captures are inherited from the validated V1.1 archive. V1.2 adds source, dependencies, setup scripts, release notes, provider results, genuine web captures and representative reports. [V1.1 Desktop acceptance record](../v1.1-final-validation.md)

The archive uses the pinned CC BY 4.0 historical analytical outputs. It excludes credentials, the cloud spending ledger, raw datasets, generated databases, build caches and the owner's portfolio drafts. The official release notes ship with the archive.

The verification uses the owner's existing Windows computer. Independent second-computer testing and a new native Power BI Desktop validation were outside this pass. Final corrections were verified offline.
