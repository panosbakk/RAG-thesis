---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "RIVER & COASTAL FLOODS"
workflow: "River floods (discharges)"
hierarchy: ["RIVER & COASTAL FLOODS","River floods (discharges)","Hazard assessment (analysis)"]
level: 3
title: "Hazard assessment (analysis)"
url: "https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_discharge_analysis.html"
scraped_at: "2026-11-18T12:06:42.016Z"
code_included: true
---

# Hazard assessment for river flooding using river discharge statistics

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FLOODS](https://github.com/CLIMAAX/FLOODS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

This workflow uses the dataset of hydrological climate impact indicators by SMHI that is [available via the Copernicus Data Store](https://doi.org/10.24381/cds.73237ad6).

To execute this notebook, the dataset of European river discharges will first be retrieved from the CLIMAAX data server, where a prepared copy is stored for easier and faster access. However, if you would like to download the data directly from CDS or if the dataset copy is not available, you can use the [previous notebook](https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_get_data.html) to download the data.

Note

The plots produced in this notebook are made interactive (when executed by the user), making it possible to explore the data by zooming in or enabling/disabling the data layers. We encourage you to make full use of this functionality to obtain a clear picture of the data. {tip}

## Preparation work

### Load libraries

Find more info about the libraries used in this workflow here

In this notebook we will use the following Python libraries:

-   [os](https://docs.python.org/3/library/os.html) - provides a way to interact with the operating system, allowing the creation of directories and file manipulation.
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations in Python, widely used for array operations and mathematical functions.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - library for working with labelled multi-dimensional arrays.
    
-   [geopandas](https://geopandas.org/en/stable/), [pyogrio](https://pyogrio.readthedocs.io/) - libraries for working with geospatial datasets.
    
-   [shapely](https://github.com/shapely/shapely) - library for manipulation and analysis of geometric objects.
    
-   [plotly](https://plotly.com/python/getting-started/) - interactive plotting library.
    

These libraries collectively enable the download, processing, analysis, and visualization of geospatial and numerical data in this workflow.

```python
import os

import pooch
import numpy as np
import xarray as xr
import geopandas as gpd
import pyogrio
from shapely.geometry import Point
import dask.diagnostics
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
```

### Select area of interest

First, we will define the coordinates of the area of interest. Based on these coordinates we will be able to identify the relevant catchment within the river discharges dataset and subset the data for further processing.

The river discharges dataset contants river discharges corresponding to a large number of small-scale catchments. Below we can specify coordinates of a location (WGS84 coordinates) that corresponds to the section of a river that we are interested in. This location will subsequently be snapped to the corresponding catchment in the dataset.

The `locname` variable will be used when adding titles to figures or saving output files.

```python
locname = 'Putna_Romania'
loc = [26.84194444, 45.88861111]  # longitude [°E], latitude [°N]

# locname = 'Zilina_Slovakia'
# loc = [18.717, 49.25]

# locname = 'Maastricht_NL'
# loc = [5.697, 50.849]
```

### Create the directory structure

First, we need to create the directory structure where the inputs and outputs of the workflow are stored.  
In the next cell will create the directory called `FLOOD_RIVER_discharges` in the same directory where this notebook is saved.

If you have already ran the [notebook for downloading](https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_get_data.html) the river discharges dataset directly from CDS, the workflow folder may already be present on your computer, and the pre-processed data is already found in the path defined under `data_folder`. Otherwise, the preprocessed data will be retrieved in this notebook from the CLIMAAX data server.

```python
# Define the folder for the flood workflow
workflow_folder = 'FLOOD_RIVER_discharges'
os.makedirs(workflow_folder, exist_ok=True)

data_folder = os.path.join(workflow_folder, 'data')
os.makedirs(data_folder, exist_ok=True)
```

```python
# Define directory for plots within the previously defined workflow folder
plot_dir = os.path.join(workflow_folder, f'plots_{locname}')
os.makedirs(plot_dir, exist_ok=True)
```

## Data selection

### Checking data availability

In this step we will check if the necessary data is already available in the workflow folder or access it from the [CLIMAAX cloud storage](https://handbook.climaax.eu/resources/datasets/river_discharges_mirror.html).

```python
def open_from_climaax_mirror(file):
    return xr.open_zarr(f'https://object-store.os-api.cci1.ecmwf.int/climaax/river_discharge_mirror/{file}.zarr')

# Folder of a local EHYPE dataset (if available, see the get_data notebook).
# If the folder doesn't exist, data is accessed from the CLIMAAX cloud storage.
data_folder_catch = os.path.join(data_folder, 'EHYPEcatch')
```

We will open the four datasets in order to use them in the subsequent analysis.

```python
def preprocess_daily(ds):
    filename = os.path.basename(ds.encoding['source'])
    _, _, catchmodel, gcm, _, _, rcm, _, _, _ = filename.split('_')
    return ds.expand_dims({
        'catchmodel': [catchmodel],
        'gcm_rcm': [f'{gcm}_{rcm}'],
    })

if not os.path.isdir(data_folder_catch):
    print('Accessing daily river discharges from CLIMAAX cloud storage')
    ds_day = open_from_climaax_mirror('rdis_day_E-HYPEcatch_allmodels')
else:
    print('Loading from local daily river discharges dataset')
    ds_day = xr.open_mfdataset(
        os.path.join(data_folder_catch, 'rdis_day_E-HYPEcatch*-EUR-11_*_catch_v1.nc'),
        preprocess=preprocess_daily,
        chunks="auto"
    )
```

```myst-ansi
Accessing daily river discharges from CLIMAAX cloud storage
```

```python
def preprocess_monthly_mean(ds):
    filename = os.path.basename(ds.encoding['source'])
    _, _, _, catchmodel, gcm, scenario, _, rcm, _, time_period, _, _ = filename.split('_')
    ds['time'] = ds.time.dt.month
    return ds.expand_dims({
        'time_period': [time_period],
        'scenario': [scenario],
        'catchmodel': [catchmodel],
        'gcm_rcm': [f'{gcm}_{rcm}'],
    })

if not os.path.isdir(data_folder_catch):
    print('Accessing monthly mean river discharges from CLIMAAX cloud storage')
    ds_mon = open_from_climaax_mirror('rdis_ymonmean_abs_E-HYPEcatch_allmodels')
else:
    print('Loading from local monthly mean river discharges dataset')
    ds_mon = xr.open_mfdataset(
        os.path.join(data_folder_catch, 'rdis_ymonmean_abs_E-HYPEcatch*-EUR-11_*_na_*_catch_v1.nc'),
        preprocess=preprocess_monthly_mean,
        chunks="auto"
    )
```

```myst-ansi
Accessing monthly mean river discharges from CLIMAAX cloud storage
```

```python
def preprocess_flood_occurence(ds):
    filename = os.path.basename(ds.encoding['source'])
    _, _, _, _, gcm, scenario, _, rcm, _, time_period, _, _ = filename.split('_')
    return ds.expand_dims({
        'scenario': [scenario],
        'gcm_rcm': [f'{gcm}_{rcm}']
    }).assign_coords({
        'time_period': ('time', [time_period])
    })

if not os.path.isdir(data_folder_catch):
    print('Accessing absolute extreme river discharges from CLIMAAX cloud storage')
    ds_flood = open_from_climaax_mirror('rdis_extremes_abs_E-HYPEcatch_allmodels')
else:
    print('Loading from local absolute extreme river discharges dataset')
    ds_flood = xr.open_mfdataset(
        os.path.join(data_folder_catch, 'rdisreturnmax*_tmean_abs_E-HYPEcatch*_catch_v1.nc'),
        preprocess=preprocess_flood_occurence
    )
```

```myst-ansi
Accessing absolute extreme river discharges from CLIMAAX cloud storage
```

```python
if not os.path.isdir(data_folder_catch):
    print('Accessing relative extreme river discharges from CLIMAAX cloud storage')
    ds_flood_rel = open_from_climaax_mirror('rdis_extremes_rel_E-HYPEcatch_allmodels')
else:
    print('Loading from local relative extreme river discharges dataset')
    ds_flood_rel = xr.open_mfdataset(
        os.path.join(data_folder_catch, 'rdisreturnmax*_tmean_rel_E-HYPEcatch*_catch_v1.nc'),
        preprocess=preprocess_flood_occurence
    )
```

```myst-ansi
Accessing relative extreme river discharges from CLIMAAX cloud storage
```

### Load catchment dataset

The river discharges dataset contains discharges corresponding to a large number of small-scale catchments, identified using a catchment ID (coordinate `id` in the dataset). For further analysis, we need to be able to subset the dataset to a specific catchment in our area of interest. In order to know the ID of the catchment we are interested in, we need to consult the [map of catchments (sub-basins)](https://doi.org/10.5281/zenodo.581451).

```python
data_folder_subbasins = os.path.join(data_folder, 'EHYPE3_subbasins')
os.makedirs(data_folder_subbasins, exist_ok=True)
```

Download the dataset of subbasins from Zenodo: The next cell will retrieve the files automatically and place them in the folder specied as `data_folder_subbasins` located in the `data_folder` (created in the previous cell). You can also download the dataset from the Zenodo web interface, unzip it and place it in the folder manually.

```python
pooch.retrieve(
    'doi:10.5281/zenodo.581451/EHYPE3_subbasins.zip',
    known_hash='ce1a48393adba92443fb99cb2651b7cfadf60af9e4cce0ad9cae8e7b52d3c684',
    fname='EHYPE3_subbasins.zip',
    path=data_folder,
    downloader=pooch.DOIDownloader(),
    processor=pooch.Unzip(extract_dir=os.path.basename(data_folder_subbasins))
)
```

We can open the dataset of catchment contours as a GeoDataFrame variable:

```python
try:
    catchments = gpd.GeoDataFrame.from_file(
        os.path.join(data_folder_subbasins, 'EHYPE3_subbasins.shp')
    )
    print('Dataset loaded.')
except pyogrio.errors.DataSourceError:
    print(
        'Dataset with subbasin contours not found. '
        f'Please download it and place it in the folder {data_folder_subbasins}'
    )

catchments = catchments.set_index(catchments['SUBID'].astype(int))
catchments
```

```myst-ansi
Dataset loaded.
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>SUBID</th><th>HAROID</th><th>geometry</th></tr><tr><th>SUBID</th><th></th><th></th><th></th></tr></thead><tbody><tr><th>8801544</th><td>8801544.0</td><td>8801544.0</td><td>MULTIPOLYGON (((-22.9068 65.75671, -22.92437 6...</td></tr><tr><th>8801548</th><td>8801548.0</td><td>8801548.0</td><td>POLYGON ((-24.42223 65.55144, -24.39406 65.537...</td></tr><tr><th>8000005</th><td>8000005.0</td><td>8000006.0</td><td>MULTIPOLYGON (((9.3944 59.15315, 9.41203 59.14...</td></tr><tr><th>8115258</th><td>8115258.0</td><td>8000006.0</td><td>POLYGON ((8.5962 59.30061, 8.59918 59.29174, 8...</td></tr><tr><th>8115717</th><td>8115717.0</td><td>8000006.0</td><td>POLYGON ((9.27409 59.01988, 9.27962 59.00213, ...</td></tr><tr><th>...</th><td>...</td><td>...</td><td>...</td></tr><tr><th>9566395</th><td>9566395.0</td><td>9566395.0</td><td>POLYGON ((0.15417 49.37083, 0.15417 49.3625, 0...</td></tr><tr><th>9581818</th><td>9581818.0</td><td>9581818.0</td><td>MULTIPOLYGON (((-4.89583 55.7375, -4.87917 55....</td></tr><tr><th>9524166</th><td>9524166.0</td><td>9524166.0</td><td>MULTIPOLYGON (((-1.12917 45.34583, -1.12083 45...</td></tr><tr><th>9581815</th><td>9581815.0</td><td>9581815.0</td><td>MULTIPOLYGON (((-4.89583 56.15417, -4.89583 56...</td></tr><tr><th>9723401</th><td>9723401.0</td><td>9723401.0</td><td>MULTIPOLYGON (((29.05417 36.6875, 29.0625 36.6...</td></tr></tbody></table>

35408 rows × 3 columns

### Selecting the catchment of interest

Now we need to identify the id of the catchment where the point of interest is located based on the coordinates stored in the variable `loc`:

```python
point = Point((loc[0], loc[1]))

in_catchment = catchments.geometry.contains(point)
if not in_catchment.any():
    raise ValueError(f"no catchment found for longitude {loc[0]}, latitude {loc[1]}")

catch_id = catchments[in_catchment].index.values[0]
print(f'Catchment ID in the E-HYPEcatch dataset: {catch_id}')
```

```myst-ansi
Catchment ID in the E-HYPEcatch dataset: 9601909
```

The catchment ID and contours will be stored in the variable `catchment`.

```python
catchment = catchments.loc[[catch_id]]
catchment
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>SUBID</th><th>HAROID</th><th>geometry</th></tr><tr><th>SUBID</th><th></th><th></th><th></th></tr></thead><tbody><tr><th>9601909</th><td>9601909.0</td><td>9600704.0</td><td>POLYGON ((26.77084 46.00417, 26.77084 45.99583...</td></tr></tbody></table>

Below, the catchment contours will be plotted on a map to check whether the correct catchment is selected. The coordinates of the selected location are indicated as a red dot, and contours of the corresponding catchment are displayed, as well as the surrounding catchments.

```python
# Creating a marker for the selected catchment (used in the visualization on the map)
catchments['select'] = np.where(catchments.index==catch_id, 1, 0)

# Select only the nearby catchments within the radius of 1 degree
catchments_sel = catchments.cx[(loc[0]-1):(loc[0]+1), (loc[1]-1):(loc[1]+1)]
```

```python
fig = go.Figure()

fig.add_trace(go.Scattermapbox(
    lat=[loc[1]],  # Latitude coordinates
    lon=[loc[0]],   # Longitude coordinates
    mode='markers',
    marker=go.scattermapbox.Marker(size=14, color='red'),
    text=['Location of interest'],  # Labels for the points
    name=''
))

fig.add_trace(go.Choroplethmapbox(
    geojson=catchments_sel.to_geo_dict(),
    locations=catchments_sel.index,
    z=catchments_sel['select'],  
    hoverinfo='text',
    text=catchments_sel['SUBID'],  
    colorscale='RdPu',
    marker={'line': {'color': 'black', 'width': 1.5}},
    marker_opacity=0.2,  
    showscale=False
))

fig.update_layout(
    mapbox_center={'lat': loc[1], 'lon': loc[0]},
    mapbox_zoom=8,
    margin={'r': 0, 't': 0, 'l': 0, 'b': 0},
    mapbox={'style': 'open-street-map'})

fig.show()

fig.write_image(os.path.join(plot_dir, f'{locname}_location_catchment_map.png'))
```

![../../../../\_images/460ff02f04b01b79fbbfeb681e0553b526cfa9205a4334811236184b1b39af51.svg](https://handbook.climaax.eu/_images/460ff02f04b01b79fbbfeb681e0553b526cfa9205a4334811236184b1b39af51.svg)

Based on the map above, we can evaluate whether we want to proceed with analysing modelled river discharges for the selected catchment. If you would like to change the catchment selection, you can go back to the start of this notebook and adjust the location coordinates.

## Evaluating daily values of historical river discharges

We will create dataset variable `ds_day_sel` which will contain the daily timeseries of river discharges only for the selected catchment:

```python
with dask.diagnostics.ProgressBar():
    ds_day_sel = ds_day.sel(id=catch_id).compute()

# Save data for selected catchment to disk for reuse in other steps of the workflow
ds_day_sel.to_netcdf(os.path.join(data_folder, f'rdis_day_E-HYPEcatch_allmodels_{catch_id}.nc'))
```

We can explore the timeseries of daily river discharges for the historical model period by plotting the entire dataset. By default we have selected a 5 year period (2001-2005). The plot below shows the timeseries based on different GCM-RCM climate model combinations in separate panels. Please note that these climate models are not constrained by real-world observations, but are aiming to represent one possible realization of the climate in that period. Therefore, the daily timeseries are not representative for analyzing individual past weather events - in the plot below we see different discharge patterns for the different GCM-RCM combinations.

The different lines on each plot correspond to the model results for different catchment models, and are helpful in assessing the uncertainty caused by the different assumptions in the hydrological model.

```python
str_daily_timerange = f'{ds_day_sel.time.dt.year.values[0]}-{ds_day_sel.time.dt.year.values[-1]}'
str_daily_timerange
```

```myst-ansi
'1991-2005'
```

```python
# Create a figure
fig = make_subplots(
    rows=len(ds_day_sel.gcm_rcm),
    cols=1,
    shared_xaxes=True,
    y_title='River discharge [m3/s]',
    vertical_spacing=0.05,
    subplot_titles=ds_day_sel.gcm_rcm.values
)

colorlist = px.colors.cyclical.mrybm[::2]

for ii, catchmodel in enumerate(ds_day_sel.catchmodel.values):
    for mm, gcm_rcm in enumerate(ds_day_sel.gcm_rcm.values):
        fig.add_trace(go.Scatter(
            x=ds_day_sel.time, y=ds_day_sel.rdis.sel(gcm_rcm=gcm_rcm, catchmodel=catchmodel), 
            mode='lines', line={'color': colorlist[ii]}, name=f'Model {ii:02}', 
            legendgroup=f'Model {ii:02}', showlegend=(mm==0)
        ), row=mm+1, col=1)

fig.update_yaxes(range=[0, np.max(ds_day_sel.rdis.values)])

# Customize layout
fig.update_layout(
    height=900, width=1100, 
    title_text=f'<b>Daily timeseries of river discharges based on historical model period</b> (catchment ID {catch_id})',
    legend_title_text='Catchment model',
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir,f'{locname}_daily_timeseries_{str_daily_timerange}.png'))
```

![../../../../\_images/f2721db9cf740f9fa917e9d83512a2fc60327ef04aabd4ff0aade1c0668fd93f.svg](https://handbook.climaax.eu/_images/f2721db9cf740f9fa917e9d83512a2fc60327ef04aabd4ff0aade1c0668fd93f.svg)

Going forward, we will take the mean values across the `catchmodel` models in order to analyze a single timeseries per GCM-RCM combination. Below we plot the timeseries averaged over catchment models for all GCM-RCM combinations in one plot:

```python
ds_day_sel_catchmean = ds_day_sel.rdis.mean(dim='catchmodel')
```

```python
# Create a figure
fig = go.Figure()

for gcm_rcm in ds_day_sel.gcm_rcm.values:
    fig.add_trace(go.Scatter(x=ds_day_sel.time, y=ds_day_sel_catchmean.sel(gcm_rcm=gcm_rcm), mode='lines', name=gcm_rcm))

fig.update_yaxes(range=[0, np.max(ds_day_sel_catchmean.values)])

# Customize layout
fig.update_layout(
    height=500, width=1100, 
    title_text=(
        f'<b>Daily timeseries of river discharges based on historical model period</b> (catchment ID {catch_id})'
        '<br>for different GCM-RCM combinations and based on a mean of the catchment model emsemble'
    ),
    yaxis_title='River discharge [m3/s]',
    showlegend=True,
    legend_title_text='GCM-RCM combination',
    legend={'x': 0.7, 'y': 0.95},
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir, f'{locname}_daily_timeseries_{str_daily_timerange}_catchmodelmean.png'))
```

![../../../../\_images/db398095a82f54908c9e8edcf9fb2424fb62cc518aedcefa017b6477bd70e0d3.svg](https://handbook.climaax.eu/_images/db398095a82f54908c9e8edcf9fb2424fb62cc518aedcefa017b6477bd70e0d3.svg)

### Flow-duration curve

Daily discharge statistics are a useful metric for understanding how representative the model results are compared to the local observations. If we have access to measured daily discharge values, we can compare the exceedance curves of the daily discharges, also known as the flow-duration curve. We can compute the flow duration curve based on the modelled data below:

```python
ds_flow_curve = xr.DataArray(
    data=-np.sort(-ds_day_sel_catchmean.values, axis=1),
    dims=['gcm_rcm', 'exceedance'],
    coords={
        'gcm_rcm': ds_day_sel_catchmean.gcm_rcm.values,
        'exceedance': np.arange(1., len(ds_day_sel_catchmean.time)+1) / len(ds_day_sel_catchmean.time) * 100,
    }
)
```

The resulting flow-duration curve is plotted below. The plot is interactive and makes it possible to zoom in and inspect the data, as well as to (de)select GCM-RCM model combinations in the legend.

```python
# Create a figure
fig = go.Figure()

for gcm_rcm in ds_day_sel.gcm_rcm.values:
    fig.add_trace(go.Scatter(x=ds_flow_curve.exceedance, y=ds_flow_curve.sel(gcm_rcm=gcm_rcm), mode='lines', name=gcm_rcm))

fig.update_yaxes(range=[0, np.max(ds_flow_curve.values)])

# Customize layout
fig.update_layout(
    height=500, width=1100, 
    title_text=(
        f'<b>Flow-duration curve</b> (catchment ID {catch_id})<br>'
        f'based on modelled daily river discharges in the period {str_daily_timerange}'
    ),
    yaxis_title='River discharge [m3/s]',
    xaxis_title='Exceedance [%]',
    showlegend=True,
    legend_title_text='GCM-RCM combination',
    legend={'x': 0.7, 'y': 0.95},
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir,f'{locname}_flow-duration_curve_{str_daily_timerange}.png'))
```

![../../../../\_images/7211137f8a7d20e5174c3f569bb643926a6fc399891124a683c91819a435267b.svg](https://handbook.climaax.eu/_images/7211137f8a7d20e5174c3f569bb643926a6fc399891124a683c91819a435267b.svg)

For an accurate flow-duration curve, we need to consider a longer time period. As a minimum, we recommend 15 years of data (e.g. 1991-2005).

The flow-duration curve above can be compared to the curve derived from local river discharge observations in order to understand how well the model represents both the seasonal and extreme discharges. For this workflow, especially the representation of extreme (low probability events) discharges is important.

Consider the following questions:

-   Are the extremes of the same order of magnitude?
    
-   is the shape of the flow-duration curve based on model data similar to the observed data?
    

### Possibility to exclude certain GCM-RCM model combinations from the analysis

The statistics of some GCM-RCM combinations might be closer to the observed discharge statistics than others. Based on this, it can be useful exclude certain GCM-RCM combinations from the subsequent analysis, e.g. if the mode data showa statistical behavior that is very different from observations and from the other GCM-RCM combinations. This can be done by adding the name of the GCM-RCM combination to the list variable `exclude_gcm_rcm` below.

Tip

If you do not want to exclude any GCM-RCM combinations, please set the variable `exclude_gcm_rcm` to an empty list `[]`.

```python
print('Avalable GCM-RCM combinations:')
print('\n'.join(ds_day_sel.gcm_rcm.values))
```

```myst-ansi
Avalable GCM-RCM combinations:
ICHEC-EC-EARTH_CLMcom-CCLM4-8-17
ICHEC-EC-EARTH_KNMI-RACMO22E
MOHC-HadGEM2-ES_KNMI-RACMO22E
MOHC-HadGEM2-ES_SMHI-RCA4
MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009
MPI-M-MPI-ESM-LR_SMHI-RCA4
```

```python
exclude_gcm_rcm = [] # set to empty list [] if you do not want to exclude any model combinations
```

```python
if not exclude_gcm_rcm:
    print('No model combination is excluded.')
else:
    for ii, gcm_rcm in enumerate(exclude_gcm_rcm):
        if gcm_rcm in ds_day_sel.gcm_rcm.values:
            print(f'{gcm_rcm} will be excluded from further analysis.')
        else:
            print(f'Model combination {gcm_rcm} not found, please check correctness.')
```

```myst-ansi
No model combination is excluded.
```

## Analysing the seasonal variations of river discharges

We will check the seasonal variations in the modelled historical river discharges, and check how they differ between the different climate scenarios.

We start by selecting the data for the specific catchment from the dataset of monthly mean river discharges containing data for different time periods and climate scenarios. We will directly take a mean across catchment models to simplify the futher assessment.

```python
with dask.diagnostics.ProgressBar():
    ds_mon_sel = ds_mon.sel(id=catch_id).compute()

# Save data for selected catchment to disk for reuse in other steps of the workflow
ds_mon_sel.to_netcdf(os.path.join(data_folder, f'rdis_ymonmean_abs_E-HYPEcatch_allmodels_{catch_id}.nc'))

# Mean of all catchment models
ds_mon_sel = ds_mon_sel.mean(dim='catchmodel')
```

If any model names were specified in the variable `exclude_gcm_rcm` to be excluded, these will be filtered out below:

```python
exclude_list = []
if exclude_gcm_rcm:
    for gcm_rcm in exclude_gcm_rcm:
        exclude_list = exclude_list + [x for x in ds_mon_sel.gcm_rcm.values.tolist() if gcm_rcm in x]
    print(exclude_list)
```

```python
# Exclude selected GCM-RCM model combinations
ds_mon_sel = ds_mon_sel.drop_sel(gcm_rcm=exclude_list)
ds_mon_sel
```

```
<xarray.Dataset> Size: 5kB
Dimensions:        (gcm_rcm: 6, scenario: 3, time_period: 4, time: 12)
Coordinates:
  * gcm_rcm        (gcm_rcm) <U36 864B 'ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1' ...
    id             int32 4B 9601909
  * scenario       (scenario) <U10 120B 'historical' 'rcp45' 'rcp85'
  * time           (time) float64 96B 1.0 2.0 3.0 4.0 5.0 ... 9.0 10.0 11.0 12.0
  * time_period    (time_period) <U9 144B '1971-2000' ... '2071-2100'
Data variables:
    rdis_ymonmean  (scenario, time_period, gcm_rcm, time) float32 3kB 3.926 ....
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   gcm\_rcm: 6
    -   scenario: 3
    -   time\_period: 4
    -   time: 12
    
-   [x] Coordinates: (5)
    
    -   gcm\_rcm
        
        (gcm\_rcm)
        
        <U36
        
        'ICHEC-EC-EARTH\_CLMcom-CCLM4-8-1...
        
        [ ] [ ] 
        
        ```
        array(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'], dtype='<U36')
        ```
        
    -   id
        
        ()
        
        int32
        
        9601909
        
        [ ] [ ] 
        
        axis :
        
        X
        
        standard\_name :
        
        Catchment
        
        units :
        
        ```
        array(9601909, dtype=int32)
        ```
        
    -   scenario
        
        (scenario)
        
        <U10
        
        'historical' 'rcp45' 'rcp85'
        
        [ ] [ ] 
        
        ```
        array(['historical', 'rcp45', 'rcp85'], dtype='<U10')
        ```
        
    -   time
        
        (time)
        
        float64
        
        1.0 2.0 3.0 4.0 ... 10.0 11.0 12.0
        
        [ ] [ ] 
        
        axis :
        
        T
        
        standard\_name :
        
        time
        
        ```
        array([ 1.,  2.,  3.,  4.,  5.,  6.,  7.,  8.,  9., 10., 11., 12.])
        ```
        
    -   time\_period
        
        (time\_period)
        
        <U9
        
        '1971-2000' ... '2071-2100'
        
        [ ] [ ] 
        
        ```
        array(['1971-2000', '2011-2040', '2041-2070', '2071-2100'], dtype='<U9')
        ```
        
    
-   [x] Data variables: (1)
    
    -   rdis\_ymonmean
        
        (scenario, time\_period, gcm\_rcm, time)
        
        float32
        
        3.926 7.501 14.32 ... 5.667 5.911
        
        [ ] [ ] 
        
        ```
        array([[[[ 3.9257662,  7.5011735, 14.315993 , 17.48177  , 10.536178 ,
                   9.978382 ,  8.491263 ,  5.7848186,  8.12514  ,  6.5232134,
                   5.411544 ,  5.306032 ],
                 [ 3.6393666,  6.9128127, 12.044876 , 15.452399 ,  7.8917155,
                  10.0174465,  4.570147 ,  7.125847 ,  5.548667 ,  6.2755003,
                   4.7180057,  5.540329 ],
                 [ 5.848154 ,  5.938755 , 11.193403 , 23.671751 , 10.320903 ,
                   8.303504 ,  9.765918 ,  7.292159 ,  7.2656417,  8.395653 ,
                   7.141784 ,  6.655724 ],
                 [ 6.10562  ,  6.974173 , 13.972839 , 20.96774  ,  9.234225 ,
                   9.826506 , 11.523018 ,  6.3771024, 10.092302 ,  8.865119 ,
                   6.681382 ,  6.17046  ],
                 [ 4.472311 ,  5.76305  , 15.915413 , 21.625189 , 11.58112  ,
                   8.158356 ,  9.988293 ,  5.930833 ,  7.3513846,  8.36716  ,
                   7.47029  ,  5.3600664],
                 [ 4.2762175,  5.7334037, 14.869693 , 18.698812 , 13.920158 ,
                   9.212202 , 10.939361 ,  7.088963 ,  8.426007 , 13.632855 ,
                   8.58895  ,  5.4924965]],
        
                [[       nan,        nan,        nan,        nan,        nan,
        ...
                   9.486059 ,  6.411207 ]],
        
                [[ 8.428087 , 10.724075 , 15.037652 , 14.507841 ,  6.0656137,
                  11.393485 ,  6.217955 ,  4.8884974,  6.040259 ,  8.959602 ,
                   7.385949 ,  7.49788  ],
                 [ 8.484781 , 11.139174 , 12.19499  , 11.15896  ,  6.3781075,
                   7.556821 ,  7.2343216,  4.1061177,  4.8564024,  8.377833 ,
                   4.402921 ,  6.691914 ],
                 [10.150125 ,  8.460929 , 11.217888 , 12.815272 , 11.046839 ,
                   7.8088307,  6.051807 ,  6.9912367, 10.079041 ,  7.8351355,
                   9.31207  ,  9.617537 ],
                 [11.64478  , 10.983492 , 14.353344 , 11.019085 ,  8.178185 ,
                   3.804413 ,  5.4876156,  3.7215018,  4.741449 ,  6.394062 ,
                   4.7572985,  8.99523  ],
                 [ 7.8430147,  9.43667  , 10.697966 , 10.480549 ,  6.7152715,
                   6.1028533, 11.775771 ,  6.071124 ,  5.064118 ,  7.7540045,
                   7.817827 ,  6.4322457],
                 [ 6.475651 ,  7.221843 ,  8.103971 ,  8.025637 ,  3.909173 ,
                   4.1819263,  6.6029134,  5.3959174,  4.576247 ,  6.631329 ,
                   5.6674714,  5.9109793]]]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (4)
    
    -   gcm\_rcm
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'],
              dtype='object', name='gcm_rcm'))
        ```
        
    -   scenario
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['historical', 'rcp45', 'rcp85'], dtype='object', name='scenario'))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0], dtype='float64', name='time'))
        ```
        
    -   time\_period
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['1971-2000', '2011-2040', '2041-2070', '2071-2100'], dtype='object', name='time_period'))
        ```
        
    
-   [ ] Attributes: (0)
    

```python
# Create a figure
fig = make_subplots(
    rows=4,
    cols=1,
    shared_xaxes=True,
    y_title='Monthly mean discharge [m3/s]',
    vertical_spacing=0.07,
    subplot_titles=[
        'Historical period (1971-2000)', 
        'Near-term (2011-2040)', 
        'Mid-term (2041-2070)',
        'Long-term (2071-2100)'
    ]
)

dashlist = ['dot', 'dash']

for ii, gcm_rcm in enumerate(ds_mon_sel.gcm_rcm.values):
    fig.add_trace(go.Scatter(
        x=ds_mon_sel.time, y=ds_mon_sel.rdis_ymonmean.sel(gcm_rcm=gcm_rcm, time_period='1971-2000', scenario='historical'), 
        mode='lines+markers', line={'color': colorlist[ii]}, opacity=0.5, 
        name='Historical, single GCM-RCM<br>(coloured lines)', 
        legendgroup='Historical, single GCM-RCM', text=f'{gcm_rcm}', showlegend=(ii==0)
    ), row=1, col=1)
    
fig.add_trace(go.Scatter(
    x=ds_mon_sel.time, y=ds_mon_sel.rdis_ymonmean.sel(time_period='1971-2000', scenario='historical').median(dim='gcm_rcm'), 
    mode='lines+markers', line={'color': 'darkslategray', 'width': 3}, name='Historical, median of GCM-RCMs', 
    text='Historical (1971-2000), GCM-RCM median'
), row=1, col=1)

for tt, time_period in enumerate(ds_mon_sel.time_period.values[1:]):

    fig.add_trace(go.Scatter(
        x=ds_mon_sel.time, y=ds_mon_sel.rdis_ymonmean.sel(time_period='1971-2000', scenario='historical').median(dim='gcm_rcm'), 
        mode='lines+markers', line={'color': 'lightgrey'}, name='Historical, median of GCM-RCMs<br>(for comparison)',
        legendgroup='Historical, median of GCM-RCM combinations', text='Historical (1971-2000), median of GCM-RCMs',
        showlegend=(tt==0)
    ), row=tt+2, col=1)   
    
    for ss, scen in enumerate(ds_mon_sel.scenario.values[1:]):
        for ii, gcm_rcm in enumerate(ds_mon_sel.gcm_rcm.values):
            fig.add_trace(go.Scatter(
                x=ds_mon_sel.time, y=ds_mon_sel.rdis_ymonmean.sel(gcm_rcm=gcm_rcm, scenario=scen, time_period=time_period), 
                mode='lines+markers', line={'color': colorlist[ii], 'dash': dashlist[ss]}, opacity=0.5, 
                name=f'{scen}, single GCM-RCM<br>(coloured lines)', legendgroup=f'{scen}, single GCM-RCM', 
                text=f'{gcm_rcm}', showlegend=(ii==0 and tt==0)
            ), row=tt+2, col=1)
        
        fig.add_trace(go.Scatter(
            x=ds_mon_sel.time, y=ds_mon_sel.rdis_ymonmean.sel(scenario=scen, time_period=time_period).median(dim='gcm_rcm'), 
            mode='lines+markers', line={'color': 'darkslategray', 'width': 3, 'dash': dashlist[ss]}, name=f'{scen}, median of GCM-RCMs', 
            text=f'{scen} ({time_period}), median of GCM-RCMs', showlegend=(tt==0)
        ), row=tt+2, col=1)

fig.update_yaxes(range=[0, np.nanmax(ds_mon_sel.rdis_ymonmean.values)*1.05])

# Customize layout
fig.update_layout(
    height=800, width=1100, 
    title_text=(
        f'<b>Monthly mean river discharges for the selected catchment</b> (ID {catch_id})<br>'
        'for different GCM-RCM combinations and averaged across the hydrological multi-model ensemble'
    ),
    showlegend=True,
    template='plotly_white',
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir, f'{locname}_monthly_means.png'))
```

![../../../../\_images/c57a40ca02d08c29db4ab8e1bd4128034170ef5c0f208bfa9c622d438c25240c.svg](https://handbook.climaax.eu/_images/c57a40ca02d08c29db4ab8e1bd4128034170ef5c0f208bfa9c622d438c25240c.svg)

By exploring the plot above, we can learn more about the projected shifts in river discharge seasonality.

It is recommended to compare the plot above (the upper panel for the historical period) to a similar plot based on local river discharge observations. This can provide more insight into the similarities and differences between modelled and observed discharges.

Regarding the change in monthly river discharges for different climate scenarios and timeframes, consider the following questions:

-   Is there a general trend towards “wetter” or “drier” climate?
    
-   In which parts of the year do you see a significant change in river discharges?
    
-   How do the peak monthly discharges shift in time? A shift in the seasonal profile can be caused by e.g. the changing timing and volume of snowmelt.
    

## Flood occurence in historical and future climates

The dataset also contains estimated extreme river discharges for different scenarios that can be used to make the first assessment of the change in extremes due to climate change. This can serve as an indication of the change in flood hazard.

We will consider both absolute and **relative** change in river discharges, where the latter is especially informative because the absolute values of extremes may not be entirely accurate in the model dataset. We will focus on the extreme river discharges with 10-year and 50-year return periods.

### Absolute values of extreme river discharges in the current and future climate

First we need to subset the dataset of extreme river discharges to the catchment of interest:

```python
# Subset to catchment of interest
ds_flood_sel = ds_flood.sel(id=catch_id).compute()
ds_flood_sel
```

```
<xarray.Dataset> Size: 2kB
Dimensions:                (gcm_rcm: 6, scenario: 3, time: 4)
Coordinates:
  * gcm_rcm                (gcm_rcm) <U36 864B 'ICHEC-EC-EARTH_CLMcom-CCLM4-8...
    id                     int32 4B 9601909
  * scenario               (scenario) <U10 120B 'historical' 'rcp45' 'rcp85'
  * time                   (time) datetime64[ns] 32B 1971-01-01 ... 2071-01-01
    time_period            (time) <U9 144B '1971-2000' ... '2071-2100'
Data variables:
    rdisreturnmax10_tmean  (scenario, gcm_rcm, time) float32 288B 193.6 ... 2...
    rdisreturnmax50_tmean  (scenario, gcm_rcm, time) float32 288B 262.1 ... 3...
Attributes: (12/29)
    CDI:                      Climate Data Interface version 1.8.2 (http://mp...
    CDO:                      Climate Data Operators version 1.8.2 (http://mp...
    Conventions:              CF-1.6
    NCO:                      netCDF Operators version 4.7.7 (Homepage = http...
    Project:                  C3S_424_SMHI
    acknowledgements:         This work was performed within Copernicus Clima...
    ...                       ...
    source:                   A set of EURO-CORDEX EUR-11 RCM was bias adjust...
    summary:                  Calculated as the  2,5,10, and 50 year return p...
    time_coverage_end:        20001231
    time_coverage_start:      19710101
    title:                    10 year  flood recurence  
    variable_name:            rdisreturnmax10_tmean
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   gcm\_rcm: 6
    -   scenario: 3
    -   time: 4
    
-   [x] Coordinates: (5)
    
    -   gcm\_rcm
        
        (gcm\_rcm)
        
        <U36
        
        'ICHEC-EC-EARTH\_CLMcom-CCLM4-8-1...
        
        [ ] [ ] 
        
        ```
        array(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'], dtype='<U36')
        ```
        
    -   id
        
        ()
        
        int32
        
        9601909
        
        [ ] [ ] 
        
        axis :
        
        X
        
        standard\_name :
        
        Catchment
        
        units :
        
        ```
        array(9601909, dtype=int32)
        ```
        
    -   scenario
        
        (scenario)
        
        <U10
        
        'historical' 'rcp45' 'rcp85'
        
        [ ] [ ] 
        
        ```
        array(['historical', 'rcp45', 'rcp85'], dtype='<U10')
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        1971-01-01 ... 2071-01-01
        
        [ ] [ ] 
        
        axis :
        
        T
        
        standard\_name :
        
        time
        
        ```
        array(['1971-01-01T00:00:00.000000000', '2011-01-01T00:00:00.000000000',
               '2041-01-01T00:00:00.000000000', '2071-01-01T00:00:00.000000000'],
              dtype='datetime64[ns]')
        ```
        
    -   time\_period
        
        (time)
        
        <U9
        
        '1971-2000' ... '2071-2100'
        
        [ ] [ ] 
        
        ```
        array(['1971-2000', '2011-2040', '2041-2070', '2071-2100'], dtype='<U9')
        ```
        
    
-   [x] Data variables: (2)
    
    -   rdisreturnmax10\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        193.6 nan nan ... 239.4 232.0 219.3
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        10 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max10year\_index\_per\_time\_period
        
        units :
        
        m3/s
        
        variable :
        
        rdisreturnmax10\_tmean
        
        ```
        array([[[193.62537,       nan,       nan,       nan],
                [251.86063,       nan,       nan,       nan],
                [176.27524,       nan,       nan,       nan],
                [209.81644,       nan,       nan,       nan],
                [291.26233,       nan,       nan,       nan],
                [378.44202,       nan,       nan,       nan]],
        
               [[      nan, 241.45001, 253.89917, 282.21118],
                [      nan, 188.36703, 227.29196, 228.186  ],
                [      nan, 217.98792, 309.28198, 329.49756],
                [      nan, 302.0292 , 345.50354, 334.0446 ],
                [      nan, 381.6201 , 267.00256, 232.48154],
                [      nan, 297.88226, 193.85883, 243.33653]],
        
               [[      nan, 255.01443, 202.38618, 243.46265],
                [      nan, 301.57654, 300.45618, 267.08636],
                [      nan, 221.46967, 246.9874 , 393.19507],
                [      nan, 276.08203, 246.09663, 230.80856],
                [      nan, 261.4241 , 262.8922 , 475.85208],
                [      nan, 239.41028, 232.04034, 219.29782]]], dtype=float32)
        ```
        
    -   rdisreturnmax50\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        262.1 nan nan ... 345.0 323.9 314.5
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        50 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max50year\_index\_per\_time\_period
        
        units :
        
        m3/s
        
        variable :
        
        rdisreturnmax50\_tmean
        
        ```
        array([[[262.08914,       nan,       nan,       nan],
                [377.12387,       nan,       nan,       nan],
                [235.59807,       nan,       nan,       nan],
                [297.97293,       nan,       nan,       nan],
                [434.71652,       nan,       nan,       nan],
                [570.0377 ,       nan,       nan,       nan]],
        
               [[      nan, 346.05475, 367.22418, 410.36664],
                [      nan, 262.4781 , 324.60114, 333.48785],
                [      nan, 310.24823, 452.5329 , 470.71884],
                [      nan, 426.88812, 523.35046, 494.1238 ],
                [      nan, 597.43243, 391.2079 , 324.22632],
                [      nan, 430.977  , 262.50436, 356.12158]],
        
               [[      nan, 369.16446, 281.23712, 341.93756],
                [      nan, 450.1648 , 446.85663, 389.98535],
                [      nan, 310.84216, 339.32275, 594.7954 ],
                [      nan, 406.0219 , 365.1188 , 328.19565],
                [      nan, 376.65668, 382.65445, 749.4688 ],
                [      nan, 344.96277, 323.901  , 314.49835]]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (3)
    
    -   gcm\_rcm
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'],
              dtype='object', name='gcm_rcm'))
        ```
        
    -   scenario
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['historical', 'rcp45', 'rcp85'], dtype='object', name='scenario'))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['1971-01-01', '2011-01-01', '2041-01-01', '2071-01-01'], dtype='datetime64[ns]', name='time', freq=None))
        ```
        
    
-   [ ] Attributes: (29)
    
    CDI :
    
    Climate Data Interface version 1.8.2 (http://mpimet.mpg.de/cdi)
    
    CDO :
    
    Climate Data Operators version 1.8.2 (http://mpimet.mpg.de/cdo)
    
    Conventions :
    
    CF-1.6
    
    NCO :
    
    netCDF Operators version 4.7.7 (Homepage = http://nco.sf.net, Code = http://github.com/nco/nco)
    
    Project :
    
    C3S\_424\_SMHI
    
    acknowledgements :
    
    This work was performed within Copernicus Climate Change Service - C3S\_424\_SMHI, https://climate.copernicus.eu/operational-service-water-sector, on behalf of ECMWF and EU.
    
    comment :
    
    \-
    
    contact :
    
    copernicus-support@ecmwf.int
    
    creation\_date :
    
    2020-02-12T16:32:12ZCET+0100
    
    data\_quality :
    
    C3S\_424\_SMHI uses state of the art, quality controlled data to produce this indicator, but the user should note that underlying hydrological model performance can vary substantially by location and indicator and not all indicators can be evaluated at a european scale. Note, that ungauged basins are not calibrated on observed data, hence they represent model assumptions of flow behaviour.
    
    frequency :
    
    year
    
    history :
    
    CDO commands (last cdo command first and separated with ;): tmean; yearmax
    
    institution :
    
    SMHI, www.smhi.se
    
    invar\_bc\_method\_id :
    
    TimescaleBC v1.02
    
    invar\_bc\_observation\_id :
    
    EFAS-Meteo
    
    invar\_bc\_period :
    
    1990-2018
    
    invar\_experiment\_name :
    
    rcp45
    
    invar\_gcm\_model\_id :
    
    ICHEC-EC-EARTH
    
    invar\_hm\_model\_id :
    
    Hydrological models in the order of the variables are: E-HYPEcatch07v3.1.6
    
    invar\_rcm\_model\_id :
    
    keywords :
    
    river flow, flux, return period, annual maxima
    
    license :
    
    Copernicus License V1.2
    
    references :
    
    Hundecha et al., 2016 (doi.org/10.1016/j.ejrh.2016.04.002); Ntegeka et al., 2013 (http://dx.doi.org/10.2788/51262)
    
    source :
    
    A set of EURO-CORDEX EUR-11 RCM was bias adjusted using as reference dataset the EFAS-Meteo and was used as forcing data for hydrological impact modeling using E-HYPE.
    
    summary :
    
    Calculated as the 2,5,10, and 50 year return period of annual daily maximum river discharge.
    
    time\_coverage\_end :
    
    20001231
    
    time\_coverage\_start :
    
    19710101
    
    title :
    
    10 year flood recurence
    
    variable\_name :
    
    rdisreturnmax10\_tmean
    

```python
# Exclude selected GCM-RCM model combinations
ds_flood_sel = ds_flood_sel.drop_sel(gcm_rcm=exclude_list)
ds_flood_sel
```

```
<xarray.Dataset> Size: 2kB
Dimensions:                (gcm_rcm: 6, scenario: 3, time: 4)
Coordinates:
  * gcm_rcm                (gcm_rcm) <U36 864B 'ICHEC-EC-EARTH_CLMcom-CCLM4-8...
    id                     int32 4B 9601909
  * scenario               (scenario) <U10 120B 'historical' 'rcp45' 'rcp85'
  * time                   (time) datetime64[ns] 32B 1971-01-01 ... 2071-01-01
    time_period            (time) <U9 144B '1971-2000' ... '2071-2100'
Data variables:
    rdisreturnmax10_tmean  (scenario, gcm_rcm, time) float32 288B 193.6 ... 2...
    rdisreturnmax50_tmean  (scenario, gcm_rcm, time) float32 288B 262.1 ... 3...
Attributes: (12/29)
    CDI:                      Climate Data Interface version 1.8.2 (http://mp...
    CDO:                      Climate Data Operators version 1.8.2 (http://mp...
    Conventions:              CF-1.6
    NCO:                      netCDF Operators version 4.7.7 (Homepage = http...
    Project:                  C3S_424_SMHI
    acknowledgements:         This work was performed within Copernicus Clima...
    ...                       ...
    source:                   A set of EURO-CORDEX EUR-11 RCM was bias adjust...
    summary:                  Calculated as the  2,5,10, and 50 year return p...
    time_coverage_end:        20001231
    time_coverage_start:      19710101
    title:                    10 year  flood recurence  
    variable_name:            rdisreturnmax10_tmean
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   gcm\_rcm: 6
    -   scenario: 3
    -   time: 4
    
-   [x] Coordinates: (5)
    
    -   gcm\_rcm
        
        (gcm\_rcm)
        
        <U36
        
        'ICHEC-EC-EARTH\_CLMcom-CCLM4-8-1...
        
        [ ] [ ] 
        
        ```
        array(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'], dtype='<U36')
        ```
        
    -   id
        
        ()
        
        int32
        
        9601909
        
        [ ] [ ] 
        
        axis :
        
        X
        
        standard\_name :
        
        Catchment
        
        units :
        
        ```
        array(9601909, dtype=int32)
        ```
        
    -   scenario
        
        (scenario)
        
        <U10
        
        'historical' 'rcp45' 'rcp85'
        
        [ ] [ ] 
        
        ```
        array(['historical', 'rcp45', 'rcp85'], dtype='<U10')
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        1971-01-01 ... 2071-01-01
        
        [ ] [ ] 
        
        axis :
        
        T
        
        standard\_name :
        
        time
        
        ```
        array(['1971-01-01T00:00:00.000000000', '2011-01-01T00:00:00.000000000',
               '2041-01-01T00:00:00.000000000', '2071-01-01T00:00:00.000000000'],
              dtype='datetime64[ns]')
        ```
        
    -   time\_period
        
        (time)
        
        <U9
        
        '1971-2000' ... '2071-2100'
        
        [ ] [ ] 
        
        ```
        array(['1971-2000', '2011-2040', '2041-2070', '2071-2100'], dtype='<U9')
        ```
        
    
-   [x] Data variables: (2)
    
    -   rdisreturnmax10\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        193.6 nan nan ... 239.4 232.0 219.3
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        10 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max10year\_index\_per\_time\_period
        
        units :
        
        m3/s
        
        variable :
        
        rdisreturnmax10\_tmean
        
        ```
        array([[[193.62537,       nan,       nan,       nan],
                [251.86063,       nan,       nan,       nan],
                [176.27524,       nan,       nan,       nan],
                [209.81644,       nan,       nan,       nan],
                [291.26233,       nan,       nan,       nan],
                [378.44202,       nan,       nan,       nan]],
        
               [[      nan, 241.45001, 253.89917, 282.21118],
                [      nan, 188.36703, 227.29196, 228.186  ],
                [      nan, 217.98792, 309.28198, 329.49756],
                [      nan, 302.0292 , 345.50354, 334.0446 ],
                [      nan, 381.6201 , 267.00256, 232.48154],
                [      nan, 297.88226, 193.85883, 243.33653]],
        
               [[      nan, 255.01443, 202.38618, 243.46265],
                [      nan, 301.57654, 300.45618, 267.08636],
                [      nan, 221.46967, 246.9874 , 393.19507],
                [      nan, 276.08203, 246.09663, 230.80856],
                [      nan, 261.4241 , 262.8922 , 475.85208],
                [      nan, 239.41028, 232.04034, 219.29782]]], dtype=float32)
        ```
        
    -   rdisreturnmax50\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        262.1 nan nan ... 345.0 323.9 314.5
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        50 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max50year\_index\_per\_time\_period
        
        units :
        
        m3/s
        
        variable :
        
        rdisreturnmax50\_tmean
        
        ```
        array([[[262.08914,       nan,       nan,       nan],
                [377.12387,       nan,       nan,       nan],
                [235.59807,       nan,       nan,       nan],
                [297.97293,       nan,       nan,       nan],
                [434.71652,       nan,       nan,       nan],
                [570.0377 ,       nan,       nan,       nan]],
        
               [[      nan, 346.05475, 367.22418, 410.36664],
                [      nan, 262.4781 , 324.60114, 333.48785],
                [      nan, 310.24823, 452.5329 , 470.71884],
                [      nan, 426.88812, 523.35046, 494.1238 ],
                [      nan, 597.43243, 391.2079 , 324.22632],
                [      nan, 430.977  , 262.50436, 356.12158]],
        
               [[      nan, 369.16446, 281.23712, 341.93756],
                [      nan, 450.1648 , 446.85663, 389.98535],
                [      nan, 310.84216, 339.32275, 594.7954 ],
                [      nan, 406.0219 , 365.1188 , 328.19565],
                [      nan, 376.65668, 382.65445, 749.4688 ],
                [      nan, 344.96277, 323.901  , 314.49835]]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (3)
    
    -   gcm\_rcm
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'],
              dtype='object', name='gcm_rcm'))
        ```
        
    -   scenario
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['historical', 'rcp45', 'rcp85'], dtype='object', name='scenario'))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['1971-01-01', '2011-01-01', '2041-01-01', '2071-01-01'], dtype='datetime64[ns]', name='time', freq=None))
        ```
        
    
-   [ ] Attributes: (29)
    
    CDI :
    
    Climate Data Interface version 1.8.2 (http://mpimet.mpg.de/cdi)
    
    CDO :
    
    Climate Data Operators version 1.8.2 (http://mpimet.mpg.de/cdo)
    
    Conventions :
    
    CF-1.6
    
    NCO :
    
    netCDF Operators version 4.7.7 (Homepage = http://nco.sf.net, Code = http://github.com/nco/nco)
    
    Project :
    
    C3S\_424\_SMHI
    
    acknowledgements :
    
    This work was performed within Copernicus Climate Change Service - C3S\_424\_SMHI, https://climate.copernicus.eu/operational-service-water-sector, on behalf of ECMWF and EU.
    
    comment :
    
    \-
    
    contact :
    
    copernicus-support@ecmwf.int
    
    creation\_date :
    
    2020-02-12T16:32:12ZCET+0100
    
    data\_quality :
    
    C3S\_424\_SMHI uses state of the art, quality controlled data to produce this indicator, but the user should note that underlying hydrological model performance can vary substantially by location and indicator and not all indicators can be evaluated at a european scale. Note, that ungauged basins are not calibrated on observed data, hence they represent model assumptions of flow behaviour.
    
    frequency :
    
    year
    
    history :
    
    CDO commands (last cdo command first and separated with ;): tmean; yearmax
    
    institution :
    
    SMHI, www.smhi.se
    
    invar\_bc\_method\_id :
    
    TimescaleBC v1.02
    
    invar\_bc\_observation\_id :
    
    EFAS-Meteo
    
    invar\_bc\_period :
    
    1990-2018
    
    invar\_experiment\_name :
    
    rcp45
    
    invar\_gcm\_model\_id :
    
    ICHEC-EC-EARTH
    
    invar\_hm\_model\_id :
    
    Hydrological models in the order of the variables are: E-HYPEcatch07v3.1.6
    
    invar\_rcm\_model\_id :
    
    keywords :
    
    river flow, flux, return period, annual maxima
    
    license :
    
    Copernicus License V1.2
    
    references :
    
    Hundecha et al., 2016 (doi.org/10.1016/j.ejrh.2016.04.002); Ntegeka et al., 2013 (http://dx.doi.org/10.2788/51262)
    
    source :
    
    A set of EURO-CORDEX EUR-11 RCM was bias adjusted using as reference dataset the EFAS-Meteo and was used as forcing data for hydrological impact modeling using E-HYPE.
    
    summary :
    
    Calculated as the 2,5,10, and 50 year return period of annual daily maximum river discharge.
    
    time\_coverage\_end :
    
    20001231
    
    time\_coverage\_start :
    
    19710101
    
    title :
    
    10 year flood recurence
    
    variable\_name :
    
    rdisreturnmax10\_tmean
    

```python
# Create a figure
fig = make_subplots(
    rows=1,
    cols=2,
    shared_xaxes=True,
    y_title='River discharge [m3/s]',
    vertical_spacing=0.07,
    subplot_titles=[
        'Extreme river discharge with 10-year return period', 
        'Extreme river discharge with 50-year return period'
    ]
)

# dashlist = ['dot', 'dash']
colors = ['grey', 'mediumslateblue', 'coral']
x_values = ds_flood_sel.time_period.values

for vnum,varname in enumerate(['rdisreturnmax10_tmean', 'rdisreturnmax50_tmean']):

    for ss,scen in enumerate(['historical', 'rcp45', 'rcp85']):
        for mm, gcm_rcm in enumerate(ds_flood_sel.gcm_rcm.values):
            fig.add_trace(go.Scatter(
                x=x_values, y=ds_flood_sel.sel(scenario=scen, gcm_rcm=gcm_rcm)[varname], 
                mode='markers', marker={'color':colors[ss]}, name=f'{scen}, single GCM-RCM', 
                text = f'{scen}<br>{gcm_rcm}', showlegend=(mm==0 and vnum==0), opacity=0.7,
                legendgroup=f'{scen}'
            ), row=1, col=vnum+1)
            
    for ss,scen in enumerate(['historical', 'rcp45', 'rcp85']):         
        fig.add_trace(go.Scatter(
            x=x_values, y=ds_flood_sel.sel(scenario=scen)[varname].median(dim='gcm_rcm'), 
            mode='markers', marker={'color': colors[ss], 'size': 12, 'line':{'color': 'darkslategrey', 'width': 1}}, 
            name=f'{scen}, median of GCM-RCMs', text = f'{scen}<br>GCM-RCM median',
            legendgroup=f'{scen}, single GCM-RCM', showlegend=(vnum==0)
        ), row=1, col=vnum+1)

fig.update_yaxes(range=[0, np.nanmax(ds_flood_sel[varname])*1.02])

# Customize layout
fig.update_layout(
    height=800,
    width=1100, 
    title_text=(
        f'<b>Extreme river discharges the selected catchment</b> (ID {catch_id})<br>'
        'for different GCM-RCM combinations and averaged across the hydrological multi-model ensemble'
    ),
    showlegend=True,
    #template='plotly_white',
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir, f'{locname}_extremes_absolute_values.png'))
```

![../../../../\_images/965938187933571c0ef3a5ac483e4a4cb46751fa96bbea23a2597c63737db90f.svg](https://handbook.climaax.eu/_images/965938187933571c0ef3a5ac483e4a4cb46751fa96bbea23a2597c63737db90f.svg)

The plot above provides the first indication in the change in extreme river discharges across scenarios. By hovering above the individual data points, one can check which climate model combination they correspond to.

The river discharge extremes can be affected by large-scale changes in raifall patterns, snowfall and snowmelt patterns, as well as evaporation changes due to changing temperatures. The increase in expected extreme river discharges can be non-linear: it can for example increase on short-term and decrease again later in the century.

Consider the following questions:

-   is there a continuous (increasing or decreasing) trend in median extreme discharges?
    
-   is there a large uncertainty across climate models in the medium and long term?
    
-   Is the uncertainty across models larger for RCP8.5 or is it similar in both climate scenarios?
    
-   Is there a meaningful difference between the extremes projected for RCP4.5 and RCP8.5?
    

### Relative change in extreme river discharges in the future climate

As a last step, we will visualize the relative change in projected extreme river discharges, which is a better indicator for the flood hazard change than the absolute values above (given possible model biases).

```python
# Subset to catchment of interest
ds_flood_rel_sel = ds_flood_rel.sel(id=catch_id).compute()
ds_flood_rel_sel
```

```
<xarray.Dataset> Size: 1kB
Dimensions:                (gcm_rcm: 6, scenario: 2, time: 3)
Coordinates:
  * gcm_rcm                (gcm_rcm) <U36 864B 'ICHEC-EC-EARTH_CLMcom-CCLM4-8...
    id                     int32 4B 9601909
  * scenario               (scenario) <U5 40B 'rcp45' 'rcp85'
  * time                   (time) datetime64[ns] 24B 2011-01-01 ... 2071-01-01
    time_period            (time) <U9 108B '1971-2000' '1971-2000' '1971-2000'
Data variables:
    rdisreturnmax10_tmean  (scenario, gcm_rcm, time) float32 144B 24.7 ... -3...
    rdisreturnmax50_tmean  (scenario, gcm_rcm, time) float32 144B 32.04 ... -...
Attributes: (12/30)
    CDI:                      Climate Data Interface version 1.8.2 (http://mp...
    CDO:                      Climate Data Operators version 1.8.2 (http://mp...
    Conventions:              CF-1.6
    NCO:                      netCDF Operators version 4.7.7 (Homepage = http...
    Project:                  C3S_424_SMHI
    acknowledgements:         This work was performed within Copernicus Clima...
    ...                       ...
    source:                   A set of EURO-CORDEX EUR-11 RCM was bias adjust...
    summary:                  Calculated as the  2,5,10, and 50 year return p...
    time_coverage_end:        20401231
    time_coverage_start:      20110101
    title:                    10 year  flood recurence  
    variable_name:            rdisreturnmax10_tmean
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   gcm\_rcm: 6
    -   scenario: 2
    -   time: 3
    
-   [x] Coordinates: (5)
    
    -   gcm\_rcm
        
        (gcm\_rcm)
        
        <U36
        
        'ICHEC-EC-EARTH\_CLMcom-CCLM4-8-1...
        
        [ ] [ ] 
        
        ```
        array(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'], dtype='<U36')
        ```
        
    -   id
        
        ()
        
        int32
        
        9601909
        
        [ ] [ ] 
        
        axis :
        
        X
        
        standard\_name :
        
        Catchment
        
        units :
        
        ```
        array(9601909, dtype=int32)
        ```
        
    -   scenario
        
        (scenario)
        
        <U5
        
        'rcp45' 'rcp85'
        
        [ ] [ ] 
        
        ```
        array(['rcp45', 'rcp85'], dtype='<U5')
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        2011-01-01 2041-01-01 2071-01-01
        
        [ ] [ ] 
        
        axis :
        
        T
        
        standard\_name :
        
        time
        
        ```
        array(['2011-01-01T00:00:00.000000000', '2041-01-01T00:00:00.000000000',
               '2071-01-01T00:00:00.000000000'], dtype='datetime64[ns]')
        ```
        
    -   time\_period
        
        (time)
        
        <U9
        
        '1971-2000' '1971-2000' '1971-2000'
        
        [ ] [ ] 
        
        ```
        array(['1971-2000', '1971-2000', '1971-2000'], dtype='<U9')
        ```
        
    
-   [x] Data variables: (2)
    
    -   rdisreturnmax10\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        24.7 31.13 45.75 ... -27.56 -31.54
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        10 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max10year\_index\_per\_time\_period
        
        units :
        
        %
        
        variable :
        
        rdisreturnmax10\_tmean
        
        ```
        array([[[ 24.699575 ,  31.129084 ,  45.751144 ],
                [-25.209812 ,  -9.754865 ,  -9.39989  ],
                [ 23.66338  ,  75.45402  ,  86.9222   ],
                [ 43.949257 ,  64.66943  ,  59.20802  ],
                [ 31.022812 ,  -8.329181 , -20.181393 ],
                [-21.287212 , -48.774498 , -35.700447 ]],
        
               [[ 36.30499  ,   8.175237 ,  30.130568 ],
                [  3.4426558,   3.0583649,  -8.3876915],
                [ 16.250301 ,  29.644659 , 106.38964  ],
                [ 28.590801 ,  14.624495 ,   7.503765 ],
                [-14.2571   , -13.775584 ,  56.071823 ],
                [-25.256964 , -27.557833 , -31.536003 ]]], dtype=float32)
        ```
        
    -   rdisreturnmax50\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        32.04 40.11 56.58 ... -32.03 -34.0
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        50 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max50year\_index\_per\_time\_period
        
        units :
        
        %
        
        variable :
        
        rdisreturnmax50\_tmean
        
        ```
        array([[[ 32.03704  ,  40.11423  ,  56.575214 ],
                [-30.400034 , -13.927184 , -11.570738 ],
                [ 31.685389 ,  92.07836  ,  99.79741  ],
                [ 43.26406  ,  75.63692  ,  65.82842  ],
                [ 37.430347 , -10.008508 , -25.416609 ],
                [-24.395006 , -53.94965  , -37.526665 ]],
        
               [[ 47.662556 ,  12.492391 ,  36.772038 ],
                [  1.9314598,   1.1823869, -11.695058 ],
                [ 22.370762 ,  33.58286  , 134.15604  ],
                [ 32.423283 ,  19.08281  ,   7.040392 ],
                [-16.94637  , -15.623848 ,  65.25953  ],
                [-27.611181 , -32.03089  , -34.003998 ]]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (3)
    
    -   gcm\_rcm
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'],
              dtype='object', name='gcm_rcm'))
        ```
        
    -   scenario
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['rcp45', 'rcp85'], dtype='object', name='scenario'))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['2011-01-01', '2041-01-01', '2071-01-01'], dtype='datetime64[ns]', name='time', freq=None))
        ```
        
    
-   [ ] Attributes: (30)
    
    CDI :
    
    Climate Data Interface version 1.8.2 (http://mpimet.mpg.de/cdi)
    
    CDO :
    
    Climate Data Operators version 1.8.2 (http://mpimet.mpg.de/cdo)
    
    Conventions :
    
    CF-1.6
    
    NCO :
    
    netCDF Operators version 4.7.7 (Homepage = http://nco.sf.net, Code = http://github.com/nco/nco)
    
    Project :
    
    C3S\_424\_SMHI
    
    acknowledgements :
    
    This work was performed within Copernicus Climate Change Service - C3S\_424\_SMHI, https://climate.copernicus.eu/operational-service-water-sector, on behalf of ECMWF and EU.
    
    comment :
    
    \-
    
    contact :
    
    copernicus-support@ecmwf.int
    
    creation\_date :
    
    2020-02-12T16:32:59ZCET+0100
    
    data\_quality :
    
    C3S\_424\_SMHI uses state of the art, quality controlled data to produce this indicator, but the user should note that underlying hydrological model performance can vary substantially by location and indicator and not all indicators can be evaluated at a european scale. Note, that ungauged basins are not calibrated on observed data, hence they represent model assumptions of flow behaviour.
    
    frequency :
    
    year
    
    history :
    
    CDO commands (last cdo command first and separated with ;): tmean; yearmax
    
    institution :
    
    SMHI, www.smhi.se
    
    invar\_bc\_method\_id :
    
    TimescaleBC v1.02
    
    invar\_bc\_observation\_id :
    
    EFAS-Meteo
    
    invar\_bc\_period :
    
    1990-2018
    
    invar\_experiment\_name :
    
    rcp45
    
    invar\_gcm\_model\_id :
    
    ICHEC-EC-EARTH
    
    invar\_hm\_model\_id :
    
    Hydrological models in the order of the variables are: E-HYPEcatch07v3.1.6
    
    invar\_rcm\_model\_id :
    
    keywords :
    
    river flow, flux, return period, annual maxima
    
    license :
    
    Copernicus License V1.2
    
    reference\_period :
    
    1971-2000
    
    references :
    
    Hundecha et al., 2016 (doi.org/10.1016/j.ejrh.2016.04.002); Ntegeka et al., 2013 (http://dx.doi.org/10.2788/51262)
    
    source :
    
    A set of EURO-CORDEX EUR-11 RCM was bias adjusted using as reference dataset the EFAS-Meteo and was used as forcing data for hydrological impact modeling using E-HYPE.
    
    summary :
    
    Calculated as the 2,5,10, and 50 year return period of annual daily maximum river discharge. This index is given as a relative change (100\*(future period - reference period)/ reference period).
    
    time\_coverage\_end :
    
    20401231
    
    time\_coverage\_start :
    
    20110101
    
    title :
    
    10 year flood recurence
    
    variable\_name :
    
    rdisreturnmax10\_tmean
    

```python
# Exclude selected GCM-RCM model combinations
ds_flood_rel_sel = ds_flood_rel_sel.drop_sel(gcm_rcm=exclude_list)
ds_flood_rel_sel
```

```
<xarray.Dataset> Size: 1kB
Dimensions:                (gcm_rcm: 6, scenario: 2, time: 3)
Coordinates:
  * gcm_rcm                (gcm_rcm) <U36 864B 'ICHEC-EC-EARTH_CLMcom-CCLM4-8...
    id                     int32 4B 9601909
  * scenario               (scenario) <U5 40B 'rcp45' 'rcp85'
  * time                   (time) datetime64[ns] 24B 2011-01-01 ... 2071-01-01
    time_period            (time) <U9 108B '1971-2000' '1971-2000' '1971-2000'
Data variables:
    rdisreturnmax10_tmean  (scenario, gcm_rcm, time) float32 144B 24.7 ... -3...
    rdisreturnmax50_tmean  (scenario, gcm_rcm, time) float32 144B 32.04 ... -...
Attributes: (12/30)
    CDI:                      Climate Data Interface version 1.8.2 (http://mp...
    CDO:                      Climate Data Operators version 1.8.2 (http://mp...
    Conventions:              CF-1.6
    NCO:                      netCDF Operators version 4.7.7 (Homepage = http...
    Project:                  C3S_424_SMHI
    acknowledgements:         This work was performed within Copernicus Clima...
    ...                       ...
    source:                   A set of EURO-CORDEX EUR-11 RCM was bias adjust...
    summary:                  Calculated as the  2,5,10, and 50 year return p...
    time_coverage_end:        20401231
    time_coverage_start:      20110101
    title:                    10 year  flood recurence  
    variable_name:            rdisreturnmax10_tmean
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   gcm\_rcm: 6
    -   scenario: 2
    -   time: 3
    
-   [x] Coordinates: (5)
    
    -   gcm\_rcm
        
        (gcm\_rcm)
        
        <U36
        
        'ICHEC-EC-EARTH\_CLMcom-CCLM4-8-1...
        
        [ ] [ ] 
        
        ```
        array(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'], dtype='<U36')
        ```
        
    -   id
        
        ()
        
        int32
        
        9601909
        
        [ ] [ ] 
        
        axis :
        
        X
        
        standard\_name :
        
        Catchment
        
        units :
        
        ```
        array(9601909, dtype=int32)
        ```
        
    -   scenario
        
        (scenario)
        
        <U5
        
        'rcp45' 'rcp85'
        
        [ ] [ ] 
        
        ```
        array(['rcp45', 'rcp85'], dtype='<U5')
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        2011-01-01 2041-01-01 2071-01-01
        
        [ ] [ ] 
        
        axis :
        
        T
        
        standard\_name :
        
        time
        
        ```
        array(['2011-01-01T00:00:00.000000000', '2041-01-01T00:00:00.000000000',
               '2071-01-01T00:00:00.000000000'], dtype='datetime64[ns]')
        ```
        
    -   time\_period
        
        (time)
        
        <U9
        
        '1971-2000' '1971-2000' '1971-2000'
        
        [ ] [ ] 
        
        ```
        array(['1971-2000', '1971-2000', '1971-2000'], dtype='<U9')
        ```
        
    
-   [x] Data variables: (2)
    
    -   rdisreturnmax10\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        24.7 31.13 45.75 ... -27.56 -31.54
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        10 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max10year\_index\_per\_time\_period
        
        units :
        
        %
        
        variable :
        
        rdisreturnmax10\_tmean
        
        ```
        array([[[ 24.699575 ,  31.129084 ,  45.751144 ],
                [-25.209812 ,  -9.754865 ,  -9.39989  ],
                [ 23.66338  ,  75.45402  ,  86.9222   ],
                [ 43.949257 ,  64.66943  ,  59.20802  ],
                [ 31.022812 ,  -8.329181 , -20.181393 ],
                [-21.287212 , -48.774498 , -35.700447 ]],
        
               [[ 36.30499  ,   8.175237 ,  30.130568 ],
                [  3.4426558,   3.0583649,  -8.3876915],
                [ 16.250301 ,  29.644659 , 106.38964  ],
                [ 28.590801 ,  14.624495 ,   7.503765 ],
                [-14.2571   , -13.775584 ,  56.071823 ],
                [-25.256964 , -27.557833 , -31.536003 ]]], dtype=float32)
        ```
        
    -   rdisreturnmax50\_tmean
        
        (scenario, gcm\_rcm, time)
        
        float32
        
        32.04 40.11 56.58 ... -32.03 -34.0
        
        [ ] [ ] 
        
        cell\_methods :
        
        time:mean
        
        long\_name :
        
        50 year flood recurence
        
        standard\_name :
        
        river\_discharge\_return\_max50year\_index\_per\_time\_period
        
        units :
        
        %
        
        variable :
        
        rdisreturnmax50\_tmean
        
        ```
        array([[[ 32.03704  ,  40.11423  ,  56.575214 ],
                [-30.400034 , -13.927184 , -11.570738 ],
                [ 31.685389 ,  92.07836  ,  99.79741  ],
                [ 43.26406  ,  75.63692  ,  65.82842  ],
                [ 37.430347 , -10.008508 , -25.416609 ],
                [-24.395006 , -53.94965  , -37.526665 ]],
        
               [[ 47.662556 ,  12.492391 ,  36.772038 ],
                [  1.9314598,   1.1823869, -11.695058 ],
                [ 22.370762 ,  33.58286  , 134.15604  ],
                [ 32.423283 ,  19.08281  ,   7.040392 ],
                [-16.94637  , -15.623848 ,  65.25953  ],
                [-27.611181 , -32.03089  , -34.003998 ]]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (3)
    
    -   gcm\_rcm
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1',
               'ICHEC-EC-EARTH_KNMI-RACMO22E-v1', 'MOHC-HadGEM2-ES_KNMI-RACMO22E-v2',
               'MOHC-HadGEM2-ES_SMHI-RCA4-v1', 'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009-v1',
               'MPI-M-MPI-ESM-LR_SMHI-RCA4-v1a'],
              dtype='object', name='gcm_rcm'))
        ```
        
    -   scenario
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['rcp45', 'rcp85'], dtype='object', name='scenario'))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['2011-01-01', '2041-01-01', '2071-01-01'], dtype='datetime64[ns]', name='time', freq=None))
        ```
        
    
-   [ ] Attributes: (30)
    
    CDI :
    
    Climate Data Interface version 1.8.2 (http://mpimet.mpg.de/cdi)
    
    CDO :
    
    Climate Data Operators version 1.8.2 (http://mpimet.mpg.de/cdo)
    
    Conventions :
    
    CF-1.6
    
    NCO :
    
    netCDF Operators version 4.7.7 (Homepage = http://nco.sf.net, Code = http://github.com/nco/nco)
    
    Project :
    
    C3S\_424\_SMHI
    
    acknowledgements :
    
    This work was performed within Copernicus Climate Change Service - C3S\_424\_SMHI, https://climate.copernicus.eu/operational-service-water-sector, on behalf of ECMWF and EU.
    
    comment :
    
    \-
    
    contact :
    
    copernicus-support@ecmwf.int
    
    creation\_date :
    
    2020-02-12T16:32:59ZCET+0100
    
    data\_quality :
    
    C3S\_424\_SMHI uses state of the art, quality controlled data to produce this indicator, but the user should note that underlying hydrological model performance can vary substantially by location and indicator and not all indicators can be evaluated at a european scale. Note, that ungauged basins are not calibrated on observed data, hence they represent model assumptions of flow behaviour.
    
    frequency :
    
    year
    
    history :
    
    CDO commands (last cdo command first and separated with ;): tmean; yearmax
    
    institution :
    
    SMHI, www.smhi.se
    
    invar\_bc\_method\_id :
    
    TimescaleBC v1.02
    
    invar\_bc\_observation\_id :
    
    EFAS-Meteo
    
    invar\_bc\_period :
    
    1990-2018
    
    invar\_experiment\_name :
    
    rcp45
    
    invar\_gcm\_model\_id :
    
    ICHEC-EC-EARTH
    
    invar\_hm\_model\_id :
    
    Hydrological models in the order of the variables are: E-HYPEcatch07v3.1.6
    
    invar\_rcm\_model\_id :
    
    keywords :
    
    river flow, flux, return period, annual maxima
    
    license :
    
    Copernicus License V1.2
    
    reference\_period :
    
    1971-2000
    
    references :
    
    Hundecha et al., 2016 (doi.org/10.1016/j.ejrh.2016.04.002); Ntegeka et al., 2013 (http://dx.doi.org/10.2788/51262)
    
    source :
    
    A set of EURO-CORDEX EUR-11 RCM was bias adjusted using as reference dataset the EFAS-Meteo and was used as forcing data for hydrological impact modeling using E-HYPE.
    
    summary :
    
    Calculated as the 2,5,10, and 50 year return period of annual daily maximum river discharge. This index is given as a relative change (100\*(future period - reference period)/ reference period).
    
    time\_coverage\_end :
    
    20401231
    
    time\_coverage\_start :
    
    20110101
    
    title :
    
    10 year flood recurence
    
    variable\_name :
    
    rdisreturnmax10\_tmean
    

```python
# Create a figure
fig = make_subplots(
    rows=1,
    cols=2,
    shared_xaxes=True,
    y_title='River discharge change [%]',
    subplot_titles=[
        'Extreme discharges with 10-year return period', 
        'Extreme discharges with 50-year return period'
    ]
)

# dashlist = ['dot', 'dash']
colors = ['mediumslateblue', 'coral']
x_values = ds_flood_sel.time_period.values[1:]

for vnum,varname in enumerate(['rdisreturnmax10_tmean', 'rdisreturnmax50_tmean']):

    for ss,scen in enumerate(['rcp45', 'rcp85']):
        for mm, gcm_rcm in enumerate(ds_flood_rel_sel.gcm_rcm.values):
            fig.add_trace(go.Scatter(
                x=x_values, y=ds_flood_rel_sel.sel(scenario=scen, gcm_rcm=gcm_rcm)[varname], 
                mode='markers', marker={'color': colors[ss]}, name=f'{scen}, single GCM-RCM', 
                text=f'{scen}<br>{gcm_rcm}', showlegend=(mm==0 and vnum==0), opacity=0.7,
                legendgroup=f'{scen}'
            ), row=1, col=vnum+1)
            
    for ss,scen in enumerate(['rcp45','rcp85']):         
        fig.add_trace(go.Scatter(
            x=x_values, y=ds_flood_rel_sel.sel(scenario=scen)[varname].median(dim='gcm_rcm'), 
            mode='markers', marker={'color': colors[ss], 'size': 12, 'line':{'color': 'darkslategrey', 'width': 1}}, 
            name=f'{scen}, median of GCM-RCMs', text=f'{scen}<br>Median of GCM-RCMs',
            legendgroup=f'{scen}, single GCM-RCM', showlegend=(vnum==0)
        ), row=1, col=vnum+1)

fig.update_yaxes(range=[
    np.nanmin(ds_flood_rel_sel[varname])*1.02,
    np.nanmax(ds_flood_rel_sel[varname])*1.02
])

# Customize layout
fig.update_layout(
    height=800,
    width=1100, 
    title_text=(
        f'<b>Relative change in extreme river discharge in the selected catchment</b> (ID {catch_id})<br>'
        'for different GCM-RCM combinations and averaged across the hydrological multi-model ensemble'
    ),
    showlegend=True,
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir, f'{locname}_extremes_relative_values.png'))
```

![../../../../\_images/ba6bd432c68c06eb019984d2237d71b143c31847df60195b8ff98827300285f7.svg](https://handbook.climaax.eu/_images/ba6bd432c68c06eb019984d2237d71b143c31847df60195b8ff98827300285f7.svg)

The plot above provides additional insight into the changes in extreme river discharges.

Consider the following questions:

-   What is the projected increase (or decrease) on medium and long term when considering only median values (across climate models)?
    
-   Is there a meaningful difference between RCP4.5 and RCP8.5 values?
    
-   How large is the uncertainty range across climate models? Are the largest outliers always corresponding to the same GCM-RCM climate model combination or different ones?
    

## Next step

Continue with a [validation against observations](https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_compare_to_observations_GRDC.html).

## References

-   Berg, P., Photiadou, C., Bartosova, A., Biermann, J., Capell, R., Chinyoka, S., Fahlesson, T., Franssen, W., Hundecha, Y., Isberg, K., Ludwig, F., Mook, R., Muzuusa, J., Nauta, L., Rosberg, J., Simonsson, L., Sjökvist, E., Thuresson, J., and van der Linden, E., (2021): Hydrology related climate impact indicators from 1970 to 2100 derived from bias adjusted European climate projections. Copernicus Climate Change Service (C3S) Climate Data Store (CDS). DOI: [10.24381/cds.73237ad6](https://doi.org/10.24381/cds.73237ad6)
    
-   Isberg, K. (2017). EHYPE3\_subbasins.zip \[Data set\]. Zenodo. [https://doi.org/10.5281/zenodo.581451](https://doi.org/10.5281/zenodo.581451)
    

## Contributors

Author of the workflow: Natalia Aleksandrova (Deltares)
