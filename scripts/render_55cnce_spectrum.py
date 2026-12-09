"""Plot the numerical eclipse spectra in Figure 2a of Zhan & Koll (2026).

From https://doi.org/10.5281/zenodo.19388488 use Supplementary_Data/Figure2/
(wavelength.npy and the six files in best_fits_panel_a/). For the observations use
Zilinskas et al.'s input_data/Hu+2024_JWST_spectra/EUREKA_NIRCAM+MIRI_spectrum.txt
and Fig2/55cnce_formodel.txt from Hu et al. (https://doi.org/10.17605/OSF.IO/2S6MD).
The NIRCam table is pinned to the revision in NIRCAM_SOURCE below.

    python scripts/render_55cnce_spectrum.py Figure2 EUREKA_NIRCAM+MIRI_spectrum.txt 55cnce_formodel.txt

Reference rendering used Python 3.12.13, NumPy 1.26.4 and Matplotlib 3.11.0.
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


SOURCE = "https://doi.org/10.5281/zenodo.19388488"
NIRCAM_SOURCE = ("https://github.com/zmantas/55-cnc-e/blob/de66ab0111142916d5695f4d1e1d6134d3b7cd91/"
                 "input_data/Hu%2B2024_JWST_spectra/EUREKA_NIRCAM%2BMIRI_spectrum.txt")
MIRI_SOURCE = "https://doi.org/10.17605/OSF.IO/2S6MD"
OUTPUT = Path(__file__).resolve().parents[1] / "assets/research-figures/55cnce-spectrum.svg"
WAVELENGTH_HASH = "3c545376d3f454f93ec9f3bb825d7cb255d7eb10d8ec77e65281d0007acc07d1"
NIRCAM_HASH = "aa2a60c63cdd3dd6af284084a129832f10b8bbbf52bbb02fc4491df054533c54"
MIRI_HASH = "98452051f80902dd1db2e48c7efdbad061efe652dec0bf1c9d9e1b7113673718"
MODELS = (
    ("Pure CO₂", "co2", "55cnce_1e7pa_1e0co2", "dc6295e3b2db80a495761998abfec7e5cb6b5e5915c64488694746852d27919e"),
    ("CO₂–CO", "co2-co", "55cnce_1e7pa_1e-2co2_co", "672f4c3d239f9d8506172e150c52ead917f17f8bc09ad86c60fb03623ae8bf05"),
    ("CO₂–N₂", "co2-n2", "55cnce_1e7pa_1e-1co2_n2", "84c30a75c2d84ae63d742259c330a46a9654d37bff4d47a772327309ee372457"),
    ("Pure CO", "co", "55cnce_1e7pa_1e0co", "fc53cd0ec4968dc474a605ec15f4a7103f2c98b81e5f7357a86730ae195df25f"),
    ("Pure H₂O", "h2o", "55cnce_1e6pa_1e0h2o", "7312500ea241d6ef44294834613e86ced68f009dde8b1b02780df7e24f8f8644"),
    ("Blackbody (1712 K)", "blackbody", "blackbody_best_fit", "adceecb1a0793b74a766c9c3b434a18c33408321858424680b86d6de17dc05db"),
)
# Corresponding light- and dark-paper inks. The model order follows the paper.
PALETTE = {
    "co2": ("#237953", "#75d2a7"), "co2-co": ("#bf3256", "#ff829b"),
    "co2-n2": ("#794ab4", "#bd95ff"), "co": ("#a86b0c", "#f4c268"),
    "h2o": ("#3166b5", "#87afff"), "blackbody": ("#636e78", "#bec4cf"),
    "nircam": ("#414c58", "#c4d0db"), "ink": ("#182333", "#eef0f5"),
    "paper": ("#faf9f7", "#121b29"),
}


def checked_input(path, expected_hash):
    # The archive's scalar dictionaries use pickle. Verify the exact published
    # bytes before NumPy opens them, including when the input is supplied locally.
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError(f"Input differs from the published dataset: {path.name}")
    return io.BytesIO(raw)


def observations(nircam_path, miri_path):
    # Both releases give wavelengths in µm and eclipse depths and errors in ppm.
    eureka = np.loadtxt(checked_input(nircam_path, NIRCAM_HASH), skiprows=1)
    nircam = eureka[eureka[:, 0] < 5]
    hu_lines = checked_input(miri_path, MIRI_HASH).read().decode("ascii").splitlines()
    miri = np.loadtxt(hu_lines[hu_lines.index("MIRI") + 1:])
    for table, count in ((nircam, 30), (miri, 9)):
        if (table.shape != (count, 6) or not np.isfinite(table).all()
                or np.any(np.diff(table[:, 0]) <= 0) or np.any(table[:, [1, 2, 4, 5]] <= 0)):
            raise ValueError("Invalid wavelength, eclipse depth or uncertainty in observation table")
    # The NIRCam depths are relative. Figure 2a places their unweighted mean at 62 ppm.
    nircam[:, 3] += 62 - nircam[:, 3].mean()
    return nircam, miri


def render(model_dir, nircam_path, miri_path, output):
    wave = np.load(checked_input(model_dir / "wavelength.npy", WAVELENGTH_HASH), allow_pickle=False)
    if wave.ndim != 1 or not np.isfinite(wave).all() or not np.all(np.diff(wave) > 0):
        raise ValueError("Expected a finite, increasing wavelength grid in micrometers")
    left, right = np.searchsorted(wave, (3.5, 12))
    if left == 0 or right == len(wave):
        raise ValueError("The model wavelengths do not bracket the plotted range")
    visible = slice(left - 1, right + 1)
    nircam, miri = observations(nircam_path, miri_path)
    miri_bins = [(wave >= center - low) & (wave <= center + high) for center, low, high in miri[:, :3]]
    if not all(mask.any() for mask in miri_bins):
        raise ValueError("A MIRI bin contains no model wavelengths")
    ink, paper = PALETTE["ink"][0], PALETTE["paper"][0]
    mpl.rcParams.update({"font.family": "sans-serif", "font.weight": "bold", "svg.fonttype": "none",
                         "svg.hashsalt": "55cnce-figure-2a", "path.simplify": False,
                         "text.color": ink, "axes.labelcolor": ink, "axes.edgecolor": ink,
                         "xtick.color": ink, "ytick.color": ink})
    fig, ax = plt.subplots(figsize=(7.2, 4.95), facecolor=paper)
    fig.subplots_adjust(left=0.125, bottom=0.35, right=0.974, top=0.967)
    ax.set_facecolor(paper)
    handles = []
    for label, key, case, digest in MODELS:
        source = checked_input(model_dir / "best_fits_panel_a" / f"{case}.npy", digest)
        depth = np.load(source, allow_pickle=True).item()["spectra"]
        if depth.shape != wave.shape or not np.isfinite(depth).all():
            raise ValueError(f"Invalid eclipse-depth array in {case}")
        color = PALETTE[key][0]
        handle, = ax.plot(wave[visible], depth[visible], color=color, lw=1.85, label=label,
                          solid_capstyle="round")
        # The panel's colored points are the mean model samples in each MIRI bin.
        binned = [depth[mask].mean() for mask in miri_bins]
        ax.plot(miri[:, 0], binned, linestyle="none", marker="o", markersize=4.6,
                color=color, markeredgewidth=0)
        handles.append(handle)

    instruments = []
    for label, table, color, size, width in (
        ("JWST NIRCam (62 ppm offset)", nircam, PALETTE["nircam"][0], 3.3, 1.35),
        ("JWST MIRI", miri, ink, 5.5, 1.85),
    ):
        # Panel a uses the tabulated lower 1σ error for both arms of each error bar.
        instruments.append(ax.errorbar(table[:, 0], table[:, 3], xerr=table[:, 1:3].T,
                                       yerr=table[:, 4], fmt="o", markersize=size, elinewidth=width,
                                       markeredgewidth=0, color=color, label=label, zorder=4))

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
                "Description": "Five Isca/SOCRATES eclipse spectra and the 1712 K blackbody reference "
                               "from the Figure2 numerical archive of Zhan & Koll (2026). "
                               f"The JWST measurements are from Hu et al. (2024), {MIRI_SOURCE}. "
                               f"The NIRCam reduction is from Zilinskas et al. (2025), {NIRCAM_SOURCE}."})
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
    parser.add_argument("model_dir", type=Path, help="Supplementary_Data/Figure2 from Zenodo")
    parser.add_argument("nircam", type=Path, help="EUREKA_NIRCAM+MIRI_spectrum.txt")
    parser.add_argument("miri", type=Path, help="Hu et al. Fig2/55cnce_formodel.txt")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.model_dir, args.nircam, args.miri, args.output)
