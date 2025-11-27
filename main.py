import sys
#from modules.UI.frame import QtWidgets,VideoPolyWidget
from PySide6.QtWidgets import QApplication
from modules.UI import MainWindow

app = QApplication(sys.argv)
win = MainWindow()
win.show()
sys.exit(app.exec())