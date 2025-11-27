from typing import TypedDict, Any
import numpy as np

class Packet(TypedDict):
    frame: np.ndarray | None
    size: tuple[int,int]
    dets: list[dict]
    nDet: int
    mask: np.ndarray | None
    latency: dict[str, float]
