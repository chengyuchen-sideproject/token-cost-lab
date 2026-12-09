"""Detect new Dev.to article comments and open a GitHub Issue with a ready-to-paste human reply draft.

Note: The official Dev.to (Forem) public REST API v1 is read-only for comments (no POST endpoint),
so this script monitors comments automatically and prepares human-style drafts for 1-click pasting.
"""

import html
import os
import re

import requests

from reply_llm import generate_reply, load_replied_state, save_replied_state

MAX_ISSUES_PER_RUN = 5


def strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def flatten_comments(tree: list) -> list:
    out = []
    for node in tree or []:
        out.append(node)
        if node.get("children"):
            out.extend(flatten_comments(node["children"]))
    return out


def create_github_issue(repo: str, token: str, title: str, body: str) -> bool:
    resp = requests.post(
        f"https://api.github.com/repos/{repo}/issues",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
        json={"title": title, "body": body},
        timeout=20,
    )
    if resp.status_code in (200, 201):
        print(f"[Dev.to Comments] Created GitHub Issue -> {resp.json().get('html_url')}")
        return True
    print(f"[Dev.to Comments] Failed to create GitHub Issue ({resp.status_code}): {resp.text[:200]}")
    return False


def main():
    api_key = os.getenv("DEVTO_API_KEY", "").strip()
    gh_token = os.getenv("GITHUB_TOKEN", "").strip()
    gh_repo = os.getenv("GITHUB_REPOSITORY", "").strip()
    dry_run = os.getenv("DRY_RUN", "").strip().lower() in ("1", "true", "yes")

    if not api_key:
        print("[Dev.to Comments] DEVTO_API_KEY not set. Skipping.")
        return

    headers = {"api-key": api_key}

    # 1. Identify own username
    me_resp = requests.get("https://dev.to/api/users/me", headers=headers, timeout=20)
    if me_resp.status_code != 200:
        print(f"[Dev.to Comments] /users/me failed ({me_resp.status_code}): {me_resp.text[:200]}")
        return
    my_username = (me_resp.json().get("username") or "").lower()

    # 2. Fetch recent published articles
    art_resp = requests.get(
        "https://dev.to/api/articles/me/published",
        headers=headers,
        params={"per_page": 15},
        timeout=20,
    )
    if art_resp.status_code != 200:
        print(f"[Dev.to Comments] /articles/me/published failed ({art_resp.status_code}): {art_resp.text[:200]}")
        return

    articles = art_resp.json()
    state = load_replied_state()
    seen = set(state.get("devto", []))

    created_count = 0
    candidate_count = 0

    for art in articles:
        if created_count >= MAX_ISSUES_PER_RUN:
            break
        if art.get("comments_count", 0) == 0:
            continue

        art_id = art.get("id")
        art_title = art.get("title", "")
        art_url = art.get("url", "")

        c_resp = requests.get(
            "https://dev.to/api/comments",
            params={"a_id": art_id},
            timeout=20,
        )
        if c_resp.status_code != 200:
            continue

        for c in flatten_comments(c_resp.json()):
            if created_count >= MAX_ISSUES_PER_RUN:
                break

            cid = str(c.get("id_code") or "")
            user_obj = c.get("user") or {}
            commenter = (user_obj.get("username") or "reader").strip()
            body_text = strip_html(c.get("body_html", ""))

            if not cid or not body_text or cid in seen:
                continue
            if commenter.lower() == my_username:
                continue

            candidate_count += 1
            draft = generate_reply("devto", art_title, body_text, commenter)
            if not draft:
                draft = "(Auto-draft unavailable — please reply directly on Dev.to.)"

            if dry_run:
                print(
                    f"[Dev.to Comments][DRY_RUN] New comment by @{commenter} on {art_title!r}: "
                    f"{body_text[:60]!r} -> Draft: {draft!r}"
                )
                created_count += 1
                continue

            issue_title = f"[Dev.to Reply] @{commenter} commented on: {art_title[:60]}"
            issue_body = (
                f"**Article:** [{art_title}]({art_url})\n"
                f"**Commenter:** `@{commenter}`\n\n"
                f"### Their Comment\n> {body_text}\n\n"
                f"### Suggested Human Reply (copy & paste on Dev.to)\n"
                f"```text\n{draft}\n```\n\n"
                f"_Dev.to public API does not support POST comments, so this draft is ready for 1-click pasting._"
            )

            if gh_token and gh_repo:
                if create_github_issue(gh_repo, gh_token, issue_title, issue_body):
                    state["devto"].append(cid)
                    seen.add(cid)
                    save_replied_state(state)
                    created_count += 1
            else:
                print(f"[Dev.to Comments] No GITHUB_TOKEN/GITHUB_REPOSITORY. Draft for @{commenter}:\n{draft}")

    print(f"[Dev.to Comments] Done. Candidates: {candidate_count}, Issues created: {created_count} (dry_run={dry_run}).")


if __name__ == "__main__":
    main()
