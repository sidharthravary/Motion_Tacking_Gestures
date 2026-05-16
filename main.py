import sys
from PyQt6.QtWidgets import QApplication
from ui.renderer import MainRenderer

def main():
    app = QApplication(sys.argv)
    
    # Modern standard font for the whole app
    font = app.font()
    font.setFamily("Inter")
    app.setFont(font)
    
    window = MainRenderer()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
