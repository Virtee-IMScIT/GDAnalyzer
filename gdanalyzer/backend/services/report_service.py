"""Report generation & Export Service (CSV & PDF)."""
import pandas as pd
from typing import Dict, Any
import io
from modules import report

class ReportService:
    @staticmethod
    def _prepare_result(analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        res = dict(analysis_result)
        if isinstance(res.get("participation"), list):
            res["participation"] = pd.DataFrame(res["participation"])
        return res

    @staticmethod
    def generate_csv(analysis_result: Dict[str, Any]) -> bytes:
        """Converts complete analysis result into transparent, multi-section CSV export."""
        res = ReportService._prepare_result(analysis_result)
        return report.to_csv_bytes(res)

    @staticmethod
    def generate_pdf(analysis_result: Dict[str, Any]) -> bytes:
        """Converts complete analysis result into a formatted PDF document using fpdf2."""
        res = ReportService._prepare_result(analysis_result)
        return report.to_pdf_bytes(res)


    @staticmethod
    def generate_xlsx(analysis_result: Dict[str, Any]) -> bytes:
        """Excel workbook built from the same stored evaluation frames as the CSV/PDF exports."""
        res = ReportService._prepare_result(analysis_result)
        sheets = [
            ("Participation", report.participation_frame(res)),
            ("Scores", report.scores_frame(res)),
            ("Speech Quality", report.speech_frame(res)),
            ("Content", report.content_frame(res)),
            ("Text Tone", report.tone_frame(res)),
            ("Visual", report.visual_frame(res)),
            ("Feedback", report.feedback_frame(res)),
            ("Turns", report.turns_frame(res)),
        ]
        notes = pd.DataFrame({"Notes": [report.DISCLAIMER] + list(report.METHOD_NOTES)})
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as xw:
            wrote = False
            for name, frame in sheets:
                if frame is not None and not frame.empty:
                    frame.round(2).to_excel(xw, sheet_name=name, index=False)
                    wrote = True
            if not wrote:
                pd.DataFrame({"Info": ["No evaluation data available."]}).to_excel(xw, sheet_name="Summary", index=False)
            notes.to_excel(xw, sheet_name="Limitations", index=False)
        return buf.getvalue()
