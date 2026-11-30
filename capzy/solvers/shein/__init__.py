"""Shein browser solver. See :mod:`capzy.solvers.shein.solver`."""
from capzy.solvers.shein.solver import (
    solve,
    solve_playwright,
    solve_playwright_async,
    solve_selenium,
)

__all__ = ["solve", "solve_playwright", "solve_playwright_async", "solve_selenium"]
