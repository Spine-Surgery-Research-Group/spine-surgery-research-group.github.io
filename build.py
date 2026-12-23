#!/usr/bin/env python3
"""Builds the Mesfin Lab website into the "public" folder.

    python3 build.py            build the site
    python3 build.py --publish  same, but stop if the contact email is missing

Needs only Python 3. Nothing to install.
"""
import datetime
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"
NAV = [("index", "Home"), ("about", "About"), ("projects", "Projects"), ("blog", "Blog"), ("contact", "Contact")]


class SiteError(Exception):
    """A problem the person editing the site can fix."""


# ---------- Markdown (the everyday subset described in README.md) ----------

def inline(text):
    kept = []

    def keep(fragment):
        kept.append(fragment)
        return "\x00%d\x00" % (len(kept) - 1)

    def link(m):
        return keep('<a href="%s">' % m.group(2)) + m.group(1) + keep("</a>")

    text = html.escape(text, quote=True)
    text = re.sub(r"\\([\\`*_\[\]()#!.\-])", lambda m: keep(m.group(1)), text)
    text = re.sub(r"`([^`]+)`", lambda m: keep("<code>%s</code>" % m.group(1)), text)
    url = r"\(((?:[^()\s]|\([^()\s]*\))+)\)"
    text = re.sub(r"!\[([^\]]*)\]" + url, lambda m: keep('<img src="%s" alt="%s" loading="lazy">' % (m.group(2), m.group(1))), text)
    text = re.sub(r"\[([^\]]+)\]" + url, link, text)
    text = re.sub(r"&lt;(https?://[^\s&]+)&gt;", lambda m: keep('<a href="%s">%s</a>' % (m.group(1), m.group(1))), text)
    text = re.sub(r"\*\*(\S(?:.*?\S)?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(\S(?:.*?\S)?)\*", r"<em>\1</em>", text)
    text = re.sub(r"(?<!\w)_(\S(?:.*?\S)?)_(?!\w)", r"<em>\1</em>", text)
    while "\x00" in text:
        text = re.sub("\x00(\\d+)\x00", lambda m: kept[int(m.group(1))], text)
    return text


BULLET = re.compile(r"\s{0,3}[-*+]\s+(.*)")
NUMBER = re.compile(r"\s{0,3}\d+[.)]\s+(.*)")
HEADING = re.compile(r"(#{1,6})\s+(.*?)\s*#*$")
RULE = re.compile(r"\s*([-*_])(\s*\1){2,}\s*$")


def starts_block(line):
    return bool(HEADING.match(line) or RULE.match(line) or BULLET.match(line) or NUMBER.match(line)
                or line.startswith((">", "```")))


def markdown(source):
    lines = source.replace("\r\n", "\n").expandtabs(4).split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(code)))
        elif HEADING.match(line):
            m = HEADING.match(line)
            # The post title is the page's only h1, so headings in the text start at h2.
            level = max(2, len(m.group(1)))
            out.append("<h%d>%s</h%d>" % (level, inline(m.group(2)), level))
            i += 1
        elif RULE.match(line):
            out.append("<hr>")
            i += 1
        elif line.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(re.sub(r"^> ?", "", lines[i]))
                i += 1
            out.append("<blockquote>%s</blockquote>" % markdown("\n".join(quote)))
        elif BULLET.match(line) or NUMBER.match(line):
            pattern, tag = (BULLET, "ul") if BULLET.match(line) else (NUMBER, "ol")
            items = []
            while i < len(lines):
                m = pattern.match(lines[i])
                if m:
                    items.append(m.group(1))
                    i += 1
                elif lines[i].strip() and not starts_block(lines[i]):
                    items[-1] += " " + lines[i].strip()
                    i += 1
                elif not lines[i].strip() and i + 1 < len(lines) and pattern.match(lines[i + 1]):
                    i += 1
                else:
                    break
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % inline(x) for x in items), tag))
        elif re.match(r"</?[a-zA-Z][^>]*>", line):
            raw = []
            while i < len(lines) and lines[i].strip():
                raw.append(lines[i])
                i += 1
            out.append("\n".join(raw))
        else:
            para = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not starts_block(lines[i]):
                para.append(lines[i])
                i += 1
            out.append("<p>%s</p>" % inline(" ".join(p.strip() for p in para)))
    return "\n".join(out)


# ---------- Posts ----------

def read_post(path):
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    meta = {}
    m = re.match(r"\s*---\n(.*?)\n---[ \t]*(?:\n|$)(.*)", text, re.S)
    if m:
        for line in m.group(1).split("\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip().lower()] = value.strip().strip("\"'")
        text = m.group(2)
    if meta.get("draft", "").lower() in ("yes", "true"):
        return None

    title = meta.get("title")
    if not title:
        m = re.match(r"\s*#\s+(.+)\n?", text)
        if not m:
            raise SiteError('posts/%s has no title. Add a line like "title: My post" at the top.' % path.name)
        title, text = m.group(1).strip(), text[m.end():]

    named = re.match(r"(\d{4}-\d{2}-\d{2})[-_ ]*(.*)", path.stem)
    written = meta.get("date") or (named.group(1) if named else "")
    try:
        date = datetime.datetime.strptime(written, "%Y-%m-%d").date()
    except ValueError:
        raise SiteError('posts/%s needs a date. Start the file name with one, like 2027-01-15-my-post.md, '
                        'or add "date: 2027-01-15" at the top.' % path.name)

    slug = re.sub(r"[^a-z0-9]+", "-", (named.group(2) if named and named.group(2) else path.stem if not named else title).lower()).strip("-")
    if not slug:
        raise SiteError("posts/%s needs a file name with letters or numbers in it." % path.name)
    if slug == "index":
        slug = "index-post"

    body = markdown(text)
    first = re.search(r"<p>(.*?)</p>", body, re.S)
    summary = meta.get("summary") or (html.unescape(re.sub(r"<[^>]+>", "", first.group(1))) if first else "")
    if len(summary) > 220:
        summary = summary[:217].rsplit(" ", 1)[0] + "..."
    return dict(title=title, date=date, author=meta.get("author", "Mesfin Lab"), summary=summary,
                slug=slug, body=body, file=path.name)


def load_posts():
    posts, seen = [], {}
    for path in sorted((ROOT / "posts").glob("*.md")):
        if path.name.startswith("_"):
            continue
        post = read_post(path)
        if not post:
            continue
        if post["slug"] in seen:
            raise SiteError("posts/%s and posts/%s would get the same web address. Rename one." % (seen[post["slug"]], path.name))
        seen[post["slug"]] = path.name
        posts.append(post)
    return sorted(posts, key=lambda p: (p["date"], p["slug"]), reverse=True)


def day(date):
    return "%s %d, %d" % (date.strftime("%B"), date.day, date.year)


def post_list(posts):
    if not posts:
        return "<p>No posts yet. The first one is on its way.</p>"
    return '<ul class="posts">%s</ul>' % "".join(
        '<li><h3><a href="blog/%s.html">%s</a></h3><p class="byline"><time datetime="%s">%s</time>, %s</p><p>%s</p></li>'
        % (p["slug"], html.escape(p["title"]), p["date"], day(p["date"]), html.escape(p["author"]), html.escape(p["summary"]))
        for p in posts)


# ---------- The spine drawing on the home page ----------

def spine():
    """T1 to L5, drawn straight. site.js bends it and lets it straighten on scroll."""
    parts, y = [], 24.0
    for n in range(17):
        w, h = 25 + n * 1.45, 20 + n * 0.95
        wing = w / 2 + 13 + n * 0.5
        body = "M%.1f %.1f Q0 %.1f %.1f %.1f Q%.1f 0 %.1f %.1f Q0 %.1f %.1f %.1f Q%.1f 0 %.1f %.1f Z" % (
            -w / 2, -h / 2, -h / 2 + 2, w / 2, -h / 2, w / 2 - 4, w / 2, h / 2, h / 2 - 2, -w / 2, h / 2, -w / 2 + 4, -w / 2, -h / 2)
        arms = "M%.1f -3 L%.1f 0 L%.1f 5 M%.1f -3 L%.1f 0 L%.1f 5" % (-w / 2 + 3, -wing, -w / 2 + 3, w / 2 - 3, wing, w / 2 - 3)
        y += h / 2
        parts.append('<g class="v" data-y="%.1f" transform="translate(80 %.1f)"><path class="arm" d="%s"/><path class="body" d="%s"/>'
                     '<path class="process" d="M0 -3 V%.1f"/></g>' % (y, y, arms, body, h / 2 - 3))
        y += h / 2 + 6
    return '<svg class="spine" viewBox="0 0 160 %d" aria-hidden="true">%s</svg>' % (y + 18, "".join(parts))


# ---------- Pages ----------

def layout(cfg, title, content, current, up="", description=None):
    links = "".join('<li><a href="%s%s.html"%s>%s</a></li>' % (up, slug, ' aria-current="page"' if slug == current else "", label)
                    for slug, label in NAV)
    name = html.escape(cfg["site_name"])
    full = name if current == "index" else "%s | %s" % (html.escape(title), name)
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<meta property="og:title" content="%s">
<meta property="og:type" content="website">
<link rel="icon" href="%sassets/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="%sassets/site.css">
</head>
<body class="page-%s">
<a class="skip" href="#main">Skip to content</a>
<header class="top"><nav aria-label="Main"><a class="brand" href="%sindex.html">%s</a><ul>%s</ul></nav></header>
<main id="main">
%s
</main>
<footer><div class="wrap"><p>%s, MedStar Orthopaedic Institute and Georgetown University School of Medicine, Washington, DC</p>
<p>This site shares research and is not medical advice.</p></div></footer>
<script src="%sassets/site.js" defer></script>
</body>
</html>
""" % (full, html.escape(description or cfg["description"], quote=True), full, up, up, current, up, name, links, content, name, up)


def build(publishing=False):
    cfg = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
    email = cfg.get("contact_email", "").strip()
    if email and not re.match(r"[^@\s?&\"'<>]+@[^@\s?&\"'<>]+\.[^@\s?&\"'<>]+$", email):
        raise SiteError('contact_email in settings.json does not look like an email address: "%s"' % email)
    if publishing and not email:
        raise SiteError("contact_email in settings.json is empty, so the contact form would have nowhere to write to. Fill it in first.")

    # Read everything before touching the old copy, so a mistake never leaves a half-built site.
    posts = load_posts()
    pages = {}
    for slug, label in NAV:
        body = (ROOT / "pages" / (slug + ".html")).read_text(encoding="utf-8")
        body = (body.replace("{{spine}}", spine())
                .replace("{{latest_posts}}", post_list(posts[:3]))
                .replace("{{all_posts}}", post_list(posts))
                .replace("{{contact_email}}", html.escape(email, quote=True)))
        pages[slug + ".html"] = layout(cfg, label, body, slug)
    for p in posts:
        # Posts live one folder down, so point "assets/..." at the right place.
        body = re.sub(r'((?:src|href)=")(?=assets/)', r"\1../", p["body"])
        article = ('<article class="wrap post"><h1>%s</h1><p class="byline"><time datetime="%s">%s</time>, %s</p>%s'
                   '<p class="back"><a href="../blog.html">All posts</a></p></article>'
                   % (html.escape(p["title"]), p["date"], day(p["date"]), html.escape(p["author"]), body))
        pages["blog/%s.html" % p["slug"]] = layout(cfg, p["title"], article, "blog", "../", p["summary"])

    if OUT.exists():
        shutil.rmtree(str(OUT))
    (OUT / "blog").mkdir(parents=True)
    shutil.copytree(str(ROOT / "assets"), str(OUT / "assets"), ignore=shutil.ignore_patterns(".*"))
    for name, content in pages.items():
        (OUT / name).write_text(content, encoding="utf-8")
    print("Built %d pages and %d blog post%s into %s" % (len(NAV), len(posts), "" if len(posts) == 1 else "s", OUT))
    if not email:
        print("Reminder: contact_email in settings.json is still empty.")


if __name__ == "__main__":
    try:
        build("--publish" in sys.argv[1:])
    except SiteError as problem:
        sys.exit("Site not built. " + str(problem))
