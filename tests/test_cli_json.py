"""Machine-readable results from the terminal commands."""

import argparse
import json
from pathlib import Path

import pytest
from PIL import Image
from postkitty import cli


def run(*argv):
    parser = argparse.ArgumentParser(prog="hermes postkitty")
    cli.setup(parser)
    return cli.run(parser.parse_args(argv))


def read_result(capsys):
    captured = capsys.readouterr()
    assert captured.err == ""
    result = json.loads(captured.out)
    assert isinstance(result, dict)
    return result


def assert_error(capsys):
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("postkitty: ")
    assert len(captured.err.splitlines()) == 1
    return captured.err


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "équipe.jpg"
    Image.new("RGB", (1600, 900), "teal").save(path)
    return path


def test_make_json_reports_notes_text_targets_and_folder(out_dir, photo, stub_image_engine, capsys):
    assert run("make", str(photo), str(photo), "--text", "Bonjour 🐱", "--platforms", "x", "--json") == 0
    result = read_result(capsys)

    assert result["notes"] == ["équipe.jpg is the same file as in1; it is used once"]
    assert result["text"]["x"]["parts"][0]["text"] == "Bonjour 🐱"
    assert result["text"]["x"]["files"] == ["ready/x/post.txt"]
    (target,) = result["targets"]
    assert (target["target"], target["status"], target["file"]) == ("x_image", "ready", "ready/x/image.jpg")
    job_dir = Path(result["job_dir"])
    assert job_dir.parent == out_dir.resolve()
    assert (job_dir / target["file"]).is_file()


def test_make_json_preserves_text_failure_exit_code(out_dir, capsys):
    assert run("make", "--text", "word " * 900, "--platforms", "linkedin", "--json") == 1
    result = read_result(capsys)

    assert result["text"]["linkedin"]["overflow"] == 1500
    assert not result["text"]["linkedin"]["ok"]
    assert result["targets"] == []


def test_make_json_errors_leave_stdout_empty_even_after_scanning(out_dir, photo, capsys):
    assert run("make", str(photo), "--text", "A draft", "--platforms", "tiktok", "--json") == 2
    assert "no media targets were planned" in assert_error(capsys)


@pytest.mark.parametrize(("size", "expected_code"), [((1600, 900), 0), ((1, 1), 1)])
def test_check_json_preserves_verdict_and_exit_code(out_dir, tmp_path, capsys, size, expected_code):
    path = tmp_path / "équipe.jpg"
    Image.new("RGB", size, "teal").save(path)

    assert run("check", str(path), "--target", "x", "--json") == expected_code
    result = read_result(capsys)

    assert result["target"] == "x_image"
    assert Path(result["file"]) == path.resolve()
    assert result["pass"] is (expected_code == 0)


def test_check_json_requires_an_unambiguous_target(out_dir, photo, capsys):
    assert run("check", str(photo), "--json") == 2
    assert "Give --target" in assert_error(capsys)


def test_check_json_errors_are_one_stderr_line(out_dir, tmp_path, capsys):
    assert run("check", str(tmp_path / "missing\nfile.jpg"), "--target", "x", "--json") == 2
    assert_error(capsys)


def test_platforms_json_lists_target_limits_and_respects_filter(out_dir, capsys):
    assert run("platforms", "TikTok", "--json") == 0
    (name, platform), = read_result(capsys)["platforms"].items()
    assert (name, platform["label"]) == ("tiktok", "TikTok")
    target = platform["targets"]["tiktok"]
    assert (target["width"], target["height"], target["kind"]) == (1080, 1920, "video")
    assert target["limits"]["duration_max"]["value"] > 0

    assert run("platforms", "--json") == 0
    assert {"tiktok", "x"} <= read_result(capsys)["platforms"].keys()
    assert run("platforms", "no-such-platform", "--json") == 0
    assert read_result(capsys) == {"platforms": {}}


def test_doctor_json_reports_checked_items_and_uses_report_exit_code(out_dir, capsys):
    code = run("doctor", "--json")
    result = read_result(capsys)

    assert code == (0 if result["ok"] else 1)
    assert set(result["works"]) == {"text", "photos", "video", "captions"}
    assert any(item["id"] == "output_dir" and str(out_dir) in item["detail"] for item in result["items"])
