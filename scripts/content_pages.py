"""Editorial pages for the static FR SPORT Parts Taxonomy site."""

from html import escape


REPO = "https://github.com/frsport/frsport-parts-taxonomy"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
SOURCE = '<a href="https://taxonomy.frsport.com">https://taxonomy.frsport.com</a>'


def attribution(release, license_name):
    cc_credit = f"""<blockquote><p>FR SPORT Parts Taxonomy, © 2026 FR SPORT.
        {SOURCE}<br>CC BY 4.0 · <a href="{CC_BY}">{CC_BY}</a></p></blockquote>
        <p>Keep the supplied notices. If you adapt the data, add a short note to the
        credit, such as “We translated the part names into Spanish.”</p>"""
    if license_name.upper().replace("-", " ") == "CC BY 4.0":
        credit = f"""<p>FR SPORT’s original data in release {release} uses Creative Commons
            Attribution 4.0 International (CC BY 4.0). You can copy, share and adapt it,
            including for commercial use.</p>
            <h2>How to attribute</h2>
            <p>Include this credit on your shop’s credits page or alongside a download.</p>
            {cc_credit}"""
    elif license_name.upper() == "MIT":
        credit = f"""<p>FR SPORT’s data in release {release} carries the MIT License.
            You can use it in your shop, copy it and adapt it.</p>
            <h2>How to attribute</h2>
            <p>For this release, you can copy this credit onto your store’s credits
            page or into the readme for your catalog.</p>
            <blockquote><p>FR SPORT Parts Taxonomy, release {release}. © 2026 FR SPORT.
            MIT License.<br>{SOURCE}</p></blockquote>
            <p>When you share copies or substantial portions, include the full
            <a href="/data/LICENSE.txt">FR SPORT copyright and permission notice</a>
            with your distribution. The credit line gives shoppers a way back to the project.</p>"""
    else:
        credit = f"""<p>Release {release} identifies its data license as
            {escape(license_name)}. Follow the terms shipped with your copy.</p>
            <h2>How to attribute</h2><p>Credit FR SPORT Parts Taxonomy and link to {SOURCE}.</p>"""
    return f"""{credit}
        <p><a class="text-link" href="/data/LICENSE.txt">Read the MIT license <span aria-hidden="true">→</span></a></p>
        <h2>Code and third-party material</h2>
        <p>FR SPORT’s code uses the <a href="/data/LICENSE.txt">MIT License</a>.
        Shopify’s category data and its Shopify-to-Google crosswalk carry Shopify’s
        MIT terms. When redistributing that material, include the Shopify copyright and
        permission notice. <a href="https://github.com/frsport/frsport-parts-taxonomy/blob/main/NOTICE">Read our NOTICE file</a>.</p>
        <p>The site uses Barlow Condensed for headings.
        <a href="/assets/Barlow-LICENSE.txt">Read the font license</a>.</p>"""


def and_list(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def or_list(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " or " + items[-1]


def channel_items(channels, terms):
    """List items for the marketplace mappings kept beside the term file."""
    return "".join(f"<li><strong>{escape(name)}</strong> has a category mapping for {count:,} of {terms:,} terms.</li>"
                   for name, count in channels or [])


def supplier_note(channels, suppliers):
    """Supplier crosswalk coverage, and where the files that are not in terms.json live."""
    if not channels and not suppliers:
        return ""
    names = [escape(name) for name, _ in channels or []]
    files = (["the supplier crosswalks"] if suppliers else []) + ([f"the {and_list(names)} mappings"] if names else [])
    text = ""
    if suppliers:
        text = f"Supplier crosswalks match {and_list([f'{count:,} terms to {escape(name)}' for name, count in suppliers])}. "
    files[0] = files[0][0].upper() + files[0][1:]
    return (f"<p>{text}{and_list(files)} are separate files in the "
            f'<a href="{REPO}/tree/main/data">data folder on GitHub</a>. '
            '<a href="/suppliers/">How supplier matching works</a>.</p>')


def release_downloads(context):
    """Render same-origin downloads with the release version in their suggested names."""
    links = []
    version = escape(context["release"])
    for filename, label in (("terms.json", "Term records"), ("categories.json", "Category tree")):
        size = context["download_bytes"][filename]
        if size >= 1_000_000:
            display_size = f"{size / 1_000_000:,.2f} MB"
        else:
            display_size = f"{size / 1_000:,.1f} kB"
        links.append(f'<a class="file-download" href="/data/{filename}" download="frsport-{version}-{filename}">'
                     f'<strong>{label}</strong><small>JSON · {display_size}</small>'
                     '<span aria-hidden="true">↓</span></a>')
    return '<div class="file-downloads">' + "".join(links) + '</div>'


def content_pages(context):
    """Return page titles, descriptions and body markup keyed by URL slug."""
    release = escape(context["release"] or "unversioned")
    terms = context["terms"]
    example = context.get("guide_term")
    example_path = ""
    if example:
        category = example.get("category") or example["family"]
        subcategory = example.get("subcategory") or example["group"]
        parts = [("c", category), ("c", subcategory), ("t", example)]
        links = [f'<a href="/{kind}/{escape(item["id"])}/">{escape(item["name"])}</a>'
                 for kind, item in parts]
        example_path = f'<p>Follow this path in the current release.<br>{"&nbsp;› ".join(links)}</p>'
    channel_names = ["Shopify", "Google Shopping"] + [escape(name) for name, _ in context.get("channels") or []]
    suppliers = context.get("suppliers") or []
    supplier_coverage = ""
    if suppliers:
        supplier_coverage = ("This release matches "
                             + and_list([f"{count:,} terms to {escape(name)}" for name, count in suppliers]) + ". ")
    return {
        "about": (
            "Why FR SPORT built this",
            "The story behind FR SPORT’s open parts vocabulary and the naming rules that shape it.",
            """
            <p>Ask for a battery at a parts counter and everyone knows where to look.
            A shopper should be able to type that same word into a store and find the
            right shelf. That’s the idea behind the FR SPORT Parts Taxonomy.</p>
            <h2>From our parts counter to yours</h2>
            <p>FR SPORT has been run by enthusiasts for enthusiasts since 2001. We’re sharing our parts vocabulary
            so a one-person race shop can start with the same names as a distributor
            carrying thousands of lines. A common set of names also helps a customer
            find the same kind of part across brands.</p>
            <h2>What goes under one name?</h2>
            <p>Use the name mechanics and enthusiasts reach for, whether it’s a shift knob,
            a brake booster or a set of floor mats. Products under one name should be
            recognizably the same kind of thing. A brake pad and a brake pad shim each
            earn their own term because they do different jobs.</p>
            <p>When the same part goes in two places, record position as a detail.
            A set of rear brake pads belongs under <a href="/t/FRS-T-0116/">Brake Pads</a>, with
            <strong>Rear</strong> as its position. Keep the position word when it names
            a distinct component, as in <a href="/t/FRS-T-0130/">Front Splitter</a>.</p>
            <h2>Room for the whole shop</h2>
            <p>Cars and trucks share a lot of parts language with motorcycles, mopeds,
            off-road rigs, race cars and bicycles. Our scope also includes what keeps
            a shop running, from tools and supplies to team shirts. If we’re missing a
            term you use at the counter, we’d like to hear it.
            <a href="/contribute/">Suggest a term</a>.</p>
            """,
        ),
        "guide": (
            "How to use the taxonomy",
            "Find a part, assign it to a product, and use its permanent ID in a shop catalog.",
            f"""
            <p>Start with what’s in the box. If you sell a set of brake pads, a shopper
            should be able to find it alongside other brake pads regardless of brand,
            price or the wording on the invoice.</p>
            <h2>Find the part</h2>
            <p>Search for the name you know, including abbreviations. Try
            <a href="/search/?q=CAI">searching for CAI</a> and open
            <a href="/t/FRS-T-0001/">Cold Air Intake</a>. CAI is a synonym, so either
            name leads to the same part type.</p>
            <p>To browse, choose a category, then a subcategory, then the part.
            A path like <strong>Interior&nbsp;› Accessories&nbsp;› Floor Mats</strong> illustrates
            the two navigation levels above a term. The path on a term’s page takes you
            back to its neighbors.</p>
            {example_path}
            <h2>Classify a product</h2>
            <ol>
              <li><strong>Choose the term.</strong> Check what the product does.
              <a href="/t/FRS-T-0116/">Brake Pads</a> and
              <a href="/t/FRS-T-1259/">Brake Pad Shims</a> can appear on the same
              invoice, but belong under different terms.</li>
              <li><strong>Record the ID.</strong> Save the <code>FRS-T-</code> identifier
              alongside your SKU. Use the name as the customer-facing label. A rename
              keeps the ID, so you can refresh the label later.</li>
              <li><strong>Add product details.</strong> For rear pads, save
              <strong>Rear</strong> in your position field. Keep brand, compound and exact
              vehicle fitment on the product record.</li>
            </ol>
            <h2>Connect your store</h2>
            <p>Look up the term’s {or_list(channel_names)} mapping when preparing a
            channel feed. Several FRS terms can share a broader channel category.
            Use the published channel ID where it fits your item and review any blanks.</p>
            <p>For a bulk import, match products to IDs in the
            <a href="/data/terms.json">term data</a> and join each term to the
            <a href="/data/categories.json">category tree</a> by its category IDs.
            Keep the file’s version with your import so you can compare releases.
            <a href="/releases/#downloads">Download both release files</a>.</p>
            """,
        ),
        "faq": (
            "Frequently asked questions",
            "Answers about fitment, synonyms, permanent IDs, channel mappings and reusing the data.",
            """
            <details open><summary><span class="faq-q">Does a vehicle tag tell me a part fits?</span></summary>
            <p>A tag such as Motorcycle tells you where a type of part is used.
            A Non-vehicle tag means the product is not a vehicle part, for example
            apparel or shop merchandise.
            To choose a particular part, check the manufacturer’s fitment details for
            the year, make, model and configuration.</p></details>
            <details><summary><span class="faq-q">What’s the difference between a term and a synonym?</span></summary>
            <p>The term is the name you put on the shelf. A synonym is another way to
            ask for the same thing. For example, a search for CAI can lead to
            <a href="/t/FRS-T-0001/">Cold Air Intake</a>.</p></details>
            <details><summary><span class="faq-q">Do left and right parts need separate terms?</span></summary>
            <p>If the only difference is the side of the vehicle, use one term and
            record Left or Right as the product’s position. Keep words such as “front”
            in a name when the whole phrase identifies a distinct component, as it does
            for a <a href="/t/FRS-T-0130/">front splitter</a>.</p></details>
            <details><summary><span class="faq-q">What happens if a name changes?</span></summary>
            <p>The part keeps its permanent FRS ID through a rename. Store the ID with
            your SKU, and use the term data from your chosen release to display its
            name. A retired ID stays reserved.</p></details>
            <details><summary><span class="faq-q">Why can two different parts have the same Google category?</span></summary>
            <p>A channel may group several kinds of parts into one category. Keep your
            specific FRS term for browsing, and use its mapped category for the channel.
            Check the <a href="/releases/">release notes</a> for mapping coverage.</p></details>
            <details><summary><span class="faq-q">Can I use the taxonomy in a commercial store?</span></summary>
            <p>Yes. Keep the license and notices for the release you use. Our
            <a href="/license/">attribution guide</a> has a credit you can add to a
            shop or catalog download.</p></details>
            """,
        ),
        "contribute": (
            "Contribute a correction",
            "Suggest a part, add a name people search for, or correct a category or channel mapping.",
            f"""
            <p>If you know what a part is called at the track, in a bike shop or at a
            service counter, that’s a good place to start. A public example and a few
            words about the part are enough to open a suggestion.</p>
            <h2>Choose the change</h2>
            <ul>
              <li><strong>Another name for the same part.</strong> Search the existing terms.
              Include the FRS ID, your suggested wording and an example of how people use it.
              <a href="{REPO}/issues/new?template=synonym-or-rename.md">Suggest a synonym or rename</a>.</li>
              <li><strong>A missing part.</strong> Describe what comes in the box, what
              job it does and which category and subcategory fit. Write the description
              in your own words. <a href="{REPO}/issues/new?template=new-term.md">Propose a new term</a>.</li>
              <li><strong>A filing or mapping mistake.</strong> Send the term ID, the
              current placement and the one you’d use. For a channel mapping, link
              the official category. <a href="{REPO}/issues/new">Report a correction</a>.</li>
            </ul>
            <h2>Send an edit</h2>
            <p>Use a branch for one change. For a rename, keep the FRS ID and include
            the old name as a synonym if people still use it. Then:</p>
            <ol>
              <li>Run <code>python3 scripts/validate.py</code>.</li>
              <li>Run <code>python3 scripts/build_site.py</code>.</li>
              <li>Fill in the pull request template.</li>
            </ol>
            <p>FR SPORT reviews submissions and Dung Nguyen merges approved changes.</p>
            <p><a href="{REPO}/blob/main/CONTRIBUTING.md">Read the contribution guide</a>
            or <a href="/search/">search existing terms</a>.</p>
            """,
        ),
        "releases": (
            "Release notes",
            "See what is in this build, download the release files, and check marketplace and supplier mapping coverage.",
            f"""
            <h2>Data release {release}</h2>
            <p>This build contains <strong>{terms:,} part types</strong> in
            {context['categories']:,} categories and {context['subcategories']:,} subcategories,
            with {context['synonyms']:,} synonyms across the terms.</p>
            <ul>
              <li><strong>Shopify</strong> has a category mapping for {context['shopify']:,} of {terms:,} terms.</li>
              <li><strong>Google Shopping</strong> has a category mapping for {context['google']:,} of {terms:,} terms.</li>
              {channel_items(context.get('channels'), terms)}
            </ul>
            {supplier_note(context.get('channels'), context.get('suppliers'))}
            <p>The term file records Shopify taxonomy version {escape(context["upstream_version"])}
            and Google taxonomy version {escape(context["google_version"])}.
            <a href="https://github.com/Shopify/product-taxonomy">Browse Shopify’s taxonomy and crosswalks</a>.</p>
            <h2 id="downloads">Download the data</h2>
            <p>Save both files from release {release}. The term records hold part names,
            synonyms and channel mappings. The category tree lists each subcategory and its parent.</p>
            {release_downloads(context)}
            <p>Keep the <a href="/data/LICENSE.txt">FR SPORT MIT license</a> and the
            <a href="https://github.com/frsport/frsport-parts-taxonomy/blob/main/NOTICE">NOTICE file</a> with your copy.
            <a href="/license/">Get an attribution example</a>.</p>
            <h2>December 1, 2026 · First public data release</h2>
            <p>The first release published 4,025 part types with permanent term pages,
            two levels of category browsing, synonym search and downloadable JSON.
            It included Shopify and Google mappings for 3,206 terms.
            <a href="{REPO}/tree/fda864756362ebdb132140bf3713027f2b59dd08">Browse the original release files</a>.</p>
            <h2>Expansion plans at launch</h2>
            <p>The launch roadmap called for plainer names, better synonym coverage and
            supplier crosswalks for Turn 14 and Motorstate. It also set Shopify and Google
            coverage ahead of mappings for eBay, Amazon, Meta and Microsoft.
            <a href="/suppliers/">Read about supplier matching</a>.</p>
            """,
        ),
        "license": (
            "License & attribution",
            "Which license covers the data and code, how to credit FR SPORT, and which Shopify notices to include.",
            attribution(release, context["data_license"]),
        ),
        "suppliers": (
            "Using supplier crosswalks",
            "How the Turn 14 and Motorstate crosswalks link FR SPORT terms to supplier catalog branches, and how to review the matches before an import.",
            f"""
            <p>A supplier crosswalk links each FRS term to the branch of a supplier’s
            catalog where that kind of part is sold, such as a Turn&nbsp;14 line-card
            department or a Motorstate catalog section. It can get a catalog import most
            of the way there. A broad branch can still hold many different parts.</p>
            <h2>Check what the supplier actually sells</h2>
            <p>Turn&nbsp;14’s “Brakes, Rotors &amp; Pads” department links to dozens of
            FRS terms, from <a href="/t/FRS-T-0116/">Brake Pads</a> to
            <a href="/t/FRS-T-1259/">Brake Pad Shims</a>. Consider a product from that
            department titled “rear brake pad shims.” The words “brake pad” alone could
            suggest Brake Pads. The item in the box is a set of shims, so Brake Pad Shims
            is the better match. Keep Rear as the position.</p>
            <h2>Review a batch before importing it</h2>
            <ol>
              <li>Keep the original supplier branch and item name next to the suggested
              FRS ID so a reviewer can see how the match was made.</li>
              <li>Check a sample from each branch. Set aside mixed branches, kits and
              unclear titles for individual review.</li>
              <li>Save the verified term ID with each product. Then look up the term’s
              channel mappings for the destinations you sell on.</li>
            </ol>
            <h2>Coverage and confidence</h2>
            <p>{supplier_coverage}Each match carries a confidence of high, medium or low.
            Review medium and low matches before you rely on them. Term pages list their
            matches under Supplier matches, and the files are in the
            <a href="{REPO}/tree/main/data/crosswalks">crosswalks folder on GitHub</a>.
            <a href="{REPO}/blob/main/docs/crosswalks.md#supplier-crosswalks">Read how the crosswalks were built</a>.</p>
            """,
        ),
    }
