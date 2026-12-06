"""Bygger hele siden "Dagens oversigt" som én færdig fil: site/index.html.

Brug:  python3 build_page.py
Læser: template.html, feeds.json, extra.json, weather.json (+ radar.json/radar.png via vejr_html.py),
       outdoor_events.html og seen.json (hvornår hvert link blev set første gang).
Skriver: site/index.html, site/build.json og seen.json.

Ingen AI: overskrifter og korte resuméer kommer fra kildernes egne RSS-feeds.
"""
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Copenhagen")
HERE = os.path.dirname(os.path.abspath(__file__))
CLONE = True   # Version 2: Tyrkiet uden sport
OUT_DIR = os.path.join(HERE, "site")
MAX_AGE_H = 168          # artikler ældre end 7 dage kommer ikke med (browseren filtrerer efter Indstillinger)
NEW_H = 2                # "Nyt" = set første gang inden for de seneste 2 timer
CAPS = {"danmark": 12, "indvandring": 10, "dagpenge": 10, "teknologi": 10, "ai": 10, "outdoor": 10, "foto": 10, "verden": 12, "tyrkiet": 15}
EN_SOURCES = {"PetaPixel", "Fuji Rumors", "Fstoppers", "Ars Technica", "The Verge", "TechCrunch", "The Neuron",
              "GearJunkie", "SectionHiker", "The Trek", "Outside", "Backpacker", "Copenhagen Post",
              "Daily Sabah", "Turkish Minute", "Anadolu Agency", "bianet"}
TR_SOURCES = {"BBC Türkçe"}   # tyrkisk sprog
RUMOR_SOURCES = {"Fuji Rumors"}
SOURCE_LABEL = {"BT": "B.T."}
RE_INDV = re.compile(r"indvandr|udlænding|asyl|flygtning|integration|migrant|migration|statsborgerskab|udvis|opholdstilladelse|"
                     r"familiesammenf|kærshovedgård|parallelsamfund|ghetto|immigra|refugee|asylum|deport", re.I)
RE_DAGP = re.compile(r"dagpenge|a-kasse|akasse|arbejdsløs|ledighed|ledige\b|kontanthjælp|jobcenter|beskæftigelse|efterløn|"
                     r"seniorpension|unemploy|jobless|hovedlov", re.I)
RE_NOHUNT = re.compile(r"\bhunt|hunting|fishing|\bfish\b|angler|rifle|shotgun|\bguns?\b|firearm|\bammo\b|jagt|jæger|fiskeri|"
                       r"\belk\b|deer season|bowhunt", re.I)
RE_TYRKIET = re.compile(r"\b(?:tyrkiet|tyrkisk\w*|tyrker\w*|t[üu]rkiye|turkey|turkish|t[üu]rk(?!çe)\w*|erdo[gğ]an|istanbul|ankara|izmir|antalya|bosporus)", re.I)
# Svage kategorier: i resuméer tæller kun stærke ord (resuméer giver ellers falske træf)
RE_INDV_STRONG = re.compile(r"indvandr|asyl|flygtning|statsborgerskab|opholdstilladelse|udvis|migrant|familiesammenf", re.I)
RE_DAGP_STRONG = re.compile(r"dagpenge|a-kasse|akasse|arbejdsløs|ledighed", re.I)
RE_SPORT = re.compile(r"\b(?:football|soccer|fotball?|futbol|f[uü]tbol|basketball?|basketbol|voleybol|volleyball|handball|tennis|golf|formula ?1|\bf1\b|grand prix|moto ?gp|olympi\w*|olimpiyat\w*|paralimpi\w*|"
    r"s[uü]per ?lig|premier league|la ?liga|serie ?a|bundesliga|champions league|europa league|conference league|uefa|fifa|nba|euroleague|"
    r"galatasaray|fenerbah[cç]e|be[sş]ikta[sş]|trabzonspor|ba[sş]ak[sş]ehir|man(?:chester)? (?:utd|united|city)|chelsea|arsenal|liverpool|real madrid|barcelona|bayern|juventus|"
    r"goal|goals|striker|midfielder|goalkeeper|fixture|derby|wrestling|boxing|ufc|athlet\w*|medal\w*|"
    r"ma[cç]|teknik direkt[oö]r|spor\w*|fodbold\w*|sport\w*|landshold\w*|champions|trophy|caf)\b", re.I)
RE_DKT = re.compile(r"\b(?:dansk\w*|danmark\w*|danere?|københavn\w*|aarhus|odense|aalborg|folketing\w*)\b", re.I)
TR_FILTER = {"Anadolu Agency", "BBC Türkçe"}   # brede feeds: kun punkter om Tyrkiet kommer med
# Udlandsnyheder: kun overskriften tælles (resuméer giver for mange falske træf). DR's Udland-feed tæller altid.
RE_UDLAND = re.compile(
    r"\b(usa|amerikansk\w*|trump|biden|det hvide hus|washington|pentagon|senat\w*|demokrat\w*|republikan\w*|kongres\w*|hollywood|"
    r"oscar\w*|nhl|nba|nfl|rusland|russisk\w*|putin|kreml\w*|ukraine|ukrainsk\w*|ukrainer\w*|zelenskyj|kina|kinesisk\w*|xi jinping|beijing|"
    r"taiwan|israel\w*|gaza|hamas|iran\w*|irak|syrien|syrisk\w*|libanon|yemen|saudi\w*|venezuela|cuba|mexico|canada|canadisk\w*|"
    r"brasilien|argentina|indien|indisk\w*|pakistan\w*|afghan\w*|japan|sydkorea|nordkorea|australien|england|britisk\w*|storbritannien|"
    r"london|frankrig|paris|tyskland|berlin|italien|spanien|portugal|polen|grækenland|sverige|norge|finland|holland|belgien|bruxelles|"
    r"schweiz|østrig|ungarn|rumænien|baltikum|estland|letland|litauen|afrika|sudan|egypten|nigeria|kenya|etiopien|sydafrika|fn|vatikanet|"
    r"paven|mellemøsten|verdenskrig|flystyrt|jordskælv|orkan|tyfon)\b", re.I)
MON = ["jan.", "feb.", "mar.", "apr.", "maj", "jun.", "jul.", "aug.", "sep.", "okt.", "nov.", "dec."]
MONTH = ["januar", "februar", "marts", "april", "maj", "juni", "juli", "august", "september", "oktober", "november", "december"]
WEEKDAY = ["Mandag", "Tirsdag", "Onsdag", "Torsdag", "Fredag", "Lørdag", "Søndag"]
E = html.escape
SRC_STYLE = 'style="margin:6px 0 0;font-family:var(--ui);font-size:.66rem;color:var(--muted)"'
FEMPTY = ('<p class="assess fempty" hidden style="font-style:normal">Ingen nyheder inden for den maksimale alder. '
          'Vil du beholde ældre nyheder fremover, så hæv grænsen under Indstillinger.</p>')


def load(name, default=None):
    try:
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def parse_dt(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def loc(d):
    return d.astimezone(TZ)


def pubtxt(d, now):
    d = loc(d)
    if d.date() == now.date():
        return f"i dag kl. {d:%H:%M}"
    return f"{d.day}. {MON[d.month - 1]} kl. {d:%H:%M}"


def iso_local(d):
    return loc(d).isoformat(timespec="minutes")


def norm_title(t):
    return re.sub(r"[^a-zæøå0-9]+", " ", t.lower()).strip()


def safe_url(u):
    return u if isinstance(u, str) and u.startswith("https://") else ""


def stamp(first_seen, now):
    fs = loc(first_seen)
    new = (now - fs) <= timedelta(hours=NEW_H)
    label = f"Lagt ind {fs.day}. {MON[fs.month - 1]} kl. {fs:%H:%M}"
    if new:
        return f'<span class="stamp new" data-added="{fs:%Y-%m-%dT%H:%M}"><b>Nyt</b> {label}</span>'
    return f'<span class="stamp" data-added="{fs:%Y-%m-%dT%H:%M}">{label}</span>'


def collect(feeds, seen, now):
    items, by_link = [], {}
    bootstrap = not seen          # første kørsel: brug kildens tid som "lagt ind", så ikke alt står som Nyt
    for f in feeds.get("feeds", []):
        if f.get("status") != "ok":
            continue
        for it in f.get("items", []):
            link = safe_url(it.get("link"))
            title = (it.get("title") or "").strip()
            if not link or not title:
                continue
            pub = parse_dt(it.get("published"))
            if f.get("source") in TR_FILTER and not RE_TYRKIET.search(title + " " + (it.get("summary") or "")):
                continue          # bred feed uden Tyrkiet-indhold
            if link not in seen:
                first = pub if (bootstrap and pub and pub < now) else now
                seen[link] = first.astimezone(timezone.utc).isoformat(timespec="minutes")
            rec = {"source": f.get("source", ""), "fname": f.get("name", ""), "topic": f.get("topic", ""),
                   "title": title, "link": link, "pub": pub, "summary": (it.get("summary") or "").strip(),
                   "first": parse_dt(seen[link]) or now}
            if link in by_link:       # samme artikel i flere DR-feeds: behold første, men husk feednavnene
                by_link[link]["fnames"].add(f.get("name", ""))
                continue
            rec["fnames"] = {f.get("name", "")}
            by_link[link] = rec
            items.append(rec)
    return items


def label(src):
    return SOURCE_LABEL.get(src, src)


def item_html(r, now):
    en = r["source"] in EN_SOURCES
    tr = r["source"] in TR_SOURCES
    rumor = r["source"] in RUMOR_SOURCES
    lang = ' lang="en"' if en else (' lang="tr"' if tr else "")
    parts = [f'<article class="item" data-pub="{iso_local(r["pub"])}"><h3{lang}>{E(r["title"])}</h3>', stamp(r["first"], now)]
    if r["summary"]:
        tag = '<span class="tag rygte">Rygte</span>' if rumor else '<span class="tag fakta">Fra kilden</span>'
        parts.append(f'<p>{tag} <span{lang}>{E(r["summary"])}</span></p>')
    elif rumor:
        parts.append('<p><span class="tag rygte">Rygte</span> Rygteside. Ikke bekræftet af producenten.</p>')
    extra = " (engelsk)" if en else (" (tyrkisk)" if tr else "")
    extra += " · rygteside" if rumor else ""
    parts.append(f'<p class="src">Kilde: {E(label(r["source"]))}{extra} · {pubtxt(r["pub"], now)}</p>')
    parts.append(f'<p class="more"><span>Læs mere:</span> <a href="{E(r["link"])}" target="_blank" rel="noopener">'
                 f'{E(label(r["source"]))} ↗</a></p></article>')
    return "".join(parts)


def segments(items, now):
    cutoff = now - timedelta(hours=MAX_AGE_H)
    seg = {k: [] for k in CAPS}
    for r in sorted((r for r in items if r["pub"] and r["pub"] >= cutoff), key=lambda r: r["pub"], reverse=True):
        text = r["title"] + " " + r["summary"]
        t = r["topic"]
        if t == "tyrkiet":
            seg["tyrkiet"].append(r)
        elif t in ("teknologi", "ai", "foto"):
            seg[t].append(r)
        elif t == "outdoor":
            if not RE_NOHUNT.search(text):
                seg["outdoor"].append(r)
        elif t in ("alment", "danmark"):
            ti = r["title"]
            if RE_TYRKIET.search(ti):
                seg["tyrkiet"].append(r)          # Tyrkiet-nyheder fra de almindelige feeds (kun overskriften tæller)
            elif t == "alment" and RE_INDV.search(ti) and RE_UDLAND.search(ti) and not RE_DKT.search(ti):
                seg["verden"].append(r)           # fx udlændinge som gidsler i Pakistan: udlandsnyhed, ikke dansk indvandring
            elif RE_INDV.search(ti) or RE_INDV_STRONG.search(r["summary"]):
                seg["indvandring"].append(r)
            elif RE_DAGP.search(ti) or RE_DAGP_STRONG.search(r["summary"]):
                seg["dagpenge"].append(r)
            elif t == "alment" and ("Udland" in r.get("fnames", ()) or ("Indland" not in r.get("fnames", ()) and RE_UDLAND.search(r["title"]))):
                seg["verden"].append(r)           # udlandsnyheder uden for de andre kategorier
            else:
                # Alle alment-feeds (DR, Ekstra Bladet, BT, Copenhagen Post) lander i en kategori: Danmark er fallback.
                seg["danmark"].append(r)
    if CLONE:
        seg["tyrkiet"] = [r for r in seg["tyrkiet"] if not RE_SPORT.search(r["title"])]
    for k in seg:
        seen_t, out = set(), []
        for r in seg[k]:
            nt = norm_title(r["title"])
            if nt in seen_t:
                continue
            seen_t.add(nt)
            out.append(r)
        seg[k] = out[:CAPS[k]]
    return seg


def latest_html(items, now):
    rows, seen_t, per_src = [], set(), {}
    for r in sorted((r for r in items if r["pub"]), key=lambda r: r["pub"], reverse=True):
        nt = norm_title(r["title"])
        if nt in seen_t or per_src.get(r["source"], 0) >= 5:
            continue
        seen_t.add(nt)
        per_src[r["source"]] = per_src.get(r["source"], 0) + 1
        lab = label(r["source"]) + (" · Rygte" if r["source"] in RUMOR_SOURCES else "")
        en = r["source"] in EN_SOURCES
        tr = r["source"] in TR_SOURCES
        rows.append(f'<li data-pub="{iso_local(r["pub"])}"><span class="lt-t">{E(lab)}</span>'
                    f'<span class="lt-h"{" lang=\"en\"" if en else (" lang=\"tr\"" if tr else "")}><a href="{E(r["link"])}" target="_blank" rel="noopener">{E(r["title"])}</a></span>'
                    f'<span class="lt-m">{stamp(r["first"], now)} {E(label(r["source"]))}, {pubtxt(r["pub"], now)}{", engelsk" if en else (", tyrkisk" if tr else "")}</span></li>')
        if len(rows) >= 20:
            break
    rows.append('<li class="lt-dr"><span class="lt-t">Link</span><span class="lt-h"><a href="https://www.dr.dk/" target="_blank" '
                'rel="noopener">DR: Nyheder - Breaking - TV - Radio ↗</a></span><span class="lt-m">Åbner dr.dk</span></li>')
    return "".join(rows)


def metro_section(m):
    if m.get("status") != "ok":
        return [f'<li><b>Nu</b>Metroens side kunne ikke læses ({E(str(m.get("status", "ingen data")))}). '
                f'<a href="https://m.dk/da/drift-og-service/status-og-planlagte-driftsaendringer/" target="_blank" rel="noopener">m.dk ↗</a></li>']
    li = [f'<li><b>Nu</b>{E(m.get("now") or "")}</li>']
    for e in m.get("elevators", []):
        li.append(f'<li><b>Elevator</b>{E(e.get("station", ""))}: {E(e.get("text", ""))}</li>')
    li.append('<li><b>Planlagt</b>Se planlagte ændringer på <a href="https://m.dk/da/drift-og-service/status-og-planlagte-driftsaendringer/" '
              'target="_blank" rel="noopener">m.dk ↗</a> (listen kan ikke læses automatisk).</li>')
    if m.get("stale_since"):
        li.append(f'<li><b>Bemærk</b>Siden kunne ikke læses ved seneste hentning; viser data fra {E(m["stale_since"][11:16])} UTC.</li>')
    return li


def dsb_section(d):
    if d.get("status") != "ok":
        return [f'<li><b>Nu</b>DSB\'s side kunne ikke læses ({E(str(d.get("status", "ingen data")))}). '
                f'<a href="https://www.dsb.dk/trafikinformation/" target="_blank" rel="noopener">DSB ↗</a></li>']
    li = []
    for it in d.get("items", []):
        u = safe_url(it.get("url"))
        txt = E(it.get("title", ""))
        if it.get("route"):
            txt += f' ({E(it["route"])})'
        if it.get("updated"):
            txt += f'. {E(it["updated"])}'
        if u:
            txt += f'. <a href="{E(u)}" target="_blank" rel="noopener">Læs ↗</a>'
        li.append(f"<li><b>Akut</b>{txt}</li>")
    if not li:
        li.append('<li><b>Nu</b>Ingen akutte ændringer på DSB\'s side.</li>')
    li.append('<li><b>Planlagt</b><a href="https://www.dsb.dk/trafikinformation/planlagte-aendringer/" target="_blank" rel="noopener">'
              'Planlagte ændringer og sporarbejde ↗</a></li>')
    return li


def drift_block(extra, now):
    """Smal, vandret driftsstatus: kun det vigtigste for Metro, tog og bus."""
    ex = extra or {}
    gen = parse_dt(ex.get("generated"))
    m, d = ex.get("metro", {}), ex.get("dsb", {})
    parts = []
    # Metro
    if m.get("status") == "ok":
        nu = m.get("now") or "Ingen oplysning"
        ok = "normal" in nu.lower()
        el = len(m.get("elevators", []))
        extra_txt = f" · {el} elevator{'er' if el != 1 else ''} ude" if el else ""
        parts.append(f'<span class="db-i"><b>Metro</b><i class="dot{"" if ok else " warn"}"></i>{E(nu)}{extra_txt}'
                     f'<a href="{E(M_URL)}" target="_blank" rel="noopener">m.dk ↗</a></span>')
    else:
        parts.append(f'<span class="db-i"><b>Metro</b><i class="dot off"></i>Kunne ikke læses'
                     f'<a href="{E(M_URL)}" target="_blank" rel="noopener">m.dk ↗</a></span>')
    # Tog
    if d.get("status") == "ok":
        n = len(d.get("items", []))
        txt = "Ingen akutte ændringer" if n == 0 else f"{n} akutte ændring{'er' if n != 1 else ''}"
        parts.append(f'<span class="db-i"><b>Tog</b><i class="dot{"" if n == 0 else " warn"}"></i>{txt}'
                     f'<a href="https://www.dsb.dk/trafikinformation/" target="_blank" rel="noopener">DSB ↗</a></span>')
    else:
        parts.append('<span class="db-i"><b>Tog</b><i class="dot off"></i>Kunne ikke læses'
                     '<a href="https://www.dsb.dk/trafikinformation/" target="_blank" rel="noopener">DSB ↗</a></span>')
    # Bus
    parts.append('<span class="db-i"><b>Bus</b>Se ændringer<a href="https://dinoffentligetransport.dk/planlaeg-din-rejse/'
                 'koereplaner-for-bus-og-havnebus/aendringer-i-bustrafikken" target="_blank" rel="noopener">DOT ↗</a></span>')
    when = f'<span class="db-t">kl. {loc(gen):%H.%M}</span>' if gen else ""
    return ('<div class="drift-bar" role="status" aria-label="Driftsstatus for offentlig transport">'
            '<span class="db-l">Drift</span>' + "".join(parts) + when + '</div>')


M_URL = "https://m.dk/da/drift-og-service/status-og-planlagte-driftsaendringer/"


def dagpenge_official(extra, now):
    ex = extra or {}
    rows = []
    for key, name in (("star", "STAR"), ("akasser", "A-kasser.dk")):
        d = ex.get(key, {})
        if d.get("status") != "ok":
            rows.append(f'<li><b>{name}:</b> kunne ikke læses ({E(str(d.get("status", "ingen data")))}).</li>')
            continue
        for it in d.get("items", [])[:3]:
            u = safe_url(it.get("url"))
            dt = it.get("date") or ""
            dtxt = ""
            if re.match(r"\d{4}-\d{2}-\d{2}", dt):
                y, mo, da = int(dt[:4]), int(dt[5:7]), int(dt[8:10])
                dtxt = f"{da}. {MON[mo - 1]}"
            link = f' <a href="{E(u)}" target="_blank" rel="noopener">↗</a>' if u else ""
            rows.append(f"<li><b>{dtxt}</b> {name}: {E(it.get('title', ''))}{link}</li>")
    return ('<div class="assess" id="dagpenge-officielt" style="font-style:normal"><p style="margin:0 0 6px"><span class="tag">Officielt</span> '
            '<b>Seneste fra STAR og A-kasser.dk</b></p><ul style="margin:0 0 8px;padding-left:18px">' + "".join(rows) +
            '</ul><p style="margin:0;font-size:.85rem">Hentes automatisk fra star.dk og a-kasser.dk. Listen skjules ikke af tidsfilteret.</p></div>')


def dmi_line(extra, now):
    d = (extra or {}).get("dmi", {})
    if d.get("status") != "ok":
        return ""
    t = None
    if d.get("time"):
        try:
            t = datetime.fromisoformat(d["time"]).replace(tzinfo=TZ)
        except Exception:
            t = None
    if not t or now - t > timedelta(hours=36):
        return ""
    u = safe_url(d.get("url"))
    lead = f" {E(d['lead'])}." if d.get("lead") else ""
    link = f' <a href="{E(u)}" target="_blank" rel="noopener">Læs ↗</a>' if u else ""
    return (f'<p class="wx-dmi" style="margin:6px 0 12px;font-size:.85rem;line-height:1.45"><b>DMI\'s meteorolog</b> '
            f'({t.day}. {MON[t.month - 1]} kl. {t:%H:%M}): {E(d.get("title", ""))}.{lead}{link}</p>')


RE_ALARM = re.compile(r"\bartikel ?[45]\b|\barticle ?[45]\b|terrortrusl|trusselsniveau|luftrum\w* (?:er )?lukket|lukker luftrum|"
                      r"kastrup\w*.{0,40}(?:lukket|lukker|evakuer)|lufthavn\w*.{0,30}lukket|strømafbrydelse|strømsvigt|blackout|"
                      r"evakuer|cyberangreb mod|angreb på (?:danmark|nato|et nato)|mobiliser|undtagelsestilstand|"
                      r"beredskab\w*.{0,30}(?:forhøj|akut|hæve)", re.I)


RE_HYBRID = re.compile(r"hybrid|sabotage|gps-?(?:jam|forstyr|støj)|jamming|spoofing|desinformation|påvirkningskampagne|skyggeflåde|"
                       r"undersøisk\w*.{0,40}(?:kabel|rørledning)|kabel\w*.{0,30}(?:skadet|overskåret|brud|sabotage)|"
                       r"drone\w*.{0,50}(?:lufthavn|luftrum|militær|kaserne|kraftværk|havn)|(?:lufthavn|luftrum)\w*.{0,50}drone|dronesyn|"
                       r"luftrumskrænk|krænk\w* (?:dansk|nato|polsk|estisk)\w* luftrum|mystiske? (?:droner|fly|skibe)", re.I)
RE_CYBER = re.compile(r"hackerangreb|cyberangreb|cyberattack|cyberkrig|cybertrussel|cyberspionage|\bhackere?\b|hacket|ddos|ransomware|"
                      r"løsesum\w*.{0,20}(?:virus|angreb|hacker)|databrud|datalæk|datalæk|cfcs|it-angreb|nedlagt af angreb", re.I)


RE_DK = re.compile(r"\bdansk\w*|\bdanmark|\bdanere?\b|køben\w*|aarhus|odense|aalborg|folketing|statsminister|regering\w*|ministeri\w*|styrelse\w*|kommune\w*|region\w*|"
                   r"hospital\w*|sygehus\w*|sundhedsplatform|\bnets\b|mitid|nemid|netcompany|\btdc\b|nuuday|\btelia\b|\b3 danmark|\byousee\b|"
                   r"energinet|\bdsb\b|naviair|kastrup|forsvar\w*|\bfe\b|\bpet\b|cfcs|politi\w*|\bskat\b|skattestyrelsen|\bnordea\b|jyske|nykredit|sydbank|"
                   r"\bcoop\b|salling|netto\b|føtex|\bvestas\b|novo nordisk|\blego\b|\barla\b|ørsted|carlsberg|grundfos|maersk|mærsk|\bdanfoss|\bdinero|"
                   r"vandværk\w*|forsyning\w*|kraftværk\w*|elnet|teleudbyder|virksomhed\w*", re.I)


def threat_extra(items, now):
    """To ekstra rækker under trusselsbilledet: hybride angreb og hackerangreb i danske nyheder (24 t)."""
    since = now - timedelta(hours=24)
    pool = sorted((r for r in items if r["pub"] and r["pub"] >= since and r["topic"] in ("alment", "danmark")),
                  key=lambda r: r["pub"], reverse=True)
    out = []
    for name, rx, none in (("Hybride angreb", RE_HYBRID, "Intet om droner, sabotage, GPS-forstyrrelse eller desinformation i nyhederne de seneste 24 timer."),
                           ("Hackerangreb mod Danmark", RE_CYBER, "Intet om hackerangreb mod Danmark, danske virksomheder eller dansk infrastruktur i nyhederne de seneste 24 timer.")):
        hits, seen_t = [], set()
        for r in pool:
            txt_ = r["title"] + " " + r["summary"]
            if rx.search(txt_) and (rx is not RE_CYBER or RE_DK.search(txt_)):
                nt = norm_title(r["title"])
                if nt not in seen_t:
                    seen_t.add(nt)
                    hits.append(r)
        if hits:
            h = hits[0]
            more = f" (+{len(hits) - 1} mere)" if len(hits) > 1 else ""
            txt = (f'Omtalt i nyhederne, tjek selv: <a href="{E(safe_url(h["link"]))}" target="_blank" rel="noopener">{E(h["title"])}</a> '
                   f'({E(label(h["source"]))}, {pubtxt(h["pub"], now)}){more}.')
            st = "watch"
        else:
            txt, st = none, "ok"
        out.append(f'<div class="threat-r" data-state="{st}"><span class="threat-d" aria-hidden="true"></span>'
                   f'<span class="threat-l">{name}</span><span class="threat-s">{txt}</span></div>')
    return '<div class="threat-x">' + "".join(out) + '</div>'


def threat_block(items, extra, now):
    """Automatisk trusselsfelt: alarmord i danske nyheder (24 t) + UM's rejsevejledning for Tyrkiet.
    """
    base = load("threat_baseline.json", {}) or {}
    since = now - timedelta(hours=24)
    hits, seen_t = [], set()
    for r in sorted((r for r in items if r["pub"] and r["pub"] >= since and r["topic"] in ("alment", "danmark")),
                    key=lambda r: r["pub"], reverse=True):
        if RE_ALARM.search(r["title"] + " " + r["summary"]):
            nt = norm_title(r["title"])
            if nt not in seen_t:
                seen_t.add(nt)
                hits.append(r)
    um = (extra or {}).get("um_tyrkiet", {})
    state, parts = "ok", []
    if um.get("status") == "ok":
        lv = um.get("level")
        upd = (um.get("updated") or "").split(" Kl.")[0]
        if lv in ("orange", "rød"):
            state = "alert"
            parts.append(f'Tyrkiet: UM fraråder {"alle" if lv == "rød" else "ikke-nødvendige"} rejser til hele landet (opdateret {E(upd)}). '
                         f'<a href="{E(um["url"])}" target="_blank" rel="noopener">UM ↗</a>')
        elif um.get("updated") and um.get("updated") != base.get("um_tyrkiet_updated"):
            state = "watch"
            parts.append(f'UM har opdateret rejsevejledningen for Tyrkiet ({E(upd)}). '
                         f'<a href="{E(um["url"])}" target="_blank" rel="noopener">Tjek den ↗</a>')
        else:
            txt = {"gul": "Vær ekstra forsigtig", "grøn": "Vær opmærksom"}.get(lv, "niveau ukendt")
            parts.append(f"Tyrkiet: {txt} (UM, uændret siden {E(upd)}).")
    else:
        parts.append("Tyrkiet: UM's side kunne ikke læses.")
    if hits:
        if state == "ok":
            state = "watch"
        h = hits[0]
        more = f" (+{len(hits) - 1} mere)" if len(hits) > 1 else ""
        parts.insert(0, f'Mulig trigger i nyhederne, tjek selv: <a href="{E(h["link"])}" target="_blank" rel="noopener">{E(h["title"])}</a> '
                        f'({E(label(h["source"]))}, {pubtxt(h["pub"], now)}){more}.')
    else:
        parts.insert(0, "Ingen alarmord i de danske nyheder de seneste 24 timer.")
    return (f'<div class="threat" id="threat-strip" data-state="{state}" data-auto="{state}" role="status"><span class="threat-d" aria-hidden="true"></span>'
            f'<span class="threat-l">Trusselsbillede</span><span class="threat-s">{" ".join(parts)}</span>'
            f'<span class="threat-t">Automatisk kl. {now:%H:%M}</span></div>' + threat_extra(items, now))


def miss_html(feeds, extra, now, built):
    fl = feeds.get("feeds", []) if feeds else []
    ok = sum(1 for f in fl if f.get("status") == "ok")
    bad = [f"{label(f.get('source', ''))} {f.get('name', '')}: {f.get('status')}" for f in fl if f.get("status") != "ok"]
    fg = parse_dt(feeds.get("generated")) if feeds else None
    ftxt = f"RSS hentet kl. {loc(fg):%H:%M}" if fg else "RSS-tid ukendt"
    ex = extra or {}
    st = ", ".join(f"{n} {'ok' if ex.get(k, {}).get('status') == 'ok' else 'fejl'}" for k, n in
                   (("metro", "Metro"), ("dsb", "DSB"), ("star", "STAR"), ("akasser", "A-kasser.dk"), ("dmi", "DMI-kommentar"),
                    ("um_tyrkiet", "UM Tyrkiet")))
    p = [
        '<p><b>Vejr:</b> Vejrdata mangler i denne opdatering.</p>',
        f'<p><b>Nyheder:</b> {ftxt} ({len(fl)} feeds, {ok} ok){". Fejl: " + E("; ".join(bad)) if bad else ""}. Overskrifter og korte resuméer kommer fra '
        'kildernes egne RSS-feeds. Ingen artikler er læst eller vurderet. Engelske overskrifter står på engelsk.</p>',
        f'<p><b>Drift og officielle kilder:</b> {E(st)}. Bus kan ikke læses automatisk.</p>',
        '<p><b>Filter:</b> Siden Indstillinger (tandhjul øverst) styrer, hvilke artikler forsiden viser (kategorier, maksimal alder, antal pr. kategori). '
        'Standard er 12 timer; Outdoor og Fotografi 3 døgn. »Seneste nyt«-bjælken følger ikke filteret. Artikler ældre end 7 dage kommer ikke med.</p>',
    ]
    if CLONE:
        p = [x for x in p if "<b>Filter:</b>" not in x]
        p.append('<p><b>Opdatering:</b> Siden bygges af GitHub hvert 5. minut kl. 06–23. »Opdater nu« henter den nyeste færdige udgave med det samme. '
                 'Kilderne hentes ikke igen, når du trykker.</p>')
    return "\n  ".join(p)


def sources_html(feeds):
    seen, li = set(), []
    for f in (feeds or {}).get("feeds", []):
        u = safe_url(f.get("url"))
        key = f.get("source")
        if not u or key in seen:
            continue
        seen.add(key)
        li.append(f'<li><a href="{E(u)}" target="_blank" rel="noopener">{E(label(key))} (RSS)</a></li>')
    for name, u in (("Metroen", "https://m.dk/da/drift-og-service/status-og-planlagte-driftsaendringer/"),
                    ("DSB Trafikinformation", "https://www.dsb.dk/trafikinformation/"),
                    ("STAR", "https://www.star.dk/om-styrelsen/nyt/nyheder-og-aktuelt-fra-styrelsen-for-arbejdsmarked-og-rekruttering"),
                    ("A-kasser.dk", "https://www.a-kasser.dk/nyheder"), ("DMI", "https://www.dmi.dk/meteorologens-kommentar"),
                    ("met.no", "https://api.met.no/")):
        li.append(f'<li><a href="{E(u)}" target="_blank" rel="noopener">{E(name)}</a></li>')
    return "".join(li)


CLONE_UPD = r'''<script id="clone-upd">(function(){
var API='https://api.github.com/repos/wghmnyg6tj-jpg/dr-rss/contents/site/index.html?ref=main',RAW='https://raw.githubusercontent.com/wghmnyg6tj-jpg/dr-rss/main/site/index.html',
w=document.getElementById('updWrap'),b=document.getElementById('updBtn'),m=document.getElementById('updMsg'),busy=false;
if(!w||!b||!m||!window.fetch)return;w.hidden=false;
function stamp(h){var x=/Sidst opdateret[^<]*/.exec(h||'');return x?x[0].replace(/\s+/g,' ').trim():'';}
function cur(){var u=document.querySelector('.dateline .u');return u?u.textContent.replace(/\s+/g,' ').trim():'';}
function get(){return fetch(API+'&t='+Date.now(),{cache:'no-store',headers:{Accept:'application/vnd.github.raw'}}).then(function(r){if(!r.ok)throw 0;return r.text();}).catch(function(){return fetch(RAW+'?t='+Date.now(),{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.text();});});}
function swap(h,ms){try{sessionStorage.setItem('cloneUpd',JSON.stringify({ms:ms,at:Date.now()}));}catch(e){}document.open();document.write(h);document.close();}
try{var o=JSON.parse(sessionStorage.getItem('cloneUpd')||'null');sessionStorage.removeItem('cloneUpd');if(o&&Date.now()-o.at<30000)m.textContent='Opdateret på '+(o.ms/1000).toFixed(1).replace('.',',')+' s.';}catch(e){}
function tok(){try{return localStorage.getItem('cloneTok')||'';}catch(e){return '';}}
function sec(n){return (n/1000).toFixed(1).replace('.',',')+' s';}
function build(t0){var s0=cur(),n=0,T=tok();
m.textContent='Starter bygning …';
fetch('https://api.github.com/repos/wghmnyg6tj-jpg/dr-rss/actions/workflows/rss.yml/dispatches',{method:'POST',headers:{Authorization:'Bearer '+T,Accept:'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main'})}).then(function(r){
if(r.status===401||r.status===403||r.status===404){try{localStorage.removeItem('cloneTok');}catch(e){}throw 'tok';}
if(r.status!==204)throw 0;
var iv=setInterval(function(){m.textContent='Bygger … '+sec(Date.now()-t0);},500);
(function poll(){if(Date.now()-t0>240000){clearInterval(iv);m.textContent='Bygningen tager usædvanligt lang tid. Prøv igen om lidt.';busy=false;b.disabled=false;return;}
setTimeout(function(){get().then(function(h){if(h.indexOf('id="clone-upd"')>=0&&h.length>=50000&&stamp(h)&&stamp(h)!==s0){clearInterval(iv);swap(h,Date.now()-t0);}else poll();}).catch(poll);},5000);})();
}).catch(function(e){m.textContent=e==='tok'?'Nøglen blev afvist. Den er fjernet. Tilføj en ny nøgle.':'Kunne ikke starte bygningen. Prøv igen.';busy=false;b.disabled=false;});}
function run(auto){if(busy)return;busy=true;var t0=Date.now();if(!auto){b.disabled=true;if(tok()){build(t0);return;}m.textContent='Henter …';}
get().then(function(h){var ms=Date.now()-t0;if(h.indexOf('id="clone-upd"')<0||h.length<50000)throw 0;
if(stamp(h)&&stamp(h)!==cur()){swap(h,ms);return;}
if(!auto)m.textContent='Du har allerede den nyeste udgave. '+cur().replace('Sidst opdateret','Bygget')+' ('+(ms/1000).toFixed(1).replace('.',',')+' s).'+(tok()?'':' Tilføj en nøgle for at hente friske artikler med det samme.');
}).catch(function(){if(!auto)m.textContent='Kunne ikke hente den nyeste udgave. Prøv igen om lidt.';}).then(function(){busy=false;b.disabled=false;});}
b.addEventListener('click',function(){run(false);});
var k=document.createElement('a');k.href='#';k.style.cssText='margin-left:10px;font-size:12px;opacity:.7';
function kl(){k.textContent=tok()?'Fjern nøgle':'Tilføj nøgle';}kl();w.appendChild(k);
k.addEventListener('click',function(e){e.preventDefault();
if(tok()){try{localStorage.removeItem('cloneTok');}catch(x){}kl();m.textContent='Nøglen er fjernet fra denne browser.';return;}
var i=document.createElement('input');i.type='password';i.placeholder='Indsæt nøgle (github_pat_…) og tryk Enter';i.autocomplete='off';i.style.cssText='margin-left:10px;width:260px;font-size:12px';
w.appendChild(i);i.focus();
i.addEventListener('keydown',function(ev){if(ev.key==='Enter'){var v=i.value.trim();if(/^github_pat_/.test(v)){try{localStorage.setItem('cloneTok',v);}catch(x){}m.textContent='Nøgle gemt i denne browser. Tryk Opdater nu.';}else m.textContent='Det ligner ikke en nøgle.';i.remove();kl();}else if(ev.key==='Escape'){i.remove();}});});
setTimeout(function(){run(true);},300);
})();</script>'''


def clone_page(page):
    """Version 2 til GitHub Pages: ingen database, Opdater nu henter nyeste færdige side direkte."""
    page = page.replace('<!--CLONE_UPD-->', CLONE_UPD, 1)
    return page


def main():
    now = datetime.now(TZ)
    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    feeds = load("feeds.json", {"feeds": []})
    extra = load("extra.json", {})
    seen = load("seen.json", {})
    items = collect(feeds, seen, now)
    seg = segments(items, now)
    try:
        events_static = open(os.path.join(HERE, "outdoor_events.html"), encoding="utf-8").read().strip()
    except Exception:
        events_static = ""
    week = now.isocalendar()[1]
    rep = {
        "{{DATE}}": f"{WEEKDAY[now.weekday()]} {now.day}. {MONTH[now.month - 1]} {now.year} · Uge {week}",
        "{{UPDATED}}": f"{now.day}. {MONTH[now.month - 1]} {now.year} kl. {now:%H:%M}",
        "{{EVENTS}}": "",
        "{{DRIFT}}": drift_block(extra, now),
        "{{DMI}}": dmi_line(extra, now),
        "{{THREAT}}": threat_block(items, extra, now),
        "{{LATEST}}": latest_html(items, now),
        "{{MISS}}": "  " + miss_html(feeds, extra, now, now),
        "{{SOURCES}}": sources_html(feeds),
        "{{COLOPHON_DATE}}": f"{WEEKDAY[now.weekday()]} {now.day}. {MONTH[now.month - 1]} {now.year}",
        "{{DB_SCRIPTS}}": "",
    }
    for k in CAPS:
        body = "".join(item_html(r, now) for r in seg[k])
        if k == "dagpenge":
            body = dagpenge_official(extra, now) + body
        if k == "outdoor":
            body = events_static + body
        rep["{{SEC_" + k.upper() + "}}"] = body + FEMPTY
    page = tpl
    for k, v in rep.items():
        if page.count(k) != 1:
            raise SystemExit(f"Pladsholder {k} findes {page.count(k)} gange i template.html")
        page = page.replace(k, v)
    if "{{" in page:
        raise SystemExit("Ukendt pladsholder tilbage: " + re.search(r"\{\{[A-Z_]+\}\}", page).group(0))
    if CLONE:
        page = clone_page(page)
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    # Vejr (vejr_html.py skriver vejrblokken, tidslinjen, radar og "Vejr:" i Redaktionen mangler)
    wx = {"ok": False}
    try:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "vejr_html.py"), out, os.path.join(HERE, "weather.json")],
                           capture_output=True, text=True, timeout=60)
        try:
            wx = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"ok": False}
        except Exception:
            wx = {"ok": False, "fejl": r.stdout[-300:]}
        wx["exit"] = r.returncode
    except Exception as e:
        wx = {"ok": False, "fejl": f"{type(e).__name__}: {e}"}
    # Opryd seen.json (links set for mere end 10 dage siden)
    lim = now - timedelta(days=10)
    seen = {k: v for k, v in seen.items() if (parse_dt(v) or now) >= lim}
    with open(os.path.join(HERE, "seen.json"), "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False, indent=0, sort_keys=True)
    final = open(out, encoding="utf-8").read()
    info = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "built_local": now.strftime("%Y-%m-%d %H:%M"),
        "feeds_generated": feeds.get("generated"),
        "weather": {k: wx.get(k) for k in ("ok", "exit", "fejl", "celler", "hovedomraade", "radar") if k in wx},
        "counts": {k: len(v) for k, v in seg.items()},
        "latest": final.count('<li data-pub='),
        "bytes": len(final.encode("utf-8")),
        "checks": {
            "tl_li": len(re.findall(r'<li class="tl-c', final)),
            "one_body_end": final.count("</body></html>") == 1,
            "upd_script": final.count("getElementById('updBtn')") == 1,
            "settings_sync": final.count('id="settings-sync"') == 1,
            "own_feeds": final.count('id="own-feeds"') == 1,
            "cal_db": CLONE or final.count('id="cal-db"') == 1,
            "threat_db": CLONE or final.count('id="threat-db"') == 1,
            "clone_upd": (not CLONE) or final.count('<script id="clone-upd">') == 1,
        },
    }
    with open(os.path.join(OUT_DIR, "build.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    if CLONE:
        import shutil
        cp = os.path.join(HERE, "clone-pages")
        if os.path.isdir(cp):
            for fn in os.listdir(cp):
                shutil.copy(os.path.join(cp, fn), os.path.join(OUT_DIR, fn))
        open(os.path.join(OUT_DIR, ".nojekyll"), "w").close()
    print(json.dumps(info, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
