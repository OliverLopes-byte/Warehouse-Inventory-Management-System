import sys
from contextlib import contextmanager
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def isolated_service(service_directory: str):
    service_path = str(ROOT / service_directory)
    previous_app_modules = {
        name: module
        for name, module in sys.modules.items()
        if name == "app" or name.startswith("app.")
    }
    for name in previous_app_modules:
        sys.modules.pop(name)

    sys.path.insert(0, service_path)
    try:
        yield
    finally:
        for name in tuple(sys.modules):
            if name == "app" or name.startswith("app."):
                sys.modules.pop(name)
        sys.path.remove(service_path)
        sys.modules.update(previous_app_modules)
