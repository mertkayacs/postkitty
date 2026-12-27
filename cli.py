"""The ``hermes postkitty`` terminal command: the scriptable path for cron jobs and release automation.

It calls ``engine.pipeline`` directly, so it needs no model. ``make`` uses the text as given: it counts
and splits it per platform and never rewrites it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import command, tools
from .engine import doctor, job, pipeline, probe
from .engine.detect import models
from .engine.text import fit

USAGE = "Usage: hermes postkitty <make|redo|check|platforms|doctor|jobs> ..., see hermes postkitty --help"


def setup(subparser: argparse.ArgumentParser) -> None:
    subs = subparser.add_subparsers(dest="postkitty_command")
    setup_check = subs.add_parser("doctor", help="Check the setup: Python packages, ffmpeg, the face model, the output folder")
    listing = subs.add_parser("platforms", help="List every target with its size and limits")
    listing.add_argument("name", nargs="?", default="", help="One platform, for example tiktok")
    check = subs.add_parser("check", help="Check a file against one target without rendering")
    check.add_argument("file")
    target = check.add_mutually_exclusive_group()
    target.add_argument("--target", help="Target id or platform name, for example tiktok")
    target.add_argument("--all-targets", action="store_true",
                        help="Check the file against every target that takes it")
    make = subs.add_parser("make", help="Make and check every file for one post")
    make.add_argument("files", nargs="*", help="Photos or a landscape video")
    text = make.add_mutually_exclusive_group()
    text.add_argument("--text", help="The post text, used as given")
    text.add_argument("--text-file", help="A UTF-8 file that holds the post text")
    make.add_argument("--platforms", help="Comma-separated platform names, for example x,linkedin")
    make.add_argument("--out", help="Folder for the job; default: the output folder setting")
    make.add_argument("--no-split-threads", action="store_true",
                      help="Do not split long X, Threads or Bluesky text into a thread")
    redo = subs.add_parser("redo", help="Make one target of an existing job again")
    redo.add_argument("job", help="The job id")
    redo.add_argument("target", help="The target id, for example x_image")
    for parser, targets in ((make, "every target"), (redo, "the target")):
        parser.add_argument("--layout", choices=pipeline.LAYOUTS, help=f"One layout for {targets}")
        parser.add_argument("--focus", help="auto, person:N, left, center, right or x:0.0-1.0")
    make.add_argument("--captions", help="An .srt or .vtt file to burn into every video target")
    make.add_argument("--trim", nargs=2, type=float, metavar=("START", "END"),
                      help="The part of the video to keep, in seconds, for every video target")
    make.add_argument("--cover-at", type=float, metavar="SECONDS",
                      help="The time of the cover frame in every video target, inside the trim")
    redo.add_argument("--captions", help="An .srt or .vtt file to burn into a video target, or none to take them off")
    for parser in (setup_check, listing, check, make):
        parser.add_argument("--json", action="store_true", help="Print the result as one JSON object")
    recent = subs.add_parser("jobs", help="List recent jobs in the output folder, newest first")
    recent.add_argument("--limit", type=int, default=20, help="Maximum number of jobs to show")


def _print_json(result: dict) -> None:
    # ASCII escapes keep the JSON valid UTF-8 even on terminals with a legacy encoding.
    print(json.dumps(result, allow_nan=False))


def run(args: argparse.Namespace) -> int:
    """Run one subcommand, print the result and return the exit code (0 only when everything is ready)."""
    try:
        with tools.session(), pipeline.scoped(output_dir=getattr(args, "out", None)):
            sub = getattr(args, "postkitty_command", None)
            if sub == "platforms":
                name = pipeline.ALIASES.get(args.name.lower(), args.name.lower())
                if name and name not in command.platforms.load_platforms():
                    print(f"postkitty: unknown platform {args.name!r}", file=sys.stderr)
                    return 2
                if args.json:
                    _print_json(command.targets_data(args.name))
                else:
                    print(command.targets(args.name))
                return 0
            if sub == "doctor":
                report = doctor.report(pipeline.jobs_dir())
                if args.json:
                    _print_json(report)
                else:
                    print(doctor.render_text(report))
                return 0 if report["ok"] else 1
            if sub == "check":
                return _check(args)
            if sub == "make":
                return _make(args)
            if sub == "redo":
                return _redo(args)
            if sub == "jobs":
                return _jobs(args)
    except (ValueError, KeyError, OSError, probe.ProbeError, pipeline.Unavailable, models.ModelUnavailable) as exc:
        message = tools.message(exc)
        if getattr(args, "json", False):
            message = " ".join(message.splitlines())
        print(f"postkitty: {message}", file=sys.stderr)
        return 2
    print(USAGE)
    return 2


def _check(args: argparse.Namespace) -> int:
    targets = [args.target] if args.target else pipeline.check_targets(args.file)
    if len(targets) != 1 and not (args.all_targets and targets):
        message = f"Give --target, one of: {', '.join(targets)}"
        if args.json:
            raise ValueError(message)
        print(message, file=sys.stderr)
        return 2
    results = [pipeline.check({"path": args.file, "target": target}) for target in targets]
    passed = all(result["pass"] for result in results)
    if args.json:
        every = {"file": results[0]["file"], "pass": passed, "targets": results}
        _print_json(every if args.all_targets else results[0])
    else:
        for result in results:
            print(command.check_text(result))
    return 0 if passed else 1


def _print_target(row: dict) -> None:
    detail = row.get("file") or row.get("reason") or "; ".join(row.get("problems", []))
    kept = row.get("kept")
    if kept and not row.get("file"):
        note = f"kept {kept}"
        detail = f"{detail} ({note})" if detail else note
    print(f"{row['target']:<20} {row['status']:<10} {detail}")


def _make(args: argparse.Namespace) -> int:
    text = Path(args.text_file).expanduser().read_text(encoding="utf-8-sig") if args.text_file else (args.text or "")
    wanted = [name.strip() for name in (args.platforms or "").split(",") if name.strip()]
    scan = pipeline.scan({"inputs": args.files, "text": text, "platforms": wanted})
    ready = True
    if not args.json:
        for note in scan["notes"]:
            print(f"note: {note}")
    text_results = {}
    if text.strip():
        written = pipeline.write({"job": scan["job"], "drafts": dict.fromkeys(scan["fit"], text),
                                  "split_threads": not args.no_split_threads})
        text_results = written["platforms"]
        for name, report in text_results.items():
            fits = report["ok"] or report["enforcement"] != "hard"
            if not args.json:
                state = "ready" if fits else f"over by {report['overflow']} {fit.unit_words(report['unit'])}"
                print(f"{name + ' text':<20} {state:<10} {', '.join(report['files'])}")
            ready = ready and fits
    planned = {plan["input"] for plan in scan["plan"]}
    override = {key: value for key in ("layout", "focus") if (value := getattr(args, key))}
    videos = {entry["id"] for entry in scan["inputs"] if entry["kind"] == "video"}
    video_only = {"captions": args.captions} if args.captions else {}
    if args.trim is not None:
        video_only["trim"] = args.trim
    if args.cover_at is not None:  # 0 is a valid time
        video_only["cover_at"] = args.cover_at
    if not videos & planned:
        reasons = {"captions": "--captions was not used, because captions apply",
                   "trim": "--trim was not used, because a trim applies",
                   "cover_at": "--cover-at was not used, because a cover time applies"}
        for key in video_only:
            note = f"{reasons[key]} to video targets only"
            if args.json:
                scan["notes"].append(note)
            else:
                print(f"note: {note}")
    overrides = {}
    for plan in scan["plan"]:
        extra = video_only if plan["input"] in videos else {}
        if override or extra:
            overrides[plan["id"]] = {**override, **extra}
    made = pipeline.make({"job": scan["job"], "overrides": overrides})
    for row in made["targets"]:
        if not args.json:
            _print_target(row)
        ready = ready and row["status"] in {"ready", "repaired"}
    if args.json:
        _print_json({"notes": scan["notes"], "text": text_results, "targets": made["targets"], "job_dir": scan["job_dir"]})
    else:
        print(f"job folder: {scan['job_dir']}")
    return 0 if ready else 1


def _redo(args: argparse.Namespace) -> int:
    override = {key: value for key in ("layout", "focus", "captions") if (value := getattr(args, key))}
    (row,) = pipeline.redo({"job": args.job, "target": args.target, **override})["targets"]
    _print_target(row)
    return 0 if row["status"] in {"ready", "repaired"} else 1


def _jobs(args: argparse.Namespace) -> int:
    folder = pipeline.jobs_dir()
    rows = job.list_jobs(folder, args.limit)
    if not rows:
        print(f"No jobs found in {folder}.")
        return 0
    width = max(len(row["id"]) for row in rows)
    for row in rows:
        counts = f"{row['ready']} ready, {row['failed']} failed or skipped"
        detail = "manifest.json is damaged" if row["error"] else counts
        print(f"{row['id']:<{width}}  {row['created']}  {detail}  {row['board'] or ''}".rstrip())
    return 0
