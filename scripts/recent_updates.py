"""定时生成像素风主页：近期发布、Issue / PR 看板，以及共用装饰。"""

import datetime
import json
import os
import unicodedata
import urllib.error
import urllib.request

from pixel_art import (
    AMBER, BG, BORDER, INK, LAVENDER, MINT, MUTED, SURFACE,
    banner_svg, button_svg, pixel_box, pixel_text, rect, section_heading,
    svg_head, text, trail_svg,
)

USER = "Lianzy-Baimiao"
TOP = 5
TZ = datetime.timezone(datetime.timedelta(hours=8))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Accept": "application/vnd.github+json", "User-Agent": USER + "-profile"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def clip(label, max_units):
    """按显示宽度截断，中文算两格，避免描述挤出像素卡片。"""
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
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner") or []
    return [
        repo for repo in repos
        if not repo["fork"] and not repo["archived"]
        and not repo.get("private") and repo["name"] != USER
    ]


def decorations():
    write("assets/banner.svg", banner_svg())
    write("assets/trail.svg", trail_svg())
    folder = ["###.....", "########", "#......#", "#......#", "#......#", "########"]
    issue = ["..###...", ".#...#..", "#..#..#.", "#..#..#.", ".#...#..", "..###..."]
    pull = [".##..##.", ".##..##.", "..#..#..", "..####..", "..#.....", ".##....."]
    write("assets/button-projects.svg", button_svg("PROJECTS", 156, MINT, folder))
    write("assets/button-issues.svg", button_svg("ISSUES", 132, AMBER, issue))
    write("assets/button-prs.svg", button_svg("PULL REQUESTS", 220, LAVENDER, pull))


def recent_svg(repos):
    items = []
    for repo in repos:
        release = api(f"/repos/{USER}/{repo['name']}/releases/latest")
        if not release or not release.get("published_at"):
            continue
        when = datetime.datetime.fromisoformat(release["published_at"].replace("Z", "+00:00")).astimezone(TZ)
        items.append((when, repo["name"], release["tag_name"], repo.get("description") or ""))
    items.sort(reverse=True)
    items = items[:TOP]

    top, row_h = 98, 62
    height = top + max(len(items), 1) * row_h + 22
    out = svg_head(height, "近期发布 · Latest drops", "最近五个公开项目的正式 Release，按发布时间排序。")
    out += section_heading("01", "LATEST DROPS", "近期发布 / 把新想法放进背包。")
    out.append(pixel_text("LATEST 05", 698, 34, 1, MINT))
    for index, (when, name, tag, description) in enumerate(items):
        y = top + index * row_h
        out += [
            pixel_box(28, y, 784, 54),
            pixel_box(40, y + 12, 28, 28, BG, MINT if index == 0 else BORDER),
            pixel_text(f"{index + 1:02}", 43, y + 22, 2, MINT if index == 0 else MUTED),
            text(clip(name, 32), 84, y + 23, 16, INK, 600),
            pixel_box(434, y + 9, 136, 24, "#2c4036", "#526d58"),
            text(clip(tag, 15), 502, y + 26, 13, MINT, 600, "middle"),
            text(f"{when:%Y-%m-%d}", 792, y + 25, 13, MUTED, anchor="end"),
            text(clip(description or "新版本已发布", 92), 84, y + 44, 12, MUTED),
        ]
    if not items:
        out.append(text("背包还是空的，下一次发布见。", 44, top + 32, 14, MUTED))
    out.append("</svg>")
    write("assets/recent.svg", out)
    print(f"近期发布：{len(items)} 个项目")


def counter(x, y, label, count, color):
    active = bool(count)
    return (
        pixel_box(x, y, 82, 22, "#30283c" if active else BG, color if active else BORDER)
        + text(f"{label} {count}", x + 41, y + 15, 12, color if active else MUTED, 600, "middle")
    )


def issues_svg(repos):
    data = []
    for repo in repos:
        prs = len(api(f"/repos/{USER}/{repo['name']}/pulls?state=open&per_page=100") or [])
        issues = max(repo.get("open_issues_count", 0) - prs, 0)
        data.append((repo["name"], issues, prs))
    data.sort(key=lambda item: (-(item[1] + item[2]), item[0].lower()))

    issue_count, pr_count = sum(item[1] for item in data), sum(item[2] for item in data)
    cols, col_w, gap, row_h, top = 3, 256, 8, 66, 130
    rows = max((len(data) + cols - 1) // cols, 1)
    height = top + rows * row_h + 14
    out = svg_head(height, "待处理 · Quest log", "各公开项目未关闭的 Issue 与 Pull Request 数量。", AMBER)
    out += section_heading("02", "QUEST LOG", "待处理 / 每一个小问题，都是下一关。", AMBER)
    out += [
        pixel_text(f"{issue_count:02} ISSUES", 32, 102, 1, AMBER),
        pixel_text(f"{pr_count:02} PULL REQUESTS", 146, 102, 1, LAVENDER),
        pixel_text(f"{len(data):02} PROJECTS", 734, 102, 1, MUTED),
    ]
    for index, (name, issues, prs) in enumerate(data):
        x = 28 + (index % cols) * (col_w + gap)
        y = top + (index // cols) * row_h
        active = bool(issues + prs)
        display_name = name.removeprefix("astrbot_plugin_")
        out += [
            pixel_box(x, y, col_w, 58, SURFACE, AMBER if active else BORDER),
            rect(x + 12, y + 13, 6, 6, AMBER if active else "#607969"),
            text(clip(display_name, 27), x + 26, y + 21, 13, INK, 600),
            counter(x + 12, y + 29, "ISS", issues, AMBER),
            counter(x + 100, y + 29, "PR", prs, LAVENDER),
            pixel_text("OPEN" if active else "OK", x + 211, y + 37, 1, AMBER if active else "#7a9c84"),
        ]
    if not data:
        out.append(text("暂时没有公开项目，准备开启新冒险。", 44, top + 32, 14, MUTED))
    out.append("</svg>")
    write("assets/issues.svg", out)
    print(f"任务看板：{len(data)} 个项目，{issue_count} 个 Issue，{pr_count} 个 PR")


if __name__ == "__main__":
    decorations()
    repos = own_repos()
    issues_svg(repos)
    recent_svg(repos)
