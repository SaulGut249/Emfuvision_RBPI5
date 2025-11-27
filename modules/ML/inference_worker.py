from __future__ import annotations
import numpy as np
import time, queue
from typing import List, Dict, Tuple, Optional
from PySide6.QtCore import (QTimer, QObject, Signal, Slot)
from modules.Admin import shared_mask, Packet

from ultralytics import YOLO
from .utils.inference_Exp import run_inference_Y


# %%-------------------------------------------------- Conexiones señales/slots ----------------------------------------


timeSample = time.perf_counter


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


class InferWorker(QObject):
    status = Signal(str)
    trackt = Signal(list)
    finish = Signal()


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    @Slot(float)
    def set_threshold(self, thr: float):
        self.threshold = thr
    # -------------------------
    @Slot(float)
    def set_nms(self, nms: float):
        self.nms_iou = nms
    # -------------------------
    @Slot(str)
    def set_model(self, name: str):
        if name == self.name_model:
            return
        try:
            self.model = YOLO(name)
            self.name_model = name 
        except Exception as exc:
            self.status.emit(f"Error cargando {name}: {exc}")
        else:
            self.status.emit(f"Modelo cambiado a: {name}")


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    def __init__(self,
        model: str = "yolo11m_full_integer_quant_edgetpu.tflite",
        threshold: float = 0.4, 
        nms_iou: float = 0.5,
        
        q_obj: queue.Queue | None = None,
        maxsize: int = 4,
        _running: bool = True):
        super().__init__()
        # ---------------------------------------------------------- Declaration
        self.objectType = "InferenceWorker"
        self.name_model = model
        self.model = YOLO(model,task='detect')
        self.threshold = threshold
        self.nms_iou = nms_iou
        self.item_qin = q_obj
        self.item_qout = queue.Queue(maxsize=maxsize)
        self._running = _running
        assert self.item_qin is not None, "q_frame no puede ser None"


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    @Slot()
    def run(self):
        try:
            while self._running:
                timeTrack = [timeSample(),]                             #-----[Start time]-----
                try: 
                    item: Packet= self.item_qin.get(timeout=0.2)
                except queue.Empty: 
                    continue 
                
                # Inference
                t0 = time.perf_counter()
                item["dets"], item["nDet"] = self.run_inference(item["frame"])
                
                if "latency" in item:
                    item["latency"]["infer"] = (time.perf_counter() - t0) * 1000
                
                timeTrack.append(timeSample())                          #-----[inferen time]-----


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


                if self.item_qout.full():
                    try: self.item_qout.get_nowait()
                    except queue.Empty: pass
                try:  self.item_qout.put_nowait(item)
                except queue.Full: pass
                timeTrack.append(timeSample())                          #-----[Staking time]-----
                self.trackt.emit(timeTrack)
        finally:
            self.finish.emit()


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    def run_inference(self, frame_rgb: np.ndarray) -> Tuple[List[Dict], int]:
        Predict= run_inference_Y(self, frame_rgb)
        return Predict
        
    def stop(self):
        self._running = False
