import sys
import os
import time
from PySide6.QtCore import QCoreApplication

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from modules.Cap.capture_worker import MediaWorker

def verify_windows_capture():
    app = QCoreApplication(sys.argv)
    
    print("Initializing MediaWorker...")
    worker = MediaWorker(source=0)
    
    print(f"Is Linux: {worker.is_linux}")
    if worker.is_linux:
        print("ERROR: Should not be Linux on this machine (assuming Windows test)")
        return

    print("Opening capture...")
    if worker.open_capture():
        print("Capture opened successfully.")
        
        # Simulate one run iteration
        if worker.cap.isOpened():
            ret, frame = worker.cap.read()
            if ret:
                print(f"Frame captured successfully. Shape: {frame.shape}")
            else:
                print("Failed to capture frame.")
        
        worker.cap.release()
        print("Capture released.")
    else:
        print("Failed to open capture.")

if __name__ == "__main__":
    verify_windows_capture()
