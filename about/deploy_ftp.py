#!/usr/bin/env python3
"""Upload static site to NIC.RU FTP. Usage: FTP_PASS='...' python3 deploy_ftp.py"""
from __future__ import annotations

import os
import sys
import ftplib
from pathlib import Path

HOST = "ftp.she7661561.nichost.ru"
USER = "she7661561_ftp"
REMOTE_ROOT = "shendrik.pro"

LOCAL_ROOT = Path(__file__).resolve().parent

SKIP_DIR_NAMES = {".cursor", ".git", "__pycache__"}
SKIP_FILES = {
    ".DS_Store",
    "deploy_ftp.py",
    "deploy_reg_ru_ftp.py",
    "deploy_reg_ru_sftp.py",
    "shell-out.txt",
    "shell-out2.txt",
    "tools-check.txt",
    ".deploy-test.txt",
    "deploy-log.txt",
    "file-list.txt",
    "file-count.txt",
}


def skip_path(rel: Path) -> bool:
    if any(p in SKIP_DIR_NAMES for p in rel.parts):
        return True
    if rel.name in SKIP_FILES:
        return True
    if rel.suffix == ".pyc":
        return True
    return False


def collect_files() -> list[Path]:
    out: list[Path] = []
    for path in sorted(LOCAL_ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(LOCAL_ROOT)
        if skip_path(rel):
            continue
        out.append(rel)
    return out


def ensure_upload(ftp: ftplib.FTP, local_file: Path, rel: Path) -> None:
    try:
        ftp.cwd("/")
    except ftplib.error_perm:
        pass
    ftp.cwd(REMOTE_ROOT)
    for part in rel.parent.parts:
        if part in (".", ""):
            continue
        try:
            ftp.mkd(part)
        except ftplib.error_perm:
            pass
        ftp.cwd(part)
    with open(local_file, "rb") as f:
        ftp.storbinary(f"STOR {rel.name}", f)


def main() -> int:
    password = os.environ.get("FTP_PASS", "")
    if not password:
        print("Set FTP_PASS environment variable.", file=sys.stderr)
        return 1

    files = collect_files()
    print(f"Uploading {len(files)} files to {HOST}/{REMOTE_ROOT}/ ...")

    ftp = ftplib.FTP(HOST, timeout=120)
    ftp.login(USER, password)
    try:
        for i, rel in enumerate(files, 1):
            local = LOCAL_ROOT / rel
            ensure_upload(ftp, local, rel)
            if i % 50 == 0 or i == len(files):
                print(f"  {i}/{len(files)} {rel.as_posix()}")
    finally:
        try:
            ftp.quit()
        except Exception:
            ftp.close()

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
