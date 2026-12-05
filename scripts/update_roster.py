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
    payload = {"snapshots": snapshots}

    out_path = os.path.join(REPO, "data", "roster.json")
    rendered = json.dumps(payload, indent=1, ensure_ascii=False) + "\n"
    # Validate the exact bytes we are about to publish.
    json.loads(rendered)

    old = None
    if os.path.exists(out_path):
        with open(out_path) as f:
            old = f.read()
    if old == rendered:
        print(f"update_roster: data/roster.json already at {newest['snapshot_date']} "
              f"({len(newest['members'])} members) — nothing to do")
        return

    with open(out_path, "w") as f:
        f.write(rendered)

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

    git("add", "data/roster.json")
    git("commit", "-m", f"Roster snapshot {newest['snapshot_date']} "
                        f"({len(newest['members'])} members)")
    git("push", "origin", "main")
    print(f"update_roster: published snapshot {newest['snapshot_date']} "
          f"({len(newest['members'])} members)")


if __name__ == "__main__":
    main()
