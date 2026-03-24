from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QStackedWidget, QLabel, QPushButton, QDialog, QFormLayout,
    QLineEdit, QTextEdit, QMessageBox, QScrollArea, QGroupBox,
    QSpinBox, QCheckBox
)
from PyQt5.QtCore import Qt, pyqtSignal


class NewProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("新建项目")
        self.setModal(True)
        self.resize(500, 600)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        form = QFormLayout()

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("请输入小说标题")
        form.addRow("标题:", self.title_input)

        self.synopsis_input = QTextEdit()
        self.synopsis_input.setPlaceholderText("请输入故事简介")
        self.synopsis_input.setMaximumHeight(100)
        form.addRow("简介:", self.synopsis_input)

        self.outline_input = QTextEdit()
        self.outline_input.setPlaceholderText("请输入章节大纲\n格式: 章节名|简介\n例如:\n第一章 觉醒|主角在实验室醒来...\n第二章 逃离|发现真相后决定逃离...")
        self.outline_input.setMinimumHeight(200)
        form.addRow("大纲:", self.outline_input)

        self.total_words_input = QSpinBox()
        self.total_words_input.setRange(10000, 10000000)
        self.total_words_input.setSingleStep(10000)
        self.total_words_input.setValue(200000)
        form.addRow("目标字数:", self.total_words_input)

        self.words_per_chapter_input = QSpinBox()
        self.words_per_chapter_input.setRange(1000, 10000)
        self.words_per_chapter_input.setSingleStep(500)
        self.words_per_chapter_input.setValue(4000)
        form.addRow("每章字数:", self.words_per_chapter_input)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.create_btn = QPushButton("创建")
        self.create_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(self.create_btn)
        buttons.addWidget(cancel_btn)
        layout.addLayout(buttons)

    def get_data(self):
        chapters = []
        for line in self.outline_input.toPlainText().strip().split('\n'):
            if line.strip():
                parts = line.split('|')
                title = parts[0].strip()
                summary = parts[1].strip() if len(parts) > 1 else ""
                chapters.append({"title": title, "summary": summary})

        return {
            "title": self.title_input.text().strip(),
            "synopsis": self.synopsis_input.toPlainText().strip(),
            "chapters": chapters,
            "total_words": self.total_words_input.value(),
            "words_per_chapter": self.words_per_chapter_input.value()
        }


class ProjectListWidget(QWidget):
    project_selected = pyqtSignal(str)

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self._init_ui()
        self.refresh()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self.list_widget)

        buttons = QHBoxLayout()
        self.new_btn = QPushButton("新建项目")
        self.new_btn.clicked.connect(self._on_new_project)
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.refresh)
        buttons.addWidget(self.new_btn)
        buttons.addWidget(self.refresh_btn)
        layout.addLayout(buttons)

    def refresh(self):
        self.list_widget.clear()
        projects = self.controller.load_projects()
        for project in projects:
            item = QListWidgetItem()
            item.setText(f"{project.title}\n状态: {project.status} | 章节: {len(project.chapters)}")
            item.setData(Qt.UserRole, project.id)
            self.list_widget.addItem(item)

    def _on_item_clicked(self, item):
        project_id = item.data(Qt.UserRole)
        self.project_selected.emit(project_id)

    def _on_new_project(self):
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
                self.controller.create_project(**data)
                self.refresh()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"创建项目失败: {e}")


class ProjectDetailWidget(QWidget):
    open_writing = pyqtSignal(str)

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.current_project_id = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        self.info_label = QLabel()
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)

        self.outline_label = QLabel("大纲:")
        self.outline_label.setWordWrap(True)
        layout.addWidget(self.outline_label)

        self.chapters_label = QLabel("章节列表:")
        layout.addWidget(self.chapters_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.chapters_widget = QWidget()
        self.chapters_layout = QVBoxLayout(self.chapters_widget)
        scroll.setWidget(self.chapters_widget)
        layout.addWidget(scroll)

        buttons = QHBoxLayout()
        self.start_btn = QPushButton("开始写作")
        self.start_btn.clicked.connect(self._on_start_writing)
        self.export_btn = QPushButton("导出小说")
        self.export_btn.clicked.connect(self._on_export)
        self.delete_btn = QPushButton("删除项目")
        self.delete_btn.clicked.connect(self._on_delete)
        buttons.addWidget(self.start_btn)
        buttons.addWidget(self.export_btn)
        buttons.addWidget(self.delete_btn)
        layout.addLayout(buttons)

    def load_project(self, project_id: str):
        self.current_project_id = project_id
        project = self.controller.load_project(project_id)
        if not project:
            return

        self.info_label.setText(
            f"<h2>{project.title}</h2>"
            f"<p><b>简介:</b> {project.outline.synopsis}</p>"
            f"<p><b>状态:</b> {project.status}</p>"
            f"<p><b>目标字数:</b> {project.total_words_target}</p>"
        )

        outline_text = "<b>大纲:</b><br>" + "<br>".join([
            f"{i+1}. {ch.title}: {ch.summary}"
            for i, ch in enumerate(project.outline.chapters)
        ])
        self.outline_label.setText(outline_text)

        for i in reversed(range(self.chapters_layout.count())):
            widget = self.chapters_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()

        for ch in project.chapters:
            status_color = {"draft": "gray", "reviewing": "orange", "finalized": "green"}.get(ch.status, "gray")
            ch_label = QLabel(
                f"<b>第{ch.number}章 {ch.title}</b> | "
                f"字数: {ch.word_count} | "
                f"状态: <font color='{status_color}'>{ch.status}</font> | "
                f"评分: {ch.score:.1f}"
            )
            self.chapters_layout.addWidget(ch_label)

        self.chapters_layout.addStretch()

    def _on_start_writing(self):
        if self.current_project_id:
            self.open_writing.emit(self.current_project_id)

    def _on_export(self):
        if not self.current_project_id:
            return
        from PyQt5.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, "导出小说", "", "Text Files (*.txt)")
        if path:
            try:
                content = self.controller.export_novel(self.current_project_id)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                QMessageBox.information(self, "成功", "导出成功")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"导出失败: {e}")

    def _on_delete(self):
        if not self.current_project_id:
            return
        reply = QMessageBox.question(self, "确认", "确定要删除此项目吗？此操作不可恢复！",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.controller.delete_project(self.current_project_id)
            self.current_project_id = None
            self.info_label.clear()
            self.outline_label.clear()
            for i in reversed(range(self.chapters_layout.count())):
                widget = self.chapters_layout.itemAt(i).widget()
                if widget:
                    widget.deleteLater()


class ProjectView(QWidget):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)

        self.list_widget = ProjectListWidget(self.controller)
        self.list_widget.project_selected.connect(self._on_project_selected)
        layout.addWidget(self.list_widget, 1)

        self.detail_widget = ProjectDetailWidget(self.controller)
        self.detail_widget.open_writing.connect(self._on_open_writing)
        layout.addWidget(self.detail_widget, 2)

    def _on_project_selected(self, project_id: str):
        self.detail_widget.load_project(project_id)

    def _on_open_writing(self, project_id: str):
        pass
