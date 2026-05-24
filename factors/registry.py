import importlib
import pkgutil
import inspect
from pathlib import Path
from factors.base import Factor

FACTOR_LIBRARY = Path(__file__).parent / "library"

def _walk_packages(path: Path, prefix: str):
    """Recursively find all Python modules under path."""
    modules = []
    for module_info in pkgutil.iter_modules([str(path)]):
        full_path = path / module_info.name
        full_name = f"{prefix}.{module_info.name}"
        if module_info.ispkg:
            modules.extend(_walk_packages(full_path, full_name))
        else:
            modules.append(full_name)
    return modules

class FactorRegistry:
    def __init__(self):
        self._factors: dict[str, Factor] = {}

    def discover(self):
        self._factors.clear()
        package_prefix = "factors.library"
        modules = _walk_packages(FACTOR_LIBRARY, package_prefix)
        for mod_name in modules:
            try:
                mod = importlib.import_module(mod_name)
            except Exception as e:
                print(f"  [registry] skip {mod_name}: {e}")
                continue
            for _name, obj in inspect.getmembers(mod):
                if inspect.isclass(obj) and obj is not Factor and hasattr(obj, "name") and hasattr(obj, "version"):
                    try:
                        instance = obj()
                        self._factors[instance.name] = instance
                        print(f"  [registry] registered: {instance.name} (v{instance.version}) from {mod_name}")
                    except Exception as e:
                        print(f"  [registry] failed to init {obj}: {e}")

    def list(self, category: str = None) -> list[str]:
        names = list(self._factors.keys())
        if category:
            names = [n for n in names if self._factors[n].category == category]
        return names

    def get(self, name: str) -> Factor:
        return self._factors[name]
