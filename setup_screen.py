"""Install pinned local dependencies for CPython 3.13 on Debian ARM64."""
import hashlib
import io
import os
from pathlib import Path
import platform
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent / "assets"


def download(url, digest):
    data = subprocess.check_output(["curl", "-q", "--proto", "=https", "--proto-redir",
                                    "=https", "-fsSL", "--max-time", "180", url])
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("SHA-256 mismatch")
    return data


def main():
    if sys.version_info[:2] != (3, 13) or platform.machine() != "aarch64":
        sys.exit("Requires ARM64 Linux and Python 3.13")
    os.umask(0o077)
    ROOT.mkdir(exist_ok=True)
    wheel = download(
        "https://files.pythonhosted.org/packages/fb/3c/cd0770e96d20bfd990db024bcbd43897ff3e88da1f4782cf90ea231b1d4f/pillow-13.0.0-cp313-cp313-manylinux_2_27_aarch64.manylinux_2_28_aarch64.whl",
        "19b66ca0a4d25cc0200b381ce824c7ea090db61427315e73cfb05dbf1b35c369")
    with zipfile.ZipFile(io.BytesIO(wheel)) as archive:
        archive.extractall(ROOT)
    deb = download(
        "https://deb.debian.org/debian/pool/main/f/fonts-ipafont/fonts-ipafont-gothic_00303-23_all.deb",
        "5f8e0270654fec6577fffa96015067352440065c0b49bbc8b076745a6b4bf3d3")
    subprocess.run(["dpkg-deb", "-x", "-", str(ROOT)], input=deb, check=True)


if __name__ == "__main__":
    main()
