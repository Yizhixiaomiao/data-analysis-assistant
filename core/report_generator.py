import os
from datetime import datetime
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from typing import List, Dict, Any


class ReportGenerator:
    def generate(self, charts: list, alerts: list, data_meta: dict, config: dict) -> str:
        doc = Document()

        self._set_default_font(doc)

        doc.add_heading(config.get("title", "数据分析报告"), level=0)
        doc.add_paragraph(f"数据期间：{data_meta.get('period', '未指定')}")
        doc.add_paragraph(f"数据量：{data_meta.get('record_count', 0)} 条")
        doc.add_paragraph(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        doc.add_heading("一、数据概览", level=1)
        self._add_overview(doc, data_meta)

        section_num = 2
        if alerts:
            doc.add_heading("二、预警总览", level=1)
            self._add_alert_summary(doc, alerts)
            section_num = 3

        section_labels = "三四五六七八九十"
        for i, chart in enumerate(charts):
            label = section_labels[i] if i < len(section_labels) else str(i + 3)
            doc.add_heading(f"{label}、{chart.get('name', '图表')}", level=1)

            chart_path = chart.get('chart_path', '')
            if os.path.exists(chart_path):
                doc.add_picture(chart_path, width=Inches(6))

            if chart.get('summary'):
                doc.add_paragraph(chart['summary'])

            if chart.get('anomaly_marks'):
                p = doc.add_paragraph("⚠ 数据异常标注：")
                for mark in chart['anomaly_marks']:
                    doc.add_paragraph(f"  • {mark}", style='List Bullet')

        if alerts:
            doc.add_heading("附录：预警明细", level=1)
            self._add_alert_detail_table(doc, alerts)

        output_dir = config.get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"数据分析报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx")
        doc.save(output_path)
        return output_path

    def _set_default_font(self, doc):
        style = doc.styles['Normal']
        font = style.font
        font.name = '微软雅黑'
        font.size = Pt(11)
        font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    def _add_overview(self, doc, data_meta):
        doc.add_paragraph(f"数据源：{data_meta.get('source_file', '未知')}")
        doc.add_paragraph(f"总行数：{data_meta.get('record_count', 0)}")
        doc.add_paragraph(f"总列数：{data_meta.get('column_count', 0)}")

        if 'numeric_columns' in data_meta:
            doc.add_paragraph(f"数值列：{', '.join(data_meta['numeric_columns'])}")
        if 'text_columns' in data_meta:
            doc.add_paragraph(f"文本列：{', '.join(data_meta['text_columns'])}")
        if 'date_columns' in data_meta:
            doc.add_paragraph(f"日期列：{', '.join(data_meta['date_columns'])}")

    def _add_alert_summary(self, doc, alerts):
        level_map = {
            "danger": "🔴 严重",
            "warning": "🟡 警告",
            "info": "🔵 提示"
        }
        for alert in alerts:
            level_text = level_map.get(alert.get('level', 'info'), '🔵 提示')
            p = doc.add_paragraph()
            run = p.add_run(f"{level_text} {alert['rule_name']}：{alert['count']}条数据触发预警")
            if alert.get('level') == 'danger':
                run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
            elif alert.get('level') == 'warning':
                run.font.color.rgb = RGBColor(0xFF, 0xA5, 0x00)

    def _add_alert_detail_table(self, doc, alerts):
        table = doc.add_table(rows=1, cols=4)
        table.style = 'Light Shading Accent 1'

        headers = ['规则名称', '级别', '触发数量', '预警描述']
        for i, header in enumerate(headers):
            table.rows[0].cells[i].text = header

        level_map = {
            "danger": "严重",
            "warning": "警告",
            "info": "提示"
        }

        for alert in alerts:
            row = table.add_row()
            row.cells[0].text = alert['rule_name']
            row.cells[1].text = level_map.get(alert.get('level', 'info'), '提示')
            row.cells[2].text = str(alert['count'])
            row.cells[3].text = alert['message']
