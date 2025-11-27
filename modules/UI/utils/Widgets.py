from __future__ import annotations
import numpy as np
import time,queue,cv2
from typing import List, Dict, Tuple, Optional
from PySide6.QtCore import (Qt, QThread, QTimer, QSize, QObject, Signal, Slot)
from PySide6.QtWidgets import (QLabel, QSizePolicy, QDockWidget, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout, QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton, QFileDialog, QPlainTextEdit)
from PySide6.QtGui import QImage, QPixmap
from collections import deque
from datetime import datetime
import pyqtgraph as pg

# %% -------------------------------------------------- Dock de video --------------------------------------------------


class VideoView(QLabel):

    def __init__(self,q_obj: queue.Queue | None = None):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setText("Sin señal")
        self.setStyleSheet("background-color: black;")
        self._last_size = QSize(0, 0)
        # ------------------------------------------ Slot
    @Slot(np.ndarray)
    def set_frame_RGB(self, frame: np.ndarray):
        h, w, ch = frame.shape
        bytes_per_line = ch * w
        img = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pix = QPixmap.fromImage(img)
        # Ajustar a tamaño del label preservando aspecto
        if self.size() != self._last_size:
            self._last_size = self.size()
        self.setPixmap(pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
    @Slot(np.ndarray)
    def set_frame_BW(self, frame: np.ndarray):
        # 2) Convertir a uint8 si es flotante
        if np.issubdtype(frame.dtype, np.floating):
            frame_u8 = (frame * 255.0).clip(0, 255).astype(np.uint8)
        else:
            frame_u8 = frame.astype(np.uint8)
        h, w = frame_u8.shape[:2]
        bytes_per_line = w 
        qimg = QImage(frame_u8.data,w,h,bytes_per_line,QImage.Format_Grayscale8)
        pix = QPixmap.fromImage(qimg)
        # Ajustar a tamaño del label preservando aspecto
        if self.size() != self._last_size:
            self._last_size = self.size()
        self.setPixmap(pix.scaled(self.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation)
    )


# -------------------------------------------------- Dock de métricas (pyqtgraph) --------------------------------------------------


class MetricsDock(QDockWidget):
    # -------------------------------------------------------------- Slots
    @Slot(list)
    def CapLatSlot(self, CapLat: list):
        if len(CapLat) < 2:
            return
        dt = CapLat[-1] - CapLat[-2]
        self.CLat = float(dt) * 1000.0

    @Slot(list)
    def InfLatSlot(self, InfLat: list):
        if len(InfLat) < 2:
            return
        dt = InfLat[-1] - InfLat[-2]
        self.ILat = float(dt) * 1000.0

    @Slot(list)
    def MerLatSlot(self, MerLat: list):
        if len(MerLat) < 2:
            return
        dt = MerLat[-1] - MerLat[-2]
        self.MLat = float(dt) * 1000.0

    @Slot(list)
    def DbaLatSlot(self, CapLat: list):
        if len(CapLat) < 2:
            return
        dt = CapLat[-1] - CapLat[-2]
        self.CLat = float(dt) * 1000.0

    @Slot(int)
    def nDetSlot(self, nDet: int):
        self.det = nDet
    # -------------------------------------------------------------- Started
    def __init__(self,
                parent=None, 
                ):
        super().__init__("Métricas", parent)
        WINDOW_LAT = 120
        WINDOW_PEO = 60
        SAMPLE_TIM = 200
        self.CLat = 0.0
        self.ILat = 0.0
        self.MLat = 0.0
        self.TLat = 0.0
        self.det = 0
        self.setObjectName("MetricsDock")
        cw = QWidget(); lay = QHBoxLayout(cw)
        
        pg.setConfigOption('background', '#1e1e1e')
        pg.setConfigOption('foreground', '#d0d0d0')
        pg.setConfigOptions(antialias=True)
        self.plot_peo = pg.PlotWidget(title="People")
        self.plot_lat = pg.PlotWidget(title="LATENCY (ms)") 
        self.plot_lat.addLegend()
        
        self.curve_TLat = self.plot_lat.plot([], pen='w', name="TOTAL LATENCY")
        self.curve_CLat = self.plot_lat.plot([], pen='y', name="CAPTURE LATENCY")
        self.curve_ILat = self.plot_lat.plot([], pen='r', name="INFEREN LATENCY")
        self.curve_MLat = self.plot_lat.plot([], pen='b', name="MERGE LATENCY")
        self.curve_peo = self.plot_peo.plot([])

        lay.addWidget(self.plot_lat)
        lay.addWidget(self.plot_peo)
        self.setWidget(cw)
        
        self.CLat_values = deque([0.0] * WINDOW_LAT, maxlen=WINDOW_LAT)
        self.ILat_values = deque([0.0] * WINDOW_LAT, maxlen=WINDOW_LAT)
        self.MLat_values = deque([0.0] * WINDOW_LAT, maxlen=WINDOW_LAT)
        self.TLat_values = deque([0.0] * WINDOW_LAT, maxlen=WINDOW_LAT)
        self.peo_values  = deque([0.0] * WINDOW_PEO, maxlen=WINDOW_PEO)
        
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.on_metrics)
        self._timer.start(SAMPLE_TIM)

    def on_metrics(self):
        # total
        self.TLat = self.CLat + self.ILat + self.MLat
        # añadir cada métrica a su serie
        self.CLat_values.append(self.CLat)
        self.ILat_values.append(self.ILat)
        self.MLat_values.append(self.MLat)
        self.TLat_values.append(self.TLat)
        self.peo_values .append(self.det )
        # refrescar las curvas
        self.curve_TLat.setData(self.TLat_values)
        self.curve_CLat.setData(self.CLat_values)
        self.curve_ILat.setData(self.ILat_values)
        self.curve_MLat.setData(self.MLat_values)
        self.curve_peo .setData(self.peo_values )


# %% -------------------------------------------------- Dock de video --------------------------------------------------


class LogDock(QDockWidget):
    def __init__(self, parent=None):
        super().__init__("Log", parent)
        self.setObjectName("LogDock")

        self.logs = deque(maxlen=35)

        self.view = QPlainTextEdit(self)
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(100)  # máximo 200 líneas visibles
        self.setWidget(self.view)

    @Slot(str)
    def log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self.logs.append(line)
        self.view.appendPlainText(line)



# -------------------------------------------------- Dock de Imagen --------------------------------------------------
class ImgView (QDockWidget):
    def __init__(self, parent=None, alignment: Qt.Alignment = Qt.AlignCenter):
        super().__init__("ImgView",parent)
        self.setObjectName("ImgView")
        self.label = QLabel()
        self.label.setAlignment(alignment)
        self.label.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.setWidget(self.label)
        '''
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setText("Sin imagen")
        self._last_size = QSize(0, 0)
        
    @Slot(np.ndarray)
    def set_frame(self, frame_rgb: np.ndarray):
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        img = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pix = QPixmap.fromImage(img)
        # Ajustar a tamaño del label preservando aspecto
        if self.size() != self._last_size:
            self._last_size = self.size()
        self.setPixmap(pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        
        self.setObjectName("ImgDock")
        cw = QWidget(); lay = QHBoxLayout(cw)
        
        img = cv2.imread(IMAGE_PATH, cv2.IMREAD_UNCHANGED)
        if img is None:
            raise RuntimeError(f"No se pudo cargar la imagen: {IMAGE_PATH}")
        self.static_img = to_bgr_u8(img)
        

    def setImageGeometry(self, img_w, img_h):
        "Debe llamarse cada vez que cambie el tamaño del frame."
        self._img_size = (img_w, img_h)
        self._recalc_scaled_rect()
        


    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._recalc_scaled_rect()

    def _recalc_scaled_rect(self):
        if not self._img_size:
            self._scaled_rect = None
            return
        W, H = self.size().width(), self.size().height()
        w, h = self._img_size
        if w == 0 or h == 0 or W == 0 or H == 0:
            self._scaled_rect = None
            return
        scale = min(W / w, H / h)
        sw, sh = int(w * scale), int(h * scale)
        ox = (W - sw) // 2
        oy = (H - sh) // 2
        self._scaled_rect = QtCore.QRect(ox, oy, sw, sh)
    '''
# ------------------------- Dock de parámetros -------------------------
class ParamsDock(QDockWidget):
    # Señales hacia el worker
    threshold_changed = Signal(float)
    nms_changed = Signal(float)
    model_changed = Signal(str)
    input_size_changed = Signal(int, int)
    backend_changed = Signal(str)
    sourc_changed = Signal(str)
    draw_overlay_changed = Signal(bool)
    
    def __init__(self, parent=None):
        super().__init__("Parámetros", parent)
        self.setObjectName("ParamsDock")
        
        # Main container and layout
        cw = QWidget()
        main_layout = QVBoxLayout(cw)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # ------------------------- Group: Source -------------------------
        gb_source = QGroupBox("Source")
        form_source = QFormLayout(gb_source)
        
        # Video Source
        Sources = {
            "Camara integrada": 0,
            "Camara auxiliar": 1,
            "Test n1": r"Resources\heavy\Test1.mp4",
            "Test n2": r"Resources\heavy\Test2.mp4",
            "Test n3": r"Resources\heavy\Test3.mp4"
        }
        self.ed_source = QComboBox()
        self.ed_source.addItems(list(Sources))
        btn_browseSource = QPushButton("Buscar")
        hb_vid = QHBoxLayout()
        hb_vid.addWidget(self.ed_source)
        hb_vid.addWidget(btn_browseSource)
        
        # Image Source
        self.Img_source = QLineEdit("0")
        btn_browseImagen = QPushButton("Buscar")
        hb_img = QHBoxLayout()
        hb_img.addWidget(self.Img_source)
        hb_img.addWidget(btn_browseImagen)
        
        form_source.addRow("Fuente de video:", hb_vid)
        form_source.addRow("Imagen:", hb_img)
        
        main_layout.addWidget(gb_source)

        # ------------------------- Group: Model -------------------------
        gb_model = QGroupBox("Model")
        form_model = QFormLayout(gb_model)
        
        self.cb_backend = QComboBox()
        self.cb_backend.addItems(["onnx", "torch", "tensorrt"])
        
        self.ed_model = QLineEdit("yolo11n.pt")
        
        self.sp_w = QSpinBox()
        self.sp_w.setRange(64, 4096)
        self.sp_w.setValue(640)
        
        self.sp_h = QSpinBox()
        self.sp_h.setRange(64, 4096)
        self.sp_h.setValue(480)
        
        form_model.addRow("Backend:", self.cb_backend)
        form_model.addRow("Modelo:", self.ed_model)
        form_model.addRow("Input W/H:", self._hbox(self.sp_w, self.sp_h))
        
        main_layout.addWidget(gb_model)

        # ------------------------- Group: Post-Processing -------------------------
        gb_post = QGroupBox("Post-Processing")
        form_post = QFormLayout(gb_post)
        
        self.sp_thr = QDoubleSpinBox()
        self.sp_thr.setRange(0.0, 1.0)
        self.sp_thr.setSingleStep(0.01)
        self.sp_thr.setValue(0.50)
        
        self.sp_nms = QDoubleSpinBox()
        self.sp_nms.setRange(0.0, 1.0)
        self.sp_nms.setSingleStep(0.01)
        self.sp_nms.setValue(0.50)
        
        self.ck_overlay = QCheckBox("Dibujar overlays")
        self.ck_overlay.setChecked(True)
        
        form_post.addRow("Threshold:", self.sp_thr)
        form_post.addRow("NMS IoU:", self.sp_nms)
        form_post.addRow(self.ck_overlay)
        
        main_layout.addWidget(gb_post)
        
        # Add stretch to push everything up
        main_layout.addStretch()

        self.setWidget(cw)

        # Connections
        self.sp_thr.valueChanged.connect(self.threshold_changed)
        self.sp_nms.valueChanged.connect(self.nms_changed)
        self.ck_overlay.toggled.connect(self.draw_overlay_changed)
        self.cb_backend.currentTextChanged.connect(self.backend_changed) 
        self.ed_source.currentTextChanged.connect(self.sourc_changed)
        self.ed_model.editingFinished.connect(lambda: self.model_changed.emit(self.ed_model.text()))
        self.sp_w.valueChanged.connect(lambda _: self.input_size_changed.emit(self.sp_w.value(), self.sp_h.value()))
        self.sp_h.valueChanged.connect(lambda _: self.input_size_changed.emit(self.sp_w.value(), self.sp_h.value()))

        btn_browseSource.clicked.connect(self._browse_source)
        btn_browseImagen.clicked.connect(self._browse_source)

    def _hbox(self, *widgets):
        w = QWidget(); l = QHBoxLayout(w); l.setContentsMargins(0,0,0,0)
        self.logs = deque(maxlen=35)

        self.view = QPlainTextEdit(self)
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(100)  # máximo 200 líneas visibles
        self.setWidget(self.view)

    @Slot(str)
    def log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self.logs.append(line)
        self.view.appendPlainText(line)



# -------------------------------------------------- Dock de Imagen --------------------------------------------------
class ImgView (QDockWidget):
    def __init__(self, parent=None, alignment: Qt.Alignment = Qt.AlignCenter):
        super().__init__("ImgView",parent)
        self.setObjectName("ImgView")
        self.label = QLabel()
        self.label.setAlignment(alignment)
        self.label.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.setWidget(self.label)
        '''
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setText("Sin imagen")
        self._last_size = QSize(0, 0)
        
    @Slot(np.ndarray)
    def set_frame(self, frame_rgb: np.ndarray):
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        img = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pix = QPixmap.fromImage(img)
        # Ajustar a tamaño del label preservando aspecto
        if self.size() != self._last_size:
            self._last_size = self.size()
        self.setPixmap(pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        
        self.setObjectName("ImgDock")
        cw = QWidget(); lay = QHBoxLayout(cw)
        
        img = cv2.imread(IMAGE_PATH, cv2.IMREAD_UNCHANGED)
        if img is None:
            raise RuntimeError(f"No se pudo cargar la imagen: {IMAGE_PATH}")
        self.static_img = to_bgr_u8(img)
        

    def setImageGeometry(self, img_w, img_h):
        "Debe llamarse cada vez que cambie el tamaño del frame."
        self._img_size = (img_w, img_h)
        self._recalc_scaled_rect()
        


    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._recalc_scaled_rect()

    def _recalc_scaled_rect(self):
        if not self._img_size:
            self._scaled_rect = None
            return
        W, H = self.size().width(), self.size().height()
        w, h = self._img_size
        if w == 0 or h == 0 or W == 0 or H == 0:
            self._scaled_rect = None
            return
        scale = min(W / w, H / h)
        sw, sh = int(w * scale), int(h * scale)
        ox = (W - sw) // 2
        oy = (H - sh) // 2
        self._scaled_rect = QtCore.QRect(ox, oy, sw, sh)
    '''
# ------------------------- Dock de parámetros -------------------------
class ParamsDock(QDockWidget):
    # Señales hacia el worker
    threshold_changed = Signal(float)
    nms_changed = Signal(float)
    model_changed = Signal(str)
    input_size_changed = Signal(int, int)
    backend_changed = Signal(str)
    sourc_changed = Signal(str)
    draw_overlay_changed = Signal(bool)
    
    def __init__(self, parent=None):
        super().__init__("Parámetros", parent)
        self.setObjectName("ParamsDock")
        
        # Main container and layout
        cw = QWidget()
        main_layout = QVBoxLayout(cw)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # ------------------------- Group: Source -------------------------
        gb_source = QGroupBox("Source")
        form_source = QFormLayout(gb_source)
        
        # Video Source
        Sources = {
            "Camara integrada": 0,
            "Camara auxiliar": 1,
            "Test n1": r"Resources\heavy\Test1.mp4",
            "Test n2": r"Resources\heavy\Test2.mp4",
            "Test n3": r"Resources\heavy\Test3.mp4"
        }
        self.ed_source = QComboBox()
        self.ed_source.addItems(list(Sources))
        btn_browseSource = QPushButton("Buscar")
        hb_vid = QHBoxLayout()
        hb_vid.addWidget(self.ed_source)
        hb_vid.addWidget(btn_browseSource)
        
        # Image Source
        self.Img_source = QLineEdit("0")
        btn_browseImagen = QPushButton("Buscar")
        hb_img = QHBoxLayout()
        hb_img.addWidget(self.Img_source)
        hb_img.addWidget(btn_browseImagen)
        
        form_source.addRow("Fuente de video:", hb_vid)
        form_source.addRow("Imagen:", hb_img)
        
        main_layout.addWidget(gb_source)

        # ------------------------- Group: Model -------------------------
        gb_model = QGroupBox("Model")
        form_model = QFormLayout(gb_model)
        
        self.cb_backend = QComboBox()
        self.cb_backend.addItems(["onnx", "torch", "tensorrt"])
        
        self.ed_model = QLineEdit("yolo11n.pt")
        
        self.sp_w = QSpinBox()
        self.sp_w.setRange(64, 4096)
        self.sp_w.setValue(640)
        
        self.sp_h = QSpinBox()
        self.sp_h.setRange(64, 4096)
        self.sp_h.setValue(480)
        
        form_model.addRow("Backend:", self.cb_backend)
        form_model.addRow("Modelo:", self.ed_model)
        form_model.addRow("Input W/H:", self._hbox(self.sp_w, self.sp_h))
        
        main_layout.addWidget(gb_model)

        # ------------------------- Group: Post-Processing -------------------------
        gb_post = QGroupBox("Post-Processing")
        form_post = QFormLayout(gb_post)
        
        self.sp_thr = QDoubleSpinBox()
        self.sp_thr.setRange(0.0, 1.0)
        self.sp_thr.setSingleStep(0.01)
        self.sp_thr.setValue(0.50)
        
        self.sp_nms = QDoubleSpinBox()
        self.sp_nms.setRange(0.0, 1.0)
        self.sp_nms.setSingleStep(0.01)
        self.sp_nms.setValue(0.50)
        
        self.ck_overlay = QCheckBox("Dibujar overlays")
        self.ck_overlay.setChecked(True)
        
        form_post.addRow("Threshold:", self.sp_thr)
        form_post.addRow("NMS IoU:", self.sp_nms)
        form_post.addRow(self.ck_overlay)
        
        main_layout.addWidget(gb_post)
        
        # Add stretch to push everything up
        main_layout.addStretch()

        self.setWidget(cw)

        # Connections
        self.sp_thr.valueChanged.connect(self.threshold_changed)
        self.sp_nms.valueChanged.connect(self.nms_changed)
        self.ck_overlay.toggled.connect(self.draw_overlay_changed)
        self.cb_backend.currentTextChanged.connect(self.backend_changed) 
        self.ed_source.currentTextChanged.connect(self.sourc_changed)
        self.ed_model.editingFinished.connect(lambda: self.model_changed.emit(self.ed_model.text()))
        self.sp_w.valueChanged.connect(lambda _: self.input_size_changed.emit(self.sp_w.value(), self.sp_h.value()))
        self.sp_h.valueChanged.connect(lambda _: self.input_size_changed.emit(self.sp_w.value(), self.sp_h.value()))

        btn_browseSource.clicked.connect(self._browse_source)
        btn_browseImagen.clicked.connect(self._browse_source)

    def _hbox(self, *widgets):
        w = QWidget(); l = QHBoxLayout(w); l.setContentsMargins(0,0,0,0)
        for x in widgets: l.addWidget(x)
        return w

    def _browse_source(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir video", "", "Video Files (*.mp4 *.avi *.mkv);;All Files (*)")
        if path:
            if self.ed_source.findText(path) == -1:
                self.ed_source.addItem(path)
            self.ed_source.setCurrentText(path)
            self.sourc_changed.emit(path)