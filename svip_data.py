"""Data til Overblik (site/svip.html): billede, mediets egen beskrivelse og læsetid for hver artikel.

  python3 svip_data.py

Læser artiklerne i site/index.html og gemmer i svip_data.json på main. Bruger ingen AI og ingen nøgler.
Artikelteksten gemmes ikke, den bruges kun til at regne læsetiden ud. Billeder kopieres ikke: kun adressen gemmes.
robots.txt respekteres. Kun Pythons standardbibliotek bruges.
"""
import html, json, os, re, subprocess, sys, time, urllib.error, urllib.request, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
FIL = "svip_data.json"
UA = "dagens-oversigt-rss/1.1 (privat nyhedsoverblik)"
MAKS = 120              # loft pr. kørsel
MIN_TEGN = 600          # kortere tekst er for lidt til at regne læsetid ud
GEM_DAGE = 5

def artikler():
    """Artiklerne på den byggede forside, nyeste først."""
    s = open(os.path.join(HERE, "site", "index.html"), encoding="utf-8").read()
    ud, set_ = [], set()
    for m in re.finditer(r'<article class="item"[^>]*data-pub="([^"]*)"[^>]*>(.*?)</article>', s, re.S):
        b = m.group(2)
        l = re.search(r'<p class="more">.*?<a href="(https?://[^"]+)"', b, re.S)
        t = re.search(r"<h3[^>]*>(.*?)</h3>", b, re.S)
        k = re.search(r'<p class="src">Kilde:\s*([^·<]*)', b)
        if not l or not t:
            continue
        link = html.unescape(l.group(1))
        if link in set_:
            continue
        set_.add(link)
        ud.append({"link": link, "pub": m.group(1), "title": ren(t.group(1)), "src": ren(k.group(1)) if k else ""})
    ud.sort(key=lambda a: a["pub"], reverse=True)
    return ud


def ren(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def hent(url, timeout=12, maks=3_000_000):
    r = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.5"})
    with urllib.request.urlopen(r, timeout=timeout) as f:
        return f.read(maks).decode(f.headers.get_content_charset() or "utf-8", "replace")


_robots = {}


def tilladt(url):
    p = urlsplit(url)
    host = f"{p.scheme}://{p.netloc}"
    if host not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(hent(host + "/robots.txt", 8, 500_000).splitlines())
        except urllib.error.HTTPError:
            rp.allow_all = True      # ingen robots.txt
        except Exception:
            rp.disallow_all = True   # kan ikke læses: hent ikke
        _robots[host] = rp
    return _robots[host].can_fetch(UA, url)


def find_billede(s, url):
    for navn in ("og:image:secure_url", "og:image", "twitter:image"):
        for tag in re.findall(r"<meta\b[^>]*>", s[:400_000], re.I):
            if re.search(r'(?:property|name)\s*=\s*["\']' + re.escape(navn) + r'["\']', tag, re.I):
                c = re.search(r'content\s*=\s*(?:"([^"]+)"|\'([^\']+)\')', tag, re.I)
                if c:
                    u = urljoin(url, html.unescape(c.group(1) or c.group(2)).strip())
                    if u.startswith("http://"):
                        u = "https://" + u[7:]
                    if u.startswith("https://") and not re.search(r"eblogo|/share\.jpg", u, re.I):
                        return u
    return ""


def find_tekst(s):
    bedst = ""

    def gaa(o):
        nonlocal bedst
        if isinstance(o, dict):
            b = o.get("articleBody")
            if isinstance(b, str) and len(ren(b)) > len(bedst):
                bedst = ren(b)
            for v in o.values():
                gaa(v)
        elif isinstance(o, list):
            for v in o:
                gaa(v)

    for j in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', s, re.S | re.I):
        try:
            gaa(json.loads(j))
        except Exception:
            pass
    if len(bedst) >= MIN_TEGN:
        return bedst[:20_000]
    u = re.sub(r"<(script|style|noscript|nav|footer|aside|form|figure)\b.*?</\1>", " ", s, flags=re.S | re.I)
    for tag in ("article", "main", "body"):
        dele = re.findall(rf"<{tag}\b.*?</{tag}>", u, re.S | re.I)
        if dele:
            p = [ren(x) for x in re.findall(r"<p\b[^>]*>(.*?)</p>", max(dele, key=len), re.S | re.I)]
            t = "\n".join(x for x in p if len(x) > 40)
            if len(t) >= MIN_TEGN:
                return t[:20_000]
    return bedst


def find_beskrivelse(s):
    """Den korte beskrivelse, som mediet selv udgiver til deling (højst 500 tegn)."""
    bedst = ""
    for tag in re.findall(r"<meta\b[^>]*>", s[:400_000], re.I):
        if re.search(r'(?:property|name)\s*=\s*["\'](?:og:description|description|twitter:description)["\']', tag, re.I):
            c = re.search(r'content\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', tag, re.I)
            t = ren(c.group(1) or c.group(2) or "") if c else ""
            if len(t) > len(bedst):
                bedst = t
    return bedst if len(bedst) <= 500 else bedst[:500].rsplit(" ", 1)[0] + " …"


def side(a):
    """Henter artiklen og giver de felter, siden bruger. Tomme, hvis siden ikke må eller kan læses."""
    ud = {"img": "", "d": ""}
    if not tilladt(a["link"]):
        return ud
    s = hent(a["link"])
    ud["img"], ud["d"] = find_billede(s, a["link"]), find_beskrivelse(s)
    if re.search(r'"isAccessibleForFree"\s*:\s*"?false', s, re.I):
        ud["pay"] = 1
    else:
        ord_ = len(find_tekst(s).split())
        if ord_ > 100:
            ud["min"] = max(1, round(ord_ / 220))
    return ud


def git(*a, cwd=HERE, ok=True):
    return subprocess.run(["git", *a], cwd=cwd, check=ok, capture_output=True, text=True)


def laes(sti):
    try:
        d = json.load(open(sti, encoding="utf-8"))
        return d.get("items", {}) if isinstance(d, dict) else {}
    except Exception:
        return {}


W = "/tmp/svipgem"


def nyeste():
    if git("rev-parse", "-q", "--verify", "HEAD", cwd=W if os.path.isdir(W) else "/", ok=False).returncode:
        git("worktree", "prune")
        git("worktree", "add", "-q", "--detach", "--force", W, "HEAD")
    git("fetch", "-q", "--depth=1", "origin", "main", cwd=W)
    git("reset", "-q", "--hard", "FETCH_HEAD", cwd=W)
    return laes(os.path.join(W, FIL))


def gem(nye):
    """Lægger de nye felter oven på den nyeste fil på main. Andre kørsler bliver ikke overskrevet."""
    if not nye:
        return
    for n in range(6):
        items = nyeste()
        for k, v in nye.items():
            items[k] = {**items.get(k, {}), **v}
        graense = time.time() - GEM_DAGE * 86400
        items = {k: v for k, v in items.items() if v.get("t", 0) > graense}
        with open(os.path.join(W, FIL), "w", encoding="utf-8") as f:
            json.dump({"at": int(time.time()), "items": items}, f, ensure_ascii=False, indent=0, sort_keys=True)
        git("add", FIL, cwd=W)
        git("-c", "user.name=rss-bot", "-c", "user.email=rss-bot@users.noreply.github.com",
            "commit", "-q", "-m", "Opdater svipe-data", cwd=W)
        if git("push", "-q", "origin", "HEAD:main", cwd=W, ok=False).returncode == 0:
            print(f"Gemt: {len(nye)} artikler.", flush=True)
            return
        time.sleep(2 + 2 * n)
    raise RuntimeError("Kunne ikke gemme efter 6 forsøg.")


def main():
    gamle, nu = nyeste(), int(time.time())
    todo = [a for a in artikler() if "d" not in gamle.get(a["link"], {})][:MAKS]
    print(f"{len(todo)} artikler mangler data.", flush=True)
    nye = {}
    with ThreadPoolExecutor(16) as pool:
        job = {pool.submit(side, a): a for a in todo}
        for f in as_completed(job):
            a = job[f]
            try:
                d = f.result()
            except Exception as e:
                print(f"Kunne ikke læse {urlsplit(a['link']).netloc}: {type(e).__name__}")
                d = {"img": gamle.get(a["link"], {}).get("img", ""), "d": ""}
            nye[a["link"]] = {**d, "t": nu}
    gem(nye)
    return 0


if __name__ == "__main__":
    sys.exit(main())
