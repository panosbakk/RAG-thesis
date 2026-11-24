---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "RIVER & COASTAL FLOODS"
workflow: "River floods (discharges)"
hierarchy: ["RIVER & COASTAL FLOODS","River floods (discharges)","Hazard assessment (validation)"]
level: 3
title: "Hazard assessment (validation)"
url: "https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_compare_to_observations_GRDC.html"
scraped_at: "2026-11-18T12:06:43.996Z"
code_included: true
---

# Hazard assessment for river flooding using river discharge statistics: validation with observations

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FLOODS](https://github.com/CLIMAAX/FLOODS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

This workflow uses the dataset of hydrological climate impact indicators by SMHI that is [available via the Copernicus Data Store](https://doi.org/10.24381/cds.73237ad6).

To execute this notebook, the dataset of European river discharges will first be retrieved from the CLIMAAX data server, where a prepared copy is stored for easier and faster access. However, if you would like to download the data directly from CDS or if the dataset copy is not available, you can use the [previous notebooks](https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_get_data.html) to download the data.

This notebook is supplementary to the [main analysis notebook](https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_discharge_analysis.html). It demonstrates how the modelled discharges dataset can be compared to local observations. This comparison is important to check how well the modelled data corresponds to the observations, in order to assess the accuracy of the modelled values for the specific location. Because the model dataset is based on a large-scale European hydrological model (E-HYPEcatch), the accuracy may vary depending on the geographical location and size of the river that is being considered.

To make the comparison to observations, we are using the daily discharge timeseries data from GRDC (Global Runoff Data Centre).

Note

Alternative sources of observations can also be used, in this case it is necessary to adjust the part of the code where the observation data is being read into a `pandas.DataFrame`.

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
import pandas as pd
import geopandas as gpd
import pyogrio
from shapely.geometry import Point
import plotly.express as px
import plotly.graph_objects as go
```

### Create the directory structure

We create the directory structure where the inputs and outputs of the workflow are stored.  
The next cell will create a directory called `FLOOD_RIVER_discharges` in the same directory where this notebook is saved.

If you have already ran the [notebook for downloading](https://handbook.climaax.eu/notebooks/workflows/FLOODS/04_River_discharge_analysis/hazard_assessment_get_data.html) the river discharges dataset directly from CDS, the workflow folder may already be present on your computer, and the pre-processed data is already found in the path defined under `data_folder`. Otherwise, the preprocessed data will be retrieved in this notebook from the CLIMAAX data server.

The data folder with observations data (in this example - GRDC data) is specified as `data_folder_obs`.

```python
# Define the folder for the flood workflow
workflow_folder = 'FLOOD_RIVER_discharges'
os.makedirs(workflow_folder, exist_ok=True)

# Directory for storing data
data_folder = os.path.join(workflow_folder, 'data')
os.makedirs(data_folder, exist_ok=True)

# Directory to store GRDC observation data
data_folder_obs = os.path.join(data_folder, 'GRDC')
os.makedirs(data_folder_obs, exist_ok=True)

# Define directory for plots
plot_dir = os.path.join(workflow_folder, 'plots_validation_GRDC')
os.makedirs(plot_dir, exist_ok=True)
```

### Accessing observation data from GRDC

To make the comparison to observations, we are using the daily discharge timeseries data from GRDC, that is freely available on the [GRDC data portal](https://portal.grdc.bafg.de/). In order to access the data you need to:

1.  Go to [GRDC data portal](https://portal.grdc.bafg.de/) and accept the terms of use.
    
2.  Select tab `Download by station`, and select `Table` view.
    
3.  Find the station you are interested in using the filter search, and select the station by clicking on the tick-box. \\
    
4.  Press `Download` in the pop-up menu below and fill in the contact form. In the `Export format` field please select `GRDC Export Format (daily data only)`.
    
5.  The link to download the data will be sent to your e-mail. After downloading the file, you need to unzip it and save the text file containing the discharge to a folder titled “GRDC” within the data folder (see below for the definition of the foolder to store this data, the folder path will be saved in the `data_folder_obs` variable). The name of the text file should already be in the following pattern: `{station number}_Q_Day.Cmd.txt`
    

After downloading the GRDC data for our location of interest, we need to specify the GRDC station number in the variable `grdc_nr` in order to locate the data more easily. The station number is the number at the start of the filename that was downloaded. The GRDC data files have a standardized format, so once we can locate the file we can obtain the station coordinates and name from the metadata header of this file later on in this notebook.

```python
grdc_nr = 6744201 # Alba Iulia, Romania

# Some examples of station numbers:
#grdc_nr = 6142200 # Bratislava, Slovakia
#grdc_nr = 6435060 # Lobith, The Netherlands
#grdc_nr = 6421102 # Venlo, the Netherlands - station with partial time coverage
#grdc_nr = 6340120 # Dresden, Germany
```

## Data selection

### Load GRDC observation data

Define path to the data file based on the station name provided above:

```python
filename = os.path.join(data_folder_obs, f'{grdc_nr}_Q_Day.Cmd.txt')
```

Read the station name and coordinates from the metadata, check if the station name and location are correct:

```python
metadata = {}
with open(filename, 'r', encoding='cp1252') as f:
    for line in f:
        if line.startswith('#'):  # only look at metadata lines
            clean = line[1:].strip() # Remove "#" and strip spaces
            if ":" in clean:  # only lines with "key: value"
                key, value = clean.split(':', 1)
                metadata[key.strip()] = value.strip()
        else:
            break  # stop when actual data starts

locname = metadata.get('Station').replace(' ', '_')

lat = float(metadata.get('Latitude (DD)', 'nan'))
lon = float(metadata.get('Longitude (DD)', 'nan'))
loc = [lon, lat]

print(f'Station {locname}: {loc}')
```

```myst-ansi
Station ALBA_IULIA: [23.581667, 46.0375]
```

Read the timeseries data into a DataFrame:

```python
df_obs = pd.read_csv(
    filename,
    comment='#',
    sep=';',
    skipinitialspace=True, 
    na_values=['--:--', -999.000],
    encoding='cp1252'
)
df_obs = df_obs.drop(columns='hh:mm').rename(columns={'YYYY-MM-DD': 'date'})
df_obs['date'] = pd.to_datetime(df_obs['date'], format='%Y-%m-%d')
df_obs.set_index('date', inplace=True)
df_obs.head()
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Value</th></tr><tr><th>date</th><th></th></tr></thead><tbody><tr><th>1951-01-01</th><td>41.7</td></tr><tr><th>1951-01-02</th><td>44.4</td></tr><tr><th>1951-01-03</th><td>42.6</td></tr><tr><th>1951-01-04</th><td>40.8</td></tr><tr><th>1951-01-05</th><td>39.0</td></tr></tbody></table>

Visualize the timeseries of the GRDC observations data:

```python
# Create a figure
fig = go.Figure()

fig.add_trace(go.Scatter(
    x=df_obs.index, y=df_obs['Value'], mode='lines', name='observations'
))

# Customize layout
fig.update_layout(
    height=500, width=1100,
    title_text=(
        '<b>Daily timeseries of river discharges from GRDC database</b><br>'
        f'station nr. {grdc_nr}, {locname}'
    ),
    yaxis_title='River discharge [m3/s]',
    showlegend=False,
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir, f'{locname}_timeseries_observed_GRDC.png'))
```

![../../../../\_images/72e91811a0c1180d1e96da3dd8479af2be7b9a8451b8f9d91a165cdb05c9fa81.svg](https://handbook.climaax.eu/_images/72e91811a0c1180d1e96da3dd8479af2be7b9a8451b8f9d91a165cdb05c9fa81.svg)

Based on the plot above we can check:

-   which time period is the observation data available for?
    
-   are there any gaps in the data?
    

To fully compare the model data to observations we preferably need observation data that covers 1991-2005 for comparing daily discharges, and 1971-2000 for comparing seasonal discharges. Does this dataset cover both of these periods? If it doesn’t and there is significant amount of missing data in those time periods, it is recommended to use alternative sources of observation data or make the comparison for another station.

### Selecting the model catchment

The river discharges dataset contains discharges corresponding to a large number of small-scale catchments, identified using a catchment ID (coordinate `id` in the dataset). For further analysis, we need to be able to subset the dataset to a specific catchment in our area of interest. In order to know the ID of the catchment we are interested in, we need to consult the [map of catchments (sub-basins)](https://doi.org/10.5281/zenodo.581451).

```python
data_folder_subbasins = os.path.join(data_folder, 'EHYPE3_subbasins')
os.makedirs(data_folder_subbasins, exist_ok=True)
```

Download the dataset of subbasins from Zenodo and unzip it in the folder specied as `data_folder_subbasins` located in the `data_folder` (created in the previous cell). The next cell will retrieve the files automatically, but they can also be placed in the folder manually after downloading from the Zenodo web interface.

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
    print(f'Dataset with subbasin contours not found. Please download it and place it in the folder {data_folder_subbasins}')

catchments = catchments.set_index(catchments['SUBID'].astype(int))
catchments
```

```myst-ansi
Dataset loaded.
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>SUBID</th><th>HAROID</th><th>geometry</th></tr><tr><th>SUBID</th><th></th><th></th><th></th></tr></thead><tbody><tr><th>8801544</th><td>8801544.0</td><td>8801544.0</td><td>MULTIPOLYGON (((-22.9068 65.75671, -22.92437 6...</td></tr><tr><th>8801548</th><td>8801548.0</td><td>8801548.0</td><td>POLYGON ((-24.42223 65.55144, -24.39406 65.537...</td></tr><tr><th>8000005</th><td>8000005.0</td><td>8000006.0</td><td>MULTIPOLYGON (((9.3944 59.15315, 9.41203 59.14...</td></tr><tr><th>8115258</th><td>8115258.0</td><td>8000006.0</td><td>POLYGON ((8.5962 59.30061, 8.59918 59.29174, 8...</td></tr><tr><th>8115717</th><td>8115717.0</td><td>8000006.0</td><td>POLYGON ((9.27409 59.01988, 9.27962 59.00213, ...</td></tr><tr><th>...</th><td>...</td><td>...</td><td>...</td></tr><tr><th>9566395</th><td>9566395.0</td><td>9566395.0</td><td>POLYGON ((0.15417 49.37083, 0.15417 49.3625, 0...</td></tr><tr><th>9581818</th><td>9581818.0</td><td>9581818.0</td><td>MULTIPOLYGON (((-4.89583 55.7375, -4.87917 55....</td></tr><tr><th>9524166</th><td>9524166.0</td><td>9524166.0</td><td>MULTIPOLYGON (((-1.12917 45.34583, -1.12083 45...</td></tr><tr><th>9581815</th><td>9581815.0</td><td>9581815.0</td><td>MULTIPOLYGON (((-4.89583 56.15417, -4.89583 56...</td></tr><tr><th>9723401</th><td>9723401.0</td><td>9723401.0</td><td>MULTIPOLYGON (((29.05417 36.6875, 29.0625 36.6...</td></tr></tbody></table>

35408 rows × 3 columns

Now we need to identify the id of the catchment where the point of interest is located based on the coordinates stored in the variable `loc`. These are the coordinates of the GRDC station.

```python
point = Point((loc[0], loc[1]))

in_catchment = catchments.geometry.contains(point)

catch_id = catchments[in_catchment].index.values[0]
print(f'Catchment ID in the E-HYPEcatch dataset: {catch_id}')
```

```myst-ansi
Catchment ID in the E-HYPEcatch dataset: 9605389
```

The catchment ID and contours will be stored in the variable `catchment`.

```python
catchment = catchments.loc[[catch_id]]
catchment
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>SUBID</th><th>HAROID</th><th>geometry</th></tr><tr><th>SUBID</th><th></th><th></th><th></th></tr></thead><tbody><tr><th>9605389</th><td>9605389.0</td><td>9600704.0</td><td>POLYGON ((23.54584 46.07917, 23.54584 46.07084...</td></tr></tbody></table>

Below the catchment contours will be plotted on a map to check whether correct catchment is selected. The coordinates of the observation location are indicated as a red dot, and contours of the corresponding catchment are displayed, as well as the surrounding catchments.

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
    mapbox_center={'lat':loc[1], 'lon':loc[0]},
    mapbox_zoom=8,
    margin={'r': 0, 't': 0, 'l': 0, 'b': 0},
    mapbox={'style': 'open-street-map'})

fig.show()

fig.write_image(os.path.join(plot_dir, f'{locname}_location_catchment_map_GRDC_validation.png'))
```

![../../../../\_images/f3904ff935db1fcccb63b3ca33bef8a9a7f3cc8f270874b1ee7664965f0280c7.svg](https://handbook.climaax.eu/_images/f3904ff935db1fcccb63b3ca33bef8a9a7f3cc8f270874b1ee7664965f0280c7.svg)

### Accessing model data

In this step we will check if the necessary model data is already available in the workflow folder or access it from the [CLIMAAX cloud storage](https://handbook.climaax.eu/resources/datasets/river_discharges_mirror.html).

```python
def open_dataset(file, folder=data_folder):
    local_path = os.path.join(folder, f'{file}_{catch_id}.nc')
    if os.path.isfile(local_path):
        print(f'Loading from local file {local_path}')
        return xr.open_dataset(local_path)
    else:
        print(f'No local file for catchment {catch_id}. Loading from CLIMAAX cloud storage')
        ds = xr.open_zarr(f'https://object-store.os-api.cci1.ecmwf.int/climaax/river_discharge_mirror/{file}.zarr')
        return ds.sel(id=catch_id).compute()
```

We will open the datasets of daily and monthly values in order to use them in subsequent analysis.

```python
ds_day = open_dataset('rdis_day_E-HYPEcatch_allmodels')
```

```myst-ansi
Loading from local file FLOOD_RIVER_discharges/data/rdis_day_E-HYPEcatch_allmodels_9605389.nc
```

```python
ds_mon = open_dataset('rdis_ymonmean_abs_E-HYPEcatch_allmodels')
```

```myst-ansi
Loading from local file FLOOD_RIVER_discharges/data/rdis_ymonmean_abs_E-HYPEcatch_allmodels_9605389.nc
```

## Comparing modelled and observed river discharges

We will create dataset variable `ds_day_sel` which will contain the daily timeseries of river discharges only for the selected catchment, taking mean values across the hydrological catchment models:

```python
ds_day_sel = ds_day.mean(dim='catchmodel')
```

```python
ds_day_sel
```

```
<xarray.Dataset> Size: 176kB
Dimensions:  (gcm_rcm: 6, time: 5479)
Coordinates:
  * gcm_rcm  (gcm_rcm) <U33 792B 'ICHEC-EC-EARTH_CLMcom-CCLM4-8-17' ... 'MPI-...
    id       int32 4B ...
  * time     (time) datetime64[ns] 44kB 1991-01-01 1991-01-02 ... 2005-12-31
Data variables:
    rdis     (gcm_rcm, time) float32 131kB 27.48 26.04 24.72 ... 6.474 6.323
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   gcm\_rcm: 6
    -   time: 5479
    
-   [x] Coordinates: (3)
    
    -   gcm\_rcm
        
        (gcm\_rcm)
        
        <U33
        
        'ICHEC-EC-EARTH\_CLMcom-CCLM4-8-1...
        
        [ ] [ ] 
        
        ```
        array(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17', 'ICHEC-EC-EARTH_KNMI-RACMO22E',
               'MOHC-HadGEM2-ES_KNMI-RACMO22E', 'MOHC-HadGEM2-ES_SMHI-RCA4',
               'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009', 'MPI-M-MPI-ESM-LR_SMHI-RCA4'],
              dtype='<U33')
        ```
        
    -   id
        
        ()
        
        int32
        
        ...
        
        [ ] [ ] 
        
        axis :
        
        X
        
        standard\_name :
        
        Catchment
        
        units :
        
        ```
        [1 values with dtype=int32]
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        1991-01-01 ... 2005-12-31
        
        [ ] [ ] 
        
        axis :
        
        T
        
        standard\_name :
        
        time
        
        ```
        array(['1991-01-01T00:00:00.000000000', '1991-01-02T00:00:00.000000000',
               '1991-01-03T00:00:00.000000000', ..., '2005-12-29T00:00:00.000000000',
               '2005-12-30T00:00:00.000000000', '2005-12-31T00:00:00.000000000'],
              dtype='datetime64[ns]')
        ```
        
    
-   [x] Data variables: (1)
    
    -   rdis
        
        (gcm\_rcm, time)
        
        float32
        
        27.48 26.04 24.72 ... 6.474 6.323
        
        [ ] [ ] 
        
        ```
        array([[27.47975  , 26.035128 , 24.719625 , ...,  8.775525 ,  9.5348625,
                 9.6705   ],
               [11.53     , 11.177863 , 10.874925 , ..., 24.263626 , 27.37775  ,
                27.568752 ],
               [71.42801  , 64.905876 , 59.531876 , ..., 18.234875 , 17.467749 ,
                16.754126 ],
               [38.65375  , 37.17625  , 35.28     , ..., 17.152    , 16.417376 ,
                15.773814 ],
               [47.930126 , 45.614    , 43.4425   , ...,  6.113037 ,  6.039587 ,
                 5.9709253],
               [79.57175  , 81.674385 , 80.62575  , ...,  6.635125 ,  6.473637 ,
                 6.3228874]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (2)
    
    -   gcm\_rcm
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['ICHEC-EC-EARTH_CLMcom-CCLM4-8-17', 'ICHEC-EC-EARTH_KNMI-RACMO22E',
               'MOHC-HadGEM2-ES_KNMI-RACMO22E', 'MOHC-HadGEM2-ES_SMHI-RCA4',
               'MPI-M-MPI-ESM-LR_MPI-CSC-REMO2009', 'MPI-M-MPI-ESM-LR_SMHI-RCA4'],
              dtype='object', name='gcm_rcm'))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['1991-01-01', '1991-01-02', '1991-01-03', '1991-01-04',
                       '1991-01-05', '1991-01-06', '1991-01-07', '1991-01-08',
                       '1991-01-09', '1991-01-10',
                       ...
                       '2005-12-22', '2005-12-23', '2005-12-24', '2005-12-25',
                       '2005-12-26', '2005-12-27', '2005-12-28', '2005-12-29',
                       '2005-12-30', '2005-12-31'],
                      dtype='datetime64[ns]', name='time', length=5479, freq=None))
        ```
        
    
-   [ ] Attributes: (0)
    

The plot below shows the modelled discharge timeseries based on different GCM-RCM climate model combinations as well as the values from the observational dataset from GRDC database. Please note that these climate models are not constrained by real-world observations, but are aiming instead to represent one possible realization of the climate in that period. Therefore, the modelled daily timeseries are not representative for comparing individual past weather events to observations - in the plot below we see different discharge patterns for the different GCM-RCM combinations.

```python
# Create a figure
fig = go.Figure()

for gcm_rcm in ds_day_sel.gcm_rcm.values:
    fig.add_trace(go.Scatter(x=ds_day_sel.time, y=ds_day_sel.rdis.sel(gcm_rcm=gcm_rcm), 
                             mode='lines', name=gcm_rcm))

fig.add_trace(go.Scatter(x=df_obs.index, y=df_obs['Value'], mode='lines', 
                        name='GRDC observations', line={'color': 'darkslategray', 'width': 2}))

fig.update_yaxes(range=[0, np.max([np.max(ds_day_sel.rdis.values), df_obs['Value'].max()])])

time_min = pd.Timestamp(ds_day_sel.time.min().values)
time_max = pd.Timestamp(ds_day_sel.time.max().values)
fig.update_xaxes(range=[time_min, time_max])

# Customize layout
fig.update_layout(
    height=500, width=1100, 
    title_text=('<b>Daily timeseries of river discharges in the model dataset compared to observations</b>'),
    yaxis_title='River discharge [m3/s]',
    showlegend=True,
    legend_title_text='GCM-RCM combination',
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir, f'{locname}_daily_timeseries_with_GRDC_obs.png'))
```

![../../../../\_images/e8e8daaea4a8b478177c33fb2cda284f92678e7d1f3d3bfbbfa9f9f9ef1cdbe5.svg](https://handbook.climaax.eu/_images/e8e8daaea4a8b478177c33fb2cda284f92678e7d1f3d3bfbbfa9f9f9ef1cdbe5.svg)

### Flow-duration curve

Daily discharge statistics are a useful metric for understanding how representative the model results are compared to the local observations. Using the observation data, we can compare the exceedance curves of the daily discharges, also known as the flow-duration curve. The flow-duration curve provides an overview of the frequency of recurrence for different discharge values.

We can first compute the flow duration curve based on the modelled data below:

```python
ds_flow_curve = xr.DataArray(
    data=-np.sort(-ds_day_sel.rdis.values, axis=1),
    dims=['gcm_rcm', 'exceedance'],
    coords={
        'gcm_rcm': ds_day_sel.gcm_rcm.values,
        'exceedance': np.arange(1.,len(ds_day_sel.time)+1) / len(ds_day_sel.time) * 100,
    }
)
```

We can also compute the flow-duration curve based on the observational data, after limiting the data to the same time period as the downloaded model data:

```python
time_min = pd.Timestamp(ds_day_sel.time.min().values)
time_max = pd.Timestamp(ds_day_sel.time.max().values)
df_obs_clipped = df_obs.loc[time_min:time_max]
df_obs_clipped
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Value</th></tr><tr><th>date</th><th></th></tr></thead><tbody><tr><th>1991-01-01</th><td>39.6</td></tr><tr><th>1991-01-02</th><td>44.1</td></tr><tr><th>1991-01-03</th><td>47.3</td></tr><tr><th>1991-01-04</th><td>55.6</td></tr><tr><th>1991-01-05</th><td>58.3</td></tr><tr><th>...</th><td>...</td></tr><tr><th>2005-12-27</th><td>52.8</td></tr><tr><th>2005-12-28</th><td>57.9</td></tr><tr><th>2005-12-29</th><td>62.4</td></tr><tr><th>2005-12-30</th><td>92.7</td></tr><tr><th>2005-12-31</th><td>142.0</td></tr></tbody></table>

5479 rows × 1 columns

We can also calculate the time coverage, to check what fraction of the model time period the observations cover:

```python
model_days = pd.date_range(ds_day_sel.time.min().item(), ds_day_sel.time.max().item(), freq='D')
obs_days = df_obs_clipped.index.normalize().unique()
coverage_fraction_day = len(np.intersect1d(model_days, obs_days)) / len(model_days) *100

print(f'Time coverage of observations relative to the model data is {coverage_fraction_day:.1f}%')
```

```myst-ansi
Time coverage of observations relative to the model data is 100.0%
```

Calculating the flow-duration curve:

```python
ds_flow_curve_obs = xr.DataArray(
    data=-np.sort(-df_obs_clipped['Value'].values),
    dims=['exceedance'],
    coords={
        'exceedance': np.arange(1.,len(df_obs_clipped.index)+1) / len(df_obs_clipped.index) * 100
    }
)
ds_flow_curve_obs
```

```
<xarray.DataArray (exceedance: 5479)> Size: 44kB
array([1598. , 1410. , 1301. , ...,   12.7,   12.6,   12.2])
Coordinates:
  * exceedance  (exceedance) float64 44kB 0.01825 0.0365 0.05475 ... 99.98 100.0
```

xarray.DataArray

-   exceedance: 5479

-   1.598e+03 1.41e+03 1.301e+03 1.112e+03 ... 13.0 12.7 12.6 12.2
    
    ```
    array([1598. , 1410. , 1301. , ...,   12.7,   12.6,   12.2])
    ```
    
-   [x] Coordinates: (1)
    
    -   exceedance
        
        (exceedance)
        
        float64
        
        0.01825 0.0365 ... 99.98 100.0
        
        [ ] [ ] 
        
        ```
        array([1.825151e-02, 3.650301e-02, 5.475452e-02, ..., 9.996350e+01,
               9.998175e+01, 1.000000e+02])
        ```
        
    
-   [ ] Indexes: (1)
    
    -   exceedance
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([0.01825150574922431, 0.03650301149844862, 0.05475451724767294,
               0.07300602299689724, 0.09125752874612156, 0.10950903449534588,
               0.12776054024457018, 0.14601204599379447,  0.1642635517430188,
               0.18251505749224312,
               ...
                 99.83573644825698,    99.8539879540062,   99.87223945975543,
                 99.89049096550465,   99.90874247125387,    99.9269939770031,
                 99.94524548275233,   99.96349698850156,   99.98174849425078,
                             100.0],
              dtype='float64', name='exceedance', length=5479))
        ```
        
    
-   [ ] Attributes: (0)
    

The resulting flow-duration curve is plotted below. The plot is interactive and makes it possible to zoom in and inspect the data, as well as to (de)select GCM-RCM model combinations in the legend.

```python
# Create a figure
fig = go.Figure()

for gcm_rcm in ds_day_sel.gcm_rcm.values:
    fig.add_trace(go.Scatter(x=ds_flow_curve.exceedance, y=ds_flow_curve.sel(gcm_rcm=gcm_rcm),
                             mode='lines', name=gcm_rcm))

fig.add_trace(go.Scatter(x=ds_flow_curve_obs.exceedance, y=ds_flow_curve_obs, mode='lines', 
                            name='GRDC observations', line={'color': 'darkslategray', 'width': 2}))

fig.update_yaxes(range=[0, np.max(ds_flow_curve.values)])

# Customize layout
str_daily_timerange = f'{ds_day_sel.time.dt.year.values[0]}-{ds_day_sel.time.dt.year.values[-1]}'

fig.update_layout(
    height=500,
    width=1100,
    title_text=(
        '<b>Flow-duration curve</b>'
        f'<br>based on modelled river discharges in the period {str_daily_timerange} compared to observed discharges'
        f'<br> Observations time coverage: {coverage_fraction_day:.1f}%'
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
fig.write_image(os.path.join(plot_dir, f'{locname}_flow-duration_curve_compared_to_GRDC_observations.png'))
```

![../../../../\_images/0cc6d994c50db148b29196bb26c2101c1c0721b5a7f6a3d78ddfe4e82d6756a5.svg](https://handbook.climaax.eu/_images/0cc6d994c50db148b29196bb26c2101c1c0721b5a7f6a3d78ddfe4e82d6756a5.svg)

### Comparing seasonal variations of river discharges between the models and observations

We can check how the seasonal variation of the modelled historical river discharges compares to the observation data.

We start by selecting the data for the specific catchment from the model dataset of monthly mean river discharges. We will directly take a mean across catchment models to simplify the futher assessment.

```python
ds_mon_sel = ds_mon.mean(dim='catchmodel')
ds_mon_sel
```

```
<xarray.Dataset> Size: 5kB
Dimensions:        (gcm_rcm: 6, scenario: 3, time_period: 4, time: 12)
Coordinates:
  * gcm_rcm        (gcm_rcm) <U36 864B 'ICHEC-EC-EARTH_CLMcom-CCLM4-8-17-v1' ...
    id             int32 4B ...
  * scenario       (scenario) <U10 120B 'historical' 'rcp45' 'rcp85'
  * time           (time) float64 96B 1.0 2.0 3.0 4.0 5.0 ... 9.0 10.0 11.0 12.0
  * time_period    (time_period) <U9 144B '1971-2000' ... '2071-2100'
Data variables:
    rdis_ymonmean  (scenario, time_period, gcm_rcm, time) float32 3kB 45.13 ....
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
        
        ...
        
        [ ] [ ] 
        
        axis :
        
        X
        
        standard\_name :
        
        Catchment
        
        units :
        
        ```
        [1 values with dtype=int32]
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
        
        45.13 71.46 144.7 ... 97.46 138.6
        
        [ ] [ ] 
        
        ```
        array([[[[ 45.128307,  71.45751 , 144.65012 , 179.076   , 101.068596,
                   95.52486 ,  86.19268 ,  64.84362 ,  64.349434,  52.726685,
                   70.784904,  67.45257 ],
                 [ 51.014324,  75.21029 , 147.0104  , 150.1442  ,  81.62486 ,
                   83.70688 ,  71.98648 ,  66.02721 ,  52.961792,  54.99151 ,
                   74.15773 ,  77.02329 ],
                 [ 65.11828 ,  80.92429 , 137.13754 , 210.585   , 105.59558 ,
                   92.41216 ,  95.94424 ,  65.28965 ,  60.663483,  78.21261 ,
                   75.8517  ,  73.153206],
                 [ 72.548584,  97.139366, 145.10027 , 154.03479 ,  91.447266,
                  100.53465 , 126.951355,  71.80133 ,  82.72431 ,  89.44741 ,
                   73.25948 ,  83.41697 ],
                 [ 54.326286,  72.50371 , 177.98108 , 203.34215 , 120.42747 ,
                   96.99728 ,  77.06085 ,  72.14419 ,  61.98683 ,  60.291492,
                   77.06517 ,  66.4189  ],
                 [ 65.990036,  80.369736, 166.45847 , 175.48808 , 109.52    ,
                  107.1447  ,  98.74903 ,  79.87102 ,  81.182594,  79.92045 ,
                   79.43788 ,  73.93173 ]],
        
                [[       nan,        nan,        nan,        nan,        nan,
        ...
                   96.44103 ,  91.943344]],
        
                [[101.89371 , 107.58771 , 123.799164, 126.89337 , 104.75562 ,
                   94.06321 ,  89.576866,  61.48865 ,  57.186478,  61.611877,
                   85.0137  ,  94.21823 ],
                 [109.48859 , 109.28576 , 122.536095, 111.04554 ,  99.460365,
                  111.83157 ,  84.26813 ,  51.22728 ,  51.814354,  54.528225,
                   62.845757,  89.82533 ],
                 [105.05899 , 117.44394 , 154.06775 , 128.81715 , 114.773895,
                  118.20237 , 106.30223 ,  74.930176,  60.477013,  59.719   ,
                   74.333206, 106.097275],
                 [ 93.468155, 126.815186, 161.88559 , 116.908104,  95.58812 ,
                   73.32636 ,  62.847095,  63.78756 ,  60.91506 ,  57.794106,
                   60.374195,  84.82982 ],
                 [116.77504 , 131.36238 , 126.45866 , 121.555824,  84.09878 ,
                   79.604034,  75.90406 ,  46.949192,  38.222607,  59.19854 ,
                   72.00165 ,  97.187904],
                 [148.34715 , 150.90479 , 140.54355 , 124.323135,  80.02039 ,
                   72.003334,  79.27343 ,  47.48885 ,  52.25715 ,  73.72202 ,
                   97.459145, 138.62512 ]]]], dtype=float32)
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
    

We also need to calculate monthly means from the GRDC observations data, after limiting the dataset to the same time period as the ‘historical’ time period in the model data:

```python
time_hist_min = pd.Timestamp(year=1971, month=1, day=1)
time_hist_max = pd.Timestamp(year=2000, month=12, day=31)
df_obs_hist = df_obs.loc[time_hist_min:time_hist_max]
monthly_mean_obs = df_obs_hist.groupby(df_obs_hist.index.month).mean()
```

We can check the time coverage of the observations in the historical time period 1971-2000:

```python
model_hist = pd.date_range(time_hist_min, time_hist_max, freq='D')
obs_hist = df_obs_hist.index.normalize().unique()
coverage_fraction_hist = len(np.intersect1d(model_hist, obs_hist)) / len(model_hist) * 100

print(f'Time coverage of observations relative to the model data is {coverage_fraction_hist:.1f}%')
```

```myst-ansi
Time coverage of observations relative to the model data is 100.0%
```

```python
# Create a figure
fig = go.Figure()

colorlist = px.colors.cyclical.mrybm[::2]
dashlist = ['dot', 'dash']

for ii, gcm_rcm in enumerate(ds_mon_sel.gcm_rcm.values):
    fig.add_trace(go.Scatter(
        x=ds_mon_sel.time, y=ds_mon_sel.rdis_ymonmean.sel(gcm_rcm=gcm_rcm).sel(time_period='1971-2000', scenario='historical'), 
        mode='lines+markers', line={'color': colorlist[ii], 'dash': 'dash'}, opacity=0.5, 
        name='Historical, single GCM-RCM<br>(coloured lines)', legendgroup='Historical, single GCM-RCM', 
        text = f'{gcm_rcm}', showlegend=(ii==0)
    ))
    
fig.add_trace(go.Scatter(
    x=ds_mon_sel.time, y=ds_mon_sel.rdis_ymonmean.sel(time_period='1971-2000', scenario='historical').median(dim='gcm_rcm'), 
    mode='lines+markers', line={'color': 'gray', 'width': 3}, name='Historical, median of GCM-RCMs', 
    text='Historical (1971-2000), GCM-RCM median'
))

fig.add_trace(go.Scatter(
    x=monthly_mean_obs.index, y=monthly_mean_obs['Value'], 
    mode='lines+markers', line={'color': 'darkslategray', 'width': 3}, name='From observations (GRDC)', 
    text = 'Observations GRDC'
))

fig.update_yaxes(range=[0, np.nanmax(ds_mon_sel.rdis_ymonmean.values)*1.05])

# Customize layout
fig.update_layout(
    height=400,
    width=1100, 
    title_text=(
        '<b>Monthly mean river discharges for the selected catchment</b>'
        '<br>for different GCM-RCM combinations compared to observations for 1971-2000'
        f'<br> Observations time coverage: {coverage_fraction_hist:.1f}%'
    ),
    yaxis_title='Monthly mean discharge [m3/s]',
    xaxis_title='Month',
    showlegend=True,
    template='plotly_white',
    legend_title_text='Source of data',
)

# Show the figure
fig.show()

# Save figure
fig.write_image(os.path.join(plot_dir, f'{locname}_monthly_mean_compared_to_observations.png'))
```

![../../../../\_images/6a9acca295704490f8f672dd679d3f46c467529ff858d8495f0b46f97cf07520.svg](https://handbook.climaax.eu/_images/6a9acca295704490f8f672dd679d3f46c467529ff858d8495f0b46f97cf07520.svg)

## Contributors

Author of the workflow: Natalia Aleksandrova (Deltares)
