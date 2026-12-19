import os
import sys

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
try:
    import open3d  # noqa: F401
except (Exception, SystemExit):
    pass

from PyQt5.QtWidgets import QApplication
from gui.main_window import BlenderAIStudioWindow


def main():
    app = QApplication(sys.argv)
    window = BlenderAIStudioWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
