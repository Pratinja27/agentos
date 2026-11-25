import { useEffect, useState } from "react";
import { api } from "../api";

const show = (value, suffix = "") => (value === null || value === undefined ? "—" : `${value}${suffix}`);

function Stat({ label, value, note }) {
  return (
    <div className="card p-5">
      <p className="text-sm text-ink/50">{label}</p>
      <p className="font-serif text-3xl mt-2">{value}</p>
      {note && <p className="text-xs text-ink/50 mt-1">{note}</p>}
    </div>
  );
}

export default function Metrics() {
  const [m, setM] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.metrics().then(setM).catch((err) => setError(err.message || "Could not load metrics."));
  }, []);

  if (error) return <p role="alert" className="text-red-700">{error}</p>;
  if (!m) return <p className="text-ink/60">Loading metrics...</p>;

  return (
    <div>
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-sage">Impact</p>
      <h2 className="font-serif text-4xl mt-2">Measured results</h2>
      <p className="max-w-2xl mt-3 text-ink/70 leading-7">
        Based on {m.goals} goal(s) over {m.engagement.active_days} active day(s). The demo goal is not counted.
        Small, self-tested samples should be reported as such.
      </p>

      <h3 className="font-serif text-2xl mt-8">Tasks</h3>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-3">
        <Stat label="Planned" value={m.tasks.planned} />
        <Stat label="Completed" value={m.tasks.completed} />
        <Stat label="Completion rate" value={show(m.tasks.completion_rate, "%")} />
        <Stat label="Hours completed" value={`${m.tasks.completed_hours}/${m.tasks.planned_hours}`} />
      </div>

      <h3 className="font-serif text-2xl mt-8">Time saved</h3>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-3">
        <Stat label="Goals measured" value={m.time_saved.goals_measured} note="Goals with a by-hand time entered" />
        <Stat label="Minutes saved" value={show(m.time_saved.minutes_saved_total, " min")} />
        <Stat label="Per goal" value={show(m.time_saved.avg_minutes_saved_per_goal, " min")} />
        <Stat label="Faster by" value={show(m.time_saved.percent_faster, "%")} />
      </div>
      <p className="text-xs text-ink/50 mt-2">{m.time_saved.method}</p>

      <h3 className="font-serif text-2xl mt-8">Planning and approvals</h3>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-3">
        <Stat label="Median plan time" value={show(m.planning.median_seconds?.toFixed(1), "s")} />
        <Stat label="Average plan score" value={show(m.planning.avg_score, "/10")} />
        <Stat label="Plans rewritten" value={show(m.planning.rewrite_rate, "%")} note={`${m.planning.plans_rewritten} of ${m.planning.plans}`} />
        <Stat label="Approval rate" value={show(m.approvals.approval_rate, "%")} note={`${m.approvals.pending} pending`} />
      </div>

      <h3 className="font-serif text-2xl mt-8">Engagement</h3>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-3">
        <Stat label="Active days" value={m.engagement.active_days} />
        <Stat label="Goals, last 7 days" value={m.engagement.goals_last_7_days} />
        <Stat label="Tasks done, last 7 days" value={m.engagement.tasks_completed_last_7_days} />
        <Stat label="First activity" value={show(m.engagement.first_activity)} />
      </div>
    </div>
  );
}