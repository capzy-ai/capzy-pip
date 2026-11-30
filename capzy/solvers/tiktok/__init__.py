"""TikTok browser solver. See :mod:`capzy.solvers.tiktok.solver`."""
from capzy.solvers.tiktok.solver import (
    solve,
    solve_playwright,
    solve_playwright_async,
    solve_selenium,
)

__all__ = ["solve", "solve_playwright", "solve_playwright_async", "solve_selenium"]
