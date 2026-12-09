"""Auto-reply to Threads comments in natural Taiwanese casual voice (zh-TW)."""

import os
import time

import requests

from reply_llm import (
    can_reply_to_user,
    generate_reply,
    load_replied_state,
    record_user_reply,
    save_replied_state,
)

MAX_REPLIES_PER_RUN = 5
GRAPH_BASE = "https://graph.threads.net/v1.0"


def main():
    user_id = os.getenv("THREADS_USER_ID", "").strip()
    token = os.getenv("THREADS_ACCESS_TOKEN", "").strip()
    dry_run = os.getenv("DRY_RUN", "").strip().lower() in ("1", "true", "yes")

    if not user_id or not token:
        print("[Threads Reply] THREADS_USER_ID or THREADS_ACCESS_TOKEN not set. Skipping.")
        return

    # 1. Identify own username to skip self-replies
    me_resp = requests.get(
        f"{GRAPH_BASE}/{user_id}",
        params={"fields": "id,username", "access_token": token},
        timeout=20,
    )
    if me_resp.status_code != 200:
        print(f"[Threads Reply] Failed to fetch profile ({me_resp.status_code}): {me_resp.text}")
        return
    my_username = (me_resp.json().get("username") or "").lower()

    # 2. Fetch recent own threads
    posts_resp = requests.get(
        f"{GRAPH_BASE}/{user_id}/threads",
        params={"fields": "id,text,timestamp", "limit": 10, "access_token": token},
        timeout=20,
    )
    if posts_resp.status_code != 200:
        print(f"[Threads Reply] Failed to list threads ({posts_resp.status_code}): {posts_resp.text}")
        return

    posts = posts_resp.json().get("data", [])
    state = load_replied_state()
    replied = set(state.get("threads", []))

    replied_count = 0
    candidate_count = 0

    for post in posts:
        if replied_count >= MAX_REPLIES_PER_RUN:
            break

        post_id = post.get("id", "")
        post_text = post.get("text", "")
        if not post_id:
            continue

        # 3. Fetch replies to this post
        rep_resp = requests.get(
            f"{GRAPH_BASE}/{post_id}/replies",
            params={
                "fields": "id,text,username,timestamp,hide_status",
                "reverse": "true",
                "access_token": token,
            },
            timeout=20,
        )
        if rep_resp.status_code != 200:
            err_txt = rep_resp.text
            if "permission" in err_txt.lower() or rep_resp.status_code in (400, 403):
                print(
                    f"[Threads Reply] Missing Threads replies permission ({rep_resp.status_code}): {err_txt}\n"
                    "[Threads Reply] Tip: Enable 'threads_read_replies' & 'threads_manage_replies' in Meta Developer App "
                    "and update THREADS_ACCESS_TOKEN."
                )
                return
            print(f"[Threads Reply] Replies fetch failed for {post_id}: {err_txt}")
            continue

        replies = rep_resp.json().get("data", [])
        for r in replies:
            if replied_count >= MAX_REPLIES_PER_RUN:
                break

            rid = r.get("id", "")
            r_text = (r.get("text") or "").strip()
            r_user = (r.get("username") or "someone").strip()
            hide_status = r.get("hide_status", "")

            if not rid or not r_text or rid in replied:
                continue
            if r_user.lower() == my_username:
                continue
            if hide_status and hide_status != "NOT_HUSHED":
                continue

            if not can_reply_to_user(state, "threads", post_id, r_user.lower()):
                print(f"[Threads Reply] Loop guard: already replied max times to @{r_user} on {post_id}")
                if not dry_run:
                    state["threads"].append(rid)
                    replied.add(rid)
                    save_replied_state(state)
                continue

            candidate_count += 1
            reply_text = generate_reply("threads", post_text, r_text, r_user)
            if not reply_text:
                continue

            if dry_run:
                print(f"[Threads Reply][DRY_RUN] Would reply to @{r_user} ({r_text[:60]!r}) -> {reply_text!r}")
                replied_count += 1
                continue

            # Step A: Create reply container
            create_resp = requests.post(
                f"{GRAPH_BASE}/{user_id}/threads",
                data={
                    "media_type": "TEXT",
                    "text": reply_text,
                    "reply_to_id": rid,
                    "access_token": token,
                },
                timeout=25,
            )
            if create_resp.status_code != 200:
                print(f"[Threads Reply] Create reply container failed ({create_resp.status_code}): {create_resp.text}")
                continue
            creation_id = create_resp.json().get("id")

            # Wait briefly so Meta's container is ready before publishing (avoids 4279009 Media Not Found)
            time.sleep(2)

            # Step B: Publish reply container (with 1 retry if container is still propagating)
            pub_resp = requests.post(
                f"{GRAPH_BASE}/{user_id}/threads_publish",
                data={"creation_id": creation_id, "access_token": token},
                timeout=25,
            )
            if pub_resp.status_code != 200 and "4279009" in pub_resp.text:
                time.sleep(4)
                pub_resp = requests.post(
                    f"{GRAPH_BASE}/{user_id}/threads_publish",
                    data={"creation_id": creation_id, "access_token": token},
                    timeout=25,
                )
            if pub_resp.status_code == 200:
                print(f"[Threads Reply] Replied to @{r_user} ({rid}): {reply_text}")
                state["threads"].append(rid)
                replied.add(rid)
                record_user_reply(state, "threads", post_id, r_user.lower())
                save_replied_state(state)
                replied_count += 1
                time.sleep(3)
            else:
                print(f"[Threads Reply] Publish failed ({pub_resp.status_code}): {pub_resp.text}")

    print(f"[Threads Reply] Done. Candidates: {candidate_count}, Replied: {replied_count} (dry_run={dry_run}).")


if __name__ == "__main__":
    main()
