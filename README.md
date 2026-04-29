# 卫华智能数据分析助手

## 项目简介

卫华智能数据分析助手是一款 Windows 桌面可执行程序，用户上传 Excel 数据后，通过**可视化拖拽配置**自由决定生成哪些图表、分析哪些维度，系统自动计算并输出：

- 用户自定义的任意图表（类型、数据列、聚合方式均由用户选择）
- 异常预警（规则可自定义）
- 完整分析报告（Word 文档，自动包含用户配置的所有图表）

## 核心特性

| 特性 | 说明 |
| --- | --- |
| **桌面单文件** | 打包为 `.exe`，双击即用，无需安装 Python 环境 |
| **零前后端** | 不搭建 Web 服务，纯本地 GUI 桌面应用 |
| **图表完全自定义** | 用户选列、选类型、选聚合，自由组合出图 |
| **预警规则可自定义** | 条件表达式驱动，用户可增删改预警规则 |
| **报告自动编排** | 根据用户配置的图表和预警自动生成 Word 报告 |
| **数据不出本机** | 全部本地计算，不上传任何数据到外部服务 |

## 技术栈

- **编程语言**: Python 3.11
- **GUI框架**: PyQt5
- **数据处理**: Pandas
- **图表渲染**: Matplotlib
- **报告生成**: python-docx
- **Excel读取**: openpyxl / xlrd
- **打包工具**: PyInstaller

## 安装与运行

### 开发环境运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行程序
python main.py
```

### 打包为 exe

```bash
pyinstaller build.spec
```

打包后的 exe 文件位于 `dist/` 目录。

## 使用流程

1. 双击"卫华智能数据分析助手.exe"启动
2. 拖拽或点击选择 Excel 文件
3. 系统自动识别列名和数据类型
4. 选择分析方案：
   - 【快速上手】选择预置方案（销售/财务/生产），一键加载
   - 【自由配置】逐个添加图表，选择X轴/Y轴/类型/聚合
   - 【复用同事】导入 .whanalysis 方案文件
5. 配置预警规则（可选，预置方案自带默认规则）
6. 点击"开始分析"
7. 查看各图表结果 + 预警汇总
8. 导出 Word 报告 / 单独导出图表图片
9. （可选）保存当前配置为 .whanalysis，下次复用或分享给同事

## 目录结构

```
weihua-data-analyzer/
├── main.py                        # 程序入口
├── ui/
│   ├── __init__.py
│   ├── main_window.py             # 主窗口
│   ├── chart_config_dialog.py     # 图表配置弹窗
│   ├── chart_preview.py           # 图表实时预览
│   ├── alert_rule_dialog.py       # 预警规则配置弹窗
│   └── result_viewer.py           # 结果查看器
├── core/
│   ├── __init__.py
│   ├── data_loader.py             # 数据加载与校验
│   ├── chart_engine.py            # 图表引擎
│   ├── aggregator.py              # 聚合计算引擎
│   ├── alert_engine.py            # 预警引擎
│   └── report_generator.py        # Word 报告生成
├── schemas/
│   ├── chart_schema.json          # 图表配置JSON Schema
│   └── alert_schema.json          # 预警规则JSON Schema
├── presets/
│   ├── sales_preset.json          # 预置方案：销售分析
│   ├── finance_preset.json        # 预置方案：财务分析
│   └── production_preset.json     # 预置方案：生产分析
├── output/                        # 输出目录
├── requirements.txt
├── build.spec                     # PyInstaller 打包配置
└── README.md
```

## 预置方案

系统预置3套方案，用户一键加载后可再修改：

- **销售分析方案**: 月度趋势、区域对比、TOP10客户、产品堆叠、销售额与利润率组合
- **财务分析方案**: 营收与成本趋势、费用构成、利润率分布、应收账款账龄
- **生产分析方案**: 月度产量趋势、车间产量对比、不合格率趋势、设备故障热力图

## 数据安全

| 措施 | 说明 |
| --- | --- |
| **纯本地计算** | 全部分析在本机完成，无任何网络请求 |
| **无外部API调用** | 不调用任何云端API |
| **方案文件不含数据** | `.whanalysis` 只含配置，不含原始数据 |
| **输出文件本地保存** | 报告和图表保存在用户指定目录 |

## 许可证

内部使用，未经许可不得外传。
