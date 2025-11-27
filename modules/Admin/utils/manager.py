import yaml, tempfile, os, threading
from pathlib import Path
from typing import Any, Optional, Dict
from .schema import validate_config  # tu validador “puro”
from ..utils import read_yaml,deep_merge # herramientas

class ConfigManager:
    def __init__(self,hot_reload: bool = False):
        base = (Path(__file__).parent / ".." /".."/ "components" / "config").resolve()
        #Instancias de configuracion
        self._defaults_path =  (base / "defaults.yaml").resolve()
        self._overrides_path = (base / "overrides.yaml").resolve()
        self._session_path =   (base / "session.yaml").resolve()  # opcional
        
        self._lock = threading.Lock()
        self._data: Dict[str, Any] = {}
        self.load_all()
        # iniciar watcher si quieres…

    def load_all(self) -> None:
        """Lee defaults + overrides (+ session), mergea, valida y hace swap atómico."""
        defaults = read_yaml(self._defaults_path)
        user =     read_yaml(self._overrides_path)
        session =  read_yaml(self._session_path)
        
        merged = deep_merge(defaults, user, session)   # user/session pisan defaults
        validated = validate_config(merged)
        with self._lock:
            self._data = validated  # swap atómico

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        return self._data.get(key, default)

    def get_deep(self, dotted: str, default=None):
        cur = self._data
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def set_deep(self, dotted: str, value: Any, scope: str = "user") -> None:
        """
        Aplica un cambio validándolo:
        - scope='user' -> persiste en user_overrides.yaml
        - scope='session' -> persiste en session.yaml (o solo memoria si prefieres)
        """
        # 1) Construir override parcial
        parts = dotted.split(".")
        partial = cur = {}
        for p in parts[:-1]:
            nxt = {}
            cur[p] = nxt
            cur = nxt
        cur[parts[-1]] = value

        # 2) Cargar overrides actuales y mergear
        target = self._overrides_path if scope == "user" else self._session_path
        current = yaml.safe_load(target.read_text(encoding="utf-8")) if target.is_file() else {}
        candidate_overrides = self._deep_merge(current or {}, partial)

        # 3) Reconstruir configuración efectiva y validar
        defaults = yaml.safe_load(self._defaults_path.read_text(encoding="utf-8")) or {}
        session = yaml.safe_load(self._session_path.read_text(encoding="utf-8")) or {} if scope == "user" else candidate_overrides
        user = candidate_overrides if scope == "user" else (yaml.safe_load(self._overrides_path.read_text(encoding="utf-8")) or {})
        candidate_effective = self._deep_merge(defaults, user, session)
        validated = validate_config(candidate_effective)  # lanza si no es válido

        # 4) Persistencia atómica del override y swap en memoria
        self._atomic_dump(target, candidate_overrides)
        with self._lock:
            self._data = validated

    @staticmethod
    def _atomic_dump(path: Path, data: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.NamedTemporaryFile("w", delete=False, dir=str(path.parent), encoding="utf-8")
        try:
            yaml.safe_dump(data, tmp, allow_unicode=True, sort_keys=False)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(tmp.name, path)  # atómico en la mayoría de FS
        except Exception:
            try:
                os.unlink(tmp.name)
            except OSError:
                pass
            raise
