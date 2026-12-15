#!/usr/bin/env bash
set -eu
umask 077
cd "$(dirname "$0")"
mkdir -p assets
if [[ ! -f assets/usr/include/xf86drmMode.h ]]; then
    curl -q --proto "=https" --proto-redir "=https" -fsSL https://deb.debian.org/debian/pool/main/libd/libdrm/libdrm-dev_2.4.124-2_arm64.deb -o assets/libdrm-dev.deb
    echo '7871c74757d8d000c900dbbdb0e81a2665893fcab1704b6019953529bb4c0f4a  assets/libdrm-dev.deb' | sha256sum -c -
    dpkg-deb -x assets/libdrm-dev.deb assets
fi
gcc -shared -fPIC -O2 -Wall -Wextra -Iassets/usr/include -Iassets/usr/include/libdrm raspi_chan/kms.c -l:libdrm.so.2 -o assets/kms.so.new
mv assets/kms.so.new assets/kms.so
