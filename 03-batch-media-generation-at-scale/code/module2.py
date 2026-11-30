"""Module 2's judge, rubric and traces, shared by lessons 3.3 and 3.4."""

import sys
from pathlib import Path

# Module 2's lesson scripts use flat imports. Resolve them relative to this file
# so students can import the judge without running a notebook setup cell first.
MODULE2_CODE = Path(__file__).resolve().parents[2] / "02-multi-agent-media-workflows" / "code"
if str(MODULE2_CODE) not in sys.path:
    sys.path.insert(0, str(MODULE2_CODE))

from models import JUDGE, Brief  # noqa: E402
from review_loop import ASSETS, JudgeReply, Rubric, judge_keyframe  # noqa: E402
from tools import optional_setting, read_env  # noqa: E402
from tracing import RUNS, LLMPrice, Tracer, read_events  # noqa: E402

# The shared Tracer writes events under Module 2's code/runs/ folder.
__all__ = [
    "ASSETS",
    "JUDGE",
    "RUNS",
    "Brief",
    "JudgeReply",
    "LLMPrice",
    "Rubric",
    "Tracer",
    "judge_keyframe",
    "optional_setting",
    "read_env",
    "read_events",
]
