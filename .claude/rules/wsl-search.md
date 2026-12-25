# Searching files inside WSL

Do not grep or find over `//wsl.localhost/...`. Run the search inside WSL:

- `bash tools/wslgrep.sh /srv/notes -rilE "word|other" --include=*.md .`
- For other tools, set `MSYS_NO_PATHCONV=1` and use `wsl.exe -d Ubuntu-24.04 --cd /srv/notes -e COMMAND ARGS`. The `-e` matters: without it, `|` and `$` in arguments are run as shell syntax.

If it reports an empty folder, a drive may not be mounted. That is not the same as "no matches".
