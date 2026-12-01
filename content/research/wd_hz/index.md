---
title: Atmospheric dynamics and habitability around white dwarfs
type: page
summary: I used ExoCAM to identify a circulation regime that shifts the inner edge of the habitable zone around white dwarfs.
tags:
  - Exoplanets
  - GCM
  - White Dwarfs
  - Habitable Zone
  - Atmospheric Dynamics
date: "2024-08-20T00:00:00Z"

# Optional: External Link
# 如果你希望点击这个项目卡片直接跳转到 GitHub 或外部网站，而不是进入详情页：
# external_link: https://github.com/ruizhizhan/weather-ai

# 图片设置 (关键)
# 建议在这个文件夹里放一张 featured.png
image:
  caption: Bat Rotation Regimes
  focal_point: Smart
  preview_only: true

links:
  - name: 📄 arXiv
    url: https://arxiv.org/abs/2406.03189
  - name: 📖 Journal
    url: https://iopscience.iop.org/article/10.3847/1538-4357/ad54c1
url_code: ""
url_pdf: ""
url_slides: ""
url_video: ""

# Slides (optional).
# Associate this project with Markdown slides.
# Simply enter your slide deck's filename without extension.
# E.g. `slides = "example-slides"` references `content/slides/example-slides.md`.
# Otherwise, set `slides = ""`.
slides: ""
toc: false
---
---

[White dwarfs](https://en.wikipedia.org/wiki/White_dwarf) are compact stars with radii comparable to Earth’s and masses comparable to the Sun’s. Planets in their [habitable zones](https://science.nasa.gov/resource/what-is-the-habitable-zone/) can have orbital periods ranging from hours to several days.

Due to the small size, white dwarfs offer a unique opportunity to search nearby stellar systems for signs of life. The habitable zone around white dwarfs, however, is still poorly understood.

{{< figure src="/images/transit_sketch.jpg" caption="Illustrative transit light curves for planets orbiting a G dwarf, an M dwarf, and a white dwarf. For a non-grazing transit of a smaller planet across a uniformly bright stellar disk, the transit depth is the square of the planet-to-star radius ratio. For a hypothetical Earth-sized planet with an H<sub>2</sub>-dominated atmosphere around WD 1856+534, simulations predict detectable CH<sub>4</sub> absorption in a single JWST/NIRSpec transit. [Lin et al. 2022](https://doi.org/10.3847/2041-8213/ac4788)" width="95%" >}}

I used the ExoCAM global climate model to investigate how atmospheric circulation sets the inner edge of the habitable zone around white dwarfs. [ExoCAM](https://github.com/storyofthewolf/ExoCAM)

Earlier simulations of synchronously rotating planets suggested that the habitable zone narrows as rotation speeds up. In my simulations, that trend reversed near a rotation period of one day. In the <span style="color: #AD4344; font-weight: bold;">“bat rotation” regime</span>, the zonal-mean equatorial flow becomes westward, and the hottest surface regions shift toward the midlatitudes.

{{< figure src="/images/4rotatorTS.png" caption="Surface temperature and zonal mean zonal wind as a function of rotation period. From left to right: bat rotator (P = 0.5 days; this work), compared to a rapid rotator (P = 2 days), Rhines rotator (P = 10 days), and slow rotator (P = 20 days). Dynamical regimes for the slower rotating planets are defined as in [Haqq Misra et al. (2018)](https://iopscience.iop.org/article/10.3847/1538-4357/aa9f1f). In (a), “SP” corresponds to the substellar point. In (b), red vs. blue shading represent eastward vs. westward winds. The simulations assume a 10,000 K white dwarf and 2.12 times Earth’s instellation." width="95%" >}}

In our simulations, increased dayside cloud cover lets planets remain temperate under stronger stellar irradiation, while a drier stratosphere limits water loss. Combining our simulated inner edge with a published 1D outer edge gave a habitable zone about 50% wider in incident stellar flux than earlier 1D estimates.

{{< figure src="/images/RGHL.png" caption="Estimated rotation regimes inside the habitable zone of white dwarfs with different stellar temperatures, as a function of relative stellar flux." width="95%" >}}

We used shallow-water theory to explain the transition qualitatively and predicted distinct thermal phase curves that JWST could test. [Journal article](https://doi.org/10.3847/1538-4357/ad54c1)

<div style="margin-top: 3rem;">
  <a href="/research/#wd-extension" style="align-items: center; border: 1px solid currentColor; border-radius: 8px; display: inline-flex; font-weight: 700; gap: 0.45rem; padding: 0.7rem 1rem; text-decoration: none;">← Back to Research</a>
</div>
