import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "agents"))

import asyncio
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QMessageBox
from PyQt5.QtCore import Qt

from gui.main_window import MainWindow, LogPanel
from gui.config import config_manager
from gui.controllers.project import ProjectController
from gui.controllers.writing import WritingController
from gui.views.project import ProjectView
from gui.views.writing import WritingView
from gui.views.settings import SettingsView


class AutoNovelWriterApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("自动长篇小说写作系统")
        self.setGeometry(100, 100, 1200, 800)

        self.project_controller = ProjectController()
        self.writing_controller = WritingController(
            self.project_controller,
            progress_callback=self.on_progress,
            error_callback=self.on_error
        )

        self._create_menu_bar()
        self._create_central_widget()
        self._create_log_panel()
        self._create_status_bar()

        self.log("应用程序已启动", "SUCCESS")

    def _create_menu_bar(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件")

        new_project_action = self.createAction("新建项目", self.on_new_project, "Ctrl+N")
        import_project_action = self.createAction("导入项目", self.on_import_project)
        export_project_action = self.createAction("导出项目", self.on_export_project)
        import_action = self.createAction("导入配置", self.on_import_config)
        export_action = self.createAction("导出配置", self.on_export_config)
        exit_action = self.createAction("退出", self.close, "Ctrl+Q")

        file_menu.addAction(new_project_action)
        file_menu.addAction(import_project_action)
        file_menu.addAction(export_project_action)
        file_menu.addSeparator()
        file_menu.addAction(import_action)
        file_menu.addAction(export_action)
        file_menu.addSeparator()
        file_menu.addAction(exit_action)

        help_menu = menubar.addMenu("帮助")
        about_action = self.createAction("关于", self.on_about)
        help_menu.addAction(about_action)

    def createAction(self, text, slot, shortcut=None):
        from PyQt5.QtWidgets import QAction
        action = QAction(text, self)
        action.triggered.connect(slot)
        if shortcut:
            action.setShortcut(shortcut)
        return action

    def _create_central_widget(self):
        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)

        self.project_view = ProjectView(self.project_controller)
        self.project_view.list_widget.project_selected.connect(self._on_project_selected)

        self.writing_view = WritingView(self.project_controller, self.writing_controller)

        self.settings_view = SettingsView(config_manager)

        self.tab_widget.addTab(self.project_view, "项目")
        self.tab_widget.addTab(self.writing_view, "写作")
        self.tab_widget.addTab(self.settings_view, "设置")

    def _create_log_panel(self):
        self.log_panel = LogPanel(self)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.log_panel)

    def _create_status_bar(self):
        self.statusBar().showMessage("就绪")

    def log(self, message: str, level: str = "INFO"):
        self.log_panel.append(message, level)

    def set_status(self, message: str):
        self.statusBar().showMessage(message)

    def _on_project_selected(self, project_id: str):
        self.tab_widget.setCurrentIndex(1)
        self.writing_view.load_project(project_id)
        self.settings_view.rag_widget.load_project(project_id)

    def on_new_project(self):
        from gui.views.project import NewProjectDialog
        dialog = NewProjectDialog(self)
        if dialog.exec_():
            data = dialog.get_data()
            if not data["title"]:
                QMessageBox.warning(self, "错误", "请输入小说标题")
                return
            if not data["chapters"]:
                QMessageBox.warning(self, "错误", "请输入章节大纲")
                return
            try:
                self.project_controller.create_project(**data)
                self.project_view.list_widget.refresh()
                self.log(f"创建项目: {data['title']}", "SUCCESS")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"创建项目失败: {e}")
                self.log(f"创建项目失败: {e}", "ERROR")

    def on_import_config(self):
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(self, "导入配置", "", "JSON Files (*.json)")
        if path:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                config_manager.import_config(content)
                QMessageBox.information(self, "成功", "配置导入成功")
                self.log("配置导入成功", "SUCCESS")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"配置导入失败: {e}")
                self.log(f"配置导入失败: {e}", "ERROR")

    def on_export_config(self):
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, "导出配置", "", "JSON Files (*.json)")
        if path:
            try:
                content = config_manager.export_config()
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                QMessageBox.information(self, "成功", "配置导出成功")
                self.log("配置导出成功", "SUCCESS")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"配置导出失败: {e}")
                self.log(f"配置导出失败: {e}", "ERROR")

    def on_import_project(self):
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(self, "导入项目", "", "JSON Files (*.json)")
        if path:
            try:
                project = self.project_controller.import_project(path)
                if project:
                    self.project_view.list_widget.refresh()
                    QMessageBox.information(self, "成功", f"项目 '{project.title}' 导入成功")
                    self.log(f"导入项目: {project.title}", "SUCCESS")
                else:
                    QMessageBox.warning(self, "错误", "项目导入失败")
                    self.log("项目导入失败", "ERROR")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"项目导入失败: {e}")
                self.log(f"项目导入失败: {e}", "ERROR")

    def on_export_project(self):
        from PyQt5.QtWidgets import QFileDialog
        project = self.project_controller.load_project(
            self.project_view.detail_widget.current_project_id
        ) if hasattr(self.project_view.detail_widget, 'current_project_id') else None

        if not project:
            QMessageBox.warning(self, "错误", "请先选择一个项目")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "导出项目", f"{project.title}.json", "JSON Files (*.json)"
        )
        if path:
            try:
                if self.project_controller.export_project(project.id, path):
                    QMessageBox.information(self, "成功", "项目导出成功")
                    self.log(f"导出项目: {project.title}", "SUCCESS")
                else:
                    QMessageBox.warning(self, "错误", "项目导出失败")
                    self.log("项目导出失败", "ERROR")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"项目导出失败: {e}")
                self.log(f"项目导出失败: {e}", "ERROR")

    def on_about(self):
        QMessageBox.about(self, "关于",
                          "自动长篇小说写作系统 v1.0\n\n"
                          "多智能体协作的AI小说创作引擎\n\n"
                          "支持的AI平台: OpenAI, Anthropic, Azure, Ollama, Custom API")

    def on_progress(self, message: str):
        self.log(message, "INFO")
        self.set_status(message)

    def on_error(self, message: str):
        self.log(message, "ERROR")
        QMessageBox.warning(self, "错误", message)

    def closeEvent(self, event):
        reply = QMessageBox.question(self, "确认", "确定要退出吗？",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.writing_controller.stop()
            event.accept()
        else:
            event.ignore()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = AutoNovelWriterApp()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
