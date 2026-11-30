"""Older import path, kept so existing code keeps working.

New code should use::

    from capzy.solvers import tiktok
    outcome = await tiktok.solve(page)
"""
from capzy.solvers.tiktok import solve, solve_playwright, solve_playwright_async, solve_selenium

__all__ = ["solve", "solve_playwright", "solve_playwright_async", "solve_selenium"]
