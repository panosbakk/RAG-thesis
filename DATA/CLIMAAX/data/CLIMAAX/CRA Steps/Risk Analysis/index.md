---
source: "CLIMAAX Handbook"
collection: "CRA Steps"
section: "Risk Analysis"
subsection: ""
hierarchy: ["Risk Analysis"]
level: 1
title: "Risk Analysis"
url: "https://handbook.climaax.eu/CRA_steps/analysis/risk_analysis.html"
scraped_at: "2026-11-18T12:50:49.630Z"
code_included: true
---

# Risk Analysis

[![../../\_images/il\_framework\_ToolboxSteps\_FigB\_Risk\_Analysis\_ring.png](https://handbook.climaax.eu/_images/il_framework_ToolboxSteps_FigB_Risk_Analysis_ring.png)](https://handbook.climaax.eu/_images/il_framework_ToolboxSteps_FigB_Risk_Analysis_ring.png)

Once the [_Risk Exploration_](https://handbook.climaax.eu/CRA_steps/exploration/risk_exploration.html) is completed, the next step is to apply the risk workflow and scenario decisions in the _Risk Analysis_ to estimate risk in a given region. The risk workflows consider four main steps to calculate a region’s individual Climate Risk: _Prepare application_, _choose and access data_, _estimate the hazard_ and _combine with exposure and vulnerability data_. A suitable software environment (e.g., a Python installation) and technical knowledge (e.g., of Python or similar modelling tools and GitHub) is needed for the application of the risk analysis workflows.

[YouTube video player](https://www.youtube-nocookie.com/embed/FHQjErDM1X0?si=1GDyc1TAGeCSJ9fi)

Tip

Successful CLIMAAX applicants can run the workflows on the [CLIMAAX JupyterHub](https://handbook.climaax.eu/resources/jupyterhub/info.html). In this environment, all workflows are readily available together with the necessary software.

For **setting the environment** of the selected workflow the user can find all the necessary information in the respective workflow. For this, the user can follow the instructions provided in the workflow repositories on [GitHub](https://github.com/CLIMAAX) and here in the Handbook ([How to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html)).

**Accessing data** on hazard, exposure, and vulnerability requires a decision on whether to use precalculated European/large-scale datasets available in the CLIMAAX Handbook about hazard (e.g. wildfire, flood water depth, and heatwave), exposure (e.g. population, critical infrastructure), and vulnerability (e.g. GDP) or to implement [own local data](https://handbook.climaax.eu/CRA_steps/beforeyoustart/technical_choices.html#framework-ownlocaldata). The latter requires advanced users, while basic users can benefit from data provided through workflows. Once this is completed, it is possible to visualize the maps of hazard, exposure, and vulnerability to have a preliminary idea of the hotspots areas potentially affected by high risk.

The **Hazard** can be estimated either through precalculated, large-scale European hazard maps or through individual, local data hazard maps. As climate risk not only depends on climate-related hazards but also on the exposure and vulnerability of a region/society to the respective hazard, the final step combines hazard data with **Exposure and Vulnerability** to assess risk according to the equation:

> Risk = Hazard × Exposure × Vulnerability

Different visualisation options can describe the risk estimation ([Fig. 7](https://handbook.climaax.eu/CRA_steps/analysis/risk_analysis.html#framework-visexamples)): For example, risk can be visualised through a risk map with different colors (e.g., green low risk, red high risk), a map showing exposed population or a diagram of changes of exposed population for a certain area and specific risk categories (e.g. time series of population exposed to high drought risk). More details about the Risk Analysis step, risk workflows, and risk visualization are reported in the CLIMAAX [Deliverable 2.4](https://files.cmcc.it/climaax/CLIMAAX_D2.4.pdf).

![../../\_images/framework\_visexamples.png](https://handbook.climaax.eu/_images/framework_visexamples.png)

Fig. 7 Examples of the different outputs from the three risk assessment approaches with **A** drought risk indexing, **B** coastal flood damage, and **C** drought exposed population. Credit: CLIMAAX consortium.

Event-based Climate Storylines

Event-based physical climate storylines (or in brief: climate event storylines) are a complementary approach to produce climate information relevant for decision making. You can find more information on this qualitative risk analysis option [here](https://files.cmcc.it/climaax/Deliverables/CLIMAAX_D1.4_Climate%20Risk%20Assessment%20Framework_revised.pdf).

Tip

Including the estimation of current climate risk of the respective hazard can serve as a baseline for tracking future trends, which is relevant for the Monitoring and Evaluation step of the CRA.
