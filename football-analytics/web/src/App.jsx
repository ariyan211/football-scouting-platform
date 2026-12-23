import { useEffect, useMemo, useRef, useState } from "react";
import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
} from "recharts";

const POSITIONS = [
  { id: "All", label: "All" },
  { id: "FW", label: "Forwards" },
  { id: "MF", label: "Midfielders" },
  { id: "DF", label: "Defenders" },
];
const VIEWS = [
  { id: "All", label: "All" },
  { id: "under", label: "Undervalued" },
  { id: "over", label: "Overvalued" },
];
const POSITION_NAME = { FW: "Forward", MF: "Midfielder", DF: "Defender" };
const SORTS = [
  { id: "score", label: "Performance score", key: "performanceScore", dir: -1 },
  { id: "value", label: "Market value", key: "marketValueEur", dir: -1 },
  { id: "age", label: "Age (youngest first)", key: "age", dir: 1 },
  { id: "under", label: "Most undervalued first", key: "valueRatio", dir: -1 },
  { id: "over", label: "Most overvalued first", key: "valueRatio", dir: 1 },
];
const SHORT_LABEL = {
  xg_p90: "xG",
  goals_p90: "Goals",
  xa_p90: "xA",
  assists_p90: "Assists",
  threat_p90: "Threat",
  creativity_p90: "Creativity",
  tackles_p90: "Tackles",
  recoveries_p90: "Recoveries",
  cbi_p90: "Clear/Block/Int",
};
const PAGE_SIZE = 50;
const LOW_MINUTES = 900;
const UNDER_RATIO = 1.5; // model estimate at least 50% above market value
const OVER_RATIO = 0.67; // model estimate at least a third below market value

function formatValue(eur) {
  if (eur >= 1e6) return `€${(eur / 1e6).toFixed(eur >= 1e7 ? 0 : 1)}m`;
  return `€${Math.round(eur / 1e3)}k`;
}

function valueSentence(p) {
  if (p.valueRatio >= 2)
    return `The model's estimate is about ${p.valueRatio.toFixed(1)} times his market value, so he may be undervalued.`;
  if (p.valueRatio >= UNDER_RATIO)
    return `The model's estimate is about ${Math.round((p.valueRatio - 1) * 100)}% above his market value, so he may be undervalued.`;
  if (p.valueRatio <= OVER_RATIO)
    return `The model's estimate is about ${Math.round((1 - p.valueRatio) * 100)}% below his market value, so he may be overvalued.`;
  return "The model's estimate is close to his market value, or the gap is within the model's usual error.";
}

export default function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [query, setQuery] = useState("");
  const [position, setPosition] = useState("All");
  const [view, setView] = useState("All");
  const [club, setClub] = useState("All");
  const [maxAge, setMaxAge] = useState(40);
  const [hideLow, setHideLow] = useState(true);
  const [sortBy, setSortBy] = useState("score");
  const [selectedId, setSelectedId] = useState(null);
  const [limit, setLimit] = useState(PAGE_SIZE);
  const profileRef = useRef(null);

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}players.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`players.json not found (status ${r.status})`);
        return r.json();
      })
      .then((json) => {
        setData(json);
        const best = json.players
          .filter((p) => !p.lowMinutes)
          .sort((a, b) => b.performanceScore - a.performanceScore)[0];
        setSelectedId(best?.id ?? null);
      })
      .catch((e) => setError(e.message));
  }, []);

  const byId = useMemo(() => (data ? new Map(data.players.map((p) => [p.id, p])) : new Map()), [data]);

  const clubs = useMemo(
    () => (data ? [...new Set(data.players.map((p) => p.squad))].sort() : []),
    [data]
  );

  const filtered = useMemo(() => {
    if (!data) return [];
    const q = query.trim().toLowerCase();
    const rows = data.players.filter(
      (p) =>
        (position === "All" || p.position === position) &&
        (club === "All" || p.squad === club) &&
        (view === "All" ||
          (view === "under" && p.valueRatio >= UNDER_RATIO) ||
          (view === "over" && p.valueRatio <= OVER_RATIO)) &&
        (p.age === null || p.age <= maxAge) &&
        (!hideLow || !p.lowMinutes) &&
        (!q || p.player.toLowerCase().includes(q) || p.squad.toLowerCase().includes(q))
    );
    const s = SORTS.find((x) => x.id === sortBy);
    return rows.sort((a, b) => s.dir * ((a[s.key] ?? 0) - (b[s.key] ?? 0)));
  }, [data, query, position, view, club, maxAge, hideLow, sortBy]);

  useEffect(() => setLimit(PAGE_SIZE), [query, position, view, club, maxAge, hideLow, sortBy]);

  const selected = byId.get(selectedId) ?? null;

  function choose(id) {
    setSelectedId(id);
    if (window.innerWidth < 900) profileRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  if (error)
    return (
      <main className="shell">
        <h1>Premier League scouting board</h1>
        <p className="notice">
          Could not load the player data: {error}. Run <code>python analyze.py</code> in the project folder,
          then restart this site.
        </p>
      </main>
    );
  if (!data)
    return (
      <main className="shell">
        <p className="notice">Loading players…</p>
      </main>
    );

  return (
    <main className="shell">
      <header className="top">
        <h1>Premier League scouting board</h1>
        <p>
          Seasons {data.season}. Percentiles compare each player with others in the same position, so a
          defender is never ranked against a striker.
        </p>
        <p>
          Value estimates come from a model fitted to these players. Its typical error is about{" "}
          {data.model.typicalErrorPct}%, so treat a gap as a reason to look closer, not a verdict.
        </p>
      </header>

      <div className="layout">
        <section aria-label="Players">
          <div className="filters">
            <label className="field grow">
              <span>Search players or clubs</span>
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g. Saka, Arsenal"
              />
            </label>

            <div className="field">
              <span>Position</span>
              <div className="segments" role="group" aria-label="Position">
                {POSITIONS.map((p) => (
                  <button
                    key={p.id}
                    className={position === p.id ? "seg on" : "seg"}
                    aria-pressed={position === p.id}
                    onClick={() => setPosition(p.id)}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="field">
              <span>Value check</span>
              <div className="segments" role="group" aria-label="Value check">
                {VIEWS.map((v) => (
                  <button
                    key={v.id}
                    className={view === v.id ? "seg on" : "seg"}
                    aria-pressed={view === v.id}
                    onClick={() => setView(v.id)}
                  >
                    {v.label}
                  </button>
                ))}
              </div>
            </div>

            <label className="field">
              <span>Club</span>
              <select value={club} onChange={(e) => setClub(e.target.value)}>
                <option value="All">All clubs</option>
                {clubs.map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </label>

            <label className="field">
              <span>Sort by</span>
              <select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
                {SORTS.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </select>
            </label>

            <label className="field">
              <span>Maximum age: {maxAge}</span>
              <input
                type="range"
                min="17"
                max="40"
                value={maxAge}
                onChange={(e) => setMaxAge(Number(e.target.value))}
              />
            </label>

            <label className="check">
              <input type="checkbox" checked={hideLow} onChange={(e) => setHideLow(e.target.checked)} />
              Hide players under {LOW_MINUTES} minutes
            </label>
          </div>

          <p className="count">
            {filtered.length} player{filtered.length === 1 ? "" : "s"}
            {view === "under" && " whose model estimate is at least 50% above market value"}
            {view === "over" && " whose model estimate is at least a third below market value"}
          </p>

          {filtered.length === 0 ? (
            <p className="notice">No players match these filters. Clear a filter or raise the maximum age.</p>
          ) : (
            <ul className="list">
              {filtered.slice(0, limit).map((p) => (
                <li key={p.id}>
                  <button
                    className={p.id === selectedId ? "row on" : "row"}
                    aria-current={p.id === selectedId}
                    onClick={() => choose(p.id)}
                  >
                    <span className="who">
                      <strong>{p.player}</strong>
                      <small>
                        {p.squad}, {POSITION_NAME[p.position]}, age {p.age ?? "unknown"}
                      </small>
                    </span>
                    <span className="score" title="Performance score (0-100)">
                      <span className="bar">
                        <i style={{ width: `${p.performanceScore}%` }} />
                      </span>
                      <b>{Math.round(p.performanceScore)}</b>
                    </span>
                    <span className="val">
                      {formatValue(p.marketValueEur)}
                      <small>model {formatValue(p.predictedValueEur)}</small>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          {filtered.length > limit && (
            <button className="more" onClick={() => setLimit(limit + PAGE_SIZE)}>
              Show {Math.min(PAGE_SIZE, filtered.length - limit)} more
            </button>
          )}
        </section>

        <aside className="profile" ref={profileRef} aria-label="Player profile">
          {selected ? (
            <Profile p={selected} byId={byId} onSelect={choose} />
          ) : (
            <p className="notice">Select a player to see their profile.</p>
          )}
        </aside>
      </div>
    </main>
  );
}

function Profile({ p, byId, onSelect }) {
  const chartData = p.radar.map((m) => ({ label: SHORT_LABEL[m.metric] ?? m.label, percentile: m.percentile }));
  const top = Math.max(p.marketValueEur, p.predictedValueEur);
  const similar = p.similar.map((id) => byId.get(id)).filter(Boolean);
  return (
    <div className="card">
      <div className="pitch">
        <svg className="markings" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <line x1="0" y1="50" x2="100" y2="50" />
          <circle cx="50" cy="50" r="22" />
          <circle cx="50" cy="50" r="1.2" />
        </svg>
        <div className="head">
          <h2>{p.player}</h2>
          <p>
            {p.squad}, {POSITION_NAME[p.position]}
          </p>
        </div>
        <div className="chart" role="img" aria-label={`Radar chart of ${p.player}'s percentiles within position`}>
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={chartData} outerRadius="68%">
              <PolarGrid stroke="rgba(255,255,255,0.38)" />
              <PolarAngleAxis dataKey="label" tick={{ fill: "#F3F6F2", fontSize: 13 }} />
              <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
              <Radar dataKey="percentile" stroke="#F3F6F2" strokeWidth={2} fill="#F3F6F2" fillOpacity={0.3} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <dl className="facts">
        <div>
          <dt>Market value</dt>
          <dd>{formatValue(p.marketValueEur)}</dd>
        </div>
        <div>
          <dt>Performance score</dt>
          <dd>{Math.round(p.performanceScore)} of 100</dd>
        </div>
        <div>
          <dt>Age</dt>
          <dd>{p.age ?? "unknown"}</dd>
        </div>
        <div>
          <dt>Minutes played</dt>
          <dd>{p.minutes.toLocaleString()}</dd>
        </div>
      </dl>

      {p.lowMinutes && (
        <p className="warn">
          Limited minutes ({p.minutes}). Per-90 numbers from few matches can look better or worse than they
          really are.
        </p>
      )}

      <section className="section" aria-label="Value check">
        <h3>Value check</h3>
        <div className="vbars">
          <div className="vrow">
            <span>Market value</span>
            <span className="vtrack">
              <i className="market" style={{ width: `${(p.marketValueEur / top) * 100}%` }} />
            </span>
            <b>{formatValue(p.marketValueEur)}</b>
          </div>
          <div className="vrow">
            <span>Model estimate</span>
            <span className="vtrack">
              <i className="model" style={{ width: `${(p.predictedValueEur / top) * 100}%` }} />
            </span>
            <b>{formatValue(p.predictedValueEur)}</b>
          </div>
        </div>
        <p className="valnote">{valueSentence(p)}</p>
        <p className="valnote muted">
          The model sees age, minutes, position and per-90 stats. It cannot see injuries, contract length,
          hype or potential.
        </p>
      </section>

      {similar.length > 0 && (
        <section className="section" aria-label="Similar players">
          <h3>Similar players</h3>
          <ul className="similar">
            {similar.map((s) => (
              <li key={s.id}>
                <button onClick={() => onSelect(s.id)}>
                  <span>
                    <strong>{s.player}</strong>
                    <small>{s.squad}</small>
                  </span>
                  <b>{Math.round(s.performanceScore)}</b>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <table className="metrics">
        <thead>
          <tr>
            <th scope="col">Metric</th>
            <th scope="col">Per 90</th>
            <th scope="col">Percentile</th>
          </tr>
        </thead>
        <tbody>
          {p.radar.map((m) => (
            <tr key={m.metric}>
              <th scope="row">{m.label}</th>
              <td>{m.per90.toFixed(2)}</td>
              <td>{Math.round(m.percentile)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
