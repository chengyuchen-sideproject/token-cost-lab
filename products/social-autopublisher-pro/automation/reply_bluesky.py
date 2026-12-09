"""Auto-reply to Bluesky replies & mentions in a natural solo-dev voice."""

import datetime
import os
import re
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


def build_link_facets(text: str):
    facets = []
    for match in re.finditer(r"https?://[^\s]+", text):
        url = match.group(0)
        byte_start = len(text[: match.start()].encode("utf-8"))
        byte_end = byte_start + len(url.encode("utf-8"))
        facets.append(
            {
                "index": {"byteStart": byte_start, "byteEnd": byte_end},
                "features": [{"$type": "app.bsky.richtext.facet#link", "uri": url}],
            }
        )
    return facets


def fetch_post_text(jwt: str, uri: str) -> str:
    if not uri:
        return ""
    try:
        resp = requests.get(
            "https://bsky.social/xrpc/app.bsky.feed.getPosts",
            headers={"Authorization": f"Bearer {jwt}"},
            params={"uris": uri},
            timeout=15,
        )
        if resp.status_code == 200:
            posts = resp.json().get("posts", [])
            if posts:
                return posts[0].get("record", {}).get("text", "")
    except Exception:
        pass
    return ""


def main():
    handle = os.getenv("BSKY_HANDLE", "").strip().lstrip("@")
    app_password = os.getenv("BSKY_APP_PASSWORD", "").strip()
    dry_run = os.getenv("DRY_RUN", "").strip().lower() in ("1", "true", "yes")

    if not handle or not app_password:
        print("[Bluesky Reply] BSKY_HANDLE or BSKY_APP_PASSWORD not set. Skipping.")
        return

    # 1. Authenticate
    sess_resp = requests.post(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        json={"identifier": handle, "password": app_password},
        timeout=20,
    )
    if sess_resp.status_code != 200:
        print(f"[Bluesky Reply] Auth failed ({sess_resp.status_code}): {sess_resp.text}")
        return
    sess = sess_resp.json()
    my_did = sess["did"]
    jwt = sess["accessJwt"]

    # 2. Fetch recent notifications
    notif_resp = requests.get(
        "https://bsky.social/xrpc/app.bsky.notification.listNotifications",
        headers={"Authorization": f"Bearer {jwt}"},
        params={"limit": 30},
        timeout=20,
    )
    if notif_resp.status_code != 200:
        print(f"[Bluesky Reply] listNotifications failed ({notif_resp.status_code}): {notif_resp.text}")
        return

    notifications = notif_resp.json().get("notifications", [])
    state = load_replied_state()
    replied = set(state.get("bluesky", []))

    replied_count = 0
    candidate_count = 0

    for n in notifications:
        if replied_count >= MAX_REPLIES_PER_RUN:
            break

        reason = n.get("reason")
        if reason not in ("reply", "mention"):
            continue

        uri = n.get("uri", "")
        cid = n.get("cid", "")
        author = n.get("author", {})
        author_did = author.get("did", "")
        author_handle = author.get("handle", "someone")

        if not uri or not cid or author_did == my_did or uri in replied:
            continue

        record = n.get("record", {})
        comment_text = (record.get("text") or "").strip()
        if not comment_text:
            continue

        # Determine thread root for loop-guard & ATProto reply structure
        reply_ref = record.get("reply") or {}
        root_ref = reply_ref.get("root") or {"uri": uri, "cid": cid}
        parent_ref = {"uri": uri, "cid": cid}
        root_uri = root_ref.get("uri", uri)

        if not can_reply_to_user(state, "bluesky", root_uri, author_did):
            print(f"[Bluesky Reply] Loop guard: already replied max times to @{author_handle} on {root_uri}")
            if not dry_run:
                state["bluesky"].append(uri)
                replied.add(uri)
                save_replied_state(state)
            continue

        candidate_count += 1
        parent_uri = (reply_ref.get("parent") or {}).get("uri", root_uri)
        original_text = fetch_post_text(jwt, parent_uri) or fetch_post_text(jwt, root_uri)

        reply_text = generate_reply("bluesky", original_text, comment_text, author_handle)
        if not reply_text:
            # Mark spam/SKIP as processed only if we actually want to ignore it? Keep unprocessed on LLM error.
            continue

        if dry_run:
            print(f"[Bluesky Reply][DRY_RUN] Would reply to @{author_handle} ({comment_text[:60]!r}) -> {reply_text!r}")
            replied_count += 1
            continue

        now = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
        new_record = {
            "$type": "app.bsky.feed.post",
            "text": reply_text,
            "createdAt": now,
            "reply": {
                "root": {"uri": root_ref["uri"], "cid": root_ref["cid"]},
                "parent": parent_ref,
            },
        }
        facets = build_link_facets(reply_text)
        if facets:
            new_record["facets"] = facets

        post_resp = requests.post(
            "https://bsky.social/xrpc/com.atproto.repo.createRecord",
            headers={"Authorization": f"Bearer {jwt}", "Content-Type": "application/json"},
            json={"repo": my_did, "collection": "app.bsky.feed.post", "record": new_record},
            timeout=20,
        )
        if post_resp.status_code == 200:
            print(f"[Bluesky Reply] Replied to @{author_handle}: {reply_text}")
            state["bluesky"].append(uri)
            replied.add(uri)
            record_user_reply(state, "bluesky", root_uri, author_did)
            save_replied_state(state)
            replied_count += 1
            time.sleep(2)
        else:
            print(f"[Bluesky Reply] Post failed ({post_resp.status_code}): {post_resp.text}")

    print(f"[Bluesky Reply] Done. Candidates: {candidate_count}, Replied: {replied_count} (dry_run={dry_run}).")


if __name__ == "__main__":
    main()
