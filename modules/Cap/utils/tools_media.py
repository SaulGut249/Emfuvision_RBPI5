
import cv2, queue
import numpy as np
from typing import List, Dict

def default_backends(self):
    if self.backend == "Windows":
        return [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    if self.backend == "Darwin":
        return [cv2.CAP_AVFOUNDATION, cv2.CAP_ANY]
    return [cv2.CAP_V4L2, cv2.CAP_ANY]  # Linux


def list_cameras(max_index=5, backends=None, test_read=True):
        if backends is None:
            backends = default_backends()
        found = []
        for i in range(max_index):
            for be in backends:
                cap = cv2.VideoCapture(i, be)
                if not cap.isOpened():
                    cap.release()
                    continue
                state, frame = (True, None)
                if test_read:
                    state, frame = cap.read()
                width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps    = cap.get(cv2.CAP_PROP_FPS) or 0.0
                cap.release()
                if state:  # válido
                    found.append({
                        "index": i, 
                        "backend": be, 
                        "width": width,
                        "height": height, 
                        "fps": float(fps), 
                        "readable": bool(state)
                    })
                    break
            # opcional: si quieres detener cuando llevas varios vacíos seguidos
        return found

def crop(frame: np.array = None, Centrado: bool = True):
    s_0 = frame.shape[:2]
    dominan_side = min(s_0)
    new_size = [dominan_side,dominan_side]
    if Centrado:
        # Recorte centrado
        cy, cx = s_0[0] // 2, s_0[1] // 2
        y1 = cy - new_size[0] // 2
        y2 = cy + new_size[0] // 2
        x1 = cx - new_size[1] // 2
        x2 = cx + new_size[1] // 2
        crop = frame[y1:y2, x1:x2]
    else:
        # Recorte desde la esquina superior izquierda
        crop = frame[0:new_size[0], 0:new_size[1]]
    return crop, new_size
# Overlays (opcional)
