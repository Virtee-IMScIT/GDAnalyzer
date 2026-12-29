"""Visual Analysis Service for Facial Expressions & Gestures."""
from typing import Dict, Any, Optional
import config
from modules import visual_analysis, features

class VisualService:
    @staticmethod
    def get_capabilities() -> Dict[str, Any]:
        """Returns the hardware/library availability of visual modules."""
        avail = visual_analysis.availability()
        status_list = features.feature_status()
        return {
            "capabilities": avail,
            "feature_status": [{"feature": f, "status": s, "note": n} for f, s, n in status_list],
            "disclaimer": visual_analysis.VISUAL_DISCLAIMER,
            "note": visual_analysis.VIDEO_VIEW_NOTE
        }

    @staticmethod
    def analyze_video_file(file_path: str, interval: Optional[float] = None) -> Dict[str, Any]:
        """Samples frames and evaluates face visibility, camera-facing indicators,
        and movement events."""
        if not visual_analysis.availability().get("opencv"):
            return {
                "status": "unavailable",
                "message": "OpenCV (cv2) is not installed on this system. Visual analysis requires opencv-python-headless.",
                "capabilities": visual_analysis.availability()
            }
        return visual_analysis.analyze_video(file_path, interval=interval)
