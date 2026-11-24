---
source: "CLIMAAX Handbook"
collection: "CRA Steps"
section: "Risk Analysis"
subsection: "Use of scenarios in CRA"
hierarchy: ["Risk Analysis","Use of scenarios in CRA","Climate scenarios in the CLIMAAX Toolbox"]
level: 3
title: "Climate scenarios in the CLIMAAX Toolbox"
url: "https://handbook.climaax.eu/CRA_steps/analysis/scenarios/toolbox.html"
scraped_at: "2026-11-18T12:51:02.208Z"
code_included: true
---

# Climate scenarios in the CLIMAAX Toolbox

Two types of climate scenarios are currently widely used to explore future climate conditions. These are the Representative Concentration Pathways (RCPs), representing greenhouse gas concentrations, and Shared Socioeconomic Pathways (SSPs), developed around narratives of plausible trends of socioeconomic futures in the 21st century.

![../../../\_images/scenarios-narratives.png](https://handbook.climaax.eu/_images/scenarios-narratives.png)

Fig. 17 Representation of SSP narratives, RCPs and future socio-economic developments.

## Representative Concentration Pathways – RCPs

**RCPs** help us understand a range of potential futures based on different assumptions of future greenhouse gas emissions. This trend is influenced by population growth, economic activity, socio-economic developments, land-use change and binding targets in emission reductions. Combinations of these assumptions lead to different levels of future greenhouse gas emissions which are used in climate models to simulate the climate response.

RCPs are usually described in a set of four pathways that lead to different levels of ‘radiative forcing’ (the extra energy trapped in the Earth system that warms the planet) caused by humans due to the emission of greenhouse gases. The RCPs cover radiative forcing levels of 2.6, 4.5, 6 and 8.5 W/m² compared to the pre-industrial period by the end of the century. They contain relevant information such as greenhouse gas emissions, air pollutants and land use.

-   **RCP 2.6** is the low emissions scenario where we limit human-caused climate change. Carbon emissions reduce to near zero before the end of the century.
    
-   **RCP 4.5**, a medium emissions scenario, represents a future where we include measures to limit human-caused climate change. This scenario requires global carbon emissions to stabilize by end of the century.
    
-   **RCP 6.0** uses a high greenhouse gas emission rate and is a stabilization scenario where total radiative forcing is stabilized after 2100 by employment of a range of technologies and strategies for reducing greenhouse gas emissions.
    
-   **RCP 8.5**, the high emissions scenario, represents a future where there are few restrictions on emissions. Emissions continue to increase rapidly through this century, and only stabilize by 2250.
    

The RCPs have been specifically designed as input to climate models and have become fully integrated scenarios, once they are combined with different SSPs ([van Vuuren et al. 2011](https://doi.org/10.1007/s10584-011-0148-z); [van Vuuren et al. 2014](https://doi.org/10.1007/s10584-013-0906-1)).

## Future socio-economic developments

Societal factors such as urban development, infrastructure design, land-use decisions as well as policies that increase or decrease future emissions can either amplify or reduce climate-related risks. Poorly planned urban areas will suffer more from extreme weather, while well-designed cities with resilient infrastructure can better withstand these events.

Understanding how a region might develop in the future is crucial for assessing how societal choices may increase or decrease climate risks. Factors such as population growth, economic policies, and building practices can make some areas more vulnerable, while sustainable planning and adaptation measures can reduce risk. By considering these societal drivers alongside climate projections, we can create more effective strategies to minimize future harm.

There are global SSP-related datasets available for several of the above-mentioned factors that can form the basis for the socio-economic scenario analyses. However, at the national level more detailed scenario information may be present or regional scenarios can be defined based on local knowledge.

## Fully integrated scenarios – SSPs

The **Shared Socioeconomic Pathways (SSPs)** are part of the most recent IPCC6 scenario framework that refer to possible socio-economic developments instead of emissions. They describe plausible major global developments in the form of narratives that together lead to challenges for emission mitigation and adaptation to climate change in the future. Five SSP pathways have been developed by the international scientific community, allowing to explore climate change across a range of very different futures, see [Fig. 18](https://handbook.climaax.eu/CRA_steps/analysis/scenarios/toolbox.html#fig-scenarios-temperature-change):

-   **SSP1-1.9 (Sustainability)**: A low-challenge scenario aiming for carbon neutrality by mid-century, keeping warming near 1.5°C, aligned with the Paris Agreement.
    
-   **SSP1-2.6 (Middle-of-the-road development)**: Also sustainable, but with slightly higher emissions, leading to roughly 2°C warming, similar to the older RCP2.6.
    
-   **SSP2-4.5 (Inequality)**: Follows historical trends with uneven development, resulting in medium challenges and radiative forcing of 4.5 W/m², similar to RCP4.5.
    
-   **SSP3-7.0 (Regional rivalry)**: High challenges with nationalism and conflict, slowing development and leading to medium-high emissions and forcing of 7.0 W/m².
    
-   **SSP5-8.5 (Fossil-fuelled development)**: Rapid, fossil-fuel-intensive growth with high challenges, leading to the highest emissions, forcing of 8.5 W/m², and significant warming, similar to RCP8.5.
    

![../../../\_images/scenarios-temperature-change.png](https://handbook.climaax.eu/_images/scenarios-temperature-change.png)

Fig. 18 Temperature change under the five SSP scenarios used by the IPCC. Image taken from [IPCC, 2021](https://dx.doi.org/10.1017/9781009157896.001).

## Scenarios, models and exploration options in workflows

Table 8 Overview of climate hazard workflows, emission scenarios, and user customization options. The table highlights how each hazard incorporates climate models and scenarios, whether they allow user input or rely on emission averaged data for analysis.

<table class="table" id="id2"><colgroup><col style="width: 2.1%"> <col style="width: 17.0%"> <col style="width: 6.4%"> <col style="width: 10.6%"> <col style="width: 21.3%"> <col style="width: 42.6%"></colgroup><thead><tr class="row-odd"><th class="head"></th><th class="head"><p>Workflow</p></th><th class="head"><p>Emission Scenarios</p></th><th class="head"><p># Climate Models</p></th><th class="head"><p>Exploration option</p></th><th class="head"><p>Climatic impact drivers in the <a class="reference internal" href="https://handbook.climaax.eu/CRA_steps/analysis/scenarios/excercise.html"><span class="doc std std-doc">example exercise</span></a></p></th></tr></thead><tbody><tr class="row-even"><td></td><td><p>River flooding</p></td><td><p>RCP4.5, RCP8.5</p></td><td><p>5 models</p></td><td><p>Model average or analyse individual models</p></td><td><span><span><p>Total Precipitation</p></span>;<span><p>Maximum 1‑Day Precipitation</p></span>;<span><p>Maximum 5‑Day Precipitation</p></span>;<span><p>Total snowfall</p></span>;<span><p>SPI (6 months) (for wet soil conditions)</p></span></span></td></tr><tr class="row-odd"><td></td><td><p>Coastal flooding</p></td><td><p>RCP8.5</p></td><td><p>5 models</p></td><td><p>Model average</p></td><td><span><span><p>Surface Wind Speed (for storm surge)</p></span></span></td></tr><tr class="row-even"><td></td><td><p>Heavy rainfall</p></td><td><p>RCP2.6, RCP4.5, RCP8.5</p></td><td><p>Complete CORDEX set</p></td><td><p>Analyse individual models</p></td><td><span><span><p>Maximum 1‑Day Precipitation</p></span></span></td></tr><tr class="row-odd"><td></td><td><p>Heatwaves</p></td><td><p>RCP4.5, RCP8.5</p></td><td><p>5 models</p></td><td><p>Model average or analyse spread between models</p></td><td><span><span><p>Maximum Temperature</p></span>;<span><p>Maximum of Maximum Temperature</p></span>;<span><p>Days with Temperature &gt; 35 °C</p></span>;<span><p>Days with Temperature &gt; 35 °C (Bias Corrected)</p></span>;<span><p>Days with Temperature &gt; 40 °C</p></span>;<span><p>Days with Temperature &gt; 40 °C (Bias Corrected)</p></span></span></td></tr><tr class="row-even"><td></td><td><p>Relative droughts</p></td><td><p>SSP1-2.6, SSP3-7.0, SSP5-8.5</p></td><td><p>5 models</p></td><td><p>Model average</p></td><td><span><span><p>Total Precipitation</p></span>;<span><p>Consecutive Dry Days</p></span>;<span><p>Standardized Precipitation Index (6 months)</p></span></span></td></tr><tr class="row-odd"><td></td><td><p>Agricultural drought</p></td><td><p>RCP2.6, RCP4.5, RCP8.5</p></td><td><p>Complete CORDEX set</p></td><td><p>Analyse individual models</p></td><td><span><span><p>Total Precipitation</p></span>;<span><p>Consecutive Dry Days</p></span>;<span><p>Standardized Precipitation Index (6 months)</p></span>;<span><p>Mean Temperature (if evapotranspiration/heat stress matters)</p></span></span></td></tr><tr class="row-even"><td></td><td><p>Wildfire (ML)</p></td><td><p>RCP4.5, RCP8.5</p></td><td><p>5 models</p></td><td><p>Analyse individual models</p></td><td><span><span><p>Maximum Temperature</p></span>;<span><p>Surface Wind Speed</p></span>;<span><p>Consecutive Dry Days</p></span>;<span><p>Standardized Precipitation Index (6 months)</p></span>;<span><p>Total Precipitation (for moisture availability)</p></span></span></td></tr><tr class="row-odd"><td></td><td><p>Wildfire (FWI)</p></td><td><p>RCP2.6, RCP4.5, RCP8.5</p></td><td><p>6 models</p></td><td><p>Analyse individual models</p></td><td><span><span><p>Maximum Temperature</p></span>;<span><p>Surface Wind Speed</p></span>;<span><p>Consecutive Dry Days</p></span>;<span><p>Standardized Precipitation Index (6 months)</p></span>;<span><p>Total Precipitation (for moisture availability)</p></span></span></td></tr><tr class="row-even"><td></td><td><p>Snow</p></td><td><p>RCP2.6, RCP4.5, RCP8.5</p></td><td><p>Complete CORDEX set</p></td><td><p>Analyse individual models</p></td><td><span><span><p>Total Snowfall</p></span>;<span><p>Mean Temperature (to account for melt/freeze conditions)</p></span></span></td></tr><tr class="row-odd"><td></td><td><p>Windstorms</p></td><td><p>No projections</p></td><td><p>Historical events</p></td><td><p>Users create storylines by displacing past events</p></td><td><p>No future projections used</p></td></tr></tbody></table>
