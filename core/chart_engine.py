import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np
from typing import Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class ChartConfig:
    id: str
    name: str
    type: str
    x_axis: str
    y_axis: list
    y2_axis: list = None
    group_by: str = ""
    aggregation: str = "sum"
    sort: str = "x_axis_order"
    top_n: int = 0
    filter: str = ""
    show_data_labels: bool = False
    target_line: Optional[float] = None
    mark_anomaly: bool = False
    color_scheme: str = "weihua_blue"
    notes: str = ""


@dataclass
class ChartResult:
    chart_path: str
    summary: str
    anomaly_marks: list
    data: pd.DataFrame


class UnsupportedChartTypeError(Exception):
    pass


class ChartEngine:
    WEIHUA_COLORS = [
        "#1E5AA8", "#2E86DE", "#48DBFB", "#0ABDE3", "#10AC84",
        "#FF6B6B", "#FECA57", "#FF9FF3", "#54A0FF", "#5F27CD",
        "#01A3A4", "#F368E0", "#FF6348", "#7BED9F", "#70A1FF"
    ]

    def __init__(self, df: pd.DataFrame, column_meta: dict, output_dir: str = "output"):
        self.df = df
        self.column_meta = column_meta
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False

    def build(self, config: ChartConfig) -> ChartResult:
        df = self._apply_filter(self.df.copy(), config.filter)
        df_plot = self._aggregate(df, config)
        df_plot = self._sort_and_top(df_plot, config)
        fig = self._render(df_plot, config)
        summary = self._generate_summary(df_plot, config)
        anomaly_marks = []

        output_path = os.path.join(self.output_dir, f"{config.id}_{config.name}.png")
        fig.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        return ChartResult(
            chart_path=output_path,
            summary=summary,
            anomaly_marks=anomaly_marks,
            data=df_plot
        )

    def _apply_filter(self, df: pd.DataFrame, filter_str: str) -> pd.DataFrame:
        if not filter_str:
            return df
        try:
            df = df.query(filter_str)
        except Exception:
            pass
        return df

    def _aggregate(self, df: pd.DataFrame, config: ChartConfig) -> pd.DataFrame:
        from core.aggregator import Aggregator
        agg = Aggregator()
        y_cols = config.y_axis + (config.y2_axis or [])
        return agg.aggregate(df, config.x_axis, y_cols, config.group_by if config.group_by else None, config.aggregation)

    def _sort_and_top(self, df: pd.DataFrame, config: ChartConfig) -> pd.DataFrame:
        if config.sort == "y_desc":
            y_col = config.y_axis[0]
            if config.group_by:
                grouped = df.groupby(config.x_axis, observed=True)[y_col].sum().reset_index()
                sorted_x = grouped.sort_values(y_col, ascending=False)[config.x_axis].tolist()
                df[config.x_axis] = pd.Categorical(df[config.x_axis], categories=sorted_x, ordered=True)
                df = df.sort_values(config.x_axis)
            else:
                df = df.sort_values(y_col, ascending=False)
        elif config.sort == "y_asc":
            y_col = config.y_axis[0]
            if config.group_by:
                grouped = df.groupby(config.x_axis, observed=True)[y_col].sum().reset_index()
                sorted_x = grouped.sort_values(y_col, ascending=True)[config.x_axis].tolist()
                df[config.x_axis] = pd.Categorical(df[config.x_axis], categories=sorted_x, ordered=True)
                df = df.sort_values(config.x_axis)
            else:
                df = df.sort_values(y_col, ascending=True)

        if config.top_n > 0:
            if config.group_by:
                top_items = df[config.x_axis].unique()[:config.top_n]
                df = df[df[config.x_axis].isin(top_items)]
            else:
                df = df.head(config.top_n)

        return df

    def _render(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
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
            raise UnsupportedChartTypeError(f"不支持的图表类型: {config.type}")
        return renderer(df, config)

    def _render_line(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(12, 6))
        if config.group_by:
            for i, (name, group) in enumerate(df.groupby(config.group_by, observed=True)):
                ax.plot(
                    group[config.x_axis].astype(str),
                    group[config.y_axis[0]],
                    label=str(name),
                    color=self.WEIHUA_COLORS[i % len(self.WEIHUA_COLORS)],
                    marker='o',
                    markersize=5
                )
            ax.legend()
        else:
            ax.plot(
                df[config.x_axis].astype(str),
                df[config.y_axis[0]],
                color=self.WEIHUA_COLORS[0],
                marker='o',
                markersize=5
            )

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_xlabel(config.x_axis)
        ax.set_ylabel(config.y_axis[0])

        if config.show_data_labels:
            if config.group_by:
                for i, (name, group) in enumerate(df.groupby(config.group_by, observed=True)):
                    for _, row in group.iterrows():
                        ax.annotate(
                            f"{row[config.y_axis[0]]:,.0f}",
                            (row[config.x_axis], row[config.y_axis[0]]),
                            textcoords="offset points",
                            xytext=(0, 10),
                            ha='center',
                            fontsize=8
                        )
            else:
                for _, row in df.iterrows():
                    ax.annotate(
                        f"{row[config.y_axis[0]]:,.0f}",
                        (row[config.x_axis], row[config.y_axis[0]]),
                        textcoords="offset points",
                        xytext=(0, 10),
                        ha='center',
                        fontsize=8
                    )

        if config.target_line is not None:
            ax.axhline(y=config.target_line, color='red', linestyle='--', label='目标线')
            ax.legend()

        plt.xticks(rotation=45 if len(df) > 8 else 0)
        fig.tight_layout()
        return fig

    def _render_bar(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(12, 6))
        x_labels = df[config.x_axis].astype(str).tolist()
        x_pos = range(len(x_labels))

        if config.group_by:
            groups = df[config.group_by].unique()
            width = 0.8 / len(groups)
            for i, group_name in enumerate(groups):
                group_data = df[df[config.group_by] == group_name]
                values = group_data.set_index(config.x_axis)[config.y_axis[0]].reindex(x_labels).fillna(0).tolist()
                bars = ax.bar(
                    [p + i * width for p in x_pos],
                    values,
                    width,
                    label=str(group_name),
                    color=self.WEIHUA_COLORS[i % len(self.WEIHUA_COLORS)]
                )
                if config.show_data_labels:
                    for bar in bars:
                        height = bar.get_height()
                        if height > 0:
                            ax.annotate(f'{height:,.0f}',
                                        xy=(bar.get_x() + bar.get_width() / 2, height),
                                        xytext=(0, 5),
                                        textcoords="offset points",
                                        ha='center',
                                        fontsize=7)
            ax.set_xticks([p + (len(groups) - 1) * width / 2 for p in x_pos])
            ax.set_xticklabels(x_labels, rotation=45 if len(x_labels) > 8 else 0)
            ax.legend()
        else:
            values = df[config.y_axis[0]].tolist()
            bars = ax.bar(x_pos, values, color=self.WEIHUA_COLORS[0])
            ax.set_xticks(x_pos)
            ax.set_xticklabels(x_labels, rotation=45 if len(x_labels) > 8 else 0)
            if config.show_data_labels:
                for bar in bars:
                    height = bar.get_height()
                    ax.annotate(f'{height:,.0f}',
                                xy=(bar.get_x() + bar.get_width() / 2, height),
                                xytext=(0, 5),
                                textcoords="offset points",
                                ha='center')

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_ylabel(config.y_axis[0])
        fig.tight_layout()
        return fig

    def _render_stacked_bar(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(12, 6))
        x_labels = df[config.x_axis].unique().tolist()
        groups = df[config.group_by].unique() if config.group_by else []

        bottom = np.zeros(len(x_labels))
        for i, group_name in enumerate(groups):
            group_data = df[df[config.group_by] == group_name]
            values = group_data.set_index(config.x_axis)[config.y_axis[0]].reindex(x_labels).fillna(0).values
            bars = ax.bar(
                x_labels,
                values,
                bottom=bottom,
                label=str(group_name),
                color=self.WEIHUA_COLORS[i % len(self.WEIHUA_COLORS)]
            )
            bottom += values

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_ylabel(config.y_axis[0])
        ax.legend()
        plt.xticks(rotation=45 if len(x_labels) > 8 else 0)
        fig.tight_layout()
        return fig

    def _render_horizontal_bar(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(10, 8))
        y_labels = df[config.x_axis].astype(str).tolist()
        values = df[config.y_axis[0]].tolist()

        bars = ax.barh(y_labels, values, color=self.WEIHUA_COLORS[0])
        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_xlabel(config.y_axis[0])

        if config.show_data_labels:
            for bar in bars:
                width = bar.get_width()
                ax.annotate(f'{width:,.0f}',
                            xy=(width, bar.get_y() + bar.get_height() / 2),
                            xytext=(5, 0),
                            textcoords="offset points",
                            va='center')

        fig.tight_layout()
        return fig

    def _render_pie(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(10, 8))
        labels = df[config.x_axis].astype(str).tolist()
        sizes = df[config.y_axis[0]].tolist()

        colors = self.WEIHUA_COLORS[:len(labels)]
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct='%1.1f%%',
            colors=colors,
            startangle=90
        )

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        fig.tight_layout()
        return fig

    def _render_doughnut(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(10, 8))
        labels = df[config.x_axis].astype(str).tolist()
        sizes = df[config.y_axis[0]].tolist()

        colors = self.WEIHUA_COLORS[:len(labels)]
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct='%1.1f%%',
            colors=colors,
            startangle=90,
            wedgeprops=dict(width=0.5)
        )

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        fig.tight_layout()
        return fig

    def _render_scatter(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(10, 8))

        if config.group_by:
            for i, (name, group) in enumerate(df.groupby(config.group_by, observed=True)):
                ax.scatter(
                    group[config.x_axis],
                    group[config.y_axis[0]],
                    label=str(name),
                    color=self.WEIHUA_COLORS[i % len(self.WEIHUA_COLORS)],
                    alpha=0.7
                )
            ax.legend()
        else:
            ax.scatter(
                df[config.x_axis],
                df[config.y_axis[0]],
                color=self.WEIHUA_COLORS[0],
                alpha=0.7
            )

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_xlabel(config.x_axis)
        ax.set_ylabel(config.y_axis[0])
        fig.tight_layout()
        return fig

    def _render_area(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(12, 6))

        if config.group_by:
            for i, (name, group) in enumerate(df.groupby(config.group_by, observed=True)):
                ax.fill_between(
                    range(len(group)),
                    group[config.y_axis[0]].values,
                    alpha=0.6,
                    label=str(name),
                    color=self.WEIHUA_COLORS[i % len(self.WEIHUA_COLORS)]
                )
            ax.set_xticks(range(len(df[config.x_axis].unique())))
            ax.set_xticklabels(df[config.x_axis].unique().astype(str), rotation=45 if len(df) > 8 else 0)
            ax.legend()
        else:
            ax.fill_between(
                range(len(df)),
                df[config.y_axis[0]].values,
                alpha=0.6,
                color=self.WEIHUA_COLORS[0]
            )
            ax.set_xticks(range(len(df)))
            ax.set_xticklabels(df[config.x_axis].astype(str), rotation=45 if len(df) > 8 else 0)

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_ylabel(config.y_axis[0])
        fig.tight_layout()
        return fig

    def _render_radar(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig = plt.figure(figsize=(10, 8))
        ax = fig.add_subplot(111, projection='polar')

        categories = df[config.x_axis].astype(str).tolist()
        values = df[config.y_axis[0]].tolist()

        num_vars = len(categories)
        angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
        values += values[:1]
        angles += angles[:1]

        ax.plot(angles, values, color=self.WEIHUA_COLORS[0], linewidth=2, marker='o', markersize=5)
        ax.fill(angles, values, color=self.WEIHUA_COLORS[0], alpha=0.25)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories)
        ax.set_title(config.name, fontsize=14, fontweight='bold', pad=20)
        fig.tight_layout()
        return fig

    def _render_box(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(12, 6))

        if config.group_by:
            groups = [group[config.y_axis[0]].values for _, group in df.groupby(config.group_by, observed=True)]
            labels = [str(name) for name in df[config.group_by].unique()]
            ax.boxplot(groups, labels=labels)
        else:
            groups = [group[config.y_axis[0]].values for _, group in df.groupby(config.x_axis, observed=True)]
            labels = df[config.x_axis].unique().astype(str).tolist()
            ax.boxplot(groups, labels=labels)

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        ax.set_ylabel(config.y_axis[0])
        plt.xticks(rotation=45 if len(labels) > 8 else 0)
        fig.tight_layout()
        return fig

    def _render_heatmap(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax = plt.subplots(figsize=(12, 8))

        if config.group_by:
            pivot = df.pivot_table(
                index=config.group_by,
                columns=config.x_axis,
                values=config.y_axis[0],
                aggfunc=config.aggregation,
                fill_value=0
            )
        else:
            pivot = df.pivot_table(
                index=config.x_axis,
                columns=config.y_axis[0],
                aggfunc='count',
                fill_value=0
            )

        im = ax.imshow(pivot.values, cmap='YlOrRd', aspect='auto')
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels(pivot.columns.astype(str), rotation=45)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels(pivot.index.astype(str))

        for i in range(len(pivot.index)):
            for j in range(len(pivot.columns)):
                text = ax.text(j, i, f"{pivot.values[i, j]:,.0f}",
                               ha="center", va="center", color="black", fontsize=8)

        ax.set_title(config.name, fontsize=14, fontweight='bold')
        fig.colorbar(im, ax=ax)
        fig.tight_layout()
        return fig

    def _render_combo(self, df: pd.DataFrame, config: ChartConfig) -> plt.Figure:
        fig, ax1 = plt.subplots(figsize=(12, 6))

        x_labels = df[config.x_axis].astype(str).tolist()
        x_pos = range(len(x_labels))

        color1 = self.WEIHUA_COLORS[0]
        color2 = self.WEIHUA_COLORS[5]

        bars = ax1.bar(x_pos, df[config.y_axis[0]].values, color=color1, alpha=0.7, label=config.y_axis[0])
        ax1.set_xlabel(config.x_axis)
        ax1.set_ylabel(config.y_axis[0], color=color1)
        ax1.set_xticks(x_pos)
        ax1.set_xticklabels(x_labels, rotation=45 if len(x_labels) > 8 else 0)

        if config.y2_axis and config.y2_axis[0] in df.columns:
            ax2 = ax1.twinx()
            ax2.plot(x_pos, df[config.y2_axis[0]].values, color=color2, marker='o', linewidth=2, label=config.y2_axis[0])
            ax2.set_ylabel(config.y2_axis[0], color=color2)

        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels() if config.y2_axis and config.y2_axis[0] in df.columns else ([], [])
        ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right')

        ax1.set_title(config.name, fontsize=14, fontweight='bold')
        fig.tight_layout()
        return fig

    def _generate_summary(self, df: pd.DataFrame, config: ChartConfig) -> str:
        y_col = config.y_axis[0]
        total = df[y_col].sum()
        mean = df[y_col].mean()
        max_val = df[y_col].max()
        min_val = df[y_col].min()

        summary = f"{config.name}: 共{len(df)}项数据，总计{total:,.0f}，均值{mean:,.0f}，最高{max_val:,.0f}，最低{min_val:,.0f}"
        return summary

    def _mark_anomalies(self, df: pd.DataFrame, config: ChartConfig) -> list:
        return []
