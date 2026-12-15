"""Keep local history owner-only and pass prompts via anonymous Linux files."""
from pathlib import Path
import json
import os
import subprocess
import tempfile


def save_json(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, encoding="utf-8", mode="w") as tmp:
        try:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
            tmp.flush()
            os.replace(tmp.name, path)
        finally:
            if os.path.exists(tmp.name):
                os.unlink(tmp.name)


def run_prompt(args, prompt, timeout, env=None):
    fd = os.memfd_create("prompt")
    with os.fdopen(fd,"wb") as f:
        f.write(prompt.encode("utf-8"))
        f.seek(0)
        return subprocess.run(
            [*args, "-st", "-f", f"/proc/self/fd/{fd}"], pass_fds=(fd,), env=env,
            stdin=subprocess.DEVNULL, start_new_session=True, capture_output=True,
            encoding="utf-8", errors="replace", timeout=timeout, check=True)



DATA = Path(__file__).resolve().parents[1] / 'data'
HISTORY = ('thoughts.json', 'curiosity.json', 'keyword_history.json', 'disposition.json')


def prepare_data(directory=DATA):
    """Move legacy files only when there is no conflicting history."""
    if directory.is_symlink():
        raise ValueError('data directory must not be a symlink')
    directory.mkdir(mode=0o700, exist_ok=True)
    directory.chmod(0o700)
    for name in HISTORY:
        old, new = directory.parent / name, directory / name
        if old.is_symlink() or new.is_symlink() or (old.exists() and new.exists()):
            raise ValueError(f'check history before starting: {name}')
        for path in (old, new):
            if path.exists() and not path.is_file():
                raise ValueError(f'invalid history: {name}')
    for name in HISTORY:
        old, new = directory.parent / name, directory / name
        if old.exists():
            old.rename(new)
        if new.exists():
            new.chmod(0o600)
