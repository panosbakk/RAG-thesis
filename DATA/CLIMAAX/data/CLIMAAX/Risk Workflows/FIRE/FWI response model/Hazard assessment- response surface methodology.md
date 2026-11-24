---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "FIRE"
workflow: "FWI response model"
hierarchy: ["FIRE","FWI response model","Hazard assessment: response surface methodology"]
level: 3
title: "Hazard assessment: response surface methodology"
url: "https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/hazard_assessment_response.html"
scraped_at: "2026-11-18T12:08:19.315Z"
code_included: true
---

# Hazard assessment: response surface methodology

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FIRE](https://github.com/CLIMAAX/FIRE) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this second notebook of the workflow, we make use of all perturbed FWI simulations in the dataset after exploring the properties of a single simulation in the previous [historical climate](https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/hazard_assessment_historical.html) notebook. We construct a response model of Fire Weather Index (FWI) extreme with respect to temperature, following the approach of [El Garroussi et al. (2024)](https://doi.org/10.1038/s41612-024-00575-8).

## Preparation work

### Load libraries

Information about the libraries used in this workflow

-   [pathlib](https://docs.python.org/3/library/pathlib.html) - Convenient file path manipulation.
    
-   [json](https://docs.python.org/3/library/json.html) - General data en- and decoding, used to save the workflow configuration to disk.
    
-   [pickle](https://docs.python.org/3/library/pickle.html) - Python-specific object en- and decoding, used to save the response model to disk.
    
-   [matplotlib](https://matplotlib.org/) - Comprehensive plotting library for Python.
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations, widely used for array operations and mathematical functions.
    
-   [pandas](https://pandas.pydata.org/) - A data manipulation and analysis library, essential for working with structured data in tabular form.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - Library for working with labelled multi-dimensional arrays.
    
-   [sklearn (scikit-learn)](https://scikit-learn.org/stable/index.html) - Machine learning.
    
-   [earthkit.meteo](https://earthkit-plots.readthedocs.io/en/latest/) - Meteorological computations and statistical analysis.
    

```python
import json
import pathlib
import pickle

import earthkit.meteo.stats as ekm_stats
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures
```

### Set location

Used for labelling and to locate data from previous steps of the workflow.

```python
location = "ES61"
```

### Path configuration

```python
data_dir = pathlib.Path("./data")
```

## Step 1: Load FWI timeseries

Load the FWI timeseries for all simulation for the given location. These were exported in the [historical climate](https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/hazard_assessment_historical.html) hazard assessment notebook.

```python
location_fwi = xr.open_dataarray(data_dir / location / "fwi_timeseries.nc")
location_fwi
```

```
<xarray.DataArray 'fwinx' (dp: 6, dt: 6, time: 10957)> Size: 3MB
[394452 values with dtype=float64]
Coordinates:
  * dp          (dp) float64 48B -40.0 -20.0 0.0 20.0 40.0 60.0
  * dt          (dt) float64 48B 0.0 1.0 2.0 3.0 4.0 5.0
  * time        (time) datetime64[ns] 88kB 1981-01-01 1981-01-02 ... 2010-12-31
    valid_time  (time) datetime64[ns] 88kB ...
    step        timedelta64[ns] 8B ...
    surface     float64 8B ...
Attributes: (12/20)
    GRIB_N:                          320
    GRIB_NV:                         0
    GRIB_cfName:                     unknown
    GRIB_cfVarName:                  fwinx
    GRIB_dataType:                   fc
    GRIB_gridDefinitionDescription:  Gaussian latitude/longitude
    ...                              ...
    GRIB_stepUnits:                  1
    GRIB_typeOfLevel:                surface
    GRIB_units:                      Numeric
    long_name:                       Forest fire weather index (as defined by...
    standard_name:                   unknown
    units:                           Numeric
```

xarray.DataArray

'fwinx'

-   dp: 6
-   dt: 6
-   time: 10957

-   ...
    
    ```
    [394452 values with dtype=float64]
    ```
    
-   [x] Coordinates: (6)
    
    -   dp
        
        (dp)
        
        float64
        
        \-40.0 -20.0 0.0 20.0 40.0 60.0
        
        [ ] [ ] 
        
        ```
        array([-40., -20.,   0.,  20.,  40.,  60.])
        ```
        
    -   dt
        
        (dt)
        
        float64
        
        0.0 1.0 2.0 3.0 4.0 5.0
        
        [ ] [ ] 
        
        ```
        array([0., 1., 2., 3., 4., 5.])
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        1981-01-01 ... 2010-12-31
        
        [ ] [ ] 
        
        long\_name :
        
        initial time of forecast
        
        standard\_name :
        
        forecast\_reference\_time
        
        ```
        array(['1981-01-01T00:00:00.000000000', '1981-01-02T00:00:00.000000000',
               '1981-01-03T00:00:00.000000000', ..., '2010-12-29T00:00:00.000000000',
               '2010-12-30T00:00:00.000000000', '2010-12-31T00:00:00.000000000'],
              dtype='datetime64[ns]')
        ```
        
    -   valid\_time
        
        (time)
        
        datetime64\[ns\]
        
        ...
        
        [ ] [ ] 
        
        long\_name :
        
        time
        
        standard\_name :
        
        time
        
        ```
        [10957 values with dtype=datetime64[ns]]
        ```
        
    -   step
        
        ()
        
        timedelta64\[ns\]
        
        ...
        
        [ ] [ ] 
        
        long\_name :
        
        time since forecast\_reference\_time
        
        standard\_name :
        
        forecast\_period
        
        ```
        [1 values with dtype=timedelta64[ns]]
        ```
        
    -   surface
        
        ()
        
        float64
        
        ...
        
        [ ] [ ] 
        
        long\_name :
        
        original GRIB coordinate for key: level(surface)
        
        units :
        
        1
        
        ```
        [1 values with dtype=float64]
        ```
        
    
-   [ ] Attributes: (20)
    
    GRIB\_N :
    
    320
    
    GRIB\_NV :
    
    0
    
    GRIB\_cfName :
    
    unknown
    
    GRIB\_cfVarName :
    
    fwinx
    
    GRIB\_dataType :
    
    fc
    
    GRIB\_gridDefinitionDescription :
    
    Gaussian latitude/longitude
    
    GRIB\_gridType :
    
    reduced\_gg
    
    GRIB\_missingValue :
    
    3.4028234663852886e+38
    
    GRIB\_name :
    
    Forest fire weather index (as defined by the Canadian Forest Service)
    
    GRIB\_numberOfPoints :
    
    542080
    
    GRIB\_paramId :
    
    260540
    
    GRIB\_pl :
    
    \[ 18 25 36 40 45 50 60 64 72 72 75 81 90 96 100 108 120 120 125 135 144 144 150 160 180 180 180 192 192 200 216 216 216 225 240 240 240 250 256 270 270 288 288 288 300 300 320 320 320 324 360 360 360 360 360 360 375 375 384 384 400 400 405 432 432 432 432 450 450 450 480 480 480 480 480 486 500 500 500 512 512 540 540 540 540 540 576 576 576 576 576 576 600 600 600 600 640 640 640 640 640 640 640 648 648 675 675 675 675 720 720 720 720 720 720 720 720 720 729 750 750 750 750 768 768 768 768 800 800 800 800 800 800 810 810 864 864 864 864 864 864 864 864 864 864 864 900 900 900 900 900 900 900 900 960 960 960 960 960 960 960 960 960 960 960 960 960 960 972 972 1000 1000 1000 1000 1000 1000 1000 1000 1024 1024 1024 1024 1024 1024 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1152 1152 1152 1152 1152 1152 1152 1152 1152 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1215 1215 1215 1215 1215 1215 1215 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1280 1215 1215 1215 1215 1215 1215 1215 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1200 1152 1152 1152 1152 1152 1152 1152 1152 1152 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1125 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1080 1024 1024 1024 1024 1024 1024 1000 1000 1000 1000 1000 1000 1000 1000 972 972 960 960 960 960 960 960 960 960 960 960 960 960 960 960 900 900 900 900 900 900 900 900 864 864 864 864 864 864 864 864 864 864 864 810 810 800 800 800 800 800 800 768 768 768 768 750 750 750 750 729 720 720 720 720 720 720 720 720 720 675 675 675 675 648 648 640 640 640 640 640 640 640 600 600 600 600 576 576 576 576 576 576 540 540 540 540 540 512 512 500 500 500 486 480 480 480 480 480 450 450 450 432 432 432 432 405 400 400 384 384 375 375 360 360 360 360 360 360 324 320 320 320 300 300 288 288 288 270 270 256 250 240 240 240 225 216 216 216 200 192 192 180 180 180 160 150 144 144 135 125 120 120 108 100 96 90 81 75 72 72 64 60 50 45 40 36 25 18\]
    
    GRIB\_shortName :
    
    fwinx
    
    GRIB\_stepType :
    
    instant
    
    GRIB\_stepUnits :
    
    1
    
    GRIB\_typeOfLevel :
    
    surface
    
    GRIB\_units :
    
    Numeric
    
    long\_name :
    
    Forest fire weather index (as defined by the Canadian Forest Service)
    
    standard\_name :
    
    unknown
    
    units :
    
    Numeric
    

## Step 2: Threshold selection

Response surface models are constructed for the probability of exceedance of a FWI threshold (step 3) and the length of the fire season (step 4), also defined by the exceedance of a FWI threshold. The FWI threshold to be used in the analysis can be freely chosen:

```python
threshold = 60.
```

Tip

Adapt the threshold to your chosen location and interest. You can use local expertise and information from the FWI timeseries exploration in the [historical climate](https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/hazard_assessment_historical.html) notebook to find a meaningful value for your application.

Because the fitted statistical model of yearly FWI maxima also provides information outside of the range covered by the input dataset (in particular for FWI thresholds with return periods longer than the span of the dataset), any threshold value will work in the following response surface analysis. Nevertheless, we compute the range of FWI values fully covered by the input dataset to be aware of when we are extrapolating outside of this range based on the statistical model:

```python
# FWI maximum of each year for all simulations
fwi_max = location_fwi.groupby(location_fwi.coords["time"].dt.year).max()
```

```python
# Overall smallest valid is largest of all smallest across simulations
upper_range = float(fwi_max.max(dim="year").min().values)
# Overall largest valid is smallest of all largest across simulations
lower_range = float(fwi_max.min(dim="year").max().values)

print(f"The input data range covers FWI values from {lower_range:.3f} to {upper_range:.3f}")
```

```myst-ansi
The input data range covers FWI values from 55.462 to 67.259
```

## Step 3: Response surface for probability of exceedance

We fit a response surface for the probability of exceedance (PE) of this threshold to data from the (unperturbed and perturbed) historical FWI simulations. The fitted response surface allows us to estimate the probability of exceedance as a function of temperature and precipitation perturbations to the historical climate.

Fit a statistical model to yearly FWI maxima for all simulations:

```python
fwi_dist = ekm_stats.GumbelDistribution.fit(fwi_max.values, axis=-1)
```

Use the statistical model to compute the probability of exceedance of the threshold:

```python
# Multiply probability by 100 for values in %
pe = 100. * fwi_dist.cdf(threshold)
```

### Response table

The 2-dimensional array of exceedance probabilities is already our discrete response surface. We package it as a conveniently accessible table:

```python
pe_response = (
    pd.DataFrame.from_records(
        pe,
        index=fwi_max.coords["dp"].to_series(),
        columns=fwi_max.coords["dt"].to_series()
    )
    .stack()
    .rename("PE")
)

# Display table
pe_response.unstack().round(1)
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th>dt</th><th>0.0</th><th>1.0</th><th>2.0</th><th>3.0</th><th>4.0</th><th>5.0</th></tr><tr><th>dp</th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>-40.0</th><td>25.4</td><td>32.8</td><td>41.5</td><td>51.3</td><td>61.9</td><td>72.4</td></tr><tr><th>-20.0</th><td>22.4</td><td>29.2</td><td>37.5</td><td>47.0</td><td>57.5</td><td>68.3</td></tr><tr><th>0.0</th><td>19.9</td><td>26.2</td><td>33.9</td><td>43.1</td><td>53.5</td><td>64.4</td></tr><tr><th>20.0</th><td>18.0</td><td>23.8</td><td>31.1</td><td>39.9</td><td>49.9</td><td>60.9</td></tr><tr><th>40.0</th><td>16.4</td><td>21.9</td><td>28.8</td><td>37.2</td><td>47.0</td><td>57.9</td></tr><tr><th>60.0</th><td>15.1</td><td>20.2</td><td>26.7</td><td>34.7</td><td>44.3</td><td>55.0</td></tr></tbody></table>

For example, from a response table where

```default
   dt   0.0   1.0   2.0
   dp
-20.0    28    32    41
  0.0    23    26    27
 20.0    11    15    26
```

we can see that the probability of exceedance of the selected FWI threshold in a year is estimated to increase from 23% to 27% in a climate that is 2°C warmer (`dp=0.0`, `dt=2.0`) than the (unperturbed) historical climate (`dp=0.0`, `dt=0.0`). If temperatures remain unperturbed compared to the historical reference period (`dt=0.0`) but precipitation increases by 20% instead (`dp=20.0`), the probability of exceedance decreases to 11%.

Importantly, the response surface captures **synergistic** and **antagonistic** effects. In a climate with 20% more precipitation _and_ 2°C warming relative to the historical reference, the PE for the selected FWI threshold _increases_ by 3% (to 26%) according to the table in the example. In contrast, a naive addition of the individual effects of precipitation (decrease by 12%) and temperature (increase by 4%) as determined above would have suggested an overall decrease.

Note

To convert the probability of exceedance to a return period, take the reciprocal. E.g., the corresponding return period for a probability of exceedance of 23% is $123%=10.23=4.348,$ i.e., about 4 years and 127 days.

We colour the table to get a quick visual overview of the PE estimates for all perturbed simulations (note the flipped y/dp axis in the plot compared to the table):

```python
fig, ax = plt.subplots(1, 1, figsize=(7, 7))

pe_response.to_xarray().plot.pcolormesh(
    ax=ax,
    cmap=plt.get_cmap("YlOrBr", 10),
    vmin=0,
    vmax=100,
    cbar_kwargs={
        "label": "Probability of exceedance (%)",
        "orientation": "horizontal"
    }
)

ax.set_title(f"Probability of exceeding an FWI of {threshold} in {location}")
ax.set_xlabel("Temperature change (°C)")
ax.set_ylabel("Precipitation change (%)")
```

```myst-ansi
Text(0, 0.5, 'Precipitation change (%)')
```

![../../../../\_images/77101297fa1dface6a63d7693961244390d3fbec263a5584ae51e9429d32c2f3.png](https://handbook.climaax.eu/_images/77101297fa1dface6a63d7693961244390d3fbec263a5584ae51e9429d32c2f3.png)

### Response surface

While the colorized table above already gives a good impression of the underlying response surface, we can enhance the visualization by fitting a continuous surface to the data points from the table.

```python
def fit_response_surface(data, y, x1="dp", x2="dt", degree=4):
    # Data prepared for regression
    df = data.reset_index()
    # Polynomial regression
    model = make_pipeline(
        PolynomialFeatures(degree=degree),
        LinearRegression()
    )
    model.fit(df[[x1, x2]], df[[y]])
    return model
```

```python
pe_response_model = fit_response_surface(pe_response, "PE", degree=4)
```

To create a smooth representation of the response surface, the fitted function is sampled densely in the space spanned by the temperature and precipitation perturbations:

```python
sample = pd.MultiIndex.from_product([
    np.linspace(-40, 60, 201),
    np.linspace(0.0, 5.0, 201)
], names=["dp", "dt"])

pe_response_sampled = pd.DataFrame(
    pe_response_model.predict(sample.to_frame()),
    index=sample,
    columns=["PE"]
).to_xarray()["PE"]
```

A contour plot visualizes the response surface:

```python
fig, ax = plt.subplots(1, 1, figsize=(7, 7))

pe_response_sampled.plot.contourf(
    ax=ax,
    cmap="YlOrBr",
    levels=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
    cbar_kwargs={
        "label": "Probability of exceedance (%)",
        "orientation": "horizontal"
    }
)

ax.set_title(f"Probability of exceeding an FWI of {threshold} in {location}")
ax.set_xlabel("Temperature change (°C)")
ax.set_ylabel("Precipitation change (%)")
```

```myst-ansi
Text(0, 0.5, 'Precipitation change (%)')
```

![../../../../\_images/92c35b5354b763b0e680017d91e4bc6dc5e9839aff133c24df8ee8662924a984.png](https://handbook.climaax.eu/_images/92c35b5354b763b0e680017d91e4bc6dc5e9839aff133c24df8ee8662924a984.png)

Caution

The preconfigured 4th-degree polynomial model for the response surface can produce probabilities of exceedance outside of the range 0 to 100%. A different model should be chosen if the fitted surface does not represent the response table appropriately.

### Interpretation

The contours of the response surface tell us about the **dependencies** of the estimated response:

-   Horizontal contour lines indicate that the response of PE is independent of temperature and only a function of precipitation.
    
-   Vertical contour lines indicate that the response of PE is independent of precipitation and only a function of temperature.
    
-   Sloped contours fill the response spectrum between these extremes.
    

The contours also tell us about the **strength** of the estimated response:

-   Changes in temperature and precipitation that follow a contour line do not result in a change of the FWI PE.
    
-   The response is strongest where changes to temperature and precipitation are orthogonal to the contour lines and where contours are packed densely.
    

**Qualitatively**, the response surface reflects that both less precipitation and higher temperatures lead to higher probabilities of exceedance for a given FWI threshold, as expected from the construction of the FWI. The surface further provides a **quantitative** estimate of the response of wildfire hazard (as represented by the FWI), as a function of two important parameters for climate change, i.e., temperature and precipitation.

### Relative response surface

To get a clearer picture of the response relative to the unperturbed historical climate, the change in percentage _points_ is plotted instead:

```python
def relative_response(response, dp_ref=0.0, dt_ref=0.0):
    return response - response.sel({"dp": dp_ref, "dt": dt_ref})
```

```python
fig, ax = plt.subplots(1, 1, figsize=(7, 7))

relative_response(pe_response_sampled).plot.contourf(
    ax=ax,
    cmap="RdBu_r",
    levels=[-50, -40, -30, -20, -10, 0, 10, 20, 30, 40, 50],
    extend="both",
    cbar_kwargs={
        "label": "PE (%-points relative to unperturbed historical climate)",
        "orientation": "horizontal"
    }
)

ax.set_title(f"Change in probability of exceeding an FWI of {threshold} in {location}")
ax.set_xlabel("Temperature change (°C)")
ax.set_ylabel("Precipitation change (%)")
```

```myst-ansi
Text(0, 0.5, 'Precipitation change (%)')
```

![../../../../\_images/d42ad26e3a6c2e3de5f955937e806643e26a65a5a16b09c15e419a716d6ed1c5.png](https://handbook.climaax.eu/_images/d42ad26e3a6c2e3de5f955937e806643e26a65a5a16b09c15e419a716d6ed1c5.png)

Note how the 0-contour (no change) passess through the point with zero temperature and precipitation change on the left, which represents the unperturbed historical climate.

## Step 4: Response surface for fire season length

The same response surface methodology can be applied to other properties of the FWI simulations. Here, the steps are repeated for the average fire season length (FSL), as defined by the number of days in a year where the FWI exceeds a threshold.

The threshold value is again chosen as half the value of the 20-year return period in the unperturbed historical simulation, following [El Garroussi et al. (2024)](https://doi.org/10.1038/s41612-024-00575-8).

### Threshold selection

```python
fwi_20yr = ekm_stats.return_period_to_value(
    ekm_stats.GumbelDistribution.fit(fwi_max.sel({"dp": 0.0, "dt": 0.0}).values),
    20.  # return period in years
)

# Use half the 20-year return period FWI as threshold; round for nicer labels
fsl_threshold = round(0.5 * fwi_20yr, 1)
fsl_threshold
```

```myst-ansi
32.7
```

### Response table

```python
fsl = (location_fwi > fsl_threshold).groupby(location_fwi.coords["time"].dt.year).sum()

fsl_response = fsl.mean(dim="year").to_series().rename("FSL")
```

```python
fsl_response.unstack().round(1)
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th>dt</th><th>0.0</th><th>1.0</th><th>2.0</th><th>3.0</th><th>4.0</th><th>5.0</th></tr><tr><th>dp</th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>-40.0</th><td>99.2</td><td>103.7</td><td>107.9</td><td>111.9</td><td>116.1</td><td>119.8</td></tr><tr><th>-20.0</th><td>92.3</td><td>97.0</td><td>101.3</td><td>105.4</td><td>109.2</td><td>112.8</td></tr><tr><th>0.0</th><td>87.1</td><td>91.4</td><td>95.9</td><td>100.0</td><td>103.9</td><td>107.8</td></tr><tr><th>20.0</th><td>83.5</td><td>87.5</td><td>91.1</td><td>95.6</td><td>99.5</td><td>103.5</td></tr><tr><th>40.0</th><td>79.9</td><td>84.0</td><td>87.8</td><td>92.0</td><td>95.9</td><td>99.7</td></tr><tr><th>60.0</th><td>76.9</td><td>81.1</td><td>85.0</td><td>88.9</td><td>92.8</td><td>96.5</td></tr></tbody></table>

### Response surface

```python
fsl_response_model = fit_response_surface(fsl_response, "FSL", degree=4)

fsl_response_sampled = pd.DataFrame(
    fsl_response_model.predict(sample.to_frame()),
    index=sample,
    columns=["FSL"]
).to_xarray()["FSL"]
```

```python
fig, ax = plt.subplots(1, 1, figsize=(7, 7))

fsl_response_sampled.plot.contourf(
    ax=ax,
    cmap="YlOrBr",
    levels=[70, 75, 80, 85, 90, 95, 100, 105, 110],  # adapt to your data range
    extend="both",
    cbar_kwargs={
        "label": "FSL (days)",
        "orientation": "horizontal"
    }
)

ax.set_title(f"Average fire season length (FWI > {fsl_threshold}) in {location}")
ax.set_xlabel("Temperature change (°C)")
ax.set_ylabel("Precipitation change (%)")
```

```myst-ansi
Text(0, 0.5, 'Precipitation change (%)')
```

![../../../../\_images/291b4623a026c66155918d493914b00c1c94d88042228629a55e7488d7d88f7d.png](https://handbook.climaax.eu/_images/291b4623a026c66155918d493914b00c1c94d88042228629a55e7488d7d88f7d.png)

## Step 5: Export data and models

Each response model is written to a dedicated folder. Export response tables in csv format, models with [pickle](https://scikit-learn.org/stable/model_persistence.html#pickle-joblib-and-cloudpickle) and metadata as json.

```python
def export_all(name, table, model, info):
    out_dir = data_dir / location / name
    out_dir.mkdir(parents=True, exist_ok=True)

    table.to_csv(out_dir / "response_table.csv")

    with open(out_dir / "response_model.pkl", "wb") as f:
        pickle.dump(model, f, protocol=5)

    with open(out_dir / "response_info.json", "w") as f:
        json.dump(info, f)

    return name
```

### Probability of exceedance

```python
export_all(f"hazard_pe_{threshold}", pe_response, pe_response_model, {
    "location": location,
    "threshold": threshold,
    "variable": "pe",
    "label": f"probability of exceeding FWI {threshold} in a year",
    "units": "%"
})
```

```myst-ansi
'hazard_pe_60.0'
```

### Fire season length

```python
export_all(f"hazard_fsl_{fsl_threshold}", fsl_response, fsl_response_model, {
    "location": location,
    "threshold": fsl_threshold,
    "variable": "fsl",
    "label": f"average fire season length (FWI ≥ {fsl_threshold})",
    "units": "days"
})
```

```myst-ansi
'hazard_fsl_32.7'
```

## Summary

Response surface models for two FWI-based fire hazard indicators,

-   the probability of exceedance of an FWI threshold in a year (inverse return period) and
    
-   the average number of days above an FWI threshold in a year (fire season length),
    

have been created based on the perturbed historical simulations of [El Garroussi (2024)](https://doi.org/10.5281/zenodo.10458186). These response surfaces give insight into the individual and synergistic impact of temperature and precipitation changes on wildfire hazard in a region of interest, allowing for a first assessment of how susceptible to climate change a region is in terms of wildfire hazard.

Tip

In principle, the response surface methodology works with any quantity that breaks down each simulation from the dataset to a single number. Here, we have chosen to apply the method to the probability of exceedance of a threshold and the average fire season length. You can repeat the steps with any suitable quantity of interest.

In the next part of the hazard assessment ([climate projections](https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/hazard_assessment_projections.html)), projections of temperature and precipitation change from climate model runs are evaluated with a response model to obtain concrete projections of wildfire hazard for the future.
