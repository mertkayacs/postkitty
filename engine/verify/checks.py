"""Check records, the checker registry and the file checks every target shares.

Media lanes register their own image and video checkers with ``register_checker``. This module
also contributes the generic file checks every target needs (existence, byte size, exact
dimensions, duration) so ``postkitty_check`` is useful before the media lanes load.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from math import gcd
from pathlib import Path
from typing import Any, Literal

from ..platforms import Spec, TargetSpec

Status = Literal["pass", "fail", "advisory", "skipped"]

_VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".mts", ".m2ts"}
_ASPECT_TOLERANCE = 0.005  # Pixel dimensions round published ratios, e.g. 1200x628 for 1.91:1.


@dataclass
class Check:
    id: str
    target: str
    status: Status
    hard: bool
    measured: Any
    expected: Any
    message: str
    source_url: str | None = None
    source_scope: str | None = None
    checked_on: str | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "target": self.target,
            "status": self.status,
            "hard": self.hard,
            "measured": self.measured,
            "expected": self.expected,
            "message": self.message,
            "source_url": self.source_url,
            "source_scope": self.source_scope,
            "checked_on": self.checked_on,
        }


@dataclass
class RenderResult:
    target: str
    file: Path
    width: int
    height: int
    duration: float | None
    bytes: int
    layout: dict = field(default_factory=dict)
    subjects_inside: float | None = None
    extra: dict = field(default_factory=dict)
    external: bool = False


Checker = Callable[[RenderResult, TargetSpec], list[Check]]

_CHECKERS: dict[str, list[Checker]] = {"image": [], "video": []}


def register_checker(kind: str, fn: Checker) -> None:
    if kind not in _CHECKERS:
        raise ValueError(f"unknown checker kind {kind!r}")
    _CHECKERS[kind].append(fn)


def _kind(result: RenderResult, target: TargetSpec) -> str:
    if target.kind in {"image", "video"}:
        return target.kind
    if result.file.suffix.lower() in _VIDEO_SUFFIXES:
        return "video"
    return "image"


def _status(failed: bool, hard: bool) -> Status:
    if not failed:
        return "pass"
    return "fail" if hard else "advisory"


def _spec_check(
    check_id: str,
    target: str,
    spec: Spec,
    measured: Any,
    expected: Any,
    message: str,
    failed: bool,
) -> Check:
    hard = spec.enforcement == "hard"
    return Check(
        id=check_id,
        target=target,
        status=_status(failed, hard),
        hard=hard,
        measured=measured,
        expected=expected,
        message=message,
        source_url=spec.source_url,
        source_scope=spec.source_scope,
        checked_on=spec.checked_on,
    )


def _aspect(ratio: str) -> float:
    width, height = ratio.split(":")
    return float(width) / float(height)


def published_size_checks(
    result: RenderResult, target: TargetSpec, kind: str, width: int, height: int
) -> list[Check]:
    """Return applicable outside-file limits, or no checks to use the exact render size."""
    if not result.external or not width or not height:
        return []

    checks = []
    aspect = width / height
    aspect_keys = ("aspect_min", "aspect_max", "aspect_range", "aspect_options")
    for key in ("dimension_min", "dimension_max", *aspect_keys):
        spec = target.limits.get(key)
        if spec is None:
            continue
        expected = spec.value
        measured = aspect
        if key == "dimension_min":
            measured = min(width, height)
            failed = measured < expected
        elif key == "dimension_max":
            measured = max(width, height)
            failed = measured > expected
        elif key == "aspect_min":
            failed = aspect < expected * (1 - _ASPECT_TOLERANCE)
        elif key == "aspect_max":
            failed = aspect > expected * (1 + _ASPECT_TOLERANCE)
        elif key == "aspect_range":
            low, high = map(_aspect, expected)
            failed = not low * (1 - _ASPECT_TOLERANCE) <= aspect <= high * (1 + _ASPECT_TOLERANCE)
        else:
            failed = not any(abs(aspect - option) / option <= _ASPECT_TOLERANCE for option in map(_aspect, expected))
        message = f"The file is {width}x{height}. The {key.replace('_', ' ')} for {target.id} is {expected}."
        checks.append(_spec_check(f"{kind}.{key}", target.id, spec, measured, expected, message, failed))

    # Side limits say which files fit. The render shape is only a hint.
    if (
        kind == "video"
        and checks
        and not any(key in target.limits for key in aspect_keys)
        and target.width
        and target.height
        and abs(aspect - target.aspect) / target.aspect > _ASPECT_TOLERANCE
    ):
        divisor = gcd(target.width, target.height)
        shape = f"{target.width // divisor}:{target.height // divisor}"
        checks.append(
            Check(
                id="video.render_aspect",
                target=target.id,
                status="advisory",
                hard=False,
                measured={"width": width, "height": height},
                expected=shape,
                message=f"The video is {width}x{height}. postkitty makes {shape} videos for {target.id}.",
            )
        )
    return checks


def baseline_checks(result: RenderResult, target: TargetSpec, kind: str) -> list[Check]:
    """Generic file checks, used while no media lane has registered a checker for ``kind``."""
    checks: list[Check] = []
    path = Path(result.file)
    if not path.is_file():
        return [
            Check(
                id="file.exists",
                target=target.id,
                status="fail",
                hard=True,
                measured=str(path),
                expected="an existing file",
                message="The output file does not exist.",
            )
        ]

    bytes_max = target.limits.get("bytes_max")
    if bytes_max is not None:
        measured = result.bytes if result.bytes is not None else path.stat().st_size
        checks.append(
            _spec_check(
                f"{kind}.bytes_max",
                target.id,
                bytes_max,
                measured,
                bytes_max.value,
                f"The file is {measured} bytes; {target.id} allows {bytes_max.value}.",
                measured > int(bytes_max.value),
            )
        )

    sizes = published_size_checks(result, target, kind, result.width, result.height)
    if sizes:
        checks.extend(sizes)
    elif target.width and target.height:
        failed = result.width != target.width or result.height != target.height
        checks.append(
            Check(
                id=f"{kind}.dimensions",
                target=target.id,
                status=_status(failed, True),
                hard=True,
                measured={"width": result.width, "height": result.height},
                expected={"width": target.width, "height": target.height},
                message=(
                    f"The file is {result.width}x{result.height}; "
                    f"{target.id} requires {target.width}x{target.height}."
                ),
            )
        )

    duration_max = target.limits.get("duration_max")
    if duration_max is not None and result.duration is not None:
        checks.append(
            _spec_check(
                f"{kind}.duration_max",
                target.id,
                duration_max,
                round(result.duration, 3),
                duration_max.value,
                f"The video is {result.duration:.1f} s; the maximum is {duration_max.value} s.",
                result.duration > float(duration_max.value),
            )
        )

    duration_min = target.limits.get("duration_min")
    if duration_min is not None and result.duration is not None:
        checks.append(
            _spec_check(
                f"{kind}.duration_min",
                target.id,
                duration_min,
                round(result.duration, 3),
                duration_min.value,
                f"The video is {result.duration:.1f} s; the minimum is {duration_min.value} s.",
                result.duration < float(duration_min.value),
            )
        )
    return checks


def run_checks(result: RenderResult, target: TargetSpec) -> list[Check]:
    """Run the registered checkers for the result's kind; fall back to generic file checks."""
    kind = _kind(result, target)
    if not Path(result.file).is_file():
        return baseline_checks(result, target, kind)
    registered = _CHECKERS.get(kind, [])
    if registered:
        return [check for checker in registered for check in checker(result, target)]
    checks = baseline_checks(result, target, kind)
    checks.append(
        Check(
            id="media.checks",
            target=target.id,
            status="skipped",
            hard=False,
            measured=None,
            expected=f"{kind} checks",
            message=f"The detailed {kind} checks are not available yet; only size and duration were checked.",
        )
    )
    return checks


def hard_pass(checks: list[Check]) -> bool:
    return not any(check.hard and check.status == "fail" for check in checks)


def failures(checks: list[Check]) -> list[Check]:
    return [check for check in checks if check.hard and check.status == "fail"]
