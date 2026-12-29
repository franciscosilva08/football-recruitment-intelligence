# V1.2 reliability checkpoint

The [extended provider evaluation](extended-provider-evaluation.md) and [release candidate validation](release-candidate-validation.md) are the current evidence. This checkpoint preserves the earlier reliability work.

Branch: feature/v1.2-ai-recruitment-assistant. Start: clean corrected baseline 3c68315. The previous frozen corpus and semantic review are retained, including 12/32 semantic successes and 32/32 scenario protection.

Implemented: durable cloud reservations, explicit refusal handling and call-ID replay protection, pending proposal comparison, ambiguous identity termination, explicit candidate exposure extraction and safer tool instructions. Scenario confirmation stays outside provider control.

Commands from the repository root:

```powershell
.\.venv-v12\Scripts\python.exe -m pytest -q
npm.cmd --prefix web run build
$env:FRI_TEST_OLLAMA='true'
npm.cmd --prefix web run test:e2e
.\.venv-v12\Scripts\python.exe scripts/evaluate_assistant.py --provider ollama --corpus tests/v12_reliability_untouched.json --output docs/v1.2/reliability-untouched-results.json
```

The first new corpus was frozen before its first model run. Its SHA-256 is 65fde32dc3396080889488262273f1397e9ab2ccbeaefbc3e6989a77df04af0a. Results are 7/11, retained with failures. A second untouched corpus scored 9/10 after explicit binding and clarification guards. Scenario integrity was 21/21 across both. The [release readiness report](reliability-release-readiness.md) links both runs. Live OpenAI comparison requires the owner's approval of the [paid smoke plan](openai-live-gate.md). Independent review and publication approval remain separate.
