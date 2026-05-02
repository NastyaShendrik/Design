#!/usr/bin/env python3
"""Upload static site to REG.RU (or compatible) FTP.

REG.RU: в личном кабинете услуги откройте «Пароли для доступа к хостингу…» —
поле «Сервер» / IP — это FTP_HOST (не логин uXXXX).

Пример:
  FTP_HOST='server123.hosting.reg.ru' FTP_USER='u3503678' FTP_PASS='…' \\
    FTP_REMOTE='www/shendrik.pro' python3 deploy_reg_ru_ftp.py

FTP_REMOTE — путь от корня FTP-аккаунта до корня сайта (как в панели ispmanager
в столбце «Корневая директория», часто www/ваш-домен). Пусто — загрузка в
текущий домашний каталог после входа.

Справка: https://help.reg.ru/support/hosting/dostupy-i-podklyucheniye-panel-upravleniya-ftp-ssh/kak-podklyuchitsya-k-serveru-po-ftp-i-nachat-rabotu
"""
from __future__ import annotations

import argparse
import os
import sys
import ftplib
from pathlib import Path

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


def cwd_remote_base(ftp: ftplib.FTP, remote_base: str) -> None:
    ftp.cwd("/")
    parts = [p for p in remote_base.strip("/").split("/") if p]
    for part in parts:
        try:
            ftp.cwd(part)
        except ftplib.error_perm:
            ftp.mkd(part)
            ftp.cwd(part)


def ensure_upload(ftp: ftplib.FTP, local_file: Path, rel: Path, remote_base: str) -> None:
    cwd_remote_base(ftp, remote_base)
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
    parser = argparse.ArgumentParser(description="Deploy static site over FTP.")
    parser.add_argument(
        "--probe",
        action="store_true",
        help="Only connect, print PWD and top-level listing, then exit.",
    )
    args = parser.parse_args()

    host = os.environ.get("FTP_HOST", "").strip()
    user = os.environ.get("FTP_USER", "u3503678").strip()
    password = os.environ.get("FTP_PASS", "")
    remote_base = os.environ.get("FTP_REMOTE", "").strip().strip("/")

    if not host:
        print(
            "Задайте FTP_HOST — имя сервера или IP из панели REG.RU (раздел паролей к хостингу).",
            file=sys.stderr,
        )
        return 1
    if not password and not args.probe:
        print("Задайте FTP_PASS.", file=sys.stderr)
        return 1

    ftp = ftplib.FTP(host, timeout=120)
    ftp.set_pasv(True)
    ftp.login(user, password or "")
    try:
        print("PWD:", ftp.pwd())
        if args.probe:
            print("NLST:", ftp.nlst()[:50])
            return 0

        files = collect_files()
        target = f"/{remote_base}" if remote_base else "(home)"
        print(f"Uploading {len(files)} files to {host} {target}/ ...")

        for i, rel in enumerate(files, 1):
            local = LOCAL_ROOT / rel
            ensure_upload(ftp, local, rel, remote_base)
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
