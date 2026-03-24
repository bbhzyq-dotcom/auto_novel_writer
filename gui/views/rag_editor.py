from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QDialog, QFormLayout, QLineEdit, QTextEdit,
    QSpinBox, QComboBox, QDialogButtonBox
)
from PyQt5.QtCore import Qt


class RAGEntryDialog(QDialog):
    def __init__(self, entry=None, parent=None):
        super().__init__(parent)
        self.entry = entry
        self.setWindowTitle("编辑RAG条目" if entry else "新增RAG条目")
        self.resize(600, 400)
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.chapter_num_spin = QSpinBox()
        self.chapter_num_spin.setRange(1, 10000)
        if self.entry:
            self.chapter_num_spin.setValue(self.entry.get("chapter_num", 1))
        layout.addRow("章节号:", self.chapter_num_spin)

        self.content_text = QTextEdit()
        if self.entry:
            self.content_text.setText(self.entry.get("content", ""))
        self.content_text.setPlaceholderText("输入RAG内容...")
        layout.addRow("内容:", self.content_text)

        self.summary_text = QTextEdit()
        if self.entry:
            self.summary_text.setText(self.entry.get("summary", ""))
        self.summary_text.setPlaceholderText("输入摘要（可选）...")
        self.summary_text.setMaximumHeight(80)
        layout.addRow("摘要:", self.summary_text)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow("", buttons)

    def get_data(self):
        return {
            "chapter_num": self.chapter_num_spin.value(),
            "content": self.content_text.toPlainText(),
            "summary": self.summary_text.toPlainText()
        }


class RAGEditorWidget(QWidget):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.current_project_id = None
        self.current_entries = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        info_label = QLabel("RAG增强编辑器允许您手动管理项目的知识库内容。")
        layout.addWidget(info_label)

        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入关键词搜索...")
        self.search_input.returnPressed.connect(self._on_search)
        search_btn = QPushButton("搜索")
        search_btn.clicked.connect(self._on_search)
        search_layout.addWidget(QLabel("搜索:"))
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)
        layout.addLayout(search_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "章节", "摘要", "操作"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        layout.addWidget(self.table)

        btns_layout = QHBoxLayout()
        self.add_btn = QPushButton("新增")
        self.add_btn.clicked.connect(self._on_add)
        self.edit_btn = QPushButton("编辑")
        self.edit_btn.clicked.connect(self._on_edit)
        self.delete_btn = QPushButton("删除")
        self.delete_btn.clicked.connect(self._on_delete)
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self._load_entries)
        btns_layout.addWidget(self.add_btn)
        btns_layout.addWidget(self.edit_btn)
        btns_layout.addWidget(self.delete_btn)
        btns_layout.addWidget(self.refresh_btn)
        btns_layout.addStretch()
        layout.addLayout(btns_layout)

    def load_project(self, project_id: str):
        self.current_project_id = project_id
        self._load_entries()

    def _load_entries(self):
        if not self.current_project_id:
            return

        try:
            from pathlib import Path
            import sys
            sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

            from agents.memory.agent import MemoryAgent
            import asyncio

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            memory_agent = MemoryAgent()
            self.current_entries = loop.run_until_complete(
                memory_agent.get_all_entries(self.current_project_id)
            )
            loop.close()

            self._populate_table()

        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载RAG条目失败: {e}")

    def _populate_table(self):
        self.table.setRowCount(0)
        for entry in self.current_entries:
            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(str(entry.get("id", ""))))
            self.table.setItem(row, 1, QTableWidgetItem(str(entry.get("chapter_num", ""))))
            self.table.setItem(row, 2, QTableWidgetItem(entry.get("summary", "")[:100] + "..." if len(entry.get("summary", "")) > 100 else entry.get("summary", "")))

            edit_btn = QPushButton("编辑")
            edit_btn.clicked.connect(lambda _, r=row: self._on_edit_by_row(r))
            self.table.setCellWidget(row, 3, edit_btn)

    def _on_search(self):
        if not self.current_project_id:
            return

        keyword = self.search_input.text().strip()
        if not keyword:
            self._load_entries()
            return

        try:
            from pathlib import Path
            import sys
            sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

            from agents.memory.agent import MemoryAgent
            import asyncio

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            memory_agent = MemoryAgent()
            self.current_entries = loop.run_until_complete(
                memory_agent.search_entries(self.current_project_id, keyword)
            )
            loop.close()

            self._populate_table()

        except Exception as e:
            QMessageBox.warning(self, "错误", f"搜索失败: {e}")

    def _on_add(self):
        if not self.current_project_id:
            QMessageBox.warning(self, "错误", "请先选择一个项目")
            return

        dialog = RAGEntryDialog(parent=self)
        if dialog.exec_():
            data = dialog.get_data()
            if not data["content"]:
                QMessageBox.warning(self, "错误", "内容不能为空")
                return

            try:
                from pathlib import Path
                import sys
                sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

                from agents.memory.agent import MemoryAgent
                import asyncio

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                memory_agent = MemoryAgent()
                loop.run_until_complete(
                    memory_agent.add_entry(
                        self.current_project_id,
                        data["chapter_num"],
                        data["content"],
                        data["summary"] or None
                    )
                )
                loop.close()

                QMessageBox.information(self, "成功", "RAG条目已添加")
                self._load_entries()

            except Exception as e:
                QMessageBox.warning(self, "错误", f"添加失败: {e}")

    def _on_edit(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个条目")
            return
        self._on_edit_by_row(current_row)

    def _on_edit_by_row(self, row):
        if row < 0 or row >= len(self.current_entries):
            return

        entry = self.current_entries[row]
        dialog = RAGEntryDialog(entry=entry, parent=self)
        if dialog.exec_():
            data = dialog.get_data()
            if not data["content"]:
                QMessageBox.warning(self, "错误", "内容不能为空")
                return

            try:
                from pathlib import Path
                import sys
                sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

                from agents.memory.agent import MemoryAgent
                import asyncio

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                memory_agent = MemoryAgent()
                loop.run_until_complete(
                    memory_agent.update_entry(
                        entry["id"],
                        data["content"],
                        data["summary"] or None
                    )
                )
                loop.close()

                QMessageBox.information(self, "成功", "RAG条目已更新")
                self._load_entries()

            except Exception as e:
                QMessageBox.warning(self, "错误", f"更新失败: {e}")

    def _on_delete(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "错误", "请先选择一个条目")
            return

        if current_row >= len(self.current_entries):
            return

        entry = self.current_entries[current_row]

        reply = QMessageBox.question(
            self, "确认", f"确定要删除RAG条目 #{entry['id']} 吗？此操作不可恢复！",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                from pathlib import Path
                import sys
                sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

                from agents.memory.agent import MemoryAgent
                import asyncio

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                memory_agent = MemoryAgent()
                loop.run_until_complete(memory_agent.delete_entry(entry["id"]))
                loop.close()

                QMessageBox.information(self, "成功", "RAG条目已删除")
                self._load_entries()

            except Exception as e:
                QMessageBox.warning(self, "错误", f"删除失败: {e}")
