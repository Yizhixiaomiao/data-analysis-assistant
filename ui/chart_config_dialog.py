import json
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QCheckBox, QSpinBox, QDoubleSpinBox, QLineEdit, QGroupBox, QFormLayout,
    QMessageBox, QScrollArea, QWidget, QFrame, QHeaderView, QTableWidget,
    QTableWidgetItem, QTextEdit
)
from PyQt5.QtCore import Qt
from core.chart_engine import ChartConfig


class ChartConfigDialog(QDialog):
    CHART_TYPES = {
        "折线图": "line",
        "柱状图": "bar",
        "堆叠柱状图": "stacked_bar",
        "水平柱状图": "horizontal_bar",
        "饼图": "pie",
        "环形图": "doughnut",
        "散点图": "scatter",
        "面积图": "area",
        "雷达图": "radar",
        "箱线图": "box",
        "热力图": "heatmap",
        "组合图": "combo"
    }

    AGGREGATION_METHODS = {
        "求和": "sum",
        "均值": "mean",
        "计数": "count",
        "最大值": "max",
        "最小值": "min",
        "中位数": "median"
    }

    SORT_OPTIONS = {
        "按X轴原始顺序": "x_axis_order",
        "按值升序": "y_asc",
        "按值降序": "y_desc"
    }

    def __init__(self, data_loader, parent=None, edit_config=None):
        super().__init__(parent)
        self.data_loader = data_loader
        self.edit_config = edit_config
        self.config = {}
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("📊 配置图表")
        self.setMinimumWidth(700)
        self.setMinimumHeight(600)

        layout = QVBoxLayout(self)

        self._create_basic_section(layout)
        self._create_data_mapping_section(layout)
        self._create_display_section(layout)
        self._create_filter_section(layout)
        self._create_action_buttons(layout)

        if self.edit_config:
            self._load_config(self.edit_config)

    def _create_basic_section(self, layout):
        group = QGroupBox("基本信息")
        form = QFormLayout()

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("请输入图表名称")
        form.addRow("图表名称:", self.name_input)

        self.type_combo = QComboBox()
        self.type_combo.addItems(list(self.CHART_TYPES.keys()))
        self.type_combo.currentTextChanged.connect(self._on_type_changed)
        form.addRow("图表类型:", self.type_combo)

        group.setLayout(form)
        layout.addWidget(group)

    def _create_data_mapping_section(self, layout):
        group = QGroupBox("数据映射")
        form = QFormLayout()

        self.x_axis_combo = QComboBox()
        self._populate_column_combos()
        form.addRow("X轴（分类）:", self.x_axis_combo)

        self.y_axis_combo = QComboBox()
        form.addRow("Y轴（数值）:", self.y_axis_combo)

        self.y2_axis_combo = QComboBox()
        self.y2_axis_combo.setEnabled(False)
        form.addRow("第二Y轴（右轴）:", self.y2_axis_combo)

        self.y2_axis_check = QCheckBox("启用第二Y轴")
        self.y2_axis_check.stateChanged.connect(self._on_y2_toggle)
        form.addRow("", self.y2_axis_check)

        self.group_by_combo = QComboBox()
        self.group_by_combo.addItem("")
        self._populate_column_combos()
        form.addRow("分组（系列/颜色）:", self.group_by_combo)

        self.aggregation_combo = QComboBox()
        self.aggregation_combo.addItems(list(self.AGGREGATION_METHODS.keys()))
        form.addRow("聚合方式:", self.aggregation_combo)

        group.setLayout(form)
        layout.addWidget(group)

    def _create_display_section(self, layout):
        group = QGroupBox("显示设置")
        form = QFormLayout()

        self.sort_combo = QComboBox()
        self.sort_combo.addItems(list(self.SORT_OPTIONS.keys()))
        form.addRow("排序方式:", self.sort_combo)

        self.top_n_spin = QSpinBox()
        self.top_n_spin.setRange(0, 1000)
        self.top_n_spin.setValue(0)
        self.top_n_spin.setSpecialValueText("显示全部")
        form.addRow("只显示TOP:", self.top_n_spin)

        self.show_labels_check = QCheckBox("显示数据标签")
        form.addRow("", self.show_labels_check)

        self.target_line_check = QCheckBox("添加目标参考线")
        self.target_line_check.stateChanged.connect(self._on_target_toggle)
        form.addRow("", self.target_line_check)

        self.target_line_input = QDoubleSpinBox()
        self.target_line_input.setRange(-999999999, 999999999)
        self.target_line_input.setEnabled(False)
        form.addRow("目标值:", self.target_line_input)

        self.mark_anomaly_check = QCheckBox("标注异常值")
        form.addRow("", self.mark_anomaly_check)

        group.setLayout(form)
        layout.addWidget(group)

    def _create_filter_section(self, layout):
        group = QGroupBox("筛选条件（可选）")
        form_layout = QVBoxLayout()

        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("例如: 区域 == '华东' (留空表示不筛选)")
        form_layout.addWidget(self.filter_input)

        hint_label = QLabel("提示: 使用 Pandas 查询语法，如: 销售额 > 10000 and 区域 == '华东'")
        hint_label.setStyleSheet("color: #666; font-size: 11px;")
        form_layout.addWidget(hint_label)

        group.setLayout(form_layout)
        layout.addWidget(group)

    def _create_action_buttons(self, layout):
        btn_layout = QHBoxLayout()

        self.btn_confirm = QPushButton("✅ 确认")
        self.btn_confirm.clicked.connect(self.confirm)
        btn_layout.addWidget(self.btn_confirm)

        self.btn_cancel = QPushButton("❌ 取消")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

    def _populate_column_combos(self):
        all_cols = self.data_loader.get_all_columns()
        numeric_cols = self.data_loader.get_numeric_columns()
        text_cols = self.data_loader.get_text_columns()
        date_cols = self.data_loader.get_date_columns()

        self.x_axis_combo.clear()
        self.x_axis_combo.addItems(all_cols)

        self.y_axis_combo.clear()
        self.y_axis_combo.addItems(numeric_cols)

        self.y2_axis_combo.clear()
        self.y2_axis_combo.addItems(numeric_cols)

        current_group = self.group_by_combo.currentText()
        self.group_by_combo.clear()
        self.group_by_combo.addItem("")
        self.group_by_combo.addItems(all_cols)
        if current_group in all_cols:
            self.group_by_combo.setCurrentText(current_group)

    def _on_type_changed(self):
        chart_type = self.CHART_TYPES.get(self.type_combo.currentText(), "")
        is_combo = chart_type == "combo"
        self.y2_axis_check.setEnabled(is_combo)
        if not is_combo:
            self.y2_axis_check.setChecked(False)
            self.y2_axis_combo.setEnabled(False)

    def _on_y2_toggle(self, state):
        self.y2_axis_combo.setEnabled(state == Qt.Checked)

    def _on_target_toggle(self, state):
        self.target_line_input.setEnabled(state == Qt.Checked)

    def _load_config(self, config):
        self.name_input.setText(config.get('name', ''))

        type_name = None
        for k, v in self.CHART_TYPES.items():
            if v == config.get('type', ''):
                type_name = k
                break
        if type_name:
            self.type_combo.setCurrentText(type_name)

        if config.get('x_axis') in self.data_loader.get_all_columns():
            self.x_axis_combo.setCurrentText(config['x_axis'])
        if config.get('y_axis') and config['y_axis'][0] in self.data_loader.get_numeric_columns():
            self.y_axis_combo.setCurrentText(config['y_axis'][0])
        if config.get('y2_axis') and config['y2_axis'][0] in self.data_loader.get_numeric_columns():
            self.y2_axis_combo.setCurrentText(config['y2_axis'][0])
            self.y2_axis_check.setChecked(True)
            self.y2_axis_combo.setEnabled(True)
        if config.get('group_by') and config['group_by'] in self.data_loader.get_all_columns():
            self.group_by_combo.setCurrentText(config['group_by'])

        agg_name = None
        for k, v in self.AGGREGATION_METHODS.items():
            if v == config.get('aggregation', ''):
                agg_name = k
                break
        if agg_name:
            self.aggregation_combo.setCurrentText(agg_name)

        sort_name = None
        for k, v in self.SORT_OPTIONS.items():
            if v == config.get('sort', ''):
                sort_name = k
                break
        if sort_name:
            self.sort_combo.setCurrentText(sort_name)

        self.top_n_spin.setValue(config.get('top_n', 0))
        self.show_labels_check.setChecked(config.get('show_data_labels', False))
        self.mark_anomaly_check.setChecked(config.get('mark_anomaly', False))

        if config.get('target_line') is not None:
            self.target_line_check.setChecked(True)
            self.target_line_input.setValue(config['target_line'])

        self.filter_input.setText(config.get('filter', ''))

    def confirm(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入图表名称")
            return
        if not self.x_axis_combo.currentText():
            QMessageBox.warning(self, "提示", "请选择X轴")
            return
        if not self.y_axis_combo.currentText():
            QMessageBox.warning(self, "提示", "请选择Y轴")
            return

        self.accept()

    def get_config(self):
        chart_type = self.CHART_TYPES.get(self.type_combo.currentText(), "bar")
        y_axis = [self.y_axis_combo.currentText()]
        y2_axis = [self.y2_axis_combo.currentText()] if self.y2_axis_check.isChecked() and self.y2_axis_combo.currentText() else []

        self.config = {
            "id": self.edit_config.get("id", f"chart_{hash(self.name_input.text()) % 10000:04d}") if self.edit_config else f"chart_{hash(self.name_input.text()) % 10000:04d}",
            "name": self.name_input.text(),
            "type": chart_type,
            "x_axis": self.x_axis_combo.currentText(),
            "y_axis": y_axis,
            "y2_axis": y2_axis,
            "group_by": self.group_by_combo.currentText(),
            "aggregation": self.AGGREGATION_METHODS.get(self.aggregation_combo.currentText(), "sum"),
            "sort": self.SORT_OPTIONS.get(self.sort_combo.currentText(), "x_axis_order"),
            "top_n": self.top_n_spin.value(),
            "filter": self.filter_input.text(),
            "show_data_labels": self.show_labels_check.isChecked(),
            "target_line": self.target_line_input.value() if self.target_line_check.isChecked() else None,
            "mark_anomaly": self.mark_anomaly_check.isChecked(),
            "color_scheme": "weihua_blue",
            "notes": ""
        }
        return self.config
