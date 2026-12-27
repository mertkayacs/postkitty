"""The /postkitty slash command and the ``hermes postkitty`` terminal command, both without the model."""

import argparse
import os
import re

import pytest
from PIL import Image
from postkitty import cli, command, tools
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
