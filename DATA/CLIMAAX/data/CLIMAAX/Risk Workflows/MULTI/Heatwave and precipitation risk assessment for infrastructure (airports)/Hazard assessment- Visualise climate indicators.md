---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "MULTI"
workflow: "Heatwave and precipitation risk assessment for infrastructure (airports)"
hierarchy: ["MULTI","Heatwave and precipitation risk assessment for infrastructure (airports)","Hazard assessment: Visualise climate indicators"]
level: 3
title: "Hazard assessment: Visualise climate indicators"
url: "https://handbook.climaax.eu/notebooks/workflows/MULTI/01_Infrastructure_heat_precipitation/Hazard_indicators_plot.html"
scraped_at: "2026-11-18T12:08:52.822Z"
code_included: true
---

# Hazard assessment: Visualise climate indicators

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [MULTI\_HAZARD](https://github.com/CLIMAAX/MULTI_HAZARD) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

## Preparation work

### Load libraries

```python
import os

import cartopy.crs as ccrs
import cartopy.feature as cfeature
from cartopy.mpl.ticker import LongitudeFormatter, LatitudeFormatter
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
```

### Area of interest

```python
region_name = 'IT'
```

### Path configuration

```python
# Path to the folder containing the NetCDF files
indicators_path = f'data_{region_name}/indicators/uerra'

# Path to save the maps
output_maps = os.path.join(indicators_path, 'maps')
os.makedirs(output_maps, exist_ok=True)
```

Tip

Adapt the `indicators_path` to match the `output_folder` of the [previous workflow step](https://handbook.climaax.eu/notebooks/workflows/MULTI/01_Infrastructure_heat_precipitation/Hazard_indicators_compute.html) for the dataset you want to visualise.

### Plotting helpers

```python
# Choose a label to identify the dataset in plot titles
dataset_label = os.path.basename(indicators_path)
```

```python
def configure_map(ax, title=None):
    ax.add_feature(cfeature.COASTLINE)
    ax.add_feature(cfeature.BORDERS, linestyle='-', edgecolor='black')
    gl = ax.gridlines(draw_labels=True, linewidth=0.5, color='gray', alpha=0.0)
    gl.top_labels = False
    gl.right_labels = False
    gl.xformatter = LongitudeFormatter()
    gl.yformatter = LatitudeFormatter()
    if title is not None:
        ax.set_title(title)
```

## Maps of the number of days above 35°, 40° and 45°C

For each NetCDF file, we extract the variabble `tx_days_above`, which represents the number of days exceeding the temperature thresholds.

```python
thresholds = [35, 40, 45]  # °C

NumbDays_arrays = {}
global_min_NumbDays =  np.inf
global_max_NumbDays = -np.inf

for threshold in thresholds:
    NumbDays = xr.open_dataarray(os.path.join(indicators_path, f"Temp_DaysAbove{threshold}.nc"))
    NumbDays_arrays[threshold] = NumbDays
    # Keep track of min and max values for colorbar scaling
    global_min_NumbDays = np.nanmin([global_min_NumbDays, np.nanmin(NumbDays.values)])
    global_max_NumbDays = np.nanmax([global_max_NumbDays, np.nanmax(NumbDays.values)])

print(f"Global min: {global_min_NumbDays}, Global max: {global_max_NumbDays}")
```

```myst-ansi
Global min: 0.0, Global max: 54.8
```

```python
fig, axs = plt.subplots(nrows=1, ncols=3, figsize=(14, 4.5), subplot_kw={'projection': ccrs.PlateCarree()})
fig.suptitle(f'Number of Days above Maximum Temperature Exceeded ({dataset_label})', fontweight='bold')

plot_kwargs = {
    'cmap': plt.get_cmap('Reds', 11),
    'vmin': global_min_NumbDays,
    'vmax': global_max_NumbDays,
    'transform': ccrs.PlateCarree()
}
for ax, threshold in zip(axs, thresholds):
    configure_map(ax, title=f'Days above {threshold}°C')
    da = NumbDays_arrays[threshold]
    im = ax.pcolormesh(da['longitude'], da['latitude'], da.values, **plot_kwargs)

fig.colorbar(im, ax=axs, orientation='horizontal', fraction=0.05, pad=0.1, label='Number of Days')

fig.savefig(os.path.join(output_maps, "NumDaysTempExceeded_comparison.png"))
```

![../../../../\_images/eb923b52670961f9e95c93a91d12da0968150c33419e83d083cd4fe138b2777c.png](https://handbook.climaax.eu/_images/eb923b52670961f9e95c93a91d12da0968150c33419e83d083cd4fe138b2777c.png)

## Maps of the percentiles of extreme temperature

```python
percentiles = [95., 99.9]

TempPercentile_arrays = {}
global_min_TempPercentile =  np.inf
global_max_TempPercentile = -np.inf

for percentile in percentiles:
    perc_filename = str(percentile).rstrip("0").replace(".", "")
    TempPercentile = xr.open_dataarray(os.path.join(indicators_path, f"Temp_P{perc_filename}.nc"))
    TempPercentile_arrays[percentile] = TempPercentile
    # Keep track of max and min values for colorbar scaling
    global_min_TempPercentile = np.nanmin([global_min_TempPercentile, np.nanmin(TempPercentile.values)])
    global_max_TempPercentile = np.nanmax([global_max_TempPercentile, np.nanmax(TempPercentile.values)])

print(f"Global min: {global_min_TempPercentile}, Global max: {global_max_TempPercentile}")
```

```myst-ansi
Global min: 10.918024063110352, Global max: 47.45762634277344
```

```python
fig, axs = plt.subplots(nrows=1, ncols=2, figsize=(11, 5), subplot_kw={'projection': ccrs.PlateCarree()})
fig.suptitle(f'Maximum Temperature ({dataset_label})', fontweight='bold')

plot_kwargs = {
    'cmap': plt.get_cmap('Reds', 11),
    'vmin': global_min_TempPercentile,
    'vmax': global_max_TempPercentile,
    'transform': ccrs.PlateCarree()
}
for ax, percentile in zip(axs, percentiles):
    configure_map(ax, title=f'{percentile} Percentile')
    da = TempPercentile_arrays[percentile]
    im = ax.pcolormesh(da['longitude'], da['latitude'], da.values, **plot_kwargs)

fig.colorbar(im, ax=axs, orientation='horizontal', fraction=0.05, pad=0.1, label='Temperature [°C]')

fig.savefig(os.path.join(output_maps, "Temp_percentiles_comparison.png"))
```

![../../../../\_images/3054c6f2efde924b7c6a92034d71c59fcb77158123abce481e0fd0796a946c54.png](https://handbook.climaax.eu/_images/3054c6f2efde924b7c6a92034d71c59fcb77158123abce481e0fd0796a946c54.png)

## Maps of Percentiles 99, 99.5 and 99.9 of Precipitation

```python
percentiles = [99., 99.5, 99.9]

PrecipPercentile_arrays = {}
global_min_PrecipPercentile =  np.inf
global_max_PrecipPercentile = -np.inf

for percentile in percentiles:
    perc_filename = str(percentile).rstrip("0").replace(".", "")
    PrecipPercentile = xr.open_dataarray(os.path.join(indicators_path, f"Precip_P{perc_filename}.nc"))
    PrecipPercentile_arrays[percentile] = PrecipPercentile
    # Keep track of max and min values for colorbar scaling
    global_min_PrecipPercentile = np.nanmin([global_min_PrecipPercentile, np.nanmin(PrecipPercentile.values)])
    global_max_PrecipPercentile = np.nanmax([global_max_PrecipPercentile, np.nanmax(PrecipPercentile.values)])

print(f"Global min: {global_min_PrecipPercentile}, Global max: {global_max_PrecipPercentile}")
```

```myst-ansi
Global min: 14.556718826293945, Global max: 143.30715942382812
```

```python
fig, axs = plt.subplots(nrows=1, ncols=3, figsize=(16, 5), subplot_kw={'projection': ccrs.PlateCarree()})
fig.suptitle(f'Percentile of Extreme Precipitation ({dataset_label})', fontweight='bold')

plot_kwargs = {
    'cmap': plt.get_cmap('Blues', 11),
    'vmin': global_min_PrecipPercentile,
    'vmax': global_max_PrecipPercentile,
    'transform': ccrs.PlateCarree()
}
for ax, percentile in zip(axs, percentiles):
    configure_map(ax, title=f'{percentile} Percentile')
    da = PrecipPercentile_arrays[percentile]
    im = ax.pcolormesh(da['longitude'], da['latitude'], da.values, **plot_kwargs)

fig.colorbar(im, ax=axs, orientation='horizontal', fraction=0.05, pad=0.1, label='Precipitation [mm/day]')

fig.savefig(os.path.join(output_maps, "Precip_percentile_comparison.png"))
```

![../../../../\_images/50895e7f314974c693e9e6c80eebf2e2e03aee5068b9ae7e1230d2ede608e91f.png](https://handbook.climaax.eu/_images/50895e7f314974c693e9e6c80eebf2e2e03aee5068b9ae7e1230d2ede608e91f.png)

## Maps of Return Levels based on the Return Periods 10, 20, 30, 50, 100, 150 years

```python
return_ds = xr.open_dataset(os.path.join(indicators_path, 'Precip_return_levels_gumbel.nc'))
```

```python
return_periods = [10, 20, 30, 50, 100, 150]

global_min_ReturnPeriod = np.min([return_ds[f"return_period_{period}_y"].min() for period in return_periods])
global_max_ReturnPeriod = np.max([return_ds[f"return_period_{period}_y"].max() for period in return_periods])

print(f"Global min: {global_min_ReturnPeriod}, Global max: {global_max_ReturnPeriod}")
```

```myst-ansi
Global min: 33.809383392333984, Global max: 246.80718994140625
```

```python
fig, axs = plt.subplots(nrows=2, ncols=3, figsize=(14, 8), subplot_kw={'projection': ccrs.PlateCarree()})
fig.suptitle(f'Precipitation Levels from Return Periods ({dataset_label})', fontweight='bold')

plot_kwargs = {
    'cmap': plt.get_cmap('Blues', 11),
    'vmin': global_min_ReturnPeriod,
    'vmax': global_max_ReturnPeriod,
    'transform': ccrs.PlateCarree()
}
for ax, period in zip(axs.flatten(), return_periods):
    configure_map(ax, title=f'Return period {period} years')
    da = return_ds[f"return_period_{period}_y"]
    im = ax.pcolormesh(da['longitude'], da['latitude'], da.values, **plot_kwargs)

fig.colorbar(im, ax=axs, orientation='horizontal', fraction=0.05, pad=0.1, label='Precipitation Levels [mm]')

fig.savefig(os.path.join(output_maps, "returnPeriod_comparison.png"))
```

![../../../../\_images/96ea745d306cb21d1a5ffe0bbf60ef2b85f02b5c1a172288a2459c163f119ab1.png](https://handbook.climaax.eu/_images/96ea745d306cb21d1a5ffe0bbf60ef2b85f02b5c1a172288a2459c163f119ab1.png)

## Next step

Create a hazard indicator from these climate information and combine with exposure and vulnerability to obtain a risk indicator in the [risk assessment for airport infrastructure](https://handbook.climaax.eu/notebooks/workflows/MULTI/01_Infrastructure_heat_precipitation/Risk_assessment_airports.html).

For climate projection data, an additional [visualisation of changes](https://handbook.climaax.eu/notebooks/workflows/MULTI/01_Infrastructure_heat_precipitation/Hazard_indicators_plot_change.html) is available.
