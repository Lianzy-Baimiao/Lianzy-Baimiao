"""Small, dependency-free SVG components for the terminal profile."""

from html import escape
import unicodedata

WIDTH = 840
COMPACT_WIDTH = 420
BG = "#0d1117"
SELECTED = "#111f29"
BORDER = "#303b47"
INK = "#dbe5ef"
MUTED = "#8b9bab"
CYAN = "#7dd3fc"
GREEN = "#a7d7a0"
AMBER = "#eac184"
FONT = '"Cascadia Mono","SFMono-Regular",Consolas,"Liberation Mono",monospace'


def clip(label, max_units):
    """Keep CJK and long repository names inside a monospace column."""
    label = " ".join(str(label).split())
    if sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in label) <= max_units:
        return label
    result, used = [], 0
    for char in label:
        units = 2 if unicodedata.east_asian_width(char) in "WF" else 1
        if used + units > max_units - 1:
            break
        result.append(char)
        used += units
    return "".join(result) + "…"


def text(label, x, y, size=14, color=INK, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(label))}</text>'
    )


def line(x1, y1, x2, y2, color=BORDER):
    return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}"/>'


def panel(width, height, title, description="", selected=False):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(description or title)}</desc>',
        f'<style>text{{font-family:{FONT};font-variant-ligatures:none}}</style>',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
        f'fill="{SELECTED if selected else BG}" stroke="{BORDER}"/>',
    ]


def header(user, total, issues, prs, compact=False):
    width = COMPACT_WIDTH if compact else WIDTH
    height = 112 if compact else 114
    out = panel(width, height, f"{user} / projects", f"{total} public repositories, {issues} open issues, {prs} open pull requests")
    if compact:
        out += [
            text("~/" + user, 18, 28, 17, CYAN, 600),
            text(f"{total:02} repos", 18, 55, 15),
            text(f"{issues:02} issues", 154, 55, 15, AMBER if issues else MUTED),
            text(f"{prs:02} prs", width - 18, 55, 15, MUTED, anchor="end"),
            line(1, 72.5, width - 1, 72.5),
            text("recent releases / ↓", 18, 97, 15, GREEN),
        ]
    else:
        out += [
            text("lianzy@github", 20, 28, 16, GREEN, 600),
            text("~/projects", 174, 28, 16, CYAN),
            text("PUBLIC REPOSITORIES", width - 20, 28, 12, MUTED, anchor="end"),
            text("$", 20, 57, 15, CYAN),
            text("ls --sort=release", 40, 57, 15),
            text(f"{total:02} repos", 456, 57, 14),
            text(f"{issues:02} issues", 589, 57, 14, AMBER if issues else MUTED),
            text(f"{prs:02} prs", width - 20, 57, 14, MUTED, anchor="end"),
            line(1, 73.5, width - 1, 73.5),
            text("REPOSITORY", 48, 99, 12, MUTED),
            text("RELEASE", 438, 99, 12, MUTED),
            text("ISS / PR", 654, 99, 12, MUTED, anchor="middle"),
            text("PUBLISHED", width - 20, 99, 12, MUTED, anchor="end"),
        ]
    return out + ["</svg>"]


def project_row(repo, number, published, selected=False, compact=False):
    width = COMPACT_WIDTH if compact else WIDTH
    height = 114 if compact else 70
    name = repo["name"]
    stars = repo.get("stargazerCount", 0)
    release = repo["latestRelease"]
    issues, prs = repo["issues"]["totalCount"], repo["pullRequests"]["totalCount"]
    label = f"{name} · ★{stars} · {issues} open issues · {prs} open pull requests"
    out = panel(width, height, name, label, selected)
    accent = CYAN if selected else MUTED
    if selected:
        out.append(f'<path d="M1.5 1V{height - 1}" stroke="{CYAN}" stroke-width="3"/>')
    marker = ">" if selected else f"{number:02}"
    description = repo.get("description") or ""
    tag = release["tagName"] if release else "no release"
    if compact:
        out += [
            text(marker, 14, 27, 14, accent),
            text(f"{clip(name, 26)}  ★{stars}", 42, 27, 17, INK, 600),
            text(clip(description, 47), 42, 49, 13, MUTED),
            text(clip(tag, 24), 42, 73, 14, GREEN if release else MUTED),
            text(published or "--", width - 18, 73, 13, MUTED, anchor="end"),
            text(f"issues {issues:02}", 42, 98, 14, AMBER if issues else MUTED),
            text(f"pr {prs:02}", 180, 98, 14, CYAN if prs else MUTED),
            text("repo →", width - 18, 98, 13, accent, anchor="end"),
        ]
    else:
        out += [
            text(marker, 17, 29, 13, accent),
            text(f"{clip(name, 31)}  ★{stars}", 48, 29, 15, INK, 600),
            text(clip(tag, 19), 438, 29, 13, GREEN if release else MUTED),
            text(f"{issues:02}", 630, 29, 14, AMBER if issues else MUTED, anchor="middle"),
            text("/", 654, 29, 13, MUTED, anchor="middle"),
            text(f"{prs:02}", 678, 29, 14, CYAN if prs else MUTED, anchor="middle"),
            text(published or "--", width - 20, 29, 13, MUTED, anchor="end"),
            text(clip(description, 94), 48, 53, 12, MUTED),
            text("↗", width - 20, 53, 14, accent, anchor="end"),
        ]
    return out + ["</svg>"]


def section(title, count, compact=False):
    width = COMPACT_WIDTH if compact else WIDTH
    out = panel(width, 40, title)
    out += [
        text(title, 18, 26, 15 if compact else 13, CYAN),
        text(f"{count:02} repos", width - 18, 26, 13, MUTED, anchor="end"),
    ]
    return out + ["</svg>"]


def footer(compact=False):
    width = COMPACT_WIDTH if compact else WIDTH
    out = panel(width, 36, "点击项目行打开仓库 · 每小时自动更新")
    out += [
        text("$", 18, 24, 14, GREEN),
        f'<rect x="34" y="13" width="7" height="13" fill="{GREEN}"/>',
        text("click a repo / synced hourly", width - 18, 24, 13 if compact else 12, MUTED, anchor="end"),
    ]
    return out + ["</svg>"]
