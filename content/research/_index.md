---
title: Research
date: 2026-06-30
type: landing
layout: academic-research
description: Atmospheric circulation, JWST characterization, and the evolution of rocky worlds.
params:
  topics:
    - title: Climate and habitability
      anchor: wd-extension
      summary: How do rotation and atmospheric circulation shape the climates and habitability of rocky planets?
    - title: Atmospheric characterization
      anchor: hot-extension
      summary: What can thermal emission reveal about rocky exoplanet atmospheres?
    - title: Planetary evolution
      anchor: evolution
      summary: How do rocky planets and their atmospheres evolve together?
  projects:
    - title: Reinterpreting the atmosphere of 55 Cancri e
      index_title: 55 Cancri e
      anchor: hot-extension
      theme: Atmospheric characterization
      summary: I developed high-temperature opacities for a 3D general circulation model of 55 Cancri e. Among the cloud-free scenarios we tested, the JWST spectra favored atmospheres with surface pressures of at least 10 bar and CO₂ volume mixing ratios of at least 1%.
      detail: The model accounts for day–night heat transport and wavelength-dependent radiative transfer. The simulated atmospheric dynamics produced less secondary-eclipse variability than observed. This raises questions about what drives the variability and how the planet could sustain a thick atmosphere.
      page: /research/55cnce
      figure: GCMfit.png
      alt: Model thermal emission spectra of 55 Cancri e plotted against JWST eclipse measurements.
      caption: Simulated thermal emission from 55 Cancri e compared with JWST observations.
      links:
        - name: Journal article
          url: https://doi.org/10.3847/1538-4357/ae8198
        - name: Modeling pipeline
          page: /research/hot_gcm
    - title: Habitable climates around white dwarfs
      index_title: White dwarf habitable zone
      anchor: wd-extension
      theme: Climate and habitability
      summary: I identified a circulation regime for rapidly and synchronously rotating planets around white dwarfs. In this “bat rotation” regime, the mean equatorial flow becomes westward and the warmest surface regions shift toward the midlatitudes.
      detail: Greater dayside cloud cover and a drier stratosphere allow temperate climates at higher levels of stellar irradiation in our simulations. We used shallow-water theory to explain the transition and predicted distinct thermal phase curves.
      page: /research/wd_hz
      figure: 4rotatorTS.png
      alt: Surface temperature maps and zonal-mean wind sections for four simulated rotation periods.
      caption: Surface temperatures and zonal winds across four rotation regimes, from bat rotation at left to slow rotation at right.
      links:
        - name: Journal article
          url: https://doi.org/10.3847/1538-4357/ad54c1
  atmospheric_stability:
    title: Can thin atmospheres survive on hot rocky planets?
    summary: In my 3D simulations of synchronously rotating rocky planets, stronger rotational effects produce cold, off-equatorial gyres on the nightside. CO₂ can start to condense within these gyres even when the mean nightside temperature stays above the frost point at the relevant CO₂ partial pressure.
  evolution:
    - title: How does the nightside affect magma-ocean cooling?
      summary: Harrison Nicholls and I co-led a study with Oliver Shorttle and Daniel D. B. Koll that combined 3D circulation simulations, coupled atmosphere–interior models, and analytical theory. For the temperate, synchronously rotating rocky planets with thick, cloud-free atmospheres that we studied, day–night temperature contrasts had little effect on magma-ocean lifetimes or atmospheric volatile inventories at solidification.
---
Earth shares an origin with Venus and Mars, yet the three planets have very different climates and atmospheres. Rocky worlds around other stars span an even wider range of irradiation, rotation rates, temperatures, and volatile inventories. I use physical models to connect those conditions to atmospheric circulation, observable spectra, and the long-term exchange of energy and volatiles between a planet’s interior, surface, and atmosphere.
