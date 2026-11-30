---
# Leave the homepage title empty to use the site title
title: ''
date: 2022-10-24
type: landing

design:
  # Default section spacing
  spacing: '6rem'

sections:
  - block: resume-biography-3
    id: home-intro
    content:
      # Choose a user profile to display (a folder name within `content/authors/`)
      username: me
      text: |
        Hi there! I am a final-year PhD student at the [Department of Atmospheric and Oceanic Sciences](https://www.atmos.pku.edu.cn/), [Peking University](https://www.pku.edu.cn/), under the supervision of [Prof. Daniel Koll](https://danielkoll.github.io/). I am currently seeking _postdoctoral opportunities_ in exoplanet atmospheres, habitability, planetary evolution, and related areas. I received my BSc in Physics and Astronomy from [Wuhan University](https://www.whu.edu.cn/) in 2022. From May to November 2026, I am also a visiting PhD student at the [Institute of Astronomy](https://www.ast.cam.ac.uk/), [University of Cambridge](https://www.cam.ac.uk/).

        I have been longing for the universe and space since I was a child. This passion led me to choose physics as my major in college, where I was fortunate to join the Qibin (启斌) Astronomy Program and gained some hands-on experience in modeling strong gravitational lensing. Later by chance, I got to know and fell in love with the field of [exoplanets](https://en.wikipedia.org/wiki/Exoplanet), the worlds beyond the Solar System. 

        Now I work on the [**atmospheres of exoplanets**](/research/), mainly the small terrestrial ones. As of February 2026, there are 6,100 confirmed exoplanets, yet characterizing their atmospheres remains a challenge in modern astronomy. Nevertheless, atmospheric studies, including the chemistry and dynamics, are of central importance. Atmospheres provide crucial insights into how exoplanets form and evolve over time, which in turn help better understand Solar System planets. Atmospheres of exoplanets are diverse and make some of them potentially habitable for life.
      button:
        text: Download CV
        url: uploads/cv_06_2026.pdf
      headings:
        about: About Me
        education: '' # read from me.yaml
        interests: ''
    design:
      # Keep the galaxy treatment local to this section in either site theme.
      background:
        text_color_light: true
        image:
          filename: background.jpg
          parallax: false

      # Name heading sizing to accommodate long or short names
      name:
        size: md # Options: xs, sm, md, lg (default), xl

      # Avatar customization
      avatar:
        size: medium # Options: small (150px), medium (200px, default), large (320px), xl (400px), xxl (500px)
        shape: circle # Options: circle (default), square, rounded

  - block: markdown
    id: home-topics
    content:
      title: Research interests
      text: |
        {{< planet-population >}}
---
