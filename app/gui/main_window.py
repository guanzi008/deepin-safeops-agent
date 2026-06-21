"""Floating-ball launcher and diagnostic panel."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional


def run_gui(*, mock: bool = True) -> None:
    try:
        from PyQt5 import QtCore, QtGui, QtWidgets  # type: ignore
        from app.core.orchestrator import Orchestrator
        from app.settings import (
            AppSettings,
            build_llm,
            default_settings_path,
            load_settings,
            save_settings,
        )
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("PyQt5 未安装，无法启动 GUI。请使用 --cli 或安装依赖。") from exc

    from app.gui.floating_ball import FloatingBall

    class _ResultWorker(QtCore.QThread):
        finished = QtCore.pyqtSignal(dict)
        failed = QtCore.pyqtSignal(str)

        def __init__(self, request: str, mock_mode: bool, auto_confirm: bool) -> None:
            super().__init__()
            self.request = request
            self.mock_mode = mock_mode
            self.auto_confirm = auto_confirm

        def run(self) -> None:
            try:
                settings = load_settings()
                orch = Orchestrator(mock=self.mock_mode, llm=build_llm(settings))
                result = orch.run(
                    self.request,
                    confirmation_cb=(lambda _step: self.auto_confirm or self.mock_mode),
                )
                self.finished.emit(result)
            except Exception as exc:  # pragma: no cover
                self.failed.emit(str(exc))

    def _open_path(path: str) -> None:
        """Open a file or directory with the system default handler."""
        try:
            subprocess.Popen(["xdg-open", path])
        except FileNotFoundError:
            QtWidgets.QMessageBox.information(
                None,
                "打开失败",
                f"未找到 xdg-open，请手动打开：\n{path}",
            )
        except Exception as exc:
            QtWidgets.QMessageBox.warning(
                None,
                "打开失败",
                f"无法打开 {path}:\n{exc}",
            )

    class _SettingsDialog(QtWidgets.QDialog):
        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self.saved_settings: AppSettings | None = None
            self.setWindowTitle("设置")
            self.setModal(True)
            self.setMinimumWidth(520)

            settings = load_settings()
            root = QtWidgets.QVBoxLayout(self)
            form = QtWidgets.QFormLayout()
            form.setLabelAlignment(QtCore.Qt.AlignRight)

            self.provider = QtWidgets.QComboBox()
            self.provider.addItem("MockLLM（无需 API Key）", "mock")
            self.provider.addItem("百度文心双模型（活动要求）", "baidu")
            idx = self.provider.findData(settings.model_provider)
            self.provider.setCurrentIndex(max(0, idx))

            self.default_mock = QtWidgets.QCheckBox("默认使用 mock 安全演示模式")
            self.default_mock.setChecked(settings.use_mock_by_default)

            self.auth_mode = QtWidgets.QComboBox()
            self.auth_mode.addItem("AI Studio Access Token", "aistudio_token")
            self.auth_mode.addItem("千帆 API Key / Secret Key", "qianfan_api_key")
            auth_idx = self.auth_mode.findData(settings.baidu_auth_mode)
            self.auth_mode.setCurrentIndex(max(0, auth_idx))

            self.api_key = QtWidgets.QLineEdit(settings.baidu_api_key)
            self.api_key.setPlaceholderText("千帆 API Key（选择千帆模式时使用）")

            self.secret_key = QtWidgets.QLineEdit(settings.baidu_secret_key)
            self.secret_key.setPlaceholderText("千帆 Secret Key（选择千帆模式时使用）")
            self.secret_key.setEchoMode(QtWidgets.QLineEdit.Password)

            self.lite_token = QtWidgets.QLineEdit(settings.baidu_lite_access_token)
            self.lite_token.setPlaceholderText("ernie-lite / 轻量模型 Access Token")
            self.lite_token.setEchoMode(QtWidgets.QLineEdit.Password)

            self.strong_token = QtWidgets.QLineEdit(settings.baidu_strong_access_token)
            self.strong_token.setPlaceholderText("ernie-3.5 / 强模型 Access Token，可为空则复用 lite token")
            self.strong_token.setEchoMode(QtWidgets.QLineEdit.Password)

            self.lite_model = QtWidgets.QLineEdit(settings.baidu_lite_model)
            self.strong_model = QtWidgets.QLineEdit(settings.baidu_strong_model)

            self.timeout = QtWidgets.QSpinBox()
            self.timeout.setRange(5, 180)
            self.timeout.setValue(settings.request_timeout_seconds)
            self.timeout.setSuffix(" 秒")

            self.config_path = QtWidgets.QLabel(str(default_settings_path()))
            self.config_path.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)

            form.addRow("模型提供方", self.provider)
            form.addRow("运行模式", self.default_mock)
            form.addRow("百度认证方式", self.auth_mode)
            form.addRow("Lite Token", self.lite_token)
            form.addRow("Strong Token", self.strong_token)
            form.addRow("Lite 模型", self.lite_model)
            form.addRow("Strong 模型", self.strong_model)
            form.addRow("API Key", self.api_key)
            form.addRow("Secret Key", self.secret_key)
            form.addRow("请求超时", self.timeout)
            form.addRow("配置文件", self.config_path)

            hint = QtWidgets.QLabel(
                "按活动要求使用 ernie-lite + ernie-3.5 双文心模型路由；模型只用于解释、总结和报告增强，不直接执行命令。"
            )
            hint.setWordWrap(True)
            hint.setObjectName("settingsHint")

            buttons = QtWidgets.QDialogButtonBox(
                QtWidgets.QDialogButtonBox.Save | QtWidgets.QDialogButtonBox.Cancel
            )
            buttons.accepted.connect(self._save)
            buttons.rejected.connect(self.reject)

            root.addLayout(form)
            root.addWidget(hint)
            root.addWidget(buttons)
            self.setStyleSheet(
                """
                QDialog {
                    background: #fafafa;
                }
                QLineEdit, QComboBox, QSpinBox {
                    border: 1px solid #d1d5da;
                    border-radius: 6px;
                    padding: 6px;
                }
                QLabel#settingsHint {
                    color: #666666;
                    font-size: 12px;
                }
                """
            )

        def _save(self) -> None:
            settings = AppSettings(
                model_provider=str(self.provider.currentData()),
                use_mock_by_default=bool(self.default_mock.isChecked()),
                baidu_auth_mode=str(self.auth_mode.currentData()),
                baidu_api_key=self.api_key.text().strip(),
                baidu_secret_key=self.secret_key.text().strip(),
                baidu_lite_access_token=self.lite_token.text().strip(),
                baidu_strong_access_token=self.strong_token.text().strip(),
                baidu_lite_model=self.lite_model.text().strip() or "ernie-lite",
                baidu_strong_model=self.strong_model.text().strip() or "ernie-3.5",
                request_timeout_seconds=int(self.timeout.value()),
            )
            save_settings(settings)
            self.saved_settings = settings
            self.accept()

    class _GlassPanel(QtWidgets.QWidget):
        closed = QtCore.pyqtSignal()

        def __init__(self, default_auto_confirm: bool = False) -> None:
            super().__init__()
            self.setWindowFlags(
                QtCore.Qt.Tool
                | QtCore.Qt.FramelessWindowHint
                | QtCore.Qt.WindowStaysOnTopHint
            )
            self.setAttribute(QtCore.Qt.WA_StyledBackground)
            self.setObjectName("glassPanel")
            self.setFixedSize(540, 520)

            # Last task artifact paths — set by _submit after completion
            self.last_artifact_path: str = ""
            self.last_email_path: str = ""
            self.last_markdown_path: str = ""

            root = QtWidgets.QVBoxLayout(self)
            root.setContentsMargins(14, 14, 14, 14)
            root.setSpacing(10)

            title_bar = QtWidgets.QHBoxLayout()
            self.title = QtWidgets.QLabel("Deepin SafeOps")
            self.title.setObjectName("panelTitle")
            self.title.setStyleSheet("font-size: 16px; font-weight: 600;")
            self.close_btn = QtWidgets.QPushButton("×")
            self.close_btn.setObjectName("closeButton")
            self.close_btn.setFixedSize(24, 24)
            self.close_btn.clicked.connect(self.close)
            self.close_btn.clicked.connect(self.closed)
            self.settings_btn = QtWidgets.QPushButton("设置")
            self.settings_btn.setObjectName("settingsButton")
            title_bar.addWidget(self.title)
            title_bar.addStretch(1)
            title_bar.addWidget(self.settings_btn)
            title_bar.addWidget(self.close_btn)

            self.input = QtWidgets.QLineEdit()
            self.input.setPlaceholderText("输入故障描述，例如：打印机连不上")

            self.run_btn = QtWidgets.QPushButton("开始诊断")
            self.run_btn.setObjectName("runButton")

            self.auto_confirm = QtWidgets.QCheckBox("自动确认可执行动作")
            self.auto_confirm.setChecked(default_auto_confirm)

            row = QtWidgets.QHBoxLayout()
            row.addWidget(self.run_btn)
            row.addWidget(self.auto_confirm)
            row.addStretch(1)

            self.output = QtWidgets.QTextEdit()
            self.output.setReadOnly(True)
            self.output.setObjectName("logOutput")

            # --- Quick action bar (hidden until a task finishes) ---
            self.action_bar = QtWidgets.QHBoxLayout()
            self.action_bar.setContentsMargins(0, 0, 0, 0)

            self.btn_open_artifact = QtWidgets.QPushButton("📂 打开产物目录")
            self.btn_open_artifact.setObjectName("actionButton")
            self.btn_open_artifact.clicked.connect(self._on_open_artifact)

            self.btn_copy_email = QtWidgets.QPushButton("📋 复制邮件正文")
            self.btn_copy_email.setObjectName("actionButton")
            self.btn_copy_email.clicked.connect(self._on_copy_email)

            self.btn_open_report = QtWidgets.QPushButton("📝 打开诊断报告")
            self.btn_open_report.setObjectName("actionButton")
            self.btn_open_report.clicked.connect(self._on_open_report)

            self.action_bar.addWidget(self.btn_open_artifact)
            self.action_bar.addWidget(self.btn_copy_email)
            self.action_bar.addWidget(self.btn_open_report)
            self.action_bar.addStretch(1)

            # Initially hidden
            for btn in (self.btn_open_artifact, self.btn_copy_email, self.btn_open_report):
                btn.setVisible(False)

            root.addLayout(title_bar)
            root.addWidget(self.input)
            root.addLayout(row)
            root.addWidget(self.output, stretch=1)
            root.addLayout(self.action_bar)

            self.setStyleSheet(
                """
                QWidget#glassPanel {
                    background: #fafafa;
                    border: 1px solid #cfd2d7;
                    border-radius: 12px;
                }
                #panelTitle {
                    color: #202020;
                }
                QLineEdit {
                    border: 1px solid #d1d5da;
                    border-radius: 8px;
                    padding: 8px;
                    font-size: 13px;
                }
                QPushButton#runButton {
                    background: #0172ff;
                    color: #ffffff;
                    border: none;
                    border-radius: 8px;
                    padding: 8px 14px;
                    min-width: 92px;
                }
                QPushButton#runButton:hover {
                    background: #1f80ff;
                }
                QPushButton#runButton:pressed {
                    background: #005ed0;
                }
                QPushButton#closeButton {
                    background: transparent;
                    border: none;
                    color: #3a3a3a;
                    font-size: 18px;
                }
                QPushButton#closeButton:hover {
                    color: #0172ff;
                    background: #eef5ff;
                    border-radius: 12px;
                }
                QPushButton#settingsButton {
                    background: #ffffff;
                    border: 1px solid #d1d5da;
                    border-radius: 6px;
                    color: #2d2d2d;
                    padding: 4px 10px;
                }
                QPushButton#settingsButton:hover {
                    border-color: #0172ff;
                    color: #0172ff;
                }
                QTextEdit#logOutput {
                    border: 1px solid #dbe2ea;
                    border-radius: 10px;
                    font-family: "Sarasa Mono SC", monospace;
                    font-size: 11px;
                    padding: 10px;
                }
                QPushButton#actionButton {
                    background: #ffffff;
                    color: #0172ff;
                    border: 1px solid #0172ff;
                    border-radius: 6px;
                    padding: 6px 12px;
                    font-size: 12px;
                }
                QPushButton#actionButton:hover {
                    background: #eef5ff;
                }
                QPushButton#actionButton:pressed {
                    background: #d5e8ff;
                }
                """
            )

        def show_action_buttons(self) -> None:
            for btn in (self.btn_open_artifact, self.btn_copy_email, self.btn_open_report):
                btn.setVisible(True)

        def hide_action_buttons(self) -> None:
            for btn in (self.btn_open_artifact, self.btn_copy_email, self.btn_open_report):
                btn.setVisible(False)

        def _on_open_artifact(self) -> None:
            if self.last_artifact_path:
                _open_path(self.last_artifact_path)

        def _on_copy_email(self) -> None:
            if self.last_email_path and Path(self.last_email_path).is_file():
                text = Path(self.last_email_path).read_text(encoding="utf-8")
                QtWidgets.QApplication.clipboard().setText(text)
            else:
                QtWidgets.QMessageBox.information(
                    self,
                    "提示",
                    "邮件草稿尚未生成，请先完成一次诊断任务。",
                )

        def _on_open_report(self) -> None:
            if self.last_markdown_path:
                _open_path(self.last_markdown_path)

    class _MainController(QtCore.QObject):
        def __init__(self, mock_mode: bool) -> None:
            super().__init__()
            self.mock_mode = mock_mode
            self.worker: Optional[_ResultWorker] = None

            self.ball = FloatingBall()
            self.panel = _GlassPanel(default_auto_confirm=mock_mode)
            self.panel.hide()

            self.ball.clicked.connect(self._toggle_panel)
            self.ball.right_clicked.connect(self._show_context_menu)
            self.panel.run_btn.clicked.connect(self._submit)
            self.panel.settings_btn.clicked.connect(self._show_settings)
            self.panel.closed.connect(self._restore_ball_status)

            self._set_ball_status("idle")
            self.ball.show()

        def _restore_ball_status(self) -> None:
            self._set_ball_status("idle")

        def _toggle_panel(self) -> None:
            if self.panel.isVisible():
                self.panel.hide()
                return

            cursor = QtGui.QCursor.pos()
            x = cursor.x() - 12
            y = cursor.y() - 16
            self.panel.move(max(20, x), max(20, y))
            self.panel.show()
            self.panel.raise_()
            self.panel.activateWindow()

        def _show_context_menu(self, position: QtCore.QPoint) -> None:
            menu = QtWidgets.QMenu()
            open_action = menu.addAction("🔍 打开诊断面板")
            settings_action = menu.addAction("设置")
            menu.addSeparator()

            artifact_action = menu.addAction("📂 打开产物目录")
            if not self.panel.last_artifact_path:
                artifact_action.setEnabled(False)

            menu.addSeparator()
            quit_action = menu.addAction("❌ 退出")

            action = menu.exec_(position)

            if action == open_action:
                self._toggle_panel()
            elif action == settings_action:
                self._show_settings()
            elif action == artifact_action and self.panel.last_artifact_path:
                _open_path(self.panel.last_artifact_path)
            elif action == quit_action:
                QtWidgets.QApplication.instance().quit()

        def _show_settings(self) -> None:
            dialog = _SettingsDialog(self.panel)
            if dialog.exec_() == QtWidgets.QDialog.Accepted and dialog.saved_settings:
                self.mock_mode = dialog.saved_settings.use_mock_by_default
                self.panel.auto_confirm.setChecked(dialog.saved_settings.use_mock_by_default)
                self._append_line(f"设置已保存：{default_settings_path()}")

        def _append_line(self, text: str) -> None:
            self.panel.output.append(text)

        def _submit(self) -> None:
            request = self.panel.input.text().strip()
            if not request:
                self._append_line("请输入故障描述后再点击开始诊断。")
                return

            if self.worker is not None and self.worker.isRunning():
                self._append_line("正在执行中，请稍后...")
                return

            self.panel.run_btn.setEnabled(False)
            self.panel.hide_action_buttons()
            self._set_ball_status("working")
            self.panel.output.clear()
            self.panel.output.append("提交任务中...")

            self.worker = _ResultWorker(
                request,
                mock_mode=self.mock_mode,
                auto_confirm=bool(self.panel.auto_confirm.isChecked()),
            )

            def _done(result: dict) -> None:
                self.panel.run_btn.setEnabled(True)
                if "error" in result:
                    self._append_line(f"任务失败：{result['error']}")
                    self._set_ball_status("error")
                    return

                diag = result.get("diagnosis")
                verify = result.get("verification")
                lines = [
                    f"任务ID: {result.get('task_id', '-')}",
                    f"任务类型: {result.get('task_type', '-')}",
                    f"状态: {result.get('state', '-')}",
                ]
                if hasattr(diag, "root_cause"):
                    lines.append(f"结论: {diag.root_cause}")
                if hasattr(verify, "summary"):
                    lines.append(f"验证: {verify.summary}")
                report = result.get("report")
                if report is not None:
                    artifact = getattr(report, "artifact_path", "")
                    if artifact:
                        lines.append(f"产物目录: {artifact}")
                        self.panel.last_artifact_path = artifact
                    email_path = getattr(report, "email_body_path", "")
                    if email_path:
                        self.panel.last_email_path = email_path
                    md_path = getattr(report, "markdown_path", "")
                    if md_path:
                        self.panel.last_markdown_path = md_path
                    self.panel.show_action_buttons()
                self._append_line("\n".join(lines))
                self._set_ball_status("success")

            def _error(message: str) -> None:
                self.panel.run_btn.setEnabled(True)
                self._append_line(f"执行失败：{message}")
                self._set_ball_status("error")

            def _cleanup(_: int = 0) -> None:
                self.worker = None

            self.worker.finished.connect(_done)
            self.worker.failed.connect(_error)
            self.worker.finished.connect(_cleanup)
            self.worker.failed.connect(_cleanup)
            self.worker.start()

        def _set_ball_status(self, state: str) -> None:
            self.ball.set_status(state)

    app = QtWidgets.QApplication([])
    app.setQuitOnLastWindowClosed(False)

    _MainController(mock_mode=mock)
    app.exec_()
