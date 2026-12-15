#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
case "${1:-start}" in
  start)
    if [[ $# -gt 0 ]]; then shift; fi
    systemd-run --user --property=UMask=0077 --property=NoNewPrivileges=yes --unit=pi-companion --collect --working-directory="$PWD" "$PWD/screen.py" "$@"
    ;;
  stop) systemctl --user stop pi-companion ;;
  status) systemctl --user --no-pager status pi-companion ;;
  *) echo '使い方: ./display.sh start [--seconds 60] [--model 0.5|1.5] [--web|--offline] | stop | status'; exit 1 ;;
esac
