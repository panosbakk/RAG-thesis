---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "MULTI"
workflow: "Heatwave and precipitation risk assessment for infrastructure (airports)"
hierarchy: ["MULTI","Heatwave and precipitation risk assessment for infrastructure (airports)","Risk assessment for airport infrastructure"]
level: 3
title: "Risk assessment for airport infrastructure"
url: "https://handbook.climaax.eu/notebooks/workflows/MULTI/01_Infrastructure_heat_precipitation/Risk_assessment_airports.html"
scraped_at: "2026-11-18T12:08:56.688Z"
code_included: true
---

# Risk assessment for airport infrastructure

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [MULTI\_HAZARD](https://github.com/CLIMAAX/MULTI_HAZARD) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

The impact of the single hazard (e.g. extreme precipitation, heatwaves) can be evaluated on the different assets of the infrastructure, for example on the terminal, runway, taxiways, parking areas etc.

In this notebook, the calculation of risk associated with the variable under examination will be shown. Pandas dataframes will be presented which, in the example, show nine airports - the operator will need to modify the list of airports by adding/modifying names. The same concept applies to exposure and vulnerability indicators - indicators will be presented that can be expanded or modified by the user. The only mandatory thing is that the framework was conceptualized for at least two airports.

## Preparation work

### Import libraries

```python
import os

import matplotlib.pyplot as plt
import contextily as ctx
import numpy as np
import pandas as pd
import scipy.spatial
import xarray as xr
```

### Area of interest

Specify the same name as in the the hazard assessment to continue with the results of these notebooks.

```python
region_name = 'IT'
```

### Path configuration

```python
# Path to the folder containing all indicator data
indicators_path = f'data_{region_name}/indicators/uerra'
```

## Step 1: Define the airports

List the airports and their coordinates.

```python
airports = [
    'Milano Malpensa', 'Milano Linate', 'Bergamo Orio al Serio',
    'Roma Fiumicino', 'Roma Ciampino', 'Napoli Capodichino',
    'Palermo Punta Raisi', 'Catania Fontanarossa', 'Cagliari Elmas'
]
```

Tip

Enter the locations of your choice here. At least two locations must be defined for the methodology to work.

```python
def to_dataframe(dct):
    idx = pd.Index(airports, name='airport')
    return pd.DataFrame(dct, index=idx, dtype=float)
```

```python
# List coordinates in the order of the locations from above (°N, °E)
coords = to_dataframe({
    'latitude': [45.63, 45.45, 45.67, 41.80, 41.80, 40.88, 38.18, 37.47, 39.25],
    'longitude': [8.73, 9.28, 9.71, 12.25, 12.59, 14.29, 13.10, 15.07, 9.06]
})

# Check that the coordinates are correctly associated with the airports
coords
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>latitude</th><th>longitude</th></tr><tr><th>airport</th><th></th><th></th></tr></thead><tbody><tr><th>Milano Malpensa</th><td>45.63</td><td>8.73</td></tr><tr><th>Milano Linate</th><td>45.45</td><td>9.28</td></tr><tr><th>Bergamo Orio al Serio</th><td>45.67</td><td>9.71</td></tr><tr><th>Roma Fiumicino</th><td>41.80</td><td>12.25</td></tr><tr><th>Roma Ciampino</th><td>41.80</td><td>12.59</td></tr><tr><th>Napoli Capodichino</th><td>40.88</td><td>14.29</td></tr><tr><th>Palermo Punta Raisi</th><td>38.18</td><td>13.10</td></tr><tr><th>Catania Fontanarossa</th><td>37.47</td><td>15.07</td></tr><tr><th>Cagliari Elmas</th><td>39.25</td><td>9.06</td></tr></tbody></table>

```python
fig, ax = plt.subplots(1, 1)
ax.scatter(coords.longitude, coords.latitude, color='k')
ax.set_xlabel('Longitude [°E]')
ax.set_ylabel('Latitude [°N]')
ctx.add_basemap(ax, crs='EPSG:4326', source=ctx.providers.CartoDB.Positron, attribution=False)
```

![../../../../\_images/f1b78779a480942a95dca01a150eb4f8069af19414e45387509c62c347ca48eb.png](https://handbook.climaax.eu/_images/f1b78779a480942a95dca01a150eb4f8069af19414e45387509c62c347ca48eb.png)

## Step 2: Component normalization

The aim of normalization processes is to transform the values of these indicators, which are measured at different scales and in different units, into comparable values considered on a common scale ([Master Adapt, 2018](https://masteradapt.eu/wordpress/wp-content/uploads/2018/03/MA-linee-guida-A1-1.pdf)).

We use the Min-Max method to transform all values to scores in a range from 0 to 1, where the value 0 represents the optimal level, while the value 1 reflects the most critical estimates:

```python
def normalize_columns(df):
    return (df - df.min()) / (df.max() - df.min())
```

## Step 3: Hazard

Load the hazard indicator data produced by the hazard assessment notebook and extract the information for the airport locations specified above.

Show code cell source

Hide code cell source

```python
def load_all(files):
    '''Load data based on a name-to-file mapping'''
    das = []
    for name, file in files.items():
        path = os.path.join(indicators_path, file)
        if name == '*':
            ds = xr.open_dataset(path)
            das.extend(ds.data_vars.values())
        else:
            da = xr.open_dataarray(path)
            das.append(da.rename(name))
    return xr.merge(das, compat='override')

def extract_points(ds, points):
    '''Extract data from the dataset for a set of points'''
    grid = np.column_stack([
        ds['latitude'].values.flatten(),
        ds['longitude'].values.flatten()
    ])
    tree = scipy.spatial.cKDTree(grid)
    _, closest_idx = tree.query(coords.values, k=1)
    idx_y, idx_x = np.unravel_index(closest_idx, ds['latitude'].shape)
    return (
        ds
        .isel(
            x=xr.DataArray(idx_x, dims='airport'),
            y=xr.DataArray(idx_y, dims='airport')
        )
        # Clean-up table: remove coordinates not needed (extend as required)
        .drop_vars(['latitude', 'longitude', 'x', 'y', 'height', 'time', 'quantile'], errors='ignore')
        .assign_coords({'airport': coords.index})
        .to_dataframe()
    )
```

### Temperature

```python
data_temp = load_all({
    'Days Above 35°C': 'Temp_DaysAbove35.nc',
    'Days Above 40°C': 'Temp_DaysAbove40.nc',
    'Days Above 45°C': 'Temp_DaysAbove45.nc',
})
```

```python
indicators_temp = extract_points(data_temp, coords)
indicators_temp
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Days Above 35°C</th><th>Days Above 40°C</th><th>Days Above 45°C</th></tr><tr><th>airport</th><th></th><th></th><th></th></tr></thead><tbody><tr><th>Milano Malpensa</th><td>0.000000</td><td>0.000000</td><td>0.0</td></tr><tr><th>Milano Linate</th><td>0.533333</td><td>0.000000</td><td>0.0</td></tr><tr><th>Bergamo Orio al Serio</th><td>0.433333</td><td>0.000000</td><td>0.0</td></tr><tr><th>Roma Fiumicino</th><td>0.166667</td><td>0.000000</td><td>0.0</td></tr><tr><th>Roma Ciampino</th><td>3.400000</td><td>0.000000</td><td>0.0</td></tr><tr><th>Napoli Capodichino</th><td>3.433333</td><td>0.000000</td><td>0.0</td></tr><tr><th>Palermo Punta Raisi</th><td>1.266667</td><td>0.100000</td><td>0.0</td></tr><tr><th>Catania Fontanarossa</th><td>8.933333</td><td>1.133333</td><td>0.2</td></tr><tr><th>Cagliari Elmas</th><td>6.700000</td><td>0.266667</td><td>0.0</td></tr></tbody></table>

Combine the indicator columns into a single indicator for the temperature hazard by taking the mean over all columns at each location.

```python
hazard_temp = normalize_columns(indicators_temp).mean(axis=1, skipna=True)

# Quick bar chart of the temperature hazard indicator
hazard_temp.plot.barh(title='Hazard: Temperature', xlim=(0, 1))
```

```myst-ansi
<Axes: title={'center': 'Hazard: Temperature'}, ylabel='airport'>
```

![../../../../\_images/538fd5239dbd7c2920b980af715855e0bb9f9b29ac9700f815a456f563776930.png](https://handbook.climaax.eu/_images/538fd5239dbd7c2920b980af715855e0bb9f9b29ac9700f815a456f563776930.png)

### Precipitation

Repeat the steps for the precipitation indicators:

```python
data_precip = load_all({
    '*': 'Precip_return_levels_gumbel.nc',
    'Precip_P99': 'Precip_P99.nc',
    'Precip_P999': 'Precip_P999.nc'
})

indicators_precip = extract_points(data_precip, coords)
indicators_precip
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>return_period_2_y</th><th>return_period_5_y</th><th>return_period_10_y</th><th>return_period_20_y</th><th>return_period_30_y</th><th>return_period_50_y</th><th>return_period_100_y</th><th>return_period_150_y</th><th>return_period_200_y</th><th>return_period_500_y</th><th>Precip_P99</th><th>Precip_P999</th></tr><tr><th>airport</th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>Milano Malpensa</th><td>77.240410</td><td>97.857880</td><td>111.508438</td><td>124.602386</td><td>132.135010</td><td>141.551163</td><td>154.251877</td><td>161.657974</td><td>166.906250</td><td>183.601303</td><td>48.059845</td><td>94.042389</td></tr><tr><th>Milano Linate</th><td>56.678417</td><td>70.069450</td><td>78.935478</td><td>87.439987</td><td>92.332420</td><td>98.448204</td><td>106.697311</td><td>111.507561</td><td>114.916313</td><td>125.759735</td><td>34.706484</td><td>63.180023</td></tr><tr><th>Bergamo Orio al Serio</th><td>49.203640</td><td>59.805862</td><td>66.825455</td><td>73.558823</td><td>77.432358</td><td>82.274467</td><td>88.805618</td><td>92.614090</td><td>95.312943</td><td>103.898109</td><td>33.550508</td><td>51.886977</td></tr><tr><th>Roma Fiumicino</th><td>50.875408</td><td>69.739494</td><td>82.229156</td><td>94.209549</td><td>101.101570</td><td>109.716927</td><td>121.337532</td><td>128.113785</td><td>132.915726</td><td>148.190964</td><td>27.939688</td><td>60.487923</td></tr><tr><th>Roma Ciampino</th><td>43.058388</td><td>56.674309</td><td>65.689232</td><td>74.336563</td><td>79.311157</td><td>85.529648</td><td>93.917290</td><td>98.808327</td><td>102.274323</td><td>113.299850</td><td>26.153749</td><td>52.537727</td></tr><tr><th>Napoli Capodichino</th><td>60.708721</td><td>85.161652</td><td>101.351616</td><td>116.881424</td><td>125.815338</td><td>136.983170</td><td>152.046585</td><td>160.830429</td><td>167.055054</td><td>186.855865</td><td>35.195312</td><td>84.431564</td></tr><tr><th>Palermo Punta Raisi</th><td>56.251366</td><td>81.191704</td><td>97.704376</td><td>113.543732</td><td>122.655724</td><td>134.046158</td><td>149.409836</td><td>158.368759</td><td>164.717453</td><td>184.912949</td><td>35.360001</td><td>88.106552</td></tr><tr><th>Catania Fontanarossa</th><td>58.424789</td><td>85.944069</td><td>104.164230</td><td>121.641449</td><td>131.695663</td><td>144.263901</td><td>161.216263</td><td>171.101578</td><td>178.106750</td><td>200.390549</td><td>26.499609</td><td>81.429756</td></tr><tr><th>Cagliari Elmas</th><td>32.551186</td><td>44.475163</td><td>52.369877</td><td>59.942673</td><td>64.299118</td><td>69.744881</td><td>77.090256</td><td>81.373528</td><td>84.408836</td><td>94.064301</td><td>17.672501</td><td>37.748158</td></tr></tbody></table>

```python
hazard_precip = normalize_columns(indicators_precip).mean(axis=1, skipna=True)

# Quick bar chart of the precipitation hazard indicator
hazard_precip.plot.barh(title='Hazard: Precipitation', xlim=(0, 1))
```

```myst-ansi
<Axes: title={'center': 'Hazard: Precipitation'}, ylabel='airport'>
```

![../../../../\_images/2004fddd88f1b1f07e570d74c553669c68c9825d222920a02d725a337894fcbd.png](https://handbook.climaax.eu/_images/2004fddd88f1b1f07e570d74c553669c68c9825d222920a02d725a337894fcbd.png)

## Step 4: Exposure

The various airports components, divided into landside and airside areas, were considered as exposed samples in accordance with [De Vivo et al. (2022)](https://doi.org/10.1007/s11069-021-05066-0).

The **air side components** include the structures used for the movement of aircraft, such as runways, taxiways, tower, and aprons:

<table class="table"><thead><tr class="row-odd"><th class="head"><p>Air side</p></th><th class="head"><p>Unit of measurement</p></th></tr></thead><tbody><tr class="row-even"><td><p>Runways</p></td><td><p>Area [m²]</p></td></tr><tr class="row-odd"><td><p>Taxiways</p></td><td><p>Area [m²]</p></td></tr><tr class="row-even"><td><p>Tower</p></td><td><p>Height [m]</p></td></tr><tr class="row-odd"><td><p>Apron</p></td><td><p>Area [m²]</p></td></tr></tbody></table>

The **land side components** refer to the public access areas such as offices, terminals, airports access systems and parking areas:

<table class="table"><thead><tr class="row-odd"><th class="head"><p>Land side</p></th><th class="head"><p>Unit of measurement</p></th></tr></thead><tbody><tr class="row-even"><td><p>Terminal</p></td><td><p>Area [m²]</p></td></tr><tr class="row-odd"><td><p>Offices and other buildings</p></td><td><p>Area [m²]</p></td></tr><tr class="row-even"><td><p>Airport accesses systems</p></td><td><p>Area [m²]</p></td></tr><tr class="row-odd"><td><p>Carparks</p></td><td><p>Number</p></td></tr></tbody></table>

Define the values for each indicator and airport: (insert `None` where data is not available)

```python
# Specify the values in the order of the locations defined above
air_land_side_components = to_dataframe({
    'Runways': [470400, 159742, 145530, 396000, 9900, 118260, 292650, 109575, 126000],
    'Taxiways': [250.5, 156, 183, 300, 301, 99, 368, 159, 604],
    'Tower': [80, 47, 30, 56, 60, 40, 25, 12, 28],
    'Apron': [1319000, 387000, 190000, 797250, None, 200000, 148000, 180000, 156000],
    'Terminals': [315000, 85050, 53025, 354300, 20950, 30700, 35400, 43310, 41290],
    'Offices_and_other_buildings': [26715, 13527, 7075, 29520, 5950, 1915, 4180, 6920, 5030],
    'Airport_accesses_systems': [31660, None, None, None, None, None, None, None, None],
    'Carparks': [15000, 3000, 8000, 20100, 1220, 1500, 1364, 1800, 2133]
})

# Check that values are associated correctly to the locations
air_land_side_components
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Runways</th><th>Taxiways</th><th>Tower</th><th>Apron</th><th>Terminals</th><th>Offices_and_other_buildings</th><th>Airport_accesses_systems</th><th>Carparks</th></tr><tr><th>airport</th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>Milano Malpensa</th><td>470400.0</td><td>250.5</td><td>80.0</td><td>1319000.0</td><td>315000.0</td><td>26715.0</td><td>31660.0</td><td>15000.0</td></tr><tr><th>Milano Linate</th><td>159742.0</td><td>156.0</td><td>47.0</td><td>387000.0</td><td>85050.0</td><td>13527.0</td><td>NaN</td><td>3000.0</td></tr><tr><th>Bergamo Orio al Serio</th><td>145530.0</td><td>183.0</td><td>30.0</td><td>190000.0</td><td>53025.0</td><td>7075.0</td><td>NaN</td><td>8000.0</td></tr><tr><th>Roma Fiumicino</th><td>396000.0</td><td>300.0</td><td>56.0</td><td>797250.0</td><td>354300.0</td><td>29520.0</td><td>NaN</td><td>20100.0</td></tr><tr><th>Roma Ciampino</th><td>9900.0</td><td>301.0</td><td>60.0</td><td>NaN</td><td>20950.0</td><td>5950.0</td><td>NaN</td><td>1220.0</td></tr><tr><th>Napoli Capodichino</th><td>118260.0</td><td>99.0</td><td>40.0</td><td>200000.0</td><td>30700.0</td><td>1915.0</td><td>NaN</td><td>1500.0</td></tr><tr><th>Palermo Punta Raisi</th><td>292650.0</td><td>368.0</td><td>25.0</td><td>148000.0</td><td>35400.0</td><td>4180.0</td><td>NaN</td><td>1364.0</td></tr><tr><th>Catania Fontanarossa</th><td>109575.0</td><td>159.0</td><td>12.0</td><td>180000.0</td><td>43310.0</td><td>6920.0</td><td>NaN</td><td>1800.0</td></tr><tr><th>Cagliari Elmas</th><td>126000.0</td><td>604.0</td><td>28.0</td><td>156000.0</td><td>41290.0</td><td>5030.0</td><td>NaN</td><td>2133.0</td></tr></tbody></table>

As for the hazard, we normalize each component and combine them into a single indicator for exposure by taking the mean over all components for each location.

```python
air_land_side_normalized = normalize_columns(air_land_side_components)

# Combine into a single indicator
exposure = air_land_side_normalized.mean(axis=1, skipna=True)

# Quick bar plot of the exposure indicator
ax = exposure.plot.barh(title='Exposure', xlim=(0, 1))
```

![../../../../\_images/bc7743a29ced07a9eae4d48d06c330cfbc96b8adfe011eeac296f32ed8f211d2.png](https://handbook.climaax.eu/_images/bc7743a29ced07a9eae4d48d06c330cfbc96b8adfe011eeac296f32ed8f211d2.png)

## Step 5: Vulnerability

Vulnerability reflects “the propensity or predisposition of a system to be adversely affected. It encompasses a variety of concepts and elements including sensitivity or susceptibility to harm and lack of capacity to cope and adapt opportunities, or to respond to consequences” (IPCC, 2022).

Vulnerability is composed of **sensitivity** and **adaptive capacity**.

### Sensitivity

Sensitivity is intended as the degree to which the system is (positively or negatively) affected by climate variability or climate change.

<table class="table"><thead><tr class="row-odd"><th class="head"><p>Indicator</p></th><th class="head"><p>Unit of measurement</p></th></tr></thead><tbody><tr class="row-even"><td><p>Soil Sealing</p></td><td><p>Area [%]</p></td></tr><tr class="row-odd"><td><p>Passenger</p></td><td><p>Number</p></td></tr><tr class="row-even"><td><p>Building in bad condition</p></td><td><p>Number or Absence/Presence</p></td></tr><tr class="row-odd"><td><p>Age building</p></td><td><p>Age</p></td></tr><tr class="row-even"><td><p>Air traffic</p></td><td><p>Number</p></td></tr><tr class="row-odd"><td><p>Parking accesses</p></td><td><p>Number</p></td></tr><tr class="row-even"><td><p>Staff work outside airport</p></td><td><p>Number</p></td></tr><tr class="row-odd"><td><p>Underground infrastructures</p></td><td><p>Number (or Area)</p></td></tr><tr class="row-even"><td><p>Flooded areas</p></td><td><p>Number (or %)</p></td></tr></tbody></table>

Define the sensitivity indicators and their values: (use `None` where data is not available)

```python
sensitivity_indicators = to_dataframe({
    'Soil_sealing': [1235, 300, 300, 1590, 133, 217, 391, 225, 246],
    'Passengers': [27000000, 7000000, 13857257, 43532573, 5879496, 10860068, 7018087, 10223113, 4747806],
    'Buildings_bad_conditions_or_maintenance': [None, None, None, None, None, None, None, None, None],
    'Age_buildings': [73, 82, 83, 63, 105, 111, 61, 97, 84],
    'Air_traffic': [201050, 85730, 95377, 309783, 52253, 82577, 54243, 73494, 39691],
    'Parking_accesses': [None, None, None, None, None, None, None, None, None],
    'Staff_work': [1997.1, 855.9, 1044, 2363.9, 1013.1, None, 283, 183, 146],
    'Underground_infrastructures': [30300, 14700, 5700, 26250, 2250, 0, 0, 8650, 0],
    'Flooded_areas': [None, None, None, None, None, None, None, None, None],
})

sensitivity_normalized = normalize_columns(sensitivity_indicators)
sensitivity_normalized
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Soil_sealing</th><th>Passengers</th><th>Buildings_bad_conditions_or_maintenance</th><th>Age_buildings</th><th>Air_traffic</th><th>Parking_accesses</th><th>Staff_work</th><th>Underground_infrastructures</th><th>Flooded_areas</th></tr><tr><th>airport</th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>Milano Malpensa</th><td>0.756349</td><td>0.573735</td><td>NaN</td><td>0.24</td><td>0.597422</td><td>NaN</td><td>0.834618</td><td>1.000000</td><td>NaN</td></tr><tr><th>Milano Linate</th><td>0.114619</td><td>0.058069</td><td>NaN</td><td>0.42</td><td>0.170457</td><td>NaN</td><td>0.320078</td><td>0.485149</td><td>NaN</td></tr><tr><th>Bergamo Orio al Serio</th><td>0.114619</td><td>0.234872</td><td>NaN</td><td>0.44</td><td>0.206174</td><td>NaN</td><td>0.404888</td><td>0.188119</td><td>NaN</td></tr><tr><th>Roma Fiumicino</th><td>1.000000</td><td>1.000000</td><td>NaN</td><td>0.04</td><td>1.000000</td><td>NaN</td><td>1.000000</td><td>0.866337</td><td>NaN</td></tr><tr><th>Roma Ciampino</th><td>0.000000</td><td>0.029179</td><td>NaN</td><td>0.88</td><td>0.046510</td><td>NaN</td><td>0.390955</td><td>0.074257</td><td>NaN</td></tr><tr><th>Napoli Capodichino</th><td>0.057653</td><td>0.157594</td><td>NaN</td><td>1.00</td><td>0.158783</td><td>NaN</td><td>NaN</td><td>0.000000</td><td>NaN</td></tr><tr><th>Palermo Punta Raisi</th><td>0.177076</td><td>0.058535</td><td>NaN</td><td>0.00</td><td>0.053878</td><td>NaN</td><td>0.061770</td><td>0.000000</td><td>NaN</td></tr><tr><th>Catania Fontanarossa</th><td>0.063143</td><td>0.141172</td><td>NaN</td><td>0.72</td><td>0.125154</td><td>NaN</td><td>0.016682</td><td>0.285479</td><td>NaN</td></tr><tr><th>Cagliari Elmas</th><td>0.077557</td><td>0.000000</td><td>NaN</td><td>0.46</td><td>0.000000</td><td>NaN</td><td>0.000000</td><td>0.000000</td><td>NaN</td></tr></tbody></table>

### Adaptative capacity

These indicators are defined by the classes reported below and included in [De Vivo et al. (2022)](https://doi.org/10.1007/s11069-021-05066-0). If the indicator is present or absent, its value will be 0.9 or 0.1, respectively.

#### Risk awareness: Initiatives for mitigation to climate change

1.  Adherence to “NetZero2050” Programme (neutrality 3+)
    
2.  Certification ISO 50001 and initiatives of “energy saving”
    
3.  Neutrality 3+ Airport carbon accreditation
    
4.  Neutrality 4+ Airport carbon accreditation; EP-100 intelligent use of energy from “The Climate Group”- Certification ISO 50001
    
5.  Level 2 Airport carbon accreditation, environmental improvement program
    
6.  Commitment to obtaining certfiication
    

#### Initiatives for adaptation to climate change

-   **Efficient drainage system**
    
    1.  Present
        
-   **Insurance policy for extreme events**
    
    1.  Absent
        
-   **Monitoring and alarm system**
    
    1.  Present
        
    2.  Present (but alert wind shear)
        
    3.  Absent
        
-   **Bioinfiltration and permeable pavements**
    
    1.  Present
        
    2.  Absent
        
-   **Risk awareness (and initiatives of mitigation)**
    
    1.  Risk management framework
        
    2.  Development of local (Urban) climate change mitigation and adaptation strategies
        
    3.  Sustainability Report 2019
        
    4.  gesap environmental report
        
    5.  Absent
        

#### Guidelines for adaptation plan to climate change

1.  Plan (PACC) and regional strategy for adaptation to climate change
    
2.  Regional plan under development
    
3.  Absent
    
4.  Sustainable Energy and Climate Action Plan (Covenant of Mayors)
    
5.  Sustainable Energy and Climate Action Plan (Covenant of Mayors) municipality of Catania
    
6.  Regional climate change adaptation strategy
    

<table class="table"><thead><tr class="row-odd"><th class="head"><p>Class No.</p></th><th class="head"><p>Description</p></th><th class="head"><p>Value Range</p></th><th class="head"><p>Indicator Range (0-1)</p></th></tr></thead><tbody><tr class="row-even"><td><p>1</p></td><td><p>Optimal</p></td><td><p>0 - 0.2</p></td><td><p>0.1</p></td></tr><tr class="row-odd"><td><p>2</p></td><td><p>Quite Positive</p></td><td><p>0.2 - 0.4</p></td><td><p>0.3</p></td></tr><tr class="row-even"><td><p>3</p></td><td><p>Neutral</p></td><td><p>0.4 - 0.6</p></td><td><p>0.5</p></td></tr><tr class="row-odd"><td><p>4</p></td><td><p>Quite Negative</p></td><td><p>0.6 - 0.8</p></td><td><p>0.7</p></td></tr><tr class="row-even"><td><p>5</p></td><td><p>Critical</p></td><td><p>0.8 - 1</p></td><td><p>0.9</p></td></tr></tbody></table>

Define the adaptive capacity indicators and their values: (use `None` where data is not available)

```python
adaptive_indicators = to_dataframe({
    'Vegetation_zone': [None, None, None, None, None, None, None, None, None],
    'Initiatives_for_optimization_of_energy ': [0.3, 0.3, 0.3, 0.1, 0.1, 0.3, 0.5, 0.7, 0.7],
    'Initiatives_mitigation_climate_change_risk_awareness': [0.3, 0.3, 0.3, 0.1, 0.1, 0.3, 0.5, 0.7, 0.7],
    'Efficient_drainage_system': [0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1],
    'Monitoring_and_alarm_system': [0.1, 0.1, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3],
    'Bioinfiltration_and_permeable_pavements': [0.9, 0.9, 0.1, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
    'Green_wall': [0.1, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
    'Green_roof': [0.1, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
    'Heat_resistent_coating': [0.9, 0.9, 0.9, 0.1, 0.9, 0.9, 0.9, 0.9, 0.9],
    'Insurance_policy_for_extreme_events': [0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
    'Guidelines_for_adaptation_climate_change': [0.3, 0.3, 0.3, 0.5, 0.5, 0.9, 0.3, 0.3, 0.3],
    'Evening_departures': [None, None, None, None, None, None, None, None, None]
})

# As defined in the example, the indicators are already normalized into the range [0, 1]
adaptive_normalized = adaptive_indicators
adaptive_normalized
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Vegetation_zone</th><th>Initiatives_for_optimization_of_energy</th><th>Initiatives_mitigation_climate_change_risk_awareness</th><th>Efficient_drainage_system</th><th>Monitoring_and_alarm_system</th><th>Bioinfiltration_and_permeable_pavements</th><th>Green_wall</th><th>Green_roof</th><th>Heat_resistent_coating</th><th>Insurance_policy_for_extreme_events</th><th>Guidelines_for_adaptation_climate_change</th><th>Evening_departures</th></tr><tr><th>airport</th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>Milano Malpensa</th><td>NaN</td><td>0.3</td><td>0.3</td><td>0.1</td><td>0.1</td><td>0.9</td><td>0.1</td><td>0.1</td><td>0.9</td><td>0.9</td><td>0.3</td><td>NaN</td></tr><tr><th>Milano Linate</th><td>NaN</td><td>0.3</td><td>0.3</td><td>0.1</td><td>0.1</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.3</td><td>NaN</td></tr><tr><th>Bergamo Orio al Serio</th><td>NaN</td><td>0.3</td><td>0.3</td><td>0.1</td><td>0.3</td><td>0.1</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.3</td><td>NaN</td></tr><tr><th>Roma Fiumicino</th><td>NaN</td><td>0.1</td><td>0.1</td><td>0.1</td><td>0.3</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.1</td><td>0.9</td><td>0.5</td><td>NaN</td></tr><tr><th>Roma Ciampino</th><td>NaN</td><td>0.1</td><td>0.1</td><td>0.1</td><td>0.3</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.5</td><td>NaN</td></tr><tr><th>Napoli Capodichino</th><td>NaN</td><td>0.3</td><td>0.3</td><td>0.1</td><td>0.3</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>NaN</td></tr><tr><th>Palermo Punta Raisi</th><td>NaN</td><td>0.5</td><td>0.5</td><td>0.1</td><td>0.3</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.3</td><td>NaN</td></tr><tr><th>Catania Fontanarossa</th><td>NaN</td><td>0.7</td><td>0.7</td><td>0.1</td><td>0.3</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.3</td><td>NaN</td></tr><tr><th>Cagliari Elmas</th><td>NaN</td><td>0.7</td><td>0.7</td><td>0.1</td><td>0.3</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.9</td><td>0.3</td><td>NaN</td></tr></tbody></table>

### Vulnerability calculation

We combine the sensitivity and adaptive capacity indicators by taking the mean at each location, then calculate a single vulnerability indicator by taking the mean of these two components.

Vulnerability indicators are computed separately for each hazard, only taking into account the relevant indicators from sensitivity and adaptive capacity.

```python
def calculate_vulnerability(sensitivity, adaptive_capacity, only=None):
    # Take mean of each category, then average
    return 0.5 * (
        sensitivity[[col for col in sensitivity.columns if (only is None or col in only)]].mean(skipna=True, axis=1)
        + adaptive_capacity[[col for col in adaptive_capacity.columns if (only is None or col in only)]].mean(skipna=True, axis=1)
    )

vulnerability_temp = calculate_vulnerability(sensitivity_normalized, adaptive_normalized, only={
    'Soil_sealing', 'Passengers', 'Buildings_bad_conditions_or_maintenance',
    'Age_buildings', 'Air_traffic', 'Parking_accesses', 'Staff_work',
    'Vegetation_zone', 'Initiatives_for_optimization_of_energy', 'Green_wall',
    'Green_roof', 'Heat_resistent_coating', 'Insurance_policy_for_extreme_events',
    'Guidelines_for_adaptation_climate_change', 'Evening departures'
})

vulnerability_precip = calculate_vulnerability(sensitivity_normalized, adaptive_normalized, only={
    'Soil_sealing', 'Passengers', 'Buildings_bad_conditions_or_maintenance',
    'Age_buildings', 'Air_traffic', 'Underground_infrastructures', 'Flooded_areas',
    'Vegetation_zone', 'Initiatives_mitigation_climate_change_risk_awareness',
    'Efficient_drainage_system', 'Insurance_policy_for_extreme_events',
    'Monitoring_and_alarm_system', 'Bioinfiltration_and_permeable_pavements',
    'Guidelines_for_adaptation_climate_change'
})

ax = pd.DataFrame.from_dict({
    'Temperature Vulnerability': vulnerability_temp,
    'Precipitation Vulnerability': vulnerability_precip,
}).plot.barh(xlim=(0, 1))
```

![../../../../\_images/9a6cc29b92904ddf841fbadd40a7f3f285760c0f3d43125de3648a210efda815.png](https://handbook.climaax.eu/_images/9a6cc29b92904ddf841fbadd40a7f3f285760c0f3d43125de3648a210efda815.png)

## Step 6: Calculate Risk

The risk (`R`) will be computed by multiplication of the three components hazard (`H`), exposure (`E`) and vulnerability (`V`):

```none
R = H * E * V
```

```python
risk_table = pd.DataFrame.from_dict({
    'Temperature hazard': hazard_temp,
    'Precipitation hazard': hazard_precip,
    'Exposure': exposure,
    'Temperature Vulnerability': vulnerability_temp,
    'Precipitation Vulnerability': vulnerability_precip,
    # Calculate the risk by multiplying the components
    'Temperature risk': hazard_temp * exposure * vulnerability_temp,
    'Precipitation risk': hazard_precip * exposure * vulnerability_precip,
})

# Export the table to the data folder
risk_table.to_csv(os.path.join(indicators_path, f'risk_{region_name}.csv'))

# Show the table
risk_table
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Temperature hazard</th><th>Precipitation hazard</th><th>Exposure</th><th>Temperature Vulnerability</th><th>Precipitation Vulnerability</th><th>Temperature risk</th><th>Precipitation risk</th></tr><tr><th>airport</th><th></th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>Milano Malpensa</th><td>0.000000</td><td>0.958177</td><td>0.830052</td><td>0.530212</td><td>0.533417</td><td>0.000000</td><td>0.424247</td></tr><tr><th>Milano Linate</th><td>0.019900</td><td>0.418003</td><td>0.266326</td><td>0.498322</td><td>0.341496</td><td>0.002641</td><td>0.038017</td></tr><tr><th>Bergamo Orio al Serio</th><td>0.016169</td><td>0.226971</td><td>0.200527</td><td>0.530055</td><td>0.285045</td><td>0.001719</td><td>0.012973</td></tr><tr><th>Roma Fiumicino</th><td>0.006219</td><td>0.484378</td><td>0.776851</td><td>0.734000</td><td>0.623967</td><td>0.003546</td><td>0.234792</td></tr><tr><th>Roma Ciampino</th><td>0.126866</td><td>0.221027</td><td>0.208675</td><td>0.544664</td><td>0.336328</td><td>0.014419</td><td>0.015512</td></tr><tr><th>Napoli Capodichino</th><td>0.128109</td><td>0.820619</td><td>0.105080</td><td>0.621754</td><td>0.420736</td><td>0.008370</td><td>0.036280</td></tr><tr><th>Palermo Punta Raisi</th><td>0.076675</td><td>0.786895</td><td>0.210126</td><td>0.425126</td><td>0.278949</td><td>0.006849</td><td>0.046123</td></tr><tr><th>Catania Fontanarossa</th><td>1.000000</td><td>0.853814</td><td>0.091670</td><td>0.496615</td><td>0.400161</td><td>0.045525</td><td>0.031320</td></tr><tr><th>Cagliari Elmas</th><td>0.328431</td><td>0.000000</td><td>0.245209</td><td>0.443756</td><td>0.320422</td><td>0.035738</td><td>0.000000</td></tr></tbody></table>

### Visualizing the absolute risk indicators

Because the hazard, exposure and vulnerability indicators are normalized into the range 0 to 1, the risk indicator as a product of these components also lies in the range 0 to 1. The higher its value, the larger the risk.

```python
ax = risk_table[['Temperature risk', 'Precipitation risk']].plot.barh(title='Risk indicators')
```

![../../../../\_images/6e423e7d115559dcfb065807a33ec1a5351b3717fd01091df531cc1e0942ce17.png](https://handbook.climaax.eu/_images/6e423e7d115559dcfb065807a33ec1a5351b3717fd01091df531cc1e0942ce17.png)

```python
fig, axs = plt.subplots(1, 3, width_ratios=[20, 20, 1], figsize=(8, 4))

for ax, name in zip(axs, ['Temperature risk', 'Precipitation risk']):
    ax.set_title(name)
    sc = ax.scatter(
        coords.longitude,
        coords.latitude,
        c=risk_table[name],
        cmap='RdYlBu_r',
        vmin=0.0,  # minimum value of color scale
        vmax=0.5,  # maximum value of color scale
        edgecolor='black',
    )
    ax.set_xlabel('Longitude [°E]')
    ax.set_ylabel('Latitude [°N]')
    ctx.add_basemap(ax, crs='EPSG:4326', source=ctx.providers.CartoDB.Positron, attribution=False)

fig.colorbar(sc, cax=axs[2], orientation='vertical', label='Risk indicator')
fig.tight_layout()
```

![../../../../\_images/10b5700aadb888473d359d9f0e1550451c7d4ace222d26cf792926aa03bd9a53.png](https://handbook.climaax.eu/_images/10b5700aadb888473d359d9f0e1550451c7d4ace222d26cf792926aa03bd9a53.png)

### Classify relative risk

Evaluate the risk classes for each airport with a quantile method, classifying each airport **relative** to all other airports.

```python
def classify_risk(risk, classes=['Very Low', 'Low', 'Medium', 'High', 'Very High']):
    return pd.qcut(risk, q=len(classes), labels=classes)

risk_classes = pd.DataFrame.from_dict({
    c: classify_risk(risk_table[c]) for c in ['Temperature risk', 'Precipitation risk']
})
```

```python
def highlight_class_column(s):
    '''Color the table entries based on the risk classes'''
    colors = {
        'Very Low': 'background-color: #2c7bb6; color: white;',
        'Low': 'background-color: #abd9e9;',
        'Medium': 'background-color: #ffffbf;',
        'High': 'background-color: #fdae61;',
        'Very High': 'background-color: #d7191c; color: white;'
    }
    return [colors.get(val, '') for val in s]

risk_classes.style.apply(highlight_class_column, axis=0)
```

<table id="T_ff60b"><thead><tr><th class="blank level0">&nbsp;</th><th id="T_ff60b_level0_col0" class="col_heading level0 col0">Temperature risk</th><th id="T_ff60b_level0_col1" class="col_heading level0 col1">Precipitation risk</th></tr><tr><th class="index_name level0">airport</th><th class="blank col0">&nbsp;</th><th class="blank col1">&nbsp;</th></tr></thead><tbody><tr><th id="T_ff60b_level0_row0" class="row_heading level0 row0">Milano Malpensa</th><td id="T_ff60b_row0_col0" class="data row0 col0">Very Low</td><td id="T_ff60b_row0_col1" class="data row0 col1">Very High</td></tr><tr><th id="T_ff60b_level0_row1" class="row_heading level0 row1">Milano Linate</th><td id="T_ff60b_row1_col0" class="data row1 col0">Low</td><td id="T_ff60b_row1_col1" class="data row1 col1">High</td></tr><tr><th id="T_ff60b_level0_row2" class="row_heading level0 row2">Bergamo Orio al Serio</th><td id="T_ff60b_row2_col0" class="data row2 col0">Very Low</td><td id="T_ff60b_row2_col1" class="data row2 col1">Very Low</td></tr><tr><th id="T_ff60b_level0_row3" class="row_heading level0 row3">Roma Fiumicino</th><td id="T_ff60b_row3_col0" class="data row3 col0">Low</td><td id="T_ff60b_row3_col1" class="data row3 col1">Very High</td></tr><tr><th id="T_ff60b_level0_row4" class="row_heading level0 row4">Roma Ciampino</th><td id="T_ff60b_row4_col0" class="data row4 col0">High</td><td id="T_ff60b_row4_col1" class="data row4 col1">Low</td></tr><tr><th id="T_ff60b_level0_row5" class="row_heading level0 row5">Napoli Capodichino</th><td id="T_ff60b_row5_col0" class="data row5 col0">High</td><td id="T_ff60b_row5_col1" class="data row5 col1">Medium</td></tr><tr><th id="T_ff60b_level0_row6" class="row_heading level0 row6">Palermo Punta Raisi</th><td id="T_ff60b_row6_col0" class="data row6 col0">Medium</td><td id="T_ff60b_row6_col1" class="data row6 col1">High</td></tr><tr><th id="T_ff60b_level0_row7" class="row_heading level0 row7">Catania Fontanarossa</th><td id="T_ff60b_row7_col0" class="data row7 col0">Very High</td><td id="T_ff60b_row7_col1" class="data row7 col1">Low</td></tr><tr><th id="T_ff60b_level0_row8" class="row_heading level0 row8">Cagliari Elmas</th><td id="T_ff60b_row8_col0" class="data row8 col0">Very High</td><td id="T_ff60b_row8_col1" class="data row8 col1">Very Low</td></tr></tbody></table>

## Next steps

Options to continue with the risk assessment:

-   Other hazard, exposure or vulnerability indicators can be integrated in the risk assessment following the normalisation approach as demonstrated in this notebook. Extend the corresponding location-specific tables created above with appropriate values to expand the scope of the risk asssessment and customise it so it reflects your priorities and interests.
    
-   Run the risk assessment for different time periods and climate scenarios. Take care, however, when comparing the risk results from different periods/scenarios as the method based on normalisation provides a relative assessment of risk within each workflow application (i.e., within each scenario/period).
    
-   Run the workflow for multiple climate model projections to obtain an estimate of uncertainty. A simple measure of uncertainty is the standard deviation around the mean of an ensemble of models.
    

See also

Our data dashboards on [EURO-CORDEX model biases](https://handbook.climaax.eu/dashboards/bias-uncertainty/) and [climate scenarios](https://handbook.climaax.eu/dashboards/scenarios/) provide relevant information on temperature and precipitation projections for a quick estimation of projection uncertainty.
