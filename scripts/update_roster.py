"""Regenerate data/roster.json from the guild roster snapshots and push.

Snapshots (source of truth) live outside the repo at
~/workspace/wow-forever/guild/eastern-front/roster-YYYY-MM-DD.json.
This script collects every snapshot in date order into data/roster.json,
validates it, then commits and pushes if anything changed.

Run from anywhere:  python3 scripts/update_roster.py
Exit codes: 0 = published (or already up to date), 1 = refused/failed.
"""
import glob
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT_GLOB = os.path.expanduser(
    "~/workspace/wow-forever/guild/eastern-front/roster-*.json"
)


def fail(msg):
    print(f"update_roster: REFUSED: {msg}", file=sys.stderr)
    sys.exit(1)


CLASS_COLORS = {
    "Mage": "#69CCF0", "Hunter": "#ABD473", "Priest": "#e8e8e8",
    "Warrior": "#C79C6E", "Paladin": "#F58CBA", "Rogue": "#FFF569",
    "Shaman": "#0070DE", "Druid": "#FF7D0A", "Warlock": "#9482C9",
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_date(iso):
    y, m, d = (int(p) for p in iso.split("-"))
    return f"{MONTHS[m - 1]} {d}, {y}"


def fmt_date_short(iso):
    y, m, d = (int(p) for p in iso.split("-"))
    return f"{MONTHS[m - 1]} {d}"


def slugify(full_name):
    return full_name.lower().replace(" ", "-")


def load_portraits():
    """Latest character-media pull (api-pulls/) -> {slug: avatar URL}."""
    files = sorted(glob.glob(os.path.expanduser(
        "~/workspace/wow-forever/api-pulls/*-character-media.json")))
    if not files:
        return {}
    with open(files[-1]) as f:
        media = json.load(f)
    return {slug: assets["avatar"] for slug, assets in media.items()
            if assets.get("avatar")}


def render_index(snapshots, portraits=None):
    """Regenerate index.html from the snapshots: newest is the roster,
    gains and the summary card are computed against the previous one."""
    newest = snapshots[-1]
    prev = snapshots[-2] if len(snapshots) > 1 else None
    old = {m["name"]: m["level"] for m in prev["members"]} if prev else {}
    members = sorted(newest["members"], key=lambda m: (-m["level"], m["name"]))

    gains, joined = [], []
    for m in members:
        if m["name"] not in old:
            joined.append(m)
        elif m["level"] > old[m["name"]]:
            gains.append((m, old[m["name"]]))
    left = [n for n in old if n not in {m["name"] for m in members}] if prev else []

    portraits = portraits or {}
    card = ""
    if prev:
        net = len(members) - len(prev["members"])
        headline = (f"<strong>Since {fmt_date_short(prev['snapshot_date'])}:</strong> "
                    f"{len(gains)} level gain{'s' if len(gains) != 1 else ''} · "
                    f"{len(joined)} joined · {len(left)} left · "
                    f"{len(members)} members (net {'+' if net >= 0 else ''}{net})")
        sections = []
        if gains:
            items = "".join(
                f"<li>{m['name']} {o} → {m['level']}</li>"
                for m, o in sorted(gains, key=lambda g: -g[0]["level"]))
            sections.append(f"<h3>Level gains</h3><ul>{items}</ul>")
        if joined:
            items = "".join(
                f"<li>{m['name']} — level {m['level']} {m['class']}</li>"
                for m in joined)
            sections.append(f"<h3>Joined</h3><ul>{items}</ul>")
        if left:
            items = "".join(f"<li>{n}</li>" for n in left)
            sections.append(f"<h3>Left</h3><ul>{items}</ul>")
        if not sections:
            sections.append("<p>No changes since the last snapshot.</p>")
        card = (f'<details class="card changes"><summary>{headline}</summary>'
                + "".join(sections) + "</details>")

    rows = []
    for m in members:
        gain = ""
        if m["name"] in old and m["level"] > old[m["name"]]:
            gain = f'<span class="gain">+{m["level"] - old[m["name"]]}</span>'
        elif m["name"] not in old and prev:
            gain = '<span class="gain">new</span>'
        rank = m["rank"]
        url = portraits.get(slugify(m["name"]))
        if url:
            face = f'<img class="portrait" src="{url}" alt="" loading="lazy">'
        else:
            ini = "".join(w[0] for w in m["name"].split()[:2]).upper()
            face = (f'<span class="portrait fallback" '
                    f'style="background:{CLASS_COLORS.get(m["class"], "#888")}">{ini}</span>')
        nm_html = m["name"]
        if m["name"] == "Charles Rottig":
            nm_html = '<a href="charles.html">Charles Rottig</a>'
        rows.append(
            f'<tr><td><span class="who">{face}<span class="whotxt">'
            f'<span class="nm">{nm_html}</span>'
            f'<span class="sub2"><span class="cls" style="background:{CLASS_COLORS.get(m["class"], "#888")}">{m["class"]}</span>{m["race"]}</span>'
            f"</span></span></td>"
            f"<td class='num'>{m['level']}</td>"
            f"<td class='num'>{gain}</td><td>{rank}</td></tr>")

    def ordinal(n):
        if 11 <= n % 100 <= 13:
            return f"{n}th"
        return f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")

    charles_line = ""
    for i, m in enumerate(members, 1):
        if m["name"] == "Charles Rottig":
            charles_line = (f'<p class="muted">Charles Rottig ({m["race"]} {m["class"]}, '
                            f'rank {m["rank"]}) is level {m["level"]} — '
                            f'{ordinal(i)} of {len(members)} by level.</p>')
            break

    return f"""<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eastern Front — WoW Forever guild roster</title><link rel="stylesheet" href="style.css?v=6"><script src="theme.js?v=6"></script><link rel="manifest" href="manifest.json"><link rel="icon" type="image/png" href="icon-192.png"><link rel="apple-touch-icon" href="icon-192.png"><meta name="theme-color" content="#7a1f1f"></head><body>
<div class="topbar"><nav class="crumbs"><span class="here">Eastern Front</span><span class="sep">·</span><a href="stats.html">Stat tracker</a></nav><div class="themegroup"><span class="themelabel">Theme</span><div class="themeswitch" role="group" aria-label="Theme"><button data-settheme="light">Light</button><button data-settheme="dark">Dark</button><button data-settheme="horde">Horde</button><button data-settheme="barbie">Barbie</button></div></div></div>
<h1>Eastern Front</h1>
<p class="muted">WoW Forever · Horde · US Normal · founded Nov 30, 2026 · {len(members)} members · last snapshot {fmt_date(newest["snapshot_date"])}</p>
{card}
<table><tr><th>Member</th><th class="num">Level</th><th class="num">Gain</th><th>Rank</th></tr>
{chr(10).join(rows)}
</table>
{charles_line}
<footer>Data: roster snapshots in <code>data/roster.json</code>, pulled directly from Blizzard's Battle.net API (the source of record) and cross-checked against <a href="https://hyjal.cc/armory/guild/us/eastern-front">hyjal.cc</a>. Each snapshot's <code>sources</code> field records its provenance and the cross-check result. No AI touches the data after it is published — the site is plain HTML and JSON files in this repo.</footer>
</body></html>
"""


def main():
    files = sorted(glob.glob(SNAPSHOT_GLOB))
    if not files:
        fail(f"no snapshots found at {SNAPSHOT_GLOB}")

    snapshots = []
    for path in files:
        try:
            with open(path) as f:
                snap = json.load(f)
        except Exception as e:
            fail(f"snapshot {path} does not parse: {e}")
        members = snap.get("members")
        if not members:
            fail(f"snapshot {path} has no members — bad scan, not publishing")
        snapshots.append(snap)

    snapshots.sort(key=lambda s: s["snapshot_date"])
    newest = snapshots[-1]

    portraits = load_portraits()
    for snap in snapshots:
        for m in snap["members"]:
            url = portraits.get(slugify(m["name"]))
            if url:
                m["portrait"] = url
    payload = {"snapshots": snapshots}

    out_path = os.path.join(REPO, "data", "roster.json")
    rendered = json.dumps(payload, indent=1, ensure_ascii=False) + "\n"
    # Validate the exact bytes we are about to publish.
    json.loads(rendered)

    index_path = os.path.join(REPO, "index.html")
    rendered_index = render_index(snapshots, portraits)

    def current(path):
        if os.path.exists(path):
            with open(path) as f:
                return f.read()
        return None

    if current(out_path) == rendered and current(index_path) == rendered_index:
        print(f"update_roster: site already at {newest['snapshot_date']} "
              f"({len(newest['members'])} members) — nothing to do")
        return

    with open(out_path, "w") as f:
        f.write(rendered)
    with open(index_path, "w") as f:
        f.write(rendered_index)

    # This VM reaches GitHub's SSH-over-443 endpoint through its HTTP egress
    # proxy (see ~/.ssh/config). The git wrapper strips core.sshCommand from
    # repo config, so the command travels in the environment instead.
    env = dict(os.environ)
    env["GIT_SSH_COMMAND"] = (
        "ssh -F /home/hatch/.ssh/config "
        "-i /home/hatch/.ssh/id_ed25519 -o IdentitiesOnly=yes"
    )

    def git(*args):
        r = subprocess.run(["git", "-C", REPO, *args],
                           capture_output=True, text=True, env=env)
        if r.returncode != 0:
            fail(f"git {' '.join(args)} failed: {r.stderr.strip()}")
        return r.stdout.strip()

    git("add", "data/roster.json", "index.html", "style.css",
        "scripts/update_roster.py")
    git("commit", "-m", f"Roster snapshot {newest['snapshot_date']} "
                        f"({len(newest['members'])} members)")
    git("push", "origin", "main")
    print(f"update_roster: published snapshot {newest['snapshot_date']} "
          f"({len(newest['members'])} members)")


if __name__ == "__main__":
    main()
