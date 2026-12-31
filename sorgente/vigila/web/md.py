"""The few Markdown marks used by the manual and the news, turned into safe HTML."""
from __future__ import annotations

import re

from markupsafe import Markup, escape


def _inline(text: str) -> str:
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", str(escape(text)))
    out = re.sub(r"`(.+?)`", r"<code>\1</code>", out)
    return re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', out)


def render(text: str) -> Markup:
    html, in_list = [], False
    for line in text.splitlines():
        if line.startswith("- ") != in_list:
            in_list = not in_list
            html.append("<ul>" if in_list else "</ul>")
        if in_list:
            html.append(f"<li>{_inline(line[2:])}</li>")
        elif line.startswith("### "):
            html.append(f"<h3>{_inline(line[4:])}</h3>")
        elif line.startswith("## "):
            html.append(f"<h2>{_inline(line[3:])}</h2>")
        elif line.startswith("> "):
            html.append(f'<p class="note">{_inline(line[2:])}</p>')
        elif line.strip() and not line.startswith(("# ", "![")):  # title and pictures are in the PDF
            html.append(f"<p>{_inline(line)}</p>")
    return Markup("\n".join(html + ["</ul>"] * in_list))  # nosec B704 - every text was escaped above
