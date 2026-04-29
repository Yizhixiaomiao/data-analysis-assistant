import os
import shutil
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget,
    QWidget, QTextEdit, QGroupBox, QFileDialog, QMessageBox, QScrollArea,
    QProgressBar
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt


class ResultViewer(QDialog):
    def __init__(self, result_data, parent=None):
        super().__init__(parent)
        self.result_data = result_data
        self.charts = result_data.get('charts', [])
        self.alerts = result_data.get('alerts', [])
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("📊 分析结果")
        self.setMinimumWidth(900)
        self.setMinimumHeight(700)

        layout = QVBoxLayout(self)

        self._create_tabs(layout)
        self._create_alert_summary(layout)
        self._create_action_buttons(layout)

    def _create_tabs(self, layout):
        self.tabs = QTabWidget()

        for i, chart in enumerate(self.charts):
            tab = self._create_chart_tab(chart)
            self.tabs.addTab(tab, f"📈 {chart.get('name', f'图表{i+1}')}")

        layout.addWidget(self.tabs)

    def _create_chart_tab(self, chart):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        chart_path = chart.get('chart_path', '')
        if chart_path and os.path.exists(chart_path):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            label = QLabel()
            pixmap = QPixmap(chart_path)
            if pixmap.width() > 800:
                pixmap = pixmap.scaled(800, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            label.setPixmap(pixmap)
            scroll.setWidget(label)
            layout.addWidget(scroll)
        else:
            layout.addWidget(QLabel("图表未生成"))

        if chart.get('summary'):
            summary_group = QGroupBox("📄 图表解读")
            summary_layout = QVBoxLayout()
            summary_text = QTextEdit()
            summary_text.setReadOnly(True)
            summary_text.setText(chart['summary'])
            summary_text.setMaximumHeight(80)
            summary_layout.addWidget(summary_text)
            summary_group.setLayout(summary_layout)
            layout.addWidget(summary_group)

        return tab

    def _create_alert_summary(self, layout):
        if self.alerts:
            alert_group = QGroupBox("⚠ 预警汇总")
            alert_layout = QVBoxLayout()

            alert_text = QTextEdit()
            alert_text.setReadOnly(True)
            alert_content = ""
            for alert in self.alerts:
                level_icon = {"danger": "🔴", "warning": "🟡", "info": "🔵"}.get(alert.get('level', 'info'), '🔵')
                alert_content += f"{level_icon} {alert['rule_name']}: {alert['message']} ({alert['count']}条)\n"
            alert_text.setText(alert_content)
            alert_text.setMaximumHeight(150)
            alert_layout.addWidget(alert_text)

            alert_group.setLayout(alert_layout)
            layout.addWidget(alert_group)

    def _create_action_buttons(self, layout):
        btn_layout = QHBoxLayout()

        self.btn_export_word = QPushButton("📥 导出Word报告")
        self.btn_export_word.clicked.connect(self.export_word)
        btn_layout.addWidget(self.btn_export_word)

        self.btn_export_charts = QPushButton("📥 导出全部图表")
        self.btn_export_charts.clicked.connect(self.export_all_charts)
        btn_layout.addWidget(self.btn_export_charts)

        btn_layout.addStretch()

        self.btn_close = QPushButton("关闭")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def export_word(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存Word报告", "", "Word Documents (*.docx)"
        )
        if file_path:
            try:
                from core.report_generator import ReportGenerator
                generator = ReportGenerator()

                data_meta = {
                    'source_file': '未知',
                    'record_count': 0,
                    'column_count': 0
                }

                config = {
                    'title': '数据分析报告',
                    'output_dir': os.path.dirname(file_path) or 'output'
                }

                output_path = generator.generate(self.charts, self.alerts, data_meta, config)
                QMessageBox.information(self, "成功", f"报告已导出:\n{output_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败:\n{str(e)}")

    def export_all_charts(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择导出目录")
        if dir_path:
            count = 0
            for chart in self.charts:
                chart_path = chart.get('chart_path', '')
                if chart_path and os.path.exists(chart_path):
                    dest = os.path.join(dir_path, os.path.basename(chart_path))
                    shutil.copy2(chart_path, dest)
                    count += 1
            QMessageBox.information(self, "成功", f"已导出 {count} 个图表到:\n{dir_path}")
