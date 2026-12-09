import json
import os
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "automation" / "published_state.json"
ARTICLES_DIR = ROOT / "content" / "articles"
SITE_URL = "https://chengyuchen-sideproject.github.io/creator-100usd/"
GUMROAD_URL = os.getenv("GUMROAD_URL", SITE_URL + "#pricing").strip() or (SITE_URL + "#pricing")
API_KEY = os.getenv("DEVTO_API_KEY", "").strip()


def load_state():
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    if not API_KEY:
        print("[Dev.to] DEVTO_API_KEY not set. Skipping.")
        return

    state = load_state()
    published = set(state.get("devto", []))

    for md_file in sorted(ARTICLES_DIR.glob("*.md")):
        if md_file.name in published:
            continue

        raw = md_file.read_text(encoding="utf-8")
        lines = raw.splitlines()
        title = lines[0].lstrip("# ").strip() if lines else md_file.stem
        body = "\n".join(lines[1:]).strip()
        body = body.replace("https://chengyuchen-sideproject.github.io/creator-100usd/#pricing", GUMROAD_URL)

        html_slug = md_file.stem + ".html"
        article_data = {
            "title": title,
            "published": True,
            "body_markdown": body,
            "tags": ["ai", "productivity", "solopreneur", "sideproject"],
        }
        if (ROOT / "docs" / "articles" / html_slug).exists():
            article_data["canonical_url"] = f"{SITE_URL}articles/{html_slug}"

        payload = {"article": article_data}

        resp = requests.post(
            "https://dev.to/api/articles",
            headers={"api-key": API_KEY, "Content-Type": "application/json"},
            json=payload,
            timeout=30,
        )
        if resp.status_code in (200, 201):
            url = resp.json().get("url", "")
            print(f"[Dev.to] Published {md_file.name} -> {url}")
            state.setdefault("devto", []).append(md_file.name)
            save_state(state)
        else:
            print(f"[Dev.to] Failed ({resp.status_code}): {resp.text}")
        # Publish 1 article per scheduled run
        return

    print("[Dev.to] All articles already published.")


if __name__ == "__main__":
    main()
