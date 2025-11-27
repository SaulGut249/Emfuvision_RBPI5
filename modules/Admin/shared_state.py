# shared_state.py
from threading import Lock
import numpy as np

class SharedMask:
    def __init__(self):
        self.mask: np.ndarray | None = None
        self.lock = Lock()

shared_mask = SharedMask()