import statistics
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import AgentRun, Approval, Goal, Task

# Minutes added to the AgentOS side of the time comparison for typing the goal
# and reviewing the plan, so the "time saved" figure stays conservative.
OVERHEAD_MIN = 2.0


def _pct(part: int, whole: int):
    return round(100 * part / whole, 1) if whole else None


def compute_metrics(db: Session) -> dict:
    # Demo data never counts toward the numbers.
    goals = db.query(Goal).filter(Goal.is_demo.is_not(True)).all()
    ids = [g.id for g in goals]
    tasks = db.query(Task).filter(Task.goal_id.in_(ids)).all() if ids else []
    runs = db.query(AgentRun).filter(AgentRun.goal_id.in_(ids)).all() if ids else []
    approvals = db.query(Approval).filter(Approval.goal_id.in_(ids)).all() if ids else []

    done = [t for t in tasks if t.completed_at]
    week_ago = datetime.utcnow() - timedelta(days=7)

    # Tasks
    task_stats = {
        "planned": len(tasks),
        "completed": len(done),
        "completion_rate": _pct(len(done), len(tasks)),
        "planned_hours": round(sum(t.estimate_hours for t in tasks), 1),
        "completed_hours": round(sum(t.estimate_hours for t in done), 1),
    }

    # Planning speed and quality
    seconds = [r.duration_ms / 1000 for r in runs if r.duration_ms and r.duration_ms > 0]
    scores = [r.evaluation_score for r in runs]
    rewritten = sum(1 for r in runs if r.replanned)
    planning = {
        "plans": len(runs),
        "median_seconds": round(statistics.median(seconds), 3) if seconds else None,
        "slowest_seconds": round(max(seconds), 3) if seconds else None,
        "avg_score": round(sum(scores) / len(scores), 1) if scores else None,
        "plans_rewritten": rewritten,
        "rewrite_rate": _pct(rewritten, len(runs)),
    }

    # Approvals
    approved = sum(1 for a in approvals if a.status == "approved")
    rejected = sum(1 for a in approvals if a.status == "rejected")
    pending = sum(1 for a in approvals if a.status == "pending")
    approval_stats = {
        "approved": approved,
        "rejected": rejected,
        "pending": pending,
        "approval_rate": _pct(approved, approved + rejected),
    }

    # Time saved: only goals where a manual-planning time was entered.
    run_by_goal = {r.goal_id: r for r in runs}
    manual_total = agentos_total = 0.0
    measured = 0
    for g in goals:
        run = run_by_goal.get(g.id)
        if g.manual_minutes and run and run.duration_ms:
            manual_total += g.manual_minutes
            agentos_total += run.duration_ms / 60000 + OVERHEAD_MIN
            measured += 1
    saved = manual_total - agentos_total
    time_saved = {
        "goals_measured": measured,
        "manual_minutes_total": round(manual_total, 1),
        "agentos_minutes_total": round(agentos_total, 1),
        "minutes_saved_total": round(saved, 1) if measured else None,
        "avg_minutes_saved_per_goal": round(saved / measured, 1) if measured else None,
        "percent_faster": round(100 * saved / manual_total, 1) if manual_total else None,
        "method": (
            f"AgentOS time = plan generation time + {OVERHEAD_MIN:g} min allowance for "
            "typing the goal and reviewing the plan. Manual time is self-reported."
        ),
    }

    # Engagement, worked out from existing timestamps.
    days = {g.created_at.date() for g in goals} | {t.completed_at.date() for t in done}
    engagement = {
        "active_days": len(days),
        "first_activity": min(days).isoformat() if days else None,
        "last_activity": max(days).isoformat() if days else None,
        "goals_last_7_days": sum(1 for g in goals if g.created_at >= week_ago),
        "tasks_completed_last_7_days": sum(1 for t in done if t.completed_at >= week_ago),
    }

    return {
        "goals": len(goals),
        "tasks": task_stats,
        "planning": planning,
        "approvals": approval_stats,
        "time_saved": time_saved,
        "engagement": engagement,
    }