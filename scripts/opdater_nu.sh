#!/usr/bin/env bash
# "Opdater nu": starter en ny hentning (rss.yml), venter på en ny bygning og skriver sti til filen.
# Brug: bash scripts/opdater_nu.sh "<T: knaptid, ISO UTC>" '<vejromrader: JSON-liste eller tom>'
# Udskriver sidst: STATUS <0|1|2|9>, bygget_dansk og FIL <sti>. Bruger intet token (proxyen sørger for adgang).
T="${1:-}"; PL="${2:-}"
# Hurtig vej: er den nyeste bygning i orden og højst 8 minutter gammel, så brug den uden at starte en ny hentning.
D="$(cd "$(dirname "$0")/.." && pwd)"
python3 -I "$D/scripts/klar.py" "" >/tmp/k0.json 2>/dev/null
if python3 -I -c "import json,sys;d=json.load(open('/tmp/k0.json'));sys.exit(0 if d.get('i_orden') and d.get('alder_min',99)<=8 else 1)" 2>/dev/null; then
  cat /tmp/k0.json; echo "STATUS 0"; echo "FIL $D/site/index.html"; exit 0
fi
body=$(python3 -I - "$PL" <<'PY'
import json, re, sys
b = {"ref": "main"}
try:
    l = json.loads(sys.argv[1]) if sys.argv[1].strip() else None
    if isinstance(l, list) and 0 < len(l) <= 4 and all(isinstance(x, str) and re.fullmatch(r"[\w .,'()/-]{2,60}", x) for x in l):
        b["inputs"] = {"places": json.dumps(l, ensure_ascii=False)}
except Exception:
    pass
print(json.dumps(b, ensure_ascii=False))
PY
)
code=$(curl -sS -o /tmp/disp.txt -w "%{http_code}" -X POST -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" -H "User-Agent: dagens-oversigt" https://api.github.com/repos/wghmnyg6tj-jpg/dr-rss/actions/workflows/rss.yml/dispatches -d "$body")
echo "START $code"
[ "$code" = "204" ] || { echo "Start fejlede: $(head -c 300 /tmp/disp.txt)"; echo "STATUS 9"; exit 0; }
s=9
for i in $(seq 1 24); do
  sleep 10
  rm -rf ny && git clone -q --depth 1 https://github.com/wghmnyg6tj-jpg/dr-rss ny || continue
  out=$(python3 -I ny/scripts/klar.py "$T"); s=$?
  [ "$s" = 0 ] && break
done
echo "$out"
echo "STATUS $s"
echo "FIL $(pwd)/ny/site/index.html"
