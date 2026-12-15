import ctypes
from pathlib import Path
from contextlib import contextmanager


@contextmanager
def private_display():
    lib = ctypes.CDLL(str(Path(__file__).resolve().parents[1]/'assets/kms.so'))
    connector = int(Path('/sys/class/drm/card1-HDMI-A-1/connector_id').read_text())
    with open('/dev/dri/card1','r+b',buffering=0) as device:
        fd = device.fileno()
        try:
            status = lib.prepare(fd, connector)
            if status:
                raise OSError(f'KMS prepare {status}')
            def present(frame):
                if len(frame) != 2560*720:
                    raise ValueError('RGB565 size')
                status = lib.present(fd, frame)
                if status:
                    raise OSError(f'KMS present {status}')
            yield present
        finally:
            if lib.restore(fd):
                raise OSError('KMS restore')
