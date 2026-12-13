import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEOS_PATH = os.path.join(ROOT, "videos.json")

QUERIES = [
    ("useless machine", "自動収集: 無意味マシン枠"),
    ("rube goldberg machine", "自動収集: ピタゴラ・連鎖反応枠"),
    ("marble machine", "自動収集: マーブルマシン枠"),
    ("kinetic sculpture", "自動収集: キネティックアート枠"),
    ("unnecessary invention", "自動収集: バカ発明・珍ガジェット枠"),
]

MAX_NEW_PER_RUN = 3
MAX_TOTAL_VIDEOS = 60


def extract_yt_id(url: str):
    if not url:
        return None
    m = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else None


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "UselessMuseumBot/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def verify_youtube_oembed(vid: str):
    oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json"
    try:
        data = fetch_json(oembed_url)
        return {
            "title": data.get("title", "").strip(),
            "author": data.get("author_name", "").strip(),
        }
    except Exception:
        return None


def main():
    with open(VIDEOS_PATH, "r", encoding="utf-8") as f:
        store = json.load(f)

    existing_ids = {v["id"] for v in store.get("videos", [])}
    jst = timezone(timedelta(hours=9))
    today_str = datetime.now(jst).strftime("%Y-%m-%d")

    added = []
    for query, category_note in QUERIES:
        if len(added) >= MAX_NEW_PER_RUN:
            break
        encoded = urllib.parse.quote(query)
        # Search recent stories first, then relevance fallback
        for endpoint in ("search_by_date", "search"):
            if len(added) >= MAX_NEW_PER_RUN:
                break
            api_url = f"https://hn.algolia.com/api/v1/{endpoint}?query={encoded}&tags=story&hitsPerPage=25"
            try:
                res = fetch_json(api_url)
            except Exception as e:
                print(f"[WARN] HN API error for '{query}': {e}")
                continue

            for hit in res.get("hits", []):
                if len(added) >= MAX_NEW_PER_RUN:
                    break
                vid = extract_yt_id(hit.get("url", ""))
                if not vid or vid in existing_ids:
                    continue
                meta = verify_youtube_oembed(vid)
                if not meta or not meta["title"]:
                    continue

                existing_ids.add(vid)
                added.append({
                    "id": vid,
                    "title": meta["title"],
                    "author": meta["author"] or "YouTube Creator",
                    "note": f"{category_note}（HN経由・自動検証済み）",
                    "added_at": today_str,
                    "source": "auto-hn",
                })
                print(f"[ADDED] {vid} | {meta['title']} ({meta['author']})")

    if added:
        store["videos"] = (added + store.get("videos", []))[:MAX_TOTAL_VIDEOS]
        store["updated_at"] = today_str
        with open(VIDEOS_PATH, "w", encoding="utf-8") as f:
            json.dump(store, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"Updated videos.json with {len(added)} new videos.")
    else:
        print("No new videos added this run.")


if __name__ == "__main__":
    main()
