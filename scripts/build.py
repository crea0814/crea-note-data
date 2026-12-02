# -*- coding: utf-8 -*-
"""note の公開記事からサイト用データ public/data.json を作る。"""
import json, os, re, time, datetime, urllib.request, urllib.parse

USER = "crea_2525"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "data.json")

CATS = [
    ("diary", "推し活日記"), ("chara", "キャラクター図鑑"), ("stamp", "LINEスタンプ"),
    ("story", "物語・絵本"), ("column", "創作コラム"), ("gallery", "イラスト"),
]


def classify(t, tags):
    s = set(tags)
    if "推し活日記" in t:
        return "diary"
    if "#キャラクター紹介" in s:
        return "chara"
    if "しおもち" in t and not (s & {"#LINEスタンプ", "#メッセージスタンプ"}):
        return "chara"
    if "キャラクター" in t and not s:
        return "chara"
    if s & {"#LINEスタンプ", "#メッセージスタンプ"} or "スタンプ" in t:
        return "stamp"
    if s & {"#オリジナルストーリー", "#絵本アニメ", "#オリジナル作品"} or "物語" in t or "絵本" in t:
        return "story"
    if "イラスト" in t:
        return "gallery"
    if s & {"#創作活動", "#手帳時間", "#創作ノート", "#小さな幸せ"} or "アイデア" in t or "創作" in t:
        return "column"
    if s & {"#イラスト", "#AIイラスト"}:
        return "gallery"
    return "column"


def clean(body):
    s = body or ""
    for pat in (r"!\[[^\]]*\]\([^)]*\)", r"\[[^\]]*\]\([^)]*\)", r"https?://\S+"):
        s = re.sub(pat, "\n", s)
    out = []
    for ln in s.split("\n"):
        t = ln.strip()
        if not t or re.fullmatch(r"(#[^\s#]+[\s　]*)+", t):
            continue
        t = re.sub(r"^(#[^\s#]+[\s　]*)+", "", t).strip()
        if t:
            out.append(t)
    res = ""
    for t in out:
        if res and re.match(r"[A-Za-z0-9]", res[-1]) and re.match(r"[A-Za-z0-9]", t[0]):
            res += " "
        res += t
    return re.sub(r"\s{2,}", " ", res).strip()


def trim(s, n=150):
    if len(s) <= n:
        return s
    cut = s[:n]
    p = max(cut.rfind("。"), cut.rfind("、"), cut.rfind("！"), cut.rfind("？"))
    return cut[:p + 1] if p >= 60 else cut.rstrip() + "…"


def img(u, w=720):
    if not u:
        return ""
    p = urllib.parse.urlparse(u)
    q = dict(urllib.parse.parse_qsl(p.query))
    q.update({"fit": "bounds", "quality": "80", "width": str(w)})
    return urllib.parse.urlunparse((p.scheme, p.netloc, p.path, "", urllib.parse.urlencode(q), ""))


def fetch_all():
    items, page = [], 1
    while True:
        url = "https://note.com/api/v2/creators/%s/contents?kind=note&page=%d" % (USER, page)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        d = json.load(urllib.request.urlopen(req, timeout=30))["data"]
        items += d["contents"]
        if d["isLastPage"] or page >= 30:
            break
        page += 1
        time.sleep(0.4)
    return items


def main():
    arts = []
    for x in fetch_all():
        tags = [h["hashtag"]["name"] for h in (x.get("hashtags") or []) if h.get("hashtag")]
        arts.append({
            "id": x["id"],
            "title": x["name"],
            "url": "https://note.com/%s/n/%s" % (USER, x["key"]),
            "date": x["publishAt"][:10],
            "eyecatch": x.get("eyecatch") or "",
            "thumb": img(x.get("eyecatch")),
            "like": x.get("likeCount") or 0,
            "price": x.get("price") or 0,
            "tags": tags,
            "cat": classify(x["name"], tags),
            "excerpt": trim(clean(x.get("body") or "")),
            "images": x.get("imageCount") or 0,
        })
    arts.sort(key=lambda a: a["date"], reverse=True)
    data = {
        "creator": {"name": "CREAstudio", "handle": USER, "url": "https://note.com/" + USER},
        "categories": [{"id": c[0], "name": c[1], "desc": ""} for c in CATS],
        "articles": arts,
        "stats": {"count": len(arts), "likes": sum(a["like"] for a in arts)},
        "generatedAt": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M"),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("articles:", len(arts))


if __name__ == "__main__":
    main()
