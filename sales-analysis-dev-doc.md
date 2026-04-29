# 卫华智能数据分析助手 — 开发文档 v2.0

## 一、项目概述

### 1.1 项目名称

**卫华智能数据分析助手**（Weihua Data Analysis Assistant）

### 1.2 项目目标

开发一款 Windows 桌面可执行程序，用户上传 Excel 数据后，通过**可视化拖拽配置**自由决定生成哪些图表、分析哪些维度，系统自动计算并输出：

- 用户自定义的任意图表（类型、数据列、聚合方式均由用户选择）
- 异常预警（规则可自定义）
- 完整分析报告（Word 文档，自动包含用户配置的所有图表）

### 1.3 核心设计理念

> **用户想看什么图，就配什么图。**  
> 不预设"趋势图""区域对比"等固定图表，而是提供**图表构建器**，用户选择数据列、图表类型、分组/聚合方式，系统即出图。

### 1.4 核心原则

| 原则 | 说明 |
| --- | --- |
| **桌面单文件** | 打包为 `.exe`，双击即用，无需安装 Python 环境 |
| **零前后端** | 不搭建 Web 服务，纯本地 GUI 桌面应用 |
| **图表完全自定义** | 用户选列、选类型、选聚合，自由组合出图 |
| **预警规则可自定义** | 条件表达式驱动，用户可增删改预警规则 |
| **报告自动编排** | 根据用户配置的图表和预警自动生成 Word 报告 |
| **数据不出本机** | 全部本地计算，不上传任何数据到外部服务 |

---

## 二、技术选型

| 组件 | 技术方案 | 理由 |
| --- | --- | --- |
| 编程语言 | Python 3.11 | 生态成熟，数据分析库丰富 |
| GUI框架 | PyQt5 | 原生 Windows 风格，拖拽交互支持好 |
| 数据处理 | Pandas | 读取、清洗、聚合、计算的标准方案 |
| 图表渲染 | Matplotlib | 支持折线/柱状/饼图/散点/面积/堆叠等全类型 |
| 报告生成 | python-docx | 生成 Word 格式分析报告 |
| Excel读取 | openpyxl / xlrd | 支持 .xlsx 和 .xls |
| 图表配置 | JSON | 每个图表的配置独立存为JSON，可复用/分享 |
| 打包工具 | PyInstaller | 打包为单个 .exe |

---

## 三、目录结构

```
weihua-data-analyzer/
├── main.py                        # 程序入口
├── ui/
│   ├── __init__.py
│   ├── main_window.py             # 主窗口（上传+图表列表+分析）
│   ├── chart_config_dialog.py     # 图表配置弹窗（核心交互）
│   ├── chart_preview.py           # 图表实时预览
│   ├── alert_rule_dialog.py       # 预警规则配置弹窗
│   └── result_viewer.py           # 结果查看器
├── core/
│   ├── __init__.py
│   ├── data_loader.py             # Excel 数据加载与校验
│   ├── chart_engine.py            # 图表引擎（根据配置出图）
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
├── templates/
│   └── report_template.docx       # 报告 Word 模板
├── output/                        # 输出目录（运行时创建）
├── assets/
│   └── icon.ico                   # 程序图标
├── requirements.txt
├── build.spec                     # PyInstaller 打包配置
└── README.md
```

---

## 四、核心概念：图表构建器

### 4.1 设计思路

传统做法是代码写死"生成趋势图、区域对比图"，本系统改为：

```
用户上传 Excel → 识别所有列 → 用户选择要分析的数据列 → 选择图表类型 → 选择分组/聚合方式 → 预览 → 确认
```

用户可以添加**任意多个图表配置**，每个图表独立设置，最终全部汇入报告。

### 4.2 图表配置项

每个图表由以下配置定义：

| 配置项 | 说明 | 可选值/示例 |
| --- | --- | --- |
| **图表名称** | 用户自定义的图表标题 | "月度销售额趋势" |
| **图表类型** | 可视化类型 | 折线图、柱状图、堆叠柱状图、饼图、环形图、散点图、面积图、水平柱状图、雷达图、箱线图、热力图、组合图 |
| **X轴（分类轴）** | 用哪个列做横轴 | 月份、区域、客户名称… |
| **Y轴（数值轴）** | 用哪个列做纵轴 | 销售额、销量、利润… |
| **Y轴2（可选）** | 第二Y轴，用于组合图 | 利润率（%）、订单数… |
| **分组（颜色/系列）** | 按哪列分组显示不同系列 | 区域、产品、客户类型… |
| **聚合方式** | 同分组下多条数据如何聚合 | 求和、均值、计数、最大值、最小值、中位数 |
| **排序** | 结果排序方式 | 按值降序、按值升序、按X轴原始顺序 |
| **TOP N** | 只显示前N项 | 5、10、20…（0=全部） |
| **筛选条件（可选）** | 只分析满足条件的行 | 区域="华东"、销售额>10000 |
| **数据标签** | 是否在图上显示数值 | 是/否 |
| **目标线（可选）** | 添加水平目标参考线 | 目标值如1000000 |
| **预警标注** | 是否在图上标注异常值 | 是/否 |

### 4.3 图表配置JSON格式

```json
{
  "id": "chart_001",
  "name": "月度销售额趋势",
  "type": "line",
  "x_axis": "月份",
  "y_axis": ["销售额"],
  "y2_axis": [],
  "group_by": "",
  "aggregation": "sum",
  "sort": "x_axis_order",
  "top_n": 0,
  "filter": "",
  "show_data_labels": true,
  "target_line": null,
  "mark_anomaly": true,
  "color_scheme": "weihua_blue",
  "notes": "展示各月销售额走势"
}
```

多系列示例：

```json
{
  "id": "chart_002",
  "name": "各区域销售额对比",
  "type": "bar",
  "x_axis": "区域",
  "y_axis": ["销售额"],
  "y2_axis": [],
  "group_by": "产品型号",
  "aggregation": "sum",
  "sort": "y_desc",
  "top_n": 8,
  "filter": "",
  "show_data_labels": true,
  "target_line": null,
  "mark_anomaly": false,
  "color_scheme": "weihua_multi",
  "notes": "按产品分组的区域销售额堆叠柱状图"
}
```

组合图示例（左轴金额+右轴利润率）：

```json
{
  "id": "chart_003",
  "name": "销售额与利润率趋势",
  "type": "combo",
  "x_axis": "月份",
  "y_axis": ["销售额"],
  "y2_axis": ["利润率"],
  "group_by": "",
  "aggregation": "sum",
  "sort": "x_axis_order",
  "top_n": 0,
  "filter": "",
  "show_data_labels": false,
  "target_line": null,
  "mark_anomaly": true,
  "notes": "左轴柱状图显示销售额，右轴折线图显示利润率"
}
```

---

## 五、功能设计

### 5.1 整体流程

```
┌──────────┐   ┌──────────────┐   ┌──────────────────┐   ┌──────────────┐   ┌──────────────┐
│ 1.上传    │──▶│ 2.数据预览   │──▶│ 3.配置图表       │──▶│ 4.生成分析   │──▶│ 5.导出报告   │
│ Excel文件 │   │ 识别列/类型  │   │ +配置预警        │   │ 全部图表+预警│   │ Word文档     │
│           │   │              │   │ 可用预设/可自建  │   │              │   │ +图表图片包  │
└──────────┘   └──────────────┘   └──────────────────┘   └──────────────┘   └──────────────┘
```

### 5.2 主窗口界面

```
┌──────────────────────────────────────────────────────────────────────┐
│  卫华智能数据分析助手                                         ─ □ ✕ │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  📂 数据源    [C:\Users\xxx\2026年Q1销售数据.xlsx]  [更换文件]      │
│                                                                      │
│  ┌─ 数据概览 ─────────────────────────────────────────────────────┐ │
│  │  共 2,450 行 × 12 列                                          │ │
│  │  数值列：销售额、销量、利润、利润率、同比、环比               │ │
│  │  文本列：月份、区域、客户名称、产品型号、销售负责人、订单类型 │ │
│  │  日期列：签订日期                                              │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  📊 图表配置 ────────────────────────────────────────────────────── │
│  ┌────┬──────────────────────┬────────┬──────────┬────────┬──────┐ │
│  │ #  │ 图表名称             │ 类型   │ X轴      │ Y轴    │ 操作 │ │
│  ├────┼──────────────────────┼────────┼──────────┼────────┼──────┤ │
│  │ 1  │ 月度销售额趋势       │ 折线图 │ 月份     │ 销售额 │ ✏ 🗑 │ │
│  │ 2  │ 各区域销售额对比     │ 柱状图 │ 区域     │ 销售额 │ ✏ 🗑 │ │
│  │ 3  │ TOP10客户贡献占比    │ 饼图   │ 客户名称 │ 销售额 │ ✏ 🗑 │ │
│  │ 4  │ 销售额与利润率组合   │ 组合图 │ 月份     │ 销售额 │ ✏ 🗑 │ │
│  │ 5  │ 产品销量箱线图       │ 箱线图 │ 产品型号 │ 销量   │ ✏ 🗑 │ │
│  └────┴──────────────────────┴────────┴──────────┴────────┴──────┘ │
│                                                                      │
│  [➕ 添加图表]  [📋 加载预设方案 ▼]  [💾 保存当前配置]              │
│                                                                      │
│  ⚠ 预警规则  [3条已配置]  [⚙ 编辑预警规则]                        │
│                                                                      │
│  [🚀 开始分析]                                           [退出]      │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  就绪  |  数据源已加载  |  图表：5个  |  预警规则：3条               │
└──────────────────────────────────────────────────────────────────────┘
```

### 5.3 图表配置弹窗（核心交互）

这是整个系统最关键的界面，用户在这里自由配置一个图表：

```
┌──────────────────────────────────────────────────────────────────────┐
│  📊 配置图表                                                ─ □ ✕  │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  图表名称：[月度销售额趋势                              ]            │
│                                                                      │
│  ┌─ 数据映射 ─────────────────────────────────────────────────────┐ │
│  │                                                                │ │
│  │  图表类型：[折线图        ▼]     ① 14种图表类型可选            │ │
│  │                                                                │ │
│  │  X轴（分类）：[月份         ▼]    ② 自动列出所有列供选择       │ │
│  │                                                                │ │
│  │  Y轴（数值）：[销售额       ▼]    ③ 只列出数值型列             │ │
│  │    ➕ 添加Y轴系列                                              │ │
│  │      └ 系列2：[利润         ▼]  [✕]                           │ │
│  │                                                                │ │
│  │  第二Y轴（右轴）：[利润率     ▼]  ☑ 启用   ④ 组合图专用        │ │
│  │                                                                │ │
│  │  分组（系列/颜色）：[区域       ▼]  留空=不分                  │ │
│  │                                                                │ │
│  │  聚合方式：[求和  ▼]    ⑤ 同一分组下多条记录的聚合             │ │
│  │            选项：求和/均值/计数/最大/最小/中位数               │ │
│  │                                                                │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌─ 显示设置 ─────────────────────────────────────────────────────┐ │
│  │                                                                │ │
│  │  排序方式：[按X轴原始顺序 ▼]                                   │ │
│  │    选项：按X轴原始顺序 / 按值升序 / 按值降序                  │ │
│  │                                                                │ │
│  │  只显示TOP：[  0  ]  （0=显示全部）                            │ │
│  │                                                                │ │
│  │  ☑ 显示数据标签    ☐ 添加目标参考线  值：[        ]           │ │
│  │  ☑ 标注异常值                                                  │ │
│  │                                                                │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌─ 筛选条件 ─────────────────────────────────────────────────────┐ │
│  │                                                                │ │
│  │  [➕ 添加筛选]                                                 │ │
│  │  └ [区域] [==] [华东]  [且/或]  [产品型号] [!=] [C型]  [✕]   │ │
│  │                                                                │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌─ 实时预览 ─────────────────────────────────────────────────────┐ │
│  │                                                                │ │
│  │      📈 折线图预览（根据当前配置实时渲染）                     │ │
│  │      ~~~~~~~~~~~~~~~~~~~~~~~~                                  │ │
│  │                                                                │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  [✅ 确认]    [💾 保存为模板]    [❌ 取消]                          │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

**交互要点：**

1. **图表类型下拉**：选择后自动调整界面（如饼图无Y轴概念，自动隐藏Y轴选项；组合图自动显示第二Y轴选项）
2. **X轴/Y轴下拉**：自动读取上传数据的列名填充，数值列和文本列区分标注
3. **聚合方式**：当同一X轴值有多条记录时，自动提示需要选择聚合方式
4. **实时预览**：配置过程中，下方实时渲染图表预览（防抖500ms）
5. **筛选条件**：支持多条件组合（且/或），点击列名/运算符/值下拉选择

### 5.4 预警规则配置弹窗

```
┌──────────────────────────────────────────────────────────────────────┐
│  ⚠ 预警规则配置                                            ─ □ ✕  │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌────┬────────────────────┬──────────────────┬────────┬──────┐     │
│  │ #  │ 规则名称           │ 条件             │ 级别   │ 操作 │     │
│  ├────┼────────────────────┼──────────────────┼────────┼──────┤     │
│  │ 1  │ 环比大幅下降       | 环比 < -20%      │ 🔴严重 │ ✏ 🗑 │     │
│  │ 2  │ 同比大幅下降       | 同比 < -15%      │ 🟡警告 │ ✏ 🗑 │     │
│  │ 3  │ 单笔金额异常       | 销售额>均值+3σ   │ 🟡警告 │ ✏ 🗑 │     │
│  │ 4  │ 客户流失预警       | 活跃月份<30%     │ 🔴严重 │ ✏ 🗑 │     │
│  └────┴────────────────────┴──────────────────┴────────┴──────┘     │
│                                                                      │
│  [➕ 添加预警规则]    [💾 保存规则集]    [📥 导入规则]              │
│                                                                      │
│  ┌─ 添加/编辑预警规则 ────────────────────────────────────────────┐ │
│  │                                                                │ │
│  │  规则名称：[                                       ]           │ │
│  │  级别：   ⦿ 🔴严重   ⦾ 🟡警告   ⦾ 🔵提示                    │ │
│  │                                                                │ │
│  │  条件：                                                         │ │
│  │  IF  [销售额 ▼]  [> ▼]  [mean + 3 * std ▼]                   │ │
│  │                                                                │ │
│  │  运算符说明：                                                   │ │
│  │    > < >= <= == !=   — 与常量比较                              │ │
│  │    与统计值比较：mean(均值) median(中位数) std(标准差)          │ │
│  │    支持表达式：如 mean + 2 * std                               │ │
│  │                                                                │ │
│  │  预警描述：[单笔金额超过均值3倍标准差              ]           │ │
│  │                                                                │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  [✅ 保存]    [❌ 取消]                                             │
└──────────────────────────────────────────────────────────────────────┘
```

### 5.5 分析结果窗口

```
┌──────────────────────────────────────────────────────────────────────┐
│  📊 分析结果                                                ─ □ ✕  │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─ 选项卡：每个图表一个Tab ──────────────────────────────────────┐ │
│  │ [📈月度趋势] [📊区域对比] [🥧TOP10客户] [📉组合图] [📦箱线图]│ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                                                                │ │
│  │        📈 月度销售额趋势（折线图）                             │ │
│  │                                                                │ │
│  │        (Matplotlib 高清渲染)                                   │ │
│  │                                                                │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  📄 图表解读：                                                       │
│  • 1-3月总销售额 3,680万，月均 1,227万                               │
│  • 3月环比增长 8.5%，趋势向好                                       │
│  • ⚠ 1月环比下降 12%，触发预警                                      │
│                                                                      │
│  ┌─ 预警汇总 ─────────────────────────────────────────────────────┐│
│  │ 🔴 客户"XX重工"3月销售额环比下降45%                           ││
│  │ 🟡 2月西北区同比下降18%                                        ││
│  │ 🟡 客户"YY机械"连续2月无订单                                   ││
│  └────────────────────────────────────────────────────────────────┘│
│                                                                      │
│  [📥 导出Word报告]  [📥 导出全部图表]  [📥 导出当前图表]  [📋 复制] │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 六、图表引擎设计（核心）

### 6.1 支持的图表类型

| 类型 | 适用场景 | X轴要求 | Y轴要求 | 分组支持 |
| --- | --- | --- | --- | --- |
| **折线图** | 趋势变化 | 时间/有序分类 | 1~2个数值列 | ✅ 多系列 |
| **柱状图** | 对比分析 | 分类 | 1~2个数值列 | ✅ 分组/堆叠 |
| **堆叠柱状图** | 构成+对比 | 分类 | 1个数值列 | ✅ 必须 |
| **水平柱状图** | 排名对比 | 分类（纵轴） | 1个数值列 | ✅ 分组 |
| **饼图** | 占比构成 | 分类 | 1个数值列 | ❌ |
| **环形图** | 占比构成（中空） | 分类 | 1个数值列 | ❌ |
| **散点图** | 相关性/分布 | 数值列 | 数值列 | ✅ 颜色区分 |
| **面积图** | 累积趋势 | 时间/有序分类 | 1个数值列 | ✅ 堆叠面积 |
| **雷达图** | 多维对比 | 分类 | 1个数值列 | ✅ 多系列 |
| **箱线图** | 分布/离群值 | 分类 | 1个数值列 | ✅ |
| **热力图** | 交叉分析 | 分类 | 数值列 | ✅ 行×列 |
| **组合图** | 双指标 | 时间/分类 | 左轴+右轴 | ✅ |

### 6.2 图表引擎核心逻辑

```python
class ChartEngine:
    """根据图表配置，从DataFrame生成图表"""

    WEIHUA_COLORS = ["#1E5AA8", "#2E86DE", "#48DBFB", "#0ABDE3", "#10AC84",
                     "#FF6B6B", "#FECA57", "#FF9FF3", "#54A0FF", "#5F27CD",
                     "#01A3A4", "#F368E0", "#FF6348", "#7BED9F", "#70A1FF"]

    def __init__(self, df: pd.DataFrame, column_meta: dict):
        self.df = df
        self.column_meta = column_meta  # {"列名": {"dtype": "numeric|text|date", ...}}

    def build(self, config: ChartConfig) -> ChartResult:
        """根据配置生成图表，返回图片路径+数据摘要+预警标注"""

        # 1. 筛选
        df = self._apply_filter(self.df, config.filter)

        # 2. 聚合
        df_plot = self._aggregate(df, config)

        # 3. 排序 + TOP N
        df_plot = self._sort_and_top(df_plot, config)

        # 4. 渲染图表
        fig = self._render(df_plot, config)

        # 5. 生成数据摘要
        summary = self._generate_summary(df_plot, config)

        # 6. 预警标注
        anomaly_marks = self._mark_anomalies(df_plot, config)

        # 7. 保存图片
        output_path = self._save(fig, config)

        return ChartResult(
            chart_path=output_path,
            summary=summary,
            anomaly_marks=anomaly_marks,
            data=df_plot
        )

    def _aggregate(self, df: pd.DataFrame, config: ChartConfig) -> pd.DataFrame:
        """根据配置进行分组聚合"""
        agg_map = {
            "sum": "sum", "mean": "mean", "count": "count",
            "max": "max", "min": "min", "median": "median"
        }

        group_cols = [config.x_axis]
        if config.group_by:
            group_cols.append(config.group_by)

        y_cols = config.y_axis + (config.y2_axis or [])
        agg_func = agg_map[config.aggregation]

        df_agg = df.groupby(group_cols, observed=True)[y_cols].agg(agg_func).reset_index()
        return df_agg

    def _render(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        """根据图表类型调用对应渲染方法"""
        renderers = {
            "line": self._render_line,
            "bar": self._render_bar,
            "stacked_bar": self._render_stacked_bar,
            "horizontal_bar": self._render_horizontal_bar,
            "pie": self._render_pie,
            "doughnut": self._render_doughnut,
            "scatter": self._render_scatter,
            "area": self._render_area,
            "radar": self._render_radar,
            "box": self._render_box,
            "heatmap": self._render_heatmap,
            "combo": self._render_combo,
        }
        renderer = renderers.get(config.type)
        if not renderer:
            raise UnsupportedChartTypeError(config.type)
        return renderer(df, config)

    def _render_line(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        """折线图渲染"""
        fig, ax = plt.subplots(figsize=(12, 6))
        if config.group_by:
            for i, (name, group) in enumerate(df.groupby(config.group_by)):
                ax.plot(group[config.x_axis], group[config.y_axis[0]],
                        label=name, color=self.WEIHUA_COLORS[i % len(self.WEIHUA_COLORS)],
                        marker='o', markersize=5)
            ax.legend()
        else:
            ax.plot(df[config.x_axis], df[config.y_axis[0]],
                    color=self.WEIHUA_COLORS[0], marker='o', markersize=5)

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_xlabel(config.x_axis)
        ax.set_ylabel(config.y_axis[0])

        if config.show_data_labels:
            # 标注数据标签
            pass

        if config.target_line is not None:
            ax.axhline(y=config.target_line, color='red', linestyle='--', label='目标线')

        plt.xticks(rotation=45 if len(df) > 8 else 0)
        fig.tight_layout()
        return fig
```

### 6.3 聚合计算引擎

```python
class Aggregator:
    """通用聚合计算，支持多维度交叉聚合"""

    def aggregate(self, df: pd.DataFrame, x_col: str, y_cols: list,
                  group_col: str = None, method: str = "sum") -> pd.DataFrame:
        """
        通用聚合方法
        返回聚合后的DataFrame，列结构：[x_col, group_col(如有), y_col1, y_col2, ...]
        """
        group_cols = [x_col]
        if group_col:
            group_cols.append(group_col)

        agg_funcs = {
            "sum": "sum",
            "mean": "mean",
            "count": "count",
            "max": "max",
            "min": "min",
            "median": "median",
        }

        result = df.groupby(group_cols, observed=True)[y_cols].agg(agg_funcs[method]).reset_index()

        # 如果没有分组列，计算占比（用于饼图等）
        if not group_col and len(y_cols) == 1:
            total = result[y_cols[0]].sum()
            result["占比"] = result[y_cols[0]] / total

        return result
```

---

## 七、预警引擎设计

### 7.1 预警规则JSON格式

```json
{
  "alert_rules": [
    {
      "id": "rule_001",
      "name": "环比大幅下降",
      "condition": {
        "column": "环比",
        "operator": "<",
        "value": -20
      },
      "level": "danger",
      "message": "环比下降超过20%"
    },
    {
      "id": "rule_002",
      "name": "同比大幅下降",
      "condition": {
        "column": "同比",
        "operator": "<",
        "value": -15
      },
      "level": "warning",
      "message": "同比下降超过15%"
    },
    {
      "id": "rule_003",
      "name": "金额异常偏高",
      "condition": {
        "column": "销售额",
        "operator": ">",
        "value": "mean + 3 * std",
        "value_type": "expression"
      },
      "level": "warning",
      "message": "单笔金额超过均值3倍标准差"
    },
    {
      "id": "rule_004",
      "name": "客户流失预警",
      "condition": {
        "type": "composite",
        "logic": "and",
        "sub_conditions": [
          {"column": "客户名称", "operator": "in", "value": "active_customers"},
          {"column": "近3月订单数", "operator": "<=", "value": 1}
        ]
      },
      "level": "danger",
      "message": "客户近3月订单数≤1，存在流失风险"
    }
  ]
}
```

### 7.2 预警引擎核心逻辑

```python
class AlertEngine:
    def __init__(self, rules: list):
        self.rules = rules

    def evaluate(self, df: pd.DataFrame) -> list:
        """对所有数据行评估所有预警规则，返回触发的预警列表"""
        alerts = []
        stats = self._calc_stats(df)

        for rule in self.rules:
            mask = self._evaluate_condition(df, rule["condition"], stats)
            if mask.any():
                affected = df[mask]
                alerts.append({
                    "rule_id": rule["id"],
                    "rule_name": rule["name"],
                    "level": rule["level"],
                    "message": rule["message"],
                    "count": len(affected),
                    "details": self._build_alert_detail(affected, rule)
                })

        return alerts

    def _evaluate_condition(self, df, condition, stats) -> pd.Series:
        """评估单条条件，返回布尔掩码"""
        if condition.get("type") == "composite":
            # 复合条件：且/或
            masks = [self._evaluate_condition(df, sub, stats) for sub in condition["sub_conditions"]]
            if condition["logic"] == "and":
                return pd.concat(masks, axis=1).all(axis=1)
            else:
                return pd.concat(masks, axis=1).any(axis=1)

        col = condition["column"]
        op = condition["operator"]
        val = condition["value"]

        # 解析统计表达式
        if condition.get("value_type") == "expression":
            val = self._eval_expression(val, df[col])

        op_map = {
            ">": "__gt__", "<": "__lt__", ">=": "__ge__",
            "<=": "__le__", "==": "__eq__", "!=": "__ne__"
        }

        if op in op_map:
            return getattr(df[col], op_map[op])(val)
        elif op == "in":
            return df[col].isin(val)

        return pd.Series(False, index=df.index)

    def _eval_expression(self, expr: str, series: pd.Series) -> float:
        """计算统计表达式，如 mean + 3 * std"""
        stats_map = {
            "mean": series.mean(),
            "median": series.median(),
            "std": series.std(),
            "sum": series.sum(),
            "max": series.max(),
            "min": series.min(),
        }
        for name, value in stats_map.items():
            expr = expr.replace(name, str(value))
        return eval(expr)
```

---

## 八、报告生成模块

### 8.1 报告自动编排逻辑

报告不再写死章节，而是根据用户配置的图表和预警结果**自动编排**：

```python
class ReportGenerator:
    def generate(self, charts: list[ChartResult], alerts: list[dict],
                 data_meta: dict, config: dict) -> str:
        doc = Document()

        # 封面
        doc.add_heading(config.get("title", "数据分析报告"), level=0)
        doc.add_paragraph(f"数据期间：{data_meta['period']}")
        doc.add_paragraph(f"数据量：{data_meta['record_count']} 条")
        doc.add_paragraph(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")

        # 目录
        if config.get("include_toc"):
            doc.add_heading("目录", level=1)

        # 数据概览
        doc.add_heading("一、数据概览", level=1)
        self._add_overview(doc, data_meta)

        # 预警总览（如果有预警，放在前面引起重视）
        if alerts:
            doc.add_heading("二、预警总览", level=1)
            self._add_alert_summary(doc, alerts)

        # 图表章节（每个图表一个章节）
        section_num = 3 if alerts else 2
        for chart in charts:
            doc.add_heading(f"{'二三四五六七八九'[section_num-2]}、{chart.config.name}", level=1)
            doc.add_picture(chart.chart_path, width=Inches(6))
            if chart.summary:
                doc.add_paragraph(chart.summary)
            if chart.anomaly_marks:
                doc.add_paragraph("⚠ 数据异常标注：")
                for mark in chart.anomaly_marks:
                    doc.add_paragraph(f"  • {mark}", style='List Bullet')
            section_num += 1

        # 附录：预警明细
        if alerts:
            doc.add_heading("附录：预警明细", level=1)
            self._add_alert_detail_table(doc, alerts)

        output_path = os.path.join(OUTPUT_DIR, f"数据分析报告_{datetime.now().strftime('%Y%m%d_%H%M')}.docx")
        doc.save(output_path)
        return output_path
```

---

## 九、预置方案

为降低上手门槛，系统预置3套方案，用户一键加载后可再修改：

### 9.1 预置方案：销售分析

```json
{
  "preset_name": "销售分析方案",
  "description": "适用于月度/季度销售数据分析",
  "charts": [
    {
      "name": "销售额月度趋势",
      "type": "line",
      "x_axis": "月份",
      "y_axis": ["销售额"],
      "aggregation": "sum"
    },
    {
      "name": "各区域销售额对比",
      "type": "bar",
      "x_axis": "区域",
      "y_axis": ["销售额"],
      "aggregation": "sum",
      "sort": "y_desc",
      "top_n": 8
    },
    {
      "name": "TOP10客户贡献",
      "type": "doughnut",
      "x_axis": "客户名称",
      "y_axis": ["销售额"],
      "aggregation": "sum",
      "top_n": 10
    },
    {
      "name": "产品销售额对比",
      "type": "stacked_bar",
      "x_axis": "月份",
      "y_axis": ["销售额"],
      "group_by": "产品型号",
      "aggregation": "sum"
    },
    {
      "name": "销售额与利润率趋势",
      "type": "combo",
      "x_axis": "月份",
      "y_axis": ["销售额"],
      "y2_axis": ["利润率"],
      "aggregation": "sum"
    }
  ],
  "alert_rules": [
    {"name": "环比大幅下降", "condition": {"column": "环比", "operator": "<", "value": -20}, "level": "danger"},
    {"name": "同比大幅下降", "condition": {"column": "同比", "operator": "<", "value": -15}, "level": "warning"}
  ]
}
```

### 9.2 预置方案：财务分析

```json
{
  "preset_name": "财务分析方案",
  "charts": [
    {"name": "营收与成本趋势", "type": "combo", "x_axis": "月份", "y_axis": ["营收"], "y2_axis": ["成本率"], "aggregation": "sum"},
    {"name": "费用构成", "type": "doughnut", "x_axis": "费用科目", "y_axis": ["金额"], "aggregation": "sum"},
    {"name": "利润率分布", "type": "box", "x_axis": "业务线", "y_axis": ["利润率"], "aggregation": "mean"},
    {"name": "应收账款账龄", "type": "horizontal_bar", "x_axis": "账龄区间", "y_axis": ["金额"], "aggregation": "sum", "sort": "y_desc"}
  ]
}
```

### 9.3 预置方案：生产分析

```json
{
  "preset_name": "生产分析方案",
  "charts": [
    {"name": "月度产量趋势", "type": "line", "x_axis": "月份", "y_axis": ["产量"], "aggregation": "sum"},
    {"name": "各车间产量对比", "type": "bar", "x_axis": "车间", "y_axis": ["产量"], "aggregation": "sum", "sort": "y_desc"},
    {"name": "不合格率趋势", "type": "line", "x_axis": "月份", "y_axis": ["不合格率"], "aggregation": "mean"},
    {"name": "设备故障次数热力图", "type": "heatmap", "x_axis": "月份", "y_axis": ["故障次数"], "group_by": "设备名称", "aggregation": "sum"}
  ]
}
```

---

## 十、配置保存与分享

### 10.1 保存方案

用户配置好图表+预警后，可保存为 `.whanalysis` 文件（本质是JSON），包含：

- 所有图表配置
- 所有预警规则
- 列名映射（适配同结构的不同Excel文件）

### 10.2 导入方案

- 从本地 `.whanalysis` 文件导入
- 从预置方案中选择
- 导入后可修改再分析

### 10.3 方案分享

同事之间可互传 `.whanalysis` 文件，收到后导入即可复用分析配置，只需替换数据源Excel即可生成自己的报告。

---

## 十一、智能辅助

### 11.1 列名智能映射

上传Excel后，系统自动识别列的含义：

```python
COLUMN_KEYWORDS = {
    "time":     ["月份", "日期", "时间", "年月", "month", "date", "period"],
    "region":   ["区域", "地区", "大区", "省份", "region", "area"],
    "customer": ["客户", "客户名", "客户名称", "customer", "client"],
    "amount":   ["销售额", "金额", "营收", "收入", "amount", "revenue", "sales"],
    "quantity": ["销量", "数量", "台数", "件数", "quantity", "volume"],
    "profit":   ["利润", "毛利", "净利", "profit"],
    "yoy":      ["同比", "同比增长", "yoy", "year_over_year"],
    "mom":      ["环比", "环比增长", "mom", "month_over_month"],
    "product":  ["产品", "产品型号", "产品名称", "product", "model"],
    "person":   ["负责人", "销售", "业务员", "salesperson"],
}
```

### 11.2 图表类型推荐

选择X轴和Y轴后，系统根据数据特征推荐合适的图表类型：

| X轴特征 | Y轴特征 | 推荐图表 |
| --- | --- | --- |
| 时间/有序 | 1个数值 | 折线图 |
| 分类 | 1个数值 | 柱状图 |
| 分类 + 分组 | 1个数值 | 堆叠柱状图 |
| 分类 | 1个数值（求占比） | 饼图/环形图 |
| 数值 | 数值 | 散点图 |
| 分类 + 1个数值 + 1个百分比 | 双Y轴 | 组合图 |
| 分类 | 数值（看分布） | 箱线图 |

---

## 十二、打包与发布

### 12.1 PyInstaller 打包配置

```python
a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('presets/', 'presets'),
        ('schemas/', 'schemas'),
        ('templates/', 'templates'),
        ('assets/', 'assets'),
    ],
    hiddenimports=['pandas', 'matplotlib', 'openpyxl', 'docx'],
    noarchive=False,
)
exe = EXE(
    # ... 同v1.0
    name='卫华智能数据分析助手',
    icon='assets/icon.ico',
    console=False,
)
```

### 12.2 requirements.txt

```
PyQt5==5.15.10
pandas==2.2.1
openpyxl==3.1.2
xlrd==2.0.1
matplotlib==3.8.3
python-docx==1.1.0
pyinstaller==6.4.0
```

---

## 十三、数据安全设计

| 措施 | 说明 |
| --- | --- |
| **纯本地计算** | 全部分析在本机完成，无任何网络请求 |
| **无外部API调用** | 不调用任何云端API |
| **方案文件不含数据** | `.whanalysis` 只含配置，不含原始数据 |
| **输出文件本地保存** | 报告和图表保存在用户指定目录 |

---

## 十四、使用流程

```
1. 双击"卫华智能数据分析助手.exe"启动
2. 拖拽或点击选择 Excel 文件
3. 系统自动识别列名和数据类型
4. 选择分析方案：
   a. 【快速上手】选择预置方案（销售/财务/生产），一键加载
   b. 【自由配置】逐个添加图表，选择X轴/Y轴/类型/聚合
   c. 【复用同事】导入 .whanalysis 方案文件
5. 配置预警规则（可选，预置方案自带默认规则）
6. 点击"开始分析"
7. 查看各图表结果 + 预警汇总
8. 导出 Word 报告 / 单独导出图表图片
9. （可选）保存当前配置为 .whanalysis，下次复用或分享给同事
```

---

## 十五、开发计划

| 阶段 | 内容 | 工期 |
| --- | --- | --- |
| **Phase 1** | 基础框架：GUI骨架 + 数据加载 + 列智能识别 | 3天 |
| **Phase 2** | 图表配置弹窗：可视化配置交互 + 实时预览 | 5天 |
| **Phase 3** | 图表引擎：12种图表类型渲染 + 聚合计算 | 6天 |
| **Phase 4** | 预警引擎：规则配置 + 条件评估 + 预警标注 | 4天 |
| **Phase 5** | 报告生成：自动编排 + Word输出 | 3天 |
| **Phase 6** | 预置方案 + 方案保存/导入/分享 | 2天 |
| **Phase 7** | 打包测试：PyInstaller + 多环境兼容 | 2天 |
| **合计** | | **约25个工作日** |

---

## 十六、扩展方向

1. **AI智能解读**：接入私有化LLM，自动生成图表文字解读（替代当前模板化摘要）
2. **数据库直连**：对接 SQL Server / Oracle，免去导出Excel步骤
3. **定期自动分析**：Windows任务计划 + 命令行参数，定时出报告
4. **邮件自动分发**：分析完成后自动发送报告
5. **多人协作**：方案文件支持版本管理，团队共享方案库
6. **更多图表类型**：桑基图、瀑布图、漏斗图等

---

*文档版本：v2.0 | 编写日期：2026-04-29 | 变更：图表从固定类型改为用户自定义构建器*
