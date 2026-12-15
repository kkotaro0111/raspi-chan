#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
case "${1:-start}" in
  start)
    if [[ $# -gt 0 ]]; then shift; fi
    systemd-run --user --property=UMask=0077 --property=NoNewPrivileges=yes --unit=pi-companion-public --collect --working-directory="$PWD" "$PWD/screen.py" "$@"
    ;;
  stop) systemctl --user stop pi-companion-public ;;
  status) systemctl --user --no-pager status pi-companion-public ;;
  *) echo '使い方: ./display.sh start [--seconds 60] [--model 0.5|1.5] [--web] | stop | status'; exit 1 ;;
esac
