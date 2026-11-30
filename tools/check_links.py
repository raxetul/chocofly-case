#!/usr/bin/env python3
"""Check the relative links in every Markdown file of the repository.

For each *.md file (vendor/ and dot folders excluded), every relative link
target must exist, and every #anchor must match a heading in the target
file (GitHub anchor rules). External links (http, https, mailto) are not
checked. Links in fenced code blocks and inline code are ignored.

Usage: python3 tools/check_links.py [repo_root]
Exit status: 0 = no broken links, 1 = broken links found.
Standard library only.
"""
import os
import re
import sys
from urllib.parse import unquote

EXCLUDE_DIRS = {"vendor", "node_modules", "verify"}
MD_LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HTML_LINK = re.compile(r"""<(?:a|img)\b[^>]*?\b(?:href|src)\s*=\s*["']([^"']+)["']""", re.I)
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HTML_ID = re.compile(r"""<a\b[^>]*\b(?:id|name)\s*=\s*["']([^"']+)["']""", re.I)


def strip_code(text):
    """Return the lines with fenced code blocks blanked and inline code removed."""
    out, fence = [], None
    for line in text.splitlines():
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m:
            mark = m.group(1)[0] * 3
            if fence is None:
                fence = mark
            elif mark == fence:
                fence = None
            out.append("")
            continue
        out.append("" if fence else re.sub(r"`[^`]*`", "", line))
    return out


def slug(heading):
    """GitHub anchor: lowercase, drop punctuation except - and _, spaces to -."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)  # link text only
    text = re.sub(r"<[^>]+>", "", text).replace("`", "").lower()
    text = "".join(c for c in text if c.isalnum() or c in " -_")
    return text.replace(" ", "-")


def anchors(path, cache={}):
    if path not in cache:
        found, seen = set(), {}
        with open(path, encoding="utf-8") as f:
            lines = strip_code(f.read())
        for line in lines:
            found.update(HTML_ID.findall(line))
            m = HEADING.match(line)
            if not m:
                continue
            base = slug(m.group(2))
            n = seen.get(base, 0)
            seen[base] = n + 1
            found.add(base if n == 0 else f"{base}-{n}")
        cache[path] = found
    return cache[path]


def md_files(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in EXCLUDE_DIRS and not x.startswith("."))
        for name in sorted(files):
            if name.endswith(".md"):
                yield os.path.join(d, name)
    gh = os.path.join(root, ".github")  # dot folder, but holds the PR template
    for d, _, files in os.walk(gh):
        for name in sorted(files):
            if name.endswith(".md"):
                yield os.path.join(d, name)


def check(root):
    broken, count = [], 0
    for md in md_files(root):
        with open(md, encoding="utf-8") as f:
            lines = strip_code(f.read())
        for no, line in enumerate(lines, 1):
            for target in MD_LINK.findall(line) + HTML_LINK.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                    continue  # external: http, https, mailto, …
                count += 1
                file_part, _, anchor = target.partition("#")
                dest = md if not file_part else os.path.normpath(
                    os.path.join(os.path.dirname(md), unquote(file_part)))
                where = f"{os.path.relpath(md, root)}:{no}: {target}"
                if not os.path.exists(dest):
                    broken.append(f"{where}  (missing file)")
                elif anchor and dest.endswith(".md") and unquote(anchor) not in anchors(dest):
                    broken.append(f"{where}  (missing anchor)")
    return broken, count


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else
                           os.path.join(os.path.dirname(__file__), ".."))
    broken, count = check(root)
    for b in broken:
        print(b)
    print(f"{count} relative links checked, {len(broken)} broken")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
