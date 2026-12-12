# Moon Phase by Date: static site

Pure Python 3 (tested on 3.12), no packages, no API, no keys. Phases are calculated, so there is nothing to renew or pay for.

1. Open `build.py` and set `SITE`, `BASE` (your domain, no trailing slash) and optionally `ADS` (ad code).
2. `python build.py` builds 1950-2035 (about 31,000 pages, under a minute). Or `python build.py 1970 2030`.
3. Upload the `dist/` folder to any static host (Cloudflare Pages, Netlify, GitHub Pages).
4. Submit `https://yourdomain/sitemap.xml` in Google Search Console.

Pages: home (live phase + birthday lookup), one page per date, per month, per year (full/new moon dates).
Accuracy: new/full moon times matched published values within about 3 minutes in my tests. Phases use 12:00 UTC.
Tip: a brand-new domain with 30k pages gets crawled slowly. Start with a narrower year range and widen it later.
