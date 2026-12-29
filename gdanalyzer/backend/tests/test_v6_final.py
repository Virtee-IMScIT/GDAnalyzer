"""v6 final pass: unlabelled speech is never scored as a participant, core works with every optional package
unavailable, default score weights are protected, and the repository ships no secrets, recordings or model files."""
import re
import sys

import pytest

import config
from modules import pipeline, report, scoring
from modules import speaker_analysis as sa
from modules import visual_analysis as va
from tests.test_app_workflow import box, button, go, new_app, texts


def seg(start, end, speaker, text):
    return {"start": start, "end": end, "speaker": speaker, "text": text, "timing": "measured"}


# ------------------------------------------- unlabelled speech is not a participant
def test_unlabelled_bucket_gets_no_participant_level_scores(embedder):
    res = pipeline.run_analysis([seg(0, 30, "", "AI will change many jobs because automation grows quickly in factories")],
                                "AI and jobs", embedder)
    sc = res["scores"][config.UNKNOWN_SPEAKER]
    assert all(sc[d] is None for d in scoring.DIMENSIONS) and sc["overall"] is None
    assert report.scores_frame(res)["overall_practice_score"].isna().all()
    assert report.content_frame(res)["relevance_score"].isna().all()
    # its measurements remain visible, attributed to the bucket, and per-turn relevance is still reported
    assert res["indicators"][config.UNKNOWN_SPEAKER]["speech"]["words"] > 0 and res["relevance_rows"]


def test_unlabelled_feedback_is_an_explanation_not_a_judgement(embedder):
    res = pipeline.run_analysis([seg(0, 30, "", "AI will change many jobs because automation grows quickly in factories")],
                                "AI and jobs", embedder)
    items = res["feedback"][config.UNKNOWN_SPEAKER]
    assert len(items) == 1 and items[0]["type"] == "info" and items[0]["evidence"]
    assert "not attributed to a participant" in items[0]["message"]


def test_labelled_speakers_still_scored_next_to_unlabelled_lines(embedder):
    segs = [seg(0, 20, "Asha", "AI will change jobs because automation grows and new jobs appear in industries"),
            seg(20, 40, "Ben", "However new jobs such as data roles will appear for example in healthcare"),
            seg(40, 60, "", "Some unattributed words about automation and jobs in the future of work today")]
    res = pipeline.run_analysis(segs, "AI and jobs", embedder)
    assert res["scores"]["Asha"]["overall"] is not None and res["scores"]["Ben"]["overall"] is not None
    assert res["scores"][config.UNKNOWN_SPEAKER]["overall"] is None
    assert res["known_shares"].keys() == {"Asha", "Ben"}


def test_dashboard_says_not_scored_for_unlabelled_speech():
    at = go(new_app(), "Analyze Discussion")
    [r for r in at.radio if r.label == "Input"][0].set_value("Paste labelled transcript").run()
    box(at, "I confirm").set_value(True).run()
    at.text_input[0].set_value("Will AI replace human jobs?")
    at.text_area[0].set_value("AI will change many jobs because automation grows and new roles appear in industries").run()
    button(at, "Load transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    go(at, "Participant Report")
    assert not at.exception
    assert [m.value for m in at.metric if m.label == config.UNKNOWN_SPEAKER] == ["Not scored"]
    assert "Participant comparison unavailable" in texts(at)


# ------------------------------------------------------ prepared transcript format
def test_prepared_transcript_speaker_a_b_format():
    segs = sa.parse_labelled_transcript("[00:00] Speaker A: First point about the topic today\n"
                                        "[00:20] Speaker B: A different point about the topic")
    assert [s["speaker"] for s in segs] == ["Speaker A", "Speaker B"]
    assert segs[0]["end"] == 20 and all(s["timing"] == "estimated" for s in segs)


def test_anonymous_diarization_labels_are_never_converted_to_names():
    segs = [{"start": 0, "end": 10, "text": "x", "speaker": "?"}, {"start": 10, "end": 20, "text": "y", "speaker": "?"}]
    out = sa.assign_speakers_from_diarization(segs, [(0, 10, "Speaker 1"), (10, 20, "Speaker 2")])
    assert [s["speaker"] for s in out] == ["Speaker 1", "Speaker 2"]


def test_diarization_unavailable_is_a_friendly_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "pyannote", None)
    monkeypatch.setitem(sys.modules, "pyannote.audio", None)
    with pytest.raises(RuntimeError, match="not installed"):
        sa.run_pyannote_diarization("x.wav", "token")


# ------------------------------------------------------------ score protection
def test_default_weights_are_protected():
    assert config.SCORE_WEIGHTS["relevance"] == 0.40 and config.SCORE_WEIGHTS["participation"] == 0.30
    assert config.SCORE_WEIGHTS["structure"] == 0.20 and config.SCORE_WEIGHTS["initiative"] == 0.10
    assert config.SCORE_WEIGHTS["speech_quality"] == 0 and config.SCORE_WEIGHTS["novelty"] == 0
    assert config.DEFAULT_SLOT_SECONDS == 120


def test_visual_indicators_cannot_change_the_score(segments, embedder):
    face = {"t": 0.0, "luma": 128, "faces": 1, "frontal": True, "face": (.5, .5, .2, .2)}
    dark = {"t": 0.0, "luma": 5, "faces": 0, "frontal": False, "face": None}
    mk = lambda s: {"status": "ok", "interval": 1.0, "warnings": [], "samples": [dict(s, t=float(i)) for i in range(20)]}
    base = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder)
    for sample in (face, dark):
        res = pipeline.run_analysis(segments, "Will AI replace human jobs?", embedder, visual_raw=mk(sample))
        assert res["scores"] == base["scores"]


# --------------------------------------- core works with every optional package gone
def test_core_workflow_with_all_optional_packages_unavailable(monkeypatch):
    for name in ("cv2", "mediapipe", "deepface", "pyannote", "pyannote.audio"):
        monkeypatch.setitem(sys.modules, name, None)
    at = go(new_app(), "Home")
    assert not at.exception
    table = {row["Feature"]: row["Status"] for row in at.dataframe[0].value.to_dict("records")}
    assert "Optional" in table["Speaker diarization (pyannote)"]
    assert any("Optional" in v for k, v in table.items() if k.startswith("Video"))
    at = go(at, "Analyze Discussion")
    button(at, "Load demo transcript").click().run()
    box(at, "Use keyword").set_value(True).run()
    button(at, "Run analysis").click().run()
    assert not at.exception and not at.error
    go(at, "Participant Report")
    assert not at.exception and len(at.get("download_button")) == 2
    assert isinstance(va.availability(), dict)                          # availability() itself must not raise


# ------------------------------------------------------- security / privacy hygiene
def _repo_files():
    for p in config.BASE_DIR.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts:
            yield p


def test_no_recordings_databases_models_or_env_files_in_repo():
    banned = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm", ".mp4", ".db", ".sqlite", ".task", ".tflite",
              ".onnx", ".pt", ".bin", ".safetensors", ".env"}
    offenders = [str(p) for p in _repo_files() if p.suffix.lower() in banned or p.name == ".env"]
    assert offenders == []


def test_no_secrets_in_repo_text():
    patterns = [r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"hf_[A-Za-z0-9]{30,}", r"AIza[0-9A-Za-z_\-]{30,}",
                r"(?i)(api[_-]?key|secret|password|token)\s*=\s*['\"][^'\"]{8,}['\"]"]
    for p in _repo_files():
        if p.suffix.lower() in {".py", ".md", ".txt", ".csv", ".json", ".toml", ".cfg", ".ini"} or p.name == ".gitignore":
            text = p.read_text(encoding="utf-8", errors="ignore")
            for pat in patterns:
                assert not re.search(pat, text), f"possible secret in {p}"


def test_gitignore_protects_media_models_env_and_history():
    ignore = (config.BASE_DIR / ".gitignore").read_text()
    for entry in (".env", "*.db", "models/", "*.wav", "*.mp3", "*.mp4", "venv/", ".venv/"):
        assert entry in ignore, entry
