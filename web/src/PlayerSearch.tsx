import React, { useEffect, useId, useRef, useState } from "react";
import { api } from "./api";
import type { Coverage, Player, Scenario } from "./types";

export const positions = { MID: "Midfielder", DEF: "Defender", FWD: "Forward", GKP: "Goalkeeper" };

type Option = { patch: Partial<Scenario>; added_scope?: string; minimum?: number };
type Eligibility = ({ status: "eligible" } & Option) | {
  status: "insufficient_minutes" | "incomplete_metrics" | "unsupported_position" | "incompatible_cohort" | "insufficient_sample";
  message: string;
  alternatives?: Option[];
};
type Profile = Player & { eligibility: Eligibility };
type Results = { total: number; matched_profiles: number; eligible_profiles: number; fallback: boolean; players: Profile[]; base_id: string };
export type SelectProfile = (patch: Partial<Scenario>, base: string) => Promise<void>;

function hasEligibility(data: Partial<Results> | null): data is Results {
  return data !== null && typeof data.base_id === "string" && typeof data.total === "number" &&
    typeof data.eligible_profiles === "number" && typeof data.matched_profiles === "number" &&
    Array.isArray(data.players) && data.players.every((player) => player?.eligibility?.status);
}

export function PlayerSearch({ label, selected, coverage, onSelect, disabled, role = "reference", triggerLabel = "Search players", compact = false }: {
  label: string; selected?: Player; coverage: Coverage[]; onSelect: SelectProfile;
  disabled?: boolean; role?: "reference" | "peer"; triggerLabel?: string; compact?: boolean;
}) {
  const [query, setQuery] = useState("");
  const [position, setPosition] = useState("");
  const [scope, setScope] = useState("");
  const [unavailable, setUnavailable] = useState(false);
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState(false);
  const [result, setResult] = useState<Results | null>(null);
  const [review, setReview] = useState<{ option: Option; name: string; base: string } | null>(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const dialog = useRef<HTMLDialogElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const apply = useRef<HTMLButtonElement>(null);
  const title = useId();
  const params = new URLSearchParams({ query, selection: role, include_unavailable: String(unavailable), offset: String(offset) });
  if (position) params.set("position", position);
  if (scope) params.set("scope", scope);
  const search = params.toString();

  useEffect(() => {
    if (!open) return;
    let active = true;
    setResult(null);
    setReview(null);
    setError("");
    const timer = setTimeout(() => {
      api.request<Partial<Results> | null>(`/players?${search}`).then((data) => {
        if (!active) return;
        if (!hasEligibility(data)) {
          setError("The local server did not return player eligibility. Restart the server, then reload this page.");
          return;
        }
        setResult(data);
        list.current?.scrollTo(0, 0);
      }).catch(() => {
        if (active) setError("Player profiles could not be loaded. Refresh the search to retry.");
      });
    }, 140);
    return () => { active = false; clearTimeout(timer); };
  }, [open, search, refresh]);

  useEffect(() => { if (review) apply.current?.focus(); }, [review]);

  async function choose(option: Option, base: string) {
    setSaving(true);
    setError("");
    try {
      await onSelect(option.patch, base);
      dialog.current?.close();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The player could not be selected. Review the search and try again.");
    } finally { setSaving(false); }
  }

  return (
    <div className={`player-search${compact ? " compact-search" : ""}`}>
      {!compact && <span className="search-label">{label}</span>}
      {selected && <div className="selected-player">
        <span className="avatar">{selected.player_name.slice(0, 1)}</span>
        <div><strong>{selected.player_name}</strong><small>{selected.team_name} · {selected.competition} {selected.season} · {positions[selected.position_group]}</small></div>
      </div>}
      <button className={compact ? "quiet" : "outline full"} disabled={disabled} aria-haspopup="dialog" onClick={() => {
        dialog.current?.showModal();
        input.current?.focus();
        setOpen(true);
      }}><span className="scout-icon search-icon" aria-hidden="true" />{triggerLabel}</button>
      <dialog ref={dialog} className="player-search-dialog" aria-labelledby={title} onClose={() => setOpen(false)}
        onCancel={(event) => { if (saving) event.preventDefault(); }}
        onKeyDown={(event) => {
          if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;
          const buttons = Array.from(list.current?.querySelectorAll<HTMLButtonElement>("button:not(:disabled)") ?? []);
          const index = buttons.indexOf(event.target as HTMLButtonElement);
          if (!buttons.length || (index === -1 && event.target !== input.current)) return;
          event.preventDefault();
          if (event.key === "ArrowUp" && index === 0) input.current?.focus();
          else buttons[index === -1 ? (event.key === "ArrowUp" ? buttons.length - 1 : 0) : Math.min(index + (event.key === "ArrowDown" ? 1 : -1), buttons.length - 1)]?.focus();
        }}>
        <div className="search-dialog-body">
          <div className="section-title"><h2 id={title}>{label}</h2><button className="quiet" disabled={saving} onClick={() => dialog.current?.close()}>Close search</button></div>
          <div className="search-input"><span className="scout-icon search-icon" aria-hidden="true" />
            <input ref={input} aria-label={`${label} search`} placeholder="Name or club" maxLength={100} value={query} onChange={(e) => { setQuery(e.target.value); setOffset(0); }} />
          </div>
          <div className="search-filters">
            <select aria-label="Search position" value={position} onChange={(e) => { setPosition(e.target.value); setOffset(0); }}>
              <option value="">All positions</option>
              {Object.entries(positions).map(([key, name]) => <option key={key} value={key}>{name}s</option>)}
            </select>
            <select aria-label="Search competition and season" value={scope} onChange={(e) => { setScope(e.target.value); setOffset(0); }}>
              <option value="">All competition-seasons</option>
              {coverage.map((entry) => <option key={entry.scope} value={entry.scope}>{entry.competition} {entry.season}</option>)}
            </select>
          </div>
          <label className="search-toggle"><input type="checkbox" checked={unavailable} onChange={(e) => { setUnavailable(e.target.checked); setOffset(0); }} /> Include unavailable profiles</label>
          <small role="status">{result ? `${result.eligible_profiles.toLocaleString()} eligible of ${result.matched_profiles.toLocaleString()} matching profiles${result.fallback ? " · Surname search, verify identity" : ""}` : error ? "Search unavailable" : "Searching historical profiles…"}</small>
          {error && <div className="search-error"><p role="alert" className="error">{error}</p>
            <button className="quiet" onClick={() => setRefresh((value) => value + 1)}>Refresh results</button></div>}
          {review && <div className="search-review" role="region" aria-label="Review analytical change">
            <strong>{review.name}</strong>
            {review.option.minimum && <p>Use a {review.option.minimum}-minute analytical cohort. The candidate minimum minutes stays as configured.</p>}
            {review.option.added_scope && <p>Add {review.option.added_scope} to the active candidate competitions.</p>}
            <button ref={apply} disabled={saving} onClick={() => void choose(review.option, review.base)}>Apply and select player</button>
            <button className="quiet" disabled={saving} onClick={() => { setReview(null); input.current?.focus(); }}>Cancel review</button>
          </div>}
          <div className="search-list" ref={list}>
            {result?.players.length === 0 && <p>No {unavailable ? "matching" : "eligible"} profiles. Try different filters{unavailable ? "." : " or include unavailable profiles to see why."}</p>}
            {result?.players.map((p) => {
              const info = p.eligibility;
              const identity = <><strong>{p.player_name}</strong><small>{p.team_name} · {p.competition} {p.season} · {positions[p.position_group]} · {p.minutes ?? 0} min</small></>;
              return <div key={p.spell_id} className="search-result">
                {info.status === "eligible" ? <button className="search-identity" disabled={saving} onClick={() => {
                  if (info.added_scope) setReview({ option: info, name: p.player_name, base: result.base_id });
                  else void choose(info, result.base_id);
                }}>{identity}</button> : <div className="search-unavailable">{identity}<small>{info.message}</small>
                  {info.alternatives?.map((option) => <button key={option.minimum} className="quiet" disabled={saving}
                    onClick={() => setReview({ option, name: p.player_name, base: result.base_id })}>Review {option.minimum}-minute cohort</button>)}
                </div>}
              </div>;
            })}
          </div>
          {result && result.total > 20 && <div className="actions search-pages">
            <button className="quiet" disabled={offset === 0} onClick={() => setOffset(offset - 20)}>Previous</button>
            <small>{offset + 1}–{Math.min(offset + 20, result.total)} of {result.total} profiles</small>
            <button className="quiet" disabled={offset + 20 >= result.total} onClick={() => setOffset(offset + 20)}>Next</button>
          </div>}
        </div>
      </dialog>
    </div>
  );
}
