"""Print the current account balance, handy for billing health checks.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python balance_check.py
"""

from capzy import CapzyClient

capzy = CapzyClient()  # reads CAPZY_API_KEY

print(f"balance: ${capzy.get_balance():.4f}")
