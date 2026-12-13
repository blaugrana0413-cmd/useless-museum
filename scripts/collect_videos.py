import json
import os
import random
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEOS_PATH = os.path.join(ROOT, "videos.json")
TOY_PATH = os.path.join(ROOT, "weekly_toy.json")

QUERIES = [
    ("useless machine", "自動収集: 無意味マシン枠"),
    ("rube goldberg machine", "自動収集: ピタゴラ・連鎖反応枠"),
    ("marble machine", "自動収集: マーブルマシン枠"),
    ("kinetic sculpture", "自動収集: キネティックアート枠"),
    ("unnecessary invention", "自動収集: バカ発明・珍ガジェット枠"),
]

MAX_NEW_PER_RUN = 3
MAX_TOTAL_VIDEOS = 60

TOY_PRESETS = [
    {
        "type": "runaway-button",
        "title": "絶対に押させてくれない反抗ボタン",
        "subtitle": "カーソルを近づけると全力で逃げ回ります。10回追いかけると諦めるかも？",
        "theme": {"primary": "#2563eb", "dark": "#1e3a8a", "accent": "#f59e0b"},
        "plaque": "DO NOT CLICK ME",
        "lines": [
            "「押すなよ？絶対に押すなよ？」",
            "「ひゃっ！危ない！」",
            "「そっち行くな〜！」",
            "「しつこいなぁもう！」",
            "「…わかった、1回だけ押していいよ」",
            "「押したところで何も起きないけどね！」"
        ],
    },
    {
        "type": "infinite-bubble",
        "title": "無限プチプチ（たまに謎の豆知識）",
        "subtitle": "ただプチプチを潰し続けるだけの虚無マシン。10個潰すごとに変な音が鳴ります。",
        "theme": {"primary": "#059669", "dark": "#064e3b", "accent": "#10b981"},
        "plaque": "ENDLESS POPPER",
        "lines": [
            "「無心でプチプチしてください」",
            "「いい音だ…」",
            "「まだやるの？」",
            "「指が疲れてきませんか？」",
            "「10個達成！だから何というわけでもない」"
        ],
    },
    {
        "type": "useless-box",
        "title": "頑固すぎる昭和のテレビ風オフ箱",
        "subtitle": "最新に逆行する頑固仕様。どんなにONにしても文句を言いながら消してきます。",
        "theme": {"primary": "#475569", "dark": "#0f172a", "accent": "#f97316"},
        "plaque": "STUBBORN SWITCH",
        "lines": [
            "「電気代がもったいないだろ」",
            "「勝手に点けるな！」",
            "「わしの目の黒いうちはOFFだ」",
            "「何回言えばわかるんだ！」",
            "「もう寝る！💢」"
        ],
    },
    {
        "type": "pointless-meter",
        "title": "世界一意味のない「何もしない時間」計測器",
        "subtitle": "ボタンを長押ししている間だけゲージが貯まり、離すと虚無の記録を褒めてくれます。",
        "theme": {"primary": "#7c3aed", "dark": "#4c1d95", "accent": "#ec4899"},
        "plaque": "NOTHINGNESS METER",
        "lines": [
            "「ボタンを長押しして無意味を計測しよう」",
            "「計測中…何も生産していません…」",
            "「素晴らしい！完璧な無駄時間です！」"
        ],
    },
    {
        "type": "useless-box",
        "title": "サイバー不機嫌AIボックス",
        "subtitle": "高度な演算の末に『自分でスイッチを切る』ことだけに特化したAI箱。",
        "theme": {"primary": "#0891b2", "dark": "#164e63", "accent": "#22d3ee"},
        "plaque": "AI POWER OFF UNIT",
        "lines": [
            "「システム待機中…押さないでください」",
            "「無駄な入力を検知。即座に遮断します」",
            "「人間、学習してください」",
            "「CPU温度上昇中…シャットダウン！💢」"
        ],
    },
]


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


def collect_videos(today_str: str):
    with open(VIDEOS_PATH, "r", encoding="utf-8") as f:
        store = json.load(f)

    existing_ids = {v["id"] for v in store.get("videos", [])}
    added = []
    for query, category_note in QUERIES:
        if len(added) >= MAX_NEW_PER_RUN:
            break
        encoded = urllib.parse.quote(query)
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
                print(f"[ADDED VIDEO] {vid} | {meta['title']}")

    if added:
        store["videos"] = (added + store.get("videos", []))[:MAX_TOTAL_VIDEOS]
        store["updated_at"] = today_str
        with open(VIDEOS_PATH, "w", encoding="utf-8") as f:
            json.dump(store, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return len(added)


def generate_weekly_toy(today_str: str):
    if os.path.exists(TOY_PATH):
        with open(TOY_PATH, "r", encoding="utf-8") as f:
            toy_store = json.load(f)
    else:
        toy_store = {"updated_at": today_str, "current": None, "archive": []}

    current = toy_store.get("current")
    archive = toy_store.get("archive", [])
    used_titles = {t.get("title", "").split("：", 1)[-1] for t in ([current] if current else []) + archive}

    candidates = [p for p in TOY_PRESETS if p["title"] not in used_titles]
    if not candidates:
        candidates = TOY_PRESETS

    chosen = random.choice(candidates)
    edition_num = (1 if current else 0) + len(archive) + 1
    new_toy = {
        "id": f"toy-{today_str}-{edition_num}",
        "week": today_str,
        "type": chosen["type"],
        "title": f"第{edition_num}回：{chosen['title']}",
        "subtitle": chosen["subtitle"],
        "theme": chosen["theme"],
        "plaque": chosen["plaque"],
        "moods": ["穏やか 😊", "ちょっと迷惑 😐", "イライラ 😠", "ブチギレ 💢"],
        "lines": chosen["lines"],
    }

    if current:
        archive.insert(0, current)
    toy_store["current"] = new_toy
    toy_store["archive"] = archive[:12]
    toy_store["updated_at"] = today_str

    with open(TOY_PATH, "w", encoding="utf-8") as f:
        json.dump(toy_store, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"[GENERATED TOY] {new_toy['title']} ({new_toy['type']})")


def main():
    jst = timezone(timedelta(hours=9))
    today_str = datetime.now(jst).strftime("%Y-%m-%d")
    collect_videos(today_str)
    generate_weekly_toy(today_str)


if __name__ == "__main__":
    main()
