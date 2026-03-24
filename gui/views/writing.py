from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QProgressBar, QListWidget, QListWidgetItem,
    QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QScrollArea, QGroupBox, QTabWidget
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread


class WritingView(QWidget):
    def __init__(self, project_controller, writing_controller, parent=None):
        super().__init__(parent)
        self.project_controller = project_controller
        self.writing_controller = writing_controller
        self.current_project_id = None
        self.worker_thread = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        self.project_label = QLabel("<h2>未选择项目</h2>")
        layout.addWidget(self.project_label)

        self.progress_group = QGroupBox("写作进度")
        progress_layout = QVBoxLayout()

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("状态: 空闲")
        progress_layout.addWidget(self.status_label)

        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始写作")
        self.start_btn.clicked.connect(self._on_start)
        self.pause_btn = QPushButton("暂停")
        self.pause_btn.clicked.connect(self._on_pause)
        self.pause_btn.setEnabled(False)
        self.stop_btn = QPushButton("停止")
        self.stop_btn.clicked.connect(self._on_stop)
        self.stop_btn.setEnabled(False)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.pause_btn)
        btn_layout.addWidget(self.stop_btn)
        progress_layout.addLayout(btn_layout)

        self.progress_group.setLayout(progress_layout)
        layout.addWidget(self.progress_group)

        tabs = QTabWidget()

        self.chapters_tab = QWidget()
        chapters_layout = QHBoxLayout(self.chapters_tab)

        self.chapter_list = QListWidget()
        self.chapter_list.itemClicked.connect(self._on_chapter_selected)
        chapters_layout.addWidget(self.chapter_list, 1)

        self.chapter_content = QTextEdit()
        self.chapter_content.setReadOnly(True)
        chapters_layout.addWidget(self.chapter_content, 2)

        tabs.addTab(self.chapters_tab, "章节内容")

        self.reviews_tab = QWidget()
        reviews_layout = QVBoxLayout(self.reviews_tab)

        self.review_table = QTableWidget()
        self.review_table.setColumnCount(5)
        self.review_table.setHorizontalHeaderLabels(["章节", "风格", "逻辑", "细节", "综合"])
        self.review_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        reviews_layout.addWidget(self.review_table)

        tabs.addTab(self.reviews_tab, "审稿历史")

        layout.addWidget(tabs)

    def load_project(self, project_id: str):
        self.current_project_id = project_id
        project = self.project_controller.load_project(project_id)
        if not project:
            return

        self.project_label.setText(f"<h2>{project.title}</h2>")
        self._refresh_chapter_list()
        self._refresh_review_table()

    def _refresh_chapter_list(self):
        self.chapter_list.clear()
        if not self.current_project_id:
            return

        project = self.project_controller.load_project(self.current_project_id)
        if not project:
            return

        for ch in project.chapters:
            status_icon = {"draft": "[草稿]", "reviewing": "[审稿中]", "finalized": "[定稿]"}.get(ch.status, "")
            item = QListWidgetItem(f"{ch.title} {status_icon} (v{ch.version})")
            item.setData(Qt.UserRole, ch.number)
            self.chapter_list.addItem(item)

    def _refresh_review_table(self):
        self.review_table.setRowCount(0)
        if not self.current_project_id:
            return

        project = self.project_controller.load_project(self.current_project_id)
        if not project:
            return

        for ch in project.chapters:
            if ch.score > 0:
                row = self.review_table.rowCount()
                self.review_table.insertRow(row)
                self.review_table.setItem(row, 0, QTableWidgetItem(ch.title))
                self.review_table.setItem(row, 1, QTableWidgetItem(f"{ch.scores.get('style', 0):.1f}"))
                self.review_table.setItem(row, 2, QTableWidgetItem(f"{ch.scores.get('logic', 0):.1f}"))
                self.review_table.setItem(row, 3, QTableWidgetItem(f"{ch.scores.get('detail', 0):.1f}"))
                self.review_table.setItem(row, 4, QTableWidgetItem(f"{ch.score:.1f}"))

    def _on_chapter_selected(self, item):
        chapter_num = item.data(Qt.UserRole)
        if not self.current_project_id:
            return

        project = self.project_controller.load_project(self.current_project_id)
        if not project:
            return

        for ch in project.chapters:
            if ch.number == chapter_num:
                self.chapter_content.setText(
                    f"<h3>{ch.title}</h3>"
                    f"<p><b>版本:</b> {ch.version} | <b>字数:</b> {ch.word_count} | <b>评分:</b> {ch.score:.1f}</p>"
                    f"<hr>"
                    f"<p>{ch.content}</p>"
                )
                break

    def _on_start(self):
        if not self.current_project_id:
            QMessageBox.warning(self, "错误", "请先选择一个项目")
            return

        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)

        self.writing_controller.progress_callback = self._on_progress
        self.writing_controller.error_callback = self._on_error

        self.worker_thread = QThread()
        self.worker_thread.run = lambda: self._run_async()
        self.worker_thread.start()

    def _run_async(self):
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                self.writing_controller.start_writing(self.current_project_id)
            )
        finally:
            loop.close()
        self._on_writing_finished()

    def _on_progress(self, message: str):
        self.status_label.setText(f"状态: {message}")

    def _on_error(self, message: str):
        QMessageBox.warning(self, "错误", message)

    def _on_writing_finished(self):
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self._refresh_chapter_list()
        self._refresh_review_table()

    def _on_pause(self):
        if self.pause_btn.text() == "暂停":
            self.writing_controller.pause()
            self.pause_btn.setText("继续")
        else:
            self.writing_controller.resume()
            self.pause_btn.setText("暂停")

    def _on_stop(self):
        self.writing_controller.stop()
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.quit()
            self.worker_thread.wait()
