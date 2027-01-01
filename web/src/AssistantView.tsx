import { useLayoutEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import type {
  Catalog,
  Comparison,
  Player,
  Reply,
  Results,
  Scenario,
  Sensitivity,
  State,
  Status,
} from "./types";

export const modes = {
  standard: "Standard Analytics",
  mock: "Scripted mock",
  ollama: "Local AI · Ollama",
  openai: "OpenAI API",
};
const branding = {
  standard: "Standard Analytics",
  mock: "Scripted demonstration",
  ollama: "Powered by Ollama",
  openai: "Powered by OpenAI",
};
export function alternativePriorityQuestion(
  catalog: Catalog,
  results: Results | null,
) {
  const active = Object.entries(results?.weights ?? {})
    .filter(([, weight]) => weight > 0)
    .map(([id]) => id);
  const preferred = ["Passing and distribution", "Defensive contribution"];
  const group = [
    ...new Set([...preferred, ...Object.keys(catalog.metric_groups)]),
  ].find(
    (name) =>
      active.some((id) => catalog.metric_groups[name]?.includes(id)) &&
      active.some((id) => !catalog.metric_groups[name]?.includes(id)),
  );
  return group
    ? `What happens if I double the importance of ${group}?`
    : "Preview the Balanced preset for the active reference.";
}

const score = (value: number | null) =>
  value == null ? "—" : value.toFixed(2);
const percent = (value: number | undefined) =>
  ((value ?? 0) * 100).toFixed(1) + "%";
const structuredTools = new Set([
  "find_similar_players",
  "set_recruitment_scenario",
  "simulate_recruitment_strategy",
  "compare_players",
  "explain_similarity",
  "explain_rank_difference",
  "compare_recruitment_scenarios",
  "screen_position",
  "generate_scouting_report",
]);

function CandidateList({ results }: { results: Results }) {
  return (
    <>
      <p className="caption">
        {results.reference.player_name} · {results.eligible_count} eligible ·{" "}
        {results.cohort_size} cohort spells
      </p>
      {results.candidates.length ? (
        <ol className="evidence-list">
          {results.candidates.map((player) => (
            <li key={player.spell_id}>
              <span>
                {player.rank}. <strong>{player.player_name}</strong>
                <small>{player.team_name} · {player.competition} {player.season}</small>
              </span>
              <b>
                {score(player.similarity)} <small>/ 100</small>
              </b>
            </li>
          ))}
        </ol>
      ) : (
        <p>No candidates match these criteria.</p>
      )}
    </>
  );
}

function WeightChanges({
  before,
  after,
  catalog,
}: {
  before: Record<string, number>;
  after: Record<string, number>;
  catalog: Catalog;
}) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Normalized weight</th>
            <th>Current</th>
            <th>Proposed</th>
          </tr>
        </thead>
        <tbody>
          {[...new Set([...Object.keys(before), ...Object.keys(after)])].map(
            (id) => (
              <tr
                key={id}
                className={before[id] !== after[id] ? "changed-cell" : ""}
              >
                <td>
                  {catalog.metrics.find((metric) => metric.feature === id)
                    ?.label ?? id}
                </td>
                <td>{id in before ? percent(before[id]) : "—"}</td>
                <td>{percent(after[id])}</td>
              </tr>
            ),
          )}
        </tbody>
      </table>
    </div>
  );
}

function MovementList({ diff }: { diff: Sensitivity }) {
  return (
    <>
      <p className="caption">
        Eligible {diff.before_eligible} → {diff.after_eligible} · {diff.entered}{" "}
        entered the displayed shortlist · {diff.left} left the displayed
        shortlist
      </p>
      {(!diff.same_cohort || !diff.same_reference) && (
        <p className="notice">
          The reference or cohort changed. Compare score movements
          descriptively.
        </p>
      )}
      <ol className="evidence-list">
        {diff.rows.slice(0, 5).map((player) => (
          <li key={player.spell_id}>
            <strong>{player.player_name}</strong>
            <span>
              Rank {player.before_rank ?? "—"} → {player.after_rank ?? "—"} ·{" "}
              {player.status}
            </span>
          </li>
        ))}
      </ol>
    </>
  );
}

function ScenarioProposal({
  state,
  catalog,
  busy,
  decide,
}: Pick<Props, "state" | "catalog" | "busy" | "decide">) {
  const proposal = state.proposal;
  if (!proposal) return null;
  const { comparison, results, scenario } = proposal;
  const before = state.current.scenario;
  const normalisation = (mode?: Scenario["normalisation"]) =>
    mode === undefined ? undefined : mode === "pooled" ? "Pooled cohorts" : "Within each competition-season";
  const clubs = (ids: number[]) =>
    ids
      .map((id) => catalog.clubs.find((club) => club.id === id)?.name ?? id)
      .join(", ") || "All candidate clubs";
  const fields = [
    [
      "Reference",
      state.results?.reference.player_name,
      results.reference.player_name,
    ],
    [
      "Comparison player",
      before?.peer_id ? state.comparison?.peer.player_name : null,
      proposal.peer?.player_name ?? null,
    ],
    [
      "Age",
      before && `${before.min_age}–${before.max_age}`,
      `${scenario.min_age}–${scenario.max_age}`,
    ],
    ["Candidate minutes", before?.min_minutes, scenario.min_minutes],
    ["Cohort minutes", before?.cohort_minimum, scenario.cohort_minimum],
    ["Minimum score", before?.min_score, scenario.min_score],
    [
      "Candidate clubs",
      before && clubs(before.club_ids),
      clubs(scenario.club_ids),
    ],
    [
      "Candidate competitions",
      state.results?.dataset.candidate_competitions.join(", "),
      results.dataset.candidate_competitions.join(", "),
    ],
    [
      "Percentile normalisation",
      normalisation(before?.normalisation),
      normalisation(scenario.normalisation),
    ],
    [
      "Reference club",
      before && (before.exclude_reference_club ? "Excluded" : "Allowed"),
      scenario.exclude_reference_club ? "Excluded" : "Allowed",
    ],
    ["Displayed candidates", before?.top_k, scenario.top_k],
    ["Strategy", state.results?.strategy, results.strategy],
  ];
  const fieldRows = (rows: typeof fields) => (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Parameter</th>
            <th>Current</th>
            <th>Proposed</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, old, next]) => (
            <tr key={label} className={old !== next ? "changed-cell" : ""}>
              <th scope="row">{label}</th>
              <td>{old ?? "—"}</td>
              <td>{next ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
  return (
    <section className="proposal" aria-label="Scenario proposal">
      <h3>Proposed scenario</h3>
      <p>
        {before
          ? "The active scenario stays in place until you apply the proposal."
          : "Your workspace stays empty until you apply the proposal."}
      </p>
      <div className="actions">
        <button
          className="primary"
          disabled={busy}
          onClick={() => decide(proposal.id, true)}
        >
          Apply proposal
        </button>
        <button
          className="outline"
          disabled={busy}
          onClick={() => decide(proposal.id, false)}
        >
          Reject proposal
        </button>
      </div>
      {fieldRows(
        fields.filter(
          ([label, old, next]) => label === "Reference" || old !== next,
        ),
      )}
      <WeightChanges
        before={comparison?.before_weights ?? {}}
        after={results.weights}
        catalog={catalog}
      />
      <details>
        <summary>All scenario parameters</summary>
        {fieldRows(fields)}
      </details>
      {comparison && <MovementList diff={comparison} />}
    </section>
  );
}

interface Props {
  state: State;
  catalog: Catalog;
  status: Status | null;
  busy: boolean;
  view: "assistant" | "recruitment" | "comparison" | "simulation";
  message: string;
  setMessage: (value: string) => void;
  send: (text: string, readOnly: boolean) => void;
  decide: (id: string, apply: boolean) => void;
  onSettings: () => void;
  onRecruitment: () => void;
  referenceSearch: React.ReactNode;
  onCompare: (comparison: Comparison) => void;
  onSimulation: (comparison: Sensitivity) => void;
  onNew: () => void;
  onExport: (objective: string, count: number) => void;
  onClose?: () => void;
  onDedicated?: () => void;
}

function EvidenceCard({
  item,
  linked,
  props,
}: {
  item: Reply["evidence"][number];
  linked: boolean;
  props: Props;
}) {
  if (!item.data) return null;
  let title: string;
  let content: ReactNode;
  switch (item.tool) {
    case "find_similar_players":
    case "set_recruitment_scenario":
    case "simulate_recruitment_strategy": {
      const current = item.tool === "find_similar_players";
      const results = current
        ? (item.data as Results)
        : (item.data as { results: Results }).results;
      title = current ? "Recruitment shortlist" : "Preview shortlist";
      content = (
        <>
          <CandidateList results={results} />
          {current && linked && (
            <button className="quiet" onClick={props.onRecruitment}>
              Open recruitment
            </button>
          )}
        </>
      );
      break;
    }
    case "compare_players":
    case "explain_similarity": {
      const comparison = item.data as Comparison;
      title = `${comparison.reference.player_name} vs ${comparison.peer.player_name}`;
      content = (
        <>
          <p>
            <strong>{score(comparison.similarity)} / 100</strong> similarity
          </p>
          {!!comparison.ineligibility.length && (
            <p className="caption">
              Outside recruitment criteria:{" "}
              {comparison.ineligibility.join(", ")}
            </p>
          )}
          <ol className="evidence-list">
            {comparison.metrics.slice(0, 4).map((metric) => (
              <li key={metric.feature}>
                <span>
                  {metric.label}
                  <small>
                    {metric.reference_percentile.toFixed(1)} vs{" "}
                    {metric.peer_percentile.toFixed(1)} percentile
                  </small>
                </span>
                <b>{score(metric.contribution)}</b>
              </li>
            ))}
          </ol>
          <button className="quiet" onClick={() => props.onCompare(comparison)}>
            Open player comparison
          </button>
        </>
      );
      break;
    }
    case "explain_rank_difference": {
      const rank = item.data as {
        first: Player;
        second: Player;
        first_score: number;
        second_score: number;
        differences: { feature: string; label: string; difference: number }[];
      };
      title = "Ranking explanation";
      content = (
        <>
          <p>
            {rank.first.player_name} <b>{score(rank.first_score)}</b> ·{" "}
            {rank.second.player_name} <b>{score(rank.second_score)}</b>
          </p>
          <ol className="evidence-list">
            {rank.differences.slice(0, 4).map((m) => (
              <li key={m.feature}>
                <span>{m.label}</span>
                <b>{score(m.difference)}</b>
              </li>
            ))}
          </ol>
          <p className="caption">
            Weighted distance difference, second player minus first.
          </p>
        </>
      );
      break;
    }
    case "compare_recruitment_scenarios":
      title = "Scenario comparison";
      content = (
        <>
          <MovementList diff={item.data as Sensitivity} />
          {linked && props.state.results && (
            <button
              className="quiet"
              onClick={() => props.onSimulation(item.data as Sensitivity)}
            >
              Open strategy simulation
            </button>
          )}
        </>
      );
      break;
    case "screen_position": {
      const screen = item.data as {
        eligible_count: number;
        players: (Player & { activity_index: number })[];
      };
      title = "Position screening";
      content = (
        <>
          <p className="caption">
            {screen.eligible_count} eligible · Weighted historical activity
          </p>
          <ol className="evidence-list">
            {screen.players.map((p) => (
              <li key={p.spell_id}>
                <span>
                  {p.player_name}
                  <small>{p.team_name} · {p.competition} {p.season}</small>
                </span>
                <b>{score(p.activity_index)}</b>
              </li>
            ))}
          </ol>
        </>
      );
      break;
    }
    case "generate_scouting_report": {
      const report = item.data as { objective: string; candidates: Player[] };
      title = "Scouting report";
      content = (
        <>
          <p>{report.objective}</p>
          <p className="caption">
            {report.candidates.map((p) => p.player_name).join(", ") ||
              "No eligible candidates"}
          </p>
          {linked && (
            <button
              className="outline"
              disabled={props.busy}
              onClick={() =>
                props.onExport(
                  report.objective,
                  Math.max(report.candidates.length, 1),
                )
              }
            >
              Download scouting PDF
            </button>
          )}
        </>
      );
      break;
    }
    case "resolve_player_identity":
    case "get_player_profile": {
      const player = (item.data as { player?: Player }).player;
      if (!player) return null;
      title = player.player_name;
      content = (
        <p>
          {player.team_name} · {player.competition} {player.season} · {player.position_group} ·{" "}
          {player.minutes.toLocaleString("en-US")} min
        </p>
      );
      break;
    }
    default:
      return null;
  }
  return (
    <section className="evidence-card">
      <h4>{title}</h4>
      {content}
    </section>
  );
}

export function AssistantView(props: Props) {
  const {
    state,
    catalog,
    status,
    busy,
    view,
    message,
    setMessage,
    send,
    onSettings,
    onRecruitment,
    onNew,
    onClose,
    onDedicated,
  } = props;
  const [readOnly, setReadOnly] = useState(false);
  const [awayFromLatest, setAwayFromLatest] = useState(false);
  const thread = useRef<HTMLDivElement>(null);
  const composer = useRef<HTMLTextAreaElement>(null);
  const followLatest = useRef(true);
  const readingPosition = useRef<{ id: string; top: number } | null>(null);
  const observedTail = useRef<{ message?: string; proposal?: string }>({});

  function updateScrollPosition() {
    const area = thread.current;
    if (!area) return;
    followLatest.current =
      area.scrollHeight - area.clientHeight - area.scrollTop <= 24;
    setAwayFromLatest(!followLatest.current);
    if (!followLatest.current) {
      const visible = Array.from(
        area.querySelectorAll<HTMLElement>("[data-chat-id]"),
      ).find((item) => item.offsetTop + item.offsetHeight > area.scrollTop);
      readingPosition.current = visible?.dataset.chatId
        ? {
            id: visible.dataset.chatId,
            top: visible.offsetTop - area.scrollTop,
          }
        : null;
    }
  }

  useLayoutEffect(() => {
    const area = thread.current;
    if (!area) return;
    const tail = {
      message: state.messages[state.messages.length - 1]?.id,
      proposal: state.proposal?.id,
    };
    const newMessage = tail.message !== observedTail.current.message;
    const newProposal =
      tail.proposal && tail.proposal !== observedTail.current.proposal;
    observedTail.current = tail;
    if (!state.messages.length && !state.proposal) {
      area.scrollTop = 0;
      followLatest.current = true;
      readingPosition.current = null;
      setAwayFromLatest(false);
      return;
    }
    if (!followLatest.current) {
      const position = readingPosition.current;
      const retained =
        position &&
        Array.from(area.querySelectorAll<HTMLElement>("[data-chat-id]")).find(
          (item) => item.dataset.chatId === position.id,
        );
      if (retained) area.scrollTop = retained.offsetTop - position.top;
      return;
    }
    const proposal = newProposal
      ? area.querySelector<HTMLElement>(".proposal")
      : null;
    const latest = newMessage
      ? area.querySelector<HTMLElement>(".chat-message:last-of-type")
      : null;
    const tallReply = latest && latest.offsetHeight >= area.clientHeight;
    area.scrollTop =
      proposal?.offsetTop ?? (tallReply ? latest.offsetTop : area.scrollHeight);
    updateScrollPosition();
  }, [state.messages, state.proposal, busy]);
  const enabled =
    state.settings.provider !== "standard" && status?.ready !== false;
  const contextualSuggestions = {
    recruitment: [
      "Why is the highest-ranked candidate similar to my reference player?",
      "Compare the two highest-ranked candidates.",
    ],
    comparison: [
      "Explain the main differences between these players.",
      "Compare their interception and ground-duel numbers.",
    ],
    simulation: [
      alternativePriorityQuestion(catalog, state.results),
      "Compare the new shortlist with the original results.",
    ],
  };
  const suggestions =
    view !== "assistant"
      ? contextualSuggestions[view]
      : state.results
        ? [
            "Show players similar to my reference.",
            "Double defensive contribution.",
            "Generate a scouting report for the current scenario.",
          ]
        : [
            "Find players similar to Dani Parejo.",
            "Find midfielders under 23 with strong ball progression.",
            "Compare Fabián and Pablo Fornals.",
          ];
  const submit = (value: string) => {
    if (!enabled || busy || !value.trim()) return;
    send(value.trim(), readOnly);
    setMessage("");
  };
  const starters = (
    <div className="starter-questions" aria-label="Suggested questions">
      {suggestions.map((prompt) => (
        <button
          key={prompt}
          className="outline"
          disabled={busy}
          onClick={() => {
            setMessage(prompt);
            composer.current?.focus();
          }}
        >
          {prompt}
        </button>
      ))}
    </div>
  );
  return (
    <section
      className="conversation card"
      aria-label="Recruitment conversation"
    >
      <div className="conversation-header">
        <div>
          {onClose ? (
            <h2 className="assistant-title">Recruitment Assistant</h2>
          ) : (
            <h1 className="assistant-title">Recruitment Assistant</h1>
          )}
          <p className="caption">
            <strong>{branding[state.settings.provider]}</strong>
            {" · "}
            {state.settings.provider === "standard"
              ? "Assistant unavailable"
              : status
                ? status.ready
                  ? "Available"
                  : "Unavailable"
                : "Availability not checked"}
          </p>
        </div>
        <div className="actions">
          <button className="outline" onClick={onSettings}>
            Provider settings
          </button>
          <button
            className="outline"
            disabled={busy || (!state.messages.length && !state.proposal)}
            onClick={() => {
              onNew();
              setMessage("");
              composer.current?.focus();
            }}
          >
            New conversation
          </button>
          {onDedicated && (
            <button className="outline" onClick={onDedicated}>
              Open full assistant
            </button>
          )}
          {onClose && (
            <button className="quiet" onClick={onClose}>
              Close assistant
            </button>
          )}
        </div>
      </div>
      <div className="conversation-context">
        <p>
          {state.results
            ? `Active reference: ${state.results.reference.player_name}`
            : "No active reference"}
          {state.results && (
            <span className="context-strategy">
              {" · "}
              {state.results.strategy}
            </span>
          )}
          {view === "comparison" && state.comparison && (
            <span className="context-strategy">
              {" · Comparison: "}
              {state.comparison.peer.player_name}
            </span>
          )}
        </p>
        <div className="actions">
          {awayFromLatest && (
            <button
              className="quiet"
              onClick={() => {
                const area = thread.current;
                if (!area) return;
                area.scrollTop = area.scrollHeight;
                area.focus({ preventScroll: true });
                updateScrollPosition();
              }}
            >
              Jump to latest
            </button>
          )}
          {props.referenceSearch}
          {state.results && <button className="quiet" onClick={onRecruitment}>Open recruitment</button>}
        </div>
      </div>
      <div
        className="conversation-thread"
        ref={thread}
        tabIndex={0}
        onScroll={updateScrollPosition}
        role="log"
        aria-label="Conversation history"
        aria-live="polite"
      >
        {!state.messages.length && (
          <div className="conversation-empty">
            <h2>What would you like to scout?</h2>
            <p>
              Find similar players, compare historical profiles or preview a
              change to your recruitment priorities.
            </p>
            {enabled ? (
              starters
            ) : (
              <button className="primary" onClick={onSettings}>
                Choose an assistant provider
              </button>
            )}
          </div>
        )}
        {view !== "assistant" && state.messages.length > 0 && enabled && (
          <details className="context-starters">
            <summary>Suggested questions for this view</summary>
            {starters}
          </details>
        )}
        {state.messages.map((entry) => (
          <article
            key={entry.id}
            data-chat-id={entry.id}
            className={`chat-message ${entry.role}`}
          >
            <strong>
              {entry.role === "user"
                ? "You"
                : entry.provider
                  ? "Recruitment Assistant"
                  : "Workspace"}
            </strong>
            {entry.provider && (
              <small>
                {branding[entry.provider]} · Historical figures calculated by
                the analysis engine
              </small>
            )}
            {entry.kind === "answer" &&
            entry.evidence?.some(
              (item) => item.data && structuredTools.has(item.tool),
            ) ? (
              <details>
                <summary>Read full answer</summary>
                <p>{entry.content}</p>
              </details>
            ) : (
              <p>{entry.content}</p>
            )}
            {entry.evidence?.map((item) => (
              <EvidenceCard
                key={item.id}
                item={item}
                linked={entry.snapshot_id === state.current.id}
                props={props}
              />
            ))}
            {!!entry.trace?.length && (
              <details>
                <summary>Technical details and tool trace</summary>
                <pre>{JSON.stringify(entry.trace, null, 2)}</pre>
              </details>
            )}
          </article>
        ))}
        <ScenarioProposal {...props} />
        {busy && (
          <p role="status" className="caption">
            Processing request…
          </p>
        )}
      </div>
      <div className="conversation-compose">
        <form
          onSubmit={(event: FormEvent) => {
            event.preventDefault();
            submit(message);
          }}
        >
          <label htmlFor="scouting-prompt">Assistant message</label>
          <textarea
            id="scouting-prompt"
            ref={composer}
            value={message}
            rows={2}
            maxLength={1500}
            disabled={!enabled}
            placeholder="Ask a scouting question"
            onChange={(event) => setMessage(event.target.value)}
            onKeyDown={(event) => {
              if (
                event.key === "Enter" &&
                !event.shiftKey &&
                !event.nativeEvent.isComposing
              ) {
                event.preventDefault();
                submit(message);
              }
            }}
          />
          <div className="conversation-actions">
            <label className="check">
              <input
                type="checkbox"
                checked={readOnly}
                onChange={(event) => setReadOnly(event.target.checked)}
              />{" "}
              Read-only analysis
            </label>
            <span className="caption">
              Enter to send · Shift+Enter for a new line
            </span>
            <button
              type="submit"
              className="primary"
              disabled={busy || !enabled || !message.trim()}
            >
              Send request
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
