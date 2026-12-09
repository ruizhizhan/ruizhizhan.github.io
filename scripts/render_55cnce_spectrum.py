"""Render the homepage spectrum from the vector paths in Zhan & Koll (2026), Fig. 2a.

Extract 55cnce_fig2_review.pdf from https://arxiv.org/src/2606.12116v1 and run
    python scripts/render_55cnce_spectrum.py /path/to/55cnce_fig2_review.pdf
Reference rendering used Python 3.12.13, pypdf 6.21.4, NumPy 1.26.4 and Matplotlib 3.11.0.
"""

import argparse
import hashlib
import io
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pypdf import PdfReader


SOURCE = "https://arxiv.org/src/2606.12116v1"
SOURCE_HASH = "3e82808e5bb8254ada99215f320c7dfb1e2b57e4eb0eeb92a4b72540617682e5"
OUTPUT = Path(__file__).resolve().parents[1] / "assets/research-figures/55cnce-spectrum.svg"
# Figure 2a's clipping rectangle in PDF points. Its linear axes run from
# 3.5 to 12 micrometers and 0 to 180 ppm. PDF y increases upwards.
PANEL = (63.85625, 491.115625, 669.6, 387.2)
MODELS = ("Pure CO₂", "CO₂–CO", "CO₂–N₂", "Pure CO", "Pure H₂O", "Blackbody (1712 K)")
# Corresponding light- and dark-paper inks. The model order follows the paper.
PALETTE = {
    "co2": ("#237953", "#75d2a7"), "co2-co": ("#bf3256", "#ff829b"),
    "co2-n2": ("#794ab4", "#bd95ff"), "co": ("#a86b0c", "#f4c268"),
    "h2o": ("#3166b5", "#87afff"), "blackbody": ("#636e78", "#bec4cf"),
    "nircam": ("#414c58", "#c4d0db"), "ink": ("#182333", "#eef0f5"),
    "paper": ("#faf9f7", "#121b29"),
}


def data_layers(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("Expected the figure PDF from arXiv:2606.12116v1")
    # Only the plotted artists use the panel's clipping rectangle. The axes,
    # legend, and fit-statistic tables are painted outside these graphics states.
    layers, stack = [], []
    active = None
    for operands, op in PdfReader(source).pages[0].get_contents().operations:
        if op == b"q":
            stack.append(active)
        elif op == b"Q":
            active = stack.pop()
        elif op == b"re" and tuple(map(float, operands)) == PANEL:
            active = []
            layers.append(active)
        if active is not None:
            active.append((op, operands))
    if len(layers) != 18:
        raise ValueError("Unexpected Figure 2a artist layout")
    return layers


def axis_values(points):
    return (np.asarray(points, dtype=float) - PANEL[:2]) * (np.array([8.5, 180]) / PANEL[2:]) + [3.5, 0]


def vertices(layer, operators):
    return axis_values([v for op, v in layer if op in operators])


def markers(layer):
    # Matplotlib places each marker with a translation from the previous marker.
    matrices = np.array([v for op, v in layer if op == b"cm"], dtype=float)
    if not np.all(matrices[:, :4] == [1, 0, 0, 1]):
        raise ValueError("Expected translations for the model and observation markers")
    return axis_values(np.cumsum(matrices[:, 4:], axis=0))


def error_extent(layer, centers, axis):
    start, end = (vertices(layer, [op]) for op in (b"m", b"l"))
    np.testing.assert_allclose(start[:, 1-axis], centers[:, 1-axis], atol=1e-6)
    np.testing.assert_allclose(end[:, 1-axis], centers[:, 1-axis], atol=1e-6)
    return np.array([centers[:, axis] - start[:, axis], end[:, axis] - centers[:, axis]])


def render(source, output):
    layers = data_layers(source)
    ink, paper = PALETTE["ink"][0], PALETTE["paper"][0]
    mpl.rcParams.update({"font.family": "sans-serif", "font.weight": "bold", "svg.fonttype": "none",
                         "svg.hashsalt": "55cnce-figure-2a", "path.simplify": False,
                         "text.color": ink, "axes.labelcolor": ink, "axes.edgecolor": ink,
                         "xtick.color": ink, "ytick.color": ink})
    fig, ax = plt.subplots(figsize=(7.2, 4.95), facecolor=paper)
    fig.subplots_adjust(left=0.125, bottom=0.35, right=0.974, top=0.967)
    ax.set_facecolor(paper)
    handles = []
    for i, (label, key) in enumerate(zip(MODELS, ("co2", "co2-co", "co2-n2", "co", "h2o", "blackbody"))):
        line, bins = vertices(layers[6+i], [b"m", b"l"]), markers(layers[i])
        color = PALETTE[key][0]
        handle, = ax.plot(*line.T, color=color, lw=1.85, label=label, solid_capstyle="round")
        ax.plot(*bins.T, linestyle="none", marker="o", markersize=4.6, color=color, markeredgewidth=0)
        handles.append(handle)

    instruments = []
    for i, (label, color, size, width) in enumerate((("JWST NIRCam (62 ppm offset)", PALETTE["nircam"][0], 3.3, 1.35),
                                                       ("JWST MIRI", ink, 5.5, 1.85))):
        points = markers(layers[16+i])
        xerr = error_extent(layers[12+2*i], points, 0)
        yerr = error_extent(layers[13+2*i], points, 1)
        instruments.append(ax.errorbar(*points.T, xerr=xerr, yerr=yerr, fmt="o", markersize=size,
                                       elinewidth=width, markeredgewidth=0, color=color, label=label, zorder=4))

    ax.set(xlim=(3.5, 12), ylim=(0, 180), xticks=range(4, 13), yticks=range(0, 181, 20))
    ax.set_xlabel("Wavelength (µm)", fontsize=15, fontweight="bold", labelpad=3)
    ax.set_ylabel("Eclipse depth (ppm)", fontsize=15, fontweight="bold", labelpad=4)
    ax.tick_params(labelsize=12.5, width=1.5, length=4, pad=3)
    for spine in ax.spines.values():
        spine.set_linewidth(1.4)
    legend = dict(frameon=False, loc="lower center", borderaxespad=0, borderpad=0,
                  handlelength=1.45, handletextpad=0.5, columnspacing=1.25,
                  prop={"size": 12.7, "weight": "bold"})
    fig.legend(handles=[handles[i] for i in (0, 3, 1, 4, 2, 5)], ncol=3,
               bbox_to_anchor=(0.52, 0.077), labelspacing=0.37, **legend)
    fig.legend(handles=instruments, ncol=2, bbox_to_anchor=(0.52, 0.012), **legend)
    buffer = io.StringIO()
    fig.savefig(buffer, format="svg", metadata={"Date": None, "Title": "55 Cancri e eclipse spectrum",
                "Creator": "scripts/render_55cnce_spectrum.py", "Source": SOURCE,
                "Description": f"Figure 2a of Zhan & Koll (2026). Input PDF SHA-256 {SOURCE_HASH}. "
                               "Five model atmospheres and a 1712 K blackbody compared with JWST eclipse depths."})
    plt.close(fig)
    # Fit the browser viewport when opened directly and inherit the site's color
    # scheme when the figure is displayed inside the highlight.
    svg = buffer.getvalue()
    overrides = []
    for name, (light, dark) in PALETTE.items():
        for prop in ("fill", "stroke"):
            svg = svg.replace(f"{prop}: {light}", f"{prop}: var(--{name}, {light})")
        overrides.append(f"--{name}: {dark}")
    css = (f":root {{ width: 100%; height: 100%; background: var(--paper, {paper}) }}\n"
           "@media (prefers-color-scheme: dark) { :root { " + "; ".join(overrides) + " } }")
    svg = svg.replace("<defs>", f'<defs>\n  <style type="text/css">{css}</style>', 1)
    ET.fromstring(svg)
    output.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.source, args.output)
