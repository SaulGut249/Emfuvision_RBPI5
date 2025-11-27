import numpy as np
import time

def run_inference_Y(self, frame_rgb: np.ndarray):
    dets = []

    for r in self.model.track(
        conf=self.threshold,
        iou=self.nms_iou,
        source=frame_rgb,
        persist=True,
        classes=[0],
        stream=True,
        visualize=False,
        max_det=100,
        augment=False,
        verbose=False,
        ):
        b = r.boxes
        if b is None or len(b) == 0:
            continue
        names = r.names
        
        boxes = b.xyxy.cpu().numpy().astype(np.int32)     # [N, 4]
        clas  = b.cls .cpu().numpy().astype(np.int64)     # [N]
        conf  = b.conf.cpu().numpy().astype(np.float32)   # [N]
        if b.id is not None: ids = b.id.cpu().numpy().astype(np.int64)     # [N]
        else: ids = np.full(len(boxes), -1, dtype=np.int64)
        # Unimos todo: [x1, y1, x2, y2, conf, cls, id]
        combo = np.column_stack([boxes, conf, clas, ids])

        for x1, y1, x2, y2, p, c, ids in combo:
            c = int(c)
            ids = int(ids)
            dets.append({
                "track_id": ids,
                "cls_id": c,
                "cls": names[c],
                "conf": float(p),
                "bbox": [int(x1), int(y1), int(x2), int(y2)]
            })


    n_det = len(dets)
    return dets, n_det
