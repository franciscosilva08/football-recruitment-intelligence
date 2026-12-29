import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { api } from "./api";
import type {
  Catalog,
  Comparison,
  Group,
  Player,
  Reply,
  Scenario,
  Sensitivity,
  Settings,
  State,
  Status,
  Weights,
} from "./types";
import "./style.css";

type Page =
  | "Recruitment"
  | "Player comparison"
  | "Strategy simulation"
  | "Scouting reports"
  | "Settings";
const pages: Page[] = [
  "Recruitment",
  "Player comparison",
  "Strategy simulation",
  "Scouting reports",
  "Settings",
];
const modes = {
  standard: "Standard Analytics",
  mock: "Scripted mock",
  ollama: "Local AI · Ollama",
  openai: "OpenAI API",
};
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
type Change = (patch: Partial<Scenario>) => Promise<boolean>;

function PlayerSearch({
  label,
  selected,
  position,
  onSelect,
  disabled = false,
}: {
  label: string;
  selected?: Player;
  position?: Group;
  onSelect: (p: Player) => void;
  disabled?: boolean;
}) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Group | "">(position ?? "");
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState(false);
  const [result, setResult] = useState<{
    players: Player[];
    total: number;
    fallback: boolean;
  }>({ players: [], total: 0, fallback: false });
  const [error, setError] = useState("");
  useEffect(() => {
    if (!open) return;
    let active = true;
    const timer = setTimeout(() => {
      api
        .request<typeof result>(
          "/players?query=" +
            encodeURIComponent(query) +
            (filter ? "&position=" + filter : "") +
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
  }, [query, filter, open, offset]);
  return (
    <div className="player-search">
      <label>{label}</label>
      {selected && (
        <div className="selected-player">
          <span className="avatar">{selected.player_name.slice(0, 1)}</span>
          <div>
            <strong>{selected.player_name}</strong>
            <small>
              {selected.team_name} · {positions[selected.position_group]}
            </small>
          </div>
        </div>
      )}
      <button
        className="outline full"
        disabled={disabled}
        onClick={() => setOpen(!open)}
      >
        {open ? "Close search" : "Search players"}
      </button>
      {open && (
        <div className="search-popup">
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
          <small>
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
                  {p.team_name} · {p.position_group} · {p.minutes} min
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
  state: State;
  catalog: Catalog;
  change: Change;
  busy: boolean;
}) {
  const s = state.current.scenario;
  const [draft, setDraft] = useState(s);
  useEffect(() => setDraft(s), [s]);
  const update = <K extends keyof Scenario>(key: K, value: Scenario[K]) =>
    setDraft((d) => ({ ...d, [key]: value }));
  return (
    <aside className="filters card">
      <div className="section-title">
        <h2>Recruitment criteria</h2>
        <span className="status-dot" />
      </div>
      <PlayerSearch
        label="Reference player"
        selected={state.results.reference}
        onSelect={(p) => void change({ reference_id: p.spell_id })}
        disabled={busy}
      />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void change({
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
          {catalog.clubs.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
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

function WeightEditor({
  state,
  catalog,
  change,
  busy,
}: {
  state: State;
  catalog: Catalog;
  change: Change;
  busy: boolean;
}) {
  const group = state.results.reference.position_group as Group;
  const features = catalog.positions[group].features;
  const [strategy, setStrategy] = useState(state.current.scenario.strategy);
  const [weights, setWeights] = useState<Weights>({});
  useEffect(() => {
    setStrategy(state.current.scenario.strategy);
    setWeights(
      Object.fromEntries(
        features.map((f) => [
          f,
          state.current.scenario.strategy === "Custom"
            ? (state.current.scenario.weights?.find((w) => w.feature === f)
                ?.weight ?? 0)
            : (state.results.weights[f] ?? 0) * 100,
        ]),
      ),
    );
  }, [state.current, group]);
  const total = Object.values(weights).reduce((a, b) => a + b, 0);
  const label = (f: string) =>
    catalog.metrics.find((m) => m.feature === f)?.label ?? f;
  function choose(value: string) {
    setStrategy(value);
    if (value !== "Custom") {
      const preset =
        value === "Position default"
          ? group === "MID"
            ? "Original V1.0"
            : "Balanced"
          : value;
      setWeights(
        Object.fromEntries(
          features.map((f) => [
            f,
            (catalog.positions[group].strategies[preset][f] ?? 0) * 100,
          ]),
        ),
      );
    }
  }
  return (
    <section className="card weights">
      <div className="section-title">
        <h2>Weighting strategy</h2>
        <span className="pill">{state.results.strategy}</span>
      </div>
      <div className="weight-head">
        <select
          aria-label="Weighting strategy"
          value={strategy}
          onChange={(e) => choose(e.target.value)}
        >
          <option>Position default</option>
          {Object.keys(catalog.positions[group].strategies).map((s) => (
            <option key={s}>{s}</option>
          ))}
          <option>Custom</option>
        </select>
        <button
          className="primary"
          disabled={busy || !(total > 0) || !Number.isFinite(total)}
          onClick={() =>
            void change(
              strategy === "Custom"
                ? {
                    strategy,
                    weights: features.map((feature) => ({
                      feature,
                      weight: weights[feature] ?? 0,
                    })),
                  }
                : { strategy },
            )
          }
        >
          Apply weights
        </button>
      </div>
      <div className="weight-list">
        {features.map((f) => (
          <div key={f} className="weight-row">
            <span
              title={catalog.metrics.find((m) => m.feature === f)?.definition}
            >
              {label(f)}
            </span>
            <div className="track">
              <i
                style={{
                  width:
                    total > 0 ? (100 * (weights[f] ?? 0)) / total + "%" : "0%",
                }}
              />
            </div>
            <input
              aria-label={label(f) + " weight"}
              type="number"
              min="0"
              max="1000000"
              step="any"
              value={Number.isFinite(weights[f]) ? weights[f] : ""}
              onChange={(e) => {
                setStrategy("Custom");
                setWeights((w) => ({ ...w, [f]: e.target.valueAsNumber }));
              }}
            />
            <b>
              {total > 0 ? number((100 * (weights[f] ?? 0)) / total, 1) : "—"}%
            </b>
          </div>
        ))}
      </div>
      <small>
        Enter non-negative relative weights. The engine normalizes their sum to
        100%; zero excludes a metric.
      </small>
    </section>
  );
}

function Ranking({
  state,
  onCompare,
}: {
  state: State;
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
                  <small>{p.team_name}</small>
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

function ComparisonView({
  state,
  change,
  busy,
}: {
  state: State;
  change: Change;
  busy: boolean;
}) {
  const c = state.comparison;
  const group = state.results.reference.position_group as Group;
  return (
    <section className="card compare-card">
      <div className="section-title">
        <h2>Player comparison</h2>
        <span className="pill">{positions[group]} cohort</span>
      </div>
      <div className="player-pair">
        <PlayerSearch
          label="Reference"
          selected={state.results.reference}
          onSelect={(p) => void change({ reference_id: p.spell_id })}
          disabled={busy}
        />
        <PlayerSearch
          key={group}
          label="Comparison player"
          selected={c?.peer}
          position={group}
          onSelect={(p) => void change({ peer_id: p.spell_id })}
          disabled={busy}
        />
      </div>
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
        </>
      ) : (
        <p className="empty">Choose a peer in the same complete-case cohort.</p>
      )}
    </section>
  );
}
function ComparisonMetrics({ comparison: c }: { comparison: Comparison }) {
  return (
    <>
      <div className="legend">
        <span>
          <i className="legend-ref" />
          {c.reference.player_name}
        </span>
        <span>
          <i className="legend-peer" />
          {c.peer.player_name}
        </span>
      </div>
      <div className="metric-chart">
        {c.metrics.map((m) => (
          <div className="metric-line" key={m.feature}>
            <div>
              <strong>{m.label}</strong>
              <small>{number(m.weight * 100)}% weight</small>
            </div>
            <div>
              <div className="paired">
                <i style={{ width: m.reference_percentile + "%" }} />
                <b>{number(m.reference_percentile)}</b>
              </div>
              <div className="paired peer">
                <i style={{ width: m.peer_percentile + "%" }} />
                <b>{number(m.peer_percentile)}</b>
              </div>
            </div>
          </div>
        ))}
      </div>
      <h3>Weighted distance breakdown</h3>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>Reference raw</th>
              <th>Peer raw</th>
              <th>Percentile gap</th>
              <th>Contribution</th>
            </tr>
          </thead>
          <tbody>
            {c.metrics.map((m) => (
              <tr key={m.feature}>
                <td>{m.label}</td>
                <td>{number(m.reference_value, 2)}</td>
                <td>{number(m.peer_value, 2)}</td>
                <td>{signed(m.gap)}</td>
                <td>{number(m.contribution, 2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="caption">
        Similarity = 100 − √(sum of weighted squared percentile distances).
        Larger contributions reduce resemblance. Percentiles use the active
        position/exposure cohort.
      </p>
    </>
  );
}

function SimulationView({
  state,
  catalog,
  change,
  busy,
  run,
}: {
  state: State;
  catalog: Catalog;
  change: Change;
  busy: boolean;
  run: (work: () => Promise<void>) => void;
}) {
  const [diff, setDiff] = useState<Sensitivity | null>(state.sensitivity);
  const [from, setFrom] = useState("previous");
  useEffect(() => {
    setDiff(state.sensitivity);
    setFrom("previous");
  }, [state]);
  const select = (snapshot: string) => {
    setFrom(snapshot);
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
            <option value="previous">Previous scenario</option>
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
  state: State;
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
          onChange={(e) =>
            setSettings((s) => ({
              ...s,
              provider: e.target.value as Settings["provider"],
              model: "",
            }))
          }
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
            Requires explicit API enablement, approved model, environment key
            and cost limits. ChatGPT Plus and API billing are separate. See the
            local setup guide.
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
            <small>{state.usage.estimated_cloud_input_tokens.toLocaleString("en-US")} estimated cloud input tokens reserved</small>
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

function AssistantPanel({
  state,
  catalog,
  reply,
  busy,
  send,
  onSettings,
  decide,
}: {
  state: State;
  catalog: Catalog;
  reply: Reply | null;
  busy: boolean;
  send: (text: string, readOnly?: boolean) => void;
  onSettings: () => void;
  decide: (id: string, apply: boolean) => void;
}) {
  const [message, setMessage] = useState("");
  const [expanded, setExpanded] = useState(false);
  const [readOnly, setReadOnly] = useState(false);
  const proposal = state.proposal;
  const diff = proposal?.comparison;
  const prompts = [
    "Find midfielders under 23 with a similar profile to Dani Parejo.",
    "Double defensive contribution.",
    "Increase minimum playing time to 1,500 minutes.",
    "Compare the new shortlist with the original results.",
    "Generate a scouting report for the three strongest candidates.",
  ];
  return (
    <aside className={"card assistant" + (expanded ? " expanded" : "")}>
      <div className="section-title">
        <h2>Recruitment assistant</h2>
        <button className="quiet" onClick={() => setExpanded(!expanded)}>
          {expanded ? "Collapse" : "Expand"}
        </button>
        <button
          className="quiet"
          onClick={() => {
            setExpanded(false);
            onSettings();
          }}
        >
          Settings ↗
        </button>
      </div>
      <span className="mode-tag">{modes[state.settings.provider]}</span>
      <p className="caption">
        Historical La Liga 2017/18 · calculated evidence · model-selected
        interpretation
      </p>
      {proposal && diff && (
        <section className="proposal">
          <h3>Proposed scenario — awaiting confirmation</h3>
          <p>
            Active scenario {state.current.id} stays in place. Preview{" "}
            {proposal.results.reference.player_name}, age {diff.after.min_age}–
            {diff.after.max_age}, candidate minimum {diff.after.min_minutes}{" "}
            min, cohort {diff.after.cohort_minimum} min.
          </p>
          <p className="caption">
            Proposed clubs{" "}
            {diff.after.club_ids.length
              ? diff.after.club_ids
                  .map(
                    (id) => catalog.clubs.find((c) => c.id === id)?.name ?? id,
                  )
                  .join(", ")
              : "All"}{" "}
            · reference club{" "}
            {diff.after.exclude_reference_club ? "excluded" : "allowed"} · score
            ≥ {diff.after.min_score} · top {diff.after.top_k}
          </p>
          {(!diff.same_reference || !diff.same_cohort) && (
            <p className="notice">
              Reference or cohort changed. Interpret score movements
              descriptively.
            </p>
          )}
          <p className="caption">
            Eligible {diff.before_eligible} → {diff.after_eligible} ·{" "}
            {diff.entered} entered the displayed shortlist ·{" "}
            {diff.left} left the displayed shortlist
          </p>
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
                {Array.from(
                  new Set([
                    ...Object.keys(diff.before_weights),
                    ...Object.keys(diff.after_weights),
                  ]),
                ).map((f) => (
                  <tr key={f}>
                    <td>
                      {catalog.metrics.find((m) => m.feature === f)?.label ?? f}
                    </td>
                    <td>{number((diff.before_weights[f] ?? 0) * 100)}%</td>
                    <td>
                      {number((diff.after_weights[f] ?? 0) * 100)}%
                      <div
                        className="preview-bar"
                        style={{
                          width: (diff.after_weights[f] ?? 0) * 100 + "%",
                        }}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <h3>Ranking comparison</h3>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Player</th>
                  <th>Before → after</th>
                  <th>Movement</th>
                  <th>Score Δ</th>
                </tr>
              </thead>
              <tbody>
                {diff.rows.map((r) => (
                  <tr key={r.spell_id}>
                    <td>{r.player_name}</td>
                    <td>
                      {r.before_rank ?? "—"} → {r.after_rank ?? "—"}
                    </td>
                    <td
                      className={
                        r.rank_change && r.rank_change > 0
                          ? "gain"
                          : r.rank_change && r.rank_change < 0
                            ? "loss"
                            : ""
                      }
                    >
                      {r.rank_change == null
                        ? r.status
                        : r.rank_change > 0
                          ? "+" + r.rank_change
                          : r.rank_change}
                    </td>
                    <td>{number(r.score_change, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <details>
            <summary>Inspect all proposed criteria</summary>
            <pre>{JSON.stringify(diff.after, null, 2)}</pre>
          </details>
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
        </section>
      )}
      {state.settings.provider === "standard" ? (
        <div className="assistant-intro">
          <div className="assistant-icon">✳</div>
          <h3>Configure conversational analysis</h3>
          <p>
            Search players, refine criteria and compare strategies manually.
            Configure a local or cloud provider to interpret recruitment
            requests.
          </p>
          <button className="outline full" onClick={onSettings}>
            Configure assistant
          </button>
        </div>
      ) : (
        <>
          <div className="assistant-thread" aria-live="polite">
            {!state.messages.length ? (
              <>
                <h3>Explore your active scenario</h3>
                <p className="caption">
                  Ask about rankings, metric weights and candidate differences.
                  The assistant uses validated historical analytical tools.
                </p>
              </>
            ) : (
              state.messages.map((m, i) => (
                <div className={"message " + m.role} key={i}>
                  <small>
                    {m.role === "user"
                      ? "You"
                      : m.provider
                        ? modes[m.provider]
                        : "Assistant"}
                  </small>
                  <p>{m.content}</p>
                  {m.evidence?.length &&
                  (!reply || i !== state.messages.length - 1) ? (
                    <details>
                      <summary>Evidence and tool trace</summary>
                      <pre>
                        {JSON.stringify(
                          { trace: m.trace, evidence: m.evidence },
                          null,
                          2,
                        )}
                      </pre>
                    </details>
                  ) : null}
                </div>
              ))
            )}
            {busy && <p className="caption">Processing request…</p>}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (message.trim()) {
                send(message.trim(), readOnly);
                setMessage("");
              }
            }}
          >
            <textarea
              aria-label="Assistant message"
              placeholder="Ask about your recruitment scenario…"
              maxLength={1500}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              disabled={busy}
            />
            <label className="check">
              <input
                type="checkbox"
                checked={readOnly}
                onChange={(e) => setReadOnly(e.target.checked)}
              />{" "}
              Read-only analysis
            </label>
            <button
              type="submit"
              className="primary full"
              disabled={busy || !message.trim()}
            >
              Send request ↑
            </button>
          </form>
        </>
      )}
      {reply && (
        <div className="evidence">
          <h3>Validated tool trace</h3>
          <small>
            {number(reply.tool_ms, 1)} ms analytics ·{" "}
            {number(reply.elapsed_ms, 1)} ms total ·{" "}
            {reply.usage.input_tokens + reply.usage.output_tokens} provider
            tokens
          </small>
          {reply.trace.map((t, i) => (
            <details key={i}>
              <summary>
                {t.evidence_id} · {t.tool}
              </summary>
              <pre>{JSON.stringify(t, null, 2)}</pre>
            </details>
          ))}
          {reply.evidence.map((e) => (
            <details key={e.id}>
              <summary>{e.id} · Evidence</summary>
              <p>{e.summary}</p>
              <pre>{JSON.stringify(e.data, null, 2)}</pre>
            </details>
          ))}
        </div>
      )}
      <div className="example-prompts">
        <h3>Suggested requests</h3>
        {prompts.map((p) => (
          <button
            key={p}
            disabled={busy || state.settings.provider === "standard"}
            onClick={() => send(p, readOnly)}
          >
            {p}
            <span>↗</span>
          </button>
        ))}
      </div>
      <p className="caption">
        Historical source only. Validate player identity and review the
        analytical evidence before operational use.
      </p>
    </aside>
  );
}

function App() {
  const [state, setState] = useState<State | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [page, setPage] = useState<Page>("Recruitment");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [reply, setReply] = useState<Reply | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  useEffect(() => {
    Promise.all([
      api.request<Catalog>("/catalog"),
      api.request<{ session_id: string; state: State }>("/sessions", "POST"),
    ])
      .then(([c, s]) => {
        api.session = s.session_id;
        setCatalog(c);
        setState(s.state);
      })
      .catch((e) => setError(e.message));
  }, []);
  async function run(work: () => Promise<void>) {
    if (busy) return false;
    setBusy(true);
    setError("");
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
  const change: Change = (patch) =>
    run(async () =>
      setState(await api.request<State>("/scenario", "PATCH", patch)),
    );
  const operation = (path: string, body?: unknown) =>
    run(async () => {
      setState(await api.request<State>(path, "POST", body));
      if (path === "/reset") setReply(null);
    });
  const send = (text: string, readOnly = false) =>
    void run(async () => {
      const r = await api.request<{ state: State; reply: Reply }>(
        "/assistant",
        "POST",
        { message: text, read_only: readOnly },
      );
      setState(r.state);
      setReply(r.reply);
    });
  const save = (settings: Settings) =>
    void run(async () => {
      const r = await api.request<{ state: State; status: Status }>(
        "/settings",
        "POST",
        settings,
      );
      setState(r.state);
      setStatus(r.status);
      setReply(null);
    });
  const probe = () =>
    void run(async () => {
      const r = await api.request<{ state: State; status: Status }>(
        "/provider-check",
        "POST",
      );
      setState(r.state);
      setStatus(r.status);
    });
  if (!state || !catalog)
    return (
      <main className="loading">
        <h1>Football Recruitment Intelligence</h1>
        <p>{error || "Loading verified analytical snapshot…"}</p>
        {error && <button onClick={() => location.reload()}>Retry</button>}
      </main>
    );
  const s = state.current.scenario,
    r = state.results;
  const clubs = s.club_ids
    .map((id) => catalog.clubs.find((c) => c.id === id)?.name)
    .filter(Boolean);
  return (
    <>
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <i />
            <i />
            <i />
          </div>
          <div>
            <strong>Football Recruitment</strong>
            <small>INTELLIGENCE / V1.2</small>
          </div>
        </div>
        <nav>
          {pages.map((p) => (
            <button
              key={p}
              className={page === p ? "active" : ""}
              onClick={() => setPage(p)}
            >
              {p}
            </button>
          ))}
        </nav>
        <div className="source-badge">
          <span />
          La Liga · 2017/18
        </div>
      </header>
      <main className="workspace">
        <div className="page-heading">
          <div>
            <div className="eyebrow">Historical scouting workspace</div>
            <h1>{page}</h1>
            <p>
              Position-aware similarity, transparent metrics and reproducible
              recruitment decisions.
            </p>
          </div>
          <div className="actions">
            <button
              className="outline"
              disabled={busy || !state.previous}
              onClick={() => void operation("/undo")}
            >
              ↶ Undo
            </button>
            <select
              aria-label="Restore scenario"
              value=""
              disabled={busy}
              onChange={(e) =>
                void operation("/restore", { snapshot_id: e.target.value })
              }
            >
              <option value="" disabled>
                Restore scenario
              </option>
              {state.recent.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.id} · {x.label}
                </option>
              ))}
            </select>
            <button
              className="outline"
              disabled={busy}
              onClick={() => void operation("/reset")}
            >
              Reset workspace
            </button>
          </div>
        </div>
        {error && (
          <div role="alert" className="error banner">
            {error}
            <button className="quiet" onClick={() => setError("")}>
              Dismiss
            </button>
          </div>
        )}
        <div className="summary-grid">
          <div className="summary primary-summary">
            <small>Active reference</small>
            <strong>{r.reference.player_name}</strong>
            <span>
              {r.reference.team_name} · {positions[r.reference.position_group]}
            </span>
          </div>
          <div className="summary">
            <small>Eligible candidates</small>
            <strong>{r.eligible_count}</strong>
            <span>{r.cohort_size} complete-case spells</span>
          </div>
          <div className="summary">
            <small>Age &amp; exposure</small>
            <strong>
              {s.min_age}–{s.max_age} <span>years</span>
            </strong>
            <span>≥ {s.min_minutes.toLocaleString("en-US")} candidate min</span>
          </div>
          <div className="summary">
            <small>Active strategy</small>
            <strong className="strategy-name">{r.strategy}</strong>
            <span>{Object.keys(r.weights).length} weighted metrics</span>
          </div>
        </div>
        <div className="active-filters">
          <strong>Active filters</strong>
          <span>Cohort ≥ {s.cohort_minimum} min</span>
          <span>Similarity ≥ {s.min_score}</span>
          <span>
            {s.exclude_reference_club
              ? "Reference club excluded"
              : "Reference club allowed"}
          </span>
          <span>{clubs.length ? clubs.join(", ") : "All candidate clubs"}</span>
          <span>Top {s.top_k}</span>
        </div>
        <div
          className={
            "layout " +
            (page === "Recruitment" ? "recruitment-layout" : "other-layout")
          }
        >
          {page === "Recruitment" && (
            <Criteria
              state={state}
              catalog={catalog}
              change={change}
              busy={busy}
            />
          )}
          <div className="content">
            {page === "Recruitment" && (
              <>
                <Ranking
                  state={state}
                  onCompare={(p) =>
                    void change({ peer_id: p.spell_id }).then((ok) => {
                      if (ok) setPage("Player comparison");
                    })
                  }
                />
                <WeightEditor
                  state={state}
                  catalog={catalog}
                  change={change}
                  busy={busy}
                />
              </>
            )}
            {page === "Player comparison" && (
              <ComparisonView state={state} change={change} busy={busy} />
            )}
            {page === "Strategy simulation" && (
              <SimulationView
                state={state}
                catalog={catalog}
                change={change}
                busy={busy}
                run={run}
              />
            )}
            {page === "Scouting reports" && (
              <ReportsView state={state} busy={busy} run={run} />
            )}
            {page === "Settings" && (
              <SettingsView
                state={state}
                catalog={catalog}
                status={status}
                save={save}
                probe={probe}
                busy={busy}
              />
            )}
          </div>
          <AssistantPanel
            state={state}
            catalog={catalog}
            reply={reply}
            busy={busy}
            send={send}
            onSettings={() => setPage("Settings")}
            decide={(id, apply) =>
              void operation("/proposal/decision", { proposal_id: id, apply })
            }
          />
        </div>
        <footer>
          <span>CC BY 4.0 historical Wyscout data · MIT software</span>
          <span>
            Deterministic engine · {number(r.elapsed_ms, 2)} ms ranking
          </span>
        </footer>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
