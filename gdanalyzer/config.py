"""Central configuration for the AI-Based Group Discussion Evaluation System.

Everything you might want to tune lives here: scoring weights, relevance
thresholds, model names and upload limits. Edit this file; no other code
needs to change.
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------- uploads
ALLOWED_EXTENSIONS = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm", ".mp4")
MAX_UPLOAD_MB = 200

# ---------------------------------------------------------- transcription
WHISPER_MODEL_SIZE = "base"      # tiny | base | small | medium (bigger = slower, usually more accurate)
WHISPER_DEVICE = "cpu"           # "cuda" if you have an NVIDIA GPU
WHISPER_COMPUTE_TYPE = "int8"    # "float16" on GPU

# ------------------------------------------------------ speaker handling
UNKNOWN_SPEAKER = "Unlabelled speaker"
MERGE_GAP_SECONDS = 2.0          # consecutive segments by one speaker closer than this form one turn
SPEAKING_RATE_WPS = 2.5          # words/second; used ONLY to estimate the end of the last line
                                 # of a pasted transcript that has start timestamps

# ------------------------------------------------------------- relevance
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
RELEVANT_THRESHOLD = 0.45        # cosine similarity >= this -> "Relevant"
BORDERLINE_THRESHOLD = 0.30      # >= this (and below RELEVANT) -> "Borderline", else "Off-topic"
MIN_WORDS_TO_JUDGE = 4           # shorter contributions are "Too short to judge"
RELEVANCE_FLOOR = 0.15           # similarity mapped to 0 points
RELEVANCE_CEIL = 0.60            # similarity mapped to 100 points
REPETITION_THRESHOLD = 0.85      # two turns by the same speaker this similar = possible repetition
# NOTE: these numbers are starting points, NOT calibrated truths. Use
# scripts/evaluate_relevance.py with your own labelled data to tune them.

# --------------------------------------------------------------- scoring
SCORE_WEIGHTS = {
    "relevance": 0.40,
    "participation": 0.30,
    "structure": 0.20,
    "initiative": 0.10,
    # Optional dimensions. They are computed and shown as separate indicators, but default to weight 0 so the
    # core score is unchanged. Set a weight > 0 (e.g. speech_quality 0.15) to include them; weights are normalised.
    "speech_quality": 0.0,   # Speech Fluency Indicator (see FLUENCY_* below)
    "novelty": 0.0,          # Contribution Novelty Indicator (estimate)
}
PARTICIPATION_SHARE_WEIGHT = 0.70   # inside the participation score: closeness to fair share ...
PARTICIPATION_TURN_WEIGHT = 0.30    # ... and having enough turns
MIN_TURNS_TARGET = 3                # turns needed for full turn-taking points
STRUCTURE_FULL_MARK_RATIO = 0.50    # if this share of turns has a reasoning/example marker -> 100

# Words/phrases counted as a "reasoning or example marker" (simple, transparent heuristic).
STRUCTURE_MARKERS = (
    "for example", "for instance", "such as", "because", "therefore", "as a result",
    "however", "on the other hand", "in addition", "furthermore", "in conclusion",
    "to summarize", "research shows", "according to", "this means", "which means",
)

# ----------------------------------------------------- feedback triggers
STRONG_RELEVANCE_POINTS = 70
WEAK_RELEVANCE_POINTS = 40
DOMINANT_SHARE_RATIO = 1.5          # speaking share > 1.5x fair share
QUIET_SHARE_RATIO = 0.5             # speaking share < 0.5x fair share

# --------------------------------------------------------------- storage
DB_PATH = BASE_DIR / "data" / "history.db"   # git-ignored; stores results only, never audio


# ===================================================== speech quality (audio / transcript)
DEFAULT_SLOT_SECONDS = 120          # allotted speaking time per participant (e.g. a 2-minute GD slot)
WPM_RANGE = (100, 160)              # configurable DESCRIPTIVE range for pace; outside it is not "bad", just different
MIN_WORDS_FOR_SPEECH_STATS = 20     # fewer words than this -> fluency/pace not reported

# Filler words. "always" tokens are counted wherever they occur. "context" items are ordinary words that are only
# sometimes fillers, so by default they are counted only when set off by commas (e.g. "..., like, ...").
FILLER_WORDS_ALWAYS = ("um", "umm", "uh", "uhh", "er", "erm")
FILLER_WORDS_CONTEXT = ("like", "actually", "basically", "you know")
FILLER_CONTEXT_MODE = "set_off"     # "set_off" (default) | "all" (count every occurrence) | "never"

PAUSE_THRESHOLD_SECONDS = 1.0       # a silent gap at least this long within one speaker's speech counts as a pause
LONG_PAUSE_SECONDS = 3.0            # gaps at least this long are "long pauses"

# Speech Fluency Indicator (0-100, higher = fewer measured disfluencies). Transparent formula:
#   score = 100 * sum(w_i * (1 - penalty_i)) / sum(w_i)   over the components that could be measured
FLUENCY_WEIGHTS = {"filler": 0.5, "pause_ratio": 0.3, "long_pauses": 0.2}
FLUENCY_FILLER_RATE_FULL_PENALTY = 10.0   # fillers per 100 words at which the filler penalty reaches 1
FLUENCY_PAUSE_RATIO_FULL_PENALTY = 0.40   # share of time spent in pauses at which the pause penalty reaches 1
FLUENCY_LONG_PAUSES_FULL_PENALTY = 3      # number of long pauses at which that penalty reaches 1

# ===================================================== content analysis
MIN_WORDS_FOR_VOCABULARY = 30       # fewer words -> vocabulary diversity not reported (it depends on length)
REPEATED_WORD_MIN_COUNT = 3         # a non-stopword used at least this often counts as "repeated"
STOPWORDS = frozenset("""a an the and or but if then so of to in on at by for with from as is are was were be been
being am do does did have has had it its this that these those i me my we our you your he she they them their his
her not no yes can could will would should may might must just very also than too there here what which who whom
when where why how about into over under up down out more most some any all each other such only own same""".split())
NOVELTY_SIMILAR_THRESHOLD = 0.70    # similarity to an EARLIER turn at/above this -> "Potentially repeated contribution"

# ===================================================== sentiment / tone (VADER, English)
SENTIMENT_POSITIVE_THRESHOLD = 0.05   # VADER compound >= this -> Positive
SENTIMENT_NEGATIVE_THRESHOLD = -0.05  # VADER compound <= this -> Negative, otherwise Neutral
SENTIMENT_MIN_WORDS = 3               # sentences shorter than this are skipped

# ===================================================== feedback triggers (new indicators)
FILLER_RATE_FEEDBACK_PER_100 = 5.0    # filler words per 100 words above which feedback is given
LOW_TIME_UTILIZATION_PCT = 50.0
HIGH_TIME_UTILIZATION_PCT = 100.0
LOW_NOVELTY_SHARE_PCT = 50.0          # share of judged turns that look new, below which feedback is given

# ===================================================== video (OPTIONAL, experimental)
VIDEO_EXTENSIONS = (".mp4", ".webm")
VIDEO_FRAME_INTERVAL_SECONDS = 1.0    # analyse one frame per interval (not every frame)
VIDEO_MAX_SECONDS = 600               # analyse at most this much video
VIDEO_MAX_PROCESSING_SECONDS = 180    # give up (keeping partial results) after this much wall-clock time
VIDEO_MAX_FRAME_WIDTH = 640           # frames are shrunk to this width before analysis
VIDEO_MIN_SECONDS = 5                 # shorter videos give a "too short" warning
FACE_MIN_VISIBLE_PCT = 30.0           # below this the visual indicators are marked unreliable
MULTI_FACE_WARNING_PCT = 20.0         # share of frames with 2+ faces that triggers a warning
LOW_LIGHT_LUMA = 40                   # mean grey level (0-255) below which a frame counts as too dark
HIGH_LIGHT_LUMA = 220                 # ... or too bright
BAD_LIGHT_WARNING_PCT = 30.0
HEAD_MOVE_MIN_FRACTION = 0.08         # vertical face shift (as a fraction of face height) that counts as a movement
HAND_MOVE_THRESHOLD = 0.03            # normalised wrist displacement between samples that counts as hand movement
MOVEMENT_LEVEL_RANGE_PER_MIN = (3, 12)   # descriptive low / moderate / high boundaries for movement events per minute
EXPRESSION_MAX_FRAMES = 60            # DeepFace (optional) is run on at most this many frames

# MediaPipe Tasks models are NOT bundled; download them yourself (see README) into models/ (git-ignored).
MEDIAPIPE_HAND_MODEL = BASE_DIR / "models" / "hand_landmarker.task"
MEDIAPIPE_POSE_MODEL = BASE_DIR / "models" / "pose_landmarker_lite.task"
