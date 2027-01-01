import { useState } from "react";
import { api } from "./api";
import type {
  ActiveState,
  Catalog,
  Comparison,
  Scenario,
  Sensitivity,
  Weights,
} from "./types";

const names: Record<string, string> = {
  progressive_completed_passes_90: "Progressive completed passes",
  chance_creating_actions_90: "Key-pass or assist actions",
  shots_90: "Shots",
  interception_tags_90: "Interception-tagged actions",
  ground_duel_win_pct: "Ground duels won",
  passes_90: "Passes attempted",
  pass_accuracy_pct: "Pass completion",
  goals_90: "Goals",
};

const groups = [
  [
    "Passing and progression",
    ["passes_90", "pass_accuracy_pct", "progressive_completed_passes_90"],
  ],
  ["Defending", ["interception_tags_90", "ground_duel_win_pct"]],
  [
    "Chance creation and finishing",
    ["chance_creating_actions_90", "shots_90", "goals_90"],
  ],
] as const;

const metricName = (id: string, label = id) => names[id] ?? label;
const percent = (weight: number) => (weight * 100).toFixed(1) + "%";

export type Change = (
  patch: Partial<Scenario>,
  base?: string,
) => Promise<boolean>;

export function WeightEditor({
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
  const group = state.results.reference.position_group;
  if (group === "GKP") return null;
  return (
    <PriorityEditor
      key={state.current.id}
      state={state}
      catalog={catalog}
      change={change}
      busy={busy}
      position={catalog.positions[group]}
    />
  );
}

function PriorityEditor({
  state,
  catalog,
  change,
  busy,
  position,
}: {
  state: ActiveState;
  catalog: Catalog;
  change: Change;
  busy: boolean;
  position: Catalog["positions"][keyof Catalog["positions"]];
}) {
  const features = position.features;
  const [strategy, setStrategy] = useState(state.current.scenario.strategy);
  const [weights, setWeights] = useState<Weights>(() =>
    Object.fromEntries(
      features.map((id) => [
        id,
        state.current.scenario.strategy === "Custom"
          ? (state.current.scenario.weights?.find(
              (metric) => metric.feature === id,
            )?.weight ?? 0)
          : (state.results.weights[id] ?? 0) * 100,
      ]),
    ),
  );
  const [preview, setPreview] = useState<{
    base_id: string;
    comparison: Sensitivity;
  } | null>(null);
  const [previewing, setPreviewing] = useState(false);
  const [error, setError] = useState("");
  const total = features.reduce((sum, id) => sum + weights[id], 0);
  const validInputs = features.every(
    (id) =>
      Number.isFinite(weights[id]) &&
      weights[id] >= 0 &&
      weights[id] <= 1_000_000,
  );
  const valid = validInputs && total > 0;
  const disabled = busy || previewing;
  const patch: Partial<Scenario> =
    strategy === "Custom"
      ? {
          strategy,
          weights: features.map((feature) => ({
            feature,
            weight: weights[feature],
          })),
        }
      : { strategy };
  const clearPreview = () => {
    setPreview(null);
    setError("");
  };
  const choose = (value: string) => {
    clearPreview();
    setStrategy(value);
    if (value !== "Custom") {
      const preset =
        value === "Position default"
          ? state.results.reference.position_group === "MID"
            ? "Original V1.0"
            : "Balanced"
          : value;
      setWeights(
        Object.fromEntries(
          features.map((id) => [
            id,
            (position.strategies[preset][id] ?? 0) * 100,
          ]),
        ),
      );
    }
  };
  const edit = (id: string, value: number) => {
    clearPreview();
    setStrategy("Custom");
    setWeights((current) => ({ ...current, [id]: value }));
  };
  const calculatePreview = async () => {
    setPreviewing(true);
    setError("");
    try {
      setPreview(await api.request("/scenario/preview", "POST", patch));
    } catch (issue) {
      setError(
        issue instanceof Error
          ? issue.message
          : "The preview could not be calculated.",
      );
    } finally {
      setPreviewing(false);
    }
  };
  return (
    <section className="card priorities" aria-label="Recruitment priorities">
      <div className="section-title">
        <h2>Recruitment priorities</h2>
        <span className="pill">Active: {state.results.strategy}</span>
      </div>
      <p className="caption">
        Give more weight to the traits that should shape this shortlist. Preview
        your changes before applying them.
      </p>
      <div className="priority-tools">
        <label>
          Priority preset
          <select
            value={strategy}
            disabled={disabled}
            onChange={(event) => choose(event.target.value)}
          >
            <option>Position default</option>
            {Object.keys(position.strategies).map((value) => (
              <option key={value} value={value}>
                {value === "Original V1.0"
                  ? "Original Parejo benchmark"
                  : value}
              </option>
            ))}
            <option>Custom</option>
          </select>
        </label>
        <button
          className="outline"
          type="button"
          disabled={disabled}
          onClick={() => choose("Position default")}
        >
          Reset to default
        </button>
      </div>
      {groups.map(([group, metrics]) => {
        const supported = metrics.filter((id) => features.includes(id));
        if (!supported.length) return null;
        return (
          <fieldset key={group} className="priority-group">
            <legend>{group}</legend>
            {supported.map((id) => {
              const definition = catalog.metrics.find(
                (metric) => metric.feature === id,
              )?.definition;
              const weight = weights[id];
              const name = metricName(id);
              const normalized = valid ? percent(weight / total) : "—";
              return (
                <div key={id} className="priority-row" data-feature={id}>
                  <div>
                    <strong>{name}</strong>
                    <small>{definition}</small>
                  </div>
                  <div className="priority-inputs">
                    <input
                      aria-label={name + " slider"}
                      aria-valuetext={
                        valid ? normalized + " of metric importance" : undefined
                      }
                      type="range"
                      min="0"
                      max={Math.max(100, Number.isFinite(weight) ? weight : 0)}
                      step="any"
                      disabled={disabled}
                      value={Number.isFinite(weight) ? weight : 0}
                      onChange={(event) => edit(id, event.target.valueAsNumber)}
                    />
                    <input
                      aria-label={name + " weight"}
                      type="number"
                      min="0"
                      max="1000000"
                      step="any"
                      disabled={disabled}
                      value={Number.isFinite(weight) ? weight : ""}
                      onChange={(event) => edit(id, event.target.valueAsNumber)}
                    />
                    <output className="priority-percent" aria-live="off">
                      {normalized}
                    </output>
                  </div>
                </div>
              );
            })}
          </fieldset>
        );
      })}
      <p className="caption">
        Percentages show relative importance. A weight of zero excludes that
        metric.
      </p>
      {!valid && (
        <p className="notice" role="status">
          {validInputs
            ? "Give at least one metric a positive weight."
            : "Enter a valid weight from 0 to 1,000,000 for each metric."}
        </p>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="actions">
        <button
          className="outline"
          disabled={!valid || disabled}
          onClick={() => void calculatePreview()}
        >
          {previewing ? "Calculating preview…" : "Preview priorities"}
        </button>
        <button
          className="primary"
          disabled={!preview || disabled}
          onClick={() => preview && void change(patch, preview.base_id)}
        >
          Apply weights
        </button>
      </div>
      {preview && (
        <section className="priority-preview" aria-label="Priority preview">
          <h3>Shortlist preview</h3>
          <p>
            Eligible candidates {preview.comparison.before_eligible} →{" "}
            {preview.comparison.after_eligible} · {preview.comparison.entered}{" "}
            entered the displayed shortlist · {preview.comparison.left} left.
          </p>
          <ul>
            {preview.comparison.rows.slice(0, 3).map((player) => (
              <li key={player.spell_id}>
                {player.player_name}: rank {player.before_rank ?? "—"} →{" "}
                {player.after_rank ?? "—"}
                {player.after_score !== null &&
                  ` · ${player.after_score.toFixed(2)} / 100 similarity`}
              </li>
            ))}
          </ul>
        </section>
      )}
    </section>
  );
}

function metricValue(feature: string, value: number) {
  return value.toFixed(2) + (feature.endsWith("_pct") ? "%" : " / 90");
}

export function ComparisonMetrics({ comparison }: { comparison: Comparison }) {
  const total = comparison.metrics.reduce(
    (sum, metric) => sum + metric.contribution,
    0,
  );
  const highest = comparison.metrics[0]?.contribution ?? 0;
  const largestGap = Math.max(
    0,
    ...comparison.metrics.map((metric) => Math.abs(metric.gap)),
  );
  return (
    <section className="similarity-breakdown" aria-label="Similarity breakdown">
      <h3>Similarity breakdown</h3>
      <p className="caption">
        Importance comes from the active priorities. Percentiles show where each
        player sits in the cohort. Differences are shown as candidate minus
        reference.
      </p>
      {total === 0 && (
        <p className="notice">
          The players have no percentile gap on the weighted metrics.
        </p>
      )}
      {total > 0 && (
        <p className="caption">
          The highlighted metric contributes most to the measured distance. A
          higher percentile reflects more recorded activity or a higher rate in
          this cohort. Consider the tactical role when interpreting it.
        </p>
      )}
      <div className="table-scroll">
        <table className="similarity-metrics">
          <thead>
            <tr>
              <th>Metric</th>
              <th>{comparison.reference.player_name}</th>
              <th>{comparison.peer.player_name}</th>
              <th>Percentile gap</th>
              <th>Importance</th>
              <th>Share of total squared distance</th>
            </tr>
          </thead>
          <tbody>
            {comparison.metrics.map((metric) => {
              const share = total > 0 ? metric.contribution / total : 0;
              const largest = highest > 0 && metric.contribution === highest;
              return (
                <tr
                  key={metric.feature}
                  data-feature={metric.feature}
                  className={largest ? "largest-difference" : ""}
                >
                  <th scope="row">
                    {metricName(metric.feature, metric.label)}
                    {largest && <small>Largest distance component</small>}
                  </th>
                  <td>
                    {metricValue(metric.feature, metric.reference_value)}
                    <small>
                      {metric.reference_percentile.toFixed(1)} percentile
                    </small>
                  </td>
                  <td>
                    {metricValue(metric.feature, metric.peer_value)}
                    <small>
                      {metric.peer_percentile.toFixed(1)} percentile
                    </small>
                  </td>
                  <td>
                    {metric.gap > 0 ? "+" : ""}
                    {metric.gap.toFixed(1)} pts
                    {largestGap > 0 && Math.abs(metric.gap) === largestGap && (
                      <small className="largest-gap">Largest gap</small>
                    )}
                  </td>
                  <td>{percent(metric.weight)}</td>
                  <td>
                    {total > 0 ? (
                      <>
                        <span>{percent(share)}</span>
                        <div className="track" aria-hidden="true">
                          <i style={{ width: percent(share) }} />
                        </div>
                      </>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <details className="advanced-methodology">
        <summary>Advanced methodology</summary>
        <p>
          Similarity = 100 − √(sum of weight × squared percentile gap). Total
          squared distance: {String(total)}. A distance share describes part of
          that sum.
        </p>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Metric</th>
                <th>Reference raw</th>
                <th>Candidate raw</th>
                <th>Reference percentile</th>
                <th>Candidate percentile</th>
                <th>Gap</th>
                <th>Weight</th>
                <th>Weighted contribution</th>
              </tr>
            </thead>
            <tbody>
              {comparison.metrics.map((metric) => (
                <tr key={metric.feature}>
                  <th scope="row">
                    {metricName(metric.feature, metric.label)}
                  </th>
                  <td>{String(metric.reference_value)}</td>
                  <td>{String(metric.peer_value)}</td>
                  <td>{String(metric.reference_percentile)}</td>
                  <td>{String(metric.peer_percentile)}</td>
                  <td>{String(metric.gap)}</td>
                  <td>{String(metric.weight)}</td>
                  <td>{String(metric.contribution)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
