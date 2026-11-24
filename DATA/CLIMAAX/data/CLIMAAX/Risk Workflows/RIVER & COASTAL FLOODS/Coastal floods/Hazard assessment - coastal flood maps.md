---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "RIVER & COASTAL FLOODS"
workflow: "Coastal floods"
hierarchy: ["RIVER & COASTAL FLOODS","Coastal floods","Hazard assessment - coastal flood maps"]
level: 3
title: "Hazard assessment - coastal flood maps"
url: "https://handbook.climaax.eu/notebooks/workflows/FLOODS/01_Coastal_flooding/Hazard_assessment_FLOOD_COASTAL_floodmaps.html"
scraped_at: "2026-11-18T12:06:49.731Z"
code_included: true
---

# Hazard assessment for coastal flooding using global flood maps

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FLOODS](https://github.com/CLIMAAX/FLOODS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

## Hazard assessment methodology

In this workflow, we will map the coastal flood hazard. Coastal flooding is caused by extreme sea water levels, elevated during sea storms and increased with sea level rise. Many different methodologies can be used to arrive at a map of coastal flooding. In this workflow, we use the dataset of [Global Flood Maps](https://planetarycomputer.microsoft.com/dataset/deltares-floods) openly available via the Microsoft Planetary Computer.

In this dataset, global flood maps are available for two scenarios:

-   Present-day climate (ca. 2018).
    
-   Climate in 2050 under RCP8.5 climate scenario.
    

Within each scenario several flood maps are available, corresponding to extreme sea storms with different statistical occurence (e.g. once in 5 years, once in 100 years etc). The dataset has a relatively high spatial resolution of 30-75 m (varies with latitude). In this workflow, we retrieve the relevant parts of the coastal flood hazard dataset and explore it in more detail for the region of interest.

Before proceeding with the hazard mapping, please take a moment to learn more about the background of the coastal flood map dataset and learn what you should consider when using this dataset to assess flood risk in a local context:

Dataset of coastal flood map potential and its applicability for local hazard assessment

The Global Flood Maps dataset was developed by Deltares based on global modelling of water levels that are affected by tides, storm surges and sea level rise. In this dataset, maps for the present climate (ca. 2018) and future climate (ca. 2050) are available, with extreme water levels corresponding to return periods of 2, 5, 10, 25, 50, 100 and 250 years. The 2050 scenario assumes sea level rise as estimated under RCP8.5 (high-emission scenario). The flood maps have a resolution of 3 arcseconds.

The methodology behind this dataset is documented and can be accessed on the ([data portal](https://planetarycomputer.microsoft.com/dataset/deltares-floods)). The dataset is based on the GTSMv3.0 (Global Tide and Surge model), forced with ERA5 reanalysis atmospheric dataset. Statistical analysis of modelled data is used to arrive at extreme water level values for different return periods. These values are used to calculate flood depths by applying static inundation modelling routine (“bathtub” method, with a simplified correction for friction over land) over a high-resolution Digital Elevation Model (MERIT-DEM or NASADEM).

Several things to take into account when interpreting the flood maps:

-   This dataset helps to understand the **coastal flood potential** at a given location. The flood modelling in this dataset does not account for man-made coastal protections that may already be in place in populated regions (e.g. dams, and storm barriers). Therefore, it is always important to survey the local circumstances when interpreting the flood maps.
    
-   The resolution of this global dataset is very high when considered on a global scale. However, for local areas with complex bathymetries the performance of the models is likely reduced (e.g. in estuaries or semi-enclosed bays) and the results should be treated with caution.
    
-   The dataset is based on a static topography. In some coastal areas, flood risk may be increased by land subsidence. If this is a known issue in the area of interest, it should be taken into account when interpreting the coastal flood maps.
    

For a more accurate estimate of coastal flood risks, it is recommended to perform local flood modelling, taking the results of the global model as boundary conditions. Local models can take better account of complex bathymetry and topography, and incorporate local data and knowledge about e.g. flood protection measures.

## Preparation work

### Select area of interest

Before downloading the data, we will define the coordinates of the area of interest. Based on these coordinates we will be able to clip the datasets for further processing, and eventually display hazard and damage maps for the selected area.

To easily define an area in terms of geographical coordinates, you can go to the [Bounding Box Tool](https://boundingbox.klokantech.com/) to select a region and get the coordinates. Make sure to select ‘CSV’ in the lower left corner and copy the values in the brackets below. Next to coordinates, please specify a name for the area which will be used in plots and saved results. Note that the coordinates are specified in WGS84 coordinates (EPSG:4326).

```python
## name the area for saving datasets and plots
#areaname = 'Europe' ; bbox = [-10.7,35.8,30.0,66.1]; # specify the coordinates of the bounding box
bbox = [-1.6,46,-1.05,46.4]; areaname = 'La_Rochelle' 

# Examples:
# bbox = [-1.6,46,-1.05,46.4]; areaname = 'La_Rochelle' 
#bbox = [1.983871,41.252461,2.270614,41.449569]; areaname = 'Barcelona'
#bbox = [12.1,45.1,12.6,45.7]; areaname = 'Venice'
#bbox = [-9.250441,38.354403,-8.618666,38.604761]; areaname = 'Setubal'
```

### Load libraries

Find more info about the libraries used in this workflow here

In this notebook, we will use the following Python libraries:

-   [os](https://docs.python.org/3/library/os.html) - Provides a way to interact with the operating system, allowing the creation of directories and file manipulation.
    
-   [urllib.parse](https://docs.python.org/3/library/urllib.parse.html) - URL operations.
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations in Python, widely used for array operations and mathematical functions.
    
-   [pandas](https://pandas.pydata.org/) - A data manipulation and analysis library, essential for working with structured data in tabular form.
    
-   [rasterio](https://rasterio.readthedocs.io/en/stable/) - A library for reading and writing geospatial raster data, providing functionalities to explore and manipulate raster datasets.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - library for working with labelled multi-dimensional arrays.
    
-   [rioxarray](https://corteva.github.io/rioxarray/stable/) - An extension of the xarray library that simplifies working with geospatial raster data in GeoTIFF format.
    
-   [damagescanner](https://damagescanner.readthedocs.io/en/latest/#) - A library designed for calculating flood damages based on geospatial data, particularly suited for analyzing flood impact.
    
-   [matplotlib](https://matplotlib.org/) - A versatile plotting library in Python, commonly used for creating static, animated, and interactive visualizations.
    
-   [contextily](https://contextily.readthedocs.io/en/latest/) - A library for adding basemaps to plots, enhancing geospatial visualizations.
    
-   [cartopy](https://scitools.org.uk/cartopy/docs/latest/) - A library for geospatial data processing.
    
-   [planetary-computer](https://pypi.org/project/planetary-computer/) - A library for interacting with the Microsoft Planetary Computer.
    
-   [dask](https://www.dask.org/) - A library for parallel computing and task scheduling.
    
-   [pystac-client](https://pystac-client.readthedocs.io/en/stable/) - A library for for working with STAC Catalogs and APIs.
    
-   [adlfs](https://github.com/fsspec/adlfs) - Interface to access data from Azure-Datalake storage.
    
-   [shapely](https://shapely.readthedocs.io/en/stable/index.html) - A library for manipulation and analysis of geometric objects.
    

These libraries collectively enable the download, processing, analysis, and visualization of geospatial and numerical data.

```python
# Packages for downloading data and managing files
import os
import urllib
import pystac_client
import planetary_computer

# Packages for working with numerical data and tables
import numpy as np
import pandas as pd
from dask.distributed import Client

# Packages for handling geospatial maps and data
import xarray as xr
import rasterio

# Ppackages used for plotting maps
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import matplotlib.patches as mpatches
import contextily as ctx
import cartopy.crs as ccrs
```

### Create the directory structure

In order for this workflow to work even if you download and use just this notebook, we need to set up the directory structure.  
Next cell will create the directory called ‘FLOOD\_COASTAL\_hazard’ in the same directory where this notebook is saved.

```python
# Define the folder for the flood workflow
workflow_folder = 'FLOOD_COASTAL_hazard'

# Check if the workflow folder exists, if not, create it
if not os.path.exists(workflow_folder):
    os.makedirs(workflow_folder)
```

```python
# Define directories for data and plots within the previously defined workflow folder
data_dir = os.path.join(workflow_folder, f'data_{areaname}')
plot_dir = os.path.join(workflow_folder, f'plots_{areaname}')

if not os.path.exists(data_dir):
    os.makedirs(data_dir)
if not os.path.exists(plot_dir):
    os.makedirs(plot_dir)
```

## Access and view the coastal flood map dataset

The potential coastal flood depth maps from the [Global Flood Maps dataset](https://planetarycomputer.microsoft.com/dataset/deltares-floods), are accessible remotely via API. Below we will first explore an example of a flood map from the dataset, and then load a subset of this dataset for our area of interest.

```python
# prepare to connect to server - (note: comment this block out when using Binder!)
client = Client(processes=False)
print(client.dashboard_link)
```

```myst-ansi
http://192.168.178.80:8787/status
```

```python
# establish connection and search for floodmaps
catalog = pystac_client.Client.open(
    "https://planetarycomputer.microsoft.com/api/stac/v1",
    modifier=planetary_computer.sign_inplace,
)
search = catalog.search(
    collections=["deltares-floods"],
    query={
        "deltares:dem_name": {"eq": "MERITDEM"},         # option to select the underlying DEM (MERITDEM or NASADEM, use MERITDEM as default)
        "deltares:resolution": {"eq": '90m'}})           # option to select resolution (recommended: 90m)

# Print the all found items: 
#for item in search.items():
#    print(item.id)

# Print the first item 
print(next(search.items()))

# count the number of items
items = list(search.items())
print("Number of items found: ",len(items))
```

```myst-ansi
<Item id=MERITDEM-90m-2050-0250>
Number of items found:  16
```

In the cell above, connection to the server was made and a list of all items that match our search was retrieved. Here the search was restricted to one Digital Elevation Model (MERIT-DEM) with high-resolution maps (90 m at equator). The first item of the list was printed to check correctness of the search, displaying the “item ID” in the format of _{DEM name}-{resolution}-{year}-{return period}_. The total number of records is also printed, which includes all available combinations of scenario years (2018 or 2050) and extreme water level return periods.

Now we will select the first item as an example and process it to view the flood map.

```python
# select the first item from the search and open the dataset 
item = next(search.items())
url = item.assets["index"].href

# environment variables with authentication information for the data access
token = urllib.parse.urlparse(planetary_computer.sign_url(url)).query
os.environ["AZURE_STORAGE_SAS_TOKEN"] = token
os.environ["AZURE_STORAGE_ANON"] = "false"
os.environ["AZURE_STORAGE_ACCOUNT_NAME"] = "deltaresfloodssa"

ds = xr.open_dataset(f"reference::{url}", engine="zarr", consolidated=False, chunks={})
```

We have opened the first dataset. The extent of the dataset is global, therefore the number of points along latitude and longitude axes is very large. This dataset needs to be clipped to our area of interest and reprojected to local coordinates (to view the maps with distances indicated in meters instead of degrees latitude/longitude).

We can view the contents of the raw dataset. It contains inundation depth (_inun_ variable) defined over a large global grid.

```python
ds
```

```
<xarray.Dataset>
Dimensions:     (time: 1, lat: 216000, lon: 432000)
Coordinates:
  * lat         (lat) float64 -90.0 -90.0 -90.0 -90.0 ... 90.0 90.0 90.0 90.0
  * lon         (lon) float64 -180.0 -180.0 -180.0 -180.0 ... 180.0 180.0 180.0
  * time        (time) datetime64[ns] 2010-01-01
Data variables:
    inun        (time, lat, lon) float32 dask.array<chunksize=(1, 4000, 4000), meta=np.ndarray>
    projection  object ...
Attributes:
    Conventions:  CF-1.6
    config_file:  /mnt/globalRuns/watermask_post_MERIT/run_rp0250_slr2050/coa...
    institution:  Deltares
    project:      Microsoft Planetary Computer - Global Flood Maps
    references:   https://www.deltares.nl/en/
    source:       Global Tide and Surge Model v3.0 - ERA5
    title:        GFM - MERIT DEM 90m - 2050 slr - 0250-year return level
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   time: 1
    -   lat: 216000
    -   lon: 432000
    
-   [x] Coordinates: (3)
    
    -   lat
        
        (lat)
        
        float64
        
        \-90.0 -90.0 -90.0 ... 90.0 90.0
        
        [ ] [ ] 
        
        axis :
        
        Y
        
        long\_name :
        
        latitude
        
        standard\_name :
        
        latitude
        
        units :
        
        degrees\_north
        
        ```
        array([-90.      , -89.999167, -89.998333, ...,  89.9975  ,  89.998333,
                89.999167])
        ```
        
    -   lon
        
        (lon)
        
        float64
        
        \-180.0 -180.0 ... 180.0 180.0
        
        [ ] [ ] 
        
        axis :
        
        X
        
        long\_name :
        
        longitude
        
        standard\_name :
        
        longitude
        
        units :
        
        degrees\_east
        
        ```
        array([-180.      , -179.999167, -179.998333, ...,  179.9975  ,  179.998333,
                179.999167])
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        2010-01-01
        
        [ ] [ ] 
        
        axis :
        
        T
        
        long\_name :
        
        time
        
        standard\_name :
        
        time
        
        ```
        array(['2010-01-01T00:00:00.000000000'], dtype='datetime64[ns]')
        ```
        
    
-   [x] Data variables: (2)
    
    -   inun
        
        (time, lat, lon)
        
        float32
        
        dask.array<chunksize=(1, 4000, 4000), meta=np.ndarray>
        
        [ ] [ ] 
        
        comment :
        
        water\_surface\_reference\_datum\_altitude is given in file /mnt/globalRuns/CopyOfData/MERIT\_90m.tif
        
        long\_name :
        
        Coastal flooding
        
        standard\_name :
        
        water\_surface\_height\_above\_reference\_datum
        
        units :
        
        m
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>347.61 GiB</td><td>61.04 MiB</td></tr><tr><th>Shape</th><td>(1, 216000, 432000)</td><td>(1, 4000, 4000)</td></tr><tr><th>Dask graph</th><td colspan="2">5832 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float32 numpy.ndarray</td></tr></tbody></table></td><td><svg width="194" height="124" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="10" y1="0" x2="24" y2="14" style="stroke-width:2"></line><line x1="10" y1="2" x2="24" y2="17"></line><line x1="10" y1="5" x2="24" y2="20"></line><line x1="10" y1="8" x2="24" y2="23"></line><line x1="10" y1="12" x2="24" y2="27"></line><line x1="10" y1="15" x2="24" y2="30"></line><line x1="10" y1="18" x2="24" y2="33"></line><line x1="10" y1="21" x2="24" y2="36"></line><line x1="10" y1="24" x2="24" y2="39"></line><line x1="10" y1="27" x2="24" y2="42"></line><line x1="10" y1="31" x2="24" y2="46"></line><line x1="10" y1="34" x2="24" y2="49"></line><line x1="10" y1="37" x2="24" y2="52"></line><line x1="10" y1="40" x2="24" y2="54"></line><line x1="10" y1="43" x2="24" y2="58"></line><line x1="10" y1="46" x2="24" y2="61"></line><line x1="10" y1="50" x2="24" y2="64"></line><line x1="10" y1="53" x2="24" y2="68"></line><line x1="10" y1="56" x2="24" y2="71"></line><line x1="10" y1="60" x2="24" y2="74" style="stroke-width:2"></line><line x1="10" y1="0" x2="10" y2="60" style="stroke-width:2"></line><line x1="24" y1="14" x2="24" y2="74" style="stroke-width:2"></line><polygon points="10.0,0.0 24.9485979497544,14.948597949754403 24.9485979497544,74.9485979497544 10.0,60.0" style="fill:#8B4903A0;stroke-width:0"></polygon><line x1="10" y1="0" x2="130" y2="0" style="stroke-width:2"></line><line x1="24" y1="14" x2="144" y2="14" style="stroke-width:2"></line><line x1="10" y1="0" x2="24" y2="14" style="stroke-width:2"></line><line x1="15" y1="0" x2="30" y2="14"></line><line x1="22" y1="0" x2="37" y2="14"></line><line x1="28" y1="0" x2="43" y2="14"></line><line x1="34" y1="0" x2="49" y2="14"></line><line x1="41" y1="0" x2="56" y2="14"></line><line x1="47" y1="0" x2="62" y2="14"></line><line x1="53" y1="0" x2="68" y2="14"></line><line x1="60" y1="0" x2="74" y2="14"></line><line x1="66" y1="0" x2="81" y2="14"></line><line x1="72" y1="0" x2="87" y2="14"></line><line x1="78" y1="0" x2="93" y2="14"></line><line x1="85" y1="0" x2="100" y2="14"></line><line x1="91" y1="0" x2="106" y2="14"></line><line x1="97" y1="0" x2="112" y2="14"></line><line x1="104" y1="0" x2="119" y2="14"></line><line x1="110" y1="0" x2="124" y2="14"></line><line x1="116" y1="0" x2="131" y2="14"></line><line x1="123" y1="0" x2="138" y2="14"></line><line x1="130" y1="0" x2="144" y2="14" style="stroke-width:2"></line><polygon points="10.0,0.0 130.0,0.0 144.9485979497544,14.948597949754403 24.9485979497544,14.948597949754403" style="fill:#8B4903A0;stroke-width:0"></polygon><line x1="24" y1="14" x2="144" y2="14" style="stroke-width:2"></line><line x1="24" y1="17" x2="144" y2="17"></line><line x1="24" y1="20" x2="144" y2="20"></line><line x1="24" y1="23" x2="144" y2="23"></line><line x1="24" y1="27" x2="144" y2="27"></line><line x1="24" y1="30" x2="144" y2="30"></line><line x1="24" y1="33" x2="144" y2="33"></line><line x1="24" y1="36" x2="144" y2="36"></line><line x1="24" y1="39" x2="144" y2="39"></line><line x1="24" y1="42" x2="144" y2="42"></line><line x1="24" y1="46" x2="144" y2="46"></line><line x1="24" y1="49" x2="144" y2="49"></line><line x1="24" y1="52" x2="144" y2="52"></line><line x1="24" y1="54" x2="144" y2="54"></line><line x1="24" y1="58" x2="144" y2="58"></line><line x1="24" y1="61" x2="144" y2="61"></line><line x1="24" y1="64" x2="144" y2="64"></line><line x1="24" y1="68" x2="144" y2="68"></line><line x1="24" y1="71" x2="144" y2="71"></line><line x1="24" y1="74" x2="144" y2="74" style="stroke-width:2"></line><line x1="24" y1="14" x2="24" y2="74" style="stroke-width:2"></line><line x1="30" y1="14" x2="30" y2="74"></line><line x1="37" y1="14" x2="37" y2="74"></line><line x1="43" y1="14" x2="43" y2="74"></line><line x1="49" y1="14" x2="49" y2="74"></line><line x1="56" y1="14" x2="56" y2="74"></line><line x1="62" y1="14" x2="62" y2="74"></line><line x1="68" y1="14" x2="68" y2="74"></line><line x1="74" y1="14" x2="74" y2="74"></line><line x1="81" y1="14" x2="81" y2="74"></line><line x1="87" y1="14" x2="87" y2="74"></line><line x1="93" y1="14" x2="93" y2="74"></line><line x1="100" y1="14" x2="100" y2="74"></line><line x1="106" y1="14" x2="106" y2="74"></line><line x1="112" y1="14" x2="112" y2="74"></line><line x1="119" y1="14" x2="119" y2="74"></line><line x1="124" y1="14" x2="124" y2="74"></line><line x1="131" y1="14" x2="131" y2="74"></line><line x1="138" y1="14" x2="138" y2="74"></line><line x1="144" y1="14" x2="144" y2="74" style="stroke-width:2"></line><polygon points="24.9485979497544,14.948597949754403 144.9485979497544,14.948597949754403 144.9485979497544,74.9485979497544 24.9485979497544,74.9485979497544" style="fill:#8B4903A0;stroke-width:0"></polygon><text x="84.948598" y="94.948598" font-size="1.0rem" font-weight="100" text-anchor="middle">432000</text> <text x="164.948598" y="44.948598" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(-90,164.948598,44.948598)">216000</text> <text x="7.474299" y="87.474299" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(45,7.474299,87.474299)">1</text></svg></td></tr></tbody></table>
        
    -   projection
        
        ()
        
        object
        
        ...
        
        [ ] [ ] 
        
        EPSG\_code :
        
        EPSG:4326
        
        grid\_mapping\_name :
        
        latitude\_longitude
        
        long\_name :
        
        wgs84
        
        proj4\_params :
        
        +proj=longlat +ellps=WGS84 +datum=WGS84 +no\_defs
        
        ```
        [1 values with dtype=object]
        ```
        
    
-   [ ] Indexes: (3)
    
    -   lat
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([             -90.0, -89.99916666666667, -89.99833333333333,
                         -89.9975, -89.99666666666667, -89.99583333333334,
                          -89.995, -89.99416666666667, -89.99333333333334,
                         -89.9925,
               ...
                89.99166666666667,            89.9925,  89.99333333333334,
                89.99416666666667,             89.995,  89.99583333333334,
                89.99666666666667,            89.9975,  89.99833333333333,
                89.99916666666667],
              dtype='float64', name='lat', length=216000))
        ```
        
    -   lon
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([             -180.0, -179.99916666666667, -179.99833333333333,
                         -179.9975, -179.99666666666667, -179.99583333333334,
                          -179.995, -179.99416666666667, -179.99333333333334,
                         -179.9925,
               ...
                179.99166666666662,  179.99249999999995,  179.99333333333328,
                179.99416666666662,  179.99499999999995,  179.99583333333328,
                 179.9966666666666,  179.99749999999995,  179.99833333333328,
                 179.9991666666666],
              dtype='float64', name='lon', length=432000))
        ```
        
    -   time
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(DatetimeIndex(['2010-01-01'], dtype='datetime64[ns]', name='time', freq=None))
        ```
        
    
-   [x] Attributes: (7)
    
    Conventions :
    
    CF-1.6
    
    config\_file :
    
    /mnt/globalRuns/watermask\_post\_MERIT/run\_rp0250\_slr2050/coastal\_inun.ini
    
    institution :
    
    Deltares
    
    project :
    
    Microsoft Planetary Computer - Global Flood Maps
    
    references :
    
    https://www.deltares.nl/en/
    
    source :
    
    Global Tide and Surge Model v3.0 - ERA5
    
    title :
    
    GFM - MERIT DEM 90m - 2050 slr - 0250-year return level
    

Now we will clip the dataset to a wider area around the region of interest, and call it _ds\_local_. The extra margin is added to account for reprojection at a later stage. The clipping of the dataset allows to reduce the total size of the dataset so that it can be loaded into memory for faster processing and plotting.

```python
ds_local = ds.sel(lat=slice(bbox[1]-0.5,bbox[3]+0.5), lon=slice(bbox[0]-0.5,bbox[2]+0.5),drop=True).squeeze(); del ds
ds_local.load()
```

```
<xarray.Dataset>
Dimensions:     (lat: 1681, lon: 1860)
Coordinates:
  * lat         (lat) float64 45.5 45.5 45.5 45.5 45.5 ... 46.9 46.9 46.9 46.9
  * lon         (lon) float64 -2.099 -2.098 -2.098 ... -0.5517 -0.5508 -0.55
    time        datetime64[ns] 2010-01-01
Data variables:
    inun        (lat, lon) float32 nan nan nan nan nan ... 0.0 0.0 0.0 0.0 0.0
    projection  object nan
Attributes:
    Conventions:  CF-1.6
    config_file:  /mnt/globalRuns/watermask_post_MERIT/run_rp0250_slr2050/coa...
    institution:  Deltares
    project:      Microsoft Planetary Computer - Global Flood Maps
    references:   https://www.deltares.nl/en/
    source:       Global Tide and Surge Model v3.0 - ERA5
    title:        GFM - MERIT DEM 90m - 2050 slr - 0250-year return level
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   lat: 1681
    -   lon: 1860
    
-   [x] Coordinates: (3)
    
    -   lat
        
        (lat)
        
        float64
        
        45.5 45.5 45.5 ... 46.9 46.9 46.9
        
        [ ] [ ] 
        
        axis :
        
        Y
        
        long\_name :
        
        latitude
        
        standard\_name :
        
        latitude
        
        units :
        
        degrees\_north
        
        ```
        array([45.5     , 45.500833, 45.501667, ..., 46.898333, 46.899167, 46.9     ])
        ```
        
    -   lon
        
        (lon)
        
        float64
        
        \-2.099 -2.098 ... -0.5508 -0.55
        
        [ ] [ ] 
        
        axis :
        
        X
        
        long\_name :
        
        longitude
        
        standard\_name :
        
        longitude
        
        units :
        
        degrees\_east
        
        ```
        array([-2.099167, -2.098333, -2.0975  , ..., -0.551667, -0.550833, -0.55    ])
        ```
        
    -   time
        
        ()
        
        datetime64\[ns\]
        
        2010-01-01
        
        [ ] [ ] 
        
        axis :
        
        T
        
        long\_name :
        
        time
        
        standard\_name :
        
        time
        
        ```
        array('2010-01-01T00:00:00.000000000', dtype='datetime64[ns]')
        ```
        
    
-   [x] Data variables: (2)
    
    -   inun
        
        (lat, lon)
        
        float32
        
        nan nan nan nan ... 0.0 0.0 0.0 0.0
        
        [ ] [ ] 
        
        comment :
        
        water\_surface\_reference\_datum\_altitude is given in file /mnt/globalRuns/CopyOfData/MERIT\_90m.tif
        
        long\_name :
        
        Coastal flooding
        
        standard\_name :
        
        water\_surface\_height\_above\_reference\_datum
        
        units :
        
        m
        
        ```
        array([[      nan,       nan,       nan, ..., 0.       , 0.       ,
                0.       ],
               [      nan,       nan,       nan, ..., 0.       , 0.       ,
                0.       ],
               [      nan,       nan,       nan, ..., 0.       , 0.       ,
                0.       ],
               ...,
               [2.8474169, 2.1356637, 2.744223 , ..., 0.       , 0.       ,
                0.       ],
               [2.9261706, 2.8081675, 2.127856 , ..., 0.       , 0.       ,
                0.       ],
               [2.4502366, 2.8558626, 2.261297 , ..., 0.       , 0.       ,
                0.       ]], dtype=float32)
        ```
        
    -   projection
        
        ()
        
        object
        
        nan
        
        [ ] [ ] 
        
        EPSG\_code :
        
        EPSG:4326
        
        grid\_mapping\_name :
        
        latitude\_longitude
        
        long\_name :
        
        wgs84
        
        proj4\_params :
        
        +proj=longlat +ellps=WGS84 +datum=WGS84 +no\_defs
        
        ```
        array(nan, dtype=object)
        ```
        
    
-   [ ] Indexes: (2)
    
    -   lat
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([              45.5,  45.50083333333333, 45.501666666666665,
                          45.5025,  45.50333333333333,  45.50416666666666,
               45.504999999999995,  45.50583333333333,  45.50666666666667,
                          45.5075,
               ...
                          46.8925,  46.89333333333333,  46.89416666666666,
               46.894999999999996,  46.89583333333333,  46.89666666666666,
                          46.8975,  46.89833333333333, 46.899166666666666,
                             46.9],
              dtype='float64', name='lat', length=1681))
        ```
        
    -   lon
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([  -2.09916666666669, -2.0983333333333576,  -2.097500000000025,
               -2.0966666666666924,   -2.09583333333336, -2.0950000000000273,
               -2.0941666666666947,  -2.093333333333362, -2.0925000000000296,
                -2.091666666666697,
               ...
                -0.557500000000033, -0.5566666666667004, -0.5558333333333678,
               -0.5550000000000352, -0.5541666666667027, -0.5533333333333701,
               -0.5525000000000375, -0.5516666666667049, -0.5508333333333724,
               -0.5500000000000398],
              dtype='float64', name='lon', length=1860))
        ```
        
    
-   [x] Attributes: (7)
    
    Conventions :
    
    CF-1.6
    
    config\_file :
    
    /mnt/globalRuns/watermask\_post\_MERIT/run\_rp0250\_slr2050/coastal\_inun.ini
    
    institution :
    
    Deltares
    
    project :
    
    Microsoft Planetary Computer - Global Flood Maps
    
    references :
    
    https://www.deltares.nl/en/
    
    source :
    
    Global Tide and Surge Model v3.0 - ERA5
    
    title :
    
    GFM - MERIT DEM 90m - 2050 slr - 0250-year return level
    

We will convert the dataset to a geospatial array (with a reference to geographical coordinate system), drop the unnecessary coordinates, reproject the array to the projected coordinate system for Europe (in meters), and, finally, clip it to the region of interest using our bounding box.

```python
ds_local.rio.write_crs(ds_local.projection.EPSG_code, inplace=True)
ds_local = ds_local.drop_vars({"projection","time"})
ds_local = ds_local.rio.reproject("epsg:3035")
ds_local = ds_local.rio.clip_box(*bbox, crs="EPSG:4326")
```

We can now plot the dataset to view the flood map for one scenario and return period. You can adjust the bounds of the colorbar by changing the _vmax_ variable to another value (in meters).

```python
fig, ax = plt.subplots(figsize=(7, 7))
bs=ds_local.where(ds_local.inun>0)['inun'].plot(ax=ax,cmap='Blues',alpha=1,vmin=0,vmax=5)
ctx.add_basemap(ax=ax,crs='EPSG:3035',source=ctx.providers.CartoDB.Positron, attribution_size=6)
plt.title(f'Example of a floodmap retrieved for the area of {areaname} \n {ds_local.attrs["title"]}',fontsize=12);
```

![../../../../\_images/f8f647dd970db02d1cdc66d4f8538c3ea7738a74114f1dfb1ca80ed6d4a6d3b0.png](https://handbook.climaax.eu/_images/f8f647dd970db02d1cdc66d4f8538c3ea7738a74114f1dfb1ca80ed6d4a6d3b0.png)

## Download the coastal flood map dataset for different scenarios and return periods

In our hazard and risk assessments, we would like to be able to compare the flood maps for different scenarios and return periods. For this, we will load and merge the datasets for different scenarios and return periods in one dataset, where the flood maps can be easily accessed. Below a function is defined which contains the steps described above for an individual dataset.

```python
# combine the above steps into a function to load flood maps per year and return period
def load_floodmaps(catalog,year,rp):
    search = catalog.search(
    collections=["deltares-floods"],
    query={
        "deltares:dem_name": {"eq": "MERITDEM"},     
        "deltares:resolution": {"eq": '90m'},           
        "deltares:sea_level_year": {"eq": year}, 
        "deltares:return_period": {"eq": rp}})     
    item=next(search.items())
    url = item.assets["index"].href
    ds = xr.open_dataset(f"reference::{url}", engine="zarr", consolidated=False, chunks={})
    ds_local = ds.sel(lat=slice(bbox[1]-0.5,bbox[3]+0.5), lon=slice(bbox[0]-0.5,bbox[2]+0.5),drop=True).squeeze(); del ds
    ds_local.load()
    ds_local.rio.write_crs(ds_local.projection.EPSG_code, inplace=True)
    ds_local = ds_local.drop_vars({"projection","time"})
    ds_local = ds_local.rio.reproject("epsg:3035")
    ds_local = ds_local.rio.clip_box(*bbox, crs="EPSG:4326")
    ds_local = ds_local.assign_coords(year=year); ds_local = ds_local.expand_dims('year') # write corresponding scenario year in the dataset coordinates
    ds_local = ds_local.assign_coords(return_period=rp); ds_local = ds_local.expand_dims('return_period') # write corresponding return period in the dataset coordinates
    ds_floodmap = ds_local.where(ds_local.inun > 0); del ds_local
    return ds_floodmap
```

We can now apply this function, looping over the two scenarios and a selection of return periods.

In the Global Flood Maps dataset there are two climate scenarios: present day (represented by the year 2018) and future (year 2050, with sea level rise corresponding to the high-emission scenario, RCP8.5). The available return periods range between 2 years and 250 years. Below we make a selection that includes 5, 10, 50, 100-year return periods).

```python
# load all floodmaps in one dataset
years = [2018,2050] # list of scenario years (2018 and 2050)
rps = [2,5,10,50,100,250] # list of return periods (all: 2,5,10,25,50,100,250 yrs)
for year in years: 
    for rp in rps: 
        ds = load_floodmaps(catalog,year,rp)
        if (year==years[0]) & (rp==rps[0]):
            floodmaps = ds
        else:
            floodmaps = xr.merge([floodmaps,ds],combine_attrs="drop_conflicts")
        del ds        
```

The _floodmaps_ variable now contains the flood maps for different years and scenarios. We can view the contents of the variable:

```python
floodmaps
```

```
<xarray.Dataset>
Dimensions:        (x: 617, y: 643, year: 2, return_period: 6)
Coordinates:
  * x              (x) float64 3.425e+06 3.426e+06 ... 3.474e+06 3.474e+06
  * y              (y) float64 2.657e+06 2.657e+06 ... 2.607e+06 2.607e+06
  * year           (year) int32 2018 2050
  * return_period  (return_period) int32 2 5 10 50 100 250
    spatial_ref    int32 0
Data variables:
    inun           (return_period, year, y, x) float32 nan nan ... 1.268 0.4897
Attributes:
    Conventions:  CF-1.6
    institution:  Deltares
    project:      Microsoft Planetary Computer - Global Flood Maps
    references:   https://www.deltares.nl/en/
    source:       Global Tide and Surge Model v3.0 - ERA5
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   x: 617
    -   y: 643
    -   year: 2
    -   return\_period: 6
    
-   [x] Coordinates: (5)
    
    -   x
        
        (x)
        
        float64
        
        3.425e+06 3.426e+06 ... 3.474e+06
        
        [ ] [ ] 
        
        axis :
        
        X
        
        long\_name :
        
        x coordinate of projection
        
        standard\_name :
        
        projection\_x\_coordinate
        
        units :
        
        metre
        
        ```
        array([3425440.927411, 3425519.500917, 3425598.074423, ..., 3473685.060177,
               3473763.633683, 3473842.20719 ])
        ```
        
    -   y
        
        (y)
        
        float64
        
        2.657e+06 2.657e+06 ... 2.607e+06
        
        [ ] [ ] 
        
        axis :
        
        Y
        
        long\_name :
        
        y coordinate of projection
        
        standard\_name :
        
        projection\_y\_coordinate
        
        units :
        
        metre
        
        ```
        array([2657042.805491, 2656964.231985, 2656885.658479, ..., 2606755.761565,
               2606677.188059, 2606598.614553])
        ```
        
    -   year
        
        (year)
        
        int32
        
        2018 2050
        
        [ ] [ ] 
        
        ```
        array([2018, 2050])
        ```
        
    -   return\_period
        
        (return\_period)
        
        int32
        
        2 5 10 50 100 250
        
        [ ] [ ] 
        
        ```
        array([  2,   5,  10,  50, 100, 250])
        ```
        
    -   spatial\_ref
        
        ()
        
        int32
        
        0
        
        [ ] [ ] 
        
        crs\_wkt :
        
        PROJCS\["ETRS89-extended / LAEA Europe",GEOGCS\["ETRS89",DATUM\["European\_Terrestrial\_Reference\_System\_1989",SPHEROID\["GRS 1980",6378137,298.257222101,AUTHORITY\["EPSG","7019"\]\],AUTHORITY\["EPSG","6258"\]\],PRIMEM\["Greenwich",0,AUTHORITY\["EPSG","8901"\]\],UNIT\["degree",0.0174532925199433,AUTHORITY\["EPSG","9122"\]\],AUTHORITY\["EPSG","4258"\]\],PROJECTION\["Lambert\_Azimuthal\_Equal\_Area"\],PARAMETER\["latitude\_of\_center",52\],PARAMETER\["longitude\_of\_center",10\],PARAMETER\["false\_easting",4321000\],PARAMETER\["false\_northing",3210000\],UNIT\["metre",1,AUTHORITY\["EPSG","9001"\]\],AXIS\["Northing",NORTH\],AXIS\["Easting",EAST\],AUTHORITY\["EPSG","3035"\]\]
        
        semi\_major\_axis :
        
        6378137.0
        
        semi\_minor\_axis :
        
        6356752.314140356
        
        inverse\_flattening :
        
        298.257222101
        
        reference\_ellipsoid\_name :
        
        GRS 1980
        
        longitude\_of\_prime\_meridian :
        
        0.0
        
        prime\_meridian\_name :
        
        Greenwich
        
        geographic\_crs\_name :
        
        ETRS89
        
        horizontal\_datum\_name :
        
        European Terrestrial Reference System 1989
        
        projected\_crs\_name :
        
        ETRS89-extended / LAEA Europe
        
        grid\_mapping\_name :
        
        lambert\_azimuthal\_equal\_area
        
        latitude\_of\_projection\_origin :
        
        52.0
        
        longitude\_of\_projection\_origin :
        
        10.0
        
        false\_easting :
        
        4321000.0
        
        false\_northing :
        
        3210000.0
        
        spatial\_ref :
        
        PROJCS\["ETRS89-extended / LAEA Europe",GEOGCS\["ETRS89",DATUM\["European\_Terrestrial\_Reference\_System\_1989",SPHEROID\["GRS 1980",6378137,298.257222101,AUTHORITY\["EPSG","7019"\]\],AUTHORITY\["EPSG","6258"\]\],PRIMEM\["Greenwich",0,AUTHORITY\["EPSG","8901"\]\],UNIT\["degree",0.0174532925199433,AUTHORITY\["EPSG","9122"\]\],AUTHORITY\["EPSG","4258"\]\],PROJECTION\["Lambert\_Azimuthal\_Equal\_Area"\],PARAMETER\["latitude\_of\_center",52\],PARAMETER\["longitude\_of\_center",10\],PARAMETER\["false\_easting",4321000\],PARAMETER\["false\_northing",3210000\],UNIT\["metre",1,AUTHORITY\["EPSG","9001"\]\],AXIS\["Northing",NORTH\],AXIS\["Easting",EAST\],AUTHORITY\["EPSG","3035"\]\]
        
        GeoTransform :
        
        3425401.640657648 78.57350613448887 0.0 2657082.0922444137 0.0 -78.57350613448894
        
        ```
        array(0)
        ```
        
    
-   [x] Data variables: (1)
    
    -   inun
        
        (return\_period, year, y, x)
        
        float32
        
        nan nan nan ... 0.8549 1.268 0.4897
        
        [ ] [ ] 
        
        comment :
        
        water\_surface\_reference\_datum\_altitude is given in file /mnt/globalRuns/CopyOfData/MERIT\_90m.tif
        
        long\_name :
        
        Coastal flooding
        
        standard\_name :
        
        water\_surface\_height\_above\_reference\_datum
        
        units :
        
        m
        
        ```
        array([[[[           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 ...,
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan]],
        
                [[           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
        ...
                  9.22894478e-02, 4.11696434e-01, 1.99853420e-01],
                 [           nan,            nan,            nan, ...,
                  4.91561413e-01, 1.07843876e-01, 1.14750385e-01],
                 [           nan,            nan,            nan, ...,
                  6.72083855e-01, 1.08524084e+00, 3.06884289e-01]],
        
                [[           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 [           nan,            nan,            nan, ...,
                             nan,            nan,            nan],
                 ...,
                 [           nan,            nan,            nan, ...,
                  2.75146484e-01, 5.94553471e-01, 3.82710457e-01],
                 [           nan,            nan,            nan, ...,
                  6.74418449e-01, 2.90700912e-01, 2.97607422e-01],
                 [           nan,            nan,            nan, ...,
                  8.54940891e-01, 1.26809788e+00, 4.89741325e-01]]]],
              dtype=float32)
        ```
        
    
-   [ ] Indexes: (4)
    
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([3425440.9274107153,   3425519.50091685,  3425598.074422984,
               3425676.6479291185,  3425755.221435253, 3425833.7949413876,
                3425912.368447522, 3425990.9419536567,  3426069.515459791,
               3426148.0889659254,
               ...
                 3473135.04563435, 3473213.6191404844,  3473292.192646619,
               3473370.7661527535,  3473449.339658888, 3473527.9131650226,
               3473606.4866711567, 3473685.0601772913,  3473763.633683426,
               3473842.2071895604],
              dtype='float64', name='x', length=617))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2657042.8054913464,  2656964.231985212, 2656885.6584790773,
               2656807.0849729427, 2656728.5114668086,  2656649.937960674,
               2656571.3644545395,  2656492.790948405, 2656414.2174422704,
                2656335.643936136,
               ...
               2607305.7761082146,   2607227.20260208,  2607148.629095946,
               2607070.0555898114,  2606991.482083677, 2606912.9085775423,
               2606834.3350714077,  2606755.761565273, 2606677.1880591386,
               2606598.6145530045],
              dtype='float64', name='y', length=643))
        ```
        
    -   year
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2018, 2050], dtype='int32', name='year'))
        ```
        
    -   return\_period
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2, 5, 10, 50, 100, 250], dtype='int32', name='return_period'))
        ```
        
    
-   [x] Attributes: (5)
    
    Conventions :
    
    CF-1.6
    
    institution :
    
    Deltares
    
    project :
    
    Microsoft Planetary Computer - Global Flood Maps
    
    references :
    
    https://www.deltares.nl/en/
    
    source :
    
    Global Tide and Surge Model v3.0 - ERA5
    

## Visualize coastal flood hazard dataset

Now we can compare the maps of flood potential in different scenarios and with different return periods. We will plot the maps next to each other:

```python
# define upper limit for inundation depth for plotting
inun_max = 7 # np.nanmax(floodmaps.sel(year=2050,return_period=250)['inun'].values)

# select return periods to plot
rps_sel = [2,10,100]

fig,axs = plt.subplots(figsize=(10, 10/len(rps_sel)*2),nrows=len(years),ncols=len(rps_sel),constrained_layout=True,sharex=True,sharey=True)

for yy,year in enumerate(years):
    for rr,rp in enumerate(rps_sel):
        
        bs=floodmaps.sel(year=year,return_period=rp)['inun'].plot(ax=axs[yy,rr], vmin=0, vmax=inun_max, cmap='Blues', add_colorbar=False)
        
        ctx.add_basemap(axs[yy,rr],crs=floodmaps.rio.crs.to_string(),source=ctx.providers.CartoDB.Positron, attribution_size=6) # add basemap
        axs[yy,rr].set_title(f'{year} \n 1 in {rp} years extreme event',fontsize=12)
        if rr>0:
            axs[yy,rr].yaxis.label.set_visible(False)
        if yy==0:
            axs[yy,rr].xaxis.label.set_visible(False)

fig.colorbar(bs,ax=axs[:],orientation="vertical",pad=0.01,shrink=0.9,aspect=30).set_label(label=f'Inundation depth [m]',size=14)  
fig.suptitle('Coastal flood potential under extreme sea water level scenarios',fontsize=16);

fileout = os.path.join(plot_dir,'Floodmap_{}_overview.png'.format(areaname))
fig.savefig(fileout) 
```

![../../../../\_images/e129a338134ba304747a9a57cbfcb54767b3fb70a64bf8de02c1a3ceee5b99af.png](https://handbook.climaax.eu/_images/e129a338134ba304747a9a57cbfcb54767b3fb70a64bf8de02c1a3ceee5b99af.png)

We can visualize the differences in potential coastal flood extent by plotting two scenarios on top of each other. In the plot below we compare the flood extents for scenarios in years 2018 and 2050 (1 in 5 years and 1 in 100 years return periods). The difference between the two scenarios is attributed to sea level rise. In 2050 the sea level rise (compared to present time) is in the order of 0.2 m (you can explore sea level rise projections on the [NASA data portal](https://sealevel.nasa.gov/ipcc-ar6-sea-level-projection-tool)), which has a relatively small contribution to the extreme water levels in the global flood maps.

```python
# Plot to compare flood extents between 2018 and 2050 scenarios
col1 = [209/256, 19/256, 51/256, 1] # define colors for plotting
col2 = [51/256, 153/256, 255/256, 1]
cmap1 = ListedColormap(np.array(col1)) 
cmap2 = ListedColormap(np.array(col2))

# select which return periods to compare (2 periods)
rps_comp = [5,100]

fig,axs = plt.subplots(figsize=(12, 7),nrows=1,ncols=len(rps_comp),constrained_layout=True,sharex=True,sharey=True)

for ii,rp in enumerate(rps_comp):
    floodmaps.sel(year=2050,return_period=rp)['inun'].plot(ax=axs[ii],cmap=cmap1,add_colorbar=False); p1 = mpatches.Patch(color=col1, label='2050')
    floodmaps.sel(year=2018,return_period=rp)['inun'].plot(ax=axs[ii],cmap=cmap2,add_colorbar=False);  p2 = mpatches.Patch(color=col2, label='Present (ca. 2018)')      
    ctx.add_basemap(axs[ii],crs=floodmaps.rio.crs.to_string(),source=ctx.providers.CartoDB.Positron, attribution_size=6) # add basemap
    axs[ii].set_title(f'Storm with 1 in {rp} years extreme event',fontsize=14);
    if ii==0:
        axs[ii].legend(handles=[p1,p2])
    else:
        axs[ii].yaxis.label.set_visible(False)
    
fig.suptitle('Flood extents in 2018 and 2050 scenarios compared',fontsize=16);

fileout = os.path.join(plot_dir,'Floodmap_{}_compare_2050vs2018.png'.format(areaname))
fig.savefig(fileout) 
```

![../../../../\_images/8c6856b5d42ecfb4b74dd20a002b16200f6ad2f7492795db6a05caeebfce0624.png](https://handbook.climaax.eu/_images/8c6856b5d42ecfb4b74dd20a002b16200f6ad2f7492795db6a05caeebfce0624.png)

To understand the differences between the potetial coastal flood extents corresponding to different return periods, we can make also plot the flood extents for different return periods on top of each other below.

```python
# Plot to compare flood extents for different return periods
colors = [[152/256, 78/256, 163/256, 1],[77/256, 175/256, 74/256, 1],[209/256, 19/256, 51/256, 1],[51/256, 153/256, 255/256, 1]]

# select which return periods to compare
rps_comp = [2,10,100,250]
scenarios = [2018,2050]

fig,axs = plt.subplots(figsize=(12, 7),nrows=1,ncols=len(scenarios),constrained_layout=True,sharex=True,sharey=True)
rps_comp.sort(reverse=True)
for ii, scenario in enumerate(scenarios):
    ph=[]
    for rr,rp in enumerate(rps_comp):
        floodmaps.sel(year=scenario,return_period=rp)['inun'].plot(ax=axs[ii],cmap=ListedColormap(np.array(colors[rr])) ,add_colorbar=False); ph.append(mpatches.Patch(color=colors[rr], label=f'1 in {rp} years'))
    ctx.add_basemap(axs[ii],crs=floodmaps.rio.crs.to_string(),source=ctx.providers.CartoDB.Positron, attribution_size=6) # add basemap
    axs[ii].set_title(f'{scenario} scenario',fontsize=14);
    if ii==0:
        axs[ii].legend(handles=ph)
    else:
        axs[ii].yaxis.label.set_visible(False)
    
fig.suptitle('Flood extents in extreme water level scenarios with different return periods compared',fontsize=16);

fileout = os.path.join(plot_dir,'Floodmap_{}_compare_return_periods.png'.format(areaname))
fig.savefig(fileout) 
```

![../../../../\_images/52149c495c79544c89657f404619a9897e96e4d7cac7ce6cb1d2a85206850bdf.png](https://handbook.climaax.eu/_images/52149c495c79544c89657f404619a9897e96e4d7cac7ce6cb1d2a85206850bdf.png)

## Save dataset to a local directory for future access

Now that we have loaded the full dataset, we will save it to a local folder to be able to easily access it later. There are two options for saving the dataset: as a single netCDF file containing all scenarios, and as separate raster files (**.tif** format).

```python
# save the full dataset to netCDF file
fileout = os.path.join(data_dir,f'floodmaps_all_{areaname}.nc')
floodmaps.to_netcdf(fileout); del fileout
```

```python
# save individual flood maps to raster files
for year in years: 
    for rp in rps: 
        floodmap_file = os.path.join(data_dir, f'floodmap_{areaname}_{year}_{rp:04}.tif') 
        da = floodmaps['inun'].sel(year=year,return_period=rp,drop=True) # select data array

        with rasterio.open(floodmap_file,'w',driver='GTiff',
            height=da.shape[0],
            width=da.shape[1],
            count=1,dtype=str(da.dtype),
            crs=da.rio.crs, transform=da.rio.transform()) as dst:
            dst.write(da.values,indexes=1) # Write the data array values to the rasterio dataset
```

## Conclusions

In this hazard workflow we learned:

-   How to retrieve coastal flood maps for your specific region.
    
-   Understanding the accuracy of coastal flood maps and their applicability for local context.
    
-   Understanding the differences between scenarios and return periods.
    

The coastal flood hazard maps that were retrieved and saved locally in this workflow will be further used in the coastal flood risk workflow (part of the risk toolbox).

## Contributors

Applied research institute Deltares (The Netherlands).

Authors of the workflow: Natalia Aleksandrova

Global Flood Maps dataset documentation can be found [here](https://planetarycomputer.microsoft.com/dataset/deltares-floods).
