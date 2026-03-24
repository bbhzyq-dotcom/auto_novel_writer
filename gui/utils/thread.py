from PyQt5.QtCore import QThread, pyqtSignal


class Worker(QThread):
    finished = pyqtSignal()
    error = pyqtSignal(str)
    progress = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._result = None
        self._exc_info = None

    def run_with_callback(self, func, *args, **kwargs):
        try:
            self._result = func(*args, **kwargs)
        except Exception as e:
            self._exc_info = e
        finally:
            self.finished.emit()

    @property
    def result(self):
        return self._result

    @property
    def exception(self):
        return self._exc_info


def run_in_thread(func):
    def wrapper(*args, **kwargs):
        worker = Worker()
        worker.run_with_callback(func, *args, **kwargs)
        return worker
    return wrapper
