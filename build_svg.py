import html
import json
import os
import urllib.request
from datetime import datetime, timezone

USER = "haifachkondali"
WIDTH = 62

INFO = [
    ("title", "haifa@chkoundali"),
    ("OS", "INSA Lyon, Telecom Eng. (Y4)"),
    ("Exchange", "Beihang University, Beijing"),
    ("Focus", "Networks, Security, Software"),
    ("Seeking", "3-5 month internship, Apr 2027"),
    ("Location", "Lyon / Paris, France"),
    ("", ""),
    ("Languages.Programming", "Python, C, C++, Go, TypeScript"),
    ("Languages.Web", "React, Next.js, Node.js, NestJS"),
    ("Languages.Real", "Arabic, French, English, Spanish"),
    ("Tools", "Linux, eBPF, GNS3, Docker, Git"),
    ("", ""),
    ("Projects.Kernel", "eBPF/LSM TOCTOU mitigation"),
    ("Projects.Network", "GNS3 automation, BGP/MPLS/VRF"),
    ("Projects.Embedded", "Teensy 4.0 audio beamforming"),
    ("Projects.Concurrency", "Go goroutines, TCP server"),
    ("Experience", "GenAI training @ Altavo (2024)"),
    ("section", "Contact"),
    ("LinkedIn", "haifa-chkoundali-333730311"),
    ("GitHub", USER),
    ("section", "GitHub Stats"),
    ("stats", ""),
]

THEMES = {
    "dark": dict(bg="#161b22", text="#c9d1d9", key="#ffa657", value="#a5d6ff", dots="#616e7f", ascii="#c9d1d9"),
}


def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def rest(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={"Accept": "application/vnd.github+json"})
    return json.load(urllib.request.urlopen(req))


def get_stats():
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        q = """query($login:String!){user(login:$login){createdAt followers{totalCount}
        repositories(ownerAffiliations:[OWNER,COLLABORATOR,ORGANIZATION_MEMBER],first:100){totalCount}
        owned:repositories(ownerAffiliations:OWNER,first:100){nodes{stargazerCount}}
        repositoriesContributedTo(includeUserRepositories:true,
          contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}}}"""
        u = gql(q, {"login": USER}, token)["user"]
        stars = sum(n["stargazerCount"] for n in u["owned"]["nodes"])
        commits = 0
        start = int(u["createdAt"][:4])
        now = datetime.now(timezone.utc)
        for year in range(start, now.year + 1):
            q2 = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
            contributionsCollection(from:$from,to:$to){totalCommitContributions}}}"""
            to = now.isoformat() if year == now.year else f"{year}-12-31T23:59:59Z"
            c = gql(q2, {"login": USER, "from": f"{year}-01-01T00:00:00Z", "to": to}, token)
            commits += c["user"]["contributionsCollection"]["totalCommitContributions"]
        return dict(repos=u["repositories"]["totalCount"], contributed=u["repositoriesContributedTo"]["totalCount"],
                    stars=stars, followers=u["followers"]["totalCount"], commits=commits)
    u = rest(f"/users/{USER}")
    repos = rest(f"/users/{USER}/repos?per_page=100")
    return dict(repos=u["public_repos"], contributed=0, stars=sum(r["stargazers_count"] for r in repos),
                followers=u["followers"], commits=0)


def line(key, value, width=WIDTH):
    dots = width - len(key) - len(value) - 4
    return [("key", key + ":"), ("dots", " " + "." * max(dots, 1) + " "), ("value", value)]


def build_lines(stats):
    out = []
    for key, value in INFO:
        if key == "title":
            out.append([("value", value), ("text", " " + "-" * (WIDTH - len(value) - 1))])
        elif key == "section":
            out.append([("text", "")])
            out.append([("text", "- " + value + " " + "-" * (WIDTH - len(value) - 3))])
        elif key == "stats":
            half = WIDTH // 2 - 1
            out.append(line("Repos", f"{stats['repos']} {{Contributed: {stats['contributed']}}}", half)
                       + [("text", " | ")] + line("Stars", str(stats["stars"]), WIDTH - half - 3))
            out.append(line("Commits", str(stats["commits"]), half)
                       + [("text", " | ")] + line("Followers", str(stats["followers"]), WIDTH - half - 3))
        elif key == "":
            out.append([("text", "")])
        else:
            out.append(line(key, value))
    return out


def render(theme, ascii_lines, info_lines):
    c = THEMES[theme]
    fs, lh, cw = 14, 18, 8.43
    ascii_w = max(len(l) for l in ascii_lines) * cw
    x_info = 30 + ascii_w + 25
    width = int(x_info + WIDTH * cw + 30)
    height = int(30 + max(len(ascii_lines), len(info_lines)) * lh + 10)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,\'DejaVu Sans Mono\',monospace" '
         f'width="{width}px" height="{height}px" font-size="{fs}px">',
         f'<style>.key{{fill:{c["key"]}}}.value{{fill:{c["value"]}}}.dots{{fill:{c["dots"]}}}.text{{fill:{c["text"]}}}</style>',
         f'<rect width="{width}px" height="{height}px" fill="{c["bg"]}" rx="15"/>',
         f'<text x="30" y="30" fill="{c["ascii"]}" xml:space="preserve">']
    for i, l in enumerate(ascii_lines):
        s.append(f'<tspan x="30" y="{30 + i * lh}">{html.escape(l)}</tspan>')
    s.append("</text>")
    top = 30 + max(0, (len(ascii_lines) - len(info_lines)) // 2) * lh
    s.append(f'<text x="{x_info:.0f}" y="{top}" fill="{c["text"]}" xml:space="preserve">')
    for i, parts in enumerate(info_lines):
        s.append(f'<tspan x="{x_info:.0f}" y="{top + i * lh}">')
        for cls, txt in parts:
            s.append(f'<tspan class="{cls}">{html.escape(txt)}</tspan>')
        s.append("</tspan>")
    s.append("</text></svg>")
    return "\n".join(s)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    ascii_lines = open(os.path.join(here, "ascii.txt"), encoding="utf-8").read().rstrip("\n").splitlines()
    override = os.environ.get("STATS_JSON")
    info_lines = build_lines(json.loads(override) if override else get_stats())
    for theme in THEMES:
        with open(os.path.join(here, f"{theme}_mode.svg"), "w", encoding="utf-8") as f:
            f.write(render(theme, ascii_lines, info_lines))
