#!/usr/bin/env python3
"""Fast, read-only replacement for `du` and `find` on Windows.

  fastscan.py size PATH... [--top N]             size of each path and its largest children
  fastscan.py find PATH... [--name GLOB]... [--newer YYYY-MM-DD[THH:MM]] [--exclude NAME]... [--top N]

Git Bash's du and find stat every file separately. os.scandir gets size and
mtime along with the directory listing, which is far cheaper on large folders.
Sizes are file lengths, not disk blocks. Links and junctions are never followed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from fnmatch import fnmatch
import os
import stat
import sys

REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
# Cloud files (Drive, OneDrive) are reparse points too, but are not links.
LINK_TAGS = {getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
             getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)}


def is_link(entry):
    if entry.is_symlink():
        return True
    info = entry.stat(follow_symlinks=False)
    return bool(getattr(info, "st_file_attributes", 0) & REPARSE) and getattr(info, "st_reparse_tag", 0) in LINK_TAGS


def walk(root, exclude, errors):
    """Yield (path, stat) for every file under root."""
    stack = [root]
    while stack:
        folder = stack.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        if entry.name in exclude or is_link(entry):
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        else:
                            yield entry.path, entry.stat(follow_symlinks=False)
                    except OSError as error:
                        errors.append(f"{entry.path}: {error.strerror}")
        except OSError as error:
            errors.append(f"{folder}: {error.strerror}")


def split(root, exclude, errors):
    """Top-level folders and files of root, so folders can be scanned in parallel."""
    folders, files = [], []
    try:
        with os.scandir(root) as entries:
            for entry in entries:
                try:
                    if entry.name in exclude or is_link(entry):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        folders.append(entry.path)
                    else:
                        files.append((entry.path, entry.stat(follow_symlinks=False)))
                except OSError as error:
                    errors.append(f"{entry.path}: {error.strerror}")
    except OSError as error:
        errors.append(f"{root}: {error.strerror}")
    return folders, files


def human(size):
    for unit in ("B", "K", "M", "G"):
        if size < 1024:
            return f"{size:.0f}{unit}" if unit == "B" else f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}T"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("size", "find"))
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--name", action="append", help="file name pattern, any may match")
    parser.add_argument("--newer", type=datetime.fromisoformat, help="modified after this local time")
    parser.add_argument("--exclude", action="append", default=[], help="file or folder name to skip")
    parser.add_argument("--top", type=int, default=30, help="most rows to print per path (default 30)")
    args = parser.parse_args()
    exclude, errors, missing = set(args.exclude), [], False
    since = args.newer.timestamp() if args.newer else None

    def wanted(item):
        path, info = item
        name = os.path.basename(path).lower()
        return ((not args.name or any(fnmatch(name, pattern.lower()) for pattern in args.name))
                and (since is None or info.st_mtime > since))

    def total(folder):
        count = size = 0
        for _, info in walk(folder, exclude, errors):
            count += 1
            size += info.st_size
        return size, count, folder

    with ThreadPoolExecutor(8) as pool:
        for root in args.paths:
            if not os.path.isdir(root):
                print(f"not a folder: {root}", file=sys.stderr)
                missing = True
                continue
            folders, files = split(root, exclude, errors)
            if args.mode == "size":
                rows = list(pool.map(total, folders)) + [(info.st_size, 1, path) for path, info in files]
                print(f"{human(sum(row[0] for row in rows)):>8} {sum(row[1] for row in rows):>8} files  {root}")
                rows.sort(reverse=True)
                for size, count, path in rows[:args.top]:
                    print(f"{human(size):>8} {count:>8} files    {os.path.basename(path)}")
            else:
                found = [item for item in files if wanted(item)]
                for part in pool.map(lambda folder: [i for i in walk(folder, exclude, errors) if wanted(i)], folders):
                    found += part
                rows = sorted(found, key=lambda item: -item[1].st_mtime)
                print(f"{len(rows)} files under {root}, newest first")
                for path, info in rows[:args.top]:
                    print(f"{datetime.fromtimestamp(info.st_mtime):%Y-%m-%d %H:%M} {human(info.st_size):>8}  {path}")
            if len(rows) > args.top:
                print(f"... {len(rows) - args.top} more, raise --top to see them")
    if errors:
        print(f"{len(errors)} unreadable entries skipped, first: {errors[0]}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
