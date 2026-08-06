"""Report visualization service -- turns structured analytics + the LLM's
narrative text into a single illustrated PDF report.

Charts are built directly from the same insight dicts/lists that
``pricing_analyzer`` and ``tier_classifier`` already produce -- this service
never touches the raw DataFrame, so it keeps the same separation-of-concerns
boundary as the rest of the pipeline (main.py can hand it exactly what it
already hands to ``llm_analyzer``).
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # headless: no display backend needed on a server
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer

from src.utils.logger import get_logger

logger = get_logger(__name__)

PricingInsights = dict[str, Any]
RevenueDrivers = list[dict[str, Any]]
TieringInsights = dict[str, Any]

sns.set_theme(style="whitegrid")


class ReportVisualizerService:
    """Combine an LLM-written narrative with matplotlib/seaborn charts into a PDF."""

    def __init__(self, output_path: str | Path = "sales_report.pdf") -> None:
        self.output_path = Path(output_path)

    # plot the charts
    """Each renders a matplotlib figure to an in-memory PNG (BytesIO) so
    nothing but the final PDF ever touches disk. Each returns None if the
    insight dict doesn't have the shape it expects (e.g. still the
    placeholder fallback) -- callers skip that chart instead of crashing.
    """

    def _plot_gender_pricing(self, pricing_insights: PricingInsights) -> io.BytesIO | None:
        segments = [
            k for k, v in pricing_insights.items() if isinstance(v, dict) and "avg_price" in v
        ]
        if not segments:
            return None

        avg_prices = [pricing_insights[s]["avg_price"] for s in segments]
        median_prices = [
            pricing_insights[s].get("median_price", pricing_insights[s]["avg_price"])
            for s in segments
        ]

        fig, ax = plt.subplots(figsize=(6, 3.5))
        x = range(len(segments))
        width = 0.35
        ax.bar(
            [i - width / 2 for i in x], avg_prices, width, label="Average price", color="#2986cc"
        )
        ax.bar(
            [i + width / 2 for i in x], median_prices, width, label="Median price", color="#c90076"
        )
        ax.set_xticks(list(x))
        ax.set_xticklabels(segments)
        ax.set_ylabel("Price (AUD)")
        ax.set_title("Pricing by Customer Segment")
        ax.legend()
        fig.tight_layout()
        return self._fig_to_buffer(fig)

    def _plot_revenue_drivers(self, revenue_drivers: RevenueDrivers) -> io.BytesIO | None:
        if not revenue_drivers:
            return None

        categories = [d["category"] for d in revenue_drivers]
        shares = [d["revenue_share"] * 100 for d in revenue_drivers]

        fig, ax = plt.subplots(figsize=(6, 3.5))
        sns.barplot(x=shares, y=categories, hue=categories, palette="flare_r", legend=False, ax=ax)
        ax.set_xlabel("Revenue share (%)")
        ax.set_ylabel("")
        ax.set_title("Top Revenue-Driving Categories")
        fig.tight_layout()
        return self._fig_to_buffer(fig)

    def _plot_tiering(self, tiering_insights: TieringInsights) -> io.BytesIO | None:
        tiers = [k for k, v in tiering_insights.items() if isinstance(v, dict) and "share" in v]
        if not tiers:
            return None

        shares = [tiering_insights[t]["share"] * 100 for t in tiers]

        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.pie(
            shares,
            labels=[f"{t.title()} ({s:.1f}%)" for t, s in zip(tiers, shares, strict=True)],
            colors=sns.color_palette("viridis", len(tiers)),
            startangle=90,
        )
        ax.set_title("Pricing Tier Composition")
        fig.tight_layout()
        return self._fig_to_buffer(fig)

    @staticmethod
    def _fig_to_buffer(fig: plt.Figure) -> io.BytesIO:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150)
        plt.close(fig)
        buf.seek(0)
        return buf

    @staticmethod
    def _text_to_paragraphs(text: str, styles) -> list:
        """Turn the LLM's raw text into reportlab Paragraph flowables.

        Deliberately simple (split on blank lines, strip markdown bold
        markers) -- this is NOT a markdown parser, just enough to make the
        PDF readable regardless of exactly how the LLM formatted its output.
        """
        story: list = []
        for block in text.split("\n\n"):
            block = block.strip()
            if not block:
                continue
            block_html = block.replace("**", "").replace("\n", "<br/>")
            is_heading = block.isupper() or block.rstrip(":").isupper()
            style = styles["Heading3"] if is_heading else styles["BodyText"]
            story.append(Paragraph(block_html, style))
            story.append(Spacer(1, 8))
        return story

    def build_report(
        self,
        executive_summary: str,
        pricing_insights: PricingInsights,
        revenue_drivers: RevenueDrivers,
        tiering_insights: TieringInsights,
        title: str = "Zara Australia -- Automated Pricing & Assortment Report",
    ) -> Path:
        """Render `executive_summary` plus charts derived from the insight
        dicts into a single PDF at `self.output_path`. Returns that path."""
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(
            str(self.output_path),
            pagesize=letter,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
        )

        story: list = [Paragraph(title, styles["Title"]), Spacer(1, 16)]
        story.extend(self._text_to_paragraphs(executive_summary, styles))
        story.append(Spacer(1, 12))
        story.append(Paragraph("Supporting Charts", styles["Heading2"]))
        story.append(Spacer(1, 8))

        charts = (
            (self._plot_gender_pricing(pricing_insights), "Figure 1. Pricing by customer segment"),
            (
                self._plot_revenue_drivers(revenue_drivers),
                "Figure 2. Top revenue-driving categories",
            ),
            (self._plot_tiering(tiering_insights), "Figure 3. Pricing tier composition"),
        )
        for buf, caption in charts:
            if buf is None:
                logger.warning("Skipping chart '%s' -- insights missing expected shape", caption)
                continue
            story.append(Image(buf, width=5.5 * inch, height=3.2 * inch))
            story.append(Paragraph(caption, styles["Italic"]))
            story.append(Spacer(1, 16))

        doc.build(story)
        logger.info("Illustrated report written to %s", self.output_path)
        return self.output_path
