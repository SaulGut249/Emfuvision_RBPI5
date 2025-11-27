
import cv2
import numpy as np
from typing import List, Dict

def overlays(q_frame: np.ndarray, inferens: List[Dict]) -> np.ndarray:
    out_frame = q_frame.copy()
    for d in inferens:
        x1, y1, x2, y2 = d['bbox']
        cv2.rectangle(out_frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
        label = f"{d['conf']:.2f}"
        cv2.putText(out_frame, label, (x1, max(0, y1 - 5)),cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3, cv2.LINE_AA)
    return out_frame

def into_frame(Max_val,val):
    val = max(0, min(Max_val-5, val))
    return val

def offset(box: dict,offset: int):
    x1, y1, x2, y2 = box
    x1f = x1 - offset
    x2f = x2 + offset
    y1f = y1 - offset
    y2f = y2 + offset
    offSetBox = [x1f,y1f,x2f,y2f]
    return offSetBox

def dinamicMask(mask: np.ndarray = None,
                size: List[int] = None,
                inferens: List[Dict] = None,
                param: List = [0.03,0.015,1]) -> np.ndarray:
    # param [0] alpha cuánto "oscurece" zonas con detecciones
    # param [1] beta cuánto “blanqueas” zonas sin detecciones
    # param [2] decay decaimiento suave global
    H, W =  size
    mask *= param [2] # Decaimiento general para que el pasado no pese demasiado
    mask += param [1] # Empezamos con una pequeña subida en todas partes (efecto “sumar fuera de boxes”)
    for det in inferens:
        box = offset(box = det["bbox"],offset = -5)
        x1 = max(0, min(W-5, box[0]))
        x2 = max(0, min(W-5, box[2]))
        y1 = max(0, min(H-5, box[1]))
        y2 = max(0, min(H-5, box[3]))
        # Dentro del box restas → acercas a 0
        mask[y1:y2, x1:x2] -= param [0]
    np.clip(mask, 0.0, 1.0, out=mask)
    # Opcional: suavizado para evitar bordes muy duros
    mask = cv2.GaussianBlur(mask, (0, 0), 3)
    return mask
