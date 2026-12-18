import json
import os
import re
import time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "automation" / "published_state.json"
ARTICLES_DIR = ROOT / "content" / "articles"
SITE_URL = "https://chengyuchen-sideproject.github.io/creator-100usd/"
GUMROAD_URL = os.getenv("GUMROAD_URL", SITE_URL + "#pricing").strip() or (SITE_URL + "#pricing")
API_KEY = os.getenv("DEVTO_API_KEY", "").strip()
DEFAULT_TAGS = ["ai", "productivity", "solopreneur", "sideproject"]


def load_state():
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sanitize_tags(raw_tags):
    """Dev.to allows up to 4 alphanumeric lowercase tags."""
    if isinstance(raw_tags, str):
        items = [t.strip() for t in raw_tags.strip("[]").split(",")]
    elif isinstance(raw_tags, list):
        items = [str(t).strip() for t in raw_tags]
    else:
        items = []
    cleaned = []
    for item in items:
        t = re.sub(r"[^a-z0-9]", "", item.lower())
        if t and t not in cleaned:
            cleaned.append(t)
        if len(cleaned) >= 4:
            break
    return cleaned or list(DEFAULT_TAGS)


def parse_markdown_article(raw: str, fallback_stem: str) -> tuple[str, str, str, list[str]]:
    """Parse either YAML frontmatter (--- ... ---) or H1-first markdown files."""
    text = raw.lstrip("\ufeff").strip()
    lines = text.splitlines()

    if lines and lines[0].strip() == "---":
        end_idx = None
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                end_idx = idx
                break
        if end_idx is not None:
            meta: dict[str, str] = {}
            for line in lines[1:end_idx]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip('"').strip("'")
            body = "\n".join(lines[end_idx + 1 :]).strip()
            title = meta.get("title", "").strip()
            description = meta.get("description", "").strip()
            tags = sanitize_tags(meta.get("tags", ""))
            if not title or title == "---":
                # Fall back to first heading in body or filename
                body_lines = body.splitlines()
                if body_lines and body_lines[0].lstrip().startswith("#"):
                    title = body_lines[0].lstrip("# ").strip()
                    body = "\n".join(body_lines[1:]).strip()
                else:
                    title = fallback_stem
            return title, body, description, tags

    # Legacy format: first line is `# Title`
    title = lines[0].lstrip("# ").strip() if lines else fallback_stem
    body = "\n".join(lines[1:]).strip()
    return title, body, "", list(DEFAULT_TAGS)


def main():
    if not API_KEY:
        print("[Dev.to] DEVTO_API_KEY not set. Skipping.")
        return

    state = load_state()
    published = set(state.get("devto", []))

    # Publish English-only articles on Dev.to for maximum global developer reach
    en_files = sorted(ARTICLES_DIR.glob("*-en-*.md"))

    flush_all = os.getenv("FLUSH_ALL", "").strip().lower() in ("1", "true", "yes")
    published_count = 0

    for md_file in en_files:
        if md_file.name in published:
            continue

        raw = md_file.read_text(encoding="utf-8")
        title, body, description, tags = parse_markdown_article(raw, md_file.stem)
        if not title or title == "---":
            print(f"[Dev.to] Skipping {md_file.name}: invalid title {title!r}")
            continue

        body = body.replace("https://chengyuchen-sideproject.github.io/creator-100usd/#pricing", GUMROAD_URL)

        html_slug = md_file.stem + ".html"
        article_data = {
            "title": title,
            "published": True,
            "body_markdown": body,
            "tags": tags,
        }
        if description:
            article_data["description"] = description
        if (ROOT / "docs" / "articles" / html_slug).exists():
            article_data["canonical_url"] = f"{SITE_URL}articles/{html_slug}"

        payload = {"article": article_data}

        resp = requests.post(
            "https://dev.to/api/articles",
            headers={"api-key": API_KEY, "Content-Type": "application/json"},
            json=payload,
            timeout=30,
        )
        if resp.status_code == 429 and flush_all:
            print("[Dev.to] Rate limited (429). Waiting 35s before retry...")
            time.sleep(35)
            resp = requests.post(
                "https://dev.to/api/articles",
                headers={"api-key": API_KEY, "Content-Type": "application/json"},
                json=payload,
                timeout=30,
            )

        if resp.status_code in (200, 201):
            url = resp.json().get("url", "")
            print(f"[Dev.to] Published {md_file.name} ({title[:50]}) -> {url}")
            state.setdefault("devto", []).append(md_file.name)
            published.add(md_file.name)
            save_state(state)
            published_count += 1
        else:
            print(f"[Dev.to] Failed ({resp.status_code}): {resp.text}")
            if resp.status_code == 429:
                print("[Dev.to] Rate limited (429) again. Stopping flush for now.")
                break

        if not flush_all:
            # Normal scheduled run: publish 1 article per slot
            return
        time.sleep(32)

    if published_count == 0:
        print("[Dev.to] All articles already published.")
    else:
        print(f"[Dev.to] Flush complete: published {published_count} articles.")


if __name__ == "__main__":
    main()
