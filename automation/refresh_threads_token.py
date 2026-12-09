import datetime
import os
import requests

TOKEN = os.getenv("THREADS_ACCESS_TOKEN", "").strip()
FORCE_REFRESH = os.getenv("FORCE_REFRESH", "").strip() == "1"


def main():
    if not TOKEN:
        print("[Threads Refresh] THREADS_ACCESS_TOKEN not set. Skipping.")
        return

    # 60-day token only needs weekly refresh (Sundays) to avoid unnecessary API calls
    today_utc = datetime.datetime.now(datetime.timezone.utc)
    if not FORCE_REFRESH and today_utc.weekday() != 6:
        print("[Threads Refresh] Skipping (runs weekly on Sundays UTC to avoid excessive refresh calls).")
        return

    resp = requests.get(
        "https://graph.threads.net/refresh_access_token",
        params={"grant_type": "th_refresh_token", "access_token": TOKEN},
        timeout=20,
    )
    if resp.status_code == 200:
        data = resp.json()
        days = int(data.get("expires_in", 0)) // 86400
        print(f"[Threads Refresh] Token is healthy and refreshed (~{days} days remaining).")
    else:
        print(f"[Threads Refresh] Notice ({resp.status_code}): {resp.text}")
        if "5258005" in resp.text:
            print(
                "[Threads Refresh] Action required: Meta returned error_subcode 5258005 (API access blocked). "
                "Check your Meta Developer App status / Threads account permissions and regenerate THREADS_ACCESS_TOKEN."
            )


if __name__ == "__main__":
    main()
