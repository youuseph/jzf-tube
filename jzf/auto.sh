#!/bin/sh
# Codzienne sprawdzenie RideTube (uruchamia je launchd: ~/Library/LaunchAgents/pl.jzfgcode.jzftube-sync.plist).
# Przenosi nowe zmiany do gałęzi jzf lokalnie i pokazuje powiadomienie. Niczego nie publikuje.
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
cd "$(dirname "$0")/.." || exit 1
log="$HOME/Library/Logs/jzf-tube-sync.log"
{ echo "=== $(date '+%Y-%m-%d %H:%M')"; python3 jzf/sync.py; echo "kod: $?"; } >>"$log" 2>&1
last=$(tail -4 "$log")
case "$last" in
  *"Brak nowych zmian"*) exit 0 ;;
  *"Zapisano w gałęzi jzf"*) msg="Nowa wersja RideTube przeniesiona do JZF Tube. Testy przeszły. Do sprawdzenia na aucie przed wydaniem." ;;
  *) msg="Synchronizacja z RideTube zatrzymana - potrzebna ręczna poprawka. Szczegóły: ~/Library/Logs/jzf-tube-sync.log" ;;
esac
osascript -e "display notification \"$msg\" with title \"JZF Tube\"" >/dev/null 2>&1
