from __future__ import annotations
import numpy as np
import time, queue, uuid,os
from typing import List, Dict, Tuple, Optional
from PySide6.QtCore import (QTimer, QObject, Signal, Slot)
from modules.Admin import shared_mask, Packet

from dotenv import load_dotenv
from collections import deque
from modules.DB.utils.tools_DBase import _dsn_from_env
import psycopg2
import psycopg2.extras


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


timeSample = time.perf_counter


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


class DBaseWorker(QObject):
    status = Signal(str)
    trackt = Signal(list)
    finish = Signal()



# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


    def __init__(
        self,
        q_obj: queue.Queue | None,
        device_id: str = "Laptop-01",
        cache_max: int = 60,
        flush_interval: float = 3.0,
        _running: bool = True,
        ):
        super().__init__()
        self.connection = None
        self.item_qin = q_obj
        self.deviceID = device_id
        self.cacheMAX = int(cache_max)
        self.flushInt = float(flush_interval)
        self._running = _running
        self._frame   = deque()
        self._dets    = deque()
        
        # Batching buffers
        self._batch_buffer = []
        self._last_flush_time = time.time()
        self._last_processed_time = 0

        
        load_dotenv()
        assert q_obj is not None, "q_infer no puede ser None"


# %% --------------------------------------------- normalizar Packet al esquema remoto ----------------------------------------


    def connect(self):
        USER = os.getenv("user")
        PASSWORD = os.getenv("password")
        HOST = os.getenv("host")
        PORT = os.getenv("port", "6543")
        DBNAME = os.getenv("dbname", "postgres")
        SSLO = os.getenv("sslmode", "require")
        try:
            self.connection = psycopg2.connect(
                user=USER,
                password=PASSWORD,
                host=HOST,
                port=PORT,
                dbname=DBNAME,
                sslmode=SSLO)
            self.status.emit("Connection successful!")
            return True
        except Exception as e:
            self.status.emit(f"Failed to connect: {e}")
            self.connection = None
            return False


# %% --------------------------------------------- normalizar Packet al esquema remoto ----------------------------------------


    def disconnect(self):
        if self.connection is not None and self.connection.closed == 0:
            self.connection.close()
        self.status.emit("Connection closed.")


# %% --------------------------------------------- normalizar Packet al esquema remoto ----------------------------------------


    def createTables(self):
        
        try:
            # Resolve absolute path for schema file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # Assuming squemasDB.sql is in the project root, two levels up from modules/DB
            # Adjust if it's elsewhere. Based on file list, it is in project root.
            schema_path = os.path.join(current_dir, "..", "..", "squemasDB.sql")
            
            with self.connection.cursor() as cur:
                cur.execute(open(schema_path, "r", encoding="utf-8").read())
                self.status.emit("Table ready.")
        except Exception as e:
            self.status.emit(f"Error creating tables: {e}")
            return False
        return True


# %% --------------------------------------------- normalizar Packet al esquema remoto ----------------------------------------

    def flush(self):
        """Flushes the batch buffer to the database."""
        if not self._batch_buffer:
            return

        try:
            with self.connection.cursor() as cur:
                for item in self._batch_buffer:
                    h, w = item["size"]
                    nDet = item["nDet"]
                    dets = item["dets"]
                    latencies = psycopg2.extras.Json(item.get("latency", {}))
                    
                    # Insert frame
                    cur.execute(
                        """
                        INSERT INTO frames 
                        (width, height, nDet, latencies) 
                        VALUES (%s, %s, %s, %s) RETURNING id
                        """,(w, h, nDet, latencies))
                    frame_id = cur.fetchone()[0]
                    
                    # Prepare detections
                    rows = []
                    if dets:
                        for d in dets:
                            x1, y1, x2, y2 = d["bbox"]
                            rows.append((
                                frame_id,
                                int(d.get("cls_id", -1)),
                                str(d.get("cls", "")),
                                float(d.get("conf", 0.0)),
                                int(x1), int(y1), int(x2), int(y2),))
                        
                        if rows:
                            psycopg2.extras.execute_values(cur,
                                """
                                INSERT INTO detections
                                (frame_id, cls_id, cls_name, conf, x1, y1, x2, y2)
                                VALUES %s
                                """, rows)
            
            self.connection.commit()
            self._batch_buffer.clear()
            self._last_flush_time = time.time()
            
        except Exception as e:
            self.status.emit(f"Error flushing batch: {e}")
            self.connection.rollback()


# %% --------------------------------------------- normalizar Packet al esquema remoto ----------------------------------------

    @Slot()
    def run(self):
        from .config import BATCH_SIZE, FLUSH_INTERVAL
        
        try:
            # 1) Conectar y preparar tablas una sola vez
            if not self.connect():
                return
            if not self.createTables():
                return
            # 2) Bucle principal
            while self._running:
                timeTrack = [timeSample()]  # -----[Start time]-----
                
                try:
                    item: Packet = self.item_qin.get(timeout=0.1) # Reduced timeout
                    
                    if time.time() - self._last_processed_time >= 0.5:
                        self._batch_buffer.append(item)
                        self._last_processed_time = time.time()

                except queue.Empty:
                    pass
                
                # Check if we need to flush
                current_time = time.time()
                if (len(self._batch_buffer) >= BATCH_SIZE or 
                    (self._batch_buffer and current_time - self._last_flush_time >= FLUSH_INTERVAL)):
                    
                    self.flush()
                    
                    # Emit trackt for the last item in the batch as a sample? 
                    # Or we could emit for every item if needed, but that might be too much signal traffic.
                    # For now, let's emit once per flush or keep original behavior if possible.
                    # The original behavior emitted per frame. 
                    # Let's emit a signal indicating a batch flush occurred.
                    timeTrack.append(timeSample())
                    self.trackt.emit(timeTrack)

        finally:
            # 3) Siempre se ejecuta al salir del try
            self.flush() # Flush remaining items
            self.disconnect()
            self.finish.emit()



# %% --------------------------------------------- normalizar Packet al esquema remoto ----------------------------------------

    def stop(self):
        self._running = False

