"""Daily YouTube snapshot for the dashboard (YouTube Data API v3, public stats)."""
import json, os, re, datetime, urllib.request, urllib.parse

API = "https://www.googleapis.com/youtube/v3/"
KEY = os.environ["YT_API_KEY"]
DATA = os.path.join(os.path.dirname(__file__), "..", "docs", "data")
CHANNELS = {  # tab -> list of channels
    "gaming": [{"id": "UC_3WlMg9VGzFyfTkTaAJcxQ", "name": "Nanob0t", "platform": "YouTube"}],
}

def get(path, **params):
    params["key"] = KEY
    with urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(params), timeout=30) as r:
        return json.load(r)

def iso_dur(s):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m: return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se

IMG = os.path.join(DATA, "..", "img")

def cache_img(url, name, refresh=False):
    """Store the image next to the site: YouTube image hosts are not reachable for every viewer."""
    path = os.path.join(IMG, name)
    if url and (refresh or not os.path.exists(path)):
        try:
            os.makedirs(IMG, exist_ok=True)
            with urllib.request.urlopen(url, timeout=30) as r:
                body = r.read()
            with open(path, "wb") as f:
                f.write(body)
        except OSError as e:
            print("image skipped", name, e)
    return "img/" + name if os.path.exists(path) else ""

def load(name, default):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default

def save(name, obj):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)

today = datetime.datetime.utcnow().date().isoformat()
for tab, chans in CHANNELS.items():
    hist = load(f"{tab}_history.json", {})          # channelId -> {date: {subs, views, videos}}
    vhist = load(f"{tab}_video_history.json", {})   # videoId -> {date: views}
    out = {"updated": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "channels": []}
    for ch in chans:
        c = get("channels", part="snippet,statistics,contentDetails", id=ch["id"])["items"][0]
        st = c["statistics"]
        hist.setdefault(ch["id"], {})[today] = {"subs": int(st.get("subscriberCount", 0)),
            "views": int(st.get("viewCount", 0)), "videos": int(st.get("videoCount", 0))}
        uploads = c["contentDetails"]["relatedPlaylists"]["uploads"]
        ids, tok = [], None
        while True:
            kw = dict(part="contentDetails", playlistId=uploads, maxResults=50)
            if tok: kw["pageToken"] = tok
            r = get("playlistItems", **kw)
            ids += [i["contentDetails"]["videoId"] for i in r["items"]]
            tok = r.get("nextPageToken")
            if not tok or len(ids) >= 500: break
        vids = []
        for i in range(0, len(ids), 50):
            r = get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50]))
            for v in r["items"]:
                s = v["statistics"]; dur = iso_dur(v["contentDetails"].get("duration"))
                views = int(s.get("viewCount", 0))
                vhist.setdefault(v["id"], {})[today] = views
                thumb = v["snippet"]["thumbnails"].get("medium", {}).get("url", "")
                fresh = v["snippet"]["publishedAt"][:10] >= (datetime.date.today() - datetime.timedelta(days=14)).isoformat()
                vids.append({"id": v["id"], "thumb_local": cache_img(thumb, v["id"] + ".jpg", fresh), "title": v["snippet"]["title"],
                    "published": v["snippet"]["publishedAt"][:10],
                    "thumb": thumb,
                    "duration": dur, "short": dur <= 180,
                    "views": views, "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0))})
        out["channels"].append({**ch, "title": c["snippet"]["title"],
            "avatar_local": cache_img(c["snippet"]["thumbnails"].get("default", {}).get("url", ""), "avatar_" + tab + ".jpg", True),
            "avatar": c["snippet"]["thumbnails"].get("default", {}).get("url", ""),
            "subs": int(st.get("subscriberCount", 0)), "views": int(st.get("viewCount", 0)),
            "videos": int(st.get("videoCount", 0)), "history": hist[ch["id"]], "items": vids})
    # keep video history compact: last 120 days
    cutoff = (datetime.date.today() - datetime.timedelta(days=120)).isoformat()
    for k in vhist: vhist[k] = {d: n for d, n in vhist[k].items() if d >= cutoff}
    save(f"{tab}_history.json", hist); save(f"{tab}_video_history.json", vhist); save(f"{tab}.json", out)
print("ok", today)
