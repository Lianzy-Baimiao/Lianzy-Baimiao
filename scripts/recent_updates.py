"""定时生成紧凑的项目卡片，更新主页的版本和未关闭 Issue / PR 数量。"""

import datetime
from html import escape
import json
import os
import unicodedata
import urllib.request

from pixel_art import (
    AMBER, BG, BORDER, INK, LAVENDER, MINT, MUTED, pixel_box, pixel_text,
    sprite, svg_head, text,
)

USER = "Lianzy-Baimiao"
TOP = 5
CARD_WIDTH = 260
TZ = datetime.timezone(datetime.timedelta(hours=8))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER,
                 privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name url isArchived
        latestRelease { tagName publishedAt }
        issues(states: OPEN) { totalCount }
        pullRequests(states: OPEN) { totalCount }
      }
    }
  }
}
"""


def api(variables):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("请设置 GITHUB_TOKEN，用于读取 GitHub 项目数据。")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode("utf-8"),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": USER + "-profile",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.load(resp)
    if result.get("errors"):
        raise RuntimeError(json.dumps(result["errors"], ensure_ascii=False))
    return result["data"]["user"]["repositories"]


def clip(label, max_units):
    """按显示宽度截断，中文算两格。"""
    label = " ".join(str(label).split())
    width = sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in label)
    if width <= max_units:
        return label
    result, used = [], 0
    for char in label:
        units = 2 if unicodedata.east_asian_width(char) in "WF" else 1
        if used + units > max_units - 2:
            break
        result.append(char)
        used += units
    return "".join(result) + "…"


def write(rel_path, lines):
    path = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def own_repos():
    repos, cursor = [], None
    while True:
        page = api({"login": USER, "cursor": cursor})
        repos.extend(
            repo for repo in page["nodes"]
            if not repo["isArchived"] and repo["name"] != USER
        )
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    return sorted(repos, key=lambda repo: repo["name"].lower())


def counts(repo):
    return repo["issues"]["totalCount"], repo["pullRequests"]["totalCount"]


def project_table(repos, cards):
    if not repos:
        return []
    rows = ["<table>", "<tbody>"]
    for start in range(0, len(repos), 3):
        rows.append("<tr>")
        for repo in repos[start:start + 3]:
            rows.append(
                f'<td width="33%" align="left">{cards[repo["name"]]}</td>'
            )
        rows.extend('<td width="33%">&nbsp;</td>' for _ in range(3 - len(repos[start:start + 3])))
        rows.append("</tr>")
    rows.extend(["</tbody>", "</table>"])
    return rows


def summary_table(badges):
    rows = ["<table>", "<tbody>", "<tr>"]
    rows.extend(f'<td width="33%" align="left">{badge}</td>' for badge in badges)
    rows.extend(["</tr>", "</tbody>", "</table>"])
    return rows


def summary_button(label, count, color, icon):
    width = CARD_WIDTH
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="36" viewBox="0 0 {width} 36" shape-rendering="crispEdges">',
        f"<title>{label} {count:02}</title>",
        pixel_box(0, 0, width, 36, BG, color),
        sprite(icon, 54, 10, 2, {"#": color}),
        pixel_text(f"{label} {count:02}", 78, 11, 2, INK),
        "</svg>",
    ]


def project_card(repo, recent=False):
    name = repo["name"]
    issues, prs = counts(repo)
    release = repo["latestRelease"]
    accent = AMBER if issues or prs else MINT if recent else LAVENDER
    description = f"{name} · {issues} 个未关闭 Issue · {prs} 个未关闭 PR"
    out = svg_head(64, name, description, accent, width=CARD_WIDTH)
    out.append(text(clip(name.removeprefix("astrbot_plugin_"), 32), 12, 20, 13, INK, 600))
    if release:
        when = datetime.datetime.fromisoformat(release["publishedAt"].replace("Z", "+00:00")).astimezone(TZ)
        out += [
            text(clip(release["tagName"], 23), 12, 38, 11, MINT),
            text(f"{when:%Y-%m-%d}", CARD_WIDTH - 12, 38, 11, MUTED, anchor="end"),
        ]
    else:
        out.append(text("暂无正式发布", 12, 38, 11, MUTED))
    out += [
        text(f"ISS {issues}", 12, 54, 11, AMBER if issues else MUTED),
        text(f"PR {prs}", 82, 54, 11, LAVENDER if prs else MUTED),
        text("近期发布" if recent else "开放事项" if issues or prs else "项目", CARD_WIDTH - 12, 54, 10, accent, anchor="end"),
        "</svg>",
    ]
    write(f"assets/projects/{name}.svg", out)
    label = description
    if release:
        label += f" · {release['tagName']}"
    return (
        f'  <a href="{escape(repo["url"], quote=True)}">'
        f'<img src="./assets/projects/{name}.svg" width="{CARD_WIDTH}" height="64" '
        f'alt="{escape(label, quote=True)}" /></a>'
    )


def update_profile(repos):
    releases = sorted(
        (repo for repo in repos if repo["latestRelease"]),
        key=lambda repo: repo["latestRelease"]["publishedAt"], reverse=True,
    )[:TOP]
    recent_names = {repo["name"] for repo in releases}
    pending = sorted(
        (repo for repo in repos if any(counts(repo)) and repo["name"] not in recent_names),
        key=lambda repo: (-sum(counts(repo)), repo["name"].lower()),
    )
    featured = releases + pending
    featured_names = {repo["name"] for repo in featured}
    others = [repo for repo in repos if repo["name"] not in featured_names]
    issue_count = sum(counts(repo)[0] for repo in repos)
    pr_count = sum(counts(repo)[1] for repo in repos)
    cards = {repo["name"]: project_card(repo, repo["name"] in recent_names) for repo in repos}
    folder_icon = ["###.....", "########", "#......#", "#......#", "#......#", "########"]
    issue_icon = ["..###...", ".#...#..", "#..#..#.", "#..#..#.", ".#...#..", "..###..."]
    pull_icon = [".##..##.", ".##..##.", "..#..#..", "..####..", "..#.....", ".##....."]
    summary_buttons = [
        (
            f"https://github.com/{USER}?tab=repositories&amp;sort=updated",
            "REPOS",
            len(repos),
            MINT,
            folder_icon,
            "查看全部公开项目",
        ),
        (
            f"https://github.com/issues?q=is%3Aopen+is%3Aissue+user%3A{USER}+is%3Apublic+archived%3Afalse+fork%3Afalse+-repo%3A{USER}%2F{USER}",
            "ISSUE",
            issue_count,
            AMBER,
            issue_icon,
            "查看全部未关闭 Issue",
        ),
        (
            f"https://github.com/pulls?q=is%3Aopen+is%3Apr+user%3A{USER}+is%3Apublic+archived%3Afalse+fork%3Afalse+-repo%3A{USER}%2F{USER}",
            "PRS",
            pr_count,
            LAVENDER,
            pull_icon,
            "查看全部未关闭 Pull Request",
        ),
    ]
    badge_html = []
    for url, label, count, color, icon, alt in summary_buttons:
        asset = f"assets/buttons/{label.lower()}.svg"
        badge = summary_button(label, count, color, icon)
        write(asset, badge)
        width = CARD_WIDTH
        badge_html.append(
            f'  <a href="{escape(url.replace("&amp;", "&"), quote=True)}">'
            f'<img src="./{asset}" width="{width}" height="36" '
            f'alt="{escape(alt, quote=True)} · {count}" /></a>'
        )
    block = [
        *summary_table(badge_html),
    ]
    if featured:
        block += project_table(featured, cards)
    if others:
        block += [
            "<details>",
            f"<summary>其余项目 · {len(others)}</summary>",
            "",
            *project_table(others, cards),
            "",
            "</details>",
        ]
    block.append('<p align="left"><sub>公开项目的未关闭数量 · 每小时自动更新</sub></p>')
    readme_path = os.path.join(ROOT, "README.md")
    with open(readme_path, encoding="utf-8") as fh:
        before, content = fh.read().split("<!-- profile:start -->", 1)
    _, after = content.split("<!-- profile:end -->", 1)
    write("README.md", [before + "<!-- profile:start -->", *block, "<!-- profile:end -->" + after.rstrip()])
    print(f"主页：{len(repos)} 个项目，展示 {len(featured)} 个，折叠 {len(others)} 个；Issue {issue_count} / PR {pr_count}")


if __name__ == "__main__":
    update_profile(own_repos())
