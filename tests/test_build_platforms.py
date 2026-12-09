import datetime
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "docs" / "build_platforms.py"


def load_builder():
    spec = importlib.util.spec_from_file_location("build_platforms", SPEC_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["build_platforms"] = module
    spec.loader.exec_module(module)
    return module


def small_document() -> dict:
    return {
        "platforms": {
            "demo": {
                "label": "Demo",
                "text": {
                    "limit": {"value": 100, "unit": "codepoints",
                              "source_url": "https://example.test/limit", "checked_on": "2026-01-01"},
                    "hashtags_max": {"value": 30,
                                     "source_url": "https://example.test/hashtags", "checked_on": "2026-11-20"},
                },
                "targets": {
                    "demo_video": {
                        "kind": "video", "width": 1080, "height": 1920,
                        "duration_max": {"value": 60, "unit": "seconds",
                                         "source_url": "https://example.test/duration", "checked_on": "2026-02-01"},
                    },
                },
            }
        }
    }


def test_stale_lists_only_checks_older_than_days():
    builder = load_builder()
    rows = builder.stale_rows(small_document(), 30, today=datetime.date(2026, 11, 21))
    assert rows == [
        "demo limit: checked_on 2026-01-01, source https://example.test/limit",
        "demo demo_video duration_max: checked_on 2026-02-01, source https://example.test/duration",
    ]


def test_stale_respects_the_cutoff_boundary():
    builder = load_builder()
    rows = builder.stale_rows(small_document(), 30, today=datetime.date(2026, 11, 20))
    assert len(rows) == 2  # 2026-11-20 is exactly 30 days old, so only older entries are listed
    assert all("hashtags_max" not in line for line in rows)
