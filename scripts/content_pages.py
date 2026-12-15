"""Editorial pages for the static FR SPORT Parts Taxonomy site."""

from html import escape


REPO = "https://github.com/frsport/frsport-parts-taxonomy"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
SOURCE = '<a href="https://taxonomy.frsport.com">https://taxonomy.frsport.com</a>'


def attribution(release, license_name):
    cc_credit = f"""<blockquote><p>FR SPORT Parts Taxonomy, © 2026 FR SPORT.
        {SOURCE}<br>CC BY 4.0 · <a href="{CC_BY}">{CC_BY}</a></p></blockquote>
        <p>Keep the supplied notices. You can place this credit on your store footer,
        credits/about page, or product feed documentation. If you adapt the data, add a short note
        to the credit, such as “We translated the part names into Spanish.”</p>"""
    is_cc = license_name.upper().replace("-", " ") == "CC BY 4.0"
    if is_cc:
        credit = f"""<p>FR SPORT’s original data in release {release} uses Creative Commons
            Attribution 4.0 International (CC BY 4.0). You can copy, share and adapt it,
            including for commercial use, as long as you credit FR SPORT and link back.</p>
            <h2>How to attribute</h2>
            <p>Include this credit on your storefront footer, credits page, or alongside a catalog download.</p>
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
    license_link_label = "Read the CC BY 4.0 data license" if is_cc else f"Read the {escape(license_name)} license"
    return f"""{credit}
        <p><a href="/data/LICENSE.txt">{license_link_label}</a>.</p>
        <h2>Code and third-party material</h2>
        <p>FR SPORT’s build, validation, and contribution scripts use the
        <a href="/data/CODE-LICENSE.txt">MIT License</a>.
        Shopify’s category data and its Shopify-to-Google crosswalk carry Shopify’s
        MIT terms. Government and encyclopedia vehicle crosswalks keep their upstream notices
        (US NHTSA vPIC Public Domain, Japan MLIT PDL 1.0, Canada NRCan Open Government Licence,
        and Wikipedia CC BY-SA 4.0). When redistributing that material, include the upstream copyright and
        permission notices. <a href="https://github.com/frsport/frsport-parts-taxonomy/blob/main/NOTICE">Get the full upstream notice</a>.</p>
        <p>The site includes <a href="/assets/Inter-LICENSE.txt">Inter</a> and
        <a href="/assets/Barlow-LICENSE.txt">Barlow Condensed</a> under the SIL Open Font License.
        The GitHub mark comes from <a href="/assets/Octicons-LICENSE.txt">Octicons (MIT)</a>.</p>"""


def release_downloads(context):
    """Render same-origin downloads with the release version in their suggested names."""
    links = []
    version = escape(context["release"])
    files = (
        ("terms.json", "Term records"),
        ("categories.json", "Category tree"),
        ("vehicles.json", "Vehicle models"),
        ("brands.json", "Brands"),
        ("attributes.json", "Product attributes"),
        ("term-attributes.json", "Term attribute bindings"),
        ("part-applicability.json", "Part applicability rules"),
        ("vehicle-part-edges.json", "Vehicle-part overrides"),
    )
    for filename, label in files:
        if filename not in context["download_bytes"]:
            continue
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
        example_path = f'<p>Follow this path in the current release.<br>{" › ".join(links)}</p>'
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
            A set of rear brake pads belongs under <strong>Brake Pads</strong>, with
            <strong>Rear</strong> as its position. Keep the position word when it names
            a distinct component, as in <strong>Front Pipe</strong> for an exhaust.</p>
            <h2>Room for the whole shop</h2>
            <p>Cars and trucks share a lot of parts language with motorcycles, mopeds,
            off-road rigs, race cars and bicycles. Our scope also includes what keeps
            a shop running, from tools and supplies to team shirts. If we’re missing a
            term you use at the counter, we’d like to hear it.
            <a href="/suggest/">Suggest a term</a>.</p>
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
            A path like <strong>Interior › Accessories › Floor Mats</strong> illustrates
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
            <p>Look up the term’s Shopify or Google Shopping mapping when preparing a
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
            <details open><summary>Does a vehicle tag tell me a part fits?</summary>
            <p>A tag such as Motorcycle tells you where a type of part is used.
            A Non-vehicle tag means the product is not a vehicle part, for example
            apparel or shop merchandise.
            To choose a particular part, check the manufacturer’s fitment details for
            the year, make, model and configuration.</p></details>
            <details><summary>What’s the difference between a term and a synonym?</summary>
            <p>The term is the name you put on the shelf. A synonym is another way to
            ask for the same thing. For example, a search for CAI can lead to
            <a href="/t/FRS-T-0001/">Cold Air Intake</a>.</p></details>
            <details><summary>Do left and right parts need separate terms?</summary>
            <p>If the only difference is the side of the vehicle, use one term and
            record Left or Right as the product’s position. Keep words such as “front”
            in a name when the whole phrase identifies a distinct component, as it does
            for an exhaust front pipe.</p></details>
            <details><summary>What happens if a name changes?</summary>
            <p>The part keeps its permanent FRS ID through a rename. Store the ID with
            your SKU, and use the term data from your chosen release to display its
            name. A retired ID stays reserved.</p></details>
            <details><summary>Why can two different parts have the same Google category?</summary>
            <p>A channel may group several kinds of parts into one category. Keep your
            specific FRS term for browsing, and use its mapped category for the channel.
            Check the <a href="/releases/">release notes</a> for mapping coverage.</p></details>
            <details><summary>Can I use the taxonomy in a commercial store?</summary>
            <p>Yes. Keep the license and notices for the release you use. Our
            <a href="/license/">attribution guide</a> has a credit you can add to a
            shop or catalog download.</p></details>
            """,
        ),
        "contribute": (
            "Contribute to the taxonomy",
            "Know another name for a part? You can help with one example. No coding experience required.",
            f"""
            <h2>Contribute with your email</h2>
            <p><a href="/suggest/">Suggest a change</a> without a GitHub account.
            Enter the code we send to your inbox, then describe the change.</p>
            <p><a href="/search/">Search the taxonomy</a> first. On a record, choose
            <strong>Suggest a change</strong> to include its ID automatically.</p>
            <p>We keep your email private. A reviewer may share your suggestion and example link publicly.
            Use your own words and leave out personal information and licensed catalog data.</p>
            <h2>Prefer GitHub?</h2>
            <ul>
              <li><a href="{REPO}/issues/new?template=new-term.md">Suggest a missing part</a>.
              Describe what it does and where you would look for it.</li>
              <li><a href="{REPO}/issues/new?template=synonym-or-rename.md">Add a synonym or correct a name</a>.
              Include the ID, your wording, and a public example.</li>
              <li><a href="{REPO}/issues/new">Report a problem</a>.
              Share the page link and explain what needs to change.
              For a category mapping, include the official category link.</li>
            </ul>
            <h2>Send a pull request</h2>
            <p>You can also improve the website, documentation, vehicle records, or data.
            <a href="{REPO}/issues">Check open issues</a> for work in progress.</p>
            <ol>
              <li>Read the <a href="{REPO}/blob/main/CONTRIBUTING.md">contribution guide</a> and
              <a href="/license/">license terms</a>.</li>
              <li>Make one change on a branch. Keep permanent IDs intact.</li>
              <li>Run the <a href="{REPO}#quick-start">project checks</a> and complete the pull request template.</li>
            </ol>
            <p>FR SPORT maintainers review proposals and pull requests before publication.</p>
            """,
        ),
        "releases": (
            "Release notes",
            "See what is in this build, download the release files, and check Shopify and Google mapping coverage.",
            f"""
            <h2>Data release {release}</h2>
            <p>This build contains <strong>{terms:,} part terms</strong> in
            {context['categories']:,} categories and {context['subcategories']:,} subcategories,
            with {context['synonyms']:,} synonyms across the terms{f", plus <strong>{context['vehicles']:,} vehicles</strong>, <strong>{context['brands']:,} canonical brands</strong>, and <strong>{context['attributes']:,} product metafields</strong>" if context.get('vehicles') else ""}.</p>
            <ul>
              <li><strong>Shopify</strong> has a category mapping for {context['shopify']:,} of {terms:,} terms.</li>
              <li><strong>Google Shopping</strong> has a category mapping for {context['google']:,} of {terms:,} terms.</li>
            </ul>
            <p>The term file records Shopify taxonomy version {escape(context["upstream_version"])}
            and Google taxonomy version {escape(context["google_version"])}.
            <a href="https://github.com/Shopify/product-taxonomy">Browse Shopify’s taxonomy and crosswalks</a>.</p>
            <h2 id="downloads">Download the data</h2>
            <p>Start with <strong>Term records</strong> for names, synonyms, and mappings.
            Use the <strong>Category tree</strong> to organize them by category and subcategory.</p>
            {release_downloads(context)}
            <p>Keep the <a href="/data/LICENSE.txt">FR SPORT {escape(context["data_license"])} data license</a>,
            <a href="/data/CODE-LICENSE.txt">MIT code license</a> and
            <a href="https://github.com/frsport/frsport-parts-taxonomy/blob/main/NOTICE">upstream notices</a> with your copy.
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
            "How a shop can match supplier branches and product names to FR SPORT terms and review ambiguous matches.",
            f"""
            <p>A supplier crosswalk suggests an FRS term from a supplier’s category
            branch or from words in a product name. It can get a catalog import most
            of the way there. A broad branch can still contain several different parts.</p>
            <h2>Check what the supplier actually sells</h2>
            <p>Consider a product titled “rear brake pad shims.” The words “brake pad”
            alone could suggest Brake Pads. The item in the box is a set of shims, so
            <a href="/t/FRS-T-1259/">Brake Pad Shims</a> is the better match. Keep
            Rear as the position.</p>
            <h2>Review a batch before importing it</h2>
            <ol>
              <li>Keep the original supplier branch and item name next to the suggested
              FRS ID so a reviewer can see how the match was made.</li>
              <li>Check a sample from each branch. Set aside mixed branches, kits and
              unclear titles for individual review.</li>
              <li>Save the verified term ID with each product. Then look up the term’s
              channel mappings for the destinations you sell on.</li>
            </ol>
            <h2>Turn 14 and Motorstate</h2>
            <p>The first release, 2026.12.01, included channel mappings for Shopify and
            Google. Turn 14 and Motorstate branch and product-name crosswalks were planned
            for later releases. For more recent files, check the
            <a href="{REPO}/tree/main/data">public data directory</a>.</p>
            """,
        ),
    }
