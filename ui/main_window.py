import os
import sys
import json
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QGroupBox, QStatusBar, QComboBox, QFileDialog, QTextEdit, QSplitter,
    QTabWidget, QFormLayout, QLineEdit, QCheckBox, QSpinBox, QDoubleSpinBox,
    QListWidget, QListWidgetItem, QFrame, QProgressBar, QApplication
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QIcon, QPixmap

from core.data_loader import DataLoader
from core.chart_engine import ChartEngine, ChartConfig
from core.alert_engine import AlertEngine
from core.report_generator import ReportGenerator


class AnalysisWorker(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, df, column_meta, charts_config, alert_rules, output_dir):
        super().__init__()
        self.df = df
        self.column_meta = column_meta
        self.charts_config = charts_config
        self.alert_rules = alert_rules
        self.output_dir = output_dir

    def run(self):
        try:
            os.makedirs(self.output_dir, exist_ok=True)

            chart_results = []
            engine = ChartEngine(self.df, self.column_meta, self.output_dir)

            for i, config in enumerate(self.charts_config):
                self.progress.emit(int(i / len(self.charts_config) * 50), f"正在生成图表: {config.get('name', '')}")
                try:
                    chart_config = ChartConfig(
                        id=config.get('id', f"chart_{i}"),
                        name=config.get('name', f"图表{i+1}"),
                        type=config.get('type', 'bar'),
                        x_axis=config.get('x_axis', ''),
                        y_axis=config.get('y_axis', []),
                        y2_axis=config.get('y2_axis', []),
                        group_by=config.get('group_by', ''),
                        aggregation=config.get('aggregation', 'sum'),
                        sort=config.get('sort', 'x_axis_order'),
                        top_n=config.get('top_n', 0),
                        filter=config.get('filter', ''),
                        show_data_labels=config.get('show_data_labels', False),
                        target_line=config.get('target_line'),
                        mark_anomaly=config.get('mark_anomaly', False),
                        color_scheme=config.get('color_scheme', 'weihua_blue'),
                        notes=config.get('notes', '')
                    )
                    result = engine.build(chart_config)
                    chart_results.append({
                        'name': chart_config.name,
                        'chart_path': result.chart_path,
                        'summary': result.summary,
                        'anomaly_marks': result.anomaly_marks,
                        'data': result.data
                    })
                except Exception as e:
                    chart_results.append({
                        'name': config.get('name', f"图表{i+1}"),
                        'chart_path': '',
                        'summary': f"生成失败: {str(e)}",
                        'anomaly_marks': [],
                        'data': None
                    })

            self.progress.emit(60, "正在执行预警分析...")
            alerts = []
            if self.alert_rules:
                alert_engine = AlertEngine(self.alert_rules)
                alerts = alert_engine.evaluate(self.df)

            self.progress.emit(80, "分析完成")
            self.finished.emit({
                'charts': chart_results,
                'alerts': alerts
            })
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.data_loader = DataLoader()
        self.df = None
        self.column_meta = {}
        self.charts_config = []
        self.alert_rules = []
        self.current_file = ""
        self.output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")

        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("卫华智能数据分析助手")
        self.setGeometry(100, 100, 1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        self._create_data_source_section(main_layout)
        self._create_data_overview_section(main_layout)
        self._create_chart_config_section(main_layout)
        self._create_alert_section(main_layout)
        self._create_action_buttons(main_layout)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def _create_data_source_section(self, layout):
        group = QGroupBox("📂 数据源")
        group_layout = QHBoxLayout()

        self.file_label = QLabel("未选择文件")
        self.file_label.setStyleSheet("color: #666;")
        group_layout.addWidget(self.file_label)

        self.btn_select_file = QPushButton("选择文件")
        self.btn_select_file.clicked.connect(self.select_file)
        group_layout.addWidget(self.btn_select_file)

        self.btn_change_file = QPushButton("更换文件")
        self.btn_change_file.clicked.connect(self.select_file)
        self.btn_change_file.setEnabled(False)
        group_layout.addWidget(self.btn_change_file)

        group.setLayout(group_layout)
        layout.addWidget(group)

    def _create_data_overview_section(self, layout):
        self.data_overview_group = QGroupBox("📊 数据概览")
        overview_layout = QVBoxLayout()

        self.overview_label = QLabel("请先选择数据文件")
        self.overview_label.setStyleSheet("color: #666;")
        overview_layout.addWidget(self.overview_label)

        self.data_overview_group.setLayout(overview_layout)
        self.data_overview_group.setVisible(False)
        layout.addWidget(self.data_overview_group)

    def _create_chart_config_section(self, layout):
        group = QGroupBox("📊 图表配置")
        group_layout = QVBoxLayout()

        self.chart_table = QTableWidget()
        self.chart_table.setColumnCount(6)
        self.chart_table.setHorizontalHeaderLabels(["#", "图表名称", "类型", "X轴", "Y轴", "操作"])
        self.chart_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.chart_table.setSelectionBehavior(QTableWidget.SelectRows)
        group_layout.addWidget(self.chart_table)

        btn_layout = QHBoxLayout()

        self.btn_add_chart = QPushButton("➕ 添加图表")
        self.btn_add_chart.clicked.connect(self.add_chart)
        btn_layout.addWidget(self.btn_add_chart)

        self.btn_load_preset = QPushButton("📋 加载预设方案")
        self.btn_load_preset.clicked.connect(self.load_preset)
        btn_layout.addWidget(self.btn_load_preset)

        self.btn_save_config = QPushButton("💾 保存当前配置")
        self.btn_save_config.clicked.connect(self.save_config)
        btn_layout.addWidget(self.btn_save_config)

        self.btn_load_config = QPushButton("📥 导入配置")
        self.btn_load_config.clicked.connect(self.load_config)
        btn_layout.addWidget(self.btn_load_config)

        group_layout.addLayout(btn_layout)
        group.setLayout(group_layout)
        layout.addWidget(group)

    def _create_alert_section(self, layout):
        group = QGroupBox("⚠ 预警规则")
        group_layout = QHBoxLayout()

        self.alert_label = QLabel("0条已配置")
        group_layout.addWidget(self.alert_label)

        self.btn_edit_alerts = QPushButton("⚙ 编辑预警规则")
        self.btn_edit_alerts.clicked.connect(self.edit_alerts)
        group_layout.addWidget(self.btn_edit_alerts)

        group.setLayout(group_layout)
        layout.addWidget(group)

    def _create_action_buttons(self, layout):
        btn_layout = QHBoxLayout()

        self.btn_analyze = QPushButton("🚀 开始分析")
        self.btn_analyze.clicked.connect(self.start_analysis)
        self.btn_analyze.setEnabled(False)
        self.btn_analyze.setStyleSheet("background-color: #1E5AA8; color: white; font-weight: bold; padding: 10px; font-size: 14px;")
        btn_layout.addWidget(self.btn_analyze)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        btn_layout.addWidget(self.progress_bar)

        btn_layout.addStretch()

        self.btn_exit = QPushButton("退出")
        self.btn_exit.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_exit)

        layout.addLayout(btn_layout)

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择Excel文件", "", "Excel Files (*.xlsx *.xls)"
        )
        if file_path:
            self.load_data(file_path)

    def load_data(self, file_path):
        try:
            self.df, self.column_meta = self.data_loader.load_excel(file_path)
            self.current_file = file_path

            self.file_label.setText(file_path)
            self.file_label.setStyleSheet("color: #333;")
            self.btn_change_file.setEnabled(True)

            self._update_data_overview()
            self.data_overview_group.setVisible(True)

            self.btn_analyze.setEnabled(len(self.charts_config) > 0)
            self.status_bar.showMessage(f"数据源已加载: {len(self.df)} 行 × {len(self.df.columns)} 列")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载文件失败:\n{str(e)}")

    def _update_data_overview(self):
        numeric_cols = self.data_loader.get_numeric_columns()
        text_cols = self.data_loader.get_text_columns()
        date_cols = self.data_loader.get_date_columns()

        overview_text = f"共 {len(self.df):,} 行 × {len(self.df.columns)} 列\n\n"
        overview_text += f"数值列：{', '.join(numeric_cols)}\n"
        overview_text += f"文本列：{', '.join(text_cols)}\n"
        overview_text += f"日期列：{', '.join(date_cols)}"

        self.overview_label.setText(overview_text)
        self.overview_label.setStyleSheet("color: #333;")

    def add_chart(self):
        from ui.chart_config_dialog import ChartConfigDialog
        dialog = ChartConfigDialog(self.data_loader, self)
        if dialog.exec_():
            config = dialog.get_config()
            self.charts_config.append(config)
            self._update_chart_table()
            self.btn_analyze.setEnabled(True)
            self.status_bar.showMessage(f"图表已添加: {config['name']}")

    def _update_chart_table(self):
        self.chart_table.setRowCount(len(self.charts_config))
        type_map = {
            "line": "折线图", "bar": "柱状图", "stacked_bar": "堆叠柱状图",
            "horizontal_bar": "水平柱状图", "pie": "饼图", "doughnut": "环形图",
            "scatter": "散点图", "area": "面积图", "radar": "雷达图",
            "box": "箱线图", "heatmap": "热力图", "combo": "组合图"
        }

        for i, config in enumerate(self.charts_config):
            self.chart_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.chart_table.setItem(i, 1, QTableWidgetItem(config.get('name', '')))
            self.chart_table.setItem(i, 2, QTableWidgetItem(type_map.get(config.get('type', ''), config.get('type', ''))))
            self.chart_table.setItem(i, 3, QTableWidgetItem(config.get('x_axis', '')))
            self.chart_table.setItem(i, 4, QTableWidgetItem(', '.join(config.get('y_axis', []))))

            edit_btn = QPushButton("✏")
            edit_btn.clicked.connect(lambda checked, idx=i: self.edit_chart(idx))
            self.chart_table.setCellWidget(i, 5, edit_btn)

    def edit_chart(self, index):
        from ui.chart_config_dialog import ChartConfigDialog
        config = self.charts_config[index]
        dialog = ChartConfigDialog(self.data_loader, self, config)
        if dialog.exec_():
            self.charts_config[index] = dialog.get_config()
            self._update_chart_table()

    def delete_chart(self, index):
        self.charts_config.pop(index)
        self._update_chart_table()
        if len(self.charts_config) == 0:
            self.btn_analyze.setEnabled(False)

    def load_preset(self):
        preset_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "presets")
        files = [f for f in os.listdir(preset_dir) if f.endswith('.json')] if os.path.exists(preset_dir) else []

        if not files:
            QMessageBox.warning(self, "提示", "未找到预设方案文件")
            return

        preset_name, ok = QInputDialog.getItem(
            self, "选择预设方案", "请选择要加载的预设方案:",
            [f.replace('_preset.json', '').replace('_', '') for f in files]
        )

        if ok and preset_name:
            preset_file = os.path.join(preset_dir, f"{preset_name.replace('销售分析', 'sales').replace('财务分析', 'finance').replace('生产分析', 'production')}_preset.json")
            if os.path.exists(preset_file):
                with open(preset_file, 'r', encoding='utf-8') as f:
                    preset = json.load(f)
                self.charts_config = preset.get('charts', [])
                self.alert_rules = preset.get('alert_rules', [])
                self._update_chart_table()
                self._update_alert_label()
                self.btn_analyze.setEnabled(True)
                self.status_bar.showMessage(f"已加载预设方案: {preset.get('preset_name', '')}")

    def save_config(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存配置", "", "Analysis Config (*.whanalysis)"
        )
        if file_path:
            config = {
                'charts': self.charts_config,
                'alert_rules': self.alert_rules,
                'column_mapping': {}
            }
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            self.status_bar.showMessage(f"配置已保存: {file_path}")

    def load_config(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入配置", "", "Analysis Config (*.whanalysis *.json)"
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                self.charts_config = config.get('charts', [])
                self.alert_rules = config.get('alert_rules', [])
                self._update_chart_table()
                self._update_alert_label()
                self.btn_analyze.setEnabled(True)
                self.status_bar.showMessage(f"配置已导入: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入配置失败:\n{str(e)}")

    def edit_alerts(self):
        from ui.alert_rule_dialog import AlertRuleDialog
        dialog = AlertRuleDialog(self.data_loader, self.alert_rules, self)
        if dialog.exec_():
            self.alert_rules = dialog.get_rules()
            self._update_alert_label()

    def _update_alert_label(self):
        self.alert_label.setText(f"{len(self.alert_rules)}条已配置")

    def start_analysis(self):
        if not self.df is None and len(self.charts_config) > 0:
            self.progress_bar.setVisible(True)
            self.btn_analyze.setEnabled(False)

            self.worker = AnalysisWorker(
                self.df, self.column_meta, self.charts_config,
                self.alert_rules, self.output_dir
            )
            self.worker.progress.connect(self._update_progress)
            self.worker.finished.connect(self._analysis_finished)
            self.worker.error.connect(self._analysis_error)
            self.worker.start()
        else:
            QMessageBox.warning(self, "提示", "请先添加至少一个图表配置")

    def _update_progress(self, value, message):
        self.progress_bar.setValue(value)
        self.status_bar.showMessage(message)

    def _analysis_finished(self, result):
        self.progress_bar.setVisible(False)
        self.btn_analyze.setEnabled(True)

        from ui.result_viewer import ResultViewer
        viewer = ResultViewer(result, self)
        viewer.exec_()

        self.status_bar.showMessage("分析完成")

    def _analysis_error(self, error_msg):
        self.progress_bar.setVisible(False)
        self.btn_analyze.setEnabled(True)
        QMessageBox.critical(self, "错误", f"分析过程中发生错误:\n{error_msg}")


from PyQt5.QtWidgets import QInputDialog
