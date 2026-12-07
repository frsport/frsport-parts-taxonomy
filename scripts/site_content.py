"""Shared page frame, homepage, and reading layout for the static taxonomy."""

import re
from collections import Counter
from html import escape


REPO = "https://github.com/frsport/frsport-parts-taxonomy"
# In header order. The guide rail lists each section's guides under it (see NAV_SECTIONS).
GUIDES = {
    "guide": "How to use",
    "suppliers": "Supplier crosswalks",
    "faq": "FAQ",
    "about": "About",
    "license": "License & attribution",
    "contribute": "Contribute",
    "suggest": "Suggest a change",
    "releases": "Release notes",
}


# Official FR SPORT marks from the frsport.com header / Shopify Files.
# Header wordmark: cdn/shop/files/frsport_rect_logo.svg?v=1766029801
# Square mark used as the frsport.com favicon and og:image: thumbnailSq2_229647c7-5ad8-43cc-8e1c-bf6aec3725fd.png?v=1625176618
def wordmark():
    return ('<img class="fr-logo" src="/assets/frsport_rect_logo.svg" width="198" height="27" '
            'alt="FR SPORT">')


# Guide pages without their own header link mark the closest section as current.
NAV_SECTIONS = {"faq": "guide", "suppliers": "guide", "license": "about", "contribute": "about", "node": "explorer"}


def site_header(active="", skip_target="main-content", browse_url="/#categories"):
    def link(url, label, key):
        current = ""
        if active == key:
            current = ' aria-current="page"'
        elif NAV_SECTIONS.get(active) == key:
            current = ' aria-current="true"'
        return f'<a href="{url}"{current}>{escape(label)}</a>'

    data_current = ' aria-current="page"' if active == "releases" else ""

    return f"""<a class="skip-to-main" href="#{escape(skip_target)}">Skip to content</a>
<header class="fr-header"><div class="shell">
<a class="fr-brand" href="/">{wordmark()}<span class="brand-title">Parts Taxonomy</span></a>
<button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-menu"><span class="menu-icon" aria-hidden="true"></span><span class="menu-label">Menu</span></button>
<div class="site-menu" id="site-menu"><nav aria-label="Main navigation">
{link(browse_url, 'Browse parts', 'explorer')}{link('/search/', 'Search', 'search')}{link('/guide/', 'How to use', 'guide')}{link('/about/', 'About', 'about')}{link('/suggest/', 'Suggest a change', 'suggest')}
</nav><a class="get-data" href="/releases/#downloads"{data_current}>Get the data <span aria-hidden="true">↓</span></a></div>
</div></header>"""


def site_footer(version):
    return f"""<footer class="fr-footer"><div class="shell footer-grid">
<a class="fr-brand" href="/">{wordmark()}<span class="brand-title">Parts Taxonomy</span></a>
<nav aria-label="Footer navigation">
<a href="/faq/">FAQ</a><a href="/contribute/">Contribute</a><a href="/license/">License &amp; attribution</a><a href="{REPO}">GitHub <span aria-hidden="true">↗</span></a>
</nav>
<p class="footer-meta">Published by <a href="https://frsport.com">FR SPORT</a> · <a href="/releases/">Release {escape(version)}</a></p>
</div></footer>"""


# Added to every page head: marks JavaScript as available before first paint, so the
# compact menu never flashes open on small screens. /assets/site.js runs the menu.
HEAD_SCRIPTS = ('<link rel="preload" href="/assets/barlow-condensed-bold.woff2" as="font" type="font/woff2" crossorigin>'
                '<script>document.documentElement.classList.add("js")</script>'
                '<script src="/assets/site.js" defer></script>')


def layout(title, body, desc, *, version, active="", main_class="w", browse_url="/#categories", head_extra=""):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(desc or title)}">{head_extra}
<link rel="stylesheet" href="/assets/content.css">{HEAD_SCRIPTS}
<link rel="icon" href="/assets/thumbnailSq2.png" type="image/png" sizes="200x200">
<link rel="apple-touch-icon" href="/assets/thumbnailSq2.png">
<meta property="og:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
<meta property="og:image:width" content="200"><meta property="og:image:height" content="200">
<meta name="twitter:card" content="summary"><meta name="twitter:image" content="https://taxonomy.frsport.com/assets/thumbnailSq2.png">
</head><body>
{site_header(active, browse_url=browse_url)}
<main id="main-content" tabindex="-1" class="{main_class}">{body}</main>
{site_footer(version)}
</body></html>"""

# Sidecar mapping files, in the order the release notes list them.
CHANNELS = (("meta", "Meta"), ("microsoft", "Microsoft"), ("ebay", "eBay"), ("amazon", "Amazon"))
SUPPLIER_CHANNELS = (("turn14", "Turn 14"), ("motorstate", "Motorstate"))


def release_context(metadata, terms, categories, channel_rows=None):
    """channel_rows: {node id: {provider: [rows]}} from explorer_mappings.public_mapping_rows."""
    active_terms = [term for term in terms if not term.get("merged_into")]
    levels = Counter(c["level"] for c in categories if not c.get("merged_into"))
    active_ids = {term["id"] for term in active_terms}
    channel_totals = Counter(provider for node_id, rows in (channel_rows or {}).items()
                             if node_id in active_ids for provider, matches in rows.items() if matches)
    return {
        "channels": [(name, channel_totals[key]) for key, name in CHANNELS if channel_totals[key]],
        "suppliers": [(name, channel_totals[key]) for key, name in SUPPLIER_CHANNELS if channel_totals[key]],
        "release": metadata["version"],
        "terms": len(active_terms),
        "categories": levels[1],
        "subcategories": levels[2],
        "synonyms": sum(len(t["synonyms"]) for t in active_terms),
        "shopify": sum(bool(t.get("shopify")) for t in active_terms),
        "google": sum(bool(t.get("google")) for t in active_terms),
        "data_license": metadata["license"],
        "guide_term": next(iter(active_terms), None),
        "upstream_version": metadata.get("shopify_taxonomy_version", ""),
        "google_version": metadata.get("google_taxonomy_version", ""),
    }


def homepage(context, terms, categories):
    active_terms = [t for t in terms if not t.get("merged_into")]
    family_totals = Counter((t.get("category") or t["family"])["id"] for t in active_terms)
    families = sorted((c for c in categories if not c.get("merged_into") and c["level"] == 1),
                      key=lambda c: c["name"].casefold())

    def category_list(items):
        links = []
        for category in items:
            cid = escape(category["id"])
            count = family_totals[category["id"]]
            noun = "term" if count == 1 else "terms"
            links.append(f'<li><a href="/c/{cid}/"><strong>{escape(category["name"])}</strong>'
                         f'<span>{count:,} {noun}</span></a></li>')
        return '<ul class="category-list">' + "".join(links) + "</ul>"

    directory = category_list(families)
    stats = "".join(f'<div><dt>{label}</dt><dd>{context[key]:,}</dd></div>' for key, label in (
        ("terms", "Part types"), ("categories", "Top categories"),
        ("subcategories", "Subcategories"), ("synonyms", "Synonyms")))
    version = escape(context["release"])
    rotor = next(t for t in terms if t["id"] == "FRS-T-0118")
    if rotor.get("merged_into"):
        rotor = next(t for t in active_terms if t["id"] == rotor["merged_into"])
    return keep_brand(f"""
<section class="hero shell" aria-labelledby="home-title">
  <div class="hero-copy">
    <a class="release-tag" href="/releases/"><span aria-hidden="true"></span>Public release <b>{version}</b></a>
    <h1 id="home-title">Parts<br>Taxonomy</h1>
    <p>A free field guide to the names people use at the parts counter. Find a part, see what else it’s called, and use the same name in your shop.</p>
    {search_form()}
    <div class="suggested"><span>Try</span> <a href="/search/?q=brake+pads">brake pads</a>
    <a href="/search/?q=alternator">alternator</a> <a href="/search/?q=CAI">CAI</a></div>
  </div>
  <a class="specimen" href="/t/{escape(rotor["id"])}/">
    <div class="plate"><span class="plate-label">Part reference</span>
      <img src="/assets/brake-rotor.webp" width="855" height="711" alt="A slotted brake rotor with five lug holes and cooling vents between its two faces">
    </div>
    <div class="specimen-caption"><div><span>{escape(rotor["id"])}</span>
    <strong>{escape(rotor["name"])}</strong></div><b aria-hidden="true">→</b></div>
  </a>
</section>
<section class="release-strip" aria-label="Release statistics"><dl class="shell">{stats}</dl></section>
<section class="directory shell" id="categories" aria-labelledby="browse-title">
  <div class="section-intro"><h2 id="browse-title">Browse by category</h2>
  <p>Choose a category, then a subcategory to see its part types.</p></div>
  {directory}
</section>
<section class="story-band"><div class="shell story-grid">
  <div><h2>From our parts counter to yours</h2>
  <p>FR SPORT has been run by enthusiasts for enthusiasts since 2001. We’re sharing the vocabulary behind our shelves so that anyone, from a one-person bike shop to a performance warehouse, can build a catalog customers know how to search.</p>
  <p>The data is free to use. Copy it, adapt it for your shop, and give FR SPORT credit with a link back.</p>
  <a class="text-link" href="/license/">How to credit FR SPORT <span aria-hidden="true">→</span></a></div>
  <div><h2>Where does a part belong?</h2>
  <p>Name it the way you’d ask for it. Brake pads for the rear axle go under <a href="/t/FRS-T-0116/">Brake Pads</a>, with Rear as the position. A <a href="/t/FRS-T-0130/">Front Splitter</a> keeps its name because it’s a distinct component.</p>
  <p>Browse two levels above the part. For example, you might file floor mats under Interior&nbsp;› Accessories&nbsp;› Floor Mats.</p>
  <a class="text-link" href="/guide/">How to use the taxonomy <span aria-hidden="true">→</span></a></div>
</div></section>
<section class="channels shell"><div><h2>Take it to your storefront</h2>
<p>Matched terms carry Shopify, Google Shopping, Meta and Microsoft categories, and eBay mappings cover a first set of terms. We plan to add Amazon as coverage grows.</p></div>
<a class="text-link" href="/releases/">See mapping coverage <span aria-hidden="true">→</span></a></section>
""")


# The header section a guide sits under, as breadcrumbs show it.
SECTION_CRUMBS = {"guide": ("/guide/", "How to use"), "about": ("/about/", "About")}


def keep_brand(html):
    """FR SPORT stays on one line in running text."""
    return html.replace("FR SPORT", "FR&nbsp;SPORT")


def reading_crumbs(slug, title):
    """Home › section › page, styled like the explorer's breadcrumbs."""
    trail = [("/", "Home")]
    if NAV_SECTIONS.get(slug) in SECTION_CRUMBS:
        trail.append(SECTION_CRUMBS[NAV_SECTIONS[slug]])
    items = "".join(f'<li><a href="{url}">{escape(label)}</a></li>' for url, label in trail)
    return (f'<nav aria-label="Breadcrumb" class="detail-crumbs"><ol>{items}'
            f'<li><span aria-current="page">{escape(GUIDES.get(slug, title))}</span></li></ol></nav>')


def guide_rail(slug):
    """Project guides, each section's guides nested under it, as the breadcrumbs nest them."""
    def link(section):
        current = ' aria-current="page"' if slug == section else ""
        return f'<a href="/{section}/"{current}>{escape(GUIDES[section])}</a>'

    groups = []
    for section in GUIDES:
        if section in NAV_SECTIONS:
            continue
        children = "".join(f"<li>{link(child)}</li>" for child in GUIDES if NAV_SECTIONS.get(child) == section)
        groups.append(f"<li>{link(section)}{f'<ul>{children}</ul>' if children else ''}</li>")
    return f'<nav aria-label="Project guides"><h2>Project guides</h2><ul>{"".join(groups)}</ul></nav>'


def longest_word(title):
    """Letters in the title's longest unbreakable run: FR SPORT stays whole, hyphens and slashes break."""
    return max(len(word) for word in re.split(r"[\s/\u2013-]+", title.replace("FR SPORT", "FR_SPORT")) if word)


def reading_page(slug, title, description, article):
    return f"""
<div class="reading shell">
  <div class="reading-heading">{reading_crumbs(slug, title)}
  <h1 style="--word: {longest_word(title)}">{keep_brand(escape(title))}</h1><p>{keep_brand(escape(description))}</p></div>
  <article class="prose" aria-label="{escape(title)}">{keep_brand(article)}</article>
  <aside class="guide-rail">{guide_rail(slug)}</aside>
</div>"""


def search_form(field_id="part-query", placeholder="Search part names"):
    """The site search box (home page and the 404 page)."""
    return f"""<form class="part-search" action="/search/" method="get" role="search">
      <span class="glass" aria-hidden="true"></span>
      <label class="visually-hidden" for="{escape(field_id)}">Search part names and synonyms</label>
      <input id="{escape(field_id)}" type="search" name="q" placeholder="{escape(placeholder)}" required>
      <button type="submit">Search <span aria-hidden="true">→</span></button>
    </form>"""


def notfound_page():
    return f"""
<div class="reading shell single">
  <div class="reading-heading"><p class="eyebrow">Error 404</p>
  <h1 style="--word: {longest_word('Page not found')}">Page not found</h1>
  <p>This page doesn’t exist. If you followed a link to a part, search for it by name. Retired part IDs point to the part that replaced them.</p></div>
  <div class="notfound-tools">
    {search_form("notfound-query")}
    <ul class="quick-links">
      <li><a href="/explorer/"><span>Browse all categories</span> <span aria-hidden="true">→</span></a></li>
      <li><a href="/"><span>Go to the homepage</span> <span aria-hidden="true">→</span></a></li>
      <li><a href="/suggest/"><span>Report a broken link</span> <span aria-hidden="true">→</span></a></li>
    </ul>
  </div>
</div>"""


SUGGEST_LEAD = ("Spot a missing part, a wrong name, a missing synonym or a bad mapping? "
                "Tell us. Use the words mechanics and enthusiasts use.")


# Arriving from a part page (?term=FRS-T-…&name=…), the page names that part before first paint and,
# once the page is parsed, puts it in the title of each GitHub issue link, so the context survives when
# the form is unavailable. One script near the top keeps the link list the article's last child.
SUGGEST_ABOUT = ('<script>(function(){var p=new URLSearchParams(location.search),t=p.get("term")||"",'
                 'n=(p.get("name")||"").trim();if(!/^FRS-T-\\d{4,}$/.test(t))return;'
                 'var e=document.getElementById("suggest-about"),a=document.createElement("a");'
                 'a.href="/t/"+t+"/";a.textContent=n?n+" ("+t+")":t;e.append("About: ",a);e.hidden=false;'
                 'document.addEventListener("DOMContentLoaded",function(){'
                 'document.querySelectorAll("#suggest-github a").forEach(function(l){var u=new URL(l.href);'
                 'u.searchParams.set("title",(n?n+" ":"")+"("+t+")");l.href=u})})})()</script>')


def suggest_article():
    return f"""
<p>If you are classifying a product and the right term is not here, open the closest term and click
<strong>Missing term</strong>. Tag the product with that closest term for now, send the name you need plus
the product title or SKU, and keep going. The review panel adds the term; catalog bots later use the
reassign list in <code>data/reassign-queue.jsonl</code> to move the product. Nothing is written to the
store from this site.</p>
<p class="suggest-about" id="suggest-about" hidden></p>{SUGGEST_ABOUT}
<div id="frs-suggest" class="suggest-form" aria-busy="true"><noscript><p class="form-note">Turn on JavaScript to use this form, or use one of the GitHub links below.</p></noscript>
<p id="frs-msg" class="frs-msg is-note" role="status">The online form is not available right now. Use one of the GitHub links below instead.</p></div>
<h2>Prefer GitHub?</h2>
<ul class="quick-links" id="suggest-github">
  <li><a href="{REPO}/issues/new?template=synonym-or-rename.md"><span>Suggest a synonym or rename</span> <span aria-hidden="true">↗</span></a></li>
  <li><a href="{REPO}/issues/new?template=new-term.md"><span>Propose a new term</span> <span aria-hidden="true">↗</span></a></li>
  <li><a href="{REPO}/issues/new"><span>Report a filing or mapping mistake</span> <span aria-hidden="true">↗</span></a></li>
</ul>"""
