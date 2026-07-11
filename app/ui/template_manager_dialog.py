from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from app.core.templates import delete_template, list_templates, rename_template


class TemplateManagerDialog(QDialog):
    """List saved templates and allow apply / rename / delete.

    On accept, ``applied_template`` holds the name the caller should apply.
    """

    def __init__(self, parent=None) -> None:  # noqa: ANN001 - Qt parent widget.
        super().__init__(parent)
        self.setWindowTitle("管理模板")
        self.resize(360, 320)
        self.applied_template: str | None = None

        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(lambda _item: self._apply())
        layout.addWidget(self.list_widget)

        button_row = QHBoxLayout()
        self.apply_button = QPushButton("应用")
        self.rename_button = QPushButton("重命名")
        self.delete_button = QPushButton("删除")
        self.close_button = QPushButton("关闭")
        self.apply_button.clicked.connect(self._apply)
        self.rename_button.clicked.connect(self._rename)
        self.delete_button.clicked.connect(self._delete)
        self.close_button.clicked.connect(self.reject)
        for button in (
            self.apply_button,
            self.rename_button,
            self.delete_button,
            self.close_button,
        ):
            button_row.addWidget(button)
        layout.addLayout(button_row)

        self._reload()

    def _reload(self) -> None:
        self.list_widget.clear()
        self.list_widget.addItems(list_templates())

    def _selected_name(self) -> str | None:
        item = self.list_widget.currentItem()
        return item.text() if item is not None else None

    def _apply(self) -> None:
        name = self._selected_name()
        if not name:
            return
        self.applied_template = name
        self.accept()

    def _rename(self) -> None:
        name = self._selected_name()
        if not name:
            return
        new_name, ok = QInputDialog.getText(self, "重命名模板", "新名称：", text=name)
        if not ok:
            return
        new_name = new_name.strip()
        if not new_name or new_name == name:
            return
        if not rename_template(name, new_name):
            QMessageBox.warning(self, "重命名模板", "重命名失败：目标名称可能已存在。")
            return
        self._reload()

    def _delete(self) -> None:
        name = self._selected_name()
        if not name:
            return
        reply = QMessageBox.question(self, "删除模板", f"确定删除模板“{name}”？")
        if reply != QMessageBox.StandardButton.Yes:
            return
        delete_template(name)
        self._reload()
