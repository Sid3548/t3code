# Disk scans

On Windows drives, do not run `du`, broad `find`, or `Get-ChildItem -Recurse` on a folder that may hold thousands of files. Use:

- `python tools/fastscan.py size PATH... [--top N]` for folder sizes
- `python tools/fastscan.py find PATH... [--name GLOB] [--newer DATE] [--exclude NAME]` for files by name or date

Plain `find` and `du` are fine on small folders.
