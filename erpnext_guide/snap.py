"""Save and restore named snapshots of the guide site.

Snapshot names are T<topic>_C<checkpoint>_<name>, e.g.

    T00_C01_fresh                 freshly set-up site
    T03_C01_supplier              topic 03 (Purchase), after section 1
    T03_C08_partial_and_rejected  last checkpoint of topic 03 = start of the next topic
    T04a_C01_stock                sub-topic 04a (topic given as the string "04a")

A chapter script saves one checkpoint per section, so any section can be
re-run from the checkpoint before it.

Usage (from the project root):
    uv run erpnext_guide/snap.py list
    uv run erpnext_guide/snap.py save T00_C02_company_details
    uv run erpnext_guide/snap.py restore T00_C01_fresh

Restore loads the SQL dump with the site's own DB user (no MariaDB root
needed), replaces public/private files, and clears the cache.
"""

from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

BENCH = Path("/home/nnnpooh/erp")
SITE = "sfa_temp"
ROOT = Path(__file__).resolve().parent.parent
BACKUPS = ROOT / "erpnext_backup"

SITE_DIR = BENCH / "sites" / SITE


def _bench(*args: str) -> None:
    subprocess.run(["bench", "--site", SITE, *args], cwd=BENCH, check=True)


def _db_env() -> tuple[list[str], dict]:
    conf = json.loads((SITE_DIR / "site_config.json").read_text())
    env = {**os.environ, "MYSQL_PWD": conf["db_password"]}
    base = ["mariadb", "-h", "127.0.0.1", "-u", conf["db_user"], conf["db_name"]]
    return base, env


def _one(folder: Path, pattern: str) -> Path | None:
    hits = sorted(glob.glob(str(folder / pattern)))
    return Path(hits[-1]) if hits else None


def tag(topic: int | str) -> str:
    """3 → 'T03'; a sub-topic is given as a string: '04a' → 'T04a'."""
    return f"T{topic:02d}" if isinstance(topic, int) else f"T{topic}"


def name(topic: int | str, cp: int, slug: str) -> str:
    return f"{tag(topic)}_C{cp:02d}_{slug}"


def checkpoints(topic: int | str) -> list[str]:
    """All checkpoints of a topic, in order."""
    return sorted(d.name for d in BACKUPS.glob(f"{tag(topic)}_C*") if d.is_dir())


def checkpoint(topic: int | str, cp: int) -> str:
    hits = [n for n in checkpoints(topic) if n.startswith(f"{tag(topic)}_C{cp:02d}_")]
    if not hits:
        sys.exit(f"no checkpoint C{cp:02d} for {tag(topic)}; have: {checkpoints(topic)}")
    return hits[0]


def clear(topic: int | str) -> None:
    """Delete every checkpoint of a topic (before a full re-run)."""
    for n in checkpoints(topic):
        shutil.rmtree(BACKUPS / n)


def save(name: str, overwrite: bool = False) -> None:
    dest = BACKUPS / name
    if dest.exists():
        if not overwrite:
            sys.exit(f"{dest} already exists; pick another name or delete it first")
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    _bench("backup", "--with-files", "--backup-path", str(dest))
    print(f"saved snapshot -> {dest}")


def restore(name: str) -> None:
    src = BACKUPS / name
    sql = _one(src, "*-database.sql.gz")
    if not sql:
        sys.exit(f"no *-database.sql.gz in {src}")

    base, env = _db_env()

    # Drop every table first so tables created after the snapshot don't linger.
    tables = subprocess.run(
        [*base, "-N", "-e", "SHOW TABLES"], env=env, check=True, capture_output=True, text=True
    ).stdout.split()
    if tables:
        drop = "SET FOREIGN_KEY_CHECKS=0;" + "".join(f"DROP TABLE IF EXISTS `{t}`;" for t in tables)
        subprocess.run([*base, "-e", drop], env=env, check=True)

    print(f"loading {sql.name} ...")
    zcat = subprocess.Popen(["zcat", str(sql)], stdout=subprocess.PIPE)
    subprocess.run(base, stdin=zcat.stdout, env=env, check=True)
    zcat.wait()

    # Files: wipe and re-extract (archives are relative to the sites/ folder).
    for sub in ("public/files", "private/files"):
        d = SITE_DIR / sub
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    for pattern in ("*-files.tgz", "*-files.tar", "*-private-files.tgz", "*-private-files.tar"):
        for tgz in glob.glob(str(src / pattern)):
            with tarfile.open(tgz) as tf:
                tf.extractall(BENCH / "sites", filter="data")

    _bench("clear-cache")
    print(f"restored {SITE} <- {src}")


def list_snaps() -> None:
    for d in sorted(BACKUPS.iterdir()):
        if d.is_dir():
            print(d.name)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["save", name]:
            save(name)
        case ["restore", name]:
            restore(name)
        case ["list"]:
            list_snaps()
        case _:
            sys.exit(__doc__)
