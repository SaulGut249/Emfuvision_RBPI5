import numpy as np

class SimpleTracker:
    """
    Tracker muy simple basado en IoU:
    - Mantiene una lista de tracks con id y bbox.
    - Asigna cada detección al track con mayor IoU (si > iou_thr).
    - Crea tracks nuevos para detecciones no emparejadas.
    - Elimina tracks que no han sido vistos en 'max_age' frames.
    """

    def __init__(self, iou_thr: float = 0.3, max_age: int = 30):
        self.iou_thr = iou_thr
        self.max_age = max_age
        self.next_id = 0
        self.tracks = []  # cada track: {"id": int, "bbox": [x1,y1,x2,y2], "age": int}

    @staticmethod
    def _iou(boxA, boxB) -> float:
        #Determinar puntos de interseccion para area de interseccion
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])

        interW = max(0, xB - xA)
        interH = max(0, yB - yA)
        interArea = interW * interH
        if interArea <= 0:
            return 0.0

        areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
        areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
        union = areaA + areaB - interArea
        if union <= 0:
            return 0.0

        return interArea / union

    def update(self, detections: list[dict]) -> list[dict]:
        """
        detections: lista de dicts con al menos "bbox": [x1,y1,x2,y2]
        Devuelve la misma lista, añadiendo "track_id" a cada dict.
        """
        if len(detections) == 0:
            # en un frame sin detecciones, solo envejecemos tracks
            for t in self.tracks:
                t["age"] += 1
            # limpiar viejos
            self.tracks = [t for t in self.tracks if t["age"] <= self.max_age]
            return detections

        det_boxes = [d["bbox"] for d in detections]
        # matriz IoU [num_tracks, num_dets]
        iou_mat = np.zeros((len(self.tracks), len(det_boxes)), dtype=np.float32)
        for ti, tr in enumerate(self.tracks):
            for di, db in enumerate(det_boxes):
                iou_mat[ti, di] = self._iou(tr["bbox"], db)

        # asignación greedy simple (no Hungarian para mantenerlo fácil)
        assigned_dets = set()
        assigned_tracks = set()

        # buscamos el mejor emparejamiento track-det por IoU
        if len(self.tracks) > 0:
            flat_indices = np.argsort(iou_mat, axis=None)[::-1]  # de mayor a menor IoU
            for idx in flat_indices:
                ti = idx // iou_mat.shape[1]
                di = idx % iou_mat.shape[1]
                if iou_mat[ti, di] < self.iou_thr:
                    break
                if ti in assigned_tracks or di in assigned_dets:
                    continue
                # emparejamos track ti con detección di
                assigned_tracks.add(ti)
                assigned_dets.add(di)
                # actualizamos track
                self.tracks[ti]["bbox"] = det_boxes[di]
                self.tracks[ti]["age"] = 0
                # anotamos track_id en la detección
                detections[di]["track_id"] = self.tracks[ti]["id"]

        # detecciones no asignadas → nuevos tracks
        for di, db in enumerate(det_boxes):
            if di in assigned_dets:
                continue
            new_id = self.next_id
            self.next_id += 1
            self.tracks.append({
                "id": new_id,
                "bbox": db,
                "age": 0,
            })
            detections[di]["track_id"] = new_id

        # tracks no asignados → envejecen
        for ti, tr in enumerate(self.tracks):
            if ti not in assigned_tracks:
                tr["age"] += 1

        # eliminamos tracks viejos
        self.tracks = [t for t in self.tracks if t["age"] <= self.max_age]

        return detections
