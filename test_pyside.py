import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget
from PySide6.QtCore import __version__ as qt_version

print(f"Qt version: {qt_version}")

app = QApplication(sys.argv)

ventana = QMainWindow()
ventana.setWindowTitle("Track Collector - Prueba")
ventana.resize(400, 200)

central = QWidget()
layout = QVBoxLayout(central)
layout.addWidget(QLabel("Si ves esto, PySide6 funciona correctamente."))
ventana.setCentralWidget(central)

ventana.show()

print("Ventana creada y mostrada correctamente.")
print("Cierra la ventana para terminar.")

sys.exit(app.exec())