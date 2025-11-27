from __future__ import annotations
from PySide6.QtCore import Qt, Slot, QThread
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow,QWidget,QHBoxLayout
from modules.Merg import MergeWorker
from modules.Cap import MediaWorker
from modules.DB import DBaseWorker
from modules.ML import InferWorker
from modules.UI import VideoView,ImgView,MetricsDock,ParamsDock,LogDock
import os

# %% ---------------------------------------------------------- Ventana principal ----------------------------------------------


class MainWindow(QMainWindow):
    @Slot(float)
    def fpsSlot(self, framesPS: float):
        self.fps=framesPS
    # -------------------------------------------------------------- Started
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Realtime Vision (PySide6)")
        self.fps=0.0

        # Apply Dark Theme
        from .style import DARK_THEME
        self.setStyleSheet(DARK_THEME)

# %% --------------------------------------------------- Asignacion de hilos de proceso -------------------------------


        # -------------------------------------------- Asignacion de Hilo de media worker
        self.media_th = QThread(self)
        self.media_wk = MediaWorker(source=0)
        self.media_wk.moveToThread(self.media_th)
        # -------------------------------------------- Asignacion de Hilo de inference worker
        self.infer_th = QThread(self)
        self.infer_wk = InferWorker(q_obj=self.media_wk.item_qout)
        self.infer_wk.moveToThread(self.infer_th)
        # -------------------------------------------- Asignacion de Hilo de Merge worker
        self.merge_th = QThread(self)
        self.merge_wk = MergeWorker(q_obj=self.infer_wk.item_qout)
        self.merge_wk.moveToThread(self.merge_th)
        # -------------------------------------------- Asignacion de Hilo de Merge worker
        self.datab_th = QThread(self)
        self.datab_wk = DBaseWorker(q_obj=self.merge_wk.item_qout)
        self.datab_wk.moveToThread(self.datab_th)


# %% -------------------------------------------------- Creacion de los widgets -----------------------------------------


        # -------------------------------------------- Contenedor para los dos videos
        central = QWidget(self)
        hlay = QHBoxLayout(central)
        self.Video = VideoView()
        self.Mask  = VideoView()
        hlay.addWidget(self.Video)
        hlay.addWidget(self.Mask)
        self.setCentralWidget(central)
        # -------------------------------------------- Docks: imagen 
        self.imgen = ImgView()
        self.addDockWidget(Qt.RightDockWidgetArea, self.imgen) # pyrefly: ignore
        # -------------------------------------------- Docks: parámetros
        self.params = ParamsDock(self)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.params) # pyrefly: ignore
        # -------------------------------------------- Docks: métricas
        self.metrics = MetricsDock(self,)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.metrics) # pyrefly: ignore
        # -------------------------------------------- Acciones simples 
        self.logdock = LogDock(self)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.logdock) # pyrefly: ignore
        # -------------------------------------------- Acciones simples 
        act_quit = QAction("Salir", self)
        act_quit.triggered.connect(self.close)
        self.menuBar().addMenu("Archivo").addAction(act_quit)
        # -------------------------------------------- Estado
        self.statusBar().showMessage("Listo")


# %% -------------------------------------------------- Conexiones señales/slots ----------------------------------------


        # -------------------------------------------- Inicializacion
        self.media_th.started.connect(self.media_wk.run)
        self.infer_th.started.connect(self.infer_wk.run)
        self.merge_th.started.connect(self.merge_wk.run)
        self.datab_th.started.connect(self.datab_wk.run)
        # -------------------------------------------- Finalizador
        self.media_wk.finish.connect(self.media_th.quit)
        self.infer_wk.finish.connect(self.infer_th.quit)
        self.merge_wk.finish.connect(self.merge_th.quit)
        self.datab_wk.finish.connect(self.datab_th.quit)


# %% -------------------------------------------------- Asignacion de signal a slot----------------------------------------


        # -------------------------------------------- Frames terminados
        self.merge_wk.FrameMerge.connect(self.Video.set_frame_RGB)
        self.merge_wk.DinamMerge.connect(self.Mask.set_frame_BW)
        # -------------------------------------------- Monitoreo de latencia
        self.merge_wk.nInfer.connect(self.metrics.nDetSlot)
        self.merge_wk.trackt.connect(self.metrics.MerLatSlot)
        self.infer_wk.trackt.connect(self.metrics.InfLatSlot)
        self.media_wk.trackt.connect(self.metrics.CapLatSlot)
        self.datab_wk.trackt.connect(self.metrics.DbaLatSlot)
        # -------------------------------------------- Monitoreo de latencia
        self.merge_wk.status.connect(self.logdock.log)
        self.infer_wk.status.connect(self.logdock.log)
        self.media_wk.status.connect(self.logdock.log)
        self.datab_wk.status.connect(self.logdock.log)
# %% -------------------------------------------------- Conecciones a configuraciones----------------------------------------


        # -------------------------------------------- Conectar panel de parámetros -> infer_wk
        self.params.threshold_changed.connect(self.infer_wk.set_threshold)
        self.params.nms_changed.connect(self.infer_wk.set_nms)
        self.params.model_changed.connect(self.infer_wk.set_model)
        self.params.sourc_changed.connect(self.media_wk.set_source)
        # -------------------------------------------- Persistencia básica
        self.resize(1920, 1080)
        # -------------------------------------------- Arrancar
        self.media_th.start()
        self.infer_th.start()
        self.merge_th.start()
        self.datab_th.start()


# %% -------------------------------------------------- Funciones


    def closeEvent(self, e): # pyrefly: ignore
        # 1) Pedir a todos los workers que salgan del bucle
        self.media_wk.stop()
        self.infer_wk.stop()
        self.merge_wk.stop()
        self.datab_wk.stop() 
        # 2) Cerrar los event loop de cada QThread
        self.media_th.quit()
        self.infer_th.quit()
        self.merge_th.quit()
        self.datab_th.quit()
        # 3) Esperar a que terminen (bloqueante pero corto)
        self.media_th.wait(1000)
        self.infer_th.wait(1000)
        self.merge_th.wait(1000)
        self.datab_th.wait(1000)
        super().closeEvent(e)
