"""Dashboard Overview & Analytics API Routes.

Every number returned here is computed from stored sessions, participants and
evaluation reports. When there is not enough data the value is ``None`` (the UI
shows an empty state) – nothing is padded with placeholder figures.
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends

from backend.database import repository
from backend.api.auth import require_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


def _parse(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "")).replace(tzinfo=None)
    except ValueError:
        return None


def _mean(values: List[float]) -> Optional[float]:
    return round(sum(values) / len(values), 1) if values else None


def _pct_change(current: Optional[float], previous: Optional[float]) -> Optional[float]:
    """Percent change vs the previous window; None when it cannot be computed honestly."""
    if current is None or previous in (None, 0):
        return None
    return round((current - previous) / previous * 100, 1)


def _in_window(dt: Optional[datetime], start: datetime, end: datetime) -> bool:
    return dt is not None and start <= dt < end


def _completion_rate(sessions: List[Dict[str, Any]]) -> Optional[float]:
    if not sessions:
        return None
    done = sum(1 for s in sessions if s.get("status") == "completed")
    return round(done / len(sessions) * 100, 1)


@router.get("/overview")
def get_dashboard_overview(user: dict = Depends(require_user)):
    uid = user["id"]
    sessions = repository.list_sessions(user_id=uid)
    participants = repository.list_participants(uid)
    reports = repository.list_all_reports(uid)

    now = datetime.now()
    week_ago, two_weeks_ago = now - timedelta(days=7), now - timedelta(days=14)

    scored = [r for r in reports if r.get("overall_score") is not None]
    all_scores = [float(r["overall_score"]) for r in scored]

    # ---- KPIs -------------------------------------------------------
    total_sessions = len(sessions)
    total_participants = len(participants)
    completed = [s for s in sessions if s.get("status") == "completed"]
    avg_score = _mean(all_scores)
    completion_rate = _completion_rate(sessions)

    def win(items, key, start, end):
        return [i for i in items if _in_window(_parse(i.get(key)), start, end)]

    cur_s, prev_s = win(sessions, "created_at", week_ago, now), win(sessions, "created_at", two_weeks_ago, week_ago)
    cur_p, prev_p = win(participants, "created_at", week_ago, now), win(participants, "created_at", two_weeks_ago, week_ago)
    cur_r, prev_r = win(scored, "created_at", week_ago, now), win(scored, "created_at", two_weeks_ago, week_ago)

    trends = {
        "total_sessions": _pct_change(len(cur_s), len(prev_s)),
        "total_participants": _pct_change(len(cur_p), len(prev_p)),
        "average_score": _pct_change(_mean([float(r["overall_score"]) for r in cur_r]),
                                     _mean([float(r["overall_score"]) for r in prev_r])),
        "completion_rate": _pct_change(_completion_rate(cur_s), _completion_rate(prev_s)),
    }

    # ---- Last-7-days activity chart (real per-day aggregates) -------
    activity_chart = []
    for offset in range(6, -1, -1):
        day = (now - timedelta(days=offset)).date()
        d_start = datetime.combine(day, datetime.min.time())
        d_end = d_start + timedelta(days=1)
        day_sessions = win(sessions, "created_at", d_start, d_end)
        day_reports = win(scored, "created_at", d_start, d_end)
        speakers = {(r.get("session_id"), r.get("speaker_label")) for r in day_reports}
        activity_chart.append({
            "date": day.isoformat(),
            "day": day.strftime("%b %d"),
            "sessions": len(day_sessions),
            "participants": max(sum(int(s.get("participant_count") or 0) for s in day_sessions), len(speakers)),
            "evaluations": len({r.get("session_id") for r in day_reports}),
            "average_score": _mean([float(r["overall_score"]) for r in day_reports]),
        })

    # ---- Score distribution (0-100 scale, four bands) ---------------
    bands = [("90-100", 90, 101), ("70-89", 70, 90), ("50-69", 50, 70), ("Below 50", -1, 50)]
    total_scored = len(all_scores)
    performance_distribution = []
    for label, lo, hi in bands:
        count = sum(1 for sc in all_scores if lo <= sc < hi)
        performance_distribution.append({
            "range": label, "count": count,
            "percent": round(count / total_scored * 100) if total_scored else 0,
        })

    # ---- AI insights derived from real results ----------------------
    insights: List[Dict[str, str]] = []
    if scored:
        by_speaker: Dict[str, List[float]] = {}
        for r in scored:
            by_speaker.setdefault(r.get("speaker_label") or "Unknown", []).append(float(r["overall_score"]))
        ranked = sorted(((n, sum(v) / len(v)) for n, v in by_speaker.items()), key=lambda x: -x[1])
        insights.append({"kind": "top", "title": "Top performer",
                         "text": f"{ranked[0][0]} has the highest average overall score ({ranked[0][1]:.1f}/100)."})
        parts = [float(r["participation_score"]) for r in scored if r.get("participation_score") is not None]
        if parts and (max(parts) - min(parts)) >= 25:
            insights.append({"kind": "suggestion", "title": "Participation balance",
                             "text": f"Participation scores range from {min(parts):.0f} to {max(parts):.0f}. "
                                     "Consider giving quieter participants more speaking opportunities."})
        if trends["average_score"] is not None:
            direction = "up" if trends["average_score"] >= 0 else "down"
            insights.append({"kind": "trend", "title": "Score trend",
                             "text": f"Average score is {direction} {abs(trends['average_score'])}% versus the previous 7 days."})

    return {
        "status": "success",
        "kpis": {
            "total_sessions": total_sessions,
            "total_participants": total_participants,
            "completed_evaluations": len(completed),
            "average_performance_score": avg_score,
            "completion_rate": completion_rate,
        },
        "trends": trends,
        "activity_chart": activity_chart,
        "performance_distribution": performance_distribution,
        "recent_sessions": sessions[:5],
        "insights": insights,
        "quick_stats": {
            "active_now": sum(1 for s in sessions if s.get("status") == "active"),
            "scheduled_upcoming": sum(1 for s in sessions if s.get("status") == "scheduled"),
        },
    }


@router.get("/activity")
def get_dashboard_activity(user: dict = Depends(require_user)):
    reports = repository.list_all_reports(user["id"])
    return {"status": "success", "recent_evaluations": reports[:10]}
