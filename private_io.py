"""Keep local history owner-only and pass prompts via anonymous Linux files."""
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
