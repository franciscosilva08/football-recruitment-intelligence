export type Group = "MID" | "DEF" | "FWD";
export type Provider = "standard" | "mock" | "ollama" | "openai";
export type Weights = Record<string, number>;
export interface Player {
  spell_id: string;
  player_id: number;
  team_id: number;
  player_name: string;
  team_name: string;
  age: number | null;
  minutes: number;
  position_group: Group | "GKP";
  scope: string;
  competition: string;
  season: string;
  season_id: number;
}
export interface Candidate extends Player {
  similarity: number;
  rank: number;
}
export interface Scenario {
  reference_id: string;
  candidate_scopes: string[];
  normalisation: "within_competition" | "pooled";
  peer_id: string | null;
  cohort_minimum: number;
  min_age: number;
  max_age: number;
  min_minutes: number;
  min_score: number;
  exclude_reference_club: boolean;
  club_ids: number[];
  top_k: number;
  strategy: string;
  weights: { feature: string; weight: number }[] | null;
}
export interface Snapshot {
  id: string;
  scenario: Scenario | null;
  label: string;
}
export interface Dataset {
  source: string;
  competition: string;
  season: string;
  run_id: string;
  age_reference_date: string | null;
  candidate_competitions: string[];
  normalisation: Scenario["normalisation"];
}
export interface Results {
  reference: Player;
  strategy: string;
  weights: Weights;
  cohort_size: number;
  eligible_count: number;
  candidate_coverage: {
    scope: string;
    competition: string;
    season: string;
    cohort_size: number;
    eligible_count: number;
  }[];
  incomplete_profiles: number;
  candidates: Candidate[];
  dataset: Dataset;
  elapsed_ms: number;
}
export interface Metric {
  feature: string;
  label: string;
  weight: number;
  reference_value: number;
  peer_value: number;
  reference_percentile: number;
  peer_percentile: number;
  gap: number;
  contribution: number;
}
export interface Comparison {
  reference: Player;
  peer: Player;
  similarity: number;
  rank: number | null;
  ineligibility: string[];
  cohort_size: number;
  strategy: string;
  metrics: Metric[];
  dataset: Dataset;
}
export interface Movement extends Player {
  before_rank: number | null;
  after_rank: number | null;
  rank_change: number | null;
  before_score: number | null;
  after_score: number | null;
  score_change: number | null;
  status: string;
  distance_changes: {
    feature: string;
    label: string;
    distance_change: number;
  }[];
}
export interface Sensitivity {
  before: Scenario;
  after: Scenario;
  before_weights: Weights;
  after_weights: Weights;
  before_eligible: number;
  after_eligible: number;
  entered: number;
  left: number;
  same_reference: boolean;
  same_cohort: boolean;
  rows: Movement[];
}
export interface Settings {
  provider: Provider;
  model: string;
  ollama_url: string;
}
export interface Catalog {
  dataset: Dataset;
  groups: Group[];
  cohort_thresholds: number[];
  clubs: { id: number; name: string }[];
  metrics: { feature: string; label: string; definition: string }[];
  positions: Record<
    Group,
    { features: string[]; strategies: Record<string, Weights> }
  >;
  limitations: string[];
  metric_groups: Record<string, string[]>;
  coverage: Coverage[];
}
export interface Coverage {
  scope: string;
  competition: string;
  season: string;
  season_id: number;
  provider: string;
  age_reference_date: string;
  matches: number;
  events: number;
  profiles: number;
  quarantined_team_matches: number;
  clubs: Catalog["clubs"];
}
export interface Usage {
  provider_requests: number;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  estimated_cloud_input_tokens: number;
  provider_ms: number;
}
export interface State {
  current: Snapshot;
  original: Snapshot;
  proposal: {
    id: string;
    base_id: string;
    scenario: Scenario;
    peer: Player | null;
    comparison: Sensitivity | null;
    results: Results;
  } | null;
  previous: Snapshot | null;
  recent: Snapshot[];
  results: Results | null;
  comparison: Comparison | null;
  sensitivity: Sensitivity | null;
  settings: Settings;
  provider_preferences?: Partial<Record<Provider, Settings>>;
  openai_totals?: { requests: number; estimated_cost_usd: number } | null;
  usage: Usage;
  messages: {
    id: string;
    role: string;
    content: string;
    kind?: Reply["kind"];
    snapshot_id?: string;
    provider?: Provider;
    evidence?: Reply["evidence"];
    trace?: Reply["trace"];
  }[];
}
export type ActiveState = State & {
  current: Snapshot & { scenario: Scenario };
  results: Results;
};
export interface Reply {
  kind: string;
  message: string;
  provider: Provider;
  tool_ms: number;
  elapsed_ms: number;
  usage: Usage;
  evidence: { id: string; tool: string; summary: string; data: unknown }[];
  trace: { tool: string; arguments: unknown; evidence_id: string }[];
}
export interface Status {
  ready: boolean;
  message: string;
  models?: string[];
  capabilities?: string[];
}
