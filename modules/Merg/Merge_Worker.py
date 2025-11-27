from __future__ import annotations
import numpy as np
import time, queue
from typing import List, Dict, Tuple, Optional
from PySide6.QtCore import (QTimer, QObject, Signal, Slot)
from modules.Admin import shared_mask, Packet

from .utils.tools_Merge import overlays, dinamicMask


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


timeSample = time.perf_counter


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


class MergeWorker(QObject):
    status = Signal(str)
    trackt = Signal(list)
    nInfer = Signal(int)
    finish = Signal()
    FrameMerge = Signal(np.ndarray)
    DinamMerge = Signal(np.ndarray)


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    def __init__(self, 
        q_obj: queue.Queue | None = None,
        maxsize: int = 4,
        _running: bool = True,
        ):
        super().__init__()
        self.objectType = "PostWorker"
        self.item_qin = q_obj
        self.item_qout = queue.Queue(maxsize=maxsize)
        self._running = _running
        assert self.item_qin is not None, "q_infer no puede ser None"


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    @Slot()
    def run(self):
        #dinaMask = np.ones(self.item_q["size"]), dtype=np.float32)
        try:
            start = True
            while self._running:
                try: item: Packet = self.item_qin.get(timeout=0.2)
                except queue.Empty: continue
                
                if start: # crear el buffer compartido solo la primera vez
                    dinaMask = np.full(item["size"], 1, dtype=np.float32)
                    with shared_mask.lock:
                        shared_mask.mask = np.empty_like(dinaMask)  # mismo shape y dtype
                    start = False
                
                # -------------------------------------------------Creacion de frame con detecciones
                t0 = time.perf_counter()
                timeTrack = [t0,]             #-----[Start time]-----
                frameMod = overlays(q_frame = item["frame"],inferens=item["dets"])
                # -------------------------------------------------Creacion de la mascara dinamica
                dinaMask = dinamicMask(mask=dinaMask,inferens=item["dets"],size=item["size"])
                
                if "latency" in item:
                    item["latency"]["merge"] = (time.perf_counter() - t0) * 1000
                
                timeTrack.append(timeSample())       #-----[Start time]-----
                # Guardar la máscara globalmente
                
                with shared_mask.lock:
                    np.copyto(shared_mask.mask,dinaMask) # exponer el mismo buffer
                # emitir para la UI / siguiente etapa
                self.FrameMerge.emit(frameMod)
                self.DinamMerge.emit(dinaMask)


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


                if self.item_qout.full():
                    try: self.item_qout.get_nowait()
                    except queue.Empty: pass
                try:  self.item_qout.put_nowait(item)
                except queue.Full: pass # carrera rara: si se llenó justo después del get_nowait
                timeTrack.append(timeSample())       #-----[Staking time]-----
                self.trackt.emit(timeTrack)
                self.nInfer.emit(item["nDet"])


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


        finally:
            self.finish.emit()


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    def stop(self):
        self._running = False
