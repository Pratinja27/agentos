import { useEffect, useState } from "react";
import { api } from "../api";

const empty = { title: "", description: "", deadline: "", hours_per_day: 4 };

function readError(err) {
  try {
    const detail = JSON.parse(err.message).detail;
    return typeof detail === "string" ? detail : "Please check the form and try again.";
  } catch {
    return err.message || "Something went wrong.";
  }
}

function doneCount(goal) {
  return goal.tasks.filter((task) => task.completed_at).length;
}

export default function Goals({ onChange }) {
  const [goals, setGoals] = useState([]);
  const [form, setForm] = useState(empty);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(null);
  const [error, setError] = useState("");
  const [manual, setManual] = useState("");

  // Reload goals. keepId keeps the same goal open; otherwise the current one (or newest) stays open.
  async function load(keepId) {
    const rows = await api.goals();
    setGoals(rows);
    setOpen((current) => rows.find((row) => row.id === (keepId ?? current?.id)) || rows[0] || null);
  }

  useEffect(() => {
    load().catch((err) => setError(readError(err)));
  }, []);

  useEffect(() => {
    setManual(open?.manual_minutes ?? "");
  }, [open?.id, open?.manual_minutes]);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const goal = await api.createGoal(form);
      setForm(empty);
      await load(goal.id);
      onChange?.();
    } catch (err) {
      setError(readError(err));
    } finally {
      setBusy(false);
    }
  }

  async function replan(id) {
    setBusy(true);
    setError("");
    try {
      const goal = await api.replan(id);
      await load(goal.id);
      onChange?.();
    } catch (err) {
      setError(readError(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleTask(task) {
    setError("");
    try {
      await api.setTaskDone(task.id, !task.completed_at);
      await load(open.id);
      onChange?.();
    } catch (err) {
      setError(readError(err));
    }
  }

  async function saveManual() {
    const value = manual === "" ? null : Number(manual);
    if (value !== null && !(value > 0)) {
      setError("Enter the minutes as a number greater than 0.");
      return;
    }
    setError("");
    try {
      await api.setBaseline(open.id, value);
      await load(open.id);
    } catch (err) {
      setError(readError(err));
    }
  }

  return (
    <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-sage">Planner intake</p>
        <h2 className="font-serif text-4xl mt-2">Give AgentOS a goal</h2>
        <form className="card p-6 mt-6 space-y-4" onSubmit={submit}>
          <input
            className="w-full border border-black/10 rounded-xl px-3 py-2 bg-white"
            placeholder="Prepare for exams while keeping gym and work"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
          <textarea
            className="w-full border border-black/10 rounded-xl px-3 py-2 bg-white min-h-24"
            placeholder="Constraints, deadlines, things that must not be dropped"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              type="date"
              className="border border-black/10 rounded-xl px-3 py-2 bg-white"
              value={form.deadline}
              onChange={(e) => setForm({ ...form, deadline: e.target.value })}
            />
            <input
              type="number"
              min="1"
              max="12"
              step="0.5"
              className="border border-black/10 rounded-xl px-3 py-2 bg-white"
              value={form.hours_per_day}
              onChange={(e) => setForm({ ...form, hours_per_day: Number(e.target.value) })}
            />
          </div>
          <button disabled={busy} className="bg-clay text-white rounded-xl px-4 py-2 disabled:opacity-60">
            {busy ? "Agents working..." : "Run the six agents"}
          </button>
          {error && (
            <p role="alert" className="text-sm text-red-700">
              {error}
            </p>
          )}
        </form>
        <div className="mt-6 space-y-2">
          {goals.map((goal) => (
            <button
              key={goal.id}
              onClick={() => setOpen(goal)}
              className={`card w-full text-left p-4 ${open?.id === goal.id ? "ring-2 ring-clay" : ""}`}
            >
              <p className="font-medium">{goal.title}</p>
              <p className="text-sm text-ink/60">
                {goal.status} · {doneCount(goal)}/{goal.tasks.length} tasks done
              </p>
            </button>
          ))}
        </div>
      </div>
      {open && (
        <div className="card p-6">
          <div className="flex justify-between gap-3">
            <h3 className="font-serif text-2xl">{open.title}</h3>
            <button
              onClick={() => replan(open.id)}
              disabled={busy}
              className="text-sm border border-black/15 rounded-lg px-3 py-1 h-fit disabled:opacity-50"
            >
              {busy ? "Working..." : "Replan"}
            </button>
          </div>
          <p className="text-sm text-ink/60 mt-2">{open.description || "No extra notes."}</p>
          <p className="font-mono text-xs mt-3">
            {doneCount(open)}/{open.tasks.length} tasks done
            {open.run?.duration_ms ? ` · planned in ${(open.run.duration_ms / 1000).toFixed(1)}s` : ""}
            {open.is_demo ? " · demo goal (not counted in metrics)" : ""}
          </p>
          <div className="mt-4 rounded-xl border border-black/10 bg-white p-3">
            <label htmlFor="manual-minutes" className="text-sm font-medium">
              How long would planning this by hand take? (minutes)
            </label>
            <p className="text-xs text-ink/60 mt-1">
              Time yourself planning it on paper first, then enter it here. It feeds the "time saved" number.
            </p>
            <div className="flex gap-2 mt-2">
              <input
                id="manual-minutes"
                type="number"
                min="1"
                max="1000"
                className="w-28 border border-black/10 rounded-lg px-3 py-1"
                value={manual}
                onChange={(e) => setManual(e.target.value)}
              />
              <button onClick={saveManual} className="text-sm border border-black/15 rounded-lg px-3 py-1">
                Save
              </button>
            </div>
          </div>
          <div className="mt-5 space-y-3">
            {open.tasks.map((task) => (
              <div key={task.id} className="border-b border-black/5 pb-3 flex gap-3">
                <input
                  type="checkbox"
                  className="mt-1 h-4 w-4 accent-clay"
                  checked={Boolean(task.completed_at)}
                  onChange={() => toggleTask(task)}
                  aria-label={`Mark "${task.title}" done`}
                />
                <div>
                  <p className={`font-medium ${task.completed_at ? "line-through text-ink/40" : ""}`}>{task.title}</p>
                  <p className="text-sm text-ink/60">{task.details}</p>
                  <p className="font-mono text-xs mt-1">
                    {task.priority} · {task.estimate_hours}h
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}