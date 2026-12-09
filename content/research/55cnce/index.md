---
title: Interpreting thermal emission from 55 Cancri e
type: page
# Summary for the homepage list view
summary: Using a non-gray 3D general circulation model to reinterpret JWST observations of 55 Cancri e.

tags:
  - Exoplanets
  - GCM
  - 55 Cancri e
  - JWST

date: "2025-05-20T00:00:00Z"

# 1. Featured setting
featured: true

# 2. Featured Image (Thumbnails)
# Ensure 'exoplanet_distribution.png' is in static/images/
image:
  caption: 'Non-gray General Circulation Model'
  focal_point: Smart
  preview_only: false # Set to true if you don't want the image at the top of this article

# 3. Tool/Resource Buttons (Optional)
links:
  - name: arXiv
    url: https://arxiv.org/abs/2606.12116
  - name: ExoMol
    url: https://www.exomol.com/
  - name: SocSpecGen
    url: https://github.com/ruizhizhan/SocSpecGen
  - name: Figure data
    url: https://doi.org/10.5281/zenodo.19388488
  - name: Isca GCM
    url: https://execlim.github.io/Isca/
  - name: SOCRATES
    url: https://code.metoffice.gov.uk/trac/socrates
toc: false
---

JWST eclipse spectroscopy suggests that 55 Cancri e has an atmosphere rich in CO or CO<sub>2</sub>. Repeated observations also show large changes in secondary-eclipse depth. [Hu et al. 2024](https://doi.org/10.1038/s41586-024-07432-x) · [Patel et al. 2024](https://arxiv.org/abs/2407.12898)

{{< figure src="/images/JWST_spec.png" caption="Thermal emission spectrum of 55 Cancri e ([Hu et al. 2024](https://doi.org/10.1038/s41586-024-07432-x)). The best-fit models are a blackbody or a CO<sub>2</sub>&ndash;N<sub>2</sub>, CO<sub>2</sub>&ndash;CO, or CO-only atmosphere with varied composition and pressure&ndash;temperature profiles." width="95%" >}}

I developed high-temperature correlated-k opacity tables to extend our [non-gray 3D general circulation model](/research/hot_gcm/) to the extreme temperatures of 55 Cancri e. Using this model, we revisited constraints from earlier 1D analyses of the JWST eclipse spectra while simulating day–night heat redistribution and wavelength-dependent radiative transfer together.

{{< project-figure >}}

The NIRCam eclipse depths are relative. We show them with a mean depth of 62 ppm, as in the paper. [NIRCam reduction](https://doi.org/10.1051/0004-6361/202554062) · [Full paper figure with fit statistics](https://arxiv.org/html/2606.12116v1#S3.F2)

Among the cloud-free atmospheric scenarios we tested, the combined NIRCam and MIRI spectra favored models with surface pressures of at least 10 bar and CO<sub>2</sub> volume mixing ratios of at least 1%. In the best-fitting simulations, day–night heat redistribution and strong mid-infrared opacity both contributed to the low dayside brightness in the MIRI band. The model comparison disfavors the thinner and CO<sub>2</sub>-poor scenarios considered in earlier 1D analyses. [Hu et al. 2024](https://doi.org/10.1038/s41586-024-07432-x) · [Zilinskas et al. 2025](https://doi.org/10.1051/0004-6361/202554062)

<video controls muted playsinline style="display: block; margin: 2rem auto 0; max-width: 95%; width: 100%;">
  <source src="/videos/gcm_simulations.mp4" type="video/mp4">
</video>

Our cloud-free simulations produced less variability in secondary-eclipse depths than JWST observed. The atmospheric constraints raise a broader question about the volatile inventory and replenishment mechanisms that could sustain a thick atmosphere over geologic timescales.


<div style="display: flex; flex-wrap: wrap; gap: 0.75rem; margin-top: 3rem;">
  <a href="/research/#hot-extension" style="align-items: center; border: 1px solid currentColor; border-radius: 8px; display: inline-flex; font-weight: 700; gap: 0.45rem; padding: 0.7rem 1rem; text-decoration: none;">← Back to Research</a>
  <a href="/research/hot_gcm/" style="align-items: center; border: 1px solid currentColor; border-radius: 8px; display: inline-flex; font-weight: 700; gap: 0.45rem; padding: 0.7rem 1rem; text-decoration: none;">Modeling Pipeline</a>
</div>
