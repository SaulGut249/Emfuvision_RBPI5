import time
from numbers import Number
from typing import Mapping, Iterable, Tuple, Dict, Optional
from dataclasses import dataclass

@dataclass
class Detection:
    cls: str
    conf: float
    x1: int
    y1: int
    x2: int
    y2: int
    def to_dict(self) -> Dict:
        return {
            "cls": self.cls,
            "conf": float(self.conf),
            "bbox": [int(self.x1), int(self.y1), int(self.x2), int(self.y2)],
        }

def smooth(
    m1: Mapping[str, Number],
    m2: Mapping[str, Number],
    *,
    keys: Optional[Iterable[str]] = None,
    pesos: Optional[Tuple[float, float]] = None,
    redondear_enteros: bool = False
    ) -> Dict[str, float]:
    if keys  is None:
        keys = m1.keys() & m2.keys()
    
    if pesos is None:
        w1, w2 = 1, 1
        s = 1
    else:
        w1, w2 = pesos
        s = w1 + w2
    
    if s == 0:
        raise ValueError("La suma de pesos no puede ser 0.")
    w1, w2 = w1 / s, w2 / s  # normaliza
    out: Dict[str, float] = {}
    for k in keys:
        if k not in m1 and k not in m2:
            raise KeyError(f"Falta la clave '{k}' en alguno de los diccionarios.")
        v1, v2 = m1[k], m2[k]
        if not isinstance(v1, Number) or not isinstance(v2, Number):
            raise TypeError(f"Los valores de '{k}' deben ser numéricos.")
        avg = (v1 * w1 + v2 * w2)/2
        out[k] = float(round(avg,2))
    return out