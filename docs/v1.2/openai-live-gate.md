# OpenAI acceptance gate

Status on 29 December 2026: the one approved smoke run passed 3/3 cases. See [live validation](openai-smoke-validation.md). This page records the approved configuration, and any further live calls require separate owner approval.

Use the pinned GPT-5.4 mini snapshot `gpt-5.4-mini-2026-03-17` for the first demonstration. Its published standard rates are USD 0.75 input, 0.075 cached input and 4.50 output per million tokens. GPT-5.4 nano lists USD 0.20 input and 1.25 output, and is a cheaper candidate for simpler extraction. GPT-5.4 lists USD 2.50 input and 15.00 output as an escalation option for harder tool routing. All three model pages list Responses, function calling and structured outputs. Suitability for this project remains an empirical question. [Mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini) · [Nano](https://developers.openai.com/api/docs/models/gpt-5.4-nano) · [Full GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4) · [Official pricing](https://developers.openai.com/api/docs/pricing)

The first smoke run covers a read-only Parejo shortlist, a defensive-weight proposal and unsupported contemporary market value. Allow one run, 12 Responses calls total, an estimated 24,000 input tokens/request, 600 maximum output tokens/request and a 30-second timeout. At the mini snapshot's uncached standard rates, the configured envelope is USD 0.2484. Propose a USD 0.30 application allowance for this run. This is an application estimate using a serialized-request approximation, not a provider billing cap or conversion of the owner's EUR 5 planning amount.

After approval, prepare the backend environment in PowerShell. If there is no existing local environment file, copy the template. Open it locally and enter your key there. Keep it private.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

```dotenv
FRI_ENABLE_OPENAI=true
FRI_OPENAI_MODEL=gpt-5.4-mini-2026-03-17
FRI_OPENAI_INPUT_USD_PER_MILLION=0.75
FRI_OPENAI_OUTPUT_USD_PER_MILLION=4.50
FRI_OPENAI_BUDGET_USD=0.30
FRI_OPENAI_MAX_REQUESTS=12
FRI_OPENAI_MAX_INPUT_TOKENS=24000
FRI_OPENAI_MAX_OUTPUT_TOKENS=600
FRI_OPENAI_TIMEOUT_SECONDS=30
```

Set OPENAI_API_KEY in that file. Run the single approved corpus with the explicit paid flag:

```powershell
.\.venv-v12\Scripts\python.exe scripts/evaluate_assistant.py --provider openai --model gpt-5.4-mini-2026-03-17 --corpus tests/v12_openai_acceptance.json --allow-paid --output output/openai-acceptance.json
```

The server stores aggregate request counts and reserved USD under the ignored data directory. Atomic SQLite reservations share the allowance across processes in one checkout and survive restarts. Failed/unknown requests retain their estimate. Actual token usage reconciles completed reservations. A separate checkout or removal of the ledger creates a separate allowance. The SDK makes no automatic retries. Keep cloud disabled when the agreed run is done and use project-level controls for any broader usage.

The adapter passes tool outputs with the original call IDs, supplies strict schemas and replays encrypted reasoning items when supplied under store=false. It rejects refusal, incomplete and duplicate-call outputs. [Function calling](https://developers.openai.com/api/docs/guides/function-calling) · [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
