# V1.2 installation and user guide

The V1.2.1 review build adds a Home page and a dedicated AI Assistant. The archived V1.2.0 screenshots and live provider evaluations show the earlier interface. [V1.2.1 redesign and screenshots](../v1.2.1/ux-redesign.md)

The local technical review application uses the existing historical La Liga 2017/18 data snapshot. Standard Analytics, scripted mock integration, real locally hosted models and a configurable OpenAI SDK adapter share the same analytical engine. The reviewed public V1.1 Power BI release remains available independently.

## Windows setup

Requirements are Python 3.12, Node.js 22 (at least 22.12), npm and a modern browser. Edge is used for the browser acceptance tests. Power BI Desktop is needed only for the existing native report. Initial Python/npm installation requires internet access or a prepared package cache. The review ZIP includes processed baseline and dynamic exports and a built frontend. No raw event archive, virtual environment, database file or model weights are required for the web application.

1. Extract the review ZIP to a writable folder.
2. Open PowerShell in that folder.
3. Run the following command. The first run creates an isolated `.venv-v12`, installs pinned Python and npm packages, compiles the React application, verifies the baseline and dynamic manifests and starts both interfaces on the same local origin.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v12.ps1 -Test
```

Open `http://127.0.0.1:8000`. Keep the terminal running. Press Ctrl+C to stop the service. After initial setup use:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v12.ps1 -Offline
# Verify and test without keeping the server running
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v12.ps1 -Offline -SetupOnly -Test
```

The offline flag skips installation, rebuilding and network access. The service validates the baseline on every startup. If dynamic data is absent, setup reconstructs it from the included baseline. If the baseline itself is absent or fails hash validation, recover the approved baseline by following the V1.1 reproduction instructions in the [main README](../../README.md). The warehouse can be rebuilt with `run.ps1` from the pinned Wyscout sources or an existing verified offline cache. V1.2 reads only the verified processed season-spell and quality files.

## Recruiter workflow

1. From **Home**, choose a reference with **Search players**, choose **Open AI Assistant**, or deliberately select **Load Dani Parejo demonstration**. A new workspace starts without a ranking. The Parejo demonstration uses age 16–23 inclusive, cohort and candidate minimum 900 minutes, original V1.0 weights, reference club excluded, and top ten. Its reference cohort contains 123 spells and 27 eligible candidates.
2. Search by name, club or position. Select a specific player/club spell after inspecting its exposure. Goalkeepers are visible in search but cannot be used for outfield scoring. A reference must meet the chosen position-cohort minimum and completeness rules.
3. Set cohort exposure, candidate age/minutes/score, reference-club policy and optional candidate clubs. Click **Apply criteria**. Candidate eligibility never changes the percentile population.
4. Choose a priority preset or adjust the sliders and exact weight fields. The displayed percentages are normalized. Set a metric to zero to exclude it. Choose **Preview priorities** to inspect the shortlist changes and **Apply weights** to confirm. **Reset to default** resets the draft.
5. In **Player comparison**, search independently for a peer from the reference position. An otherwise ineligible candidate can still be compared if complete in the active cohort. **Similarity breakdown** separates raw values, percentiles, importance and the share of total squared distance. **Advanced methodology** gives the exact calculation. The default peer is the highest-ranked eligible candidate.
6. In **Strategy simulation**, compare a recent scenario to the current one. Examine before/after weights, eligible counts, rank changes, score differences and entering/leaving candidates. For the same reference and cohort, the largest metric-level squared-distance change identifies which weighting differences affected the score. A positive rank change means movement toward rank one.
7. Undo a scenario change or restore a recent snapshot. Reset clears the active analysis and conversation while preserving available restore points. Reloading the same tab reconnects to its session while the backend still holds it. The original analytical scenario is pinned independently of up to eight recent snapshots, undo history and twelve conversation messages. Analytical and conversational state expires or clears on service restart. Opted-in provider preferences persist separately.
8. In **Scouting reports**, enter your historical objective, choose one to five candidates and download PDF or CSV. Reports include active filters/weights, raw values, percentiles, contributions, sensitivity and attribution. Report-specific assistant commentary is included only when the exact snapshot, reference, ordered candidate set and objective match the requested export. Provider changes and scenario changes invalidate that association. Scripted commentary is labelled by provider. A PDF summarizes up to 20 sensitivity rows and the full scenario comparison is available in the workspace.

## Operating modes

**Standard Analytics** is the default. All analytical operations, scenario comparisons and reports work manually and without network access after setup.

**Scripted mock** lets a reviewer reproduce the supplied conversation examples and inspect validated tool calls without a language model. Select the mode in Settings and try the suggested requests. The mock fixture uses known prompt patterns, has no general conversational capability and reports zero model tokens.

**Ollama** is optional. This review used an RTX 4050 Laptop GPU with about 6 GiB VRAM and 15.3 GiB system memory. A 2.5 GB quantized 4B model plus its runtime/context memory fits that hardware in the tested configuration. Install [Ollama for Windows](https://ollama.com/download/windows), then install the exact model recommended in the [evaluation record](final-review.md). The model is a separate download.

```powershell
ollama pull qwen3:4b-instruct
ollama list
```

Ollama normally starts its local service at `http://127.0.0.1:11434`. If needed, run `ollama serve` in another terminal. In Settings, choose Local AI, enter the installed model identifier and save/check. The health check requires an installed local model advertising tools. **Run local capability test** makes an actual harmless tool-call/structured-output request. It consumes local GPU time and tokens but no paid API requests. Then try the suggested recruitment conversation. Small local models may issue incomplete or invalid responses. A rejected request leaves your analytical scenario intact; use manual criteria or a validated model.

**OpenAI** is opt-in. Copy `.env.example` to `.env` for local paid use and supply your own API key, approved model, current prices in USD per million tokens, cumulative application spending allowance and request limits. Set `FRI_ENABLE_OPENAI=true`, restart the service, select OpenAI API in Settings and enter the same model identifier. Save and check readiness. Settings checks the local configuration. Submitting a request in the assistant makes the first paid call. Keep the key in the backend environment and `.env` out of Git and review archives. The application stores aggregate usage across restarts in `data/openai-budget.sqlite3`. Use OpenAI account controls to manage the separate provider bill. [Model tested, failure cases and costs](extended-provider-evaluation.md)

## Assistant conversation example

Open **AI Assistant** from Home or the main navigation. Press **Enter** to send and **Shift+Enter** for a new line. **New conversation** clears the chat and pending proposal while keeping the active analysis. Use evidence cards to open the corresponding comparison or strategy view. You can compare two named players or screen a position without first selecting a reference. Requests that require one will ask for the player.

From Recruitment, use **Explain this ranking**. From Player Comparison, use **Explain this comparison**. From Strategy Simulation, use **Explore alternative priorities**. The contextual panel prepares a question and uses the active scenario when you send it. **Open full assistant** shows the same conversation and draft in the dedicated workspace. Exact provider model names and spending details are available in Settings. [Scouting workflow](../v1.2.1/scouting-experience.md)

Every assistant-originated scenario change is calculated as a separate proposal. Inspect the normalized before/after weights, criteria and ranking movement, then select **Apply proposal** or **Reject proposal**. No tool call or chat message can confirm a proposal. Select **Read-only analysis** to remove all mutation tools for a request. Explicit negative wording also narrows tool permissions, but natural-language recognition is incomplete. Expand the panel when reviewing long tables and traces. A successful new assistant request normally replaces or clears the pending proposal. A comparison targeting that proposal preserves its confirmation ID. Manual changes, undo, reset and provider changes invalidate it. Applied scenarios enter the bounded history; a rejected preview is not saved.

- “Find midfielders under 23 with a similar profile to Dani Parejo.” An explicit under-23 request means maximum age 22.
- “What if defensive contribution was more important than chance creation?” Specify the degree of adjustment if the assistant asks for clarification.
- “Double defensive contribution.” The documented group is interception tags and ground-duel win percentage. Existing positive weights are multiplied by two and all active weights renormalized.
- “Increase the minimum playing time to 1,500 minutes.” Inspect the preview and apply it to change candidate exposure while retaining the percentile cohort.
- “Compare the new shortlist with the original results.” The original snapshot remains pinned throughout the session.
- “Generate a scouting report for the three strongest candidates.” After the evidence is prepared, use Scouting reports to export.

Inspect the assistant trace and evidence. Every numerical sentence is rendered from validated tool results. The model chooses tools and structured evidence references, and the engine calculates the figures. Interpret all results in the historical season's context.

The strategy preview reports eligible totals separately from shortlist movements. Entered and left count changes within the displayed top candidates. When a provider response fails validation, the active scenario stays in place. Retry a single question with a specific player, metric or criterion, or use Standard Analytics to run the operation manually.

## Development and validation

The production-like loopback process serves `web/dist`. For frontend development run the backend first, then in another terminal change to `web` and run `npm.cmd run dev`. Vite proxies API requests to the local backend. To rebuild use `npm.cmd run build`.

```powershell
$env:PYTHONPATH = 'src'
.\.venv-v12\Scripts\python.exe -m pytest -q
.\.venv-v12\Scripts\python.exe scripts/evaluate_assistant.py --provider mock
.\.venv-v12\Scripts\python.exe scripts/benchmark_v12.py --http --output output/v12-performance.json
Set-Location web
npm.cmd run test:e2e
```

The Playwright tests launch an installed Microsoft Edge through the configured loopback server and create genuine screenshots. The mock evaluation corpus is in `tests/v12_recruitment_evaluation.json`. To evaluate an installed local model, pass `--provider ollama --model <tag> --output <file>`; this never invokes OpenAI.

The optional real-model browser acceptance is enabled with `$env:FRI_TEST_OLLAMA='true'` before `npm.cmd run test:e2e`. It performs the actual local capability probe and a weighting request. Standard browser tests run without Ollama. Some native browser number controls display decimal separators according to Windows/Edge regional settings; application labels and calculated display text are English.

The [OpenAI interview walkthrough](openai-interview-demo.md) uses five captures from a completed live Edge session. For an equivalent no-cost walkthrough choose Ollama or use the manual tools in Standard Analytics. The automated paid browser test requires a separately configured loopback server and explicit opt-in.

## Power BI

The archive retains both V1.0 and V1.1 native reports, PBIP/PBIR/TMDL source, PDFs, visuals and validated data. Run `run_dynamic.ps1 -ConfigureOnly` to set the extracted folder's Power Query data parameter, open `dashboards/powerbi/DynamicRecruitment/Recruitment.pbip` and refresh in Power BI Desktop. Open the standalone imported `dashboards/exports/v1.1/Recruitment.pbix` directly for immediate use. The original [V1.1 user guide](../v1.1-dynamic-recruitment.md) covers report controls and refresh. The web application reuses the same validated baseline but calculates custom weights on demand, while the published Power BI report selects one of its 54 precomputed scenarios.
