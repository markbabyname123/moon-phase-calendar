#!/usr/bin/env python3
"""Static "moon phase by date" site generator. Pure Python 3, no dependencies.
Usage: python build.py [first_year last_year]      (default 2000 2030) -> ./dist"""
import bisect, datetime as dt, functools, html, json, math, os, shutil, sys

SITE = "Moon Phase Calendar"
BASE = "https://moon-phase-calendar.pages.dev"
ADS = ""                         # paste ad code here; shown under the heading on every page
Y0, Y1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2000, 2030)
OUT = "dist"

MONTHS = "January February March April May June July August September October November December".split()
SIGNS = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()
NAMES = ["New Moon", "First Quarter", "Full Moon", "Last Quarter"]
# (coefficient, D, M, M', F) lunar longitude terms, shared by Python and the homepage JS
TERMS = [(6.288774,0,0,1,0),(1.274027,2,0,-1,0),(0.658314,2,0,0,0),(0.213618,0,0,2,0),(-0.185116,0,1,0,0),
         (-0.114332,0,0,0,2),(0.058793,2,0,-2,0),(0.057066,2,-1,-1,0),(0.053322,2,0,1,0),(0.045758,2,-1,0,0),
         (-0.040923,0,1,-1,0),(-0.03472,1,0,0,0),(-0.030383,0,1,1,0)]
R, S = math.radians, math.sin
UTC = dt.timezone.utc
EPOCH = dt.datetime(1970, 1, 1, tzinfo=UTC)


# Google Analytics 4 (DRV Staffing account) and Search Console HTML-file verification (same token for every property of this Google account)
GA4_ID = "G-NKXDRG4PMF"
GA4_TAG = ('<script async src="https://www.googletagmanager.com/gtag/js?id=' + GA4_ID + '"></script>'
           "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','" + GA4_ID + "');</script>")
GSC_VERIFY_FILE = "googlea5fec50d95725a24.html"

def jd(d): return (d - EPOCH).total_seconds() / 86400 + 2440587.5
def utc(j): return EPOCH + dt.timedelta(days=j - 2440587.5)

def lon(j):
    """returns (moon ecliptic longitude, elongation from sun) in degrees"""
    T = (j - 2451545) / 36525
    D, M, P, F = (R(a + b * T) for a, b in ((297.8501921, 445267.1114034), (357.5291092, 35999.0502909),
                                           (134.9633964, 477198.8675055), (93.272095, 483202.0175233)))
    ml = 218.3164477 + 481267.88123421 * T + sum(c * S(d * D + m * M + p * P + f * F) for c, d, m, p, f in TERMS)
    Ms = R(357.52911 + 35999.05029 * T)
    sl = 280.46646 + 36000.76983 * T + 1.914602 * S(Ms) + 0.019993 * S(2 * Ms)
    return ml % 360, (ml - sl) % 360

def find_events(j0, j1):
    ev, j, prev = [], j0, lon(j0)[1]
    while j < j1:
        nxt = lon(j + 1)[1]
        for k, a in enumerate((0, 90, 180, 270)):
            f0, f1 = (prev - a + 180) % 360 - 180, (nxt - a + 180) % 360 - 180
            if f0 < 0 <= f1 and f1 - f0 < 90:
                lo, hi = j, j + 1
                for _ in range(30):
                    mid = (lo + hi) / 2
                    if (lon(mid)[1] - a + 180) % 360 - 180 < 0: lo = mid
                    else: hi = mid
                ev.append((hi, k))
        prev, j = nxt, j + 1
    return ev

EV = find_events(jd(dt.datetime(Y0 - 1, 1, 1, tzinfo=UTC)), jd(dt.datetime(Y1 + 2, 1, 1, tzinfo=UTC)))
EVD = {utc(j).date(): (j, k) for j, k in EV}
NEW, FULL = ([j for j, k in EV if k == q] for q in (0, 2))
nxt = lambda L, j: L[bisect.bisect_right(L, j)]
prv = lambda L, j: L[bisect.bisect_left(L, j) - 1]

@functools.lru_cache(None)
def info(d):
    j = jd(dt.datetime(d.year, d.month, d.day, 12, tzinfo=UTC))
    ml, e = lon(j)
    ev = EVD.get(d)
    name = NAMES[ev[1]] if ev else ["Waxing Crescent", "Waxing Gibbous", "Waning Gibbous", "Waning Crescent"][int(e // 90)]
    return dict(j=j, e=e, ill=round((1 - math.cos(R(e))) / 2 * 100), name=name, age=j - prv(NEW, j),
                sign=SIGNS[int(ml // 30)], ev=ev)

def svg(e, size=150):
    rx = 50 * abs(math.cos(R(e)))
    flip = '' if e < 180 else ' transform="translate(100 0) scale(-1 1)"'
    sw = 0 if (e < 90 or e > 270) else 1
    return (f'<svg viewBox="0 0 100 100" width="{size}" height="{size}" role="img" aria-label="Moon phase illustration">'
            f'<circle cx="50" cy="50" r="50" fill="var(--dark)"/><path d="M50 0A50 50 0 0 1 50 100A{rx:.2f} 50 0 0 {sw} 50 0Z" fill="var(--lit)"{flip}/></svg>')

fmt = lambda d: f"{MONTHS[d.month-1]} {d.day}, {d.year}"
fmtj = lambda j: f"{fmt(utc(j).date())}, {utc(j):%H:%M} UTC"
dpath = lambda d: f"/moon-phase/{MONTHS[d.month-1].lower()}-{d.day}-{d.year}/"
mpath = lambda y, m: f"/moon-phase/{MONTHS[m-1].lower()}-{y}/"
ypath = lambda y: f"/full-moon-dates/{y}/"
link = lambda p, t: f'<a href="{p}">{t}</a>'
URLS = []

CSS = """:root{--bg:#edf0f5;--ink:#1b2236;--mute:#5b6479;--card:#fff;--line:#d5dbe6;--dark:#1b2236;--lit:#f1ead3;--acc:#33448a}
@media(prefers-color-scheme:dark){:root{--bg:#0e1322;--ink:#e7e9f1;--mute:#98a1b8;--card:#161c31;--line:#2a3250;--dark:#070a14;--acc:#a9b8ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 system-ui,sans-serif}
a{color:var(--acc)}a:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
header,footer,main{max-width:860px;margin:0 auto;padding:16px 20px}header{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline}
.brand{font:700 1.15rem Georgia,serif;text-decoration:none;color:var(--ink)}nav a{margin-left:16px}
h1,h2{font-family:"Iowan Old Style",Palatino,Georgia,serif;line-height:1.2}h1{font-size:2.1rem;margin:.2em 0}h2{margin-top:1.8em}
.hero{display:flex;gap:24px;align-items:center;flex-wrap:wrap;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px}
.lead{font-size:1.25rem;margin:0;color:var(--mute)}dl{display:grid;grid-template-columns:max-content 1fr;gap:6px 18px}dt{color:var(--mute)}dd{margin:0}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line)}td svg{vertical-align:middle}
.chips a{display:inline-block;margin:3px 6px 3px 0;padding:3px 10px;border:1px solid var(--line);border-radius:99px;text-decoration:none}
footer{color:var(--mute);font-size:.85rem}input{font:inherit;padding:8px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink)}"""

def page(path, title, desc, body):
    URLS.append(BASE + path)
    t, de = html.escape(title), html.escape(desc)
    mid = min(max(dt.date.today().year, Y0), Y1)
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t} | {SITE}</title><meta name="description" content="{de}"><link rel="canonical" href="{BASE}{path}">
<meta property="og:title" content="{t}"><meta property="og:description" content="{de}"><meta property="og:url" content="{BASE}{path}">{GA4_TAG}<style>{CSS}</style></head>
<body><header><a class="brand" href="/">{SITE}</a><nav>{link(ypath(mid), "Full moon dates")}{link(mpath(mid, dt.date.today().month), "This month")}</nav></header>
<main>{body}</main><footer>Phases are calculated for 12:00 UTC on each date and are approximate; event times are accurate to roughly an hour. Not for navigation or scientific use.</footer></body></html>"""
    p = os.path.join(OUT, path.strip("/"))
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, "index.html"), "w", encoding="utf-8") as f: f.write(doc)

def day_page(d):
    i = info(d); j = i["j"]; name, ill = i["name"], i["ill"]
    pf, nf, nn = prv(FULL, j), nxt(FULL, j), nxt(NEW, j)
    near = pf if j - pf < nf - j else nf
    if i["ev"]: extra = f"The exact {name} came at {utc(i['ev'][0]):%H:%M} UTC."
    else: extra = f"The nearest full moon was on {fmt(utc(near).date())}."
    others = "".join(link(dpath(d.replace(year=y)), str(y)) for y in range(d.year - 4, d.year + 5)
                     if y != d.year and Y0 <= y <= Y1 and (d.month, d.day) != (2, 29))
    nb = " ".join(link(dpath(d + dt.timedelta(n)), f"{'←' if n < 0 else ''} {fmt(d + dt.timedelta(n))} {'→' if n > 0 else ''}")
                  for n in (-1, 1) if Y0 <= (d + dt.timedelta(n)).year <= Y1)
    body = f"""<div class="hero">{svg(i['e'])}<div><h1>Moon Phase on {fmt(d)}</h1><p class="lead">{name}, {ill}% illuminated</p></div></div>{ADS}
<p>On {fmt(d)} the Moon was a <b>{name}</b>, {ill}% illuminated and {i['age']:.1f} days past the new moon. {extra}</p>
<dl><dt>Phase</dt><dd>{name}</dd><dt>Illumination</dt><dd>{ill}%</dd><dt>Moon age</dt><dd>{i['age']:.1f} days</dd>
<dt>Moon in</dt><dd>{i['sign']} (tropical zodiac)</dd><dt>Previous full moon</dt><dd>{fmtj(pf)}</dd>
<dt>Next full moon</dt><dd>{fmtj(nf)}</dd><dt>Next new moon</dt><dd>{fmtj(nn)}</dd></dl>
<h2>Born on {fmt(d)}?</h2><p>Anyone born on this date arrived under a {name.lower()} Moon. The lunar cycle repeats every 29.5 days, so the same phase returns about once a month, but the same phase on the same date comes around only every 19 years.</p>
<h2>Same date, other years</h2><p class="chips">{others}</p><p>{nb}</p>
<p>{link(mpath(d.year, d.month), f"All moon phases in {MONTHS[d.month-1]} {d.year}")} · {link(ypath(d.year), f"Full moon dates {d.year}")}</p>"""
    page(dpath(d), f"Moon Phase on {fmt(d)}: {name}, {ill}% Illuminated",
         f"The Moon on {fmt(d)} was a {name} at {ill}% illumination, {i['age']:.1f} days old, in {i['sign']}. Includes the previous and next full moon.", body)

def month_page(y, m):
    days = [dt.date(y, m, 1) + dt.timedelta(n) for n in range(31) if (dt.date(y, m, 1) + dt.timedelta(n)).month == m]
    rows = "".join(f"<tr><td>{link(dpath(d), str(d.day))}</td><td>{svg(info(d)['e'], 26)} {info(d)['name']}</td><td>{info(d)['ill']}%</td></tr>" for d in days)
    ev = [f"{NAMES[k]}: {fmtj(j)}" for j, k in EV if utc(j).year == y and utc(j).month == m]
    pm = (y, m - 1) if m > 1 else (y - 1, 12); nm = (y, m + 1) if m < 12 else (y + 1, 1)
    nav = " ".join(link(mpath(*x), f"{MONTHS[x[1]-1]} {x[0]}") for x in (pm, nm) if Y0 <= x[0] <= Y1)
    body = f"""<h1>Moon Phases {MONTHS[m-1]} {y}</h1>{ADS}<h2>Key dates (UTC)</h2><ul>{''.join(f'<li>{e}</li>' for e in ev)}</ul>
<h2>Daily moon phase</h2><table><tr><th>Day</th><th>Phase</th><th>Lit</th></tr>{rows}</table><p>{nav} · {link(ypath(y), f"Full moon dates {y}")}</p>"""
    page(mpath(y, m), f"Moon Phases {MONTHS[m-1]} {y}: Full Moon & New Moon Dates",
         f"Daily moon phase calendar for {MONTHS[m-1]} {y} with full moon, new moon and quarter dates.", body)

def year_page(y):
    rows = "".join(f"<tr><td>{NAMES[k]}</td><td>{link(dpath(utc(j).date()), fmt(utc(j).date()))}</td><td>{utc(j):%H:%M}</td></tr>" for j, k in EV if utc(j).year == y)
    months = "".join(link(mpath(y, m), MONTHS[m-1]) for m in range(1, 13))
    body = f"""<h1>Full Moon and New Moon Dates {y}</h1>{ADS}<p class="chips">{months}</p>
<table><tr><th>Phase</th><th>Date</th><th>Time (UTC)</th></tr>{rows}</table>
<p>{' '.join(link(ypath(x), str(x)) for x in (y - 1, y + 1) if Y0 <= x <= Y1)}</p>"""
    page(ypath(y), f"Full Moon and New Moon Dates {y}", f"Every full moon, new moon and quarter moon date in {y}, with times in UTC.", body)

JS = """const T=%s,R=Math.PI/180,S=Math.sin,N=%s,M=%s;
function el(j){const t=(j-2451545)/36525,D=(297.8501921+445267.1114034*t)*R,Mo=(357.5291092+35999.0502909*t)*R,P=(134.9633964+477198.8675055*t)*R,F=(93.272095+483202.0175233*t)*R;
let ml=218.3164477+481267.88123421*t;for(const[c,d,m,p,f]of T)ml+=c*S(d*D+m*Mo+p*P+f*F);const s=(357.52911+35999.05029*t)*R;
return(((ml-(280.46646+36000.76983*t+1.914602*S(s)+0.019993*S(2*s)))%%360)+360)%%360}
function moon(e){const rx=50*Math.abs(Math.cos(e*R));return '<svg viewBox="0 0 100 100" width="150" height="150"><circle cx="50" cy="50" r="50" fill="var(--dark)"/><path d="M50 0A50 50 0 0 1 50 100A'+rx.toFixed(2)+' 50 0 0 '+((e<90||e>270)?0:1)+' 50 0Z" fill="var(--lit)"'+(e<180?'':' transform="translate(100 0) scale(-1 1)"')+'/></svg>'}
const now=new Date(),e=el(now/864e5+2440587.5),ill=Math.round((1-Math.cos(e*R))/2*100),nm=N[Math.round(e/45)%%8];
document.getElementById('live').innerHTML=moon(e)+'<div><h1>'+nm+'</h1><p class="lead">'+ill+'%% illuminated right now</p></div>';
const dd=new Date(Math.min(Math.max(now.getFullYear(),%d),%d),now.getMonth(),now.getDate());
document.getElementById('today').href='/moon-phase/'+M[dd.getMonth()].toLowerCase()+'-'+dd.getDate()+'-'+dd.getFullYear()+'/';
document.getElementById('d').onchange=function(ev){const[y,m,d]=ev.target.value.split('-').map(Number);
if(y<%d||y>%d)document.getElementById('msg').textContent='Pick a date between %d and %d.';else location.href='/moon-phase/'+M[m-1].toLowerCase()+'-'+d+'-'+y+'/'}"""

def home():
    names = ["New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous", "Full Moon", "Waning Gibbous", "Last Quarter", "Waning Crescent"]
    js = JS % (json.dumps(TERMS), json.dumps(names), json.dumps(MONTHS), Y0, Y1, Y0, Y1, Y0, Y1)
    decades = "".join(f"<h2>{a}s</h2><p class='chips'>" + "".join(link(ypath(y), str(y)) for y in range(a, a + 10) if Y0 <= y <= Y1) + "</p>" for a in range(Y0 // 10 * 10, Y1 + 1, 10))
    body = f"""<div class="hero" id="live"></div>{ADS}<p><a id="today" href="#">Details for today</a></p>
<h2>What was the moon phase on your birthday?</h2><p><label>Pick a date <input type="date" id="d" min="{Y0}-01-01" max="{Y1}-12-31"></label> <span id="msg"></span></p>
<h2>Full moon and new moon dates by year</h2>{decades}<script>{js}</script>"""
    page("/", "Moon Phase on Any Date", f"Find the moon phase for any date from {Y0} to {Y1}: phase name, illumination, moon age and full moon dates.", body)

def sitemap():
    chunks = [URLS[i:i + 45000] for i in range(0, len(URLS), 45000)]
    names = []
    for n, c in enumerate(chunks):
        nm = f"sitemap-{n+1}.xml"; names.append(nm)
        with open(os.path.join(OUT, nm), "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc></url>" for u in c) + "</urlset>")
    with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<sitemap><loc>{BASE}/{n}</loc></sitemap>" for n in names) + "</sitemapindex>")
    with open(os.path.join(OUT, "robots.txt"), "w") as f: f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")

if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    open(os.path.join(OUT, GSC_VERIFY_FILE), "w").write("google-site-verification: " + GSC_VERIFY_FILE + "\n")
    home()
    for y in range(Y0, Y1 + 1):
        year_page(y)
        for m in range(1, 13): month_page(y, m)
        d = dt.date(y, 1, 1)
        while d.year == y: day_page(d); d += dt.timedelta(1)
        print(y, end=" ", flush=True)
    sitemap(); print(f"\nDone: {len(URLS)} pages in ./{OUT}")
