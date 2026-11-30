"""Result objects returned by the browser solvers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional


@dataclass
class Attempt:
    """One try at the captcha.

    Attributes:
        number: 1-based attempt number.
        captcha_type: what was detected, e.g. ``"whirl"``, ``"slide"``, ``"3d"``.
        task_id: the Capzy task used, when one was created.
        solution: the answer Capzy returned.
        passed: True when the widget accepted the answer.
        error: why the attempt failed, when it did.
        candidate: for Shopee, which ranked answer was tried (0 = best).
    """
    number: int
    captcha_type: Optional[str] = None
    task_id: Optional[str] = None
    solution: Optional[dict] = None
    passed: bool = False
    error: Optional[str] = None
    candidate: int = 0


@dataclass
class SolveOutcome:
    """What a browser solver did. Truthy when the captcha was solved.

    Attributes:
        status: ``"solved"``, ``"failed"`` (attempts used up or stopped by your
            ``on_attempt`` callback) or ``"no_captcha"`` (nothing to solve).
        captcha_type: the last type detected.
        attempts: every attempt, in order.
    """
    status: str
    captcha_type: Optional[str] = None
    attempts: List[Attempt] = field(default_factory=list)

    @property
    def solved(self) -> bool:
        return self.status == "solved"

    @property
    def task_ids(self) -> list[str]:
        return [a.task_id for a in self.attempts if a.task_id]

    @property
    def error(self) -> Optional[str]:
        """The last attempt's error, if the solve did not succeed."""
        if self.solved:
            return None
        if self.status == "no_captcha":
            return "no captcha found on the page"
        return next((a.error for a in reversed(self.attempts) if a.error), None)

    def __bool__(self) -> bool:
        return self.solved


OnAttempt = Optional[Callable[[Attempt], Any]]


def notify(on_attempt: OnAttempt, attempt: Attempt) -> bool:
    """Call the user's callback. Returns False when it asked to stop retrying."""
    if on_attempt is None:
        return True
    return on_attempt(attempt) is not False
