"""The /postkitty slash command. It runs without the model and returns the text to show."""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

from . import tools
from .engine import doctor, pipeline, platforms
from .engine.text import fit

DOCS = "https://postkitty.mertkayacs.com/docs/"
CHECK_USAGE = "Usage: /postkitty check <file> [target], for example /postkitty check clip.mp4 tiktok"
OVERVIEW = f"""postkitty: one post in, every platform out.
Give Hermes a draft, photos or a landscape video, or only the draft. You get the text fixed and
written for each platform, photos cropped and video reframed with every face in frame, and
every file checked against the platform's limits. Video needs ffmpeg. postkitty never posts,
uploads or schedules; you upload the files in ready/ yourself.

Try saying:
  Fix my wording and write this for X, LinkedIn and Threads: [your draft]
  Make team.jpg ready for Instagram and Bluesky, and keep everyone in the picture.
  Turn talk.mp4 into vertical clips for TikTok, Reels and Shorts.
  In the TikTok clip, cut to whoever is talking.
  Will this file upload to TikTok? [path to the file]

To change a result, say what you want: a shorter text, another person in focus, another
layout, a different trim or cover frame.

Commands: /postkitty <platform> shows one platform, /postkitty check <file> [target] checks
a file, /postkitty doctor checks the setup. Docs: {DOCS}

Targets (size, main limits):
"""


def handle(raw_args: str = "", **kwargs) -> str:
    """``/postkitty``, ``/postkitty <platform>``, ``/postkitty doctor`` or ``/postkitty check <file> [target]``."""
    # Quotes keep a part together and backslashes stay as typed, so a Windows path survives.
    words = [a or b or c for a, b, c in re.findall(r'"([^"]*)"|\'([^\']*)\'|(\S+)', raw_args or "")]
    try:
        with tools.session():  # relative paths start at the session folder
            if words and words[0].lower() == "check":
                return check_file(words[1:])
            if [word.lower() for word in words] == ["doctor"]:
                # The rows align in a monospace font, which chats give only to a code block.
                return f"```\n{doctor.render_text(doctor.report(pipeline.jobs_dir()))}\n```"
            return targets_overview(raw_args or "")
    except Exception as exc:  # Hermes does not catch a command handler's exception
        return f"postkitty could not answer: {exc}"


def targets_overview(filter_text: str = "") -> str:
    """What postkitty does, then every target; a platform name shows only that platform's targets."""
    names = [word for word in filter_text.lower().split() if word != "platforms"]
    return targets(" ".join(names), report_unknown=True) if names else OVERVIEW + targets()


def _selected_platforms(filter_text: str) -> dict[str, platforms.PlatformSpec]:
    want = {pipeline.ALIASES.get(w, w) for w in filter_text.lower().split()}
    return {name: plat for name, plat in platforms.load_platforms().items() if not want or name in want}


def targets_data(filter_text: str = "") -> dict:
    """Platform and target specifications keyed by their names."""
    return {"platforms": {name: asdict(plat) for name, plat in _selected_platforms(filter_text).items()}}


def targets(filter_text: str = "", *, report_unknown: bool = False) -> str:
    """Every target with its size and main limits, or only those of the platforms named."""
    lines = []
    selected = _selected_platforms(filter_text)
    for plat in selected.values():
        limit = plat.text.get("limit")
        text = f"text {limit.value} {fit.unit_words(limit.unit)}" if limit else "no text limit"
        lines.append(f"{plat.label}: {text}")
        for t in plat.targets.values():
            extras = []
            if "duration_max" in t.limits:
                extras.append(f"up to {t.limits['duration_max'].value:g} s")
            if "bytes_max" in t.limits:
                size = t.limits["bytes_max"].value
                extras.append(f"up to {size / 1e9:g} GB" if size >= 1e9 else f"up to {size / 1e6:g} MB")
            kind = "photo or video" if t.kind == "image_or_video" else "photo" if t.kind == "image" else t.kind
            lines.append(f"  {t.id}: {t.width}x{t.height} {kind}" + (f" ({', '.join(extras)})" if extras else ""))
    if not lines:
        return "No matching platform."
    if report_unknown:
        unknown = list(dict.fromkeys(
            word for word in filter_text.lower().split() if pipeline.ALIASES.get(word, word) not in selected
        ))
        if unknown:
            lines.append(f"Unknown platforms: {', '.join(unknown)}.")
    return "\n".join(lines)


def check_file(words: list[str]) -> str:
    """Check one file against a target. The last word is the target when it names one; the rest is the path."""
    if not words:
        return CHECK_USAGE
    known = {*platforms.platform_names(), *platforms.target_ids(), *pipeline.ALIASES}
    target = words[-1].lower() if len(words) > 1 and words[-1].lower() in known else None
    path = " ".join(words[:-1] if target else words)
    if target is None:
        try:
            options = pipeline.check_targets(path)
        except Exception as exc:
            return str(exc)
        target = tools.ask_choice(f"Check {Path(path).name} against which target?", options)
        if target not in options:
            return f"{CHECK_USAGE}\nTargets that take this file: {', '.join(options)}"
    return check_text(json.loads(tools.check({"path": path, "target": target})))


def check_text(result: dict) -> str:
    """A check result in plain words: the verdict, what fails, and what is only advice."""
    if "error" in result:
        return result["error"]
    name = Path(result["file"]).name
    found = result["checks"] if isinstance(result["checks"], list) else []
    fails = [c["message"] for c in found if c["status"] == "fail" and c["hard"]]
    advice = [c["message"] for c in found if c["status"] == "advisory"]
    verdict = "passes every check that blocks an upload" if result["pass"] else "does not pass"
    lines = [f"{name} {verdict} for {result['target']}."]
    lines += [f"  Fix: {message}" for message in fails]
    lines += [f"  Advice: {message}" for message in advice]
    return "\n".join(lines)
