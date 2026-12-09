import json
import os
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "automation" / "published_state.json"
ARTICLES_DIR = ROOT / "content" / "articles"
SITE_URL = "https://tokens.sysadminplaybook.com/creator-100usd/"
GUMROAD_URL = os.getenv("GUMROAD_URL", SITE_URL + "#pricing").strip() or (SITE_URL + "#pricing")
TOKEN = os.getenv("HASHNODE_TOKEN", "").strip()
GQL_ENDPOINT = "https://gql.hashnode.com/"


def load_state():
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def gql(query: str, variables: dict | None = None):
    resp = requests.post(
        GQL_ENDPOINT,
        headers={"Authorization": TOKEN, "Content-Type": "application/json"},
        json={"query": query, "variables": variables or {}},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if "errors" in data:
        raise RuntimeError(f"Hashnode GraphQL error: {data['errors']}")
    return data["data"]


def get_publication_id() -> str:
    data = gql(
        """
        query {
          me {
            username
            publications(first: 5) {
              edges {
                node { id title url }
              }
            }
          }
        }
        """
    )
    edges = data["me"]["publications"]["edges"]
    if not edges:
        raise RuntimeError("No Hashnode publication found for this account. Create a blog on Hashnode first.")
    return edges[0]["node"]["id"]


def main():
    if not TOKEN:
        print("[Hashnode] HASHNODE_TOKEN not set. Skipping.")
        return

    state = load_state()
    published = set(state.get("hashnode", []))

    en_files = sorted(ARTICLES_DIR.glob("*-en-*.md"))
    other_files = [f for f in sorted(ARTICLES_DIR.glob("*.md")) if f not in en_files]
    target = next((f for f in en_files + other_files if f.name not in published), None)
    if not target:
        print("[Hashnode] All articles already published.")
        return

    pub_id = get_publication_id()
    raw = target.read_text(encoding="utf-8")
    lines = raw.splitlines()
    title = lines[0].lstrip("# ").strip() if lines else target.stem
    body = "\n".join(lines[1:]).strip()
    body = body.replace("https://chengyuchen-sideproject.github.io/creator-100usd/#pricing", GUMROAD_URL)

    mutation = """
    mutation PublishPost($input: PublishPostInput!) {
      publishPost(input: $input) {
        post { id title url }
      }
    }
    """
    post_input = {
        "title": title,
        "contentMarkdown": body,
        "publicationId": pub_id,
        "tags": [
            {"slug": "ai", "name": "AI"},
            {"slug": "productivity", "name": "Productivity"},
            {"slug": "indie-hacking", "name": "Indie Hacking"},
        ],
    }

    res = gql(mutation, {"input": post_input})
    url = res["publishPost"]["post"]["url"]
    print(f"[Hashnode] Published {target.name} -> {url}")
    state.setdefault("hashnode", []).append(target.name)
    save_state(state)


if __name__ == "__main__":
    main()
