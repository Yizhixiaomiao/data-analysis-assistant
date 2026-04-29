import json
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QRadioButton, QButtonGroup, QLineEdit, QGroupBox, QFormLayout,
    QMessageBox, QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit,
    QSpinBox, QDoubleSpinBox, QFileDialog
)
from PyQt5.QtCore import Qt


class AlertRuleDialog(QDialog):
    LEVELS = {
        "🔴 严重": "danger",
        "🟡 警告": "warning",
        "🔵 提示": "info"
    }

    OPERATORS = [">", "<", ">=", "<=", "==", "!="]

    STAT_EXPRESSIONS = [
        "常量值",
        "mean (均值)",
        "median (中位数)",
        "mean + 2 * std (均值+2倍标准差)",
        "mean + 3 * std (均值+3倍标准差)",
        "mean - 2 * std (均值-2倍标准差)",
        "mean - 3 * std (均值-3倍标准差)"
    ]

    def __init__(self, data_loader, existing_rules=None, parent=None):
        super().__init__(parent)
        self.data_loader = data_loader
        self.rules = existing_rules or []
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("⚠ 预警规则配置")
        self.setMinimumWidth(800)
        self.setMinimumHeight(500)

        layout = QVBoxLayout(self)

        self._create_rules_table(layout)
        self._create_edit_form(layout)
        self._create_action_buttons(layout)

        self._update_table()

    def _create_rules_table(self, layout):
        group = QGroupBox("已配置的预警规则")
        group_layout = QVBoxLayout()

        self.rules_table = QTableWidget()
        self.rules_table.setColumnCount(5)
        self.rules_table.setHorizontalHeaderLabels(["#", "规则名称", "条件", "级别", "操作"])
        self.rules_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        group_layout.addWidget(self.rules_table)

        btn_layout = QHBoxLayout()

        self.btn_add_rule = QPushButton("➕ 添加预警规则")
        self.btn_add_rule.clicked.connect(self._add_new_rule)
        btn_layout.addWidget(self.btn_add_rule)

        self.btn_import_rules = QPushButton("📥 导入规则")
        self.btn_import_rules.clicked.connect(self._import_rules)
        btn_layout.addWidget(self.btn_import_rules)

        group_layout.addLayout(btn_layout)
        group.setLayout(group_layout)
        layout.addWidget(group)

    def _create_edit_form(self, layout):
        self.edit_group = QGroupBox("添加/编辑预警规则")
        form = QFormLayout()

        self.rule_name_input = QLineEdit()
        self.rule_name_input.setPlaceholderText("请输入规则名称")
        form.addRow("规则名称:", self.rule_name_input)

        level_layout = QHBoxLayout()
        self.level_group = QButtonGroup()
        self.level_danger = QRadioButton("🔴 严重")
        self.level_warning = QRadioButton("🟡 警告")
        self.level_info = QRadioButton("🔵 提示")
        self.level_warning.setChecked(True)
        self.level_group.addButton(self.level_danger, 0)
        self.level_group.addButton(self.level_warning, 1)
        self.level_group.addButton(self.level_info, 2)
        level_layout.addWidget(self.level_danger)
        level_layout.addWidget(self.level_warning)
        level_layout.addWidget(self.level_info)
        form.addRow("级别:", level_layout)

        condition_layout = QHBoxLayout()
        self.condition_column = QComboBox()
        self.condition_column.addItems(self.data_loader.get_all_columns())
        condition_layout.addWidget(QLabel("IF"))
        condition_layout.addWidget(self.condition_column)

        self.condition_operator = QComboBox()
        self.condition_operator.addItems(self.OPERATORS)
        condition_layout.addWidget(self.condition_operator)

        self.condition_value_type = QComboBox()
        self.condition_value_type.addItems(self.STAT_EXPRESSIONS)
        condition_layout.addWidget(self.condition_value_type)

        self.condition_value_input = QDoubleSpinBox()
        self.condition_value_input.setRange(-999999999, 999999999)
        condition_layout.addWidget(self.condition_value_input)

        self.condition_value_type.currentTextChanged.connect(self._on_value_type_changed)
        self._on_value_type_changed()

        form.addRow("条件:", condition_layout)

        self.rule_message_input = QLineEdit()
        self.rule_message_input.setPlaceholderText("请输入预警描述")
        form.addRow("预警描述:", self.rule_message_input)

        self.edit_group.setLayout(form)
        layout.addWidget(self.edit_group)

    def _create_action_buttons(self, layout):
        btn_layout = QHBoxLayout()

        self.btn_save = QPushButton("✅ 保存")
        self.btn_save.clicked.connect(self._save_rule)
        btn_layout.addWidget(self.btn_save)

        self.btn_cancel = QPushButton("❌ 取消")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

    def _on_value_type_changed(self):
        is_constant = self.condition_value_type.currentText() == "常量值"
        self.condition_value_input.setEnabled(is_constant)

    def _add_new_rule(self):
        self.rule_name_input.clear()
        self.rule_message_input.clear()
        self.level_warning.setChecked(True)
        self.condition_value_input.setValue(0)

    def _save_rule(self):
        name = self.rule_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入规则名称")
            return

        message = self.rule_message_input.text().strip()
        if not message:
            QMessageBox.warning(self, "提示", "请输入预警描述")
            return

        level_id = self.level_group.checkedId()
        level = ["danger", "warning", "info"][level_id]

        column = self.condition_column.currentText()
        operator = self.condition_operator.currentText()
        value_type_text = self.condition_value_type.currentText()

        if value_type_text == "常量值":
            value = self.condition_value_input.value()
            condition = {
                "column": column,
                "operator": operator,
                "value": value
            }
        else:
            expr_map = {
                "mean (均值)": "mean",
                "median (中位数)": "median",
                "mean + 2 * std (均值+2倍标准差)": "mean + 2 * std",
                "mean + 3 * std (均值+3倍标准差)": "mean + 3 * std",
                "mean - 2 * std (均值-2倍标准差)": "mean - 2 * std",
                "mean - 3 * std (均值-3倍标准差)": "mean - 3 * std"
            }
            value = expr_map.get(value_type_text, "mean")
            condition = {
                "column": column,
                "operator": operator,
                "value": value,
                "value_type": "expression"
            }

        rule = {
            "id": f"rule_{len(self.rules) + 1:03d}",
            "name": name,
            "condition": condition,
            "level": level,
            "message": message
        }

        self.rules.append(rule)
        self._update_table()
        self._add_new_rule()
        QMessageBox.information(self, "成功", f"规则 '{name}' 已添加")

    def _update_table(self):
        self.rules_table.setRowCount(len(self.rules))
        level_display = {"danger": "🔴 严重", "warning": "🟡 警告", "info": "🔵 提示"}

        for i, rule in enumerate(self.rules):
            self.rules_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.rules_table.setItem(i, 1, QTableWidgetItem(rule['name']))

            cond = rule['condition']
            cond_text = f"{cond['column']} {cond['operator']} {cond['value']}"
            self.rules_table.setItem(i, 2, QTableWidgetItem(cond_text))

            self.rules_table.setItem(i, 3, QTableWidgetItem(level_display.get(rule['level'], rule['level'])))

            delete_btn = QPushButton("🗑")
            delete_btn.clicked.connect(lambda checked, idx=i: self._delete_rule(idx))
            self.rules_table.setCellWidget(i, 4, delete_btn)

    def _delete_rule(self, index):
        self.rules.pop(index)
        self._update_table()

    def _import_rules(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入规则", "", "JSON Files (*.json)"
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if 'alert_rules' in data:
                    self.rules.extend(data['alert_rules'])
                elif isinstance(data, list):
                    self.rules.extend(data)
                self._update_table()
                QMessageBox.information(self, "成功", "规则导入成功")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入失败:\n{str(e)}")

    def get_rules(self):
        return self.rules
