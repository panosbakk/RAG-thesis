---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "DROUGHTS"
workflow: "Agricultural drought"
hierarchy: ["DROUGHTS","Agricultural drought","Crop table"]
level: 3
title: "Crop table"
url: "https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/02_agriculture_drought/crop_table.html"
scraped_at: "2026-11-18T12:07:53.194Z"
code_included: true
---

# Agricultural Drought: Crop Table

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [DROUGHTS](https://github.com/CLIMAAX/DROUGHTS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

## Overview

A table of crop-specific information is needed for the calculation of `ET0` performed in the [hazard assessment](https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/02_agriculture_drought/AGRICULTURE_DROUGHT_Hazard.html). The parameters presented in the table are:

-   **Kc:** crop coefficient (dimensionless) used to scale the reference evaportanspiration (ET0) to a specific crop. Three values are provided to reflect three growing stages of the plant: initial (Kc\_in), medium development (Kc\_mid), maturity (KC\_end). Sourced from [Chapagain and Hoekstra (2004)](https://ayhoekstra.nl/pubs/Report16Vol2.pdf).
    
-   **LGP:** length of growing period. Four phases are identified: initial growth (f1), crop development (f2), maturity (f3), decay (f4). The length of each phase in the table is expressed as a fraction of the length of the growing period (end - start; with f1 + f2 + f3 + f4 = 1). Sourced from [Chapagain and Hoekstra (2004)](https://ayhoekstra.nl/pubs/Report16Vol2.pdf).
    
-   **Season start and end:** sowing and harvest day of crop, sourced from Chapagain and Hoekstra (2004).
    
-   **RD:** rooting depth (m), sourced from [Allen et al., (1998)](https://www.fao.org/3/x0490e/x0490e00.htm).
    
-   **Type:** annual (1) or perennial (2).
    
-   **DF:** depletion factor, representing the fraction of readily available soil water [Allen et al., (1998)](https://www.fao.org/3/x0490e/x0490e00.htm).
    
-   **Ky:** crop water-yield response factor. Values sourced from [(Doorenbos et al., 1979)](https://www.researchgate.net/publication/259842050_FAO_Irrigation_and_Drainage_Paper_33).
    

The Kc and length of growing period data are specific to different [climate zones](https://data.apps.fao.org/catalog/iso/68790fd0-690c-11db-a5a5-000d939bc5d8) and sourced from Chapagain & Hoekstra (2004). According to the FAO classification, the thermal climate zones present in the continental EU territory are: Subtropics summer rainfall (2), Subtropic winter rainfall (3), Oceanic temperate (4), Sub-continental temperate (5), Boreal oceanic (7) and Boreal subcontinental (8).

Tip

Workflow users are invited to edit the crop table to add other crops or modify the exisiting parameters with local data. In particular, the present data on the crops’ growing period (LGP, season start and season end) have a coarse resolution due to the large extent of the thermal climate zones and can be made more accurate replacing them with local values.

## Accessing the table

The crop table (partially displayed below) is available as a CSV file in the workflow folder of the repository. It can be loaded in Python with the pandas library or opened with a spreadsheet application like Microsoft Excel.

```python
import pandas as pd

pd.read_csv("crop_table.csv")
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>FAO_Code</th><th>Crop</th><th>Clim</th><th>Kc_in</th><th>Kc_mid</th><th>Kc_end</th><th>lgp_f1</th><th>lgp_f2</th><th>lgp_f3</th><th>lgp_f4</th><th>Season start</th><th>Season End</th><th>RD1</th><th>RD2</th><th>DF</th><th>Type</th><th>Ky</th></tr></thead><tbody><tr><th>0</th><td>111</td><td>wheat</td><td>2</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.125000</td><td>0.208333</td><td>0.416667</td><td>0.250000</td><td>135.0</td><td>255</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.0</td></tr><tr><th>1</th><td>111</td><td>wheat</td><td>3</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.111111</td><td>0.333333</td><td>0.388889</td><td>0.166667</td><td>319.0</td><td>134</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.0</td></tr><tr><th>2</th><td>111</td><td>wheat</td><td>4</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.477612</td><td>0.223881</td><td>0.223881</td><td>0.074627</td><td>289.0</td><td>259</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.0</td></tr><tr><th>3</th><td>111</td><td>wheat</td><td>5</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.111111</td><td>0.333333</td><td>0.388889</td><td>0.166667</td><td>336.0</td><td>151</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.0</td></tr><tr><th>4</th><td>111</td><td>wheat</td><td>7</td><td>0.4</td><td>1.15</td><td>0.30</td><td>0.477612</td><td>0.223881</td><td>0.223881</td><td>0.074627</td><td>320.0</td><td>290</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.0</td></tr><tr><th>...</th><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr><tr><th>79</th><td>122</td><td>sweet_potato</td><td>3</td><td>0.5</td><td>1.15</td><td>0.65</td><td>0.133333</td><td>0.200000</td><td>0.400000</td><td>0.266667</td><td>91.0</td><td>241</td><td>0.2</td><td>1.25</td><td>0.65</td><td>1</td><td>1.0</td></tr><tr><th>80</th><td>122</td><td>sweet_potato</td><td>4</td><td>0.5</td><td>1.15</td><td>0.65</td><td>0.133333</td><td>0.200000</td><td>0.400000</td><td>0.266667</td><td>121.0</td><td>271</td><td>0.2</td><td>1.25</td><td>0.65</td><td>1</td><td>1.0</td></tr><tr><th>81</th><td>122</td><td>sweet_potato</td><td>5</td><td>0.5</td><td>1.15</td><td>0.65</td><td>0.133333</td><td>0.200000</td><td>0.400000</td><td>0.266667</td><td>121.0</td><td>271</td><td>0.2</td><td>1.25</td><td>0.65</td><td>1</td><td>1.0</td></tr><tr><th>82</th><td>122</td><td>sweet_potato</td><td>7</td><td>0.5</td><td>1.15</td><td>0.65</td><td>0.133333</td><td>0.200000</td><td>0.400000</td><td>0.266667</td><td>121.0</td><td>271</td><td>0.2</td><td>1.25</td><td>0.65</td><td>1</td><td>1.0</td></tr><tr><th>83</th><td>122</td><td>sweet_potato</td><td>8</td><td>0.5</td><td>1.15</td><td>0.65</td><td>0.133333</td><td>0.200000</td><td>0.400000</td><td>0.266667</td><td>121.0</td><td>271</td><td>0.2</td><td>1.25</td><td>0.65</td><td>1</td><td>1.0</td></tr></tbody></table>

84 rows × 17 columns

## Contributors

Euro-Mediterranean Center on Climate Change (CMCC), Italy.

Authors: Andrea Rivosecchi, Antonio Trabucco

## References

-   Allen, R.G., Pereira, L.S., Raes, D. & Smith, M. (1998) Crop evapotranspiration-Guidelines for computing crop water requirements-FAO Irrigation and drainage paper 56. Fao, Rome. 300 (9), D05109.
    
-   Chapagain, A.K. & Hoekstra, A.Y. (2004) Water footprints of nations. Value of Water Research Report Series, no. 16, Unesco-IHE Institute for Water Education, Delft.
    
-   Doorenbos, J. & Kassam, A.H. (1979) Yield response to water. Irrigation and drainage paper. 33, 257.
