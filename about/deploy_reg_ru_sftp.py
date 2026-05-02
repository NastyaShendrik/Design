#!/usr/bin/env python3
"""Upload static site to REG.RU via SFTP (same password as панель / SSH).

На REG.RU пароль FTP часто отличается от пароля панели; SFTP обычно совпадает
с паролем аккаунта uXXXX в ispmanager.

Пример:
  SFTP_HOST='server262.hosting.reg.ru' SFTP_USER='u3503678' SFTP_PASS='…' \\
    SFTP_REMOTE='www/shendrik.pro' python3 deploy_reg_ru_sftp.py

Зависимость: pip install paramiko
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    import paramiko
except ImportError:
    print("Установите paramiko: python3 -m pip install paramiko", file=sys.stderr)
    raise SystemExit(1)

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


def mkdir_p(sftp: paramiko.SFTPClient, remote_dir: str) -> None:
    """Create remote_dir relative to SFTP login home (e.g. www/site/foo)."""
    remote_dir = remote_dir.strip("/")
    if not remote_dir:
        return
    cur = ""
    for part in remote_dir.split("/"):
        if not part:
            continue
        cur = f"{cur}/{part}" if cur else part
        try:
            sftp.stat(cur)
        except OSError:
            sftp.mkdir(cur)


def main() -> int:
    host = os.environ.get("SFTP_HOST", "").strip()
    user = os.environ.get("SFTP_USER", "u3503678").strip()
    password = os.environ.get("SFTP_PASS", "")
    remote_base = os.environ.get("SFTP_REMOTE", "www/shendrik.pro").strip().strip("/")

    if not host:
        print("Задайте SFTP_HOST (например server262.hosting.reg.ru).", file=sys.stderr)
        return 1
    if not password:
        print("Задайте SFTP_PASS.", file=sys.stderr)
        return 1

    files = collect_files()
    print(f"SFTP {host} → {remote_base}/ ({len(files)} files) ...")

    t = paramiko.Transport((host, 22))
    t.connect(username=user, password=password)
    sftp = paramiko.SFTPClient.from_transport(t)
    try:
        mkdir_p(sftp, remote_base)
        for i, rel in enumerate(files, 1):
            local = LOCAL_ROOT / rel
            remote_path = f"{remote_base}/{rel.as_posix()}"
            mkdir_p(sftp, str(Path(remote_path).parent))
            sftp.put(str(local), remote_path)
            if i % 50 == 0 or i == len(files):
                print(f"  {i}/{len(files)} {rel.as_posix()}")
    finally:
        sftp.close()
        t.close()

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
