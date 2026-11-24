---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "RIVER & COASTAL FLOODS"
workflow: "Coastal floods"
hierarchy: ["RIVER & COASTAL FLOODS","Coastal floods","Risk assessment for coastal flooding"]
level: 3
title: "Risk assessment for coastal flooding"
url: "https://handbook.climaax.eu/notebooks/workflows/FLOODS/01_Coastal_flooding/Risk_assessment_FLOOD_COASTAL.html"
scraped_at: "2026-11-18T12:06:51.706Z"
code_included: true
---

# Risk assessment for coastal flooding

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FLOODS](https://github.com/CLIMAAX/FLOODS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this workflow we will visualize risks to built infrastructure presented by coastal flooding. The damages will be calculated using the methodology described in the [risk workflow description](https://handbook.climaax.eu/notebooks/workflows/FLOODS/01_Coastal_flooding/Risk_workflow_description_FLOOD_COASTAL.html). We will use pre-processed coastal flood maps from the Global Flood Maps dataset and combine these with land use maps, as well as information on economic vulnerability (damage curves) to quantify the order of the damages in economic terms.

This methodology to calculating flood risk can also be used with other regional flood map datasets. In fact, for many locations the Global Flood Map dataset will not be accurate enough because it does not include coastal flood defences (i.e. some areas may appear flooded, while in reality there are flood defences in place to prevent that). But for initial understanding of how coastal flood risk can be estimated the global flood maps can be used.

Note

Country-specific information is required to calculate the economic damages. As a minimum, GDP should be adjusted in the accompanying Excel sheet. A copy of the Excel sheet will be made as part of this workflow and stored in the dedicated folder for regional assessment `LUISA_damage_info_curves_[area name].xlsx`.

## Preparation work

### Select area of interest

Before accessing the data we will define the area of interest. Before starting with this workflow, you have already prepared by downloading the coastal flood hazard map to your local directory (using the hazard assessment workflow for coastal flooding or using your own data). Please specify below the area name for the coastal flood maps.

```python
areaname = 'La_Rochelle'
```

### Load libraries

Find out about the Python libraries we will use in this notebook.

In this notebook we will use the following Python libraries:

-   [os](https://docs.python.org/3/library/os.html) - Provides a way to interact with the operating system, allowing the creation of directories and file manipulation.
    
-   [shutil](https://docs.python.org/3/library/shutil.html) - package for file operation (e.g. copying of files).
    
-   [pooch](https://www.fatiando.org/pooch/latest/index.html) - A data retrieval and storage utility that simplifies downloading and managing datasets.
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations in Python, widely used for array operations and mathematical functions.
    
-   [pandas](https://pandas.pydata.org/) - A data manipulation and analysis library, essential for working with structured data in tabular form.
    
-   [rasterio](https://rasterio.readthedocs.io/en/stable/) - A library for reading and writing geospatial raster data, providing functionalities to explore and manipulate raster datasets.
    
-   [rioxarray](https://corteva.github.io/rioxarray/stable/) - An extension of the xarray library that simplifies working with geospatial raster data in GeoTIFF format.
    
-   [damagescanner](https://damagescanner.readthedocs.io/en/latest/#) - A library designed for calculating flood damages based on geospatial data, particularly suited for analyzing flood impact.
    
-   [matplotlib](https://matplotlib.org/) - A versatile plotting library in Python, commonly used for creating static, animated, and interactive visualizations.
    
-   [contextily](https://contextily.readthedocs.io/en/latest/) A library for adding basemaps to plots, enhancing geospatial visualizations.
    
-   [cartopy](https://scitools.org.uk/cartopy/docs/latest/) A library for geospatial data processing.
    
-   [shapely](https://shapely.readthedocs.io/en/stable/index.html) A library for manipulation and analysis of geometric objects.
    

These libraries collectively enable the download, processing, analysis, and visualization of geospatial and numerical data.

```python
# Packages for downloading data and managing files
import os
import shutil
import pooch

# Packages for working with numerical data and tables
import numpy as np
import pandas as pd

# Packages for handling geospatial maps and data
import rioxarray as rxr
import xarray as xr
import rasterio
from rasterio.enums import Resampling

# Package for calculating flood damages
from damagescanner.core import RasterScanner

# Packages used for plotting maps
import matplotlib.pyplot as plt
import contextily as ctx
from pyproj import Transformer
```

### Create the directory structure

In order for this workflow to work even if you download and use just this notebook, we need to have the directory structure for accessing and storing data. If you have already executed the hazard assessment workflow for coastal flooding, you would already have created the workflow folder `FLOOD_COASTAL_hazard` where the hazard data is stored. We create an additional folder for the risk workflow, called `FLOOD_COASTAL_risk`.

```python
# Define folder containing hazard data
hazard_folder = 'FLOOD_COASTAL_hazard'
hazard_data_dir = os.path.join(hazard_folder, f'data_{areaname}')
```

```python
# Define the folder for the risk workflow
workflow_folder = 'FLOOD_COASTAL_risk'

# Check if the workflow folder exists, if not, create it
if not os.path.exists(workflow_folder):
    os.makedirs(workflow_folder)
```

```python
# Define directories for data and results within the previously defined workflow folder
data_general_dir = os.path.join(workflow_folder,f'data_GENERAL')
data_dir = os.path.join(workflow_folder,f'data_{areaname}')
results_dir = os.path.join(workflow_folder, f'results_{areaname}')
plot_dir = os.path.join(workflow_folder, f'plot_{areaname}')

if not os.path.exists(data_general_dir):
    os.makedirs(data_general_dir)
if not os.path.exists(data_dir):
    os.makedirs(data_dir)
if not os.path.exists(results_dir):
    os.makedirs(results_dir)
if not os.path.exists(plot_dir):
    os.makedirs(plot_dir)
```

# Download and explore the data

## Hazard data - coastal flood maps

As default option, we use the potential coastal flood depth maps from the [Global Flood Maps dataset](https://planetarycomputer.microsoft.com/dataset/deltares-floods), that were downloaded using the hazard assessment workflow for coastal floods.

Below we load the floodmaps and visualize them to check the contents.

```python
floodmaps_path = os.path.join(hazard_data_dir,f'floodmaps_all_{areaname}.nc')
floodmaps = xr.open_dataset(floodmaps_path)
floodmaps.rio.write_crs("epsg:3035", inplace=True)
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
    inun           (return_period, year, y, x) float32 ...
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
        
        ...
        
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
        [4760772 values with dtype=float32]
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
    

```python
# make a plot of the first map in the dataset
fig, ax = plt.subplots(figsize=(7, 7))
floodmaps.isel(year=0,return_period=0)['inun'].plot(ax=ax,cmap='Blues',vmax=5)
ctx.add_basemap(ax=ax,crs=floodmaps.rio.crs,source=ctx.providers.CartoDB.Positron, attribution_size=6)
ax.set_title(f'{floodmaps.year.values[0]} \n 1 in {floodmaps.return_period.values[0]} years extreme event',fontsize=12)
```

```myst-ansi
Text(0.5, 1.0, '2018 \n 1 in 2 years extreme event')
```

![../../../../\_images/9a486547e85de1701057fa53752fca12603356fd626633405f0f511c4aed62d6.png](https://handbook.climaax.eu/_images/9a486547e85de1701057fa53752fca12603356fd626633405f0f511c4aed62d6.png)

Based on the hazard map extent we will define the coordinates of the area of interest (in projected coordinates, EPSG:3035).

```python
bbox = [np.min(floodmaps.x.values),np.min(floodmaps.y.values),np.max(floodmaps.x.values),np.max(floodmaps.y.values)]
bbox
```

```myst-ansi
[3425440.9274107153,
 2606598.6145530045,
 3473842.2071895604,
 2657042.8054913464]
```

```python
# convert to global spherical coordinates (WGS84)
transformer = Transformer.from_crs(floodmaps.rio.crs, "EPSG:4326")
bbox_global = list(transformer.transform(bbox[0],bbox[1])) + list(transformer.transform(bbox[2],bbox[3]))
bbox_global
```

```myst-ansi
[51.24470979029895,
 -15.122934541142772,
 51.80303346766081,
 -14.666004092793864]
```

## Exposure - land-use data

Next we need the information on land use. We will download the land use dataset from the JRC data portal, a copy of the dataset will be saved locally for ease of access. In this notebook we use the land use maps with 100 m resolution. The land use maps can also be downloaded manually from the [JRC portal](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/LUISA/EUROPE/Basemaps/LandUse/2018/LATEST/).

```python
landuse_res = 100 # choose resolution (options: 50 or 100 m)
luisa_filename = f'LUISA_Basemap_2018_{landuse_res}m_rev0726.tif'

# Check if land use dataset has not yet been downloaded
if  not os.path.isfile(os.path.join(data_general_dir,luisa_filename)):
    # Define the URL for the LUISA basemap and download it
    url = f'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/LUISA/EUROPE/Basemaps/LandUse/2018/LATEST/{luisa_filename}'
    pooch.retrieve(
        url=url,
        known_hash=None,  # Hash value is not provided
        path=data_general_dir,    # Save the file to the specified data directory
        fname=luisa_filename  # Save the file with a specific name
    )
else:
    print(f'Land use dataset already downloaded at {data_general_dir}/{luisa_filename}')
```

The Land use data is saved into the local data directory. The data shows on a 100 by 100 meter resolution what the land use is for Europe in 2018. The land use encompasses various types of urban areas, natural land, agricultural fields, infrastructure and waterbodies. This will be used as the first exposure layer in the risk assessment.

```python
# Define the filename for the land use map based on the specified data directory
filename_land_use = f'{data_general_dir}/{luisa_filename}'

# Open the land use map raster 
land_use = rxr.open_rasterio(filename_land_use)

# Display the opened land use map
land_use
```

```
<xarray.DataArray (band: 1, y: 46000, x: 65000)> Size: 12GB
[2990000000 values with dtype=int32]
Coordinates:
  * band         (band) int64 8B 1
  * x            (x) float64 520kB 9e+05 9.002e+05 9.002e+05 ... 7.4e+06 7.4e+06
  * y            (y) float64 368kB 5.5e+06 5.5e+06 5.5e+06 ... 9.002e+05 9e+05
    spatial_ref  int64 8B 0
Attributes:
    AREA_OR_POINT:  Area
    _FillValue:     0
    scale_factor:   1.0
    add_offset:     0.0
```

xarray.DataArray

-   band: 1
-   y: 46000
-   x: 65000

-   ...
    
    ```
    [2990000000 values with dtype=int32]
    ```
    
-   [x] Coordinates: (4)
    
    -   band
        
        (band)
        
        int64
        
        1
        
        [ ] [ ] 
        
        ```
        array([1])
        ```
        
    -   x
        
        (x)
        
        float64
        
        9e+05 9.002e+05 ... 7.4e+06 7.4e+06
        
        [ ] [ ] 
        
        ```
        array([ 900050.,  900150.,  900250., ..., 7399750., 7399850., 7399950.])
        ```
        
    -   y
        
        (y)
        
        float64
        
        5.5e+06 5.5e+06 ... 9.002e+05 9e+05
        
        [ ] [ ] 
        
        ```
        array([5499950., 5499850., 5499750., ...,  900250.,  900150.,  900050.])
        ```
        
    -   spatial\_ref
        
        ()
        
        int64
        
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
        
        900000.0 100.0 0.0 5500000.0 0.0 -100.0
        
        ```
        array(0)
        ```
        
    
-   [ ] Indexes: (3)
    
    -   band
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([1], dtype='int64', name='band'))
        ```
        
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([ 900050.0,  900150.0,  900250.0,  900350.0,  900450.0,  900550.0,
                900650.0,  900750.0,  900850.0,  900950.0,
               ...
               7399050.0, 7399150.0, 7399250.0, 7399350.0, 7399450.0, 7399550.0,
               7399650.0, 7399750.0, 7399850.0, 7399950.0],
              dtype='float64', name='x', length=65000))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([5499950.0, 5499850.0, 5499750.0, 5499650.0, 5499550.0, 5499450.0,
               5499350.0, 5499250.0, 5499150.0, 5499050.0,
               ...
                900950.0,  900850.0,  900750.0,  900650.0,  900550.0,  900450.0,
                900350.0,  900250.0,  900150.0,  900050.0],
              dtype='float64', name='y', length=46000))
        ```
        
    
-   [x] Attributes: (4)
    
    AREA\_OR\_POINT :
    
    Area
    
    \_FillValue :
    
    0
    
    scale\_factor :
    
    1.0
    
    add\_offset :
    
    0.0
    

The land use dataset needs to be clipped to the area of interest. For visualization purposes, each land use type is then assigned a color. Land use plot shows us the variation in land use over the area of interest.

```python
# Set the coordinate reference system (CRS) for the land use map to EPSG:3035
land_use.rio.write_crs(3035, inplace=True)

# Clip the land use map to the specified bounding box and CRS
land_use_local = land_use.rio.clip_box(*bbox, crs=floodmaps.rio.crs)

# File to store the local land use map
landuse_map = os.path.join(data_dir, f'land_use_{areaname}.tif') 

# Save the clipped land use map
with rasterio.open(
    landuse_map,
    'w',
    driver='GTiff',
    height=land_use_local.shape[1],
    width=land_use_local.shape[2],
    count=1,
    dtype=str(land_use_local.dtype),
    crs=land_use_local.rio.crs,
    transform=land_use_local.rio.transform()
) as dst:
    # Write the data array values to the rasterio dataset
    dst.write(land_use_local.values)
```

```python
# Plotting

# Define values and colors for different land use classes
LUISA_values = [1111, 1121, 1122, 1123, 1130,
                1210, 1221, 1222, 1230, 1241,
                1242, 1310, 1320, 1330, 1410,
                1421, 1422, 2110, 2120, 2130,
                2210, 2220, 2230, 2310, 2410,
                2420, 2430, 2440, 3110, 3120,
                3130, 3210, 3220, 3230, 3240,
                3310, 3320, 3330, 3340, 3350,
                4000, 5110, 5120, 5210, 5220,
                5230]

LUISA_colors = ["#8c0000", "#dc0000", "#ff6969", "#ffa0a0", "#14451a",
                "#cc10dc", "#646464", "#464646", "#9c9c9c", "#828282",
                "#4e4e4e", "#895a44", "#a64d00", "#cd8966", "#55ff00",
                "#aaff00", "#ccb4b4", "#ffffa8", "#ffff00", "#e6e600",
                "#e68000", "#f2a64d", "#e6a600", "#e6e64d", "#c3cd73",
                "#ffe64d", "#e6cc4d", "#f2cca6", "#38a800", "#267300",
                "#388a00", "#d3ffbe", "#cdf57a", "#a5f57a", "#89cd66",
                "#e6e6e6", "#cccccc", "#ccffcc", "#000000", "#ffffff",
                "#7a7aff", "#00b4f0", "#50dcf0", "#00ffa6", "#a6ffe6",
                "#e6f2ff"]

# Plot the land use map using custom levels and colors
land_use_local.plot(levels=LUISA_values, colors=LUISA_colors, figsize=(10, 8))

# Set the title for the plot
plt.title('LUISA Land Cover for the defined area');
```

![../../../../\_images/fb443bdf9416a709e2fff9130be94f43676b417da86b26db07c816f506bd2bcb.png](https://handbook.climaax.eu/_images/fb443bdf9416a709e2fff9130be94f43676b417da86b26db07c816f506bd2bcb.png)

## Vulnerability - damage curves for land use

We will use damage curve files from the JRC that are already available in the GitHub repository folder. See the Handbook page on [vulnerability curves](https://handbook.climaax.eu/resources/FAQ/vulnerability_curves.html) for more information.

```python
# Import damage curves of the JRC from a CSV file into a pandas DataFrame
JRC_curves = pd.read_csv(os.path.join('../00_Input_files_for_damage_analysis','JRC_damage_curves.csv'), index_col=0)

# Plot the JRC depth-damage curves
JRC_curves.plot()

# Set the title and labels for the plot
plt.title('JRC depth-damage curves for different damage classes');
plt.xlabel('Flood depth [m]');
plt.ylabel('Damage ratio [%]');
```

![../../../../\_images/2704288911be8f297f94141de0b365dc6f744b71ae96143525075bb9f8173c8a.png](https://handbook.climaax.eu/_images/2704288911be8f297f94141de0b365dc6f744b71ae96143525075bb9f8173c8a.png)

# Processing data

The maps of flooding and land use can be combined to assess multipe types of risk from coastal flooding in a region. This way we can estimate the exposure of infrastructure and economic assets to coastal floods. In this section we will align the resolutions of the datasets, prepare vulnerability curvers and calculate the damage maps.

## Combining datasets with different resolution

Before we can calculate risk indices, we will prepare the data by aligning the spatial resolution of the datasets and by calculating the vulnerability curves for economic damages based on specified information.

The flood and land use datasets have different spatial resolutions. Flood extent maps are at a resolution of 30-75 m (resolution varies with latitude), while land use data is at a constant 100 m (or 50 m) resolution. We can bring them to the same resolution. It is preferable to interpolate the flood map onto the land use grid (and not the other way around), because land use is defined in terms of discrete values and on a more convenient regularly spaced grid. We will interpolate the flood data onto the land use map grid in order to be able to calculate the damages.

```python
# Reproject the flood map to match the resolution and extent of the land use map
years = floodmaps.year.values.tolist() # available scenario years
rps = floodmaps.return_period.values.tolist() # available return periods

for year in years:
    for rp in rps:
        ori_map = floodmaps['inun'].sel(year=year,return_period=rp)
        new_map = ori_map.rio.reproject_match(land_use_local, resampling=Resampling.bilinear); del ori_map
        ds = new_map.to_dataset(); del new_map
        ds = ds.expand_dims(dim={'year':1,'return_period':1})

        if (year==years[0]) & (rp==rps[0]):
            floodmaps_resampled = ds
        else:
            floodmaps_resampled = floodmaps_resampled.merge(ds)
```

```python
# check the new resolution of the floodmap (should be equivalent to the land use map resolution)
floodmaps_resampled.rio.resolution()
```

```myst-ansi
(100.0, -100.0)
```

We will save the resampled flood maps as raster files locally, so that we can more easily use them as input to calculate economic damages.

```python
# Create GeoTIFF files for the resampled flood maps
tif_dir = os.path.join(data_dir,f'floodmaps_resampled')
if not os.path.isdir(tif_dir): os.makedirs(tif_dir)
```

```python
for year in years:
    for rp in rps:
        data_tif = floodmaps_resampled['inun'].sel(year=year,return_period=rp,drop=True)
        with rasterio.open(
            f'{tif_dir}/floodmap_resampled_{areaname}_{year}_rp{rp:04d}.tif',  
            'w',
            driver='GTiff',
            height=data_tif.shape[0],
            width=data_tif.shape[1],
            count=1,                    
            dtype=str(data_tif.dtype),
            crs=data_tif.rio.crs,
            transform=data_tif.rio.transform(),
        ) as dst:
            # Write the data array values to the rasterio dataset
            dst.write(data_tif.values,indexes=1)
```

## Linking land use types to economic damages

In order to assess the potential damage done by the flooding in a given scenario, we also need to assign a monetary value to the land use categories. We define this as the potential loss in €/m². The calculation of economic value for different land use types is made with help of an accompanying template (`LUISA_damage_info_curves.xlsx`).

```python
damage_info_file = f'LUISA_damage_info_curves_{areaname}.xlsx'
template_file = os.path.join('..','00_Input_files_for_damage_analysis','LUISA_damage_info_curves_template.xlsx')
shutil.copyfile(template_file,os.path.join(data_dir,damage_info_file))
```

```myst-ansi
'FLOOD_COASTAL_risk/data_La_Rochelle/LUISA_damage_info_curves_La_Rochelle.xlsx'
```

Tip

Please go to the newly created file and adjust the information on the GDP per capita in the first line of the Excel sheet. See the Handbook page on [maximum damage estimation](https://handbook.climaax.eu/resources/FAQ/maximum_damages.html) for more information about the spreadsheet and calculations.

```python
# Read damage curve information from an Excel file into a pandas DataFrame
LUISA_info_damage_curve = pd.read_excel(os.path.join(data_dir,damage_info_file), index_col=0)

# Extract the 'total €/m²' column to get the maximum damage for reconstruction
maxdam = pd.DataFrame(LUISA_info_damage_curve['total €/m²'])

# Save the maximum damage values to a CSV file
maxdam_path = os.path.join(data_dir, f'maxdam_luisa.csv')
maxdam.to_csv(maxdam_path)

# Display the first 10 rows of the resulting DataFrame to view the result
maxdam.head(10)
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>total €/m²</th></tr><tr><th>Land use code</th><th></th></tr></thead><tbody><tr><th>1111</th><td>600.269784</td></tr><tr><th>1121</th><td>414.499401</td></tr><tr><th>1122</th><td>245.022999</td></tr><tr><th>1123</th><td>69.919184</td></tr><tr><th>1130</th><td>0.000000</td></tr><tr><th>1210</th><td>405.238393</td></tr><tr><th>1221</th><td>40.417363</td></tr><tr><th>1222</th><td>565.843080</td></tr><tr><th>1230</th><td>242.504177</td></tr><tr><th>1241</th><td>565.843080</td></tr></tbody></table>

```python
# Create a new DataFrame for damage_curves_luisa by copying JRC_curves
damage_curves_luisa = JRC_curves.copy()

# Drop all columns in the new DataFrame
damage_curves_luisa.drop(damage_curves_luisa.columns, axis=1, inplace=True)

# Define building types for consideration
building_types = ['residential', 'commercial', 'industrial']

# For each land use class in maxdamage, create a new damage curve
for landuse in maxdam.index:
    # Find the ratio of building types in the class
    ratio = LUISA_info_damage_curve.loc[landuse, building_types].values

    # Create a new curve based on the ratios and JRC_curves
    damage_curves_luisa[landuse] = ratio[0] * JRC_curves.iloc[:, 0] + \
                                   ratio[1] * JRC_curves.iloc[:, 1] + \
                                   ratio[2] * JRC_curves.iloc[:, 2]

# Save the resulting damage curves to a CSV file
curve_path = os.path.join(data_dir, 'curves.csv')
damage_curves_luisa.to_csv(curve_path)    

# Plot the vulnerability curves for the first 10 land cover types
damage_curves_luisa.iloc[:, 0:10].plot()
plt.title('Vulnerability curves for flood damages for the LUISA land cover types');
plt.ylabel('Damage (%)');
plt.xlabel('Inundation depth (m)');
```

![../../../../\_images/6fad51bfc5079a754190b678a41ef82252b90c4b4ee7cf61994fff00fecf9084.png](https://handbook.climaax.eu/_images/6fad51bfc5079a754190b678a41ef82252b90c4b4ee7cf61994fff00fecf9084.png)

## Calculate potential economic damage to infrastructure using DamageScanner

Now that we have all pieces of the puzzle in place, we can perform the risk calculation. For this we are using the [DamageScanner](https://damagescanner.readthedocs.io/en/latest/index.html) python library which allows for an easy damage calculation.

The DamageScanner takes the following data:

-   The clipped and resampled flood map
    
-   The clipped land use map
    
-   The vulnerability curves per land use category
    
-   A table of maximum damages per land use category
    

We can perform the damage calculations for all scenarios and return periods now:

```python
for year in years:
    for rp in rps:
        inun_map = os.path.join(tif_dir, f'floodmap_resampled_{areaname}_{year}_rp{rp:04}.tif') # Define file path for the flood map input 

        # Do the damage calculation and save the results
        loss_df = RasterScanner(landuse_map,
                                inun_map,
                                curve_path,
                                maxdam_path, 
                                save = True, 
                                nan_value = None, 
                                scenario_name= '{}/flood_scenario_{}_{}_rp{:04}'.format(results_dir,areaname,year,rp),
                                dtype = np.int64)
        loss_df_renamed = loss_df[0].rename(columns={"damages": "{}_rp{:04}".format(year,rp)})
        
        if (year==years[0]) & (rp==rps[0]):
            loss_df_all = loss_df_renamed
        else:
            loss_df_all = pd.concat([loss_df_all, loss_df_renamed], axis=1)
```

Now the dataframe _loss\_df\_all_ contains the results of damage calculations for all scenarios and return periods. We will format this dataframe for easier interpretation:

```python
# Obtain the LUISA legend and add it to the table of damages
LUISA_legend = LUISA_info_damage_curve['Description']

# Convert the damages to million euros
loss_df_all_mln = loss_df_all / 10**6

# Combine loss_df with LUISA_legend
category_damage = pd.concat([LUISA_legend, (loss_df_all_mln)], axis=1)

# Sort the values by damage in descending order (based on the column with the highest damages)
category_damage.sort_values(by=category_damage.columns[-1], ascending=False, inplace=True)

category_damage=category_damage.round(1)

# Display the resulting DataFrame (top 10 rows)
category_damage.head(10)
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Description</th><th>2018_rp0002</th><th>2018_rp0005</th><th>2018_rp0010</th><th>2018_rp0050</th><th>2018_rp0100</th><th>2018_rp0250</th><th>2050_rp0002</th><th>2050_rp0005</th><th>2050_rp0010</th><th>2050_rp0050</th><th>2050_rp0100</th><th>2050_rp0250</th></tr></thead><tbody><tr><th>2110</th><td>Non irrigated arable land</td><td>2033.2</td><td>2324.2</td><td>2561.1</td><td>3147.3</td><td>3421.5</td><td>3807.6</td><td>2270.3</td><td>2580.6</td><td>2825.2</td><td>3442.1</td><td>3733.9</td><td>4131.6</td></tr><tr><th>2310</th><td>Pastures</td><td>663.2</td><td>849.2</td><td>986.1</td><td>1322.3</td><td>1524.3</td><td>1736.2</td><td>817.6</td><td>995.7</td><td>1137.3</td><td>1534.2</td><td>1694.8</td><td>1906.9</td></tr><tr><th>4000</th><td>Wetlands</td><td>1337.7</td><td>1434.8</td><td>1510.2</td><td>1670.1</td><td>1740.8</td><td>1827.4</td><td>1416.4</td><td>1514.8</td><td>1582.7</td><td>1744.8</td><td>1811.8</td><td>1889.5</td></tr><tr><th>1111</th><td>High density urban fabric</td><td>294.1</td><td>421.2</td><td>512.5</td><td>790.5</td><td>936.7</td><td>1174.9</td><td>405.0</td><td>521.9</td><td>629.0</td><td>948.1</td><td>1134.1</td><td>1347.2</td></tr><tr><th>1121</th><td>Medium density urban fabric</td><td>364.6</td><td>453.6</td><td>521.7</td><td>696.3</td><td>786.1</td><td>910.5</td><td>435.7</td><td>525.8</td><td>602.5</td><td>791.1</td><td>884.9</td><td>1016.2</td></tr><tr><th>1210</th><td>Industrial or commercial units</td><td>230.0</td><td>274.5</td><td>309.0</td><td>396.0</td><td>438.6</td><td>493.1</td><td>268.0</td><td>314.6</td><td>349.7</td><td>443.8</td><td>485.6</td><td>542.8</td></tr><tr><th>1122</th><td>Low density urban fabric</td><td>219.8</td><td>265.3</td><td>298.7</td><td>388.0</td><td>428.2</td><td>493.5</td><td>257.1</td><td>300.4</td><td>339.0</td><td>431.1</td><td>483.8</td><td>541.2</td></tr><tr><th>2420</th><td>Complex cultivation patterns</td><td>229.5</td><td>258.3</td><td>279.8</td><td>332.5</td><td>371.1</td><td>405.5</td><td>252.8</td><td>280.9</td><td>302.2</td><td>372.8</td><td>399.2</td><td>432.7</td></tr><tr><th>1123</th><td>Isolated or very low density urban fabric</td><td>148.2</td><td>175.4</td><td>196.4</td><td>251.1</td><td>278.8</td><td>315.3</td><td>170.3</td><td>197.7</td><td>221.1</td><td>280.1</td><td>307.9</td><td>341.8</td></tr><tr><th>2210</th><td>Vineyards</td><td>147.9</td><td>161.7</td><td>171.7</td><td>197.4</td><td>215.4</td><td>235.3</td><td>159.0</td><td>172.3</td><td>182.2</td><td>216.3</td><td>231.5</td><td>251.6</td></tr></tbody></table>

## Plot the results

Now we can plot the damages to get a spatial view of what places can potentially be most affected economically. To do this, first the damage maps for all scenarios will be loaded into memory and formatted:

```python
# load all damage maps and merge into one dataset
for year in years:
    for rp in rps:
        damagemap = rxr.open_rasterio('{}/flood_scenario_{}_{}_rp{:04}_damagemap.tif'.format(results_dir,areaname,year,rp)).squeeze()
        damagemap = damagemap.where(damagemap > 0)/10**6
        damagemap.load()
        
        # prepare for merging
        damagemap.name = 'damages'
        damagemap = damagemap.assign_coords(year=year);
        damagemap = damagemap.assign_coords(return_period=rp); 
        ds = damagemap.to_dataset(); del damagemap
        ds = ds.expand_dims(dim={'year':1,'return_period':1})

        # merge
        if (year==years[0]) & (rp==rps[0]):
            damagemap_all = ds
        else:
            damagemap_all = damagemap_all.merge(ds)
damagemap_all.x.attrs['long_name'] = 'X coordinate'; damagemap_all.x.attrs['units'] = 'm'
damagemap_all.y.attrs['long_name'] = 'Y coordinate'; damagemap_all.y.attrs['units'] = 'm'
damagemap_all.load()
```

```
<xarray.Dataset> Size: 24MB
Dimensions:        (x: 485, y: 506, year: 2, return_period: 6)
Coordinates:
  * x              (x) float64 4kB 3.425e+06 3.426e+06 ... 3.474e+06 3.474e+06
  * y              (y) float64 4kB 2.657e+06 2.657e+06 ... 2.607e+06 2.607e+06
  * year           (year) int64 16B 2018 2050
  * return_period  (return_period) int64 48B 2 5 10 50 100 250
    band           int64 8B 1
    spatial_ref    int64 8B 0
Data variables:
    damages        (year, return_period, y, x) float64 24MB nan nan ... nan nan
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   x: 485
    -   y: 506
    -   year: 2
    -   return\_period: 6
    
-   [x] Coordinates: (6)
    
    -   x
        
        (x)
        
        float64
        
        3.425e+06 3.426e+06 ... 3.474e+06
        
        [ ] [ ] 
        
        long\_name :
        
        X coordinate
        
        units :
        
        m
        
        ```
        array([3425450., 3425550., 3425650., ..., 3473650., 3473750., 3473850.])
        ```
        
    -   y
        
        (y)
        
        float64
        
        2.657e+06 2.657e+06 ... 2.607e+06
        
        [ ] [ ] 
        
        long\_name :
        
        Y coordinate
        
        units :
        
        m
        
        ```
        array([2657050., 2656950., 2656850., ..., 2606750., 2606650., 2606550.])
        ```
        
    -   year
        
        (year)
        
        int64
        
        2018 2050
        
        [ ] [ ] 
        
        ```
        array([2018, 2050])
        ```
        
    -   return\_period
        
        (return\_period)
        
        int64
        
        2 5 10 50 100 250
        
        [ ] [ ] 
        
        ```
        array([  2,   5,  10,  50, 100, 250])
        ```
        
    -   band
        
        ()
        
        int64
        
        1
        
        [ ] [ ] 
        
        ```
        array(1)
        ```
        
    -   spatial\_ref
        
        ()
        
        int64
        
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
        
        3425400.0 100.0 0.0 2657100.0 0.0 -100.0
        
        ```
        array(0)
        ```
        
    
-   [x] Data variables: (1)
    
    -   damages
        
        (year, return\_period, y, x)
        
        float64
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        ```
        array([[[[     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 ...,
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan]],
        
                [[     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
        ...
                 [     nan,      nan,      nan, ..., 0.032274, 0.058877,
                  0.034544],
                 [     nan,      nan,      nan, ..., 0.128754, 0.110945,
                  0.044624],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan]],
        
                [[     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan],
                 ...,
                 [     nan,      nan,      nan, ..., 0.066494, 0.109755,
                  0.091757],
                 [     nan,      nan,      nan, ..., 0.141446, 0.151193,
                  0.102851],
                 [     nan,      nan,      nan, ...,      nan,      nan,
                       nan]]]])
        ```
        
    
-   [ ] Indexes: (4)
    
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([3425450.0, 3425550.0, 3425650.0, 3425750.0, 3425850.0, 3425950.0,
               3426050.0, 3426150.0, 3426250.0, 3426350.0,
               ...
               3472950.0, 3473050.0, 3473150.0, 3473250.0, 3473350.0, 3473450.0,
               3473550.0, 3473650.0, 3473750.0, 3473850.0],
              dtype='float64', name='x', length=485))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2657050.0, 2656950.0, 2656850.0, 2656750.0, 2656650.0, 2656550.0,
               2656450.0, 2656350.0, 2656250.0, 2656150.0,
               ...
               2607450.0, 2607350.0, 2607250.0, 2607150.0, 2607050.0, 2606950.0,
               2606850.0, 2606750.0, 2606650.0, 2606550.0],
              dtype='float64', name='y', length=506))
        ```
        
    -   year
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2018, 2050], dtype='int64', name='year'))
        ```
        
    -   return\_period
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2, 5, 10, 50, 100, 250], dtype='int64', name='return_period'))
        ```
        
    
-   [ ] Attributes: (0)
    

Now we can plot the damage maps to compare:

```python
damagemap_all.isel(year=-1,return_period=-1)
```

```
<xarray.Dataset> Size: 2MB
Dimensions:        (x: 485, y: 506)
Coordinates:
  * x              (x) float64 4kB 3.425e+06 3.426e+06 ... 3.474e+06 3.474e+06
  * y              (y) float64 4kB 2.657e+06 2.657e+06 ... 2.607e+06 2.607e+06
    year           int64 8B 2050
    return_period  int64 8B 250
    band           int64 8B 1
    spatial_ref    int64 8B 0
Data variables:
    damages        (y, x) float64 2MB nan nan nan nan nan ... nan nan nan nan
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   x: 485
    -   y: 506
    
-   [x] Coordinates: (6)
    
    -   x
        
        (x)
        
        float64
        
        3.425e+06 3.426e+06 ... 3.474e+06
        
        [ ] [ ] 
        
        long\_name :
        
        X coordinate
        
        units :
        
        m
        
        ```
        array([3425450., 3425550., 3425650., ..., 3473650., 3473750., 3473850.])
        ```
        
    -   y
        
        (y)
        
        float64
        
        2.657e+06 2.657e+06 ... 2.607e+06
        
        [ ] [ ] 
        
        long\_name :
        
        Y coordinate
        
        units :
        
        m
        
        ```
        array([2657050., 2656950., 2656850., ..., 2606750., 2606650., 2606550.])
        ```
        
    -   year
        
        ()
        
        int64
        
        2050
        
        [ ] [ ] 
        
        ```
        array(2050)
        ```
        
    -   return\_period
        
        ()
        
        int64
        
        250
        
        [ ] [ ] 
        
        ```
        array(250)
        ```
        
    -   band
        
        ()
        
        int64
        
        1
        
        [ ] [ ] 
        
        ```
        array(1)
        ```
        
    -   spatial\_ref
        
        ()
        
        int64
        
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
        
        3425400.0 100.0 0.0 2657100.0 0.0 -100.0
        
        ```
        array(0)
        ```
        
    
-   [x] Data variables: (1)
    
    -   damages
        
        (y, x)
        
        float64
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        ```
        array([[     nan,      nan,      nan, ...,      nan,      nan,      nan],
               [     nan,      nan,      nan, ...,      nan,      nan,      nan],
               [     nan,      nan,      nan, ...,      nan,      nan,      nan],
               ...,
               [     nan,      nan,      nan, ..., 0.066494, 0.109755, 0.091757],
               [     nan,      nan,      nan, ..., 0.141446, 0.151193, 0.102851],
               [     nan,      nan,      nan, ...,      nan,      nan,      nan]])
        ```
        
    
-   [ ] Indexes: (2)
    
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([3425450.0, 3425550.0, 3425650.0, 3425750.0, 3425850.0, 3425950.0,
               3426050.0, 3426150.0, 3426250.0, 3426350.0,
               ...
               3472950.0, 3473050.0, 3473150.0, 3473250.0, 3473350.0, 3473450.0,
               3473550.0, 3473650.0, 3473750.0, 3473850.0],
              dtype='float64', name='x', length=485))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2657050.0, 2656950.0, 2656850.0, 2656750.0, 2656650.0, 2656550.0,
               2656450.0, 2656350.0, 2656250.0, 2656150.0,
               ...
               2607450.0, 2607350.0, 2607250.0, 2607150.0, 2607050.0, 2606950.0,
               2606850.0, 2606750.0, 2606650.0, 2606550.0],
              dtype='float64', name='y', length=506))
        ```
        
    
-   [ ] Attributes: (0)
    

```python
# select return periods to plot
rps_sel = [2,10,100]

# Plot damage maps for different scenarios and return periods
fig,axs = plt.subplots(figsize=(10, 10/len(rps_sel)*2),nrows=len(years),ncols=len(rps_sel),constrained_layout=True,sharex=True,sharey=True)

# define limits for the damage axis based on the map with highest damages
vrange = [0,np.nanmax(damagemap_all.isel(year=-1,return_period=-1)['damages'].values)]

#subfigs = fig.subfigures(len(years), 1)
for yy,year in enumerate(years):
    for rr,rp in enumerate(rps_sel):
        # Plot the damagemap with a color map representing damages and a color bar
        bs=damagemap_all.sel(year=year,return_period=rp)['damages'].plot(ax=axs[yy,rr], vmin=vrange[0], vmax=vrange[1], cmap='Reds', add_colorbar=False)
        
        ctx.add_basemap(axs[yy,rr],crs=damagemap_all.rio.crs.to_string(),source=ctx.providers.CartoDB.Positron, attribution_size=6) # add basemap
        axs[yy,rr].set_title(f'{year} \n 1 in {rp} years extreme event',fontsize=12)
        if rr>0:
            axs[yy,rr].yaxis.label.set_visible(False)
        if yy==0:
            axs[yy,rr].xaxis.label.set_visible(False)

fig.colorbar(bs,ax=axs[:],orientation="vertical",pad=0.01,shrink=0.9,aspect=30).set_label(label=f'Damage [mln. €]',size=14)  
fig.suptitle('Coastal flood damages for extreme sea water level scenarios',fontsize=12);

fileout = os.path.join(plot_dir,'Result_map_{}_damages_overview.png'.format(areaname))
fig.savefig(fileout) 
```

![../../../../\_images/948d63e8e84c3b3d2591b0cd8a42e3a03a10420cd72ef7bcf9c347a48e2b4aea.png](https://handbook.climaax.eu/_images/948d63e8e84c3b3d2591b0cd8a42e3a03a10420cd72ef7bcf9c347a48e2b4aea.png)

To get a better indication of why certain areas are damaged more than others, we can also plot the floodmap and land use maps in one figure for a given return period.

```python
# Select year and return period to plot:
year = 2050
rp = 100

# load damage map
damagemap = rxr.open_rasterio('{}/flood_scenario_{}_{}_rp{:04}_damagemap.tif'.format(results_dir,areaname,year,rp))
damagemap = damagemap.where(damagemap > 0)/10**6
```

```python
fig, ([ax1, ax2, ax3]) = plt.subplots(figsize=(13, 4),nrows=1,ncols=3,sharex=True,sharey=True,layout='constrained')

# Plot flood damages on the first plot
damagemap.plot(ax=ax1, cmap='Reds', cbar_kwargs={'label': "Damage [mln. €]",'pad':0.01,'shrink':0.95,'aspect':30})
ax1.set_title(f'Flood damages for 1 in {rp} year return period')
ax1.set_xlabel('X coordinate in the projection'); ax1.set_ylabel('Y coordinate in the projection')

# Plot inundation depth on the second plot
floodmaps_resampled.sel(year=year,return_period=rp)['inun'].plot(ax=ax2, cmap='Blues', cbar_kwargs={'label': "Inundation depth [m]",'pad':0.01,'shrink':0.95,'aspect':30})
ax2.set_title(f'Flood depth for 1 in {rp} years extreme event')
ax2.set_xlabel('X coordinate in the projection'); ax2.set_ylabel('Y coordinate in the projection')
ax2.yaxis.label.set_visible(False)

# Plot land use on the third plot with custom colors
land_use_local.plot(ax=ax3, levels=LUISA_values, colors=LUISA_colors, cbar_kwargs={'label': "Land use class [-]",'pad':0.01,'shrink':0.95,'aspect':30})
ax3.set_title('LUISA Land Cover for the defined area')
ax3.set_xlabel('X coordinate in the projection'); ax3.set_ylabel('Y coordinate in the projection')
ax3.yaxis.label.set_visible(False)

plt.suptitle('Flood maps for extreme sea water level scenarios in ' + f'year {year}',fontsize=12)

# Add a map background to each plot using Contextily
ctx.add_basemap(ax1, crs=damagemap.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
ctx.add_basemap(ax2, crs=floodmaps_resampled.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
ctx.add_basemap(ax3, crs=land_use_local.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)

# Display the plot
plt.show()

fileout = os.path.join(plot_dir,'Result_map_{}_{}_rp{:04}.png'.format(areaname,year,rp))
fig.savefig(fileout)
```

![../../../../\_images/82cb3e35a8c27ffcd049b15780de6b546f4842e28adea2fbf976b3b0bfc55320.png](https://handbook.climaax.eu/_images/82cb3e35a8c27ffcd049b15780de6b546f4842e28adea2fbf976b3b0bfc55320.png)

Here we see both the the potential flood depths and the associated economic damages. This overview helps to see which areas carry the most economic risk under the flooding scenarios.

Make sure to check the results and try to explain why high damages do or do not occur in case of high innundation. Find that something is wrong? Reiterate your assumptions made in the `LUISA_damage_info_curves.xlsx` and run the workflow again.

## Conclusions

Now that you were able to calculate damage maps based on flood maps and view the results, it is time to revisit the information about the accuracy and applicability of global flood maps to local contexts (see section **Global Flood Maps dataset and its applicability for local risk assessment** in the risk workflow description).

Consider the following questions:

-   How accurate do you think this result is for your local context? Are there geographical and/or infrastructural factors that make this result less accurate?
    
-   What information are you missing that could make this assessment more accurate?
    
-   What can you already learn from these maps of coastal flood potential and maps of potential damages?
    

Important

In this risk workflow we learned:

-   How to access use European-scale land use datasets.
    
-   How to assign each land use with a vulnerability curve and maximum damage.
    
-   Combining the flood (hazard), land use (exposure), and the vulnerability curves (vulnerability) to obtain an economic damage estimate.
    
-   Understand where damage comes from and how exposure and vulnerability are an important determinant of risk.
    

## Contributors

Applied research institute Deltares (The Netherlands).

Authors of the workflow:  
Natalia Aleksandrova  
Ted Buskop

Global Flood Maps dataset documentation can be found [here](https://planetarycomputer.microsoft.com/dataset/deltares-floods).
