"""The /postkitty slash command and the ``hermes postkitty`` terminal command, both without the model."""

import argparse
import json
import os
import re

import pytest
from PIL import Image
from postkitty import cli, command, tools
from postkitty.engine import job as jobs
from postkitty.engine import platforms


def parse(*argv):
    parser = argparse.ArgumentParser(prog="hermes postkitty")
    cli.setup(parser)
    return parser.parse_args(list(argv))


def wide_photo(folder, name="wide shot.jpg"):
    path = folder / name
    Image.new("RGB", (1600, 900), "teal").save(path)
    return path


def test_slash_check_says_the_verdict_in_plain_words(out_dir, tmp_path):
    photo = wide_photo(tmp_path)
    passing = command.handle(f"check {photo} x")
    assert "wide shot.jpg" in passing and "x_image" in passing and "does not pass" not in passing
    assert "tiktok takes videos" in command.handle(f'check "{photo}" tiktok')
    assert command.handle("check").startswith("Usage: /postkitty check")
    assert "not found" in command.handle(f"check {tmp_path / 'nope.mp4'} tiktok")


def test_slash_check_asks_for_the_target_and_falls_back_to_a_usage_line(out_dir, tmp_path, monkeypatch):
    photo = wide_photo(tmp_path)
    asked = {}

    class Ctx:
        def ask_choice(self, question, choices):
            asked.update(question=question, choices=choices)
            return "x_image"

        def get_config(self, key, default=None):
            return default

    monkeypatch.setattr(tools, "_CTX", Ctx())
    assert "for x_image." in command.handle(f"check {photo}")
    assert "x_image" in asked["choices"] and "tiktok" not in asked["choices"] and "wide shot.jpg" in asked["question"]
    monkeypatch.setattr(tools, "_CTX", None)  # an older Hermes has no ask_choice
    usage = command.handle(f"check {photo}")
    assert usage.startswith("Usage: /postkitty check") and "x_image" in usage


def test_slash_overview_lists_every_platform_and_only_commands_that_exist():
    overview = command.handle("")
    assert all(f"{platform.label}:" in overview for platform in platforms.load_platforms().values())
    assert command.DOCS in overview
    assert set(re.findall(r"/postkitty ([a-z]+)", overview)) == {"check", "doctor"}
    one = command.handle("tiktok")
    assert one.startswith("TikTok:") and "X:" not in one and command.DOCS not in one
    assert command.handle("zzz") == "No matching platform."


def test_slash_overview_reports_unknown_names_after_matching_platforms():
    single = command.handle("x")
    assert command.handle("x tictok") == single + "\nUnknown platforms: tictok."
    assert command.handle("twitter tictok zzz tictok") == single + "\nUnknown platforms: tictok, zzz."
    assert command.handle("tictok") == "No matching platform."
    assert command.handle("twitter") == single
    assert command.handle("platforms") == command.handle("")
    # Terminal and structured platform listings do not include the slash command's warning.
    assert command.targets("x tictok") == command.targets("x")
    assert command.targets_data("x tictok") == command.targets_data("x")


def test_cli_make_counts_the_text_as_given_and_exits_zero_when_everything_is_ready(out_dir, capsys):
    assert cli.run(parse("make", "--text", "Hello from the terminal", "--platforms", "x,bluesky")) == 0
    out = capsys.readouterr().out
    assert "x text" in out and "ready/x/post.txt" in out and "bluesky text" in out and "job folder:" in out
    assert cli.run(parse("make", "--text", "word " * 900, "--platforms", "linkedin")) == 1
    assert "linkedin text" in (out := capsys.readouterr().out) and "over by 1500 characters" in out


def test_cli_make_no_split_threads_fails_instead_of_splitting(tmp_path, capsys):
    long_x = " ".join(["word"] * 70)
    split_out = tmp_path / "split"
    no_split_out = tmp_path / "no-split"
    assert cli.run(parse("make", "--text", long_x, "--platforms", "x", "--out", str(split_out))) == 0
    out = capsys.readouterr().out
    assert "x text" in out and "ready/x/thread.txt" in out
    assert len(list(split_out.glob("*/ready/x/thread.txt"))) == 1

    args = parse("make", "--text", long_x, "--platforms", "x", "--no-split-threads", "--out", str(no_split_out))
    assert cli.run(args) == 1
    out = capsys.readouterr().out
    assert any(line.startswith("x text") and "over by 69 weighted characters" in line for line in out.splitlines())
    assert list(no_split_out.glob("*/ready/x/*")) == []

    li_text = "word " * 900
    li_split, li_no_split = tmp_path / "li-split", tmp_path / "li-no-split"
    assert cli.run(parse("make", "--text", li_text, "--platforms", "linkedin", "--out", str(li_split))) == 1
    default_lines = capsys.readouterr().out.splitlines()
    args = parse("make", "--text", li_text, "--platforms", "linkedin", "--no-split-threads", "--out", str(li_no_split))
    assert cli.run(args) == 1
    no_split_lines = capsys.readouterr().out.splitlines()
    assert default_lines[:-1] == no_split_lines[:-1]
    assert "over by 1500 characters" in default_lines[0]
    assert list(li_split.glob("*/ready/linkedin/*")) == []
    assert list(li_no_split.glob("*/ready/linkedin/*")) == []


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_cli_make_reads_the_post_from_a_utf8_text_file(out_dir, tmp_path, capsys, encoding):
    post = "Héllo from the terminal 🐱"
    draft = tmp_path / "post.txt"
    draft.write_text(post, encoding=encoding)
    assert cli.run(parse("make", "--text-file", str(draft), "--platforms", "x,bluesky")) == 0
    out = capsys.readouterr().out
    assert "x text" in out and "ready/x/post.txt" in out
    written = list(out_dir.glob("*/ready/*/post.txt"))
    assert {path.parent.name for path in written} == {"x", "bluesky"}
    assert all(path.read_text(encoding="utf-8") == post + "\n" for path in written)


def test_cli_make_reports_an_unreadable_text_file_without_a_traceback(out_dir, tmp_path, capsys):
    assert cli.run(parse("make", "--text-file", str(tmp_path), "--platforms", "x")) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("postkitty: ") and captured.err.count("\n") == 1


@pytest.mark.skipif(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, reason="POSIX permissions needed")
def test_cli_make_reports_a_permission_denied_text_file_without_a_traceback(out_dir, tmp_path, capsys):
    draft = tmp_path / "post.txt"
    draft.write_text("not readable", encoding="utf-8")
    draft.chmod(0o000)
    try:
        assert cli.run(parse("make", "--text-file", str(draft), "--platforms", "x")) == 2
    finally:
        draft.chmod(0o600)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("postkitty: ") and captured.err.count("\n") == 1


def test_cli_make_keeps_missing_and_invalid_utf8_text_file_errors(out_dir, tmp_path, capsys):
    invalid = tmp_path / "invalid.txt"
    invalid.write_bytes(b"\xff")
    for path in (tmp_path / "missing.txt", invalid):
        assert cli.run(parse("make", "--text-file", str(path), "--platforms", "x")) == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err.startswith("postkitty: ") and captured.err.count("\n") == 1


def test_cli_make_renders_every_target_with_the_layout_given(out_dir, tmp_path, capsys, stub_image_engine):
    photo = wide_photo(tmp_path, "team.jpg")
    assert cli.run(parse("make", str(photo), "--platforms", "x", "--layout", "pad", "--out", str(tmp_path / "jobs"))) == 0
    out = capsys.readouterr().out
    assert "x_image" in out and "ready/x/image.jpg" in out and str(tmp_path / "jobs") in out
    assert stub_image_engine[-1] == ("x_image", "pad")


def test_cli_check_and_platforms(out_dir, tmp_path, capsys):
    photo = wide_photo(tmp_path)
    assert cli.run(parse("check", str(photo), "--target", "x")) == 0
    assert "passes" in capsys.readouterr().out
    assert cli.run(parse("check", str(photo), "--target", "tiktok")) == 2
    assert "takes videos" in capsys.readouterr().err
    assert cli.run(parse("check", str(photo))) == 2
    assert "Give --target" in capsys.readouterr().err
    assert cli.run(parse("platforms", "tiktok")) == 0
    assert capsys.readouterr().out.startswith("TikTok:")
    assert cli.run(parse("platforms")) == 0
    assert "Try saying" not in (listing := capsys.readouterr().out) and "tiktok: 1080x1920 video" in listing
    assert cli.run(parse("platforms", "zzz")) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err.startswith("postkitty:") and len(captured.err.splitlines()) == 1
    assert cli.run(parse("platforms", "yt")) == 0
    assert capsys.readouterr().out.startswith("YouTube")
    assert cli.run(parse()) == 2


def test_doctor_shows_the_setup_check_from_the_chat_and_the_terminal(out_dir, capsys):
    chat = command.handle("doctor")
    assert chat.startswith("```\npostkitty doctor") and "Output folder" in chat and str(out_dir) in chat
    code = cli.run(parse("doctor"))
    rows = capsys.readouterr().out.splitlines()
    assert "Output folder" in "\n".join(rows) and code == (1 if any(row.startswith("no ") for row in rows) else 0)


def test_cli_make_gives_captions_to_video_targets_only(out_dir, capsys, monkeypatch):
    from postkitty.engine import pipeline

    scanned = {"job": "j", "job_dir": "/jobs/j", "notes": [], "fit": {},
               "inputs": [{"id": "in1", "kind": "image"}, {"id": "in2", "kind": "video"}],
               "plan": [{"id": "x_image", "input": "in1"}, {"id": "tiktok", "input": "in2"}]}
    seen = {}
    monkeypatch.setattr(pipeline, "scan", lambda args: scanned)
    monkeypatch.setattr(pipeline, "make", lambda args: seen.update(args) or {"targets": []})
    assert cli.run(parse("make", "a.jpg", "b.mp4", "--captions", "talk.srt", "--layout", "pad")) == 0
    assert seen["overrides"] == {"x_image": {"layout": "pad"}, "tiktok": {"layout": "pad", "captions": "talk.srt"}}


def test_cli_make_notes_captions_that_no_target_uses(out_dir, tmp_path, capsys, stub_image_engine):
    photo = wide_photo(tmp_path, "team.jpg")
    assert cli.run(parse("make", str(photo), "--platforms", "x", "--captions", "talk.srt")) == 0
    notes = [line for line in capsys.readouterr().out.splitlines() if line.startswith("note:") and "captions" in line]
    assert notes == ["note: --captions was not used, because captions apply to video targets only"]
    assert cli.run(parse("make", str(photo), "--platforms", "x")) == 0
    assert "note: --captions" not in capsys.readouterr().out


@pytest.mark.parametrize(("options", "expected"), [
    (("--trim", "2", "8", "--cover-at", "3"), {"trim": [2, 8], "cover_at": 3}),
    (("--cover-at", "0"), {"cover_at": 0}),
])
def test_cli_make_gives_trim_and_cover_to_every_video_target_only(out_dir, monkeypatch, options, expected):
    from postkitty.engine import pipeline

    scanned = {"job": "j", "job_dir": "/jobs/j", "notes": [], "fit": {},
               "inputs": [{"id": "in1", "kind": "image"}, {"id": "in2", "kind": "video"}],
               "plan": [{"id": "x_image", "input": "in1"}, {"id": "tiktok", "input": "in2"},
                        {"id": "x_video", "input": "in2"}]}
    seen = {}
    monkeypatch.setattr(pipeline, "scan", lambda args: scanned)
    monkeypatch.setattr(pipeline, "make", lambda args: seen.update(args) or {"targets": []})
    assert cli.run(parse("make", "a.jpg", "b.mp4", *options)) == 0
    assert seen["overrides"] == {"tiktok": expected, "x_video": expected}


@pytest.mark.parametrize(("options", "message"), [
    (("--trim", "8", "2"), "trim must be"),
    (("--cover-at", "-1"), "cover_at must be"),
    (("--trim", "2", "8", "--cover-at", "9"), "outside the trim"),
])
def test_cli_make_refuses_bad_trim_and_cover_times_before_rendering(out_dir, capsys, monkeypatch, options, message):
    from postkitty.engine import pipeline

    job = jobs.create_job(out_dir, ["clip.mp4"])
    plan = [{"id": "tiktok", "input": "in1"}]
    jobs.write_json(job.work / "scan.json", {"targets": plan})
    scanned = {"job": job.id, "job_dir": str(job.root), "notes": [], "fit": {},
               "inputs": [{"id": "in1", "kind": "video"}], "plan": plan}
    builds = []
    monkeypatch.setattr(pipeline, "scan", lambda args: scanned)
    monkeypatch.setattr(pipeline, "_build", lambda *args: builds.append(args) or {"targets": []})
    assert cli.run(parse("make", "clip.mp4", *options)) == 2
    assert message in capsys.readouterr().err
    assert not builds, "nothing may render when a time is rejected"


def test_cli_make_notes_trim_and_cover_that_no_target_uses(out_dir, tmp_path, capsys, stub_image_engine):
    options = ("make", str(wide_photo(tmp_path)), "--platforms", "x", "--trim", "2", "8", "--cover-at", "0")
    expected = ["--trim was not used, because a trim applies to video targets only",
                "--cover-at was not used, because a cover time applies to video targets only"]
    assert cli.run(parse(*options)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if "was not used" in line] == [f"note: {note}" for note in expected]
    assert cli.run(parse(*options, "--json")) == 0
    notes = json.loads(capsys.readouterr().out)["notes"]
    assert [note for note in notes if "was not used" in note] == expected


def test_slash_check_keeps_the_backslashes_of_a_windows_path(out_dir):
    reply = command.handle(r"check C:\Users\me\clip.mp4 tiktok")
    assert r"C:\Users\me\clip.mp4" in reply
    assert r"C:\My Clips\a b.mp4" in command.handle(r'check "C:\My Clips\a b.mp4" tiktok')


def test_unused_captions_print_a_note_in_text_mode(tmp_path, out_dir, capsys):
    photo = wide_photo(tmp_path)
    assert cli.run(parse("make", str(photo), "--platforms", "x", "--captions", "talk.srt")) == 0
    note = "note: --captions was not used, because captions apply to video targets only"
    assert capsys.readouterr().out.splitlines().count(note) == 1


def test_check_text_reports_skipped_checks_without_changing_the_verdict():
    result = {"file": "clip.mp4", "target": "tiktok", "pass": True, "checks": "all checks pass"}
    verdict = "clip.mp4 passes every check that blocks an upload for tiktok."
    assert command.check_text(result) == verdict

    result["checks"] = [{"status": "skipped", "message": "Codec unavailable."}]
    assert command.check_text(result).splitlines() == [verdict, "  Not checked: Codec unavailable."]

    result["pass"] = False
    result["checks"].extend(
        [
            {"status": "fail", "hard": True, "message": "Too long."},
            {"status": "advisory", "message": "Try a shorter clip."},
            {"status": "skipped", "message": "No metadata."},
        ]
    )
    assert command.check_text(result).splitlines() == [
        "clip.mp4 does not pass for tiktok.",
        "  Fix: Too long.",
        "  Advice: Try a shorter clip.",
        "  Not checked: Codec unavailable.",
        "  Not checked: No metadata.",
    ]


def test_cli_jobs_empty_and_missing_output_folder(out_dir, capsys):
    assert not out_dir.exists()
    assert cli.run(parse("jobs")) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and str(out_dir) in lines[0]

    out_dir.mkdir()
    assert cli.run(parse("jobs")) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and str(out_dir) in lines[0]


def test_cli_jobs_lists_recent_jobs_with_counts_board_and_damaged_manifest(out_dir, capsys):
    bad = jobs.create_job(out_dir, [], "bad")
    bad.manifest_path.write_bytes(b"")
    os.utime(bad.manifest_path, (1_700_000_000, 1_700_000_000))

    older = jobs.create_job(out_dir, [], "older")
    manifest = jobs.load_manifest(older)
    manifest["created"] = "2026-01-01T10:00:00+00:00"
    manifest["targets"] = [
        {"id": "x_image", "status": "ready"},
        {"id": "tiktok", "status": "repaired"},
        {"id": "instagram_reel", "status": "failed"},
        {"id": "youtube_short", "status": "skipped"},
    ]
    jobs.save_manifest(older, manifest)
    board = older.root / "board.html"
    board.write_text("<html></html>", encoding="utf-8")

    newer = jobs.create_job(out_dir, [], "newer")
    manifest = jobs.load_manifest(newer)
    manifest["created"] = "2026-01-02T10:00:00+00:00"
    manifest["targets"] = [{"id": "x_image", "status": "ready"}]
    jobs.save_manifest(newer, manifest)

    assert cli.run(parse("jobs")) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    assert newer.id in lines[0] and "2026-01-02T10:00:00+00:00" in lines[0]
    assert "1 ready, 0 failed or skipped" in lines[0] and "board.html" not in lines[0]
    assert older.id in lines[1] and "2026-01-01T10:00:00+00:00" in lines[1]
    assert "2 ready, 2 failed or skipped" in lines[1] and str(board) in lines[1]
    assert bad.id in lines[2] and "damaged" in lines[2]


def test_cli_jobs_limit_and_usage(out_dir, capsys):
    for _ in range(25):
        jobs.create_job(out_dir, [], "post")

    assert cli.run(parse("jobs")) == 0
    assert len(capsys.readouterr().out.splitlines()) == 20

    assert cli.run(parse("jobs", "--limit", "5")) == 0
    assert len(capsys.readouterr().out.splitlines()) == 5

    assert cli.run(parse("jobs", "--limit", "0")) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err.startswith("postkitty:") and len(captured.err.splitlines()) == 1

    assert cli.run(parse()) == 2
    assert "jobs" in capsys.readouterr().out


@pytest.mark.parametrize("status,detail_key,detail,code", [
    ("ready", "file", "ready/x/image.jpg", 0),
    ("repaired", "file", "ready/x/image.jpg", 0),
    ("failed", "problems", ["Too large."], 1),
    ("skipped", "reason", "Photos cannot be made here.", 1),
])
def test_cli_redo_calls_pipeline_redo_and_prints_row(out_dir, capsys, monkeypatch, status, detail_key, detail, code):
    from postkitty.engine import pipeline

    calls = []
    monkeypatch.setattr(pipeline, "redo", lambda args: calls.append(args) or {
        "targets": [{"target": "x_image", "status": status, detail_key: detail}],
    })
    assert cli.run(parse("redo", "job-1", "x_image", "--layout", "pad")) == code
    assert calls == [{"job": "job-1", "target": "x_image", "layout": "pad"}]
    lines = capsys.readouterr().out.splitlines()
    expected = "; ".join(detail) if isinstance(detail, list) else detail
    assert len(lines) == 1
    assert "x_image" in lines[0] and status in lines[0] and expected in lines[0]


@pytest.mark.parametrize("detail_key,detail", [
    ("reason", "could not be rendered: focus person is not present"),
    ("problems", ["Too large."]),
])
def test_cli_redo_prints_kept_file_beside_failure_detail(out_dir, capsys, monkeypatch, detail_key, detail):
    from postkitty.engine import pipeline

    monkeypatch.setattr(pipeline, "redo", lambda args: {
        "targets": [{"target": "x_image", "status": "failed", detail_key: detail, "kept": "ready/x/image.jpg"}],
    })
    assert cli.run(parse("redo", "job-1", "x_image", "--layout", "pad")) == 1
    lines = capsys.readouterr().out.splitlines()
    expected = "; ".join(detail) if isinstance(detail, list) else detail
    assert len(lines) == 1
    assert "x_image" in lines[0] and "failed" in lines[0]
    assert expected in lines[0] and "kept ready/x/image.jpg" in lines[0]


def test_cli_redo_forwards_focus_and_captions(out_dir, capsys, monkeypatch):
    from postkitty.engine import pipeline

    calls = []
    monkeypatch.setattr(pipeline, "redo", lambda args: calls.append(args) or {
        "targets": [{"target": "tiktok", "status": "ready", "file": "ready/tiktok/video.mp4"}],
    })
    assert cli.run(parse("redo", "job-1", "tiktok", "--focus", "person:1", "--captions", "talk.srt")) == 0
    assert calls == [{"job": "job-1", "target": "tiktok", "focus": "person:1", "captions": "talk.srt"}]
    assert "tiktok" in capsys.readouterr().out


def test_cli_redo_on_a_real_job_and_its_errors(out_dir, tmp_path, capsys, stub_image_engine):
    photo = wide_photo(tmp_path, "team.jpg")
    assert cli.run(parse("make", str(photo), "--platforms", "x")) == 0
    capsys.readouterr()
    job_id = next(out_dir.iterdir()).name
    assert cli.run(parse("redo", job_id, "x_image", "--layout", "pad")) == 0
    assert "ready/x/" in capsys.readouterr().out
    captions = tmp_path / "talk.srt"
    captions.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n", encoding="utf-8")
    for argv in (
        ("redo", job_id, "x_image"),
        ("redo", "no-such-job", "x_image", "--layout", "pad"),
        ("redo", job_id, "tiktok", "--layout", "pad"),
        ("redo", job_id, "x_image", "--captions", str(captions)),
    ):
        assert cli.run(parse(*argv)) == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err.startswith("postkitty: ") and captured.err.count("\n") == 1
    assert cli.run(parse()) == 2
    assert "redo" in capsys.readouterr().out


def test_cli_check_all_targets_checks_every_photo_target_in_order(out_dir, tmp_path, capsys):
    from postkitty.engine import pipeline

    photo = wide_photo(tmp_path)
    expected = pipeline.check_targets(str(photo))
    assert len(expected) > 1 and "x_image" in expected and "tiktok" not in expected

    assert cli.run(parse("check", str(photo), "--all-targets")) == 1
    verdicts = [line for line in capsys.readouterr().out.splitlines() if line.startswith("wide shot.jpg ")]
    assert [re.search(r"for (\w+)\.$", line).group(1) for line in verdicts] == expected
    assert "wide shot.jpg passes every check that blocks an upload for x_image." in verdicts
    assert "wide shot.jpg does not pass for instagram_story." in verdicts

    assert cli.run(parse("check", str(photo), "--all-targets", "--json")) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["file"] == str(photo.resolve())
    assert payload["pass"] is False
    assert [item["target"] for item in payload["targets"]] == expected
    assert all({"file", "target", "pass", "checks"} <= item.keys() for item in payload["targets"])
    by_target = {item["target"]: item["pass"] for item in payload["targets"]}
    assert by_target["x_image"] is True and by_target["instagram_story"] is False


def test_cli_check_all_targets_exits_zero_when_every_target_passes(out_dir, capsys, monkeypatch):
    from postkitty.engine import pipeline

    monkeypatch.setattr(pipeline, "check_targets", lambda path: ["instagram_feed", "x_image"])
    monkeypatch.setattr(pipeline, "check", lambda args: {
        "file": args["path"], "target": args["target"], "pass": True, "checks": "all checks pass"})
    assert cli.run(parse("check", "photo.jpg", "--all-targets")) == 0
    assert len(capsys.readouterr().out.splitlines()) == 2
    assert cli.run(parse("check", "photo.jpg", "--all-targets", "--json")) == 0
    assert json.loads(capsys.readouterr().out)["pass"] is True


def test_cli_check_all_targets_errors(out_dir, tmp_path, capsys, monkeypatch):
    from postkitty.engine import pipeline

    with pytest.raises(SystemExit) as exc:
        parse("check", "photo.jpg", "--target", "x", "--all-targets")
    assert exc.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err

    assert cli.run(parse("check", str(tmp_path / "missing.jpg"), "--all-targets")) == 2
    assert capsys.readouterr().err.startswith("postkitty: ")

    monkeypatch.setattr(pipeline, "check_targets", lambda path: [])
    assert cli.run(parse("check", "photo.jpg", "--all-targets")) == 2
