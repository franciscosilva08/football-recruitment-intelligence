import React, { useEffect, useId, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { api, ClubScopeError } from "./api";
import {
  AssistantView,
  alternativePriorityQuestion,
  modes,
} from "./AssistantView";
import { ComparisonMetrics, WeightEditor } from "./RecruitmentMetrics";
import type { Change } from "./RecruitmentMetrics";
import type {
  ActiveState,
  Catalog,
  Comparison,
  Coverage,
  Group,
  Player,
  Reply,
  Scenario,
  Sensitivity,
  Settings,
  State,
  Status,
} from "./types";
import "./style.css";

type Page =
  | "Home"
  | "AI Assistant"
  | "Recruitment"
  | "Player comparison"
  | "Strategy simulation"
  | "Scouting reports"
  | "Settings";
const pages: Page[] = [
  "Home",
  "AI Assistant",
  "Recruitment",
  "Player comparison",
  "Strategy simulation",
  "Scouting reports",
  "Settings",
];
const positions = {
  MID: "Midfielder",
  DEF: "Defender",
  FWD: "Forward",
  GKP: "Goalkeeper",
};
const number = (v: number | null, digits = 1) =>
  v == null ? "—" : v.toFixed(digits);
const signed = (v: number | null, digits = 1) =>
  v == null ? "—" : (v > 0 ? "+" : "") + v.toFixed(digits);
type AnalysisView = "recruitment" | "comparison" | "simulation";

function PlayerSearch({
  label,
  selected,
  position,
  onSelect,
  disabled = false,
  coverage,
}: {
  label: string;
  selected?: Player;
  position?: Group;
  onSelect: (p: Player) => void;
  disabled?: boolean;
  coverage: Coverage[];
}) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Group | "">(position ?? "");
  const [scope, setScope] = useState("");
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState(false);
  const [result, setResult] = useState<{
    players: Player[];
    total: number;
    fallback: boolean;
  }>({ players: [], total: 0, fallback: false });
  const [error, setError] = useState("");
  const searchId = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    let active = true;
    const timer = setTimeout(() => {
      api
        .request<typeof result>(
          "/players?query=" +
            encodeURIComponent(query) +
            (filter ? "&position=" + filter : "") +
            (scope ? "&scope=" + encodeURIComponent(scope) : "") +
            "&offset=" +
            offset,
        )
        .then((data) => {
          if (active) {
            setResult(data);
            setError("");
          }
        })
        .catch((e) => {
          if (active) setError(e.message);
        });
    }, 180);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query, filter, open, offset, scope]);
  return (
    <div className="player-search">
      <label>{label}</label>
      {selected && (
        <div className="selected-player">
          <span className="avatar">{selected.player_name.slice(0, 1)}</span>
          <div>
            <strong>{selected.player_name}</strong>
            <small>
              {selected.team_name} · {selected.competition} {selected.season} · {positions[selected.position_group]}
            </small>
          </div>
        </div>
      )}
      <button
        ref={trigger}
        className="outline full"
        disabled={disabled}
        aria-expanded={open}
        aria-controls={open ? searchId : undefined}
        onClick={() => setOpen(!open)}
      >
        <span className="scout-icon search-icon" aria-hidden="true" />
        {open ? "Close search" : "Search players"}
      </button>
      {open && (
        <div
          className="search-popup"
          id={searchId}
          onKeyDown={(event) => {
            if (event.key === "Escape") {
              setOpen(false);
              trigger.current?.focus();
            }
          }}
        >
          <input
            aria-label={label + " search"}
            autoFocus
            placeholder="Name or club"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setOffset(0);
            }}
          />
          <select
            aria-label="Search position"
            value={filter}
            onChange={(e) => {
              setFilter(e.target.value as Group | "");
              setOffset(0);
            }}
            disabled={!!position}
          >
            <option value="">All positions</option>
            <option value="MID">Midfielders</option>
            <option value="DEF">Defenders</option>
            <option value="FWD">Forwards</option>
          </select>
          {coverage.length > 1 && (
            <select
              aria-label="Search competition and season"
              value={scope}
              onChange={(e) => {
                setScope(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All available competition-seasons</option>
              {coverage.map((entry) => (
                <option key={entry.scope} value={entry.scope}>
                  {entry.competition} {entry.season}
                </option>
              ))}
            </select>
          )}
          <small role="status">
            {result.total} matches
            {result.fallback ? " · surname fallback, verify identity" : ""}
          </small>
          {error && <p className="error">{error}</p>}
          <div className="search-list">
            {result.players.map((p) => (
              <button
                key={p.spell_id}
                disabled={disabled || p.position_group === "GKP"}
                onClick={() => {
                  onSelect(p);
                  setOpen(false);
                  setQuery("");
                  setOffset(0);
                }}
              >
                <strong>{p.player_name}</strong>
                <small>
                  {p.team_name} · {p.competition} {p.season} · {positions[p.position_group]} · {p.minutes} min
                </small>
              </button>
            ))}
          </div>
          {result.total > 20 && (
            <div className="actions">
              <button
                className="quiet"
                disabled={offset === 0}
                onClick={() => setOffset((v) => Math.max(0, v - 20))}
              >
                Previous
              </button>
              <small>
                {offset + 1}–{Math.min(offset + 20, result.total)} of{" "}
                {result.total}
              </small>
              <button
                className="quiet"
                disabled={offset + 20 >= result.total}
                onClick={() => setOffset((v) => v + 20)}
              >
                Next
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function Criteria({
  state,
  catalog,
  change,
  busy,
}: {
  state: ActiveState;
  catalog: Catalog;
  change: Change;
  busy: boolean;
}) {
  const s = state.current.scenario;
  const [draft, setDraft] = useState(s);
  useEffect(() => setDraft(s), [s]);
  const update = <K extends keyof Scenario>(key: K, value: Scenario[K]) =>
    setDraft((d) => ({ ...d, [key]: value }));
  const referenceScope = state.results.reference.scope;
  const activeScopes = draft.candidate_scopes.length ? draft.candidate_scopes : [referenceScope];
  const eligibleClubs = new Set(
    catalog.coverage.filter((c) => activeScopes.includes(c.scope)).flatMap((c) => c.clubs.map((club) => club.id)),
  );
  const selectScopes = (scopes: string[]) => update("candidate_scopes", scopes);
  return (
    <aside className="filters card">
      <div className="section-title">
        <h2>Recruitment criteria</h2>
        <span className="status-dot" />
      </div>
      <PlayerSearch
        label="Reference player"
        coverage={catalog.coverage}
        selected={state.results.reference}
        onSelect={(p) => void change({ reference_id: p.spell_id })}
        disabled={busy}
      />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void change({
            candidate_scopes: draft.candidate_scopes,
            normalisation: draft.normalisation,
            cohort_minimum: draft.cohort_minimum,
            min_age: draft.min_age,
            max_age: draft.max_age,
            min_minutes: draft.min_minutes,
            min_score: draft.min_score,
            top_k: draft.top_k,
            exclude_reference_club: draft.exclude_reference_club,
            club_ids: draft.club_ids,
          });
        }}
      >
        {catalog.coverage.length > 1 && (
          <fieldset className="scope-options">
            <legend>Candidate competitions and seasons</legend>
            <small>{draft.candidate_scopes.length ? "Custom selection" : "Reference competition and season only"}</small>
            {catalog.coverage.map((entry) => (
              <label className="check" key={entry.scope}>
                <input
                  type="checkbox"
                  checked={draft.candidate_scopes.includes(entry.scope)}
                  onChange={(e) => selectScopes(
                    e.target.checked
                      ? [...draft.candidate_scopes, entry.scope]
                      : draft.candidate_scopes.filter((key) => key !== entry.scope),
                  )}
                />{" "}
                {entry.competition} {entry.season}
              </label>
            ))}
            <div className="actions">
              <button type="button" className="quiet" onClick={() => selectScopes(catalog.coverage.map((entry) => entry.scope))}>
                Select all competitions
              </button>
              <button type="button" className="quiet" onClick={() => selectScopes([])}>
                Use reference competition
              </button>
            </div>
            <label htmlFor="normalisation">Percentile normalisation</label>
            <select id="normalisation" value={draft.normalisation} onChange={(e) => update("normalisation", e.target.value as Scenario["normalisation"])}>
              <option value="within_competition">Within each competition-season</option>
              <option value="pooled">Pooled across selected cohorts</option>
            </select>
          </fieldset>
        )}
        <label htmlFor="cohort">Percentile cohort</label>
        <select
          id="cohort"
          value={draft.cohort_minimum}
          onChange={(e) => update("cohort_minimum", +e.target.value)}
        >
          {catalog.cohort_thresholds.map((n) => (
            <option key={n} value={n}>
              {n.toLocaleString("en-US")} minutes or more
            </option>
          ))}
        </select>
        <label>Candidate age (inclusive)</label>
        <div className="two">
          <input
            aria-label="Minimum age"
            type="number"
            min="14"
            max="60"
            value={draft.min_age}
            required
            onChange={(e) => update("min_age", e.target.valueAsNumber)}
          />
          <input
            aria-label="Maximum age"
            type="number"
            min="14"
            max="60"
            value={draft.max_age}
            required
            onChange={(e) => update("max_age", e.target.valueAsNumber)}
          />
        </div>
        <label htmlFor="minutes">Candidate minimum minutes</label>
        <input
          id="minutes"
          type="number"
          min="0"
          max="4000"
          value={draft.min_minutes}
          required
          onChange={(e) => update("min_minutes", e.target.valueAsNumber)}
        />
        <label htmlFor="score">Minimum similarity</label>
        <input
          id="score"
          type="number"
          min="0"
          max="100"
          step="any"
          value={draft.min_score}
          required
          onChange={(e) => update("min_score", e.target.valueAsNumber)}
        />
        <label htmlFor="top">Shortlist size</label>
        <input
          id="top"
          type="number"
          min="1"
          max="50"
          value={draft.top_k}
          required
          onChange={(e) => update("top_k", e.target.valueAsNumber)}
        />
        <label className="check">
          <input
            type="checkbox"
            checked={draft.exclude_reference_club}
            onChange={(e) => update("exclude_reference_club", e.target.checked)}
          />{" "}
          Exclude reference club
        </label>
        <label htmlFor="clubs">Candidate clubs</label>
        <select
          id="clubs"
          multiple
          size={4}
          value={draft.club_ids.map(String)}
          onChange={(e) =>
            update(
              "club_ids",
              Array.from(e.target.selectedOptions, (o) => +o.value),
            )
          }
        >
          {catalog.clubs.filter((c) => eligibleClubs.has(c.id) || draft.club_ids.includes(c.id)).map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}{eligibleClubs.has(c.id) ? "" : " (outside selected competitions)"}
            </option>
          ))}
        </select>
        <small>
          {draft.club_ids.length
            ? draft.club_ids.length + " selected"
            : "All clubs"}{" "}
          · Ctrl+click to select multiple
        </small>
        <button
          type="button"
          className="quiet"
          onClick={() => update("club_ids", [])}
        >
          Clear club restriction
        </button>
        <button type="submit" className="primary full" disabled={busy}>
          Apply criteria
        </button>
      </form>
    </aside>
  );
}

function Ranking({
  state,
  onCompare,
}: {
  state: ActiveState;
  onCompare: (p: Player) => void;
}) {
  return (
    <section className="card ranking">
      <div className="section-title">
        <h2>Candidate rankings</h2>
        <span className="subtle">
          {state.results.candidates.length} displayed ·{" "}
          {state.results.eligible_count} eligible
        </span>
      </div>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Player / club</th>
              <th>Age</th>
              <th>Min</th>
              <th>Similarity /100</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {state.results.candidates.map((p) => (
              <tr key={p.spell_id}>
                <td>
                  <span className="rank-number">
                    {String(p.rank).padStart(2, "0")}
                  </span>
                </td>
                <td>
                  <strong title={p.spell_id}>{p.player_name}</strong>
                  <small>{p.team_name} · {p.competition} {p.season}</small>
                </td>
                <td>{p.age ?? "—"}</td>
                <td>{p.minutes.toLocaleString("en-US")}</td>
                <td>
                  <div className="score">
                    <div className="track">
                      <i style={{ width: p.similarity + "%" }} />
                    </div>
                    <b>{number(p.similarity, 2)}</b>
                  </div>
                </td>
                <td>
                  <button className="quiet" onClick={() => onCompare(p)}>
                    Compare ↗
                  </button>
                </td>
              </tr>
            ))}
            {!state.results.candidates.length && (
              <tr>
                <td colSpan={6} className="empty">
                  No eligible candidates. Adjust age, minutes, clubs or
                  similarity threshold.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="table-foot">
        Rank within the eligible shortlist · Stable spell-level tie handling
      </div>
    </section>
  );
}

function ShortlistCoverage({ state, change, busy }: {
  state: ActiveState;
  change: Change;
  busy: boolean;
}) {
  const rows = state.results.candidate_coverage;
  if (rows.length < 2) return null;
  return (
    <section className="card shortlist-coverage" aria-label="Eligibility by competition">
      <h2>Eligibility by competition</h2>
      <p className="subtle">Each bar shows the share of the competition cohort that meets the active criteria. Select a competition to inspect its shortlist.</p>
      <ul>
        {rows.map((entry) => {
          const share = entry.cohort_size ? 100 * entry.eligible_count / entry.cohort_size : null;
          return (
          <li key={entry.scope}>
            <button type="button" className="quiet" disabled={busy}
              onClick={() => void change({ candidate_scopes: [entry.scope] })}>
              {entry.competition} {entry.season}
            </button>
            <span className="track" aria-hidden="true">
              <i style={{ width: (share ?? 0) + "%" }} />
            </span>
            <span className="coverage-count">
              {entry.eligible_count} of {entry.cohort_size} · {share === null ? "No cohort" : share.toFixed(1) + "%"}
            </span>
          </li>
          );
        })}
      </ul>
    </section>
  );
}

function ComparisonView({
  state,
  catalog,
  change,
  busy,
}: {
  state: ActiveState;
  catalog: Catalog;
  change: Change;
  busy: boolean;
}) {
  const c = state.comparison;
  const group = state.results.reference.position_group as Group;
  const scenario = state.current.scenario;
  return (
    <section className="card compare-card">
      <div className="section-title">
        <h2>Player comparison</h2>
        <span className="pill">{positions[group]} cohort</span>
      </div>
      <div className="player-pair">
        <PlayerSearch
          label="Reference"
          coverage={catalog.coverage}
          selected={state.results.reference}
          onSelect={(p) => void change({ reference_id: p.spell_id })}
          disabled={busy}
        />
        <PlayerSearch
          key={group}
          label="Comparison player"
          coverage={catalog.coverage}
          selected={c?.peer}
          position={group}
          onSelect={(p) => {
            const scopes = scenario.candidate_scopes.length ? scenario.candidate_scopes : [state.results.reference.scope];
            void change({
              peer_id: p.spell_id,
              ...(scopes.includes(p.scope) ? {} : { candidate_scopes: [...scopes, p.scope] }),
            });
          }}
          disabled={busy}
        />
      </div>
      {catalog.coverage.length > 1 && (
        <p className="subtle">Selecting a peer from another competition adds that competition to the active criteria.</p>
      )}
      <button
        className="quiet"
        onClick={() => void change({ peer_id: null })}
        disabled={busy}
      >
        Use automatic best eligible candidate
      </button>
      {c ? (
        <>
          <div className="comparison-banner">
            <div>
              <small>Similarity score</small>
              <strong>
                {number(c.similarity, 2)}
                <span> /100</span>
              </strong>
            </div>
            <div>
              <small>Eligible rank</small>
              <strong>{c.rank ?? "Outside filters"}</strong>
            </div>
            <div>
              <small>Population</small>
              <strong>{c.cohort_size} spells</strong>
            </div>
          </div>
          {!!c.ineligibility.length && (
            <p className="notice">
              Independent comparison · Outside eligibility:{" "}
              {c.ineligibility.join(", ")}
            </p>
          )}
          <ComparisonMetrics comparison={c} />
          {c.reference.scope !== c.peer.scope && (
            <p className="notice">
              Percentiles are calculated {c.dataset.normalisation === "pooled" ? "across the selected cohorts" : "within each competition-season"}. Similarity measures activity profiles and carries no league-strength adjustment.
            </p>
          )}
        </>
      ) : (
        <p className="empty">Choose a peer in the same complete-case cohort.</p>
      )}
    </section>
  );
}
function SimulationView({
  state,
  catalog,
  change,
  busy,
  run,
  conversationComparison,
}: {
  state: ActiveState;
  catalog: Catalog;
  change: Change;
  busy: boolean;
  run: (work: () => Promise<void>) => void;
  conversationComparison: Sensitivity | null;
}) {
  const [diff, setDiff] = useState<Sensitivity | null>(
    conversationComparison ?? state.sensitivity,
  );
  const [from, setFrom] = useState("");
  useEffect(() => {
    setDiff(conversationComparison ?? state.sensitivity);
    setFrom(
      conversationComparison
        ? "conversation"
        : state.sensitivity
          ? "previous"
          : "",
    );
  }, [state, conversationComparison]);
  const select = (snapshot: string) => {
    setFrom(snapshot);
    if (snapshot === "conversation") {
      setDiff(conversationComparison);
      return;
    }
    run(async () =>
      setDiff(
        await api.request<Sensitivity>("/compare-scenarios", "POST", {
          snapshot_id: snapshot,
        }),
      ),
    );
  };
  const label = (f: string) =>
    catalog.metrics.find((m) => m.feature === f)?.label ?? f;
  return (
    <>
      <WeightEditor
        state={state}
        catalog={catalog}
        change={change}
        busy={busy}
      />
      <section className="card simulation">
        <div className="section-title">
          <h2>Scenario comparison</h2>
          <select
            aria-label="Compare scenario"
            value={from}
            disabled={busy}
            onChange={(e) => select(e.target.value)}
          >
            <option value="" disabled>
              Choose comparison
            </option>
            {conversationComparison && (
              <option value="conversation">Conversation comparison</option>
            )}
            {state.previous?.scenario && (
              <option value="previous">Previous scenario</option>
            )}
            {state.recent
              .filter((x) => x.id !== state.current.id)
              .map((x) => (
                <option key={x.id} value={x.id}>
                  {x.id} · {x.label}
                </option>
              ))}
          </select>
        </div>
        {diff ? (
          <>
            <div className="comparison-banner">
              <div>
                <small>Eligible before → after</small>
                <strong>
                  {diff.before_eligible} → {diff.after_eligible}
                </strong>
              </div>
              <div>
                <small>Entered shortlist</small>
                <strong>{diff.entered}</strong>
              </div>
              <div>
                <small>Left shortlist</small>
                <strong>{diff.left}</strong>
              </div>
            </div>
            {(!diff.same_cohort || !diff.same_reference) && (
              <p className="notice">
                Reference or percentile cohort changed. Compare score movements
                descriptively.
              </p>
            )}
            <div className="legend">
              <span>
                <i className="legend-ref" />
                Before
              </span>
              <span>
                <i className="legend-peer" />
                After
              </span>
            </div>
            <div className="metric-chart">
              {Array.from(
                new Set([
                  ...Object.keys(diff.before_weights),
                  ...Object.keys(diff.after_weights),
                ]),
              ).map((f) => (
                <div key={f} className="metric-line">
                  <strong>{label(f)}</strong>
                  <div>
                    <div className="paired">
                      <i
                        style={{
                          width: 100 * (diff.before_weights[f] ?? 0) + "%",
                        }}
                      />
                      <b>{number(100 * (diff.before_weights[f] ?? 0))}%</b>
                    </div>
                    <div className="paired peer">
                      <i
                        style={{
                          width: 100 * (diff.after_weights[f] ?? 0) + "%",
                        }}
                      />
                      <b>{number(100 * (diff.after_weights[f] ?? 0))}%</b>
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Player / club</th>
                    <th>Before rank</th>
                    <th>After rank</th>
                    <th>Rank Δ</th>
                    <th>Before / after score</th>
                    <th>Score Δ</th>
                    <th>Largest distance change</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {diff.rows.map((r) => (
                    <tr key={r.spell_id}>
                      <td>
                        <strong>{r.player_name}</strong>
                        <small>{r.team_name}</small>
                      </td>
                      <td>{r.before_rank ?? "—"}</td>
                      <td>{r.after_rank ?? "—"}</td>
                      <td
                        className={
                          r.rank_change !== null && r.rank_change > 0
                            ? "positive"
                            : ""
                        }
                      >
                        {signed(r.rank_change, 0)}
                      </td>
                      <td>
                        {number(r.before_score, 2)} / {number(r.after_score, 2)}
                      </td>
                      <td>{signed(r.score_change, 2)}</td>
                      <td>
                        {r.distance_changes.length &&
                        Math.abs(r.distance_changes[0].distance_change) >
                          0.000001 ? (
                          <span>
                            {r.distance_changes[0].label}
                            <small>
                              {signed(r.distance_changes[0].distance_change, 2)}
                            </small>
                          </span>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td>
                        <span className={"pill " + r.status.toLowerCase()}>
                          {r.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <p className="empty">
            Apply a criterion or weighting change to compare with the previous
            scenario.
          </p>
        )}
      </section>
    </>
  );
}

function ReportsView({
  state,
  busy,
  run,
}: {
  state: ActiveState;
  busy: boolean;
  run: (work: () => Promise<void>) => void;
}) {
  const [objective, setObjective] = useState(
    "Historical recruitment screening",
  );
  const [count, setCount] = useState(3);
  return (
    <section className="card reports">
      <div className="section-title">
        <h2>Scouting report</h2>
        <span className="pill">Evidence template</span>
      </div>
      <p className="caption">
        Export the active scenario, comparison metrics, weighting sensitivity
        and limitations for the selected candidates.
      </p>
      <label htmlFor="objective">Recruitment objective</label>
      <textarea
        id="objective"
        maxLength={300}
        value={objective}
        onChange={(e) => setObjective(e.target.value)}
      />
      <label htmlFor="count">Number of candidates</label>
      <select
        id="count"
        value={count}
        onChange={(e) => setCount(+e.target.value)}
      >
        {[1, 2, 3, 4, 5].map((n) => (
          <option key={n}>{n}</option>
        ))}
      </select>
      <div className="report-preview">
        <h3>{objective || "Historical recruitment screening"}</h3>
        <p>
          {state.results.reference.player_name} · {state.results.strategy} ·{" "}
          {state.results.dataset.season}
        </p>
        {state.results.candidates.slice(0, count).map((p) => (
          <div className="preview-row" key={p.spell_id}>
            <strong>
              {p.rank}. {p.player_name}
            </strong>
            <span>{p.team_name}</span>
            <b>{number(p.similarity, 2)}</b>
          </div>
        ))}
        {state.results.candidates.length === 0 && (
          <p>No eligible candidates.</p>
        )}
      </div>
      <div className="actions">
        <button
          className="primary"
          disabled={busy || !objective.trim()}
          onClick={() => run(() => api.download("pdf", objective, count))}
        >
          Download PDF
        </button>
        <button
          className="outline"
          disabled={busy || !objective.trim()}
          onClick={() => run(() => api.download("csv", objective, count))}
        >
          Download CSV
        </button>
      </div>
      <p className="caption">
        Reports use deterministic analytical templates, with provider-labelled
        evidence commentary when it belongs to the active scenario.
      </p>
    </section>
  );
}

function SettingsView({
  state,
  catalog,
  status,
  save,
  probe,
  busy,
}: {
  state: State;
  catalog: Catalog;
  status: Status | null;
  save: (s: Settings) => void;
  probe: () => void;
  busy: boolean;
}) {
  const [settings, setSettings] = useState(state.settings);
  useEffect(() => setSettings(state.settings), [state.settings]);
  return (
    <>
      <section className="card settings">
        <h2>Assistant configuration</h2>
        <label htmlFor="provider">Operating mode</label>
        <select
          id="provider"
          value={settings.provider}
          onChange={(e) => {
            const provider = e.target.value as Settings["provider"];
            setSettings(
              (s) =>
                state.provider_preferences?.[provider] ?? {
                  ...s,
                  provider,
                  model: "",
                },
            );
          }}
        >
          {Object.entries(modes).map(([v, n]) => (
            <option key={v} value={v}>
              {n}
            </option>
          ))}
        </select>
        {["ollama", "openai"].includes(settings.provider) && (
          <>
            <label htmlFor="model">Model identifier</label>
            <input
              id="model"
              value={settings.model}
              placeholder={
                settings.provider === "ollama"
                  ? "qwen3:4b-instruct"
                  : "Approved environment model"
              }
              onChange={(e) =>
                setSettings((s) => ({ ...s, model: e.target.value }))
              }
            />
          </>
        )}
        {settings.provider === "ollama" && (
          <>
            <label htmlFor="endpoint">Local endpoint</label>
            <input
              id="endpoint"
              value={settings.ollama_url}
              onChange={(e) =>
                setSettings((s) => ({ ...s, ollama_url: e.target.value }))
              }
            />
            <p className="caption">
              Install Ollama, then run{" "}
              <code>ollama pull qwen3:4b-instruct</code> (about 2.5 GB). Select
              a model advertising tool calling.
            </p>
          </>
        )}
        {settings.provider === "openai" && (
          <p className="notice">
            OpenAI uses the API key and model configured on the backend.
            Requests are sent when you submit a message. ChatGPT Plus and API
            billing are separate.
          </p>
        )}
        {settings.provider === "mock" && (
          <p className="notice">
            Scripted demonstration fixture. No language model runs in this mode.
          </p>
        )}
        <div className="actions">
          <button
            className="primary"
            disabled={busy}
            onClick={() => save(settings)}
          >
            Save and check provider
          </button>
          {state.settings.provider === "ollama" && (
            <button
              className="outline"
              disabled={busy || !status?.ready}
              onClick={probe}
            >
              Run local capability test
            </button>
          )}
        </div>
        {status && (
          <p className={status.ready ? "notice" : "error"}>
            {status.ready ? "Available · " : "Unavailable · "}
            {status.message}
          </p>
        )}
      </section>
      <section className="card">
        <h2>Session usage</h2>
        <div className="usage">
          <div>
            <small>Provider requests</small>
            <b>{state.usage.provider_requests}</b>
          </div>
          <div>
            <small>Input / output tokens</small>
            <b>
              {state.usage.input_tokens} / {state.usage.output_tokens}
            </b>
          </div>
          <div>
            <small>Estimated cost (USD)</small>
            <b>${state.usage.estimated_cost_usd.toFixed(5)}</b>
            <small>
              {state.usage.estimated_cloud_input_tokens.toLocaleString("en-US")}{" "}
              estimated cloud input tokens reserved
            </small>
          </div>
          <div>
            <small>Provider time</small>
            <b>{number(state.usage.provider_ms / 1000, 2)}s</b>
          </div>
        </div>
        <p className="caption">
          Cloud estimates depend on configured model prices. Local and scripted
          modes have no API charges.
        </p>
        {state.openai_totals && (
          <p>
            <strong>Saved OpenAI usage</strong>{" "}
            {state.openai_totals.requests.toLocaleString("en-US")} requests ·{" "}
            {"$"}
            {state.openai_totals.estimated_cost_usd.toFixed(5)} estimated
          </p>
        )}
      </section>
      <section className="card">
        <h2>Methodology and provenance</h2>
        <p>{catalog.dataset.source}</p>
        <p>
          {catalog.dataset.competition} · {catalog.dataset.season} · Run{" "}
          <code>{catalog.dataset.run_id}</code>
        </p>
        <ul>
          {catalog.limitations.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
        <h3>Metric definitions</h3>
        {catalog.metrics.map((m) => (
          <p key={m.feature}>
            <strong>{m.label}.</strong> {m.definition}
          </p>
        ))}
      </section>
    </>
  );
}

function ReferenceStart({
  busy,
  select,
  home = false,
  catalog,
}: {
  busy: boolean;
  select: (player: Player) => void;
  home?: boolean;
  catalog: Catalog;
}) {
  return (
    <section className="card reference-start" aria-label="Find similar players">
      <h2>Find similar players</h2>
      {!home && (
        <p>
          Choose a historical profile to set the reference for your
          shortlist.
        </p>
      )}
      <PlayerSearch
        label="Reference player"
        coverage={catalog.coverage}
        onSelect={select}
        disabled={busy}
      />
    </section>
  );
}

function DataCoverage({ catalog }: { catalog: Catalog }) {
  return (
    <section className="card" id="data-coverage">
      <h2>Data coverage</h2>
      <p>Historical Wyscout event data. Only the listed competition-seasons are available.</p>
      <div className="table-scroll">
        <table>
          <thead><tr>
            <th>Competition</th><th>Season</th><th>Provider</th><th>Matches</th>
            <th>Events</th><th>Profiles</th><th>Quarantined team-matches</th>
          </tr></thead>
          <tbody>{catalog.coverage.map((entry) => (
            <tr key={entry.scope}>
              <td>{entry.competition}</td><td>{entry.season}</td><td>{entry.provider}</td>
              <td>{entry.matches.toLocaleString("en-US")}</td>
              <td>{entry.events.toLocaleString("en-US")}</td>
              <td>{entry.profiles.toLocaleString("en-US")}</td>
              <td>{entry.quarantined_team_matches.toLocaleString("en-US")}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      <details>
        <summary>Available metrics and limitations</summary>
        <ul>{catalog.metrics.map((metric) => (
          <li key={metric.feature}><strong>{metric.label}</strong> {metric.definition}</li>
        ))}</ul>
        <ul>{catalog.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul>
      </details>
      <p><a href="https://doi.org/10.6084/m9.figshare.c.4415000.v5">Wyscout dataset and provenance</a> · CC BY 4.0</p>
    </section>
  );
}

function App() {
  const [state, setState] = useState<State | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [page, setPage] = useState<Page>("Home");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [clubResolution, setClubResolution] = useState<{
    patch: Partial<Scenario>;
    base: string | undefined;
  } | null>(null);
  const conflictBanner = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (clubResolution) conflictBanner.current?.focus();
  }, [clubResolution]);
  const [status, setStatus] = useState<Status | null>(null);
  const [evidenceComparison, setEvidenceComparison] =
    useState<Comparison | null>(null);
  const [evidenceSimulation, setEvidenceSimulation] =
    useState<Sensitivity | null>(null);
  const [contextual, setContextual] = useState<AnalysisView | null>(null);
  const [assistantDraft, setAssistantDraft] = useState("");
  const assistantDialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = assistantDialog.current;
    if (contextual && dialog && !dialog.open) {
      dialog.showModal();
      dialog
        .querySelector<HTMLTextAreaElement>("textarea:not(:disabled)")
        ?.focus({ preventScroll: true });
    }
  }, [contextual]);

  useEffect(() => {
    const start = async () => {
      const currentCatalog = api.request<Catalog>("/catalog");
      const saved = sessionStorage.getItem("recruitment-session");
      let workspace: State | undefined;
      if (saved) {
        api.session = saved;
        try {
          workspace = await api.request<State>("/state");
        } catch {
          api.session = "";
        }
      }
      if (!workspace) {
        const session = await api.request<{ session_id: string; state: State }>(
          "/sessions",
          "POST",
        );
        api.session = session.session_id;
        sessionStorage.setItem("recruitment-session", session.session_id);
        workspace = session.state;
      }
      setCatalog(await currentCatalog);
      setState(workspace);
      if (workspace.settings.provider !== "ollama") {
        setStatus(await api.request<Status>("/provider-status"));
      }
    };
    void start().catch((e) => setError(e.message));
  }, []);

  function navigate(next: Page) {
    assistantDialog.current?.close();
    setContextual(null);
    setEvidenceComparison(null);
    setEvidenceSimulation(null);
    setError("");
    setClubResolution(null);
    setPage(next);
    window.scrollTo(0, 0);
  }

  async function run(work: () => Promise<void>) {
    if (busy) return false;
    setBusy(true);
    setError("");
    setClubResolution(null);
    try {
      await work();
      return true;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
      return false;
    } finally {
      setBusy(false);
    }
  }

  const change: Change = (patch, base = state?.current.id) =>
    run(async () => {
      try {
        setState(await api.request<State>(
          "/scenario", "PATCH", patch, base ? { "X-Scenario-Base": base } : undefined,
        ));
      } catch (error) {
        if (error instanceof ClubScopeError) {
          setClubResolution({ base, patch: { ...patch, club_ids: error.compatibleIds } });
        }
        throw error;
      }
    });
  const operation = (path: string, body?: unknown) =>
    run(async () => setState(await api.request<State>(path, "POST", body)));
  const send = (
    text: string,
    readOnly: boolean,
    view: AnalysisView | "assistant",
  ) =>
    void run(async () => {
      try {
        const reply = await api.request<{ state: State; reply: Reply }>(
          "/assistant",
          "POST",
          { message: text, read_only: readOnly, view },
        );
        setState(reply.state);
      } catch (cause) {
        await api
          .request<State>("/state")
          .then(setState)
          .catch(() => undefined);
        throw cause;
      }
    });
  const save = (settings: Settings) =>
    void run(async () => {
      const response = await api.request<{ state: State; status: Status }>(
        "/settings",
        "POST",
        settings,
      );
      setState(response.state);
      setStatus(response.status);
    });
  const probe = () =>
    void run(async () => {
      const response = await api.request<{ state: State; status: Status }>(
        "/provider-check",
        "POST",
      );
      setState(response.state);
      setStatus(response.status);
    });
  const selectReference = (player: Player) =>
    void change({ reference_id: player.spell_id }).then((ok) => {
      if (ok) navigate("Recruitment");
    });
  const restore = (id: string) =>
    void operation("/restore", { snapshot_id: id }).then((ok) => {
      if (ok) navigate("Recruitment");
    });

  if (!state || !catalog)
    return (
      <main className="loading">
        <h1>Football Recruitment Intelligence</h1>
        <p role={error ? "alert" : "status"}>
          {error || "Loading the historical dataset..."}
        </p>
        {error && (
          <button className="outline" onClick={() => location.reload()}>
            Retry
          </button>
        )}
      </main>
    );

  const active =
    state.current.scenario && state.results ? (state as ActiveState) : null;
  const analytical =
    page !== "Home" && page !== "AI Assistant" && page !== "Settings";
  const assistantPage = page === "AI Assistant";
  const analysisAction: {
    view: AnalysisView;
    label: string;
    question: string;
  } | null =
    page === "Recruitment"
      ? {
          view: "recruitment",
          label: "Explain this ranking",
          question:
            "Why is the highest-ranked candidate similar to my reference player?",
        }
      : page === "Player comparison" && !evidenceComparison && state.comparison
        ? {
            view: "comparison",
            label: "Explain this comparison",
            question: "Explain the main differences between these players.",
          }
        : page === "Strategy simulation"
          ? {
              view: "simulation",
              label: "Explore alternative priorities",
              question: alternativePriorityQuestion(catalog, state.results),
            }
          : null;
  const errorBanner = error && (
    <div role="alert" className="error banner" ref={conflictBanner} tabIndex={clubResolution ? -1 : undefined}>
      {error}
      {clubResolution && (
        <button className="outline" disabled={busy} onClick={() => void change(clubResolution.patch, clubResolution.base)}>
          Remove incompatible clubs and apply
        </button>
      )}
      <button className="quiet" onClick={() => { setError(""); setClubResolution(null); }}>
        {clubResolution ? "Cancel competition change" : "Dismiss"}
      </button>
    </div>
  );
  const assistant = (view: AnalysisView | "assistant") => (
    <AssistantView
      state={state}
      catalog={catalog}
      status={status}
      busy={busy}
      view={view}
      message={assistantDraft}
      setMessage={setAssistantDraft}
      send={(text, readOnly) => send(text, readOnly, view)}
      onSettings={() => navigate("Settings")}
      onRecruitment={() => navigate("Recruitment")}
      onCompare={(comparison) => {
        navigate("Player comparison");
        setEvidenceComparison(comparison);
      }}
      onSimulation={(comparison) => {
        navigate("Strategy simulation");
        setEvidenceSimulation(comparison);
      }}
      onNew={() => void operation("/conversation/new")}
      onExport={(objective, count) =>
        void run(() => api.download("pdf", objective, count))
      }
      decide={(id, apply) =>
        void operation("/proposal/decision", { proposal_id: id, apply })
      }
      onClose={
        view === "assistant"
          ? undefined
          : () => assistantDialog.current?.close()
      }
      onDedicated={
        view === "assistant" ? undefined : () => navigate("AI Assistant")
      }
    />
  );
  const restorePicker = state.recent.length > 0 && (
    <select
      aria-label="Restore scenario"
      value=""
      disabled={busy}
      onChange={(event) => restore(event.target.value)}
    >
      <option value="" disabled>
        Restore scenario
      </option>
      {state.recent.map((snapshot, index) => (
        <option key={snapshot.id} value={snapshot.id}>
          {index + 1}. {snapshot.label}
        </option>
      ))}
    </select>
  );

  return (
    <div className={assistantPage ? "app-shell assistant-shell" : "app-shell"}>
      <a className="skip-link" href="#workspace">
        Skip to workspace
      </a>
      <header className="topbar">
        <button
          className="brand brand-button"
          onClick={() => navigate("Home")}
          aria-label="Football Recruitment Intelligence home"
        >
          <span className="brand-icon" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          <span>
            <strong>Football Recruitment</strong>
            <small>INTELLIGENCE</small>
          </span>
        </button>
        <nav aria-label="Main navigation">
          {pages.map((item) => (
            <button
              key={item}
              aria-current={page === item ? "page" : undefined}
              className={page === item ? "active" : ""}
              onClick={() => navigate(item)}
            >
              {item}
            </button>
          ))}
        </nav>
        <span className="source-badge">{active ? `${active.results.reference.competition} ${active.results.reference.season}` : catalog.coverage.length > 1 ? "Historical recruitment data" : `${catalog.dataset.competition} ${catalog.dataset.season}`}</span>
      </header>
      <main
        id="workspace"
        className={`workspace${assistantPage ? " assistant-page" : page === "Home" ? " home-page" : ""}`}
      >
        {!contextual && errorBanner}
        {page === "Home" ? (
          <>
            <section className="home-hero">
              <div className="pitch-lines" aria-hidden="true" />
              <div className="home-intro">
                <p className="eyebrow">{catalog.coverage.length > 1 ? `Historical data across ${catalog.coverage.length} competition-seasons` : `Historical ${catalog.dataset.competition} ${catalog.dataset.season}`}</p>
                <h1>Football Recruitment Intelligence</h1>
              </div>
              <div className="home-starts">
                <ReferenceStart busy={busy} catalog={catalog} select={selectReference} home />
                <section className="card assistant-start">
                  <h2>AI Recruitment Assistant</h2>
                  <button
                    className="home-cta"
                    onClick={() => navigate("AI Assistant")}
                  >
                    <span className="scout-icon" aria-hidden="true">
                      ✦
                    </span>{" "}
                    Open AI Assistant
                  </button>
                </section>
                <section className="card demo-start">
                  <h2>Explore a demonstration</h2>
                  <button
                    className="outline"
                    disabled={busy}
                    onClick={() =>
                      void operation("/demo").then((ok) => {
                        if (ok) navigate("Recruitment");
                      })
                    }
                  >
                    <span className="scout-icon play-icon" aria-hidden="true" />{" "}
                    Load Dani Parejo demonstration
                  </button>
                </section>
              </div>
            </section>
            {state.recent.length > 0 && (
              <section className="card resume-start">
                <h2>Continue your work</h2>
                {active && (
                  <button
                    className="outline"
                    onClick={() => navigate("Recruitment")}
                  >
                    Resume {active.results.reference.player_name}
                  </button>
                )}
                {restorePicker}
              </section>
            )}
          </>
        ) : (
          <>
            {!assistantPage && (
              <div className="page-heading">
                <div>
                  <h1>{page}</h1>
                </div>
                {analytical && (
                  <div className="actions">
                    {active && analysisAction && (
                      <button
                        className="primary"
                        type="button"
                        onClick={() => {
                          setError("");
                          setAssistantDraft(analysisAction.question);
                          setContextual(analysisAction.view);
                        }}
                      >
                        <span className="scout-icon" aria-hidden="true">
                          ✦
                        </span>{" "}
                        {analysisAction.label}
                      </button>
                    )}
                    <button
                      className="outline"
                      disabled={busy || !state.previous}
                      onClick={() => void operation("/undo")}
                    >
                      Undo
                    </button>
                    {restorePicker}
                    <button
                      className="outline"
                      disabled={busy || !active}
                      onClick={() =>
                        void operation("/reset").then((ok) => {
                          if (ok) navigate("Home");
                        })
                      }
                    >
                      Reset workspace
                    </button>
                  </div>
                )}
              </div>
            )}
            {page === "Settings" && (
              <div className="content">
                <SettingsView
                  state={state}
                  catalog={catalog}
                  status={status}
                  save={save}
                  probe={probe}
                  busy={busy}
                />
                <DataCoverage catalog={catalog} />
              </div>
            )}
            {assistantPage && assistant("assistant")}
            {page === "Player comparison" && evidenceComparison ? (
              <section className="card compare-card">
                <h2>
                  {evidenceComparison.reference.player_name} vs{" "}
                  {evidenceComparison.peer.player_name}
                </h2>
                <p>
                  Conversation comparison ·{" "}
                  {evidenceComparison.reference.competition} {evidenceComparison.reference.season} vs{" "}
                  {evidenceComparison.peer.competition} {evidenceComparison.peer.season} ·{" "}
                  {number(evidenceComparison.similarity, 2)} / 100 similarity ·{" "}
                  {evidenceComparison.cohort_size} cohort spells
                </p>
                <ComparisonMetrics comparison={evidenceComparison} />
                <button
                  className="outline"
                  onClick={() => setEvidenceComparison(null)}
                >
                  Choose players manually
                </button>
              </section>
            ) : (
              analytical &&
              (active ? (
                <>
                  {page === "Recruitment" && (
                    <>
                      <RecruitmentSummary state={active} catalog={catalog} />
                      <div className="layout recruitment-layout">
                        <Criteria
                          state={active}
                          catalog={catalog}
                          change={change}
                          busy={busy}
                        />
                        <div className="content">
                          <Ranking
                            state={active}
                            onCompare={(player) =>
                              void change({ peer_id: player.spell_id }).then(
                                (ok) => {
                                  if (ok) navigate("Player comparison");
                                },
                              )
                            }
                          />
                          <ShortlistCoverage state={active} change={change} busy={busy} />
                          <WeightEditor
                            state={active}
                            catalog={catalog}
                            change={change}
                            busy={busy}
                          />
                        </div>
                      </div>
                    </>
                  )}
                  {page === "Player comparison" && (
                    <ComparisonView
                      state={active}
                      catalog={catalog}
                      change={change}
                      busy={busy}
                    />
                  )}
                  {page === "Strategy simulation" && (
                    <SimulationView
                      state={active}
                      catalog={catalog}
                      change={change}
                      busy={busy}
                      run={run}
                      conversationComparison={evidenceSimulation}
                    />
                  )}
                  {page === "Scouting reports" && (
                    <ReportsView state={active} busy={busy} run={run} />
                  )}
                </>
              ) : (
                <ReferenceStart busy={busy} catalog={catalog} select={selectReference} />
              ))
            )}
          </>
        )}
        <footer>
          <span>CC BY 4.0 historical Wyscout data · MIT software</span>
        </footer>
      </main>
      {contextual && (
        <dialog
          ref={assistantDialog}
          className="contextual-assistant"
          aria-label="Contextual recruitment assistant"
          onClose={() => {
            setContextual(null);
            setError("");
          }}
        >
          {errorBanner}
          {assistant(contextual)}
        </dialog>
      )}
    </div>
  );
}

function RecruitmentSummary({
  state,
  catalog,
}: {
  state: ActiveState;
  catalog: Catalog;
}) {
  const scenario = state.current.scenario;
  const results = state.results;
  const clubs = scenario.club_ids
    .map((id) => catalog.clubs.find((club) => club.id === id)?.name)
    .filter(Boolean);
  return (
    <>
      <div className="summary-grid">
        <div className="summary primary-summary">
          <small>Active reference</small>
          <strong>{results.reference.player_name}</strong>
          <span>
            {results.reference.team_name} ·{" "}
            {results.reference.competition} {results.reference.season} ·{" "}
            {positions[results.reference.position_group]}
          </span>
        </div>
        <div className="summary">
          <small>Eligible candidates</small>
          <strong>{results.eligible_count}</strong>
          <span>{results.cohort_size} complete-case spells</span>
        </div>
        <div className="summary">
          <small>Age and exposure</small>
          <strong>
            {scenario.min_age}&ndash;{scenario.max_age} <span>years</span>
          </strong>
          <span>
            At least {scenario.min_minutes.toLocaleString("en-US")} min
          </span>
        </div>
        <div className="summary">
          <small>Active strategy</small>
          <strong className="strategy-name">{results.strategy}</strong>
          <span>{Object.keys(results.weights).length} weighted metrics</span>
        </div>
      </div>
      <div className="active-filters">
        <strong>Active filters</strong>
        <span>Competitions: {results.dataset.candidate_competitions.join(", ")}</span>
        <span>{scenario.normalisation === "pooled" ? "Pooled percentiles" : "Within-competition percentiles"}</span>
        <span>Cohort: {scenario.cohort_minimum}+ min</span>
        <span>Similarity: {scenario.min_score}+</span>
        <span>
          {scenario.exclude_reference_club
            ? "Reference club excluded"
            : "Reference club allowed"}
        </span>
        <span>{clubs.length ? clubs.join(", ") : "All candidate clubs"}</span>
        <span>Top {scenario.top_k}</span>
      </div>
      {new Set([results.reference.competition, ...results.dataset.candidate_competitions]).size > 1 && (
        <p className="notice">Cross-league scores describe similarity in the selected cohorts. They do not measure league strength or equal player quality.</p>
      )}
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
