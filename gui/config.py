try:
    from ruamel.yaml import YAML
    from ruamel.yaml.scalarstring import DoubleQuotedScalarString

    _ruamel = YAML()
    _ruamel.preserve_quotes = True
except ImportError:
    _ruamel = None

try:
    import yaml as _pyyaml
except ImportError:
    _pyyaml = None

from pathlib import Path

from gui import paths

DIR = paths.CONFIG_DIR

MODULES = ("anti_idle", "key_mapper", "screenshot", "tesseract")


def ensure() -> list:
    paths.prepare()
    restored = []
    for name in MODULES:
        if path(name).is_file() and read(name):
            continue
        source = paths.DEFAULTS_DIR / f"{name}.yaml"
        if source.is_file():
            path(name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            restored.append(name)
    return restored


def path(name: str) -> Path:
    return DIR / f"{name}.yaml"


def read(name: str) -> dict:
    file = path(name)
    if not file.is_file():
        return {}
    text = file.read_text(encoding="utf-8")
    try:
        if _ruamel is not None:
            data = _ruamel.load(text)
        elif _pyyaml is not None:
            data = _pyyaml.safe_load(text)
        else:
            data = None
    except Exception:
        data = None
    return data if isinstance(data, dict) else {}


def _quoted(value):
    if isinstance(value, str) and any(c in value for c in "\n\t\r"):
        return DoubleQuotedScalarString(value)
    if isinstance(value, list):
        return [_quoted(v) for v in value]
    return value


def _merge(destinazione, nuovi):
    for key, value in nuovi.items():
        if isinstance(value, dict) and isinstance(destinazione.get(key), dict):
            _merge(destinazione[key], value)
        else:
            destinazione[key] = _quoted(value)


def write(name: str, data: dict, replace=()) -> bool:
    file = path(name)
    try:
        DIR.mkdir(parents=True, exist_ok=True)
        if _ruamel is not None:
            document = _ruamel.load(file.read_text(encoding="utf-8")) if file.is_file() else {}
            for keys in replace:
                _drop(document, keys)
            _merge(document, data)
            with file.open("w", encoding="utf-8") as f:
                _ruamel.dump(document, f)
            return True
        if _pyyaml is not None:
            file.write_text(
                _pyyaml.safe_dump(data, sort_keys=False, allow_unicode=True, indent=2),
                encoding="utf-8")
            return True
    except Exception:
        pass
    return False


def _drop(document, keys) -> None:
    node = document
    for key in keys[:-1]:
        node = node.get(key) if isinstance(node, dict) else None
        if node is None:
            return
    if isinstance(node, dict):
        node.pop(keys[-1], None)


def value(data: dict, *keys, default=None):
    current = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return default if current is None else current
