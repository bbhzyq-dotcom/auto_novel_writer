from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTabWidget, QFormLayout, QLineEdit,
    QDoubleSpinBox, QSpinBox, QMessageBox, QGroupBox,
    QComboBox, QCheckBox, QTextEdit, QScrollArea,
    QTableWidget, QTableWidgetItem, QHeaderView
)

from .rag_editor import RAGEditorWidget


class ProviderConfigWidget(QWidget):
    def __init__(self, provider_name: str, config: dict, parent=None):
        super().__init__(parent)
        self.provider_name = provider_name
        self.config = config
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setText(self.config.get("api_key", ""))
        self.api_key_input.setPlaceholderText("输入API Key")
        layout.addRow("API Key:", self.api_key_input)

        if self.provider_name in ["ollama", "custom", "azure"]:
            self.base_url_input = QLineEdit()
            self.base_url_input.setText(self.config.get("base_url", ""))
            self.base_url_input.setPlaceholderText("Base URL")
            layout.addRow("Base URL:", self.base_url_input)

        self.model_input = QLineEdit()
        self.model_input.setText(self.config.get("model", ""))
        self.model_input.setPlaceholderText("模型名称")
        layout.addRow("模型:", self.model_input)

        self.temperature_input = QDoubleSpinBox()
        self.temperature_input.setRange(0.0, 2.0)
        self.temperature_input.setSingleStep(0.1)
        self.temperature_input.setValue(self.config.get("temperature", 0.7))
        layout.addRow("Temperature:", self.temperature_input)

        self.max_tokens_input = QSpinBox()
        self.max_tokens_input.setRange(100, 100000)
        self.max_tokens_input.setSingleStep(100)
        self.max_tokens_input.setValue(self.config.get("max_tokens", 4096))
        layout.addRow("Max Tokens:", self.max_tokens_input)


class AIConfigWidget(QWidget):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self._init_ui()
        self._load_config()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        writer_group = QGroupBox("写作智能体配置")
        writer_layout = QFormLayout()

        self.writer_provider_combo = QComboBox()
        self.writer_provider_combo.addItems(["openai", "anthropic", "azure", "ollama", "custom"])
        self.writer_provider_combo.currentTextChanged.connect(self._on_writer_provider_changed)
        writer_layout.addRow("AI平台:", self.writer_provider_combo)

        self.writer_provider_widget = QWidget()
        writer_layout.addRow("平台配置:", self.writer_provider_widget)

        writer_group.setLayout(writer_layout)
        layout.addWidget(writer_group)

        reviewer_group = QGroupBox("审稿智能体配置")
        reviewer_layout = QFormLayout()

        self.reviewer_provider_combo = QComboBox()
        self.reviewer_provider_combo.addItems(["openai", "anthropic", "azure", "ollama", "custom"])
        self.reviewer_provider_combo.currentTextChanged.connect(self._on_reviewer_provider_changed)
        reviewer_layout.addRow("AI平台:", self.reviewer_provider_combo)

        self.reviewer_provider_widget = QWidget()
        reviewer_layout.addRow("平台配置:", self.reviewer_provider_widget)

        reviewer_group.setLayout(reviewer_layout)
        layout.addWidget(reviewer_group)

        buttons = QHBoxLayout()
        self.save_btn = QPushButton("保存配置")
        self.save_btn.clicked.connect(self._on_save)
        buttons.addWidget(self.save_btn)
        layout.addLayout(buttons)

        layout.addStretch()

    def _load_config(self):
        config = self.config_manager.config

        self.writer_provider_combo.setCurrentText(config.writer_config.provider)
        self.reviewer_provider_combo.setCurrentText(config.reviewer_config.provider)

        self._on_writer_provider_changed(config.writer_config.provider)
        self._on_reviewer_provider_changed(config.reviewer_config.provider)

    def _on_writer_provider_changed(self, provider: str):
        config = self.config_manager.config.providers.get(provider, {})
        self._setup_provider_widget(self.writer_provider_widget, provider, config)

    def _on_reviewer_provider_changed(self, provider: str):
        config = self.config_manager.config.providers.get(provider, {})
        self._setup_provider_widget(self.reviewer_provider_widget, provider, config)

    def _setup_provider_widget(self, container: QWidget, provider: str, config: dict):
        while container.layout().count():
            child = container.layout().takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        layout = QFormLayout(container)

        if provider == "openai":
            api_key_input = QLineEdit()
            api_key_input.setEchoMode(QLineEdit.Password)
            api_key_input.setText(config.api_key)
            layout.addRow("API Key:", api_key_input)

            model_input = QComboBox()
            model_input.addItems(["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"])
            model_input.setCurrentText(config.model or "gpt-4o")
            layout.addRow("模型:", model_input)

        elif provider == "anthropic":
            api_key_input = QLineEdit()
            api_key_input.setEchoMode(QLineEdit.Password)
            api_key_input.setText(config.api_key)
            layout.addRow("API Key:", api_key_input)

            model_input = QComboBox()
            model_input.addItems(["claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022", "claude-3-opus"])
            model_input.setCurrentText(config.model or "claude-sonnet-4-20250514")
            layout.addRow("模型:", model_input)

        elif provider == "azure":
            api_key_input = QLineEdit()
            api_key_input.setEchoMode(QLineEdit.Password)
            api_key_input.setText(config.api_key)
            layout.addRow("API Key:", api_key_input)

            base_url_input = QLineEdit()
            base_url_input.setText(config.base_url or "https://xxx.openai.azure.com")
            layout.addRow("Endpoint:", base_url_input)

            model_input = QLineEdit()
            model_input.setText(config.model or "gpt-4o")
            layout.addRow("部署名:", model_input)

        elif provider == "ollama":
            base_url_input = QLineEdit()
            base_url_input.setText(config.base_url or "http://localhost:11434")
            layout.addRow("地址:", base_url_input)

            model_input = QLineEdit()
            model_input.setText(config.model or "llama3")
            layout.addRow("模型:", model_input)

        elif provider == "custom":
            api_key_input = QLineEdit()
            api_key_input.setEchoMode(QLineEdit.Password)
            api_key_input.setText(config.api_key)
            layout.addRow("API Key:", api_key_input)

            base_url_input = QLineEdit()
            base_url_input.setText(config.base_url or "https://api.example.com")
            layout.addRow("Base URL:", base_url_input)

            model_input = QLineEdit()
            model_input.setText(config.model or "")
            layout.addRow("模型:", model_input)

    def _on_save(self):
        try:
            writer_provider = self.writer_provider_combo.currentText()
            reviewer_provider = self.reviewer_provider_combo.currentText()

            self.config_manager.update_writer_config(writer_provider)
            self.config_manager.update_reviewer_config(reviewer_provider)

            writer_config = self.config_manager.config.providers.get(writer_provider)
            if writer_config:
                writer_config.model = self._get_model_from_widget(self.writer_provider_widget)
                self.config_manager.update_provider(writer_provider, writer_config)

            reviewer_config = self.config_manager.config.providers.get(reviewer_provider)
            if reviewer_config:
                reviewer_config.model = self._get_model_from_widget(self.reviewer_provider_widget)
                self.config_manager.update_provider(reviewer_provider, reviewer_config)

            self.config_manager.save()
            QMessageBox.information(self, "成功", "配置保存成功")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存失败: {e}")

    def _get_model_from_widget(self, widget: QWidget) -> str:
        layout = widget.layout()
        for i in range(layout.count()):
            item = layout.itemAt(i)
            if item.widget() and isinstance(item.widget(), QComboBox):
                return item.widget().currentText()
            elif item.widget() and isinstance(item.widget(), QLineEdit):
                return item.widget().text()
        return ""


class WritingConfigWidget(QWidget):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self._init_ui()
        self._load_config()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.batch_size_input = QSpinBox()
        self.batch_size_input.setRange(1, 10)
        layout.addRow("每批章节数:", self.batch_size_input)

        self.max_rewrite_input = QSpinBox()
        self.max_rewrite_input.setRange(1, 10)
        layout.addRow("最大重写次数:", self.max_rewrite_input)

        self.words_per_chapter_input = QSpinBox()
        self.words_per_chapter_input.setRange(1000, 10000)
        self.words_per_chapter_input.setSingleStep(500)
        layout.addRow("目标字数:", self.words_per_chapter_input)

        self.pass_score_input = QDoubleSpinBox()
        self.pass_score_input.setRange(1.0, 10.0)
        self.pass_score_input.setSingleStep(0.5)
        layout.addRow("通过分数:", self.pass_score_input)

        style_weight = QDoubleSpinBox()
        style_weight.setRange(0.0, 1.0)
        style_weight.setSingleStep(0.1)
        style_weight.setValue(0.3)
        layout.addRow("风格权重:", style_weight)

        logic_weight = QDoubleSpinBox()
        logic_weight.setRange(0.0, 1.0)
        logic_weight.setSingleStep(0.1)
        logic_weight.setValue(0.4)
        layout.addRow("逻辑权重:", logic_weight)

        detail_weight = QDoubleSpinBox()
        detail_weight.setRange(0.0, 1.0)
        detail_weight.setSingleStep(0.1)
        detail_weight.setValue(0.3)
        layout.addRow("细节权重:", detail_weight)

        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self._on_save)
        layout.addRow("", self.save_btn)

    def _load_config(self):
        config = self.config_manager.config.writing_config
        self.batch_size_input.setValue(config.batch_size)
        self.max_rewrite_input.setValue(config.max_rewrite_count)
        self.words_per_chapter_input.setValue(config.words_per_chapter)
        self.pass_score_input.setValue(config.pass_score_threshold)

    def _on_save(self):
        try:
            self.config_manager.update_writing_config(
                batch_size=self.batch_size_input.value(),
                max_rewrite_count=self.max_rewrite_input.value(),
                words_per_chapter=self.words_per_chapter_input.value(),
                pass_score_threshold=self.pass_score_input.value(),
            )
            self.config_manager.save()
            QMessageBox.information(self, "成功", "配置保存成功")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存失败: {e}")


class RAGManageWidget(QWidget):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.current_project_id = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        info_group = QGroupBox("RAG知识库状态")
        info_layout = QFormLayout()

        self.chapters_count_label = QLabel("0")
        info_layout.addRow("已索引章节:", self.chapters_count_label)

        self.characters_count_label = QLabel("0")
        info_layout.addRow("人物数:", self.characters_count_label)

        self.world_settings_count_label = QLabel("0")
        info_layout.addRow("世界观设定:", self.world_settings_count_label)

        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        self.refresh_btn = QPushButton("刷新状态")
        self.refresh_btn.clicked.connect(self._on_refresh)
        layout.addWidget(self.refresh_btn)

        self.clear_btn = QPushButton("清除RAG记忆")
        self.clear_btn.clicked.connect(self._on_clear)
        layout.addWidget(self.clear_btn)

        layout.addStretch()

    def load_project(self, project_id: str):
        self.current_project_id = project_id
        self._load_status()

    def _load_status(self):
        if not self.current_project_id:
            self.chapters_count_label.setText("0")
            self.characters_count_label.setText("0")
            self.world_settings_count_label.setText("0")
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
            summary = loop.run_until_complete(memory_agent.get_summary(self.current_project_id))
            loop.close()

            self.chapters_count_label.setText(str(summary.get("indexed_chapters", 0)))
            self.characters_count_label.setText(str(len(summary.get("characters", []))))
            self.world_settings_count_label.setText(str(len(summary.get("world_settings", {}))))

        except Exception as e:
            self.chapters_count_label.setText(f"错误: {e}")

    def _on_refresh(self):
        self._load_status()

    def _on_clear(self):
        if not self.current_project_id:
            QMessageBox.warning(self, "错误", "请先选择一个项目")
            return

        reply = QMessageBox.question(self, "确认", "确定要清除RAG记忆吗？此操作不可恢复！",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                from pathlib import Path
                import sys
                sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

                from agents.memory.agent import MemoryAgent
                import sqlite3

                memory_agent = MemoryAgent()
                conn = sqlite3.connect(memory_agent.db_path)
                cursor = conn.cursor()

                cursor.execute("DELETE FROM chapters WHERE project_id = ?", (self.current_project_id,))
                cursor.execute("DELETE FROM characters WHERE project_id = ?", (self.current_project_id,))
                cursor.execute("DELETE FROM world_settings WHERE project_id = ?", (self.current_project_id,))

                conn.commit()
                conn.close()

                QMessageBox.information(self, "成功", "RAG记忆已清除")
                self._load_status()

            except Exception as e:
                QMessageBox.warning(self, "错误", f"清除失败: {e}")


class PromptEditorWidget(QWidget):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.current_project_id = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        info_label = QLabel("提示词模板用于自定义写作和审稿的行为。修改后会影响后续的写作流程。")
        layout.addWidget(info_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        writer_group = QGroupBox("写作提示词")
        writer_layout = QFormLayout()

        self.writer_system_text = QTextEdit()
        self.writer_system_text.setPlaceholderText("写作系统提示词...")
        self.writer_system_text.setMinimumHeight(150)
        writer_layout.addRow("系统提示词:", self.writer_system_text)

        self.writer_user_text = QTextEdit()
        self.writer_user_text.setPlaceholderText("写作用户提示词模板...")
        self.writer_user_text.setMinimumHeight(100)
        writer_layout.addRow("用户提示词:", self.writer_user_text)

        writer_group.setLayout(writer_layout)
        scroll_layout.addWidget(writer_group)

        reviewer_group = QGroupBox("审稿提示词")
        reviewer_layout = QFormLayout()

        self.reviewer_system_text = QTextEdit()
        self.reviewer_system_text.setPlaceholderText("审稿系统提示词...")
        self.reviewer_system_text.setMinimumHeight(150)
        reviewer_layout.addRow("系统提示词:", self.reviewer_system_text)

        self.reviewer_user_text = QTextEdit()
        self.reviewer_user_text.setPlaceholderText("审稿用户提示词模板...")
        self.reviewer_user_text.setMinimumHeight(100)
        reviewer_layout.addRow("用户提示词:", self.reviewer_user_text)

        reviewer_group.setLayout(reviewer_layout)
        scroll_layout.addWidget(reviewer_group)

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

        buttons = QHBoxLayout()
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self._on_save)
        self.reset_btn = QPushButton("重置为默认")
        self.reset_btn.clicked.connect(self._on_reset)
        buttons.addWidget(self.save_btn)
        buttons.addWidget(self.reset_btn)
        layout.addLayout(buttons)

    def load_project(self, project_id: str):
        self.current_project_id = project_id
        self._load_prompts()

    def _load_prompts(self):
        if not self.current_project_id:
            from gui.controllers.project import DEFAULT_WRITER_SYSTEM_PROMPT, DEFAULT_WRITER_USER_PROMPT, DEFAULT_REVIEWER_SYSTEM_PROMPT, DEFAULT_REVIEWER_USER_PROMPT
            self.writer_system_text.setText(DEFAULT_WRITER_SYSTEM_PROMPT)
            self.writer_user_text.setText(DEFAULT_WRITER_USER_PROMPT)
            self.reviewer_system_text.setText(DEFAULT_REVIEWER_SYSTEM_PROMPT)
            self.reviewer_user_text.setText(DEFAULT_REVIEWER_USER_PROMPT)
            return

        try:
            from gui.controllers.project import ProjectController
            project_controller = ProjectController()
            project = project_controller.load_project(self.current_project_id)
            if project and project.prompt_templates:
                self.writer_system_text.setText(project.prompt_templates.writer_system)
                self.writer_user_text.setText(project.prompt_templates.writer_user)
                self.reviewer_system_text.setText(project.prompt_templates.reviewer_system)
                self.reviewer_user_text.setText(project.prompt_templates.reviewer_user)
            else:
                from gui.controllers.project import DEFAULT_WRITER_SYSTEM_PROMPT, DEFAULT_WRITER_USER_PROMPT, DEFAULT_REVIEWER_SYSTEM_PROMPT, DEFAULT_REVIEWER_USER_PROMPT
                self.writer_system_text.setText(DEFAULT_WRITER_SYSTEM_PROMPT)
                self.writer_user_text.setText(DEFAULT_WRITER_USER_PROMPT)
                self.reviewer_system_text.setText(DEFAULT_REVIEWER_SYSTEM_PROMPT)
                self.reviewer_user_text.setText(DEFAULT_REVIEWER_USER_PROMPT)
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载提示词失败: {e}")

    def _on_save(self):
        if not self.current_project_id:
            QMessageBox.warning(self, "错误", "请先选择一个项目")
            return

        try:
            from gui.controllers.project import ProjectController
            project_controller = ProjectController()
            project = project_controller.load_project(self.current_project_id)
            if project:
                from gui.controllers.project import PromptTemplates
                project.prompt_templates = PromptTemplates(
                    writer_system=self.writer_system_text.toPlainText(),
                    writer_user=self.writer_user_text.toPlainText(),
                    reviewer_system=self.reviewer_system_text.toPlainText(),
                    reviewer_user=self.reviewer_user_text.toPlainText(),
                )
                project_controller.save_project(project)
                QMessageBox.information(self, "成功", "提示词已保存")
            else:
                QMessageBox.warning(self, "错误", "项目不存在")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存失败: {e}")

    def _on_reset(self):
        from gui.controllers.project import DEFAULT_WRITER_SYSTEM_PROMPT, DEFAULT_WRITER_USER_PROMPT, DEFAULT_REVIEWER_SYSTEM_PROMPT, DEFAULT_REVIEWER_USER_PROMPT
        self.writer_system_text.setText(DEFAULT_WRITER_SYSTEM_PROMPT)
        self.writer_user_text.setText(DEFAULT_WRITER_USER_PROMPT)
        self.reviewer_system_text.setText(DEFAULT_REVIEWER_SYSTEM_PROMPT)
        self.reviewer_user_text.setText(DEFAULT_REVIEWER_USER_PROMPT)


class SettingsView(QWidget):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        tabs = QTabWidget()

        tabs.addTab(AIConfigWidget(self.config_manager), "AI配置")
        tabs.addTab(WritingConfigWidget(self.config_manager), "写作参数")
        tabs.addTab(PromptEditorWidget(self.config_manager), "提示词")
        self.rag_widget = RAGManageWidget(self.config_manager)
        tabs.addTab(self.rag_widget, "RAG状态")
        self.rag_editor_widget = RAGEditorWidget(self.config_manager)
        tabs.addTab(self.rag_editor_widget, "RAG编辑器")

        layout.addWidget(tabs)
