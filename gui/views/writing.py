from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QProgressBar, QListWidget, QListWidgetItem,
    QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QScrollArea, QGroupBox, QTabWidget, QComboBox, QSpinBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread

from .dialogs import LoopControlPanel, StageConfirmDialog


class WritingView(QWidget):
    def __init__(self, project_controller, writing_controller, parent=None):
        super().__init__(parent)
        self.project_controller = project_controller
        self.writing_controller = writing_controller
        self.current_project_id = None
        self.current_mode = "manual"
        self.current_auto_count = 1
        self.worker_thread = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        self.project_label = QLabel("<h2>未选择项目</h2>")
        layout.addWidget(self.project_label)

        self.loop_control_panel = LoopControlPanel()
        self.loop_control_panel.start_write_requested.connect(self._on_start_write)
        layout.addWidget(self.loop_control_panel)

        self.progress_group = QGroupBox("写作进度")
        progress_layout = QVBoxLayout()

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("状态: 空闲")
        progress_layout.addWidget(self.status_label)

        self.stage_label = QLabel("阶段: -")
        progress_layout.addWidget(self.stage_label)

        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始写作")
        self.start_btn.clicked.connect(self._on_show_control_panel)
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

        chapter_detail_layout = QVBoxLayout()
        self.chapter_content = QTextEdit()
        self.chapter_content.setReadOnly(True)
        chapter_detail_layout.addWidget(QLabel("<b>章节内容:</b>"))
        chapter_detail_layout.addWidget(self.chapter_content)

        self.version_label = QLabel("版本选择: 当前版本")
        chapter_detail_layout.addWidget(self.version_label)

        chapters_layout.addLayout(chapter_detail_layout, 2)

        tabs.addTab(self.chapters_tab, "章节内容")

        self.reviews_tab = QWidget()
        reviews_layout = QVBoxLayout(self.reviews_tab)

        self.review_table = QTableWidget()
        self.review_table.setColumnCount(7)
        self.review_table.setHorizontalHeaderLabels(["章节", "版本", "风格", "逻辑", "细节", "综合", "状态"])
        self.review_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.review_table.cellClicked.connect(self._on_review_cell_clicked)
        reviews_layout.addWidget(self.review_table)

        self.feedback_label = QLabel("点击审稿记录查看修改意见")
        self.feedback_label.setWordWrap(True)
        reviews_layout.addWidget(self.feedback_label)

        tabs.addTab(self.reviews_tab, "审稿历史")

        layout.addWidget(tabs)

    def _on_show_control_panel(self):
        if not self.current_project_id:
            QMessageBox.warning(self, "错误", "请先选择一个项目")
            return
        self.loop_control_panel.show()

    def _on_start_write(self, mode, auto_count, auto_complete=False):
        self.current_mode = mode
        self.current_auto_count = auto_count
        self.current_auto_complete = auto_complete
        self._on_start()

    def load_project(self, project_id: str):
        self.current_project_id = project_id
        project = self.project_controller.load_project(project_id)
        if not project:
            return

        self.project_label.setText(f"<h2>{project.title}</h2>")
        self._refresh_chapter_list()
        self._refresh_review_table()

        if project.loop_config:
            if project.loop_config.batch_size:
                self.loop_control_panel.loop_count_spin.setValue(project.loop_config.batch_size)
            if project.loop_config.mode == "auto":
                self.loop_control_panel.auto_radio.setChecked(True)
            else:
                self.loop_control_panel.manual_radio.setChecked(True)

            if project.loop_config.current_stage and project.loop_config.current_stage != "idle":
                stage_text = {"writing": "写作", "review": "审稿", "memorizing": "记忆"}.get(project.loop_config.current_stage, "-")
                self.stage_label.setText(f"阶段: {stage_text} (上次中断于第{project.loop_config.current_loop}轮)")
                self.status_label.setText(f"状态: 已恢复 (点击开始继续)")

                completed = len([ch for ch in project.chapters if ch.status == "finalized"])
                total = len(project.outline.chapters)
                if total > 0:
                    percentage = int(completed / total * 100)
                    self.progress_bar.setValue(percentage)
                    self.progress_bar.setFormat(f"{percentage}% ({completed}/{total}) [已暂停]")

    def _refresh_chapter_list(self):
        self.chapter_list.clear()
        if not self.current_project_id:
            return

        project = self.project_controller.load_project(self.current_project_id)
        if not project:
            return

        for ch in project.chapters:
            history_count = len(ch.version_history) if ch.version_history else 0
            status_icon = {"draft": "[草稿]", "reviewing": "[审稿中]", "finalized": "[定稿]"}.get(ch.status, "")
            history_info = f" (共{history_count + 1}个版本)" if history_count > 0 else ""
            item = QListWidgetItem(f"{ch.title} {status_icon} (v{ch.version}){history_info}")
            item.setData(Qt.UserRole, ch.number)
            self.chapter_list.addItem(item)

    def _refresh_review_table(self):
        self.review_table.setRowCount(0)
        self.review_table_data = []
        if not self.current_project_id:
            return

        project = self.project_controller.load_project(self.current_project_id)
        if not project:
            return

        for ch in project.chapters:
            if ch.score > 0 or ch.status == "finalized":
                row = self.review_table.rowCount()
                self.review_table.insertRow(row)
                status_text = {"draft": "草稿", "reviewing": "审稿中", "finalized": "定稿"}.get(ch.status, "")
                self.review_table.setItem(row, 0, QTableWidgetItem(ch.title))
                self.review_table.setItem(row, 1, QTableWidgetItem(f"v{ch.version}"))
                self.review_table.setItem(row, 2, QTableWidgetItem(f"{ch.scores.get('style', 0):.1f}"))
                self.review_table.setItem(row, 3, QTableWidgetItem(f"{ch.scores.get('logic', 0):.1f}"))
                self.review_table.setItem(row, 4, QTableWidgetItem(f"{ch.scores.get('detail', 0):.1f}"))
                self.review_table.setItem(row, 5, QTableWidgetItem(f"{ch.score:.1f}"))
                self.review_table.setItem(row, 6, QTableWidgetItem(status_text))
                self.review_table_data.append(ch)

    def _on_chapter_selected(self, item):
        chapter_num = item.data(Qt.UserRole)
        if not self.current_project_id:
            return

        project = self.project_controller.load_project(self.current_project_id)
        if not project:
            return

        for ch in project.chapters:
            if ch.number == chapter_num:
                self.current_chapter = ch
                self._display_chapter_version(ch, is_current=True)
                break

    def _display_chapter_version(self, ch, is_current=True):
        if is_current:
            self.version_label.setText(f"<b>{ch.title}</b> - 当前版本 (v{ch.version})")
            self.chapter_content.setText(
                f"<h3>{ch.title}</h3>"
                f"<p><b>版本:</b> {ch.version} | <b>字数:</b> {ch.word_count} | <b>评分:</b> {ch.score:.1f}</p>"
                f"<p><b>状态:</b> {ch.status} | <b>反馈:</b> {ch.feedback or '无'}</p>"
                f"<hr>"
                f"<pre>{ch.content}</pre>"
            )
        else:
            self.version_label.setText(f"<b>{ch.title}</b> - 历史版本 v{ch.version}")
            self.chapter_content.setText(
                f"<h3>{ch.title}</h3>"
                f"<p><b>版本:</b> {ch.version} | <b>字数:</b> {ch.word_count} | <b>评分:</b> {ch.score:.1f}</p>"
                f"<hr>"
                f"<pre>{ch.content}</pre>"
            )

    def _on_review_cell_clicked(self, row, column):
        if row < len(self.review_table_data):
            ch = self.review_table_data[row]
            if hasattr(ch, 'feedback') and ch.feedback:
                self.feedback_label.setText(
                    f"<b>章节:</b> {ch.title} v{ch.version}<br>"
                    f"<b>修改意见:</b><br>{ch.feedback}"
                )
            else:
                self.feedback_label.setText(
                    f"<b>章节:</b> {ch.title} v{ch.version}<br>"
                    f"该版本暂无修改意见"
                )

    def _on_start(self):
        if not self.current_project_id:
            QMessageBox.warning(self, "错误", "请先选择一个项目")
            return

        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)

        self.writing_controller.progress_callback = self._on_progress
        self.writing_controller.error_callback = self._on_error

        if self.current_mode == "manual":
            self.writing_controller.stage_confirm_callback = self._on_stage_confirm
        else:
            self.writing_controller.stage_confirm_callback = None

        self.worker_thread = QThread()
        self.worker_thread.run = lambda: self._run_async()
        self.worker_thread.start()

    def _run_async(self):
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                self.writing_controller.start_writing(
                    self.current_project_id,
                    mode=self.current_mode,
                    auto_count=self.current_auto_count,
                    auto_complete=getattr(self, 'current_auto_complete', False)
                )
            )
        finally:
            loop.close()
        self._on_writing_finished()

    def _on_progress(self, message: str):
        self.status_label.setText(f"状态: {message}")

        stage = "idle"
        if "写作" in message:
            stage = "writing"
        elif "审稿" in message:
            stage = "review"
        elif "记忆" in message or "存储" in message:
            stage = "memorizing"
        elif "完成" in message:
            stage = "idle"
        
        stage_text = {"writing": "写作", "review": "审稿", "memorizing": "记忆", "idle": "-"}
        self.stage_label.setText(f"阶段: {stage_text.get(stage, '-')}")

        project = self.project_controller.load_project(self.current_project_id)
        if project:
            total = len(project.outline.chapters)
            completed = len([ch for ch in project.chapters if ch.status == "finalized"])
            if total > 0:
                percentage = int(completed / total * 100)
                self.progress_bar.setValue(percentage)
                self.progress_bar.setFormat(f"{percentage}% ({completed}/{total})")

    def _on_error(self, message: str):
        QMessageBox.warning(self, "错误", message)

    def _on_stage_confirm(self, stage_result):
        dialog = StageConfirmDialog(stage_result, self)
        result = dialog.exec_()
        return dialog.stage_result.stage if hasattr(dialog, 'stage_result') else "confirm"

    def _on_writing_finished(self):
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.stage_label.setText("阶段: -")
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
