---
title: Tools
type: landing
layout: academic
params:
  intro: I use models of different complexity to connect atmospheric circulation and radiative transfer with telescope observations and planetary evolution.
  jump:
    - title: Research software I develop
      id: research-software
    - title: Community models and tools
      id: community-tools
---

## Research software I develop {#research-software}

### SocSpecGen and the non-gray GCM pipeline

I led the development of a high-temperature opacity workflow for 55 Cancri e and implemented it in Isca–SOCRATES. The workflow starts from molecular line lists, checks correlated-k coefficients against line-by-line radiative transfer, and uses those coefficients in three-dimensional climate simulations. [Line-by-line comparison (Appendix A.3)](https://arxiv.org/html/2606.12116v1#A1.SS3)

[SocSpecGen](https://github.com/ruizhizhan/SocSpecGen) is my open-source Python toolkit for building custom SOCRATES spectral files. It prepares stellar spectra and assembles molecular opacity, ultraviolet absorption, and collision-induced absorption data for shortwave and longwave radiative transfer.

[Modeling pipeline](/research/hot_gcm/) · [55 Cancri e study](/research/55cnce/)

## Community models and tools {#community-tools}

### Atmospheric circulation and climate

- [Isca](https://execlim.github.io/Isca/) is the general circulation modeling framework I use for hot, synchronously rotating rocky planets.
- [SOCRATES](https://code.metoffice.gov.uk/trac/socrates) supplies the radiative transfer in my Isca simulations. The Met Office develops and maintains the code.
- [ExoCAM](https://github.com/storyofthewolf/ExoCAM) is the global climate model I used to study circulation and habitability around white dwarfs. [ExoRT](https://github.com/storyofthewolf/ExoRT) is its radiative-transfer companion.

### Opacities, radiative transfer, and observables

- [ExoMol](https://www.exomol.com/) provides high-temperature molecular line lists. [ExoCross](https://exocross.readthedocs.io/en/latest/) converts line lists into absorption cross sections.
- [PyExoCross](https://pyexocross.readthedocs.io/en/latest/) is a Python adaptation of ExoCross that generates spectra and absorption cross sections from atomic and molecular line lists.
- [line racer](https://line-racer.readthedocs.io/en/latest/index.html) computes high-resolution opacities from atomic and molecular line lists and supports parallel calculations with MPI.
- [PyRADS](https://github.com/danielkoll/PyRADS) provides line-by-line radiative transfer for checking my correlated-k calculations. [Exo-k](https://perso.astrophy.u-bordeaux.fr/~jleconte/exo_k-doc/getting_started.html) provides tools for manipulating opacity tables and solving radiative-transfer problems.
- The [NASA Planetary Spectrum Generator](https://psg.gsfc.nasa.gov/) is a community tool for synthesizing and interpreting planetary spectra.

### Coupled planetary evolution

- [PROTEUS](https://proteus-framework.org/) is a modular framework for simulating the coupled evolution of rocky planet interiors and atmospheres. In our magma-ocean study, I used PROTEUS to model long-term cooling and test its sensitivity to magma-to-surface thermal resistance. I used Isca to simulate day–night atmospheric circulation at four stages of each evolution track.
- [AGNI](https://github.com/nichollsh/AGNI) is a radiative–convective model for rocky planet atmospheres. I maintain a [working fork](https://github.com/ruizhizhan/AGNI) for my research.
