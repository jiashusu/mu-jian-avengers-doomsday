#!/bin/zsh
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
movie=$(osascript -e 'POSIX path of (choose file with prompt "选择 MP4 电影")') || exit
target="${movie%.*}.zh.srt"
if [[ -e "$target" ]]; then target="${movie%.*}.$(date +%Y%m%d-%H%M%S).srt"; fi
caffeinate -i python3 extract.py "$movie" -o "$target" && open -R "$target"
