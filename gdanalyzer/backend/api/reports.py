"""Reports, Comparisons, and Export API Routes."""
from fastapi import APIRouter, HTTPException, Response, Query, Depends
from typing import Optional, List
import json
from backend.database import repository
from backend.api.auth import require_user
from backend.services.report_service import ReportService
from backend.services.scoring_service import ScoringService

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])

@router.get("")
def list_reports(user: dict = Depends(require_user)):
    reports = repository.list_all_reports(user["id"])
    return {"status": "success", "reports": reports, "count": len(reports)}

@router.get("/compare")
def compare_session_participants(session_id: int = Query(...), user: dict = Depends(require_user)):
    """Compares all participants from a specific GD session across speaking time,
    relevance, speech fluency, and overall score."""
    sess = repository.get_session(session_id, user["id"])
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found.")
    
    eval_res = repository.get_session_evaluation(session_id, user["id"])
    if not eval_res:
        raise HTTPException(status_code=404, detail="No evaluation results found for this session.")

    results = eval_res["results"]
    part_df = results.get("participation", [])
    scores = results.get("scores", {})
    indicators = results.get("indicators", {})

    comparison = []
    for spk, sc in scores.items():
        ind = indicators.get(spk, {})
        speech = ind.get("speech", {})
        comp_item = {
            "speaker": spk,
            "overall_score": sc.get("overall", 0.0),
            "relevance_score": sc.get("relevance", 0.0),
            "participation_score": sc.get("participation", 0.0),
            "structure_score": sc.get("structure", 0.0),
            "initiative_score": sc.get("initiative", 0.0),
            "speech_quality_score": sc.get("speech_quality", 0.0),
            "contribution_novelty_score": sc.get("novelty", 0.0),
            "wpm": speech.get("wpm"),
            "filler_count": speech.get("fillers", {}).get("count", 0),
            "speaking_seconds": speech.get("speaking_seconds", 0.0),
            "time_utilization_pct": speech.get("time", {}).get("utilization_pct") if speech.get("time") else None
        }
        comparison.append(comp_item)

    return {
        "status": "success",
        "session_id": session_id,
        "topic": sess["topic"],
        "comparison": comparison,
        "warnings": results.get("warnings", [])
    }

def _session_or_404(session_id: int, user_id: int):
    sess = repository.get_session(session_id, user_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found.")
    return sess


@router.get("/session/{session_id}")
def get_session_reports(session_id: int, user: dict = Depends(require_user)):
    """All stored participant reports for a session. An unevaluated session returns an empty list (not an error)."""
    sess = _session_or_404(session_id, user["id"])
    reports = [r for r in repository.list_all_reports(user["id"]) if r["session_id"] == session_id]
    return {
        "status": "success", "session_id": session_id,
        "topic": sess.get("topic"), "title": sess.get("title"),
        "evaluated": bool(reports), "reports": reports, "count": len(reports),
    }


def _export(session_id: int, kind: str, user_id: int):
    _session_or_404(session_id, user_id)
    eval_res = repository.get_session_evaluation(session_id, user_id)
    if not eval_res:
        raise HTTPException(status_code=404, detail="No evaluation results exist for this session yet.")
    results = eval_res["results"]
    base = f"GDAnalyzer_Report_Session_{session_id}"
    if kind == "csv":
        return Response(ReportService.generate_csv(results), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{base}.csv"'})
    if kind == "xlsx":
        try:
            xlsx_bytes = ReportService.generate_xlsx(results)
        except ImportError:
            raise HTTPException(status_code=501, detail="Excel export needs the 'openpyxl' package. Run: pip install openpyxl")
        return Response(xlsx_bytes,
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{base}.xlsx"'})
    try:
        return Response(ReportService.generate_pdf(results), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{base}.pdf"'})
    except Exception as exc:  # report generation must never leak a stack trace
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {exc}")


@router.get("/session/{session_id}/csv")
def export_session_csv(session_id: int, user: dict = Depends(require_user)):
    return _export(session_id, "csv", user["id"])


@router.get("/session/{session_id}/xlsx")
def export_session_xlsx(session_id: int, user: dict = Depends(require_user)):
    return _export(session_id, "xlsx", user["id"])


@router.get("/session/{session_id}/pdf")
def export_session_pdf(session_id: int, user: dict = Depends(require_user)):
    return _export(session_id, "pdf", user["id"])


@router.get("/{report_id}")
def get_report(report_id: int, user: dict = Depends(require_user)):
    rep = repository.get_report_by_id(report_id, user["id"])
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found.")
    return {"status": "success", "report": rep}

@router.get("/{report_id}/export/csv")
def export_csv(report_id: int, user: dict = Depends(require_user)):
    rep = repository.get_report_by_id(report_id, user["id"])
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found.")
    eval_res = repository.get_session_evaluation(rep["session_id"], user["id"])
    if not eval_res:
        raise HTTPException(status_code=404, detail="Underlying session evaluation result not found.")
    
    csv_bytes = ReportService.generate_csv(eval_res["results"])
    filename = f"GDAnalyzer_Report_Session_{rep['session_id']}.csv"
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/{report_id}/export/pdf")
def export_pdf(report_id: int, user: dict = Depends(require_user)):
    rep = repository.get_report_by_id(report_id, user["id"])
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found.")
    eval_res = repository.get_session_evaluation(rep["session_id"], user["id"])
    if not eval_res:
        raise HTTPException(status_code=404, detail="Underlying session evaluation result not found.")
    
    try:
        pdf_bytes = ReportService.generate_pdf(eval_res["results"])
        filename = f"GDAnalyzer_Report_Session_{rep['session_id']}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation error: {str(e)}")
