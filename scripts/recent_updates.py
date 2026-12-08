"""Generate the TUI profile from public repositories and their latest releases."""

import datetime
from html import escape
import json
import os
from pathlib import Path
import urllib.request

from tui_art import footer, header, project_row, section

USER = "Lianzy-Baimiao"
TOP = 5
TZ = datetime.timezone(datetime.timedelta(hours=8))
ROOT = Path(__file__).resolve().parent.parent
QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER,
                 privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name url description isArchived
        stargazerCount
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


def write(rel_path, lines):
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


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


def picture(asset, alt, url=None):
    """The surrounding HTML link works on GitHub; links inside SVG images do not."""
    image = (
        '<picture>'
        f'<source media="(max-width: 767px)" srcset="./assets/tui/{asset}-compact.svg" />'
        f'<img src="./assets/tui/{asset}.svg" width="840" alt="{escape(alt, quote=True)}" />'
        '</picture>'
    )
    return f'<a href="{escape(url, quote=True)}">{image}</a>' if url else image


def variants(asset, renderer, *args, **kwargs):
    for compact in (False, True):
        suffix = "-compact" if compact else ""
        write(f"assets/tui/{asset}{suffix}.svg", renderer(*args, compact=compact, **kwargs))


def project(repo, number, selected=False):
    release = repo["latestRelease"]
    published = ""
    if release:
        when = datetime.datetime.fromisoformat(release["publishedAt"].replace("Z", "+00:00")).astimezone(TZ)
        published = f"{when:%Y-%m-%d}"
    asset = "projects/" + repo["name"]
    variants(asset, project_row, repo, number, published, selected=selected)
    issues, prs = counts(repo)
    alt = f"{repo['name']} · ★{repo['stargazerCount']} · {issues} 个未关闭 Issue · {prs} 个未关闭 PR"
    if release:
        alt += f" · {release['tagName']} · {published}"
    return picture(asset, alt, repo["url"])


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
    featured_names = recent_names | {repo["name"] for repo in pending}
    others = [repo for repo in repos if repo["name"] not in featured_names]
    issue_count = sum(counts(repo)[0] for repo in repos)
    pr_count = sum(counts(repo)[1] for repo in repos)

    variants("header", header, USER, len(repos), issue_count, pr_count)
    variants("footer", footer)
    block = ["<p>", picture("header", f"{USER} · {len(repos)} 个公开项目 · {issue_count} 个 Issue · {pr_count} 个 PR")]
    block.extend(project(repo, index, selected=index == 1) for index, repo in enumerate(releases, 1))
    if pending:
        variants("pending", section, "open items", len(pending))
        block.append(picture("pending", "其他有未关闭 Issue / PR 的项目"))
        block.extend(project(repo, index) for index, repo in enumerate(pending, len(releases) + 1))
    if not releases and not pending:
        variants("empty", section, "no releases yet", 0)
        block.append(picture("empty", "暂无正式发布"))
    block += [picture("footer", "点击项目行打开仓库 · 每小时自动更新"), "</p>", ""]

    search = f"user%3A{USER}+is%3Apublic+archived%3Afalse+fork%3Afalse+-repo%3A{USER}%2F{USER}"
    block += [
        f'[<code>repos / {len(repos):02}</code>](https://github.com/{USER}?tab=repositories&sort=updated) · '
        f'[<code>issues / {issue_count:02}</code>](https://github.com/issues?q=is%3Aopen+is%3Aissue+{search}) · '
        f'[<code>pull requests / {pr_count:02}</code>](https://github.com/pulls?q=is%3Aopen+is%3Apr+{search})',
        "",
    ]
    if others:
        variants("archive", section, "projects / more", len(others))
        block += [
            "<details>",
            f"<summary><code>ls projects/ --all</code> · 其余 {len(others)} 个项目</summary>",
            "",
            "<p>",
            picture("archive", f"其余 {len(others)} 个项目"),
            *(project(repo, index) for index, repo in enumerate(others, len(featured_names) + 1)),
            "</p>",
            "",
            "</details>",
        ]

    readme = ROOT / "README.md"
    before, content = readme.read_text(encoding="utf-8").split("<!-- profile:start -->", 1)
    _, after = content.split("<!-- profile:end -->", 1)
    write("README.md", [before + "<!-- profile:start -->", *block, "<!-- profile:end -->" + after.rstrip()])
    print(f"TUI 主页：{len(repos)} 个项目，展示 {len(featured_names)} 个，折叠 {len(others)} 个；Issue {issue_count} / PR {pr_count}")


if __name__ == "__main__":
    update_profile(own_repos())
