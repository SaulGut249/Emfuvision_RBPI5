import numpy as np
import cv2
import sys
from PySide6 import QtCore, QtGui, QtWidgets
from typing import Any, Dict
from pathlib import Path
import yaml


def read_yaml(p: Path) -> Dict[str, Any]:
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.is_file() else {}

def deep_merge(base: dict, *overrides: dict) -> dict:
    out = dict(base)
    for ov in overrides:
        for k, v in (ov or {}).items():
            if isinstance(v, dict) and isinstance(out.get(k), dict):
                out[k] = deep_merge(out[k], v)
            else:
                out[k] = v
    return out

# -----------------------
# Utilidades base
# -----------------------
def to_bgr_u8(x: np.ndarray | None) -> np.ndarray | None:
    if x is None:
        return None
    if x.ndim == 2:
        x = cv2.cvtColor(x, cv2.COLOR_GRAY2BGR)
    elif x.ndim == 3 and x.shape[2] == 4:
        x = cv2.cvtColor(x, cv2.COLOR_BGRA2BGR)
    if x.dtype != np.uint8:
        if np.issubdtype(x.dtype, np.floating):
            x = np.clip(x, 0, 1)
            x = (x * 255.0).astype(np.uint8)
        else:
            x = x.astype(np.uint8)
    if not x.flags['C_CONTIGUOUS']:
        x = np.ascontiguousarray(x)
    return x

def cvimg_to_qimage(bgr: np.ndarray) -> QtGui.QImage:
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bytes_per_line = ch * w
    return QtGui.QImage(rgb.data, w, h, bytes_per_line, QtGui.QImage.Format.Format_RGB888).copy()

def dibujar_texto_multilinea(img, texto, org, escala=0.6, color=(0, 0, 0), thickness=2, dy=24):
    x, y = org
    for linea in texto.split("\n"):
        cv2.putText(img, linea, (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, color, thickness, cv2.LINE_AA)
        y += dy

def ordenar_cuatro_puntos(pts):
    pts = np.array(pts, dtype=np.float32)
    s = pts.sum(axis=1)                 # x+y
    diff = np.diff(pts, axis=1).ravel() # y-x
    ordenados = np.zeros((4, 2), dtype=np.float32)
    ordenados[0] = pts[np.argmin(s)]      # TL
    ordenados[2] = pts[np.argmax(s)]      # BR
    ordenados[1] = pts[np.argmin(diff)]   # TR
    ordenados[3] = pts[np.argmax(diff)]   # BL
    return ordenados.astype(int).tolist()

def crop_time(times: list):
    interval = []
    for inx in range(len(times)):
        if inx == len(times)-1:
            break
        
        interval.append(times[inx+1]-times[inx])
    return interval
        