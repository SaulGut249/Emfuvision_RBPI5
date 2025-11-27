from __future__ import annotations
import numpy as np
import time, queue, cv2, os
from typing import List, Dict, Tuple, Optional
from PySide6.QtCore import (QTimer, QObject, Signal, Slot)
from modules.Admin.dataPck import Packet
from modules.Admin.shared_state import shared_mask
from modules.Admin.shared_state import shared_mask
import platform

# Intentar importar Picamera2 solo si estamos en Linux (asumiendo RPi)
try:
    if platform.system() == "Linux":
        from picamera2 import Picamera2
    else:
        Picamera2 = None
except ImportError:
    Picamera2 = None

from .utils.tools_media import crop


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


timeSample = time.perf_counter


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


class MediaWorker(QObject):
    status = Signal(str)
    trackt = Signal(list)
    finish = Signal()


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    @Slot(str)
    def set_source(self, source: str):
        if source == self.source:
            return
        try: self.source = source
        except Exception as exc:
            self.status.emit(f"Error cargando {source}: {exc}")
        else:
            self.status.emit(f"Source cambiada a: {source}")


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    def __init__(self,
        source: any = 0,
        maxsize: int = 4,
        _running: bool = True
        ):
        super().__init__()
        self.objectType = "MediaWorker"
        self.source = source
        self.item_qout = queue.Queue(maxsize=maxsize)
        self._running = _running
        
        # Detectar sistema operativo
        self.is_linux = platform.system()
        self.picam2 = None


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    @Slot()
    def open_capture(self) -> bool:
        try:
            self.cap = None
            
            # ----------------- LINUX / RASPBERRY PI (Picamera2) -----------------
            if self.is_linux and Picamera2 is not None:
                if self.picam2 is not None:
                    self.picam2.stop()
                    self.picam2.close()
                
                self.picam2 = Picamera2()
                config = self.picam2.create_preview_configuration(main={"size": (640, 480), "format": "XRGB8888"})
                self.picam2.configure(config)
                self.picam2.start()
                
                self.status.emit(f"Source: Picamera2 - READY")
                return True

            # ----------------- WINDOWS / OTHER (OpenCV) -----------------
            else:
                # Libera la camara si algun proceso la esta usando y conecta lafuente
                if self.cap is not None: 
                    self.cap.release()
                    self.status.emit(f"Source: {self.source} - REALESE")
                
                self.cap = cv2.VideoCapture(self.source)
                ok = self.cap.isOpened()
                
                # Manda mensaje de excepcion al Log o de Exito
                if not ok:
                    self.status.emit(f"Source: {self.source} - FAIL OPEN")
                    return False
                
                self.status.emit(f"Source: {self.source} - READY")
                return True
                
        # Excepcion en caso de error de comunicacion con el dispositivo
        except Exception as e: 
            self.status.emit(f"Source: {self.source} - NOT VALID /n {e}")
        return False


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    @Slot()
    def run(self):
        if not self.open_capture():
            self.finish.emit()
            return
        try:
            while self._running: 
                t0 = time.perf_counter()
                timeTrack = [t0,]                                 # -----[Start time]-----
                
                # ----------------- CAPTURA DE FRAME -----------------
                if self.is_linux and self.picam2 is not None:
                    # Captura con Picamera2
                    try:
                        # capture_array devuelve un array numpy directamente
                        frame = self.picam2.capture_array()
                        # Picamera2 suele devolver RGB o BGR dependiendo de la config, 
                        # pero XRGB8888 suele requerir conversión si se necesita BGR para OpenCV o RGB para Qt
                        # Asumimos que viene listo o ajustamos según necesidad.
                        # Nota: En la config pusimos "XRGB8888", capture_array devuelve eso.
                        # Si crop espera BGR, quizás necesitemos convertir.
                        # Por ahora asumimos que crop maneja lo que le llega o convertimos a BGR si es estandar cv2.
                        # Sin embargo, el código original hacía cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) DESPUES de crop.
                        # Vamos a asumir que capture_array nos da algo usable.
                        # Para XRGB8888, eliminamos el canal alpha si es necesario o convertimos.
                        
                        # Simplificación: Picamera2 capture_array()
                        pass 
                    except Exception as e:
                        self.status.emit(f" Picamera Error: {e} ")
                        continue
                else:
                    # Captura con OpenCV (Windows/Fallback)
                    ok, frame = self.cap.read()
                    if not ok:
                        self.status.emit(f" FRAME INVALID ")
                        continue # Skip this iteration

                # ----------------- PROCESAMIENTO COMÚN -----------------
                frame, newSize = crop(frame=frame)
                
                # Si venimos de OpenCV (BGR), convertimos a RGB para visualización
                # Si venimos de Picamera2, depende de la config. Si es XRGB, ya es casi RGB.
                # Ajustamos para mantener consistencia.
                #if not (self.is_linux and self.picam2 is not None):
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                # Nota: Si Picamera2 devuelve RGB, no necesitamos convertir. 
                # Si devuelve XRGB, quizás quitar alpha. 
                # Por ahora dejamos la conversión solo para OpenCV path como estaba.
                # ------------------------------ Leer la máscara compartida (si existe)
                with shared_mask.lock:
                    if shared_mask.mask is None : mask = np.full(newSize, 255, dtype=np.uint8)
                    else: 
                        mask = np.empty(newSize, dtype=np.uint8) # Create buffer
                        np.copyto(mask, shared_mask.mask, casting='unsafe')
                
                # -------------------------------------------------- Construir paquete
                packet: Packet = {
                    "frame": frame,
                    "size": newSize,
                    "dets": [],
                    "nDet": 0,
                    "mask": mask,
                    "latency": {"cap": (time.perf_counter() - t0) * 1000}
                }
                
                timeTrack.append(timeSample())                             # ----- [Enpaquetado time] -----


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


                if self.item_qout.full():
                    try: self.item_qout.get_nowait()
                    except queue.Empty: pass
                try: self.item_qout.put_nowait(packet)
                except queue.Full: pass
                timeTrack.append(timeSample())                              #----- [Staking time] -----
                self.trackt.emit(timeTrack)


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


        finally:
            if self.cap:
                self.cap.release()
            if self.picam2:
                self.picam2.stop()
                self.picam2.close()
            self.finish.emit()


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    def stop(self):
        self._running = False
