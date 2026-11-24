---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "FIRE"
workflow: "Wildfire (FWI)"
hierarchy: ["FIRE","Wildfire (FWI)","Hazard Assessment"]
level: 3
title: "Hazard Assessment"
url: "https://handbook.climaax.eu/notebooks/workflows/FIRE/02_wildfire_FWI/FWI_Hazard_Assessment.html"
scraped_at: "2026-11-18T12:08:11.338Z"
code_included: true
---

# FWI Wildfire Workflow - Hazard

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FIRE](https://github.com/CLIMAAX/FIRE) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

This workflow aims to provide a simple tool to visualise wildfire hazard using the [Fire Weather Index](https://confluence.ecmwf.int/pages/viewpage.action?pageId=283569774) (FWI) data available on the Copernicus Climate Data Store. The FWI is a climatic index combining data on daily noon surface air temperature, rainfall intensity, wind speed and relative humidity accounting for the effect of fuel moisture and weather conditions on fire behaviour. It consists of a 0-100 score indicating how suitable the climate conditions are for the occurrence of wildfire.

[YouTube video player](https://www.youtube-nocookie.com/embed/YuYRIVn55h0?si=iLJtWpZmqJXgKeW3)

This workflow allows us to visualise spatial and temporal trends in FWI intensity and to understand changes in the fire weather season duration and onset based on FWI. Variations in seasonal FWI intensity determine how chaning climate conditions are influencing the likelihood of wildfire development. An increase in seasonal FWI score suggests a warming and drying pattern in the mean climate leading to more favourable conditions for wildfire development. On the other hand, understanding changes in the fire weather season length is important for adaptation planning as it indicates for how long regions are at risk of wildfire development. This information is fundamental for an effective allocation of resources to wildfire response units, that might need to be significantly reinforced in drying regions experiencing a significant lengthening of the critical fire weather season.

## Load libraries

In this notebook we will use the following Python libraries:

```python
import glob
import json
import os
import re
import urllib
import shutil
import zipfile
import shapefile

import pandas as pd
import numpy as np
import geopandas as gpd
import cdsapi
import xarray as xr
import pyproj
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
```

Find more info about the libraries used in this workflow here

-   [json](https://docs.python.org/3/library/json.html) - To read GeoJson files.
    
-   [os](https://docs.python.org/3/library/os.html) - To create directories and work with files.
    
-   [urllib](https://docs.python.org/3/library/urllib.html) - To download data from various repositories.
    
-   [zipfile](https://docs.python.org/3/library/zipfile.html) - To extract files from zipped folders.
    
-   [numpy](https://numpy.org/doc/stable/index.html) - To make calculations and handle data in the form of arrays.
    
-   [pandas](https://pandas.pydata.org/docs/index.html) - To store data in the form of DataFrames.
    
-   [geopandas](https://geopandas.org/en/stable/index.html) - To read georeferenced files as DataFrames.
    
-   [cdsapi](https://pypi.org/project/cdsapi/) - To download data from the Copernicus Climate Data Storage.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - To access data in netCDF4 format.
    
-   [cartopy](https://scitools.org.uk/cartopy/docs/latest/) and [pyproj](https://pyproj4.github.io/pyproj/stable/) - To reproject data between different coordinate systems.
    
-   [matplotlib](https://matplotlib.org/) and [Basemap](https://matplotlib.org/basemap/stable/) - For plotting.
    

## Create the directory structure

First, we need to set up the directory structure to make the workflow run. The next cell will create the directory called ‘FWI\_workflow’ in the same directory where this notebook is saved. A directory for data and one for results will also be created inside the main workflow directory to store the downloaded data and the final plots.

```python
workflow_dir = 'FWI_workflow'

# Define directories for data and results within the previously defined workflow directory
data_dir = os.path.join(workflow_dir, 'data')
results_dir = os.path.join(workflow_dir, 'results')

# Check if the workflow directory exists, if not, create it along with subdirectories for data and results
if not os.path.exists(workflow_dir):
    os.makedirs(workflow_dir)
    os.makedirs(data_dir)
    os.makedirs(results_dir)
```

## Define the studied area

The cells below allow to download the boundaries of any NUTS2 or NUTS3 region in the EU as a GeoJson file given the region code (in the example ES51 for Catalonia). You can look up the NUTS code for all EU regions [here](https://ec.europa.eu/eurostat/documents/3859598/15193590/KS-GQ-22-010-EN-N.pdf) by simply searching the document for the region name.

The coordinates of the selected regions are extracted and saved in an array. Finally, the geometry of the GeoJson file is saved as a shapefile to be used in the plotting phase.

```python
region = ['ES51'] #Replace the code in [''] with that of your region 
```

```python
#auxiliary function to load region GeoJson file.
def load_nuts_json(json_path):
    # dependencies: json, urllib, geopandas, 
    while True:
        uh = urllib.request.urlopen(json_path)
        data = uh.read()
        break  
    gdf = gpd.GeoDataFrame.from_features(json.loads(data)["features"])
    gdf['Location'] = gdf['CNTR_CODE'] 
    gdf = gdf.set_index('Location')
    #gdf.to_crs(pyproj.CRS.from_epsg(4326), inplace=True)
    return gdf

# load nuts2 spatial data
json_nuts_path = 'https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_10M_2021_4326.geojson'
nuts = load_nuts_json(json_nuts_path)
nuts = nuts.loc[nuts['NUTS_ID'].isin(region)]

#extract coordinates
df = gpd.GeoSeries.get_coordinates(nuts)
coords_user = df.to_numpy()

#save geometry as shapefile
nuts_name = re.sub(r'[^a-zA-Z0-9]', '', str(nuts.iloc[0,4]))
nuts_shape = nuts.geometry.explode(index_parts=True).to_file(f'{data_dir}/{nuts_name}.shp')
```

The code below creates the study area bounding box using the coordinates of the region GeoJson file. The coordinates are then reprojected from the source projection to the climate data projection.

In some cases, it might be needed to expand the selected area through the ‘scale’ parameter to avoid the corners of the region being left out from the data extraction. The units of the ‘scale’ parameter are degrees, so setting scale=1 will increase the extraction area by approximately 100 km. A scale of 0-0.5 should be sufficient to fully cover most regions.

Warning

The larger the scale parameter, the larger the extracted area, the longer the workflow will run for. Thus, the user is invited to have a first run of the workflow with scale=0.5, then increase it if not satisfied with the data coverage of the final map.

```python
# set the scale parameter
scale = 0.5

#defining region bounding box
bbox = [
    np.min(coords_user[:,0])-scale,
    np.min(coords_user[:,1])-scale,
    np.max(coords_user[:,0])+scale,
    np.max(coords_user[:,1])+scale
]

#setting up the projection transformation tool
crs = ccrs.RotatedPole(pole_latitude=39.25, pole_longitude=-162)
transformer = pyproj.Transformer.from_crs('epsg:4326', crs)

# New bbox coordinates matching EURO-CORDEX projection.
RLON_MIN, RLAT_MIN = transformer.transform(bbox[1], bbox[0])
RLON_MAX, RLAT_MAX = transformer.transform(bbox[3], bbox[2])
```

## 1\. Changes in seasonal FWI intensity

### Download the climate datasets

The seasonal Fire Weather Index data is sourced from the [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/datasets/sis-tourism-fire-danger-indicators?tab=overview). The projections are readily accessible to the public through the Climate Data Store (CDS) portal. The EURO-CORDEX data can be downloaded through the CDS API as shown below. It is necessary to specify four parameters for the download: the time period, the emission scenario, the model used for the projections and the “severity” of the projection.

The seasonal FWI represents the mean fire weather index value over the European fire season (June-September). This is calculated as the sum of the daily fire weather index over the European fire season divided by the total number of days within this date range. Seasonal FWI data comes in 5 years timeframes and in this example we selected two of them, 2046-2050 and 2051-2055. For the emission scenario we selected RCP2.6 out of the 4 available in total, with historical, RCP4.5 and RCP8.5 being the other options. We selected the multi-model ensemble mean as the source of the projection as this provides the highest robustness of results. Finally, for the severity of the projections the user can decide between ‘best’, ‘worst’ or ‘mean’ case scenarios, with the latter selected for this example.

To download the data through the API below you will need to register an account on the Copernicus CDS. A complete guide on how to set up the API can be found [here](https://cds.climate.copernicus.eu/how-to-api). Once your API is set-up, run the cell to download the data.

```python
URL = 'https://cds.climate.copernicus.eu/api'
KEY = None  # insert your key or leave None to load from ~/.cdsapirc

c = cdsapi.Client(url=URL, key=KEY)
```

In the cell below, specify the RCP scenario you are interested in. In this example, rcp26 is selected.

```python
#Select the RCP scenario
experiment = ['rcp2_6', 'rcp4_5', 'rcp8_5']
rcp_download = experiment[0]  #experiment[0]=rcp2_6 , experiment[1]=rcp4_5 , experiment[2]='rcp8_5'
rcp = rcp_download.replace("_", "")
```

Run the cell below to download the FWI data.

Important

To select a different severity scenario, replace the ‘multi\_model\_mean\_case’ string in the **product type** specification with either ‘multi\_model\_best\_case’ or ‘multi\_model\_worst\_case’.

Warning

The download could take a few minutes (depending on your internet speed) due to the large dataset to download and the availability of the Copernicus repository. Once it starts, the status bar below the cell will keep you updated on the status of the download.

```python
#Remove previously downloaded data for the same rcp and starting year.
for i in [2046, 2051]:
    pattern = f'{data_dir}/mean-model_{rcp}_fwi-mean-jjas*{i}*.nc'
    for file_path in glob.glob(pattern):
        if os.path.exists(file_path):
            os.remove(file_path)
    
zip_path_cordex = os.path.join(data_dir, 'FWI_cordex_data.zip')

c.retrieve(
    'sis-tourism-fire-danger-indicators',
    {
        'format': 'zip',
        'time_aggregation': 'seasonal_indicators',
        'product_type': 'multi_model_mean_case',
        'variable': 'seasonal_fire_weather_index',
        'experiment': rcp_download,
        'period': [
            '2046_2050', '2051_2055',
        ],
        'version': 'v2_0',
    },
    zip_path_cordex)

#Extract files from zip
with zipfile.ZipFile(zip_path_cordex, 'r') as zObject:
    zObject.extractall(path=data_dir)

#Delete zip file
os.remove(zip_path_cordex)
```

### Explore the data

The downloaded files from CDS have a filename structure that describes the exact dataset contained. The general structure for FWI files is the following:

{model}-{experiment}-fwi-{severity}-{season}-{startyear}-{endyear}-{version}.nc

Load one of the files and explore the content and structure of the dataset. Notice the dimensions, coordinates, data variables, indexes and attributes as well as the description of the spatial reference system in rotated\_pole().

Important

When you download a new dataset, replace the filename in the cell below with the new one.

```python
# Open the netCDF file as a dataset using xarray
dataset_example = xr.open_mfdataset(
    f'{data_dir}/mean-model_{rcp}_fwi-mean-jjas_20460101_20501231_v2.nc', 
    decode_coords='all'
)

# Display said dataset
dataset_example
```

```
<xarray.Dataset> Size: 10MB
Dimensions:        (rlon: 424, rlat: 412, time: 5, bnds: 2)
Coordinates:
  * rlon           (rlon) float64 3kB -28.38 -28.27 -28.16 ... 17.94 18.05 18.16
  * rlat           (rlat) float64 3kB -23.38 -23.27 -23.16 ... 21.62 21.73 21.84
    rotated_pole   |S1 1B ...
    time_bnds      (time, bnds) datetime64[ns] 80B dask.array<chunksize=(5, 2), meta=np.ndarray>
  * time           (time) datetime64[ns] 40B 2045-11-01 ... 2049-11-01
    lon            (rlat, rlon) float64 1MB dask.array<chunksize=(412, 424), meta=np.ndarray>
    lat            (rlat, rlon) float64 1MB dask.array<chunksize=(412, 424), meta=np.ndarray>
Dimensions without coordinates: bnds
Data variables:
    fwi-mean-jjas  (time, rlat, rlon) float64 7MB dask.array<chunksize=(5, 412, 424), meta=np.ndarray>
Attributes: (12/13)
    creation_date:  2021-06-29-T15:24:57Z
    Frequency:      Annual
    institution:    National Observatory of Athens, URL: http://www.noa.gr
    contact:        cgiannak@noa.gr
    title:          fwi-mean-jjas
    references:     van Wagner, C. E., (1987). Development and structure of a...
    ...             ...
    history:        Version: 0.01
    Lineage:        
    Summary:        
    Keywords:       
    License:        
    comment:        None
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   rlon: 424
    -   rlat: 412
    -   time: 5
    -   bnds: 2
    
-   [x] Coordinates: (7)
    
    -   rlon
        
        (rlon)
        
        float64
        
        \-28.38 -28.27 ... 18.05 18.16
        
        [ ] [ ] 
        
        standard\_name :
        
        grid\_longitude
        
        long\_name :
        
        longitude in rotated pole grid
        
        units :
        
        degrees
        
        axis :
        
        X
        
        ```
        array([-28.375, -28.265, -28.155, ...,  17.935,  18.045,  18.155])
        ```
        
    -   rlat
        
        (rlat)
        
        float64
        
        \-23.38 -23.27 ... 21.73 21.84
        
        [ ] [ ] 
        
        standard\_name :
        
        grid\_latitude
        
        long\_name :
        
        latitude in rotated pole grid
        
        units :
        
        degrees
        
        axis :
        
        Y
        
        ```
        array([-23.375, -23.265, -23.155, ...,  21.615,  21.725,  21.835])
        ```
        
    -   rotated\_pole
        
        ()
        
        |S1
        
        ...
        
        [ ] [ ] 
        
        grid\_mapping\_name :
        
        rotated\_latitude\_longitude
        
        grid\_north\_pole\_latitude :
        
        39.25
        
        grid\_north\_pole\_longitude :
        
        \-162.0
        
        ```
        [1 values with dtype=|S1]
        ```
        
    -   time\_bnds
        
        (time, bnds)
        
        datetime64\[ns\]
        
        dask.array<chunksize=(5, 2), meta=np.ndarray>
        
        [ ] [ ] 
        
        short\_name :
        
        time\_bnds
        
        long\_name :
        
        time bounds
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>80 B</td><td>80 B</td></tr><tr><th>Shape</th><td>(5, 2)</td><td>(5, 2)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">datetime64[ns] numpy.ndarray</td></tr></tbody></table></td><td><svg width="98" height="170" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="48" y2="0" style="stroke-width:2"></line><line x1="0" y1="120" x2="48" y2="120" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="120" style="stroke-width:2"></line><line x1="48" y1="0" x2="48" y2="120" style="stroke-width:2"></line><polygon points="0.0,0.0 48.0,0.0 48.0,120.0 0.0,120.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="24.000000" y="140.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">2</text> <text x="68.000000" y="60.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,68.000000,60.000000)">5</text></svg></td></tr></tbody></table>
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        2045-11-01 ... 2049-11-01
        
        [ ] [ ] 
        
        long\_name :
        
        time
        
        standard\_name :
        
        time
        
        ```
        array(['2045-11-01T00:00:00.000000000', '2046-11-01T00:00:00.000000000',
               '2047-11-01T00:00:00.000000000', '2048-11-01T00:00:00.000000000',
               '2049-11-01T00:00:00.000000000'], dtype='datetime64[ns]')
        ```
        
    -   lon
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(412, 424), meta=np.ndarray>
        
        [ ] [ ] 
        
        standard\_name :
        
        longitude
        
        long\_name :
        
        longitude
        
        units :
        
        degrees\_east
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>1.33 MiB</td><td>1.33 MiB</td></tr><tr><th>Shape</th><td>(412, 424)</td><td>(412, 424)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="166" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="116" x2="120" y2="116" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="116" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="116" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,116.60377358490567 0.0,116.60377358490567" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="136.603774" font-size="1.0rem" font-weight="100" text-anchor="middle">424</text> <text x="140.000000" y="58.301887" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(-90,140.000000,58.301887)">412</text></svg></td></tr></tbody></table>
        
    -   lat
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(412, 424), meta=np.ndarray>
        
        [ ] [ ] 
        
        standard\_name :
        
        latitude
        
        long\_name :
        
        latitude
        
        units :
        
        degrees\_north
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>1.33 MiB</td><td>1.33 MiB</td></tr><tr><th>Shape</th><td>(412, 424)</td><td>(412, 424)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="166" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="116" x2="120" y2="116" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="116" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="116" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,116.60377358490567 0.0,116.60377358490567" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="136.603774" font-size="1.0rem" font-weight="100" text-anchor="middle">424</text> <text x="140.000000" y="58.301887" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(-90,140.000000,58.301887)">412</text></svg></td></tr></tbody></table>
        
    
-   [x] Data variables: (1)
    
    -   fwi-mean-jjas
        
        (time, rlat, rlon)
        
        float64
        
        dask.array<chunksize=(5, 412, 424), meta=np.ndarray>
        
        [ ] [ ] 
        
        standard\_name :
        
        fwi-mean-jjas
        
        long\_name :
        
        fwi-mean-jjas
        
        units :
        
        1
        
        cell\_methods :
        
        time:mean
        
        short\_name :
        
        fwi-mean-jjas
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.66 MiB</td><td>6.66 MiB</td></tr><tr><th>Shape</th><td>(5, 412, 424)</td><td>(5, 412, 424)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="195" height="182" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="10" y1="0" x2="25" y2="15" style="stroke-width:2"></line><line x1="10" y1="116" x2="25" y2="132" style="stroke-width:2"></line><line x1="10" y1="0" x2="10" y2="116" style="stroke-width:2"></line><line x1="25" y1="15" x2="25" y2="132" style="stroke-width:2"></line><polygon points="10.0,0.0 25.42315307980575,15.42315307980575 25.42315307980575,132.02692666471143 10.0,116.60377358490567" style="fill:#ECB172A0;stroke-width:0"></polygon><line x1="10" y1="0" x2="130" y2="0" style="stroke-width:2"></line><line x1="25" y1="15" x2="145" y2="15" style="stroke-width:2"></line><line x1="10" y1="0" x2="25" y2="15" style="stroke-width:2"></line><line x1="130" y1="0" x2="145" y2="15" style="stroke-width:2"></line><polygon points="10.0,0.0 130.0,0.0 145.42315307980576,15.42315307980575 25.42315307980575,15.42315307980575" style="fill:#ECB172A0;stroke-width:0"></polygon><line x1="25" y1="15" x2="145" y2="15" style="stroke-width:2"></line><line x1="25" y1="132" x2="145" y2="132" style="stroke-width:2"></line><line x1="25" y1="15" x2="25" y2="132" style="stroke-width:2"></line><line x1="145" y1="15" x2="145" y2="132" style="stroke-width:2"></line><polygon points="25.42315307980575,15.42315307980575 145.42315307980576,15.42315307980575 145.42315307980576,132.02692666471143 25.42315307980575,132.02692666471143" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="85.423153" y="152.026927" font-size="1.0rem" font-weight="100" text-anchor="middle">424</text> <text x="165.423153" y="73.725040" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(-90,165.423153,73.725040)">412</text> <text x="7.711577" y="144.315350" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(45,7.711577,144.315350)">5</text></svg></td></tr></tbody></table>
        
    
-   [ ] Indexes: (3)
    
    -   rlon
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([           -28.375,            -28.265,            -28.155,
                          -28.045,            -27.935,            -27.825,
                          -27.715,            -27.605,            -27.495,
                          -27.385,
               ...
                           17.165,             17.275, 17.384999999999998,
               17.494999999999997, 17.604999999999997, 17.715000000000003,
               17.825000000000003, 17.935000000000002,             18.045,
                           18.155],
              dtype='float64', name='rlon', length=424))
        ```
        
    -   rlat
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([           -23.375,            -23.265,            -23.155,
                          -23.045,            -22.935,            -22.825,
                          -22.715,            -22.605,            -22.495,
                          -22.385,
               ...
                           20.845,             20.955, 21.064999999999998,
               21.174999999999997, 21.285000000000004, 21.395000000000003,
               21.505000000000003, 21.615000000000002,             21.725,
                           21.835],
              dtype='float64', name='rlat', length=412))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['2045-11-01', '2046-11-01', '2047-11-01', '2048-11-01',
                       '2049-11-01'],
                      dtype='datetime64[ns]', name='time', freq=None))
        ```
        
    
-   [ ] Attributes: (13)
    
    creation\_date :
    
    2021-06-29-T15:24:57Z
    
    Frequency :
    
    Annual
    
    institution :
    
    National Observatory of Athens, URL: http://www.noa.gr
    
    contact :
    
    cgiannak@noa.gr
    
    title :
    
    fwi-mean-jjas
    
    references :
    
    van Wagner, C. E., (1987). Development and structure of a Canadian forest fire weather index system, Forestry Tech. Rep. 35, Canadian Forestry Service, Ottawa.
    
    Project :
    
    C3S European Tourism
    
    history :
    
    Version: 0.01
    
    Lineage :
    
    Summary :
    
    Keywords :
    
    License :
    
    comment :
    
    None
    

### Extract the climate data for the studied region

In the cell below the FWI datasets are concatenated (if more than one), then cut for the studied region.

```python
# Auxiliary function to slice each dataset to a particular region with rotated coordinates.
def cut_to_region(ds):
    return ds.sel(rlat=slice(RLAT_MIN, RLAT_MAX), rlon=slice(RLON_MIN, RLON_MAX))
```

```python
# Import the FWI file, concatenate years and cut for the chosen region
ds_FWI = xr.open_mfdataset(
    f'{data_dir}/mean-model_{rcp}_fwi-mean-jjas*.nc',
    combine='nested',
    concat_dim='time',
    decode_coords='all',
    preprocess=cut_to_region
)

# Extract the FWI variable from the imported dataset
FWI = ds_FWI['fwi-mean-jjas']
```

### Plotting the results

The cells below plots the seasonal FWI intensity. The first cell plots the averaged FWI over the selected period, while the second plots the yearly values. The plotting procedure steps are described within each cell. Before the plots, a table is shown to help the user interpreting the FWI results using the fire danger categorization of the European Forest Fire Information System ([EFFIS](https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/fire-danger-forecast#:~:text=The%20Fire%20Weather%20Index%20is,Middle%20East%20and%20North%20Africa.https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/fire-danger-forecast#:~:text=The%20Fire%20Weather%20Index%20is,Middle%20East%20and%20North%20Africa.)). The categorization applied to the FWI values in the table is representative of pan-European conditions and should only be interpreted as a general guideline. High latitude regions are unlikely to experience FWI values above 30, but this does not mean that they are not at risk of wildfire.

<table class="table"><thead><tr class="row-odd"><th class="head"><p>FWI value</p></th><th class="head"><p>Fire Danger Class</p></th></tr></thead><tbody><tr class="row-even"><td><p>&lt; 11.2</p></td><td><p>Low</p></td></tr><tr class="row-odd"><td><p>11.2 - 21.3</p></td><td><p>Moderate</p></td></tr><tr class="row-even"><td><p>21.3 - 38.0</p></td><td><p>High</p></td></tr><tr class="row-odd"><td><p>38.0 - 50.0</p></td><td><p>Very High</p></td></tr><tr class="row-even"><td><p>50.0 - 70.0</p></td><td><p>Extreme</p></td></tr><tr class="row-odd"><td><p>&gt; 70</p></td><td><p>Very Extreme</p></td></tr></tbody></table>

Tip

Use the ‘zoom’ paramerter to set how much you would like the final plot to be zoomed-out from the region boundaries (0=no zoom out,1=100 km). Here a zoom of 0.5 degrees (50 km) is used.

```python
# Plot the seasonal FWI averaged over the selected period
ystart = ds_FWI['time.year'][0].to_numpy()  # Identify the projection start year
yend = ds_FWI['time.year'][-1].to_numpy()  # Identify the projection end year

# Zoom parameter
zoom = 0.5

# Define the longitude and latitude coordinates
lon_plot = ds_FWI['lon'].to_numpy()
lat_plot = ds_FWI['lat'][:].to_numpy()

# Create a figure and an axis with a specific projection
fig, ax = plt.subplots(
    figsize=(10, 8),
    subplot_kw={'projection': ccrs.PlateCarree()})

# Set extent (bounding box with zoom)
ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())

# Add map features
ax.add_feature(cfeature.COASTLINE, linewidth=1)
ax.add_feature(cfeature.BORDERS, linewidth=0.5)

# Plot the data
cf = ax.contourf(lon_plot, lat_plot, FWI.mean(axis=0), transform=ccrs.PlateCarree(), cmap='Reds', zorder=1)
cbar = plt.colorbar(cf, ax=ax, orientation='vertical', pad=0.05)
cbar.set_label('Seasonal Fire Weather Index', fontsize=13)

# Read and plot shapefile for region boundaries
sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
for shape in sf.shapes():
    x = [i[0] for i in shape.points]
    y = [i[1] for i in shape.points]
    ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)

# Add titles
plt.suptitle('FWI ' + str(nuts.iloc[0, 4]), fontweight='bold')  # Title
plt.title(rcp + ' average ' + str(ystart) + '-' + str(yend))

# Adjust layout and save the figure
plt.tight_layout()
plt.savefig(f'{results_dir}/' + str(nuts.iloc[0, 4]) + '_SeasonalFWI.png')  # Save plot
plt.show()
```

![../../../../\_images/16cb351a5164dbb69c7f13fb69dbea6047f8d1daadb1ca7bb48ed9b9dbf7a038.png](https://handbook.climaax.eu/_images/16cb351a5164dbb69c7f13fb69dbea6047f8d1daadb1ca7bb48ed9b9dbf7a038.png)

```python
# Plot the seasonal FWI for every year in the selected period

period=len(ds_FWI['time']) #identify length of studied period in years
zoom=0.5 

#Define the longitude and latitude coordinates
lon_plot=ds_FWI['lon'].to_numpy()
lat_plot=ds_FWI['lat'][:].to_numpy()

#Plot
for i in range(period):
    fig, ax = plt.subplots(
    figsize=(10, 8),
    subplot_kw={'projection': ccrs.PlateCarree()})

    # Set extent (bounding box with zoom)
    ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())

    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=1)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)

    # Plot the data
    cf = ax.contourf(lon_plot, lat_plot, FWI[i], transform=ccrs.PlateCarree(), cmap='Reds', zorder=1)
    cbar = plt.colorbar(cf, ax=ax, orientation='vertical', pad=0.05)
    cbar.set_label('Seasonal Fire Weather Index', fontsize=13)

    # Read and plot shapefile for region boundaries
    sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
    for shape in sf.shapes():
        x = [i[0] for i in shape.points]
        y = [i[1] for i in shape.points]
        ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)

    # Add titles
    plt.suptitle('FWI '+str(nuts.iloc[0,4]),fontweight='bold') #title
    plt.title(rcp+' '+str(FWI[i]['time.year'].to_numpy()))
    
    plt.tight_layout()
    plt.savefig(f'{results_dir}/'+str(nuts.iloc[0,4])+str(FWI[i]['time.year'].to_numpy())+'_SeasonalFWI.png') #save plots in results directory
    plt.show()
```

## 2\. Fire Season Length

To gather information about the fire weather season length we need daily FWI data. As for the seasonal data, daily FWI are downloaded from the [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/cdsapp#!/dataset/sis-tourism-fire-danger-indicators?tab=form). These are available for the historical, RCP2.6, RCP4.5 and RCP8.5 scenarios from a number of global climate models as shown in the table below.

<table class="table"><thead><tr class="row-odd"><th class="head"><p>Global Climate Model</p></th><th class="head"><p>Historical</p></th><th class="head"><p>RCP2.6</p></th><th class="head"><p>RCP4.5</p></th><th class="head"><p>RCP8.5</p></th></tr></thead><tbody><tr class="row-even"><td><p>noresm1_m</p></td><td><p>Yes</p></td><td><p>Yes</p></td><td><p>No</p></td><td><p>Yes</p></td></tr><tr class="row-odd"><td><p>mpi_esm_lr</p></td><td><p>Yes</p></td><td><p>Yes</p></td><td><p>Yes</p></td><td><p>Yes</p></td></tr><tr class="row-even"><td><p>cnrm_cm5</p></td><td><p>Yes</p></td><td><p>No</p></td><td><p>Yes</p></td><td><p>Yes</p></td></tr><tr class="row-odd"><td><p>ec_earth</p></td><td><p>Yes</p></td><td><p>Yes</p></td><td><p>Yes</p></td><td><p>Yes</p></td></tr><tr class="row-even"><td><p>ipsl-cm5a-mr</p></td><td><p>Yes</p></td><td><p>No</p></td><td><p>Yes</p></td><td><p>Yes</p></td></tr><tr class="row-odd"><td><p>hadgem2-es</p></td><td><p>Yes</p></td><td><p>Yes</p></td><td><p>Yes</p></td><td><p>Yes</p></td></tr></tbody></table>

The cell below defines a function that will be used to cut the downloaded files to the selected region extent before saving them on your local machine. The original Europe-wide files are deleted. Saving only the cut files prevents memory issues.

```python
def FWI_daily_extraction(f_path, dir_path):
    temp_path = os.path.join(dir_path, 'extr_temp')
    with zipfile.ZipFile(f_path, 'r') as zObject:
        zObject.extractall(path=temp_path)
        for file in zObject.namelist():
            xr.open_mfdataset(
                f'{temp_path}/{file}',
                decode_coords='all',
                preprocess=cut_to_region
            ).to_netcdf(
                f"{dir_path}/{nuts_name}_{file}"
            )
    shutil.rmtree(temp_path)
```

The cell below downloads FWI data for the **historical period** from all the global climate models available. Data from the historical period are used as the baseline to calculate future changes. Again, the download is performed using the CDS API.

The extraction function is called at the end of the API to process the raw downloaded files and save only the cut ones. The saved files will have the same name of the original but starting with the selected region name.

```python
# Define historical period for download, here all available years are selected.
yrs = np.arange(1985, 2005)
period_h = [str(a) for a in yrs]
```

Warning

We recommend using the longest possible period to increase the robustness of the results even if the download process might be relatively long.

```python
for k in period_h:
    zip_path_cordex_hist = os.path.join(data_dir, f'{k}_FWI_cordex_hist.zip')
    c.retrieve(
        'sis-tourism-fire-danger-indicators',
        {
            'format': 'zip',
            'time_aggregation': 'daily_indicators',
            'product_type': 'single_model',
            'variable': 'daily_fire_weather_index',
            'gcm_model': ['cnrm_cm5','ipsl_cm5a_mr',
                'ec_earth', 'hadgem2_es', 'mpi_esm_lr',
                'noresm1_m',
            ],
            'experiment': 'historical',
            'period': k,
            'version': 'v2_0',
        },
        zip_path_cordex_hist)
    FWI_daily_extraction(zip_path_cordex_hist,data_dir)
    os.remove(zip_path_cordex_hist)
```

The cell below downloads daily FWI data for the **future**. You can **specify the RCP scenario and years** you would like to explore, here RCP2.6 and the period 2050-2060 are selected.

```python
# Select the RCP scenario
experiment = ['rcp2_6', 'rcp4_5', 'rcp8_5']
rcp_download = experiment[2] #experiment[0]=rcp2_6 , experiment[1]=rcp4_5 , experiment[2]='rcp8_5'
rcp = rcp_download.replace("_", "")

# Define the future period, 2021 to 2100 available
period_f = np.arange(2050, 2052)
period_f = [str(a) for a in period_f]
```

```python
# Remove previously downloaded files for the same scenario
pattern = f'{data_dir}/{nuts_name}*eur11_rca4_*{rcp}*_fwi*.nc'
for file_path in glob.glob(pattern):
    if os.path.exists(file_path):
        os.remove(file_path)

# Start download
for h in period_f:
    zip_path_cordex_fut = os.path.join(data_dir, f'{h}_FWI_cordex_fut.zip')
    c.retrieve(
        'sis-tourism-fire-danger-indicators',
        {
            'format': 'zip',
            'time_aggregation': 'daily_indicators',
            'product_type': 'single_model',
            'variable': 'daily_fire_weather_index',
            'gcm_model': ['cnrm_cm5','ipsl_cm5a_mr',
                'ec_earth', 'hadgem2_es', 'mpi_esm_lr',
                'noresm1_m'
            ],
            'experiment': rcp_download, 
            'period': h,
            'version': 'v2_0',
        },
        zip_path_cordex_fut)
    FWI_daily_extraction(zip_path_cordex_fut, data_dir)
    os.remove(zip_path_cordex_fut)
```

### Extraction

The cell below groups the downloaded data by model concatenating the yearly files. First, a list of model names for each scenario, as reported in the file names, is defined to enable the loop.

```python
# List with names of models as appearing in the file names
models = [
    'NCC-NorESM1-M', 'ICHEC-EC-EARTH', 'MOHC-HadGEM2-ES',
    'MPI-M-MPI-ESM-LR', 'CNRM-CERFACS-CNRM-CM5', 'IPSL-IPSL-CM5A-MR'
]

# List changes based on the selected scenario (see Table)
if rcp == 'rcp26':
    models = models[:-2]
elif rcp == 'rcp45':
    models = models[1:]
```

```python
# Loop through the downloaded files, concatenate yearly files from the same model and add them to the list.
hist_arrays = []
for i in models:
    hist_arrays.append(xr.open_mfdataset(
        f'{data_dir}/{nuts_name}*eur11_rca4_*{i}*_historical_fwi-daily-proj*',
        combine='nested',
        concat_dim='time',
        decode_coords='all'
    ))
    
fut_arrays = []
for i in models:
    fut_arrays.append(xr.open_mfdataset(
        f'{data_dir}/{nuts_name}*eur11_rca4_*{i}*_*{rcp}*_fwi-daily-proj*',
        combine='nested',
        concat_dim='time',
        decode_coords='all'
    ))
```

The cell below aligns all the historical and future projections to the same standard calendar with 365 days and adds them to the respective list.

```python
# Align the calendar of models in the historical period
hist = []
for model in hist_arrays:
    hist.append(model.convert_calendar('noleap', align_on='date'))
    
# Align the calendar of models in the future period
fut = []
for model in fut_arrays:
    fut.append(model.convert_calendar('noleap', align_on='date'))
```

### Preliminary data processing

In the cells below, the length of the fire weather season is calculated for every selected year as the sum of the **fire weather days**, which are the days when FWI is higher than a designated **FWI threshold**. The length of the fire weather season is calculated in the historical and in the future periods to quantify the projected future changes.

The user can decide to set their own FWI threshold to define a fire weather day, choosing the most appropriate value for their region based on local knowledge and needs (Table 1). In this example, a FWI value of 30 is used.

Important

You can set your own FWI threshold by modifying the ‘user\_thresh’ variable below with a numeric FWI value. For instance, if you are intersted in assessing the length of the ‘extreme’ fire weather season (Table 1) you could set user\_tresh=50, so that all the days with FWI>50 are counted.

```python
# FUTURE season length
# set user threshold choosing the thresh_hist calculated above or setting a numerical value
user_thresh = 30

# mask days above the threshold and count them in each year after concatenating data from all models
conc_fut = xr.concat(fut, dim='model').load()
mask_fut = conc_fut['fwi-daily-proj'] > user_thresh
count_fut = mask_fut.groupby('time.year').sum(dim='time')

conc_hist = xr.concat(hist, dim='model').load()
mask_hist = conc_hist['fwi-daily-proj'] > user_thresh
count_hist = mask_hist.groupby('time.year').sum(dim='time')
```

### Data manipulation and Plotting

#### Fire weather season length map

The cell below plots the fire weather season length in the historical and future periods at every point in the region. For both periods, “best”,“worst” and “mean” case conditions are presented. The worst and best case scenarios are obtained respectively summing and subtracting the inter-model and inter-annual standard deviation of the fire weather season from the mean. In this way, the user is presented with the range of possible conditions covering 95% of the possible distribution.

```python
# Calculate the inter-model and inter-annual mean
count_fut_m = count_fut.mean(dim=('model','year'))
count_hist_m = count_hist.mean(dim=('model','year'))
```

```python
# Calculate the worst and best case scenarios for the future
worst_fut = count_fut_m + 1.96 * count_fut.std(dim=('model','year'))
best_fut = np.where(
    count_fut_m - 1.96 * count_fut.std(dim=('model','year')) < 0,
    0,
    count_fut_m - 1.96 * count_fut.std(dim=('model','year'))
)
```

```python
# Calculate the worst and best case scenarios for the historical period
worst_hist = count_hist_m + 1.96 * count_hist.std(dim=('model','year'))
best_hist = np.where(
    count_hist_m - 1.96 * count_hist.std(dim=('model','year')) < 0,
    0,
    count_hist_m - 1.96 * count_hist.std(dim=('model','year'))
)
```

The cell below plots two figures, one for the historical and one for the future period, showing the maps for the best worst and mean case scenarios.

```python
# Set plotting parameters
zoom = 0.5 
levels = np.arange(-1, 2)
fut_scens = [best_fut, worst_fut, count_fut_m]
hist_scens = [best_hist, worst_hist, count_hist_m]
scens = ['BEST','WORST','MEAN']

# define the longitude and latitude coordinates
lon_plot = count_hist_m['lon'].to_numpy()
lat_plot = count_hist_m['lat'][:].to_numpy()

#Plot future scenarios

fig = plt.figure(figsize=(9, 16))
for i in np.arange(3):
    ax = fig.add_subplot(3, 1, i + 1, projection=ccrs.PlateCarree())
    ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())
    
    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=1)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    
    # Plot data
    cf = ax.contourf(lon_plot, lat_plot, fut_scens[i], transform=ccrs.PlateCarree(), cmap='Reds')
    cbar = plt.colorbar(cf, ax=ax, orientation='vertical', pad=0.05)
    cbar.set_label('Days with FWI>' + str(np.round(user_thresh, 0)), fontsize=13)
    
    # Overlay additional contours
    ax.contourf(lon_plot, lat_plot, fut_scens[i], colors='w', zorder=1, levels=levels, transform=ccrs.PlateCarree())
    
    # Plot shapefile boundaries
    sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
    for shape in sf.shapes():
        x = [point[0] for point in shape.points]
        y = [point[1] for point in shape.points]
        ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)
    
    plt.title(scens[i])

plt.suptitle(rcp.upper() + ' ' + period_f[0] + '-' + period_f[-1], fontweight='bold')  # Title
plt.tight_layout()
plt.savefig(f'{results_dir}/' + str(nuts.iloc[0, 4]) + '_' + rcp + '_FWI' + str(np.round(user_thresh, 0)) + 'FUT_SPATIAL.png')  # Save plot


# Plot historical scenarios

fig = plt.figure(figsize=(9, 16))
for i in np.arange(3):
    ax = fig.add_subplot(3, 1, i + 1, projection=ccrs.PlateCarree())
    ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())
    
    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=1)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    
    # Plot data
    cf = ax.contourf(lon_plot, lat_plot, hist_scens[i], transform=ccrs.PlateCarree(), cmap='Reds')
    cbar = plt.colorbar(cf, ax=ax, orientation='vertical', pad=0.05)
    cbar.set_label('Days with FWI>' + str(np.round(user_thresh, 0)), fontsize=13)
    
    # Overlay additional contours
    ax.contourf(lon_plot, lat_plot, hist_scens[i], colors='w', zorder=1, levels=levels, transform=ccrs.PlateCarree())
    
    # Plot shapefile boundaries
    sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
    for shape in sf.shapes():
        x = [point[0] for point in shape.points]
        y = [point[1] for point in shape.points]
        ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)
    
    plt.title(scens[i])

plt.suptitle('HISTORICAL', fontweight='bold')  # Title
plt.tight_layout()
plt.savefig(f'{results_dir}/' + str(nuts.iloc[0, 4]) + '_' + rcp + '_FWI' + str(np.round(user_thresh, 0)) + 'HIST_SPATIAL.png')  # Save plot
```

![../../../../\_images/d5e1ae01c66c7aa6a9dda7ffac0d87d1ca50516aa6833978de3a205a11c8de34.png](https://handbook.climaax.eu/_images/d5e1ae01c66c7aa6a9dda7ffac0d87d1ca50516aa6833978de3a205a11c8de34.png) ![../../../../\_images/7eabc7da5013ffbb18103cf13302cd59d4810a8c5cdc7671c0977931c1342f87.png](https://handbook.climaax.eu/_images/7eabc7da5013ffbb18103cf13302cd59d4810a8c5cdc7671c0977931c1342f87.png)

The historical and future maps allow to understand how the fire weather season length might evolve with climate change. Comparing the results across different cases (i.e., best,worst,mean), the user can understand what is the possible range of predicted change. The best and worst case scenarios will often be significantly different from each other and from the mean, mostly deriving from the differences in FWI prediction produced by different climate models. Climate models tend to produce slightly different predictions for raw climate variables, like temperature and solar radiation, but these are amplified when calculating a composite indicators like FWI. This variability in the results should not be considered as lack of accuracy, as all the values falling within the best and worst cases are equally likely to occur. Instead, the user should use these opposite cases as an indication of the most positive and negative (i.e., extreme) conditions that might occur in the region. As with any other climate variable, being aware of the magnitude of the fire weather season length extremes is fundamental to design effective and resilient adaptation measures.

## Conclusions

In this workflow we learned how to use the Fire Weather Index to collect information about the weather-related likelihood of wildfire development. In the first part we used the seasonal FWI to assess the suitability of climate conditions for fire development in the hisotrical record and in a future emission scenario, comparing them to get temporal series and maps showing the effect of climate change on the regional wildfire development risk. In the second part, we used the daily FWI to evaluate the future evolution of the fire weather season, defined as the number of days with FWI higher than the user-defined fire danger threshold. In particular, we used the daily FWI to estimate the range of the fire weather season length across the region in the future and historical scenarios.

The plots produced by this workflow allow the user to get a comprehensive set of information on the weather-related fire danger of their region, including both spatially and temporally distributed results. In addition, the data produced in this workflow will be used as the danger component of the wildfire risk assessment produced by the FWI Risk workflow.

## Contributors

Euro-Mediterranean Center on Climate Change (CMCC), Italy.

Authors of the workflow: Andrea Rivosecchi, Antonio Trabucco

### References

El Garroussi, S., Di Giuseppe, F., Barnard, C., & Wetterhall, F. (2024). Europe faces up to tenfold increase in extreme fires in a warming climate. Npj Climate and Atmospheric Science, 7(1). [https://doi.org/10.1038/s41612-024-00575-8](https://doi.org/10.1038/s41612-024-00575-8)
