"""Headless black-and-white figures and their source tables (C04)."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

__all__ = ("render_figures",)

_STYLES = (
    ("black", "-", "o"),
    ("0.25", "--", "s"),
    ("0.45", ":", "^"),
)


def render_figures(bundle, out_dir: str | Path) -> list[dict[str, object]]:
    """Render each figure spec to SVG, 300 dpi PNG and a source CSV."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[dict[str, object]] = []

    for spec in _get(bundle, "figures") or ():
        name = str(spec["name"])
        series = list(spec.get("series", ()))
        fig, ax = plt.subplots(figsize=(7.2, 3.6), layout="constrained")

        for (label, months, values), style in zip(series, _STYLES, strict=False):
            if len(months) != len(values):
                raise ValueError(f"{name}: month and value lengths differ")
            y = [float("nan") if value is None else value for value in values]
            color, linestyle, marker = style
            ax.plot(
                months, y, color=color, linestyle=linestyle, marker=marker,
                markersize=4, linewidth=1.4, label=label,
            )

        ax.set_title(str(spec.get("title", name)))
        ax.set_ylabel(str(spec.get("ylabel", "")))
        ax.grid(axis="y", color="0.85")
        if series:
            ax.legend()

        svg = out / f"{name}.svg"
        png = out / f"{name}.png"
        source = out / f"{name}.csv"
        fig.savefig(svg)
        fig.savefig(png, dpi=300)
        plt.close(fig)
        _write_source(source, series)

        written.append(
            {
                "kind": "figure",
                "name": name,
                "svg": svg.name,
                "png": png.name,
                "source": source.name,
                "points": sum(len(values) for _, _, values in series),
            }
        )
    return written


def _get(bundle, name: str):
    if isinstance(bundle, dict):
        return bundle.get(name, ())
    return getattr(bundle, name, ())


def _write_source(path: Path, series) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("label", "month", "value"))
        for label, months, values in series:
            for month, value in zip(months, values):
                writer.writerow((label, month, "" if value is None else value))
