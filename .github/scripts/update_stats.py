"""Refresh the contribution counts in README.md from the GitHub API.

Each count sits between markers, as in <!--fmg_merged-->58<!--/-->. Nothing is
written when a marker is missing or a count goes down: these totals only grow,
so a lower number means an incomplete answer from the search API.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"
MARKER = re.compile(r"<!--([a-z_]+)-->(\d+)<!--/-->")

FMG = "repo:rstierli/fortimanager-mcp"
FAZ = "repo:rstierli/fortianalyzer-mcp"
SEARCHES = {
    "fmg_merged": f"{FMG} is:pr is:merged author:inxbit",
    "fmg_total": f"{FMG} is:pr is:merged",
    "fmg_issues": f"{FMG} is:issue author:inxbit",
    "faz_merged": f"{FAZ} is:pr is:merged author:inxbit",
    "faz_total": f"{FAZ} is:pr is:merged",
    "faz_issues": f"{FAZ} is:issue author:inxbit",
}
RELEASES = {"prismtty_releases": "prismtty", "pinghue_releases": "pinghue"}


def fetch_counts() -> dict[str, int]:
    fields = [
        f'{key}: search(type: ISSUE, query: "{query}") {{ issueCount }}'
        for key, query in SEARCHES.items()
    ] + [
        f'{key}: repository(owner: "inxbit", name: "{name}") {{ releases {{ totalCount }} }}'
        for key, name in RELEASES.items()
    ]
    result = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={{ {' '.join(fields)} }}"],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    data = json.loads(result.stdout)["data"]
    counts = {key: data[key]["issueCount"] for key in SEARCHES}
    counts |= {key: data[key]["releases"]["totalCount"] for key in RELEASES}
    counts["all_merged"] = counts["fmg_merged"] + counts["faz_merged"]
    counts["all_issues"] = counts.pop("fmg_issues") + counts.pop("faz_issues")
    return counts


def main() -> None:
    text = README.read_text(encoding="utf-8")
    published = {key: int(value) for key, value in MARKER.findall(text)}
    counts = fetch_counts()

    if published.keys() != counts.keys():
        sys.exit(f"README markers do not match: {sorted(published.keys() ^ counts.keys())}")
    lower = [key for key in counts if counts[key] < published[key]]
    if lower:
        sys.exit(f"Counts went down, README left as is: {lower}")

    README.write_text(
        MARKER.sub(lambda m: f"<!--{m[1]}-->{counts[m[1]]}<!--/-->", text),
        encoding="utf-8",
    )
    for key, count in counts.items():
        print(f"{key}: {published[key]} -> {count}")


if __name__ == "__main__":
    main()
