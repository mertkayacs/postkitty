"""Tests for the review board lane (engine/board.py).

Builds a fake job with Pillow images, a tiny ffmpeg video and a manifest that
covers every target status, then checks write_board's outputs.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from html import unescape
from pathlib import Path

import pytest
from PIL import Image
from postkitty.engine.board.board import layout_note, status_tally, write_board

CAP = 6 * 1024 * 1024


def _make_image(path: Path, size: tuple[int, int], color: str) -> None:
    Image.new("RGB", size, color).save(path, quality=90)


def _make_video(path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-f", "lavfi", "-i",
         "color=c=blue:s=160x90:r=10:d=2", "-pix_fmt", "yuv420p",
         str(path)],
        check=True, capture_output=True,
    )


def _manifest(job_dir: Path) -> dict:
    ready = job_dir / "ready"
    (ready / "instagram").mkdir(parents=True, exist_ok=True)
    (ready / "x").mkdir(parents=True, exist_ok=True)
    (ready / "threads").mkdir(parents=True, exist_ok=True)
    (ready / "bluesky").mkdir(parents=True, exist_ok=True)
    _make_image(ready / "instagram" / "feed.jpg", (1080, 1350), "orange")
    _make_image(ready / "instagram" / "reel_cover.jpg", (1080, 1920), "pink")
    _make_video(ready / "instagram" / "reel.mp4")
    _make_video(ready / "threads" / "post.mp4")
    return {
        "schema": "postkitty.manifest/1",
        "job": "demo-job",
        "created": "2026-11-08T12:00:00+00:00",
        "version": "0.1.0",
        "inputs": [{"id": "in1", "path": "in.jpg", "kind": "video", "sha256": "abc",
                    "width": 160, "height": 90, "duration": 10.0, "fps": 10.0,
                    "has_audio": False}],
        "advice": {
            "topic": "Launch <script>alert(1)</script>",
            "audience": "testers",
            "tone": "dry",
            "key_message": "The board escapes everything.",
            "ranking": [{"platform": "instagram", "reason": "visual first"},
                        {"platform": "x", "reason": "fast text"}],
            "tips": ["Keep it short", "Check the fold"],
        },
        "copy": {
            "instagram": {"parts": ["Caption one", "Caption two"],
                          "counts": [10, 11], "unit": "codepoints", "limit": 2200, "ok": True},
            "threads": {"parts": ["Thread part one <script>", "Thread part two"],
                        "counts": [19, 17], "unit": "codepoints", "limit": 500, "ok": True},
        },
        "alt_text": {"instagram_reel": "A giraffe eating leaves."},
        "targets": [
            {
                "id": "instagram_feed", "platform": "instagram", "kind": "image",
                "status": "ready", "input": "in1",
                "file": "ready/instagram/feed.jpg", "width": 1080, "height": 1350,
                "layout": {"mode": "crop", "note": ""},
                "checks": [
                    {"id": "image.dimensions", "target": "instagram_feed", "status": "pass",
                     "hard": True, "measured": {"width": 1080, "height": 1350},
                     "expected": {"width": 1080, "height": 1350},
                     "message": "The file is 1080x1350; instagram_feed requires 1080x1350.",
                     "source_url": "https://example.com/spec", "source_scope": "api",
                     "checked_on": "2026-11-07"},
                ],
                "repairs": [],
            },
            {
                "id": "instagram_reel", "platform": "instagram", "kind": "video",
                "status": "repaired", "input": "in1",
                "file": "ready/instagram/reel.mp4", "cover": "ready/instagram/reel_cover.jpg",
                "width": 1080, "height": 1920, "duration": 41.0,
                "layout": {"mode": "split", "note": "Split: two speakers cannot share 9:16"},
                "trim": [0.0, 41.0],
                "checks": [
                    {"id": "video.duration_max", "target": "instagram_reel", "status": "advisory",
                     "hard": False, "measured": 41.0, "expected": 60,
                     "message": "The video is 41.0 s; the maximum is 60 s.",
                     "source_url": "https://example.com/spec", "source_scope": "official",
                     "checked_on": "2026-11-07"},
                ],
                "repairs": [{"check": "video.bytes_max", "action": "lowered bitrate", "ok": True}],
                "render_seconds": 12.3,
            },
            {
                "id": "x_video", "platform": "x", "kind": "video", "status": "failed",
                "input": "in1", "file": None, "width": 1920, "height": 1080, "duration": 150.0,
                "layout": {"mode": "crop", "note": ""},
                "checks": [
                    {"id": "video.duration_max", "target": "x_video", "status": "fail",
                     "hard": True, "measured": 150.0, "expected": 140,
                     "message": "The video is 150.0 s; the maximum is 140 s.",
                     "source_url": "https://help.x.com/en/using-x/x-videos",
                     "source_scope": "official", "checked_on": "2026-11-07"},
                ],
                "repairs": [],
            },
            {
                "id": "threads_video", "platform": "threads", "kind": "video",
                "status": "ready", "input": "in1",
                "file": "ready/threads/post.mp4", "width": 1080, "height": 1920, "duration": 30.0,
                "layout": {"mode": "pad", "note": ""},
                "checks": [],
                "repairs": [],
            },
            {
                "id": "bluesky_image", "platform": "bluesky", "kind": "image",
                "status": "skipped", "input": "in1", "file": None, "width": 1080,
                "height": 1350, "layout": {"mode": "auto", "note": ""},
                "checks": [],
                "repairs": [],
            },
        ],
    }


def _ready_files(job_dir: Path) -> list[str]:
    out = []
    ready = job_dir / "ready"
    for path in sorted(ready.rglob("*")):
        if path.is_file():
            out.append(path.relative_to(job_dir).as_posix())
    return out


def test_status_tally_counts_each_skipped_target():
    statuses = ["ready", "repaired", "advisory", "failed", "skipped", "skipped"]
    assert status_tally([{"status": status} for status in statuses]) == {
        "ready": 1, "repaired": 1, "advisory": 1, "failed": 1, "skipped": 2,
    }


def test_write_board_produces_all_deliverables(tmp_path):
    job_dir = tmp_path / "job"
    manifest = _manifest(job_dir)
    paths = write_board(job_dir, manifest)
    assert set(paths) == {"board", "board_inline", "contact", "board_inline_size"}
    for key in ("board", "board_inline", "contact"):
        assert Path(paths[key]).is_file()
    assert paths["contact"].endswith("contact.png")
    assert isinstance(paths["board_inline_size"], int)
    assert paths["board_inline_size"] > 0
    assert paths["board_inline_size"] <= CAP

    with Image.open(paths["contact"]) as im:
        assert im.size[0] == 1600

    html = Path(paths["board"]).read_text(encoding="utf-8")
    inline_html = Path(paths["board_inline"]).read_text(encoding="utf-8")

    for page in (html, inline_html):
        assert '<span class="num">1</span><span class="lbl">skipped</span>' in page.split("</header>", 1)[0]

    # Injected markup must never appear raw; escaped form must be present.
    assert "<script>alert" not in html and "<script>alert" not in inline_html
    assert "&lt;script&gt;" in html and "&lt;script&gt;" in inline_html

    # Every ready/ file is referenced in board.html.
    for rel in _ready_files(job_dir):
        assert rel in html, f"{rel} missing from board.html"

    # Hard failures impossible to miss; advisory items present and calm.
    assert 'role="alert"' in html
    assert "The video is 150.0 s; the maximum is 140 s." in html
    assert "advisory" in html.lower()
    assert "<details class=\"checks\" open>" in html

    # Media, layout note, repairs and actions.
    assert "ready/instagram/reel.mp4" in html
    assert 'controls muted playsinline preload="metadata"' in html
    assert "lowered bitrate" in html.lower()
    assert "Split: two speakers cannot share 9:16" in html
    assert 'data-hermes-send=' in html
    assert ">Open</a>" in html and "Adjust" in html
    assert "Focus person" not in html  # the fake input has no people count

    # Previews are never cropped: exact aspect, object-fit contain.
    assert "--ar: 1080 / 1350" in html and "--ar: 1080 / 1920" in html
    css = (Path(__file__).resolve().parent.parent / "engine" / "board" / "templates" / "board.css")
    css_text = css.read_text(encoding="utf-8")
    assert "object-fit: contain" in css_text and "object-fit: cover" not in css_text
    assert "aspect-ratio: var(--ar)" in css_text

    # Copy: one card per platform, each caption exactly once.
    assert html.count(">Caption one") == 1
    assert html.count("Part 1 of 2") == 2  # instagram and threads, once each
    assert "Copy text" in html and "Instagram" in html
    assert "10 of 2200 characters" in html
    assert 'data-copy-caption' not in html

    # Alt text sits under its card.
    assert "A giraffe eating leaves." in html

    # Inline board is self-contained: data URIs, no video element.
    assert "data:image/jpeg;base64," in inline_html
    assert "<video" not in inline_html
    assert "reel.mp4" in inline_html


def test_check_values_are_human_readable():
    from postkitty.engine.board.board import checks_html
    checks = [
        {"id": "video.container", "status": "pass", "hard": True,
         "measured": ["mov", "mp4"], "expected": ["mp4", "mov"], "message": "ok"},
        {"id": "video.fps_min", "status": "pass", "hard": True, "measured": 24.0,
         "expected": 23, "message": "m", "source_url": "https://www.postman.com/meta/x",
         "checked_on": "2026-11-07"},
        {"id": "video.fps_max", "status": "pass", "hard": True, "measured": 24.0,
         "expected": 60, "message": "m"},
        {"id": "video.bytes_max", "status": "pass", "hard": True, "measured": 11763243,
         "expected": 1000000000, "message": "m"},
        {"id": "video.bitrate_max", "status": "pass", "hard": True, "measured": 6138492,
         "expected": 25000000, "message": "m"},
    ]
    out = checks_html(checks)
    assert "4 checks passed" in out
    assert "measured 24 fps" in out and "limit 23 to 60 fps" in out
    assert "measured mov, mp4" in out
    assert "11.8 MB" in out and "6.1 Mbps" in out
    assert "source (" in out and "Meta" in out and "checked 7 Nov 2026" in out
    assert "[" not in out.replace("[]", "")
    assert "<details class=\"checks\" open>" not in out


def test_skipped_check_is_not_shown_as_passed():
    from postkitty.engine.board.board import checks_html
    checks = [
        {"id": "image.width", "status": "pass", "hard": True, "measured": 1080, "expected": 1080,
         "message": "The image width is exact."},
        {"id": "frame.subjects_inside", "status": "skipped", "hard": False, "measured": None,
         "expected": 1.0, "message": "Subject framing data is unavailable for this file."},
    ]
    out = checks_html(checks)
    assert "Everyone stays inside the frame." not in out
    assert "Subject framing data is unavailable for this file." in out
    assert '<span class="dot skipped">' in out
    assert "1 check passed, 1 skipped" in out
    assert "2 checks passed" not in out


def test_speaker_layout_note_is_readable() -> None:
    assert layout_note({"mode": "speaker", "note": "cuts to whoever is talking"}) == (
        "Follows the speaker: cuts to whoever is talking."
    )


def test_adjust_menu_only_offers_what_applies(tmp_path):
    job_dir = tmp_path / "job"
    manifest = _manifest(job_dir)
    manifest["inputs"][0]["people"] = 2
    manifest["targets"][1]["layout"] = {"mode": "crop", "note": ""}
    html = Path(write_board(job_dir, manifest)["board"]).read_text(encoding="utf-8")
    assert "Focus person 1" in html and "Focus person 2" in html
    assert "Focus person 3" not in html
    assert "Split screen" in html  # vertical reel target with two people
    assert "Trim" in html


def test_platform_names_are_cased(tmp_path):
    from postkitty.engine.board.board import platform_name
    assert platform_name("tiktok") == "TikTok"
    assert platform_name("youtube") == "YouTube"
    assert platform_name("x") == "X"
    assert platform_name("linkedin") == "LinkedIn"


def test_contact_sheet_keeps_thumbnail_aspect_and_centers_it(tmp_path):
    import numpy as np
    from postkitty.engine.board.board import TEMPLATES, write_contact_png
    job_dir = tmp_path / "job"
    (job_dir / "ready" / "x").mkdir(parents=True)
    _make_image(job_dir / "ready" / "x" / "image.jpg", (1920, 1080), "orange")
    manifest = {"job": "wide", "created": "", "targets": [
        {"id": "x_image", "platform": "x", "kind": "image", "status": "ready",
         "file": "ready/x/image.jpg", "width": 1920, "height": 1080}]}

    path = write_contact_png(job_dir, manifest, TEMPLATES / "pucci-mark-64.png")

    with Image.open(path) as sheet:
        pixels = np.asarray(sheet.convert("RGB")).astype(int)
    orange = (pixels[..., 0] > 230) & (100 < pixels[..., 1]) & (pixels[..., 1] < 200) & (pixels[..., 2] < 60)
    rows, columns = np.nonzero(orange)
    width = columns.max() - columns.min() + 1
    height = rows.max() - rows.min() + 1
    assert abs(width / height - 16 / 9) < 0.05
    assert width > 300
    tile_center = 40 + ((1600 - 80 - 48) // 3) / 2
    assert abs((columns.max() + columns.min()) / 2 - tile_center) < 3


def test_missing_media_file_gets_an_empty_frame(tmp_path):
    job_dir = tmp_path / "job"
    manifest = _manifest(job_dir)
    manifest["targets"].append(
        {"id": "linkedin_image", "platform": "linkedin", "kind": "image", "status": "ready",
         "input": "in1", "file": "ready/linkedin/image.jpg", "width": 1080, "height": 1080,
         "layout": {"mode": "crop", "note": ""}, "checks": [], "repairs": []})
    paths = write_board(job_dir, manifest)
    html = Path(paths["board"]).read_text(encoding="utf-8")
    inline_html = Path(paths["board_inline"]).read_text(encoding="utf-8")
    assert 'src=""' not in inline_html
    assert 'src="ready/linkedin/image.jpg"' not in html
    assert 'href="ready/linkedin/image.jpg"' in html


def test_write_board_handles_empty_job(tmp_path):
    job_dir = tmp_path / "job"
    manifest = {"schema": "postkitty.manifest/1", "job": "empty",
                "created": "2026-11-08T12:00:00+00:00", "targets": []}
    paths = write_board(job_dir, manifest)
    for key in ("board", "board_inline", "contact"):
        assert Path(paths[key]).is_file()
    assert Path(paths["contact"]).stat().st_size > 0


HOSTILE = '<script>alert("x")</script> & "quotes" \'single\' <img src=x onerror=alert(1)> Üç 写真'


def _hostile_manifest(job_dir: Path) -> dict:
    """Every string a user or the model controls carries markup, quotes, an ampersand and non-ASCII letters."""
    manifest = _manifest(job_dir)
    manifest["job"] = f"job {HOSTILE}"
    manifest["inputs"][0]["path"] = f"/photos/{HOSTILE}.jpg"
    manifest["advice"] = {"topic": "", "audience": HOSTILE, "tone": HOSTILE, "key_message": HOSTILE,
                          "ranking": [{"platform": HOSTILE, "reason": HOSTILE}], "tips": [HOSTILE]}
    manifest["copy"]["instagram"] = {"parts": [HOSTILE, HOSTILE], "counts": [9, 9], "unit": HOSTILE, "limit": 2200,
                                     "ok": True}
    manifest["alt_text"] = {"instagram_feed": HOSTILE}
    for target in manifest["targets"]:
        target["layout"] = {"mode": "crop", "note": HOSTILE}
        target["repairs"] = [{"check": HOSTILE, "action": HOSTILE, "ok": False}]
        target["checks"] = [{"id": HOSTILE, "status": "fail", "hard": True, "measured": HOSTILE, "expected": HOSTILE,
                             "message": HOSTILE, "source_url": f"https://example.com/?q={HOSTILE}",
                             "checked_on": HOSTILE}]
    manifest["targets"][-1].update(status=HOSTILE, reason=HOSTILE)
    return manifest


def test_every_user_controlled_string_is_escaped(tmp_path):
    job_dir = tmp_path / "job"
    paths = write_board(job_dir, _hostile_manifest(job_dir))
    for key in ("board", "board_inline"):
        html = Path(paths[key]).read_text(encoding="utf-8")
        body = html[html.index("<body>"):html.rindex("<script>")]
        assert "<script" not in body and "<img src=x" not in body and "onerror=alert(1)>" not in body
        assert 'alert("x")' not in body and "'single'" not in body
        assert "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; &quot;quotes&quot; &#x27;single&#x27;" in body
        assert "Üç 写真" in body


def test_the_board_loads_nothing_from_the_network(tmp_path):
    import re

    job_dir = tmp_path / "job"
    paths = write_board(job_dir, _manifest(job_dir))
    for key in ("board", "board_inline"):
        html = Path(paths[key]).read_text(encoding="utf-8")
        loads = re.findall(
            r"""(?:src|poster|srcset)=["']([^"']*)|url\(([^)]*)\)|@import\s+([^;]+)|<link[^>]*href=["']([^"']*)""", html
        )
        remote = [value for match in loads for value in match if value.strip("\"' ").startswith(("http", "//"))]
        assert remote == []


def test_a_skipped_target_says_why(tmp_path):
    job_dir = tmp_path / "job"
    manifest = _manifest(job_dir)
    manifest["targets"][-1] = {"id": "bluesky_image", "platform": "bluesky", "kind": "image", "input": "in1",
                               "override": {}, "status": "skipped", "checks": [], "repairs": [],
                               "reason": "The image engine needs the Python package 'cv2'."}
    html = Path(write_board(job_dir, manifest)["board"]).read_text(encoding="utf-8")
    assert "The image engine needs the Python package &#x27;cv2&#x27;." in html


def test_the_logo_carries_no_mascot_wording_and_no_repeated_ids(tmp_path):
    import re

    job_dir = tmp_path / "job"
    html = Path(write_board(job_dir, _manifest(job_dir))["board"]).read_text(encoding="utf-8")
    assert "mascot" not in html.lower() and 'aria-label="postkitty"' in html
    ids = re.findall(r"""\sid=["']([^"']+)""", html)
    assert len(ids) == len(set(ids))


def test_long_unbroken_advice_text_wraps_inside_its_card():
    css = (Path(__file__).resolve().parent.parent / "engine" / "board" / "templates" / "board.css").read_text(encoding="utf-8")
    advice = css[css.index(".advice {"):css.index("}", css.index(".advice {"))]
    assert "overflow-wrap: anywhere" in advice
    assert ".advice > div { min-width: 0;" in css


def _sheet_rows(job_dir: Path, target: dict, color: tuple[int, int, int]):
    """Rows of the contact sheet that hold at least one pixel of exactly ``color``."""
    import numpy as np
    from postkitty.engine.board.board import TEMPLATES, write_contact_png

    job_dir.mkdir(parents=True, exist_ok=True)
    path = write_contact_png(job_dir, {"job": "j", "created": "", "targets": [target]}, TEMPLATES / "pucci-mark-64.png")
    with Image.open(path) as sheet:
        pixels = np.asarray(sheet.convert("RGB"))
    return np.nonzero((pixels == np.array(color, dtype=pixels.dtype)).all(axis=-1).any(axis=1))[0]


READY_GREEN, ADVISORY_OLIVE, TILE_WHITE = (0x14, 0x53, 0x2D), (0x71, 0x57, 0x11), (255, 255, 255)


def test_contact_sheet_keeps_the_status_badge_inside_its_tile(tmp_path):
    target = {"id": "x_image", "platform": "x", "kind": "image", "status": "ready", "width": 1600, "height": 900}
    badge = _sheet_rows(tmp_path / "a", target, READY_GREEN)
    tile = _sheet_rows(tmp_path / "b", target, TILE_WHITE)
    assert badge.size and badge.max() + 8 <= tile.max()


def test_contact_sheet_shows_the_same_status_as_the_board(tmp_path):
    target = {"id": "x_image", "platform": "x", "kind": "image", "status": "ready", "width": 1600, "height": 900,
              "checks": [{"id": "image.upscale", "status": "advisory", "hard": False, "message": "Enlarged."}]}
    assert _sheet_rows(tmp_path / "a", target, ADVISORY_OLIVE).size
    assert not _sheet_rows(tmp_path / "b", target, READY_GREEN).size


def test_adjust_requests_are_plain_sentences_that_name_no_tool(tmp_path):
    job_dir = tmp_path / "job"
    manifest = _manifest(job_dir)
    manifest["inputs"][0]["people"] = 2
    paths = write_board(job_dir, manifest)
    for key in ("board", "board_inline"):
        html = Path(paths[key]).read_text(encoding="utf-8")
        assert "postkitty_" not in html and "Paste it to Hermes" not in html
    html = Path(paths["board"]).read_text(encoding="utf-8")
    assert 'data-hermes-send="In job demo-job, change instagram_reel: focus on person 2 (focus person:2)."' in html
    assert "In job demo-job, change instagram_reel: keep the whole frame (layout pad)." in html
    assert "cut it to another part, now 0 s to 41 s (trim 0.0, 41.0)." in html


def test_safe_area_bands_come_from_the_platform_data(tmp_path):
    from postkitty.engine import platforms
    from postkitty.engine.board.board import safe_area_bands

    targets = [target for platform in platforms.load_platforms().values() for target in platform.targets.values()]
    covered = [target for target in targets if target.limits.get("safe_area")]
    # The data uses both forms: one inset for both sides, or a left and a right inset.
    assert {"side" in target.limits["safe_area"].value for target in covered} == {True, False}
    for target in covered:
        area = target.limits["safe_area"].value
        left, right = (area.get(edge, area.get("side")) for edge in ("left", "right"))
        assert safe_area_bands({"id": target.id}) == (
            f'<div class="safe" style="--top: {area["top"] * 100:.2f}%; --bottom: {area["bottom"] * 100:.2f}%; '
            f'--left: {left * 100:.2f}%; --right: {right * 100:.2f}%;">'
            '<i class="t"></i><i class="b"></i><i class="l"></i><i class="r"></i></div>')
    plain = next(target for target in targets if not target.limits.get("safe_area"))
    assert safe_area_bands({"id": plain.id}) == "" and safe_area_bands({"id": "no_such_target"}) == ""

    job_dir = tmp_path / "job"
    manifest = _manifest(job_dir)
    paths = write_board(job_dir, manifest)
    ids = {target.id for target in covered}
    expected = sum(target["id"] in ids for target in manifest["targets"])
    assert expected > 0
    for key in ("board", "board_inline"):
        html = Path(paths[key]).read_text(encoding="utf-8")
        assert html.count("data-toggle-safe-area>") == expected
        assert html.count('aria-pressed="false" data-toggle-safe-area>') == expected


@pytest.mark.parametrize("key", ["board", "board_inline"])
def test_safe_area_toggle_keeps_pressed_label_and_bands_in_sync(tmp_path, key):
    # The generated board is standalone HTML. Use an installed browser when available,
    # without adding a test or runtime dependency for contributors who have no browser.
    names = (
        "chromium", "chromium-browser", "google-chrome", "msedge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    )
    browser = None
    for name in names:
        found = shutil.which(name)
        if found is None:
            continue
        if os.name != "nt":
            # Some Linux images ship a launcher without the browser executable.
            try:
                if subprocess.run([found, "--version"], capture_output=True, timeout=5).returncode:
                    continue
            except (OSError, subprocess.TimeoutExpired):
                continue
        browser = found
        break
    if browser is None:
        pytest.skip("Chrome or Edge is needed for the interactive board check")

    job_dir = tmp_path / "job"
    manifest = _manifest(job_dir)
    reel = next(target for target in manifest["targets"] if target["id"] == "instagram_reel")
    manifest["targets"].append({**reel, "id": "instagram_story"})
    path = Path(write_board(job_dir, manifest)[key])
    probe = path.with_name("probe-" + path.name)
    script = """
<script>
const buttons = [...document.querySelectorAll("[data-toggle-safe-area]")];
const snapshot = () => buttons.map(button => {
  const area = button.closest(".stage").querySelector(".safe");
  return [button.getAttribute("aria-pressed"), button.textContent,
          area.classList.contains("show"), getComputedStyle(area).display !== "none"];
});
const states = [snapshot()];
for (const button of buttons) {
  button.click();
  states.push(snapshot());
  button.click();
  states.push(snapshot());
}
document.body.dataset.safeAreaProbe = JSON.stringify(states);
</script>
"""
    probe.write_text(path.read_text(encoding="utf-8").replace("</body>", script + "</body>"), encoding="utf-8")
    flags = ["--headless=new", "--disable-gpu", "--no-first-run", "--disable-background-networking",
             f"--user-data-dir={tmp_path / 'profile'}", "--dump-dom"]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        flags.append("--no-sandbox")
    run = subprocess.run([browser, *flags, probe.as_uri()], capture_output=True, check=True, timeout=30,
                         text=True, encoding="utf-8", errors="replace")
    result = re.search(r'data-safe-area-probe="([^"]*)"', run.stdout)
    assert result is not None, run.stderr[-1000:]
    hidden = ["false", "Show safe area", False, False]
    shown = ["true", "Hide safe area", True, True]
    assert json.loads(unescape(result[1])) == [
        [hidden, hidden], [shown, hidden], [hidden, hidden], [hidden, shown], [hidden, hidden],
    ]


def _copy_card_tag_line(tmp_path: Path, text: str) -> str:
    from postkitty.engine.board.board import Ctx, build_copy_card

    ctx = Ctx(tmp_path, {}, False, {})
    card = build_copy_card("x", {"parts": [text], "counts": [len(text)], "limit": 280, "unit": "chars"}, ctx)
    return card.split('class="tags">', 1)[1].split("</p>", 1)[0]


def test_copy_card_does_not_count_a_url_fragment_as_a_hashtag(tmp_path):
    assert _copy_card_tag_line(tmp_path, "See https://example.com/#section").startswith("0 hashtags")


def test_copy_card_counts_a_plain_mention(tmp_path):
    assert _copy_card_tag_line(tmp_path, "Thanks @friend").startswith("0 hashtags · 1 mention")


def test_copy_card_counts_match_the_engine(tmp_path):
    from postkitty.engine.text.fit import count_hashtags, count_mentions

    text = "Tags #news and https://example.com/#section with @friend"
    line = _copy_card_tag_line(tmp_path, text)
    assert f"{count_hashtags(text)} hashtag" in line
    assert f"{count_mentions(text)} mention" in line


@pytest.mark.parametrize(
    ("clipboard", "result", "action", "message", "status", "native_calls", "fallback_calls"),
    [
        ("absent", "true", "copy", "Copied.", [], 0, 1),
        ("absent", "false", "copy", "Copy failed.", [], 0, 1),
        ("absent", "throw", "copy", "Copy failed.", [], 0, 1),
        ("absent", "true", "adjust", "Copied. Paste it into your chat.", ["Copied to clipboard."], 0, 1),
        ("absent", "false", "adjust", "Copy failed.", [], 0, 1),
        ("absent", "throw", "adjust", "Copy failed.", [], 0, 1),
        ("resolve", "throw", "copy", "Copied.", [], 1, 0),
        ("reject", "true", "copy", "Copied.", [], 1, 1),
        ("reject", "false", "copy", "Copy failed.", [], 1, 1),
        ("reject", "throw", "copy", "Copy failed.", [], 1, 1),
    ],
)
def test_clipboard_fallback_result(clipboard, result, action, message, status, native_calls, fallback_calls):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed to exercise the generated board's JavaScript")
    tests = Path(__file__).resolve().parent
    board_js = tests.parent / "engine" / "board" / "templates" / "board.js"
    run = subprocess.run(
        [node, str(tests / "fixtures" / "board_clipboard.cjs"), str(board_js), clipboard, result, action],
        capture_output=True, text=True, check=True, timeout=10,
    )
    assert json.loads(run.stdout) == {
        "messages": [message],
        "status": status,
        "nativeCalls": native_calls,
        "fallbackCalls": fallback_calls,
        "textareas": 0,
    }
