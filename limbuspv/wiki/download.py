"""Download reference media for one sinner's identities from limbuscompany.wiki.gg (MediaWiki API).

  python -m limbuspv.wiki.download Faust --since 2024-11-01 --out faust_wiki_media
  python -m limbuspv.wiki.download Ishmael --since 2024-11-01 --out ishmael_wiki_media --kinds animations voicelines

Per identity: art/ (Full, Full Uptied, teaser), sprites/ (Idle/Moving/Guard/Evade/Hurt), animations/
(skill/defense/idle mp4+gif, Uptie III, acquisition), voicelines/ (from the <identity>/Voicelines page),
plus <Sinner>/Sprites base sprites. Identity release date = first upload of its Full.png.

Personal reference only (pose/timing/sound study). Do not train voice models on the official voices.
Notes: wiki file titles use spaces ('X Full Uptied.png'); keep folder names short on Windows (MAX_PATH).
"""
import argparse, collections, os, re, time

import requests

API = "https://limbuscompany.wiki.gg/api.php"
UA = {"User-Agent": "personal-fanart-reference-script/0.1 (non-commercial; low request rate)"}


def q(**kw):
    kw["format"] = "json"
    for _ in range(5):
        r = requests.get(API, params=kw, headers=UA, timeout=60)
        if r.status_code == 200:
            return r.json()
        time.sleep(3)
    r.raise_for_status()


def page_images(title):
    j = q(action="query", prop="images", titles=title, imlimit=500)
    return [i["title"] for p in j["query"]["pages"].values() for i in p.get("images", [])]


def identities(sinner):
    """Identity page titles = pages with a '/Voicelines' subpage whose title contains the sinner name."""
    j = q(action="query", list="search", srsearch=f"intitle:{sinner}", srnamespace=0, srlimit=500)
    titles = [x["title"] for x in j["query"]["search"]]
    return sorted({t.split("/")[0] for t in titles if t.endswith("/Voicelines")})


def release_date(identity, imgs=None):
    imgs = imgs if imgs is not None else page_images(identity)
    full = [x for x in imgs if x.replace("_", " ").endswith(" Full.png")]
    if not full:
        return None
    jj = q(action="query", titles=full[0], prop="imageinfo", iiprop="timestamp", iilimit=50)
    ii = list(jj["query"]["pages"].values())[0].get("imageinfo", [])
    return min(x["timestamp"] for x in ii) if ii else None


def classify(title):
    t = title.lower().replace(" ", "_")
    if t.endswith((".wav", ".ogg", ".mp3")): return "voicelines"
    if t.endswith((".mp4", ".webm", ".gif")): return "animations"
    if re.search(r"_full(_uptied)?\.(png|jpg|webp)$", t) or "teaser" in t: return "art"
    if "sprite" in t: return "sprites"
    return None


def urls(titles):
    out = {}
    for i in range(0, len(titles), 40):
        r = q(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url|size")
        for pg in r["query"]["pages"].values():
            if "imageinfo" in pg:
                out[pg["title"]] = (pg["imageinfo"][0]["url"], pg["imageinfo"][0]["size"])
        time.sleep(0.4)
    return out


def short_name(identity, sinner):
    s = identity.replace(f" {sinner}", "").split(":")[-1]
    s = re.sub(r"[【】\[\]]", " ", s)
    return re.sub(r"[^\w.\-]+", "_", s).strip("_")[:40] + f"_{sinner}"


def download(sinner, out, since="2024-11-01", kinds=("art", "sprites", "animations", "voicelines"), base_sprites=True):
    ids = identities(sinner); plan = {}
    for idn in ids:
        imgs = page_images(idn); ts = release_date(idn, imgs)
        if since and (not ts or ts < since):
            continue
        plan[idn] = (ts, imgs + page_images(idn + "/Voicelines"))
    if base_sprites:
        plan[f"{sinner}_base_sprites"] = (None, [t for t in page_images(f"{sinner}/Sprites") if t.lower().endswith((".png", ".gif"))])
    man = []; fails = []
    for idn, (ts, imgs) in plan.items():
        folder = os.path.join(out, idn if idn.endswith("_base_sprites") else short_name(idn, sinner))
        want = [(t, "sprites" if idn.endswith("_base_sprites") else classify(t)) for t in sorted(set(imgs))]
        want = [(t, c) for t, c in want if c in kinds]
        U = urls([t for t, _ in want])
        for t, c in want:
            if t not in U:
                continue
            u, sz = U[t]; d = os.path.join(folder, c); os.makedirs(d, exist_ok=True)
            fn = os.path.join(d, re.sub(r'[\\/:*?"<>|]', "_", t[5:]))
            if os.path.exists(fn) and os.path.getsize(fn) == sz:
                man.append((idn, ts, c, fn, sz)); continue
            try:
                b = requests.get(u, headers=UA, timeout=180); b.raise_for_status()
                open(fn, "wb").write(b.content); man.append((idn, ts, c, fn, len(b.content)))
            except Exception as e:
                fails.append((t, str(e)[:80]))
            time.sleep(0.3)
    cnt = collections.Counter((m[0], m[2]) for m in man)
    lines = [f"# {sinner} wiki media (limbuscompany.wiki.gg, released since {since})\n",
             "| identity | released | art | sprites | animations | voicelines |", "|---|---|---|---|---|---|"]
    for idn, (ts, _) in plan.items():
        lines.append(f"| {idn} | {(ts or '')[:10]} | " + " | ".join(str(cnt[(idn, k)]) for k in ("art", "sprites", "animations", "voicelines")) + " |")
    lines.append(f"\n{len(man)} files, {sum(m[4] for m in man) / 1e6:.0f} MB. Personal reference only.")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.md"), "w", encoding="utf-8").write("\n".join(lines))
    return man, fails


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sinner"); ap.add_argument("--since", default="2024-11-01"); ap.add_argument("--out", required=True)
    ap.add_argument("--kinds", nargs="*", default=["art", "sprites", "animations", "voicelines"])
    a = ap.parse_args(argv)
    man, fails = download(a.sinner, a.out, a.since, tuple(a.kinds))
    print(len(man), "files", "fails:", fails[:10])


if __name__ == "__main__":
    main()
