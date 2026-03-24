import sys
from pathlib import Path
from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout,
    QDockWidget, QTextEdit, QMenuBar, QMenu, QAction,
    QStatusBar, QMessageBox, QFileDialog, QApplication
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon


class LogPanel(QDockWidget):
    def __init__(self, parent=None):
        super().__init__("日志", parent)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.setWidget(self.log_text)
        self.setFeatures(QDockWidget.DockWidgetFloatable | QDockWidget.DockWidgetClosable)

    def append(self, message: str, level: str = "INFO"):
        prefix = {
            "INFO": "[INFO]",
            "WARNING": "[WARNING]",
            "ERROR": "[ERROR]",
            "SUCCESS": "[SUCCESS]"
        }.get(level, "[INFO]")
        self.log_text.append(f"{prefix} {message}")
        self.log_text.ensureCursorVisible()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("自动长篇小说写作系统")
        self.setGeometry(100, 100, 1200, 800)

        self._create_menu_bar()
        self._create_central_widget()
        self._create_status_bar()
        self._create_log_panel()

        self.log_panel = self.findChild(LogPanel)

    def _create_menu_bar(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件")

        new_project_action = QAction("新建项目", self)
        new_project_action.setShortcut("Ctrl+N")
        new_project_action.triggered.connect(self.on_new_project)
        file_menu.addAction(new_project_action)

        import_action = QAction("导入配置", self)
        import_action.triggered.connect(self.on_import_config)
        file_menu.addAction(import_action)

        export_action = QAction("导出配置", self)
        export_action.triggered.connect(self.on_export_config)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        help_menu = menubar.addMenu("帮助")

        about_action = QAction("关于", self)
        about_action.triggered.connect(self.on_about)
        help_menu.addAction(about_action)

    def _create_central_widget(self):
        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(QWidget(), "项目")
        self.tab_widget.addTab(QWidget(), "写作")
        self.tab_widget.addTab(QWidget(), "设置")
        self.setCentralWidget(self.tab_widget)

    def _create_status_bar(self):
        self.statusBar().showMessage("就绪")

    def _create_log_panel(self):
        self.log_panel = LogPanel(self)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.log_panel)

    def set_project_tab(self, widget):
        self.tab_widget.removeTab(0)
        self.tab_widget.insertTab(0, widget, "项目")

    def set_writing_tab(self, widget):
        if self.tab_widget.count() > 1:
            self.tab_widget.removeTab(1)
        self.tab_widget.insertTab(1, widget, "写作")

    def set_settings_tab(self, widget):
        self.tab_widget.removeTab(2)
        self.tab_widget.addTab(widget, "设置")

    def log(self, message: str, level: str = "INFO"):
        self.log_panel.append(message, level)

    def set_status(self, message: str):
        self.statusBar().showMessage(message)

    def on_new_project(self):
        pass

    def on_import_config(self):
        path, _ = QFileDialog.getOpenFileName(self, "导入配置", "", "JSON Files (*.json)")
        if path:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                from gui.config import config_manager
                config_manager.import_config(content)
                QMessageBox.information(self, "成功", "配置导入成功")
                self.log("配置导入成功", "SUCCESS")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"配置导入失败: {e}")
                self.log(f"配置导入失败: {e}", "ERROR")

    def on_export_config(self):
        path, _ = QFileDialog.getSaveFileName(self, "导出配置", "", "JSON Files (*.json)")
        if path:
            try:
                from gui.config import config_manager
                content = config_manager.export_config()
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                QMessageBox.information(self, "成功", "配置导出成功")
                self.log("配置导出成功", "SUCCESS")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"配置导出失败: {e}")
                self.log(f"配置导出失败: {e}", "ERROR")

    def on_about(self):
        QMessageBox.about(self, "关于", "自动长篇小说写作系统 v1.0\n\n多智能体协作的AI小说创作引擎")

    def closeEvent(self, event):
        reply = QMessageBox.question(self, "确认", "确定要退出吗？", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
