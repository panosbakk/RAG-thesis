---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "DROUGHTS"
workflow: "Agricultural drought"
hierarchy: ["DROUGHTS","Agricultural drought","Hazard assessment"]
level: 3
title: "Hazard assessment"
url: "https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/02_agriculture_drought/AGRICULTURE_DROUGHT_Hazard.html"
scraped_at: "2026-11-18T12:07:47.313Z"
code_included: true
---

# Agricultural Drought Hazard Assessment

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [DROUGHTS](https://github.com/CLIMAAX/DROUGHTS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this workflow we will assess the impact of water deficit on crop yields.

The aim is to estimate the potential loss in yield for a given crop in the absence of an artificial irrigation system compensating for precipitation scarcity. This is particularly relevant for semi-arid regions which are increasingly prone to prolonged drought periods making artificial irrigation unfeasible, as well as historically wet regions that have not yet implemented artificial irrigation at large-scale but might experience a significant decline in precipitation rates with future climate change. For more details, please refer to the [description](https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/02_agriculture_drought/AGRICULTURE_Risk_workflow_description.html) document.

[YouTube video player](https://www.youtube-nocookie.com/embed/xes91qOfoNQ?si=UUPhwTUSMF41CvoH)

## Hazard Asssessment methodology

The starting point of the hazard assessment is the calculation of the soil standard evapotranspiration (ET0) using the Penman-Monteith equation described by FAO [(Allen et al., 1998)](https://www.fao.org/3/x0490e/x0490e00.htm). The Penman-Monteith equation allows to calculate the reference evapotranspiration demand (i.e., how much water does a standard plant requires to live) combining thermal radiation and wind data. ET0 does not hold any plant-specific information, but represents the climate-driven evapotranspiration demand for a reference crop.

The standard evapotranspiration is then combined with a series of crop-specific information to derive the crop standard evapotranspiration (ETc). The crop-specific parameters used to calculate ETc vary depending on the [thermal climate zone](https://www.fao.org/publications/card/en/c/2b0a758c-d40d-5706-a80d-32ebd864a57a) considered. Thus, ETc represents the maximum evapotranspiration potential of each crop for a given thermal climate zone. From ETc, it is possible to derive the actual crop evapotranspiration (ETa) using precipitation data to estimate the local water availability for the plant. Hence, ETa represents a fraction of ETc. Using the equations from the FAO I&D 33 paper [(Doorenbos et al., 1979)](https://www.researchgate.net/publication/259842050_FAO_Irrigation_and_Drainage_Paper_33), is then possible to relate the ratio between the rainfed and the maximum evapotranspiration potential to the crop yield loss (%) in rainfed-only conditions.

The hazard assessment can currently be performed for the 14 crops parameterised in the [crop table](https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/02_agriculture_drought/crop_table.html), but this can be modfied to add any crop the user might be interested in. The assessment is performed using climate data averaged inter-annually to show the impact of precipitation scarcity on yield for an average growing season in the selected period.

### Limitations

One limitation of this approach to calculate yield losses derive from the parameterization of the crop-specific indicators. Indeed, the thermal climate zone division is rather coarse and does not allow to accurately capture all sub-regional climate characteristics. As a consequence, the definition of the season start and end days, as well as the length of the growing period might not accurately represent the real conditions in all studied regions. However, the user can overcome these limitations by manually edit the crop table csv file and insert the parameters that best represent the local conditions they want to assess.

Another limitation derives from the use of the Doorenbos et al., (1979) equation to relate water scarcity to yield losses. On one hand, this approach has been widely used in the literature as it is extremely straight-forward but still offers a good estimate of yield reductions. On the other, more sophisticated approaches have now been developed to get more accurate quantification of aridity-related yield losses taking into account additional processes and parameters [(Steduto et al., 2012)](https://www.fao.org/3/i2800e/i2800e00.htm). For the purpose of this workflow, the choice of the Doorenbos method seemed the most approapriate due to its long-standing solidity and computational efficiency. The user is invited to cross-check the results with those produced by more sophisticated softwares like [CropWat](https://www.fao.org/3/i2800e/i2800e.pdf) to assess the robustness of the workflow.

## Load libraries

In this notebook we will use the following Python libraries:

```python
import glob
import json
import os
import re
import urllib
import warnings
import zipfile

import cdsapi
import pooch

import numpy as np
import pandas as pd
import rasterio
import geopandas as gpd
import shapely
import xarray as xr
import shapefile
import pyproj
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
```

Find more info about the libraries used in this workflow here

-   [numpy](https://numpy.org/doc/stable/index.html) - To make calculations and handle data in the form of arrays.
    
-   [pandas](https://pandas.pydata.org/docs/index.html) - To store data in the form of DataFrames.
    
-   [geopandas](https://geopandas.org/en/stable/index.html) - To read georeferenced files as DataFrames.
    
-   [zipfile](https://docs.python.org/3/library/zipfile.html) - To extract files from zipped folders.
    
-   [os](https://docs.python.org/3/library/os.html) and [glob](https://docs.python.org/3/library/glob.html)\- To create directories and work with files
    
-   [pooch](https://www.fatiando.org/pooch/latest/index.html) and [urllib](https://docs.python.org/3/library/urllib.html) - To download data from various repositories.
    
-   [cdsapi](https://pypi.org/project/cdsapi/) - To download data from the Copernicus Climate Data Storage.
    
-   [json](https://docs.python.org/3/library/json.html) - To read GeoJson files.
    
-   [rasterio](https://rasterio.readthedocs.io/en/stable/) - To access and explore geospatial raster data in GeoTIFF format.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - To access data in netCDF4 format.
    
-   [cartopy](https://scitools.org.uk/cartopy/docs/latest/) and [pyproj](https://pyproj4.github.io/pyproj/stable/) - To reproject data between different coordinate systems.
    
-   [matplotlib](https://matplotlib.org/) - For plotting.
    

## Create the directory structure

First, we need to set up the directory structure to make the workflow work. The next cell will create the directory called ‘agriculture\_workflow’ in the same directory where this notebook is saved. A directory for data and one for results will also be created inside the main workflow directory to store the downloaded data and the final plots.

```python
workflow_dir = 'agriculture_workflow'

# Define directories for data and results within the previously defined workflow directory
data_dir = os.path.join(workflow_dir, 'data')
results_dir = os.path.join(workflow_dir, 'results')

# Create workflow directory along with subdirectories for data and results
os.makedirs(workflow_dir, exist_ok=True)
os.makedirs(data_dir, exist_ok=True)
os.makedirs(results_dir, exist_ok=True)
```

## Define the studied area

The cells below allow to download the boundaries of any NUTS2 region in the EU as a GeoJson file given the region code (in this case ES51 for Catalunya). You can look up the NUTS2 code for all EU regions [here](https://ec.europa.eu/eurostat/documents/3859598/15193590/KS-GQ-22-010-EN-N.pdf) by simply searching the document for the region name.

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
json_nuts_path = 'https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_10M_2021_4326_LEVL_2.geojson'
nuts = load_nuts_json(json_nuts_path)
nuts = nuts.loc[nuts['NUTS_ID'].isin(region)]

#extract coordinates
df=gpd.GeoSeries.get_coordinates(nuts)
coords_user=df.to_numpy()

#save geometry as shapefile
nuts_name=re.sub(r'[^a-zA-Z0-9]','',str(nuts.iloc[0,4]))
nuts_shape=nuts.geometry.explode(index_parts=True).to_file(f'{data_dir}/{nuts_name}.shp')
```

The code below creates the study area bounding box using the coordinates of the region GeoJson file. The coordinates are then reprojected from the source projection to the climate data projection.

In some cases, it might be needed to expand the selected area through the ‘scale’ parameter to avoid the corners of the region being left out from the data extraction. The units of the ‘scale’ parameter are degrees, so setting scale=1 will increase the extraction area by approximately 100 km. A scale of 0-0.5 should be sufficient to fully cover most regions.

Warning

The larger the scale parameter, the larger the extracted area, the longer the workflow will run for. Thus, the user is invited to have a first run of the workflow with scale=0.5, then increase it if not satisfied with the data coverage of the final map.

```python
scale = 0.5

# Defining region bounding box (W, S, E, N)
bbox = [
    np.min(coords_user[:,0])-scale,
    np.min(coords_user[:,1])-scale,
    np.max(coords_user[:,0])+scale,
    np.max(coords_user[:,1])+scale
]
```

## Download the climate datasets

Climate data is sourced from the [Copenicus Climate Data Store](https://cds.climate.copernicus.eu/datasets/projections-cordex-domains-single-levels?tab=overview). For this analysis, EURO-CORDEX climate projections for _precipitation flux, maximum temperature, minimum temperature, relative humidity, wind speed_ and _solar downward radiation_ at 12 km spatial resolution and _daily_ temporal resolution have been employed. These projections are readily accessible to the public through the Climate Data Store (CDS) portal. The EURO-CORDEX data can be downloaded through the CDS API reported below.

For this example, we will guide you through downloading multi-year timeframes for each needed variable from the EURO-CORDEX repository. In this example the selected timeframe is 2046-2050 and the emission scenario is RCP2.6. We will also select a specific combination of General Circulation Model (GCM) and Regional Climate model (RCM). To download the data through the API below you will need to register an account on the Copernicus CDS. A complete guide on how to set up the API can be found [here](https://cds.climate.copernicus.eu/how-to-api). Once your API is set-up, **insert your own ‘KEY’** below and run the cell to download the data.

In the cell below, specify the starting and end year, as well as the RCP scenario of the period you are interested in. For simplicity, we suggest to run simulations for 2026-2046 (near future), 2036-2065 (mid-century), or 2071-2090 (end-of-century). Below, an example for the mid-century scenario is displayed.

```python
ystart=2046
yend=2050
rcp_download='rcp_2_6'
rcp='rcp26'
```

Warning

The downloads could take a few minutes (depending on your internet speed) due to the large dataset to download and the availability of the Copernicus repository. Once it starts, the status bar below the cell will keep you updated on the status of the download.

Important

Only some GCM-RCM combinations will allow you to download all the variables needed in this workflow. Extracting all the variables from the same GCM-RCM combination is important for data consistency. In this example we used **mpi\_m\_mpi\_esm\_lr** as the GCM and **smhi\_rca4** as the RCM. The table below shows the 5 GCM-RCM combinations that allow to download all needed variables for all EURO-CORDEX emission scenarios (RCP2.6, RCP4.5 and RCP8.5). Although all climate projections are equally plausible, it is **recommended** to re-run the workflow using data from different models to test the results uncertainty.

<table class="table"><thead><tr class="row-odd"><th class="head"><p>Number</p></th><th class="head"><p>Global Climate Model</p></th><th class="head"><p>Regional Climate Model</p></th></tr></thead><tbody><tr class="row-even"><td><p>0</p></td><td><p>ncc_noresm1_m</p></td><td><p>geric_remo2015</p></td></tr><tr class="row-odd"><td><p>1</p></td><td><p>mpi_m_mpi_esm_lr</p></td><td><p>smhi_rca4</p></td></tr><tr class="row-even"><td><p>2</p></td><td><p>cnrm_cerfacs_cm5</p></td><td><p>knmi_racmo22e</p></td></tr><tr class="row-odd"><td><p>3</p></td><td><p>cnrm_cerfacs_cm5</p></td><td><p>cnrm_aladin63</p></td></tr><tr class="row-even"><td><p>4</p></td><td><p>ncc_noresm1_m</p></td><td><p>smhi_rca4</p></td></tr></tbody></table>

The cell below allows you to select which global-regional models combination you want to use for the assessment. To select the models, insert a number in the square brackets below using the same figure for both the global and regional lists. Numbering starts from 0, so we specified 1 to select mpi\_m\_mpi\_esm\_lr and smhi\_rca4, which are the second elements in the respective lists. **N.B** Use the same number for both lists as the models are already paired.

```python
# List of model names for download and extraction
gcm_names = ['ncc_noresm1_m', 'mpi_m_mpi_esm_lr', 'cnrm_cerfacs_cm5', 'cnrm_cerfacs_cm5', 'ncc_noresm1_m']
rcm_names = ['gerics_remo2015', 'smhi_rca4', 'knmi_racmo22e', 'cnrm_aladin63', 'smhi_rca4']

gcm_extr_list = ['NCC-NorESM1-M', 'MPI-M-MPI-ESM-LR', 'CNRM-CERFACS-CNRM-CM5', 'CNRM-CERFACS-CNRM-CM5', 'NCC-NorESM1-M']
rcm_extr_list = ['GERICS-REMO2015', 'SMHI-RCA4', 'KNMI-RACMO22E','CNRM-ALADIN63', 'SMHI-RCA4']

# Select the global and regional climate model combination you
# want to use (note that Python starts counting at 0):
model_choice = 1

gcm = gcm_names[model_choice]
rcm = rcm_names[model_choice]
gcm_extr = gcm_extr_list[model_choice]
rcm_extr = rcm_extr_list[model_choice]
```

```python
URL = "https://cds.climate.copernicus.eu/api"
KEY = None  # add your key or provide via ~/.cdsapirc
c = cdsapi.Client(url=URL, key=KEY)
```

```python
cordex_variables = [
    '10m_wind_speed', '2m_relative_humidity', 'maximum_2m_temperature_in_the_last_24_hours',
    'mean_precipitation_flux', 'minimum_2m_temperature_in_the_last_24_hours', 'surface_solar_radiation_downwards'
]
for variable in cordex_variables:
    zip_path_cordex = os.path.join(data_dir, f'cordex_data_{variable}_{gcm}_{rcm}.zip')
    c.retrieve(
        'projections-cordex-domains-single-levels',
        {
            'domain': 'europe',
            'experiment': rcp_download,
            'horizontal_resolution': '0_11_degree_x_0_11_degree',
            'temporal_resolution': 'daily_mean',
            'variable': variable,
            'gcm_model': gcm,
            'rcm_model': rcm,
            'ensemble_member': 'r1i1p1',
            'year': [str(y) for y in range(ystart, yend+1, 1)],
            'month': ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12'],
            'area': [bbox[3], bbox[0], bbox[1], bbox[2]],
            'format': 'zip',
        },
        zip_path_cordex)

    with zipfile.ZipFile(zip_path_cordex, 'r') as zObject:
        zObject.extractall(path=data_dir)
    # Optional: remove downloaded zip file
    os.remove(zip_path_cordex)
```

Tip

You can download data for different emission scenarios, as well as start and end years by modifying the **experiment, start\_year** and **end\_year** parameters in the code above.

### Explore the data

The downloaded files from CDS have a filename structure that describes the exact dataset contained. The general structure for daily files is the following:

```none
{variable}-{domain}-{gcm}-{rcp}-{ensemble}-{rcm}-{version}-day-{startyear}-{endyear}
```

Load one of the files and explore the content and structure of the dataset. Notice the dimensions, coordinates, data variables, indexes and attributes as well as the description of the spatial reference system in rotated\_pole().

```python
# Open one of the netCDF files as a dataset using xarray. Check your data folder (data_dir) to see
# which files were downloaded and insert a filename from there.
dataset_precipitation_example = xr.open_mfdataset(
    f'{data_dir}/pr_EUR-11_MPI-M-MPI-ESM-LR_rcp26_r1i1p1_SMHI-RCA4_v1a_day_20460101-20501231.nc',
    decode_coords='all'
)
# Display said dataset
dataset_precipitation_example
```

```
<xarray.Dataset> Size: 9MB
Dimensions:       (time: 1826, rlat: 35, rlon: 34, bnds: 2)
Coordinates:
    rotated_pole  |S1 1B ...
    time_bnds     (time, bnds) datetime64[ns] 29kB dask.array<chunksize=(1, 2), meta=np.ndarray>
    lat           (rlat, rlon) float64 10kB dask.array<chunksize=(35, 34), meta=np.ndarray>
    lon           (rlat, rlon) float64 10kB dask.array<chunksize=(35, 34), meta=np.ndarray>
  * rlat          (rlat) float64 280B -9.625 -9.515 -9.405 ... -5.995 -5.885
  * rlon          (rlon) float64 272B -14.07 -13.96 -13.86 ... -10.55 -10.45
  * time          (time) datetime64[ns] 15kB 2046-01-01T12:00:00 ... 2050-12-...
Dimensions without coordinates: bnds
Data variables:
    pr            (time, rlat, rlon) float32 9MB dask.array<chunksize=(229, 5, 9), meta=np.ndarray>
Attributes: (12/23)
    Conventions:                    CF-1.4
    contact:                        rossby.cordex@smhi.se
    creation_date:                  2017-02-17-T01:34:52Z
    experiment:                     RCP26
    experiment_id:                  rcp26
    driving_experiment:             MPI-M-MPI-ESM-LR, rcp26, r1i1p1
    ...                             ...
    rossby_run_id:                  201622
    rossby_grib_path:               /home/rossby/prod/201622/raw/
    rossby_comment:                 201622: CORDEX Europe 0.11 deg | RCA4 v1a...
    rcm_version_id:                 v1a
    c3s_disclaimer:                 This data has been produced in the contex...
    tracking_id:                    hdl:21.14103/3dcc2803-8bd0-4a29-b9e6-661c...
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   time: 1826
    -   rlat: 35
    -   rlon: 34
    -   bnds: 2
    
-   [x] Coordinates: (7)
    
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
        
        dask.array<chunksize=(1, 2), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>28.53 kiB</td><td>16 B</td></tr><tr><th>Shape</th><td>(1826, 2)</td><td>(1, 2)</td></tr><tr><th>Dask graph</th><td colspan="2">1826 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">datetime64[ns] numpy.ndarray</td></tr></tbody></table></td><td><svg width="75" height="170" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="25" y2="0" style="stroke-width:2"></line><line x1="0" y1="6" x2="25" y2="6"></line><line x1="0" y1="12" x2="25" y2="12"></line><line x1="0" y1="18" x2="25" y2="18"></line><line x1="0" y1="25" x2="25" y2="25"></line><line x1="0" y1="31" x2="25" y2="31"></line><line x1="0" y1="37" x2="25" y2="37"></line><line x1="0" y1="44" x2="25" y2="44"></line><line x1="0" y1="50" x2="25" y2="50"></line><line x1="0" y1="56" x2="25" y2="56"></line><line x1="0" y1="63" x2="25" y2="63"></line><line x1="0" y1="69" x2="25" y2="69"></line><line x1="0" y1="75" x2="25" y2="75"></line><line x1="0" y1="82" x2="25" y2="82"></line><line x1="0" y1="88" x2="25" y2="88"></line><line x1="0" y1="94" x2="25" y2="94"></line><line x1="0" y1="101" x2="25" y2="101"></line><line x1="0" y1="107" x2="25" y2="107"></line><line x1="0" y1="113" x2="25" y2="113"></line><line x1="0" y1="120" x2="25" y2="120" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="120" style="stroke-width:2"></line><line x1="25" y1="0" x2="25" y2="120" style="stroke-width:2"></line><polygon points="0.0,0.0 25.412616514582485,0.0 25.412616514582485,120.0 0.0,120.0" style="fill:#8B4903A0;stroke-width:0"></polygon><text x="12.706308" y="140.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">2</text> <text x="45.412617" y="60.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(-90,45.412617,60.000000)">1826</text></svg></td></tr></tbody></table>
        
    -   lat
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(35, 34), meta=np.ndarray>
        
        [ ] [ ] 
        
        standard\_name :
        
        latitude
        
        long\_name :
        
        latitude
        
        units :
        
        degrees\_north
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>9.30 kiB</td><td>9.30 kiB</td></tr><tr><th>Shape</th><td>(35, 34)</td><td>(35, 34)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="166" height="170" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="116" y2="0" style="stroke-width:2"></line><line x1="0" y1="120" x2="116" y2="120" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="120" style="stroke-width:2"></line><line x1="116" y1="0" x2="116" y2="120" style="stroke-width:2"></line><polygon points="0.0,0.0 116.57142857142858,0.0 116.57142857142858,120.0 0.0,120.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="58.285714" y="140.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">34</text> <text x="136.571429" y="60.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,136.571429,60.000000)">35</text></svg></td></tr></tbody></table>
        
    -   lon
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(35, 34), meta=np.ndarray>
        
        [ ] [ ] 
        
        standard\_name :
        
        longitude
        
        long\_name :
        
        longitude
        
        units :
        
        degrees\_east
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>9.30 kiB</td><td>9.30 kiB</td></tr><tr><th>Shape</th><td>(35, 34)</td><td>(35, 34)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="166" height="170" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="116" y2="0" style="stroke-width:2"></line><line x1="0" y1="120" x2="116" y2="120" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="120" style="stroke-width:2"></line><line x1="116" y1="0" x2="116" y2="120" style="stroke-width:2"></line><polygon points="0.0,0.0 116.57142857142858,0.0 116.57142857142858,120.0 0.0,120.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="58.285714" y="140.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">34</text> <text x="136.571429" y="60.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,136.571429,60.000000)">35</text></svg></td></tr></tbody></table>
        
    -   rlat
        
        (rlat)
        
        float64
        
        \-9.625 -9.515 ... -5.995 -5.885
        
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
        array([-9.625, -9.515, -9.405, -9.295, -9.185, -9.075, -8.965, -8.855, -8.745,
               -8.635, -8.525, -8.415, -8.305, -8.195, -8.085, -7.975, -7.865, -7.755,
               -7.645, -7.535, -7.425, -7.315, -7.205, -7.095, -6.985, -6.875, -6.765,
               -6.655, -6.545, -6.435, -6.325, -6.215, -6.105, -5.995, -5.885])
        ```
        
    -   rlon
        
        (rlon)
        
        float64
        
        \-14.07 -13.96 ... -10.55 -10.45
        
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
        array([-14.075, -13.965, -13.855, -13.745, -13.635, -13.525, -13.415, -13.305,
               -13.195, -13.085, -12.975, -12.865, -12.755, -12.645, -12.535, -12.425,
               -12.315, -12.205, -12.095, -11.985, -11.875, -11.765, -11.655, -11.545,
               -11.435, -11.325, -11.215, -11.105, -10.995, -10.885, -10.775, -10.665,
               -10.555, -10.445])
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        2046-01-01T12:00:00 ... 2050-12-...
        
        [ ] [ ] 
        
        standard\_name :
        
        time
        
        long\_name :
        
        time
        
        axis :
        
        T
        
        ```
        array(['2046-01-01T12:00:00.000000000', '2046-01-02T12:00:00.000000000',
               '2046-01-03T12:00:00.000000000', ..., '2050-12-29T12:00:00.000000000',
               '2050-12-30T12:00:00.000000000', '2050-12-31T12:00:00.000000000'],
              dtype='datetime64[ns]')
        ```
        
    
-   [x] Data variables: (1)
    
    -   pr
        
        (time, rlat, rlon)
        
        float32
        
        dask.array<chunksize=(229, 5, 9), meta=np.ndarray>
        
        [ ] [ ] 
        
        standard\_name :
        
        precipitation\_flux
        
        long\_name :
        
        Precipitation
        
        units :
        
        kg m-2 s-1
        
        cell\_methods :
        
        time: mean
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>8.29 MiB</td><td>40.25 kiB</td></tr><tr><th>Shape</th><td>(1826, 35, 34)</td><td>(229, 5, 9)</td></tr><tr><th>Dask graph</th><td colspan="2">224 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float32 numpy.ndarray</td></tr></tbody></table></td><td><svg width="159" height="149" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="10" y1="0" x2="80" y2="70" style="stroke-width:2"></line><line x1="10" y1="4" x2="80" y2="74"></line><line x1="10" y1="8" x2="80" y2="78"></line><line x1="10" y1="12" x2="80" y2="82"></line><line x1="10" y1="16" x2="80" y2="87"></line><line x1="10" y1="20" x2="80" y2="91"></line><line x1="10" y1="24" x2="80" y2="95"></line><line x1="10" y1="28" x2="80" y2="99" style="stroke-width:2"></line><line x1="10" y1="0" x2="10" y2="28" style="stroke-width:2"></line><line x1="18" y1="8" x2="18" y2="37"></line><line x1="27" y1="17" x2="27" y2="46"></line><line x1="36" y1="26" x2="36" y2="55"></line><line x1="45" y1="35" x2="45" y2="64"></line><line x1="54" y1="44" x2="54" y2="73"></line><line x1="63" y1="53" x2="63" y2="81"></line><line x1="71" y1="61" x2="71" y2="90"></line><line x1="80" y1="70" x2="80" y2="99" style="stroke-width:2"></line><polygon points="10.0,0.0 80.58823529411765,70.58823529411765 80.58823529411765,99.38059704371908 10.0,28.792361749601426" style="fill:#ECB172A0;stroke-width:0"></polygon><line x1="10" y1="0" x2="38" y2="0" style="stroke-width:2"></line><line x1="18" y1="8" x2="47" y2="8"></line><line x1="27" y1="17" x2="56" y2="17"></line><line x1="36" y1="26" x2="65" y2="26"></line><line x1="45" y1="35" x2="74" y2="35"></line><line x1="54" y1="44" x2="82" y2="44"></line><line x1="63" y1="53" x2="91" y2="53"></line><line x1="71" y1="61" x2="100" y2="61"></line><line x1="80" y1="70" x2="109" y2="70" style="stroke-width:2"></line><line x1="10" y1="0" x2="80" y2="70" style="stroke-width:2"></line><line x1="17" y1="0" x2="88" y2="70"></line><line x1="25" y1="0" x2="95" y2="70"></line><line x1="32" y1="0" x2="103" y2="70"></line><line x1="38" y1="0" x2="109" y2="70" style="stroke-width:2"></line><polygon points="10.0,0.0 38.631023811477895,0.0 109.21925910559554,70.58823529411765 80.58823529411765,70.58823529411765" style="fill:#ECB172A0;stroke-width:0"></polygon><line x1="80" y1="70" x2="109" y2="70" style="stroke-width:2"></line><line x1="80" y1="74" x2="109" y2="74"></line><line x1="80" y1="78" x2="109" y2="78"></line><line x1="80" y1="82" x2="109" y2="82"></line><line x1="80" y1="87" x2="109" y2="87"></line><line x1="80" y1="91" x2="109" y2="91"></line><line x1="80" y1="95" x2="109" y2="95"></line><line x1="80" y1="99" x2="109" y2="99" style="stroke-width:2"></line><line x1="80" y1="70" x2="80" y2="99" style="stroke-width:2"></line><line x1="88" y1="70" x2="88" y2="99"></line><line x1="95" y1="70" x2="95" y2="99"></line><line x1="103" y1="70" x2="103" y2="99"></line><line x1="109" y1="70" x2="109" y2="99" style="stroke-width:2"></line><polygon points="80.58823529411765,70.58823529411765 109.21925910559554,70.58823529411765 109.21925910559554,99.38059704371908 80.58823529411765,99.38059704371908" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="94.903747" y="119.380597" font-size="1.0rem" font-weight="100" text-anchor="middle">34</text> <text x="129.219259" y="84.984416" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,129.219259,84.984416)">35</text> <text x="35.294118" y="84.086479" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(45,35.294118,84.086479)">1826</text></svg></td></tr></tbody></table>
        
    
-   [ ] Indexes: (3)
    
    -   rlat
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([            -9.625,             -9.515,             -9.405,
                           -9.295,             -9.185,             -9.075,
                           -8.965,             -8.855,             -8.745,
                           -8.635,             -8.525,             -8.415,
                           -8.305,             -8.195, -8.084999999999999,
                           -7.975,             -7.865, -7.755000000000001,
                           -7.645,             -7.535, -7.425000000000001,
               -7.315000000000001, -7.204999999999998, -7.094999999999999,
               -6.984999999999999,             -6.875, -6.765000000000001,
               -6.655000000000001, -6.544999999999998, -6.434999999999999,
               -6.324999999999999,             -6.215,             -6.105,
               -5.995000000000001, -5.885000000000002],
              dtype='float64', name='rlat'))
        ```
        
    -   rlon
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([            -14.075,             -13.965,             -13.855,
                           -13.745,             -13.635,             -13.525,
                           -13.415,             -13.305,             -13.195,
               -13.084999999999999,             -12.975,             -12.865,
                           -12.755,             -12.645,             -12.535,
                           -12.425, -12.315000000000001, -12.204999999999998,
               -12.094999999999999,             -11.985,             -11.875,
                           -11.765, -11.655000000000001, -11.544999999999998,
               -11.434999999999999,             -11.325,             -11.215,
                           -11.105, -10.995000000000001, -10.885000000000002,
               -10.774999999999999,             -10.665,             -10.555,
                           -10.445],
              dtype='float64', name='rlon'))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['2046-01-01 12:00:00', '2046-01-02 12:00:00',
                       '2046-01-03 12:00:00', '2046-01-04 12:00:00',
                       '2046-01-05 12:00:00', '2046-01-06 12:00:00',
                       '2046-01-07 12:00:00', '2046-01-08 12:00:00',
                       '2046-01-09 12:00:00', '2046-01-10 12:00:00',
                       ...
                       '2050-12-22 12:00:00', '2050-12-23 12:00:00',
                       '2050-12-24 12:00:00', '2050-12-25 12:00:00',
                       '2050-12-26 12:00:00', '2050-12-27 12:00:00',
                       '2050-12-28 12:00:00', '2050-12-29 12:00:00',
                       '2050-12-30 12:00:00', '2050-12-31 12:00:00'],
                      dtype='datetime64[ns]', name='time', length=1826, freq=None))
        ```
        
    
-   [ ] Attributes: (23)
    
    Conventions :
    
    CF-1.4
    
    contact :
    
    rossby.cordex@smhi.se
    
    creation\_date :
    
    2017-02-17-T01:34:52Z
    
    experiment :
    
    RCP26
    
    experiment\_id :
    
    rcp26
    
    driving\_experiment :
    
    MPI-M-MPI-ESM-LR, rcp26, r1i1p1
    
    driving\_model\_id :
    
    MPI-M-MPI-ESM-LR
    
    driving\_model\_ensemble\_member :
    
    r1i1p1
    
    driving\_experiment\_name :
    
    rcp26
    
    frequency :
    
    day
    
    institution :
    
    Swedish Meteorological and Hydrological Institute, Rossby Centre
    
    institute\_id :
    
    SMHI
    
    model\_id :
    
    SMHI-RCA4
    
    project\_id :
    
    CORDEX
    
    CORDEX\_domain :
    
    EUR-11
    
    product :
    
    output
    
    references :
    
    http://www.smhi.se/en/Research/Research-departments/climate-research-rossby-centre
    
    rossby\_run\_id :
    
    201622
    
    rossby\_grib\_path :
    
    /home/rossby/prod/201622/raw/
    
    rossby\_comment :
    
    201622: CORDEX Europe 0.11 deg | RCA4 v1a | MPI-M-MPI-ESM-LR | r1i1p1 | rcp26 | L40
    
    rcm\_version\_id :
    
    v1a
    
    c3s\_disclaimer :
    
    This data has been produced in the context of PRINCIPLE/CORDEX4CDS project as a data provider for the Climate Data Store within the Copernicus Climate Change Service (C3S - https://climate.copernicus.eu/). While abiding by the highest scientific and technical standards, ECMWF cannot warrant that any information provided by the C3S will be entirely free from errors or omissions or that such errors or omissions can or will be rectified entirely. This applies to data from projects that continue to be developed, but are made publicly available for the purpose of feedback and testing. Some data or metadata may have been created or structured in files or formats that are not error-free. ECMWF accepts no responsibility with regard to such problems incurred as a result of using this data (see http://climate.copernicus.eu/disclaimer-privacy for the full disclaimer)
    
    tracking\_id :
    
    hdl:21.14103/3dcc2803-8bd0-4a29-b9e6-661ca9b6e06e
    

### Extract the climate data for the studied region

In the cell below the climate datasets are cut for the studied region. Data is also averaged so that the final datasets are composed of 365 values representing the inter-annual mean of the studied period. Thus, the assessment refers to a ‘typical’ annual growing season in the selected timeframe.

Show code cell source

Hide code cell source

```python
def cut_to_region(ds, crs, bbox=bbox):
    '''Slice a dataset to a particular region'''
    transformer = pyproj.Transformer.from_crs('epsg:4326', crs)
    X_MIN, Y_MIN = transformer.transform(bbox[1], bbox[0])
    X_MAX, Y_MAX = transformer.transform(bbox[3], bbox[2])
    return ds.sel(y=slice(Y_MIN, Y_MAX), x=slice(X_MIN, X_MAX))

def open_and_cut(file_pattern, time_slice=None):
    '''Open files, cut to region and extract time slice'''
    ds = xr.open_mfdataset(file_pattern, decode_coords='all')

    # Configure the coordinate reference system for the data
    if "rlat" in ds.coords and "rlon" in ds.coords:
        ds = ds.rename({'rlon': 'x', 'rlat': 'y'})
        # EURO-CORDEX rotated pole (used by most models)
        crs = ccrs.RotatedPole(
            pole_latitude=39.25,
            pole_longitude=-162
        )
    elif 'Lambert_Conformal' in ds.variables:
        # Make sure coordinates are given in m to match projection convention
        if ds.coords['x'].attrs['units'] == 'km':
            ds['x'] = 1000. * ds['x']
        if ds.coords['y'].attrs['units'] == 'km':
            ds['y'] = 1000. * ds['y']
        # Lambert conformal conic (used, e.g., by CNRM-ALADIN63)
        crs = ccrs.LambertConformal(
            central_longitude=ds['Lambert_Conformal'].attrs['longitude_of_central_meridian'],
            central_latitude=ds['Lambert_Conformal'].attrs['latitude_of_projection_origin'],
            standard_parallels=(ds['Lambert_Conformal'].attrs['standard_parallel'],),
            false_easting=0.5 * ds['x'].max().values,
            false_northing=0.5 * ds['y'].max().values
        )
    else:
        raise ValueError("Input data coordinates not supported")

    ds = cut_to_region(ds, crs)
    if time_slice is not None:
        ds = ds.sel({'time': time_slice})
    return ds

def doy_mean(ds):
    '''Compute day-of-year average'''
    return ds.convert_calendar('noleap').groupby('time.dayofyear').mean()
```

```python
# The file patterns used below may match files that contain data from outside
# the specified time period. Therefore, cut to the specified period after
# loading to make sure the data that is loaded matches expectations. The default
# time period taken from the data download above. Adapt to your preferences:
time_slice = slice(str(ystart), str(yend))


# Extraction of each variable and averaging across years

# Tmax
ds_tasmax = open_and_cut(f'{data_dir}/tasmax_EUR-11*{gcm_extr}*{rcp}*{rcm_extr}*day*.nc', time_slice)
Tmax = doy_mean(ds_tasmax['tasmax']).to_numpy()-273.15

# Tmin
ds_tasmin = open_and_cut(f'{data_dir}/tasmin_EUR-11*{gcm_extr}*{rcp}*{rcm_extr}*day*.nc', time_slice)
Tmin = doy_mean(ds_tasmin['tasmin']).to_numpy()-273.15

# Precipitation
ds_precipitation = open_and_cut(f'{data_dir}/pr_EUR-11*{gcm_extr}*{rcp}*{rcm_extr}*day*.nc', time_slice)
precipitation = doy_mean(ds_precipitation['pr']).to_numpy()*86400  # conversion from kg/m2/s to mm/day

# Wind speed
ds_ws = open_and_cut(f'{data_dir}/sfcWind_EUR-11*{gcm_extr}*{rcp}*{rcm_extr}*day*.nc', time_slice)
ws = doy_mean(ds_ws['sfcWind']).to_numpy()*(4.87/np.log(67.8*10-5.42))  # conversion from 10m wind speed to 2m wind speed
ws[ws<0] = 0

# Relative humidity
ds_hurs = open_and_cut(f'{data_dir}/hurs_EUR-11*{gcm_extr}*{rcp}*{rcm_extr}*day*.nc', time_slice)
relhum = doy_mean(ds_hurs['hurs']).to_numpy()

# Solar downward surface radiation
ds_rsds = open_and_cut(f'{data_dir}/rsds_EUR-11*{gcm_extr}*{rcp}*{rcm_extr}*day*.nc', time_slice)
rad = doy_mean(ds_rsds['rsds']).to_numpy()*0.0864  # conversion from Watts to MegaJoules
```

## Download the Available Water Capacity, Elevation and Thermal Climate Zones datasets

To calculate the crop evapotranspiration potential (ETc) we need information about the local Available Water Capacity, elevation and thermal climate zone. The cells below show how to download these datasets and extract information for the studied region.

### 1\. Available Water Capacity

The available water capacity (AWC) represents the maximum amount of water the soil can store within a certain depth. In this workflow we are using data for soil depths of 0-200 cm. The data are sourced from [Hengl and Gupta (2019)](https://zenodo.org/records/2629149) and represent the 1950-2017 historical average. The cell below downloads the data as a .tif file (~5 GB size) from the zenodo repository and saves it in the data directory.

```python
url = 'doi:10.5281/zenodo.2629149/sol_available.water.capacity_usda.mm_m_250m_0..200cm_1950..2017_v0.1.tif'
filename = 'sol_available.water.capacity_usda.mm_m_250m_0..200cm_1950..2017_v0.1.tif'

pooch.retrieve(
    url=url,known_hash='md5:07129d7ed5e7d1457677bdedee926b27',fname=filename,
    path=data_dir,downloader=pooch.DOIDownloader())
```

### 2\. Elevation

Elevation data are sourced from the USGS GDTEM 2010 digital elevation model [(Danielson & Gesch, 2011)](https://pubs.usgs.gov/of/2011/1073/). This dataset has relatively coarse resolution compared to more recent DEM, but it is adequate for the resolution of this assessment. The cell below downloads the DEM at 30 arc-second resolution as a .zip folder, then extracts it in the data directory.

```python
url = 'https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/topo/downloads/GMTED/Grid_ZipFiles/mn30_grd.zip'
filename = 'mn30_grd.zip'
pooch.retrieve(
    url=url,fname=filename,
    known_hash=None,
    path=data_dir)
with zipfile.ZipFile(f'{data_dir}/mn30_grd.zip', 'r') as zObject:
    zObject.extractall(path=data_dir)
```

### 3\. Thermal Climate Zones

The thermal climate zones represent a classification of global climates in 8 categories characterised by different annual temperature ranges and rain seasons [(Van Velthuizen et al., 2007)](https://www.fao.org/publications/card/en/c/2b0a758c-d40d-5706-a80d-32ebd864a57a). This classification is helpful for agricultural modelling as crops have different growing calendars and evapotranspirative responses depending on the temperature/precipitation regime. The cell below downloads the thermal climate zones raster from the FAO repository as a .zip folder and extracts it in the data directory.

```python
url = 'https://storage.googleapis.com/fao-maps-catalog-data/uuid/68790fd0-690c-11db-a5a5-000d939bc5d8/resources/Map4_1.zip'
filename = 'Map4_1.zip'
pooch.retrieve(
    url=url,fname=filename,
    known_hash=None,
    path=data_dir)

with zipfile.ZipFile(f'{data_dir}/Map4_1.zip', 'r') as zObject:
    zObject.extractall(path=data_dir)
```

### Extract the AWC, elevation and thermal climate zones data for the studied region

```python
# Select the lon and lat coordinates from one of the climate datasets extracted before and create an array of points
coords_11 = np.hstack([
    ds_tasmax['lon'].to_numpy().reshape((-1, 1)),
    ds_tasmax['lat'].to_numpy().reshape((-1, 1))
])
raster_shape = (Tmax.shape[1], Tmax.shape[2])

# Empty dataframe to store extracted data temporarily
dff = pd.DataFrame() 

# Sample each raster file at the coordinates found above and save the data

# AWC
raster_path = f'{data_dir}/sol_available.water.capacity_usda.mm_m_250m_0..200cm_1950..2017_v0.1.tif'
with rasterio.open(raster_path) as src:
    dff['AWC'] = [x[0] for x in src.sample(coords_11)]
AWC = dff['AWC'].to_numpy(dtype='float64').reshape(raster_shape)
AWC[AWC < 0] = np.nan
AWC = AWC / 2.  # capacity in source data given for 0-2 m, divide by depth to get value as mm/m

# Elevation
raster_path = f'{data_dir}/mn30_grd/w001001.adf'
with rasterio.open(raster_path) as src:
    dff['elev'] = [x[0] for x in src.sample(coords_11)]    
elev = dff['elev'].to_numpy(dtype='float64').reshape(raster_shape)

# Climate zones
raster_path = f'{data_dir}/therm_clim/w001001.adf'
with rasterio.open(raster_path) as src:
    dff['clim'] = [x[0] for x in src.sample(coords_11)]

# Determine most common value as replacement value for climate zone errors
dff.loc[dff['clim'] < 0, 'clim'] = np.nan
dff_clim_mode = dff['clim'].mode(dropna=True)
assert not dff_clim_mode.empty

climate_zone = (
    dff['clim']
    .fillna(dff_clim_mode[0])
    .to_numpy(dtype='float64')
    .reshape(raster_shape)
)
```

### Explore the data

Now that we have extracted the data, you can simply call the AWC, elev and climate\_zone variables to visualise them. All variables are stored as a [numpy array](https://numpy.org/doc/stable/user/absolute_beginners.html) and have the same shape (i.e., lon x lat dimension) of the climate datasets.  
To see the shape of the extracted files:

```python
elev.shape 
```

```myst-ansi
(24, 34)
```

This tells us that in this case, the extracted area for Catalunya is formed by a lon-lat grid of 24x34 12.5 km pixels.

## Import crop-specific information

Crop specific paramters needed for the hazard assessment are imported from the [crop table](https://handbook.climaax.eu/_downloads/f44abd95c0b604d35f117bc6b8b422c8/crop_table.csv). The cell below reads the crop table file and prints it.

Tip

A complete description of the crop table is available [here](https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/02_agriculture_drought/crop_table.html).

```python
crop_table = pd.read_csv('crop_table.csv', index_col=["Crop", "Clim"])
crop_table
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th></th><th>FAO_Code</th><th>Kc_in</th><th>Kc_mid</th><th>Kc_end</th><th>lgp_f1</th><th>lgp_f2</th><th>lgp_f3</th><th>lgp_f4</th><th>Season start</th><th>Season End</th><th>RD1</th><th>RD2</th><th>DF</th><th>Type</th><th>Ky</th></tr><tr><th>Crop</th><th>Clim</th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th rowspan="5" valign="top">wheat</th><th>2</th><td>111</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.125000</td><td>0.208333</td><td>0.416667</td><td>0.250000</td><td>135.00</td><td>255.00</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.00</td></tr><tr><th>3</th><td>111</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.111111</td><td>0.333333</td><td>0.388889</td><td>0.166667</td><td>319.00</td><td>134.00</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.00</td></tr><tr><th>4</th><td>111</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.477612</td><td>0.223881</td><td>0.223881</td><td>0.074627</td><td>289.00</td><td>259.00</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.00</td></tr><tr><th>5</th><td>111</td><td>0.7</td><td>1.15</td><td>0.30</td><td>0.111111</td><td>0.333333</td><td>0.388889</td><td>0.166667</td><td>336.00</td><td>151.00</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.00</td></tr><tr><th>7</th><td>111</td><td>0.4</td><td>1.15</td><td>0.30</td><td>0.477612</td><td>0.223881</td><td>0.223881</td><td>0.074627</td><td>320.00</td><td>290.00</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.00</td></tr><tr><th>...</th><th>...</th><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td><td>...</td></tr><tr><th rowspan="5" valign="top">other_veg</th><th>3</th><td>463</td><td>0.7</td><td>1.05</td><td>0.95</td><td>0.700000</td><td>1.050000</td><td>0.950000</td><td>0.700000</td><td>1.05</td><td>0.95</td><td>0.2</td><td>0.50</td><td>0.40</td><td>1</td><td>0.95</td></tr><tr><th>4</th><td>463</td><td>0.7</td><td>1.05</td><td>0.95</td><td>0.700000</td><td>1.050000</td><td>0.950000</td><td>0.700000</td><td>1.05</td><td>0.95</td><td>0.2</td><td>0.50</td><td>0.40</td><td>1</td><td>0.95</td></tr><tr><th>5</th><td>463</td><td>0.7</td><td>1.05</td><td>0.95</td><td>0.700000</td><td>1.050000</td><td>0.950000</td><td>0.700000</td><td>1.05</td><td>0.95</td><td>0.2</td><td>0.50</td><td>0.40</td><td>1</td><td>0.95</td></tr><tr><th>7</th><td>463</td><td>0.7</td><td>1.05</td><td>0.95</td><td>0.700000</td><td>1.050000</td><td>0.950000</td><td>0.700000</td><td>1.05</td><td>0.95</td><td>0.2</td><td>0.50</td><td>0.40</td><td>1</td><td>0.95</td></tr><tr><th>8</th><td>463</td><td>0.7</td><td>1.05</td><td>0.95</td><td>0.700000</td><td>1.050000</td><td>0.950000</td><td>0.700000</td><td>1.05</td><td>0.95</td><td>0.2</td><td>0.50</td><td>0.40</td><td>1</td><td>0.95</td></tr></tbody></table>

114 rows × 15 columns

The resulting table is a [DataFrame](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html) that you can explore using the column keys. For instance, to check information for all available crops in the temperate oceanic climate zone (4) you can use:

```python
crop_table.loc[(slice(None), 4),:]
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th></th><th>FAO_Code</th><th>Kc_in</th><th>Kc_mid</th><th>Kc_end</th><th>lgp_f1</th><th>lgp_f2</th><th>lgp_f3</th><th>lgp_f4</th><th>Season start</th><th>Season End</th><th>RD1</th><th>RD2</th><th>DF</th><th>Type</th><th>Ky</th></tr><tr><th>Crop</th><th>Clim</th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>wheat</th><th>4</th><td>111</td><td>0.70</td><td>1.15</td><td>0.30</td><td>0.477612</td><td>0.223881</td><td>0.223881</td><td>0.074627</td><td>289.00</td><td>259.00</td><td>0.2</td><td>1.25</td><td>0.55</td><td>1</td><td>1.00</td></tr><tr><th>maize</th><th>4</th><td>113</td><td>0.30</td><td>1.20</td><td>0.50</td><td>0.200000</td><td>0.200000</td><td>0.266667</td><td>0.333333</td><td>106.00</td><td>256.00</td><td>0.2</td><td>1.00</td><td>0.55</td><td>1</td><td>1.50</td></tr><tr><th>rice</th><th>4</th><td>112</td><td>1.05</td><td>1.20</td><td>0.90</td><td>0.200000</td><td>0.200000</td><td>0.400000</td><td>0.200000</td><td>122.00</td><td>302.00</td><td>0.2</td><td>0.50</td><td>0.20</td><td>1</td><td>1.35</td></tr><tr><th>barley</th><th>4</th><td>114</td><td>0.30</td><td>1.15</td><td>0.25</td><td>0.477612</td><td>0.223881</td><td>0.223881</td><td>0.074627</td><td>289.00</td><td>259.00</td><td>0.2</td><td>1.00</td><td>0.55</td><td>1</td><td>1.00</td></tr><tr><th>sorghum</th><th>4</th><td>152</td><td>0.30</td><td>1.00</td><td>0.55</td><td>0.160000</td><td>0.280000</td><td>0.320000</td><td>0.240000</td><td>92.00</td><td>217.00</td><td>0.2</td><td>1.00</td><td>0.55</td><td>1</td><td>0.90</td></tr><tr><th>soybean</th><th>4</th><td>202</td><td>0.40</td><td>1.15</td><td>0.50</td><td>0.133333</td><td>0.166667</td><td>0.500000</td><td>0.200000</td><td>122.00</td><td>272.00</td><td>0.2</td><td>0.60</td><td>0.50</td><td>1</td><td>0.85</td></tr><tr><th>sunflower</th><th>4</th><td>204</td><td>0.35</td><td>1.15</td><td>0.35</td><td>0.192308</td><td>0.269231</td><td>0.346154</td><td>0.192308</td><td>122.00</td><td>252.00</td><td>0.2</td><td>0.80</td><td>0.45</td><td>1</td><td>0.95</td></tr><tr><th>potato</th><th>4</th><td>121</td><td>0.50</td><td>1.15</td><td>0.75</td><td>0.206897</td><td>0.241379</td><td>0.344828</td><td>0.206897</td><td>92.00</td><td>237.00</td><td>0.2</td><td>0.40</td><td>0.35</td><td>1</td><td>1.10</td></tr><tr><th>sugar_beet</th><th>4</th><td>157</td><td>0.35</td><td>1.20</td><td>0.70</td><td>0.277778</td><td>0.222222</td><td>0.277778</td><td>0.222222</td><td>136.00</td><td>331.00</td><td>0.2</td><td>1.00</td><td>0.55</td><td>1</td><td>0.90</td></tr><tr><th>beans</th><th>4</th><td>176</td><td>0.40</td><td>1.15</td><td>0.35</td><td>0.250000</td><td>0.250000</td><td>0.300000</td><td>0.200000</td><td>166.00</td><td>266.00</td><td>0.2</td><td>0.80</td><td>0.45</td><td>1</td><td>1.15</td></tr><tr><th>rapeseed</th><th>4</th><td>270</td><td>0.35</td><td>1.15</td><td>0.35</td><td>0.200000</td><td>0.400000</td><td>0.200000</td><td>0.200000</td><td>122.00</td><td>302.00</td><td>0.2</td><td>1.00</td><td>0.60</td><td>1</td><td>1.00</td></tr><tr><th>chickpea</th><th>4</th><td>191</td><td>1.00</td><td>0.35</td><td>0.40</td><td>0.318182</td><td>0.227273</td><td>0.272727</td><td>0.181818</td><td>105.00</td><td>215.00</td><td>0.2</td><td>0.80</td><td>0.50</td><td>1</td><td>0.60</td></tr><tr><th>lentil</th><th>4</th><td>201</td><td>0.40</td><td>1.10</td><td>0.30</td><td>0.133333</td><td>0.200000</td><td>0.400000</td><td>0.266667</td><td>121.00</td><td>271.00</td><td>0.2</td><td>0.70</td><td>0.50</td><td>1</td><td>1.00</td></tr><tr><th>sweet_potato</th><th>4</th><td>122</td><td>0.50</td><td>1.15</td><td>0.65</td><td>0.133333</td><td>0.200000</td><td>0.400000</td><td>0.266667</td><td>121.00</td><td>271.00</td><td>0.2</td><td>1.25</td><td>0.65</td><td>1</td><td>1.00</td></tr><tr><th>tem_fruits</th><th>4</th><td>619</td><td>0.55</td><td>0.90</td><td>0.65</td><td>0.164384</td><td>2.571429</td><td>0.328767</td><td>0.260274</td><td>15.00</td><td>14.00</td><td>1.5</td><td>1.50</td><td>0.50</td><td>2</td><td>1.20</td></tr><tr><th>citrus</th><th>4</th><td>512</td><td>0.70</td><td>0.65</td><td>0.70</td><td>0.164384</td><td>2.571429</td><td>0.328767</td><td>0.260274</td><td>15.00</td><td>14.00</td><td>1.5</td><td>1.50</td><td>0.50</td><td>2</td><td>0.95</td></tr><tr><th>tomato</th><th>4</th><td>388</td><td>0.60</td><td>1.15</td><td>0.80</td><td>0.225806</td><td>0.258065</td><td>0.322581</td><td>0.193548</td><td>120.00</td><td>275.00</td><td>0.2</td><td>1.10</td><td>0.40</td><td>1</td><td>1.05</td></tr><tr><th>vegetables (solanaceae and cucurbitaceae)</th><th>4</th><td>463</td><td>0.70</td><td>1.05</td><td>0.95</td><td>0.259259</td><td>0.333333</td><td>0.296296</td><td>0.111111</td><td>120.00</td><td>255.00</td><td>0.2</td><td>1.20</td><td>0.45</td><td>1</td><td>1.10</td></tr><tr><th>other_veg</th><th>4</th><td>463</td><td>0.70</td><td>1.05</td><td>0.95</td><td>0.700000</td><td>1.050000</td><td>0.950000</td><td>0.700000</td><td>1.05</td><td>0.95</td><td>0.2</td><td>0.50</td><td>0.40</td><td>1</td><td>0.95</td></tr></tbody></table>

## Hazard calculation

Now that we have imported all the data we needed, we can start with the hazard quantification. First, you will have to select the crops you want to assess. In this example we are using wheat and maize.

```python
# Select crops to study
crop_list = ['maize', 'wheat']
```

Warning

Write the crop names inside the crop\_list exactly how they are written in the crop table.

Important

You can select as many crops as you want, but the **more** the **longer** the workflow will take to complete.

The cell below creates empty arrays to be filled with the outputs of the calculations. Some of them are only required for debugging and validation purposes, but advanced users might want to explore them.

The fundamental parameters are:

-   irrigation requirements:
    
    -   `Irr_req_plant`: the difference between the standard evapotranspiration potential (ETc) and the actual value the plant reaches based on water availability (ETa).
        
    -   `Irr_req_soil`: how much water is missing from the soil to reach RAW, meaning how much water is missing for plants to not experience water stress.
        
-   actual evapotranspiration in rainfed conditions (`ETa_rf`)
    
-   actual evapotranspiration in irrigated conditions (`ETa_irr`)
    
-   percentage yield reduction (`yield_loss_perc`)
    

The validation pameters are:

-   the daily crop coefficient (`kc_daily`), used to relate the crop growing stage to the water demand
    
-   the daily water stress coefficient (`ks_daily`), expressing the percentage reduction in evapotranspiration due to water shortage
    
-   the daily water deficit due to precipitation shortage (`deficit_meteo_daily`)
    
-   the daily rooting depth of the studied crops (`daily_rooting_depth_all`)
    
-   the effective precipitation (`prec_eff_daily`), representing the amount of rainfall reaching the crop roots
    
-   the daily standard evapotranspiration potential (`ET0_daily`).
    

```python
# Create empty arrays for different parameters
nlat = Tmax.shape[-2]
nlon = Tmax.shape[-1]
out_shape = (nlat, nlon, len(crop_list), 365)

# Fundamental
Irr_req_plant = np.zeros(out_shape)
Irr_req_soil = np.zeros(out_shape)
soil_moisture_daily = np.zeros(out_shape)
ETa_rf = np.zeros(out_shape)
ETa_irr = np.zeros(out_shape)
yield_loss_perc = np.zeros(out_shape[:-1])

# Validation
kc_daily = np.zeros(out_shape)
ks_daily = np.zeros(out_shape)
deficit_meteo_daily = np.zeros(out_shape)
daily_rooting_depth_all = np.zeros(out_shape)
prec_eff_daily = np.zeros(out_shape)
ET0_daily = np.zeros(out_shape)
```

### Reference soil evapotranspiration potential (ET0)

The cell below defines an auxiliary function to compute the daily reference evaportanspiration potential (ET0) in every grid-cell of the selected region following the FAO56 methodology [(Allen et al., 1998)](https://www.fao.org/3/x0490e/x0490e00.htm). The user is referred to [Zotarelli et al. (2009)](https://scholar.google.com/scholar?cluster=4622282049491415020) for a synthetic, step-by-step guide on how the calculation is performed.

```python
def saturation_pressure(T):
    """Saturation vapour pressure of water in kPa (Tetens equation)"""
    return 0.6108 * np.exp((17.27 * T) / (T + 237.3))  # T in °C

def FAO_56_ET0(Tmax, Tmin, relhum, ws, lat_radians, elev, rad, albedo_crop, day):
    # Estimate mean daily temperature
    Tmean = 0.5 * (Tmin + Tmax)
    # Wind component
    es = 0.5 * (saturation_pressure(Tmax) + saturation_pressure(Tmin))  # mean sat vapour pressure
    ea = relhum / 100 * es  # rel_hum as fraction
    P_barometrica = 101.3 * ((293 - 0.0065 * elev) / 293)**5.26  # Psychrometric constant, [kPa C-1]
    gamma = (P_barometrica * 0.001013) / (0.622 * 2.45)
    Delta = 4098 * (0.6108 * np.exp((17.27 * Tmean) / (Tmean + 237.3))) / ((Tmean + 237.3)**2)  # Slope of Saturation Vapor Pressure [kPa C-1]
    DT = Delta / (Delta + gamma * (1 + 0.34 * ws))
    PT = gamma / (Delta + gamma * (1 + 0.34 * ws))
    TT = (900 / (Tmean + 273.15)) * ws
    
    # Thermal radiation component
    dist_sun = 1 + 0.033 * np.cos(2 * np.pi / 365 * day)
    sol_decl = 0.409 * np.sin(0.0172 * day - 1.39)
    suns_angle = np.arccos(-np.tan(lat_radians) * np.tan(sol_decl))
    Ra = 37.6 * dist_sun * (
        suns_angle * np.sin(lat_radians) * np.sin(sol_decl)
        + np.cos(lat_radians) * np.cos(sol_decl) * np.sin(suns_angle)
    )
    Rs0 = (0.75 + 2.0e-5 * elev) * Ra
    Rnet = (rad * (1 - albedo_crop)) - (
        4.903e-9
        * 0.5 * ((Tmax + 273.15)**4 + (Tmin + 273.15)**4)
        * (0.34 - 0.14 * np.sqrt(ea))
        * (1.35 * np.where(rad / Rs0 <= 1, rad / Rs0, 1) - 0.35)
    )

    # Standard evapotranspiration potential
    return (0.408 * Rnet * DT) + (PT * TT * (es - ea))

def growing_period_mask(days, start, end):
    if end >= start:
        return (start <= days) & (days <= end)
    else:
        return (days <= end) | (start <= days)
```

### Yield percentage reduction

First we need to create a dataframe to store the yield loss results. This will contain information about the grid cell coordinates, the selected RCP scenario and the start and end years of the studied period. This dataframe will be saved as a .csv spreadsheet for you to explore and to serve as input for the risk assessment workflow.

```python
# Create dataframe where results will be stored
yield_file = pd.DataFrame(columns=[
    'rcp', 'start_year', 'end_year', 'lat', 'lon', *crop_list
])
yield_file['lon'] = np.round(coords_11[:,0], decimals=3)
yield_file['lat'] = np.round(coords_11[:,1], decimals=3)

yield_file['rcp'] = ds_tasmax.attrs['experiment_id']
yield_file['start_year'] = ds_tasmax['time.year'][0].to_numpy()
yield_file['end_year'] = ds_tasmax['time.year'][-1].to_numpy()
```

The next cell below combines the ET0 calculation results with the precipitation data and the crop specific parameters to compute the percentage yield loss from irrigation deficit. The main calculation steps are described within the cell.

```python
# CONSTANTS NEEDED FOR ET0 CALCULATION
albedo_crop = 0.23

lat_radians = np.deg2rad(coords_11[:,1]).reshape((nlat, nlon))
days_of_year = np.arange(365)

for i, crop in enumerate(crop_list):

    initial_SM = AWC

    for lat in range(nlat):
        for lon in range(nlon):
            row = crop_table.loc[(crop, climate_zone[lat,lon])]

            s = row.loc['Season start']
            h = row.loc['Season End']

            # Growing period phases logic
            #       L1     L2     L3     L4       length
            # ---|------|------|------|------|--- time
            #    0     L1     L12    L123   LGP   relative
            #    s                           h    absolute
            LGP = h - s + (1 if s < h else 366)
            L1 = round(LGP * row.loc['lgp_f1'])
            L2 = round(LGP * row.loc['lgp_f2'])
            L3 = round(LGP * row.loc['lgp_f3'])
            L12 = L1 + L2
            L123 = L12 + L3
            L4 = LGP - L123

            kc_in = row.loc['Kc_in']
            kc_mid = row.loc['Kc_mid']
            kc_end = row.loc['Kc_end']

            RD = row.loc[['RD1', 'RD2']].values
            soil_moisture = initial_SM[lat,lon]

            for day in days_of_year:
                day_rel = (day - s) % 365

                # 1. Calculation of ET0
                ET0 = FAO_56_ET0(
                    Tmax[day,lat,lon], Tmin[day,lat,lon], relhum[day,lat,lon],
                    ws[day,lat,lon], lat_radians[lat,lon], elev[lat,lon],
                    rad[day,lat,lon], albedo_crop, day
                )
                ET0_daily[lat,lon,i,day] = ET0

                # 2. Determine daily rooting depth based on crop type and stage
                if row.loc['Type'] == 1: # Annual
                    if day_rel < 0:
                        daily_rooting_depth = RD[0]
                    elif day_rel < L12 - 1:
                        daily_rooting_depth = (RD[1] - RD[0]) / L12 * (day_rel + 1) + RD[0]
                    elif day_rel < LGP:
                        daily_rooting_depth = RD[1]
                    else:
                        daily_rooting_depth = RD[0]
                else: # Perennial
                    daily_rooting_depth = RD[1]

                daily_rooting_depth_all[lat,lon,i,day] = daily_rooting_depth

                # 3. Calculation of TAW and RAW
                awc_value = AWC[lat,lon]
                TAW = awc_value * daily_rooting_depth
                RAW = TAW * row.loc['DF']

                # 4. EFFECTIVE PRECIPITATION (P_eff)
                # Calculate current depletion: how much water is missing from the soil total capacity
                #Can range from 0 to AWC
                current_depletion = max(0, (AWC[lat,lon] - soil_moisture) * daily_rooting_depth)
                
                # effective precipitation = precip that makes it into the soil
                #can range from 0 (if current_depletion = 0) to precipitation (if current_depletion > precip)
                prec_eff = min(precipitation[day,lat,lon],  current_depletion)
                prec_eff_daily[lat,lon,i,day] = prec_eff

                # 5. METEOROLOGICAL DEFICIT 
                # The deficit before crop water use
                deficit_meteo = max(0, current_depletion - prec_eff)
                deficit_meteo_daily[lat,lon,i,day] = deficit_meteo

                # 6. Crop Coefficient (Kc)
                if day_rel < 0:
                    kc = kc_in
                elif day_rel < L1 - 1:
                    kc = kc_in
                elif day_rel < L12 - 1:
                    kc = kc_in + ((day_rel - L1 + 1) / L2) * (kc_mid - kc_in)
                elif day_rel < L123 - 1:
                    kc = kc_mid
                elif day_rel < LGP:
                    kc = kc_mid + ((day_rel - L123 + 1) / L4) * (kc_end - kc_mid)
                else:
                    kc = kc_in

                kc_daily[lat,lon,i,day] = kc

                # 7. Water-stress coefficient (Ks)
                # Ks = 1 if deficit < RAW; else it reduces linearly until TAW
                if deficit_meteo <= RAW:
                    ks = 1
                elif deficit_meteo < TAW:
                    ks = (TAW - deficit_meteo) / (TAW - RAW)
                else:
                    ks = 0

                ks_daily[lat,lon,i,day] = ks

                # 8. ETc and ETa calculation
                ETc = ET0 * kc
                ETa = ETc * ks
                ETa_rf[lat,lon,i,day] = ETa
                ETa_irr[lat,lon,i,day] = ETc

                # 9. FINAL DEFICIT (Update depletion after daily ET loss)
                deficit_final = np.clip(deficit_meteo + ETa, 0, TAW)

                # 10. Irrigation requirements
                Irr_req_plant[lat,lon,i,day] = max(0, ETc - ETa) #water plant is missing to reach ETc
                Irr_req_soil[lat,lon,i,day] = max(0, deficit_final - RAW) #water missing from the soil to keep level above RAW

                # 11. Update Soil Moisture for the next day
                soil_moisture = AWC[lat,lon] - (deficit_final / daily_rooting_depth)
                soil_moisture_daily[lat,lon,i,day] = soil_moisture

            # Post-processing: Masking and Yield Loss
            mask = ~growing_period_mask(days_of_year, s, h) | np.isnan(AWC[lat,lon])
            ETa_rf[lat,lon,i,mask] = np.nan
            ETa_irr[lat,lon,i,mask] = np.nan

            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', r'Mean of empty slice')
                annual_ETa_rf = np.nanmean(ETa_rf[lat,lon,i,:])
                annual_ETa_irr = np.nanmean(ETa_irr[lat,lon,i,:])

            yield_loss = row.loc['Ky'] * (1 - annual_ETa_rf / annual_ETa_irr)
            yield_loss_perc[lat,lon,i] = 100. * np.clip(yield_loss, a_min=0., a_max=1.)

    yield_file[crop] = yield_loss_perc[:,:,i].flatten()
```

## Data export

Define labels for output metadata:

```python
label_period = f'{ystart}-{yend}'
label_model = f'{gcm}-{rcm}'
label_nuts_id = nuts.iloc[0]['NUTS_ID']
label_nuts_name = nuts.iloc[0]['NUTS_NAME']
```

### Output from the yield loss calculation

```python
# Export values in numpy format for use in the risk assessment
np.save(
    os.path.join(results_dir, f'{label_nuts_name}_yield_loss_NUMPY'),
    yield_loss_perc
)

# Export table of values in CSV format
yield_file.to_csv(
    os.path.join(results_dir, f'{label_nuts_name}_yield_loss_SPREADSHEET.csv'),
    index=False
)
```

**Optional**: export only table rows located inside the selected area of interest.

Show code cell source

Hide code cell source

```python
def point_in_shape(row):
    gridpoint = shapely.Point([row['lon'], row['lat']])
    return nuts.contains_properly(gridpoint).any()

# Determine which grid points are located inside the specified area of interest
mask = yield_file.apply(point_in_shape, axis=1)

# Export clipped table in CSV format
yield_file[mask].to_csv(
    os.path.join(results_dir, f'{label_nuts_name}_yield_loss_SPREADSHEET_clipped.csv'),
    index=False
)
```

### Hazard indicators for all selected crops

Merge computed outputs and export in NetCDF format.

Show code cell source

Hide code cell source

```python
# Data aggregation
cumulative_precipitation = np.sum(precipitation, axis=0)
cumulative_ET0 = np.sum(np.average(ET0_daily, axis=2), axis=2)

# Create a single dataset with all exported fields
ds_all = xr.Dataset(
    data_vars={
        'AWC': xr.DataArray(AWC, dims=('y', 'x'), attrs={
            'description': 'soil available water capacity'
        }),
        'precip': xr.DataArray(cumulative_precipitation, dims=('y', 'x'), attrs={
            'description': 'annual mean cumulate precipitation'
        }),
        'ET0': xr.DataArray(cumulative_ET0, dims=('y', 'x'), attrs={
            'description': 'cumulative standard evapotranspiration through the growing season'
        }),
        # Move crop dimension to first position so spatial fields are compact
        'yield_loss': xr.DataArray(np.moveaxis(yield_loss_perc, 2, 0), dims=('crop', 'y', 'x'), attrs={
            'description': 'yield loss from precipitation deficit'
        })
    },
    coords={
        'lon': ds_tasmax.coords['lon'],
        'lat': ds_tasmax.coords['lat'],
        'crop': crop_list,
        'period': [label_period],
        'scenario': [rcp],
        'model': [label_model]
    },
    attrs={
        'NUTS_ID': label_nuts_id,
        'NUTS_NAME': label_nuts_name
    }
)

# Export the dataset in NetCDF format
ds_all.to_netcdf(os.path.join(
    results_dir, f'agridrought_hazard_{label_nuts_id}_{label_model}_{rcp}_{label_period}.nc'
))
```

## Plotting the results

The cells below allow to plot the results of the hazard assessment. First, the AWC, precipitation and ET0 are plotted to help the user contextualise the yield reduction results. Precipitation and ET0 are summed across the selected growing season so that the results displayed show the total rainfall availability and standard evapotranspiration demand. The plotting procedure steps are described within the cell.

Show code cell source

Hide code cell source

```python
def plot_map(data, cmap, label, title, filename):
    """Utility function to plot map"""
    fig, ax = plt.subplots(figsize=(10, 6), subplot_kw={'projection': ccrs.PlateCarree()})
    ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())
    
    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=1)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    
    # Plot data
    mesh = ax.contourf(lon_plot, lat_plot, data, cmap=cmap, transform=ccrs.PlateCarree())
    
    # Add shapefile
    sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
    for shape in sf.shapes():
        x = [point[0] for point in shape.points]
        y = [point[1] for point in shape.points]
        ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)
    
    # Add colorbar
    cbar = plt.colorbar(mesh, ax=ax, orientation='vertical', pad=0.05)
    cbar.set_label(label, fontsize=13)
    
    # Title
    plt.suptitle(title, fontweight='bold')
    plt.tight_layout()
    
    # Save figure
    plt.savefig(f'{results_dir}/{filename}')
    plt.show()
```

Important

Areas showing higher cumulate rainfall and lower cumulate standard evapotranspiration will be less likely to experience severe yield losses. **However**, it is important to remember that the standard evapotranspiration is only based on climate conditions and does not take into account crop-specific parameters (introduced in ETa) that might significantly change the final yield change results.

```python
rcp = ds_tasmax.attrs['experiment_id']  # Identify the climate projection
ystart = ds_tasmax['time.year'][0].to_numpy()  # Projection start year
yend = ds_tasmax['time.year'][-1].to_numpy()  # Projection end year
zoom = 0.5  # Zoom parameter

# Define longitude and latitude coordinates
lon_plot = ds_tasmax['lon'].to_numpy()
lat_plot = ds_tasmax['lat'][:].to_numpy()

# Plot soil available water capacity
plot_map(
    AWC,
    cmap='Greens',
    label='Soil Available Water Capacity (mm/m)',
    title=f'AWC {nuts.iloc[0,4]} (historical 1950-2017)',
    filename=f'{nuts.iloc[0,4]}_AWC.png')

# Plot cumulative precipitation through the growing season
plot_map(
    cumulative_precipitation,
    cmap='Blues',
    label='Precipitation intensity (mm)',
    title=f'Annual mean cumulate precipitation\n{nuts.iloc[0,4]} {rcp} {ystart}-{yend}',
    filename=f'{nuts.iloc[0,4]}_Precipitation.png')

# Plot cumulative ET0 through the growing season
plot_map(
    cumulative_ET0,
    cmap='Purples',
    label='Standard evapotranspiration (mm)',
    title=f'Cumulate standard evapotranspiration (ET0) through the growing season\n{nuts.iloc[0,4]} {rcp} {ystart}-{yend}',
    filename=f'{nuts.iloc[0,4]}_ET0.png')
```

![../../../../\_images/eab3b171b1320525eb2a2568a674475204166f3700c2d15291584961e12d1be0.png](https://handbook.climaax.eu/_images/eab3b171b1320525eb2a2568a674475204166f3700c2d15291584961e12d1be0.png) ![../../../../\_images/8277fd6aaeb8656564530b697057caaba754ec90db3b3387540257eb0f788d17.png](https://handbook.climaax.eu/_images/8277fd6aaeb8656564530b697057caaba754ec90db3b3387540257eb0f788d17.png) ![../../../../\_images/d47c695570e6dba04c4512d2c546bd52b54e1618e898733bf504dfe948e0a7be.png](https://handbook.climaax.eu/_images/d47c695570e6dba04c4512d2c546bd52b54e1618e898733bf504dfe948e0a7be.png)

The yield loss results for the studied region are displayed using the cell below. The resulting plot states the crop, RCP scenario and reference period used in the assessment.

Tip

Use the ‘zoom’ parameter to set how much you would like the final plot to be zoomed-out from the region boundaries (0=no zoom out,1=100 km). Here a zoom of 0.5 degrees (50 km) is used.

```python
# Plot the yield loss for each crop
for a in np.arange(len(crop_list)):
    fig, ax = plt.subplots(figsize=(10, 6), subplot_kw={'projection': ccrs.PlateCarree()})
    ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())
    
    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=1)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    
    # Plot yield loss
    mesh = ax.contourf(
        lon_plot,
        lat_plot,
        yield_loss_perc[:, :, a],
        transform=ccrs.PlateCarree(),
        cmap='Reds',
        levels=np.linspace(0, 100, 11)  # 0 to 100% in steps of 10
    )
    
    # Add shapefile
    sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
    for shape in sf.shapes():
        x = [point[0] for point in shape.points]
        y = [point[1] for point in shape.points]
        ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)
    
    # Add colorbar
    cbar = plt.colorbar(mesh, ax=ax, orientation='vertical', pad=0.05)
    cbar.set_label('Yield loss (%)', fontsize=13)
    
    # Titles
    plt.suptitle(f"{crop_list[a].title()} yield loss from precipitation deficit", fontsize=13, fontweight='bold')
    plt.title(f"{nuts.iloc[0,4]} {rcp} {ystart}-{yend} {gcm[:3]}-{rcm[:4]}")
    
    # Layout and save
    plt.tight_layout()
    plt.savefig(f'{results_dir}/{nuts.iloc[0,4]}_{crop_list[a]}_yield_loss.png')
    plt.show()
```

![../../../../\_images/6baa49529c84c7e5350f4724b027c43fd4d198087435c0e5ebcff919df88b89a.png](https://handbook.climaax.eu/_images/6baa49529c84c7e5350f4724b027c43fd4d198087435c0e5ebcff919df88b89a.png) ![../../../../\_images/9e2bf927d9c3fd7329ad8220cae79a4fab80b258caf2032e126aa993b52937d0.png](https://handbook.climaax.eu/_images/9e2bf927d9c3fd7329ad8220cae79a4fab80b258caf2032e126aa993b52937d0.png)

The maps show the potential yield loss from irrigation deficit in the studied region for the selected crops (here maize and wheat), emission scenario (here RCP2.6), period (here 2046-2050) and models combination (here mpi and smhi). Yield loss is expressed as the percentage reduction in yield if crops are grown under rainfed only conditions rather than fully irrigated.  

These maps can be used by demonstrators to understand in which areas of their region cropland will potentially experience the highest hydro-climatic stress. This allows them to target adaptation efforts in the most affected areas favouring a cost-effective use of resources. At the same time, the map provides a snap-shot of a potential future growing season that can be used to guide cropland expansion towards areas less affected by water stress.

## Conclusions

In this workflow we learned:

-   how to download and explore high-resolution climate, elevation and available water capacity data for your region.
    
-   how to use and combine these datasets to calculate the actual evapotranspiration potential of different crops using the FAO56 methodology.
    
-   how to derive potential yield losses of different crops without full irrigation from the actual evapotranspiration deficit.
    

The yield loss results produced in this workflow have been stored in .csv and .npy formats to be explored and later used in the risk assessment workflow. The yield loss results can also be visualised in the maps saved locally.

## Contributors

Euro-Mediterranean Center on Climate Change (CMCC), Italy.

Authors of the workflow: Andrea Rivosecchi, Antonio Trabucco

## References

-   Allen, R.G., Pereira, L.S., Raes, D. & Smith, M. (1998) Crop evapotranspiration-Guidelines for computing crop water requirements-FAO Irrigation and drainage paper 56. Fao, Rome. 300 (9), D05109.
    
-   Danielson, J.J. & Gesch, D.B. (2011) Global multi-resolution terrain elevation data 2010 (GMTED2010): U.S. Geological Survey Open-File Report 2011–1073, p.26.
    
-   Doorenbos, J. & Kassam, A.H. (1979) Yield response to water. Irrigation and drainage paper. 33, 257.
    
-   Hengl, T. & Gupta S. (2019). Soil available water capacity in mm derived for 5 standard layers (0-10, 10-30, 30-60, 60-100 and 100-200 cm) at 250 m resolution (v0.1). Zenodo. [https://doi.org/10.5281/zenodo.2629149](https://doi.org/10.5281/zenodo.2629149)
    
-   Mancosu, N., Spano, D., Orang, M., Sarreshteh, S. & Snyder, R.L. (2016) SIMETAW# - a Model for Agricultural Water Demand Planning. Water Resources Management. 30 (2), 541–557. doi:10.1007/s11269-015-1176-7.
    
-   Steduto, P., Hsiao, T.C., Fereres, E. & Raes, D. (2012) Crop yield response to water. FAO Rome.
    
-   Van Velthuizen, H., Huddleston, B., Fischer, G., Salvatore, M., Ataman, E., Nachtergaele, F. O., Zanetti, M., Bloise, M., Antonicelli, A., Bel, J., De Liddo, A., De Salvo, P., & Franceschini, G. (2007). Mapping biophysical factors that influence agricultural production and rural vulnerability (Issue 11). Food & Agriculture Org.
    
-   Zotarelli, L., Dukes, M. D., Romero, C. C., Migliaccio, K. W., & Morgan, K. T. (2009). Step by step calculation of the Penman-Monteith Evapotranspiration (FAO-56 Method).
