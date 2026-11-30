"""Generate Akamai BMP mobile sensors for the X-acf-sensor-data header.

Akamai Bot Manager Premier protects native iOS and Android apps with a
sensor the app's SDK sends in the X-acf-sensor-data header. This task
generates those sensors server-side, with no device or browser. For
websites (the _abck cookie), use akamai_web.py instead.

Run:
    pip install capzy
    export CAPZY_API_KEY="capzy_..."
    python akamai_bmp.py
"""

import os

from capzy import CapzyClient

PROXY = os.environ.get("CAPZY_PROXY")  # optional: "http://user:pass@host:port"

capzy = CapzyClient()  # reads CAPZY_API_KEY

solution = capzy.solve(
    type="AntiAkamaiBMPTask" if PROXY else "AntiAkamaiBMPTaskProxyLess",
    proxy=PROXY,
    package_name="com.example.app",  # the protected app's bundle ID
    version="3.3.4",                 # Akamai BMP SDK version bundled in the app
    platform="android",              # "android" (default) or "ios"
    count=2,                         # sensors to generate in one task (1 to 50)
)

print("deviceId:", solution["deviceId"])
print("sensors: ", len(solution["sensors"]))
print("device:  ", solution.get("brand"), solution.get("model"), solution.get("androidVersion"))

# Send one sensor per request in the X-acf-sensor-data header. The sensor
# describes the device above (hardware / iosVersion on iOS), so keep your
# request's User-Agent consistent with it. Pass device_id=solution["deviceId"]
# on later tasks to keep the same device for the whole session.
print("X-acf-sensor-data:", solution["sensors"][0][:80], "...")
