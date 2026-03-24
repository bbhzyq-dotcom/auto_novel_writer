from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QGroupBox, QTableWidget, QTableWidgetItem,
    QFormLayout, QRadioButton, QSpinBox, QCheckBox
)
from PyQt5.QtCore import Qt, pyqtSignal


class StageConfirmDialog(QDialog):
    confirm_clicked = pyqtSignal(str)

    def __init__(self, stage_result, parent=None):
        super().__init__(parent)
        self.stage_result = stage_result
        self.setWindowTitle(f"阶段完成 - {self._get_stage_title()}")
        self.setModal(True)
        self.resize(800, 600)
        self._init_ui()

    def _get_stage_title(self):
        titles = {
            "writing": "写作阶段",
            "review": "审稿阶段",
            "memorizing": "记忆阶段"
        }
        return titles.get(self.stage_result.stage, "未知阶段")

    def _init_ui(self):
        layout = QVBoxLayout(self)

        result_label = QLabel(f"<h2>{self._get_stage_title()}</h2>")
        layout.addWidget(result_label)

        status_label = QLabel(
            f"<font color='{'green' if self.stage_result.success else 'red'}'>"
            f"<b>状态:</b> {'成功' if self.stage_result.success else '失败'}</font>"
        )
        layout.addWidget(status_label)

        message_label = QLabel(f"<b>消息:</b> {self.stage_result.message}")
        layout.addWidget(message_label)

        if self.stage_result.stage == "writing" and self.stage_result.chapters:
            chapters_group = QGroupBox("生成的章节")
            chapters_layout = QVBoxLayout()
            
            for ch in self.stage_result.chapters:
                ch_label = QLabel(
                    f"<b>{ch.title}</b> (v{ch.version}, {len(ch.content)}字)"
                )
                chapters_layout.addWidget(ch_label)
            
            chapters_group.setLayout(chapters_layout)
            layout.addWidget(chapters_group)

        if self.stage_result.stage == "review" and self.stage_result.scores:
            scores_group = QGroupBox("评分结果")
            scores_layout = QVBoxLayout()
            
            table = QTableWidget()
            table.setColumnCount(5)
            table.setHorizontalHeaderLabels(["章节", "风格", "逻辑", "细节", "综合"])
            for i, score in enumerate(self.stage_result.scores):
                table.insertRow(i)
                chapter_title = self.stage_result.chapters[i].title if i < len(self.stage_result.chapters) else f"第{i+1}章"
                table.setItem(i, 0, QTableWidgetItem(chapter_title))
                table.setItem(i, 1, QTableWidgetItem(f"{score.get('style', 0):.1f}"))
                table.setItem(i, 2, QTableWidgetItem(f"{score.get('logic', 0):.1f}"))
                table.setItem(i, 3, QTableWidgetItem(f"{score.get('detail', 0):.1f}"))
                table.setItem(i, 4, QTableWidgetItem(f"{score.get('overall', 0):.1f}"))
            scores_layout.addWidget(table)
            scores_group.setLayout(scores_layout)
            layout.addWidget(scores_group)

        if self.stage_result.feedback:
            feedback_group = QGroupBox("修改意见")
            feedback_layout = QVBoxLayout()
            feedback_text = QTextEdit()
            feedback_text.setReadOnly(True)
            feedback_text.setText(self.stage_result.feedback)
            feedback_layout.addWidget(feedback_text)
            feedback_group.setLayout(feedback_layout)
            layout.addWidget(feedback_group)

        layout.addStretch()

        buttons = QHBoxLayout()
        self.confirm_btn = QPushButton("确认 (继续)")
        self.confirm_btn.clicked.connect(lambda: self._on_clicked("confirm"))
        self.redo_btn = QPushButton("重做")
        self.redo_btn.clicked.connect(lambda: self._on_clicked("redo"))
        self.skip_btn = QPushButton("跳过")
        self.skip_btn.clicked.connect(lambda: self._on_clicked("skip"))
        buttons.addWidget(self.confirm_btn)
        buttons.addWidget(self.redo_btn)
        buttons.addWidget(self.skip_btn)
        layout.addLayout(buttons)

    def _on_clicked(self, decision):
        self.confirm_clicked.emit(decision)
        self.accept()


class LoopControlPanel(QWidget):
    start_write_requested = pyqtSignal(str, int, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        mode_group = QGroupBox("写作模式")
        mode_layout = QVBoxLayout()

        self.manual_radio = QRadioButton("手动模式")
        self.manual_radio.setChecked(True)
        self.manual_radio.toggled.connect(self._on_mode_changed)
        mode_layout.addWidget(self.manual_radio)

        manual_desc = QLabel("每个阶段完成后暂停，等待用户确认")
        manual_desc.setStyleSheet("color: gray; font-size: 11px;")
        mode_layout.addWidget(manual_desc)

        self.auto_radio = QRadioButton("自动模式")
        self.auto_radio.toggled.connect(self._on_mode_changed)
        mode_layout.addWidget(self.auto_radio)

        auto_desc = QLabel("自动执行指定循环次数，或勾选自动完成写完所有章节")
        auto_desc.setStyleSheet("color: gray; font-size: 11px;")
        mode_layout.addWidget(auto_desc)

        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)

        auto_config_group = QGroupBox("自动循环设置")
        auto_config_layout = QFormLayout()

        self.loop_count_spin = QSpinBox()
        self.loop_count_spin.setRange(1, 100)
        self.loop_count_spin.setValue(3)
        auto_config_layout.addRow("自动循环次数:", self.loop_count_spin)

        self.auto_complete_check = QCheckBox("自动完成（忽略循环次数，写完所有章节）")
        self.auto_complete_check.setChecked(False)
        self.auto_complete_check.stateChanged.connect(self._on_auto_complete_changed)
        auto_config_layout.addRow("", self.auto_complete_check)

        auto_config_group.setLayout(auto_config_layout)
        auto_config_group.setEnabled(False)
        layout.addWidget(auto_config_group)

        self.auto_group = auto_config_group

        self.start_btn = QPushButton("开始写作")
        self.start_btn.clicked.connect(self._on_start)
        layout.addWidget(self.start_btn)

        layout.addStretch()

    def _on_mode_changed(self):
        is_manual = self.manual_radio.isChecked()
        self.auto_group.setEnabled(not is_manual)

    def _on_auto_complete_changed(self):
        if self.auto_complete_check.isChecked():
            self.loop_count_spin.setEnabled(False)
        else:
            self.loop_count_spin.setEnabled(True)

    def _on_start(self):
        mode = "manual" if self.manual_radio.isChecked() else "auto"
        loop_count = self.loop_count_spin.value() if not self.manual_radio.isChecked() else 1
        auto_complete = self.auto_complete_check.isChecked() if mode == "auto" else False
        self.start_write_requested.emit(mode, loop_count, auto_complete)
