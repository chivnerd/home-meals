#!/usr/bin/env python3
"""Build static per-recipe pages for hivner-meals.chivner.com.

GitHub Pages is static and the app routes /recipe/<slug> client-side, so
link previews (iMessage, social) used to see only the bare 404 redirector.
This script fetches the public recipe feed and writes one tiny page per
recipe at recipe/<slug>/index.html carrying that recipe's og:title,
og:description, og:image and meta description, then redirecting people to
the app. Crawlers read the metadata; visitors land in the app.

Recipes added after the last build fall back to 404.html, which carries the
cookbook-level metadata. Re-run after adding or renaming recipes:

    python3 scripts/build-recipe-pages.py

Standard library only, no dependencies, no build step for the site itself.
"""
import html
import json
import os
import urllib.request

FEED = "https://jyqnxhpzbgifixkhluvj.supabase.co/rest/v1/rpc/home_meals_public_recipes"
APIKEY = "sb_publishable_y3eGmE7RpMFvFLxu3Syh_w_-AlBvJiB"  # public anon key, same as the site's
ORIGIN = "https://hivner-meals.chivner.com"
CARD = ORIGIN + "/3-home-meals-og.png?v=27"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title} - Hivner Meals</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Hivner Meals">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{card}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{title} - Hivner Meals">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{card}">
<script>
// Static stand-in so recipe links unfurl with their own preview. People go
// straight to the app route; the query string (family links carry ?h=) is
// preserved, as in 404.html.
(function(){{
  var base=location.pathname.toLowerCase().indexOf('/home-meals')===0?'/home-meals':'';
  location.replace(base+'/'+(location.search||'')+'#/recipe/{slug}');
}})();
</script>
</head>
<body></body>
</html>
"""


def describe(r):
    bits = []
    if r.get("serves"):
        bits.append("Serves " + str(r["serves"]))
    if r.get("time"):
        bits.append(str(r["time"]))
    desc = str(r.get("name", "")).strip()
    if bits:
        desc += " - " + " · ".join(bits) + "."
    tags = [t for t in (r.get("tags") or []) if isinstance(t, str)]
    if tags:
        desc += " " + ", ".join(tags).capitalize() + "."
    desc += " From Hivner Meals, the Hivner family cookbook."
    return desc


def main():
    req = urllib.request.Request(FEED, headers={"apikey": APIKEY})
    with urllib.request.urlopen(req, timeout=30) as res:
        recipes = json.load(res)
    outdir = os.path.join(ROOT, "recipe")
    wanted = set()
    for r in recipes:
        slug = str(r.get("id", "")).strip()
        name = str(r.get("name", "")).strip()
        if not slug or not name:
            continue
        wanted.add(slug)
        d = os.path.join(outdir, slug)
        os.makedirs(d, exist_ok=True)
        page = PAGE.format(
            slug=slug,
            title=html.escape(name, quote=True),
            desc=html.escape(describe(r), quote=True),
            url=ORIGIN + "/recipe/" + slug,
            card=CARD,
        )
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page)
    # Drop pages for recipes no longer in the book.
    if os.path.isdir(outdir):
        for entry in os.listdir(outdir):
            if entry not in wanted:
                stale = os.path.join(outdir, entry, "index.html")
                if os.path.isfile(stale):
                    os.remove(stale)
                os.rmdir(os.path.join(outdir, entry))
    print("built %d recipe pages" % len(wanted))


if __name__ == "__main__":
    main()
