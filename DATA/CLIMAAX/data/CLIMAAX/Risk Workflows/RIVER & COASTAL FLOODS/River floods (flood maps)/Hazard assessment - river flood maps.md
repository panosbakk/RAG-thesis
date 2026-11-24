---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "RIVER & COASTAL FLOODS"
workflow: "River floods (flood maps)"
hierarchy: ["RIVER & COASTAL FLOODS","River floods (flood maps)","Hazard assessment - river flood maps"]
level: 3
title: "Hazard assessment - river flood maps"
url: "https://handbook.climaax.eu/notebooks/workflows/FLOODS/02_River_flooding/Hazard_assessment_FLOOD_RIVER.html"
scraped_at: "2026-11-18T12:06:33.704Z"
code_included: true
---

# Hazard assessment for river flooding using flood maps

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FLOODS](https://github.com/CLIMAAX/FLOODS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this workflow we will map the river flood hazard using widely available European and global datasets. For an overview of the datasets and their limitations please see the [workflow description](https://handbook.climaax.eu/notebooks/workflows/FLOODS/02_River_flooding/Risk_workflow_description_FLOOD_RIVER.html).

[YouTube video player](https://www.youtube-nocookie.com/embed/9TLTR73h1m0?si=lFDWQrDYUjy1tuvE)

In this hazard assessment workflow we will first access and analyze the **JRC’s high-resolution flood maps** to obtain the flood extents under extreme events with different statistical likelihood of occurence (available: 10, 20, 30, 40, 50, 75, 100, 200, 500 year return periods). We retrieve the relevant parts of the flood hazard dataset and explore it in more detail for the region of interest.

Secondly, we will check the likely impact of climate change on the river flood hazard under different climate scenarios by using the **Aqueduct Floods coarse-resolution flood maps**. By comparing flood maps under different climate scenarios we will get a qualitative indication of the effect of climate change on the extreme river dischages resulting in flooding.

Before proceeding with the hazard mapping, please take a moment to learn more about the background of the flood map datasets and learn what you should consider when using these datasets to assess flood risk in a local context:

JRC high-resolution flood hazard maps for Europe in **historical** climate

The high-resolution river flood maps from JRC come at a spatial resolution of 3 arc-seconds (30-75m in Europe depending on latitude). Flood maps are available for various return periods (10, 20, 30, 40, 50, 75, 100, 200, 500 years).

The methodology behind this dataset is documented and can be accessed through this [article](https://doi.org/10.5194/essd-14-1549-2022). We will use the most recently updated version of the dataset (v3) that became available in March 2024.

The dataset only includes the river basins larger than 150km2. The flood modelling in this dataset does not account for man-made protections that may already be in place in populated regions (e.g. dams, levees, dikes). Therefore, it is always important to survey the local circumstances when interpreting the flood maps.

Aqueduct Floods coarse-resolution flood maps - dataset of **future** river flood potential under climate change

This dataset has a resolution of 30 arc-seconds or 300-750m depending on the latitude (in Europe). This dataset includes flood maps for extreme flood events in the baseline climate (ca. 1980) and in the future climates (2030, 2050, 2080 for RCP4.5 and RCP8.5 climate scenarios). The methodology behind this dataset is available in the corresponding [technical note](https://www.wri.org/research/aqueduct-floods-methodology).

This is a global dataset which on a local scale may lead to considerable uncertainty in the results. Please keep the following in mind when interpreting the data from this dataset:

-   The flood maps provide a first indicative estimate and should be interpreted with care.
    
-   Results of all scenarios and all models should be consulted before drawing any conclusions on the potential future changes in flood depth.
    
-   The underlying hydrological model and flood mapping method have a relatively coarse resolution and thus only include local characteristics up to this level of detail. Water management, weirs and sluices are not included in the model.
    
-   The analysis is based on time-series of limited length and thus extreme value analysis for high return periods (50 years and higher) is very uncertain.
    

## Preparation work

### Select area of interest

Before downloading the data, we will define the coordinates of the area of interest. Based on these coordinates we will be able to clip the datasets for further processing, and eventually display hazard and damage maps for the selected area.

To easily define an area in terms of geographical coordinates, you can go to the [Bounding Box Tool](https://boundingbox.klokantech.com/) to select a region and get the coordinates. Make sure to select ‘CSV’ in the lower left corner and copy the values in the brackets below. Next to coordinates, please specify a name for the area which will be used in plots and saved results. Note that the coordinates are specified in WGS84 coordinates (EPSG:4326).

```python
## name the area for saving datasets and plots# specify the coordinates of the bounding box

# Examples:
bbox = [8.480702,52.959337,9.128896,53.216668]; areaname = 'Bremen_Germany'
# bbox = [-1.6,46,-1.05,46.4]; areaname = 'La_Rochelle' 
#bbox = [-8.946851,38.505622,-8.821409,38.563009]; areaname = 'Setubal_Portugal'
#bbox = [12.1,45.1,12.6,45.7]; areaname = 'Venice'
#bbox = [-9.250441,38.354403,-8.618666,38.604761]; areaname = 'Setubal'
```

### Load libraries

Find more info about the libraries used in this workflow here

In this notebook we will use the following Python libraries:

-   [os](https://docs.python.org/3/library/os.html) - Provides a way to interact with the operating system, allowing the creation of directories and file manipulation.
    
-   [pooch](https://www.fatiando.org/pooch/latest/index.html) - A data retrieval and storage utility that simplifies downloading and managing datasets.
    
-   [logging](https://docs.python.org/3/library/logging.html) - event logging system for libraries.
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations in Python, widely used for array operations and mathematical functions.
    
-   [pandas](https://pandas.pydata.org/) - A data manipulation and analysis library, essential for working with structured data in tabular form.
    
-   [rasterio](https://rasterio.readthedocs.io/en/stable/) - A library for reading and writing geospatial raster data, providing functionalities to explore and manipulate raster datasets.
    
-   [rioxarray](https://corteva.github.io/rioxarray/stable/) - An extension of the xarray library that simplifies working with geospatial raster data in GeoTIFF format.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - library for working with labelled multi-dimensional arrays.
    
-   [damagescanner](https://damagescanner.readthedocs.io/en/latest/#) - A library designed for calculating flood damages based on geospatial data, particularly suited for analyzing flood impact.
    
-   [matplotlib](https://matplotlib.org/) - A versatile plotting library in Python, commonly used for creating static, animated, and interactive visualizations.
    
-   [contextily](https://contextily.readthedocs.io/en/latest/) A library for adding basemaps to plots, enhancing geospatial visualizations.
    

These libraries collectively enable the download, processing, analysis, and visualization of geospatial and numerical data, making them crucial for this risk workflow.

```python
# Package for downloading data and managing files
import os
import pooch

# Packages for working with numerical data and tables
import numpy as np
import pandas as pd

# Packages for handling geospatial maps and data
import rioxarray as rxr
import xarray as xr
import rasterio

# Ppackages used for plotting maps
import matplotlib.pyplot as plt
import contextily as ctx
```

### Create the directory structure

In order for this workflow to work even if you download and use just this notebook, we need to set up the directory structure.  
Next cell will create the directory called ‘FLOOD\_RIVER\_hazard’ in the same directory where this notebook is saved.

```python
# Define the folder for the flood workflow
workflow_folder = 'FLOOD_RIVER_hazard'

# Check if the workflow folder exists, if not, create it
if not os.path.exists(workflow_folder):
    os.makedirs(workflow_folder)

general_data_folder = os.path.join(workflow_folder, 'general_data')

# Check if the general data folder exists, if not, create it
if not os.path.exists(general_data_folder):
    os.makedirs(general_data_folder)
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

## Flood hazard mapping based on the JRC’s high-resolution river flood map dataset for present-day scenario

### Download and view the JRC flood map dataset

First we download the flood data for all available return periods.

In the list of **return\_periods**, first value is the return period, and second value is the hash.

Next cell will:

-   create the create the **data** folder inside the notebook folder
    
-   Loop through all return periods and download and unzip each file in the data folder (if the data doesn’t already exist).
    

Data for each return period can also be manually downloaded from [this link](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-EFAS/flood_hazard/) in the JRC data portal.

```python
# Define a list of return periods 
return_periods = [10,50,100,200,500]

# Disable info messages from pooch library to avoid too much output
logger = pooch.get_logger()
#logger.setLevel("WARNING")

# Loop through each return period and download the corresponding flood map
for return_period in return_periods:
    fname = f'Europe_RP{return_period}_filled_depth.tif'
    url = f'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-EFAS/flood_hazard/Europe_RP{return_period}_filled_depth.tif'
    pooch.retrieve(
        url=url,
        known_hash = None,
        path=general_data_folder,
        fname=fname,
    )
```

To check the dataset we select the 500 year return period map

```python
# select first item from the search and open the dataset 
ds = rxr.open_rasterio(f"{general_data_folder}/Europe_RP500_filled_depth.tif")
```

We have opened the first dataset. The extent of the dataset is European, therefore the number of points along latitude and longitude axes is very large. This dataset needs to be clipped to our area of interest and reprojected to local coordinates (to view the maps with distances indicated in meters instead of degrees latitude/longitude).

We can view the contents of the raw dataset.

```python
ds
```

```
<xarray.DataArray (band: 1, y: 51992, x: 110162)> Size: 23GB
[5727542704 values with dtype=float32]
Coordinates:
  * band         (band) int32 4B 1
  * x            (x) float64 881kB -24.54 -24.54 -24.54 ... 67.26 67.26 67.26
  * y            (y) float64 416kB 71.13 71.13 71.13 71.13 ... 27.81 27.81 27.81
    spatial_ref  int32 4B 0
Attributes:
    AREA_OR_POINT:  Area
    _FillValue:     -9999.0
    scale_factor:   1.0
    add_offset:     0.0
```

xarray.DataArray

-   band: 1
-   y: 51992
-   x: 110162

-   ...
    
    ```
    [5727542704 values with dtype=float32]
    ```
    
-   [x] Coordinates: (4)
    
    -   band
        
        (band)
        
        int32
        
        1
        
        [ ] [ ] 
        
        ```
        array([1])
        ```
        
    -   x
        
        (x)
        
        float64
        
        \-24.54 -24.54 ... 67.26 67.26
        
        [ ] [ ] 
        
        ```
        array([-24.541667, -24.540833, -24.54    , ...,  67.2575  ,  67.258333,
                67.259167])
        ```
        
    -   y
        
        (y)
        
        float64
        
        71.13 71.13 71.13 ... 27.81 27.81
        
        [ ] [ ] 
        
        ```
        array([71.133333, 71.1325  , 71.131667, ..., 27.809167, 27.808333, 27.8075  ])
        ```
        
    -   spatial\_ref
        
        ()
        
        int32
        
        0
        
        [ ] [ ] 
        
        crs\_wkt :
        
        GEOGCS\["WGS 84",DATUM\["WGS\_1984",SPHEROID\["WGS 84",6378137,298.257223563,AUTHORITY\["EPSG","7030"\]\],AUTHORITY\["EPSG","6326"\]\],PRIMEM\["Greenwich",0,AUTHORITY\["EPSG","8901"\]\],UNIT\["degree",0.0174532925199433,AUTHORITY\["EPSG","9122"\]\],AXIS\["Latitude",NORTH\],AXIS\["Longitude",EAST\],AUTHORITY\["EPSG","4326"\]\]
        
        semi\_major\_axis :
        
        6378137.0
        
        semi\_minor\_axis :
        
        6356752.314245179
        
        inverse\_flattening :
        
        298.257223563
        
        reference\_ellipsoid\_name :
        
        WGS 84
        
        longitude\_of\_prime\_meridian :
        
        0.0
        
        prime\_meridian\_name :
        
        Greenwich
        
        geographic\_crs\_name :
        
        WGS 84
        
        horizontal\_datum\_name :
        
        World Geodetic System 1984
        
        grid\_mapping\_name :
        
        latitude\_longitude
        
        spatial\_ref :
        
        GEOGCS\["WGS 84",DATUM\["WGS\_1984",SPHEROID\["WGS 84",6378137,298.257223563,AUTHORITY\["EPSG","7030"\]\],AUTHORITY\["EPSG","6326"\]\],PRIMEM\["Greenwich",0,AUTHORITY\["EPSG","8901"\]\],UNIT\["degree",0.0174532925199433,AUTHORITY\["EPSG","9122"\]\],AXIS\["Latitude",NORTH\],AXIS\["Longitude",EAST\],AUTHORITY\["EPSG","4326"\]\]
        
        GeoTransform :
        
        \-24.54208333 0.0008333333333333334 0.0 71.13375 0.0 -0.0008333333333333334
        
        ```
        array(0)
        ```
        
    
-   [ ] Indexes: (3)
    
    -   band
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([1], dtype='int32', name='band'))
        ```
        
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([-24.541666663333334,        -24.54083333,  -24.53999999666667,
               -24.539166663333333,        -24.53833333, -24.537499996666668,
               -24.536666663333335, -24.535833330000003, -24.534999996666667,
               -24.534166663333334,
               ...
                       67.25166667,   67.25250000333334,   67.25333333666667,
                       67.25416667,   67.25500000333334,   67.25583333666667,
                 67.25666667000002,   67.25750000333335,   67.25833333666668,
                 67.25916667000001],
              dtype='float64', name='x', length=110162))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([ 71.13333333333334,  71.13250000000001,  71.13166666666667,
                71.13083333333334,  71.13000000000001,  71.12916666666668,
                71.12833333333334,  71.12750000000001,  71.12666666666668,
                71.12583333333335,
               ...
               27.815000000000005, 27.814166666666672,  27.81333333333334,
               27.812500000000007, 27.811666666666667, 27.810833333333335,
               27.810000000000002,  27.80916666666667, 27.808333333333337,
               27.807500000000005],
              dtype='float64', name='y', length=51992))
        ```
        
    
-   [x] Attributes: (4)
    
    AREA\_OR\_POINT :
    
    Area
    
    \_FillValue :
    
    \-9999.0
    
    scale\_factor :
    
    1.0
    
    add\_offset :
    
    0.0
    

```python
ds.rio.resolution()
```

```myst-ansi
(0.0008333333333333334, -0.0008333333333333334)
```

Now we will clip the dataset to a wider area around the region of interest, and call it _ds\_local_. The extra margin is added to account for reprojection at a later stage. The clipping of the dataset allows to reduce the total size of the dataset so that it can be loaded into memory for faster processing and plotting.

```python
ds_local = ds.rio.clip_box(
    *bbox,
    crs="EPSG:4326", # provide the crs of the bounding box coordinates
)

# reproject ds_local to 3035
ds_local = ds_local.rio.reproject("EPSG:3035")
```

```python
ds_local.rio.resolution()
```

```myst-ansi
(62.18203901064309, -62.18203901064309)
```

We can now plot the dataset to view the flood map a return period. You can adjust the bounds of the colorbar by changing the _vmax_ variable to another value (in meters).

```python
fig, ax = plt.subplots(figsize=(9, 6))
bs=ds_local.where(ds_local > 0).plot(ax=ax,cmap='Blues',alpha=1,vmin=0,vmax=5,add_colorbar=False)
ctx.add_basemap(ax=ax,crs='EPSG:3035',source=ctx.providers.CartoDB.Positron, attribution_size=6)
plt.title(f'Example of a floodmap retrieved from JRC \n for the area of {areaname}',fontsize=10);
fig.colorbar(bs, ax=ax, orientation="vertical", label='Inundation depth [m]');
```

![../../../../\_images/bf959394b3696a1ded31819740697498aa0366ef541718a33471c881f859fbcf.png](https://handbook.climaax.eu/_images/bf959394b3696a1ded31819740697498aa0366ef541718a33471c881f859fbcf.png)

### Combining all high-resolution flood maps with different return periods into one dataset

In our hazard and risk assessments, we would like to be able to compare the flood maps for different scenarios and return periods. For this, we will load and merge the datasets for different scenarios and return periods in one dataset, where the flood maps can be easily accessed. Below a function is defined which contains the steps described above for an individual dataset.

```python
# combine the above steps into a function to load flood maps per year and return period

def load_floodmaps(path):

    ds = rxr.open_rasterio(path)
    ds_local = ds.rio.clip_box(
    *bbox,
    crs="EPSG:4326", # provide the crs of the bounding box coordinates
    )

    # reproject ds_local to 3035
    ds_local = ds_local.rio.reproject("EPSG:3035")
    ds_floodmap = ds_local.where(ds_local > 0)
    del ds_local
    return ds_floodmap
```

We can now apply this function, looping over the selection of return periods.

```python
# load all floodmaps in one dataset

rps=[] # list of return periods 
for return_period in return_periods:
    rps.append(return_period) 
    
for ii,rp in enumerate(rps):
    path = f"{general_data_folder}/Europe_RP{rp}_filled_depth.tif"
    ds = load_floodmaps(path)
    ds.name = f'RP{rp}' # set name of the dataset

    if ii==0:
        floodmaps = ds
    else:
        # use xarray to merge the datasets
        # different return periods are stored as different coordinates
        floodmaps = xr.merge([floodmaps,ds],combine_attrs="drop_conflicts")
        
    del ds       

floodmaps
```

```
<xarray.Dataset> Size: 7MB
Dimensions:      (x: 707, y: 474, band: 1)
Coordinates:
  * x            (x) float64 6kB 4.219e+06 4.219e+06 ... 4.263e+06 4.263e+06
  * y            (y) float64 4kB 3.346e+06 3.346e+06 ... 3.317e+06 3.317e+06
  * band         (band) int32 4B 1
    spatial_ref  int32 4B 0
Data variables:
    RP10         (band, y, x) float32 1MB nan nan nan nan ... nan nan nan nan
    RP50         (band, y, x) float32 1MB nan nan nan nan ... nan nan nan nan
    RP100        (band, y, x) float32 1MB nan nan nan nan ... nan nan nan nan
    RP200        (band, y, x) float32 1MB nan nan nan nan ... nan nan nan nan
    RP500        (band, y, x) float32 1MB nan nan nan nan ... nan nan nan nan
Attributes:
    AREA_OR_POINT:  Area
    scale_factor:   1.0
    add_offset:     0.0
    _FillValue:     -9999.0
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   x: 707
    -   y: 474
    -   band: 1
    
-   [x] Coordinates: (4)
    
    -   x
        
        (x)
        
        float64
        
        4.219e+06 4.219e+06 ... 4.263e+06
        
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
        array([4218916.465706, 4218978.647745, 4219040.829784, ..., 4262692.62117 ,
               4262754.803209, 4262816.985248])
        ```
        
    -   y
        
        (y)
        
        float64
        
        3.346e+06 3.346e+06 ... 3.317e+06
        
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
        array([3346462.960671, 3346400.778632, 3346338.596593, ..., 3317175.220297,
               3317113.038258, 3317050.856219])
        ```
        
    -   band
        
        (band)
        
        int32
        
        1
        
        [ ] [ ] 
        
        ```
        array([1])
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
        
        4218885.374686791 62.18203901064309 0.0 3346494.051690226 0.0 -62.18203901064309
        
        ```
        array(0)
        ```
        
    
-   [x] Data variables: (5)
    
    -   RP10
        
        (band, y, x)
        
        float32
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        scale\_factor :
        
        1.0
        
        add\_offset :
        
        0.0
        
        \_FillValue :
        
        \-9999.0
        
        ```
        array([[[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]]], dtype=float32)
        ```
        
    -   RP50
        
        (band, y, x)
        
        float32
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        scale\_factor :
        
        1.0
        
        add\_offset :
        
        0.0
        
        \_FillValue :
        
        \-9999.0
        
        ```
        array([[[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]]], dtype=float32)
        ```
        
    -   RP100
        
        (band, y, x)
        
        float32
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        scale\_factor :
        
        1.0
        
        add\_offset :
        
        0.0
        
        \_FillValue :
        
        \-9999.0
        
        ```
        array([[[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]]], dtype=float32)
        ```
        
    -   RP200
        
        (band, y, x)
        
        float32
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        scale\_factor :
        
        1.0
        
        add\_offset :
        
        0.0
        
        \_FillValue :
        
        \-9999.0
        
        ```
        array([[[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]]], dtype=float32)
        ```
        
    -   RP500
        
        (band, y, x)
        
        float32
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        scale\_factor :
        
        1.0
        
        add\_offset :
        
        0.0
        
        \_FillValue :
        
        \-9999.0
        
        ```
        array([[[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (3)
    
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([ 4218916.465706296,  4218978.647745307,  4219040.829784318,
                4219103.011823328,  4219165.193862339,   4219227.37590135,
                 4219289.55794036, 4219351.7399793705,  4219413.922018382,
                4219476.104057392,
               ...
               4262257.3468967145,  4262319.528935725,  4262381.710974736,
               4262443.8930137465,  4262506.075052757,  4262568.257091768,
                4262630.439130778,  4262692.621169789,    4262754.8032088,
                 4262816.98524781],
              dtype='float64', name='x', length=707))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([ 3346462.960670721,   3346400.77863171, 3346338.5965926996,
                3346276.414553689,  3346214.232514678, 3346152.0504756677,
                3346089.868436657,  3346027.686397646, 3345965.5043586357,
                3345903.322319625,
               ...
                3317610.494569782,  3317548.312530772,  3317486.130491761,
               3317423.9484527507,   3317361.76641374,  3317299.584374729,
               3317237.4023357187,  3317175.220296708,  3317113.038257697,
                3317050.856218687],
              dtype='float64', name='y', length=474))
        ```
        
    -   band
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([1], dtype='int32', name='band'))
        ```
        
    
-   [x] Attributes: (4)
    
    AREA\_OR\_POINT :
    
    Area
    
    scale\_factor :
    
    1.0
    
    add\_offset :
    
    0.0
    
    \_FillValue :
    
    \-9999.0
    

The _floodmaps_ variable now contains the flood maps for different return periods. We can continue with viewing the contents.

### Visualize JRC’s river flood hazard dataset for the present scenario and different return periods

Now we can compare the maps of flood potential in different different return periods. We will plot the maps next to each other.

To understand the range of flood depth values we will check the maximum flood depth in the data:

```python
# get the maximum value of all data variables in floodmaps
floodmaps.max()
```

```
<xarray.Dataset> Size: 24B
Dimensions:      ()
Coordinates:
    spatial_ref  int32 4B 0
Data variables:
    RP10         float32 4B 4.601
    RP50         float32 4B 5.087
    RP100        float32 4B 5.242
    RP200        float32 4B 5.385
    RP500        float32 4B 5.546
```

xarray.Dataset

-   [ ] Dimensions:
    
-   [x] Coordinates: (1)
    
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
        
        4218885.374686791 62.18203901064309 0.0 3346494.051690226 0.0 -62.18203901064309
        
        ```
        array(0)
        ```
        
    
-   [x] Data variables: (5)
    
    -   RP10
        
        ()
        
        float32
        
        4.601
        
        [ ] [ ] 
        
        ```
        array(4.601, dtype=float32)
        ```
        
    -   RP50
        
        ()
        
        float32
        
        5.087
        
        [ ] [ ] 
        
        ```
        array(5.087, dtype=float32)
        ```
        
    -   RP100
        
        ()
        
        float32
        
        5.242
        
        [ ] [ ] 
        
        ```
        array(5.242, dtype=float32)
        ```
        
    -   RP200
        
        ()
        
        float32
        
        5.385
        
        [ ] [ ] 
        
        ```
        array(5.385, dtype=float32)
        ```
        
    -   RP500
        
        ()
        
        float32
        
        5.546
        
        [ ] [ ] 
        
        ```
        array(5.546, dtype=float32)
        ```
        
    
-   [ ] Indexes: (0)
    
-   [ ] Attributes: (0)
    

Very high values for inundation depth can be found within the river contours, while we are more interested in the flood depth over the normally dry land. Based on the values above, we will choose the upper limit of inundation depth for visualization:

```python
max_inundation = 5 
```

```python
# select three return periods to visualize
rps_sel=[10,50,100]

# select return periods to visualize
fig, axs = plt.subplots(figsize=(12, 4), nrows=1, ncols=3, constrained_layout=True, sharex=True, sharey=True)

for ii, rp in enumerate(rps_sel):
    bs = floodmaps[f'RP{rp}'].plot(ax=axs[ii], cmap='Blues', vmin=0, vmax=max_inundation, add_colorbar=False)
    axs[ii].set_title(f'1 in {rp} years extreme event')
    ctx.add_basemap(ax=axs[ii], crs='EPSG:3035', source=ctx.providers.CartoDB.Positron, attribution_size=6)
    axs[ii].set_axis_off()

# Adjust how you set the colorbar to span all plots
fig.colorbar(bs, ax=axs.ravel().tolist(), orientation="vertical", label='Inundation depth [m]')  
fig.suptitle('River flood potential for different return periods (present-day scenario ca. 2018)', fontsize=16)

fileout = os.path.join(plot_dir, f'Floodmap_overview_JRC_PresentScenario_{areaname}.png')
fig.savefig(fileout)
```

![../../../../\_images/508a17952e49b524b33a0775e261804fb6416298f82ab910a5e2627efd670af0.png](https://handbook.climaax.eu/_images/508a17952e49b524b33a0775e261804fb6416298f82ab910a5e2627efd670af0.png)

### Save dataset of present-day flood hazard maps to a local directory for future access

Now that we have loaded the full dataset, we will save it to a local folder to be able to easily access it later for the risk assessment. There are two options for saving the dataset: as a single netCDF file containing all scenarios, and as separate raster files (**.tif** format).

```python
# save the full dataset to netCDF file
fileout = os.path.join(data_dir,f'floodmaps_all_JRC_PresentScenario_{areaname}.nc')
floodmaps.to_netcdf(fileout) 
del fileout
```

```python
# save individual flood maps to raster files

for rp in rps: 
    floodmap_file = os.path.join(data_dir, f'floodmap_PresentScenario_{areaname}_{rp}.tif') 
    da = floodmaps[f'RP{rp}'][0] # select data array

    with rasterio.open(floodmap_file,'w',driver='GTiff',
        height=da.shape[0],
        width=da.shape[1],
        count=1,dtype=str(da.dtype),
        crs=da.rio.crs, transform=da.rio.transform()) as dst:
        dst.write(da.values,indexes=1) # Write the data array values to the rasterio dataset
```

## Estimating the effect of climate scenarios on the river flood hazard using the Aqueduct Floods river flood maps

The coarse-resolution global flood maps for future scenarios are available from the [Aqueduct Floods data portal](https://www.wri.org/aqueduct).

We will make a comparison of flood maps under different scenarios just for one extreme return period, which is sufficient to make a qualitative assessment of the impact of climate scenarios. By selecting a higher return period we can check the effect of climate scenarios on the extremes associated with river flooding. In this example we will use the 1 in 250 years return period:

```python
return_period = 250
```

We will make a dedicated folder for saving data from Aqueduct Floods after it has been cropped to area of interest:

```python
data_dir_aqueduct = os.path.join(data_dir,'aqueduct_floods')
if not os.path.exists(data_dir_aqueduct):
    os.makedirs(data_dir_aqueduct)
```

### Load and explore dataset for baseline scenario (ca. 1980) from the Aqueduct Floods dataset

We will first load a dataset with global flood maps for the base scenario, which is corresponding to year 1980 in the Aqueduct Flood Maps dataset:

```python
aqueduct_filename_base = f'inunriver_historical_000000000WATCH_1980_rp{return_period:05}.tif'
aqueduct_filepath_base = os.path.join(general_data_folder,aqueduct_filename_base)
```

```python
# Check if dataset has not yet been downloaded
if  not os.path.isfile(aqueduct_filepath_base):
    # , define the URL for the flood map and download it
    url = f'https://aqueduct.wridata.org/AqueductFloods20/{aqueduct_filename_base}'
    pooch.retrieve(url=url, known_hash=None, path=general_data_folder, fname=aqueduct_filename_base);
    print('Dataset dowloaded.')
else:
    print(f'Aqueduct flood map dataset already downloaded at {aqueduct_filepath_base}')
```

```myst-ansi
Dataset dowloaded.
```

We will now process this dataset by clipping it to the area of interest, reprojecting to local coordinates, adding information about the scenario and year to the dataset coordinates, and saving it to the local data directory for future use.

```python
out_path = os.path.join(data_dir_aqueduct,aqueduct_filename_base.replace('.tif',f'_{areaname}.nc'))

if not os.path.exists(out_path):

    with rxr.open_rasterio(aqueduct_filepath_base) as aq_floodmap:
        aq_floodmap_base = aq_floodmap.rio.clip_box(*bbox, crs=aq_floodmap.rio.crs)
        aq_floodmap_base = aq_floodmap_base.rio.reproject("epsg:3035")
        aq_floodmap_base = aq_floodmap_base.where(aq_floodmap_base > 0)
        aq_floodmap_base.name = 'inun'

        # write corresponding scenario year and scenario in the dataset coordinates
        aq_floodmap_base = aq_floodmap_base.assign_coords(year=1980); aq_floodmap_base = aq_floodmap_base.expand_dims('year') 
        aq_floodmap_base = aq_floodmap_base.assign_coords(scenario='baseline'); aq_floodmap_base = aq_floodmap_base.expand_dims('scenario') 
        aq_floodmap_base = aq_floodmap_base.to_dataset()
        aq_floodmap_base.to_netcdf(out_path)
else:
    aq_floodmap_base = xr.open_dataset(out_path)

# remove file with the global map extent from disk 
if os.path.exists(aqueduct_filepath_base):
    os.remove(aqueduct_filepath_base)
```

```python
aq_floodmap_base
```

```
<xarray.Dataset> Size: 15kB
Dimensions:      (x: 72, y: 49, band: 1, year: 1, scenario: 1)
Coordinates:
  * x            (x) float64 576B 4.219e+06 4.219e+06 ... 4.262e+06 4.263e+06
  * y            (y) float64 392B 3.347e+06 3.346e+06 ... 3.318e+06 3.317e+06
  * band         (band) int32 4B 1
    spatial_ref  int32 4B 0
  * year         (year) int32 4B 1980
  * scenario     (scenario) <U8 32B 'baseline'
Data variables:
    inun         (scenario, year, band, y, x) float32 14kB nan 0.08386 ... nan
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   x: 72
    -   y: 49
    -   band: 1
    -   year: 1
    -   scenario: 1
    
-   [x] Coordinates: (6)
    
    -   x
        
        (x)
        
        float64
        
        4.219e+06 4.219e+06 ... 4.263e+06
        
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
        array([4218832.283963, 4219455.931929, 4220079.579895, 4220703.227861,
               4221326.875827, 4221950.523793, 4222574.171759, 4223197.819725,
               4223821.467691, 4224445.115657, 4225068.763623, 4225692.411589,
               4226316.059555, 4226939.707521, 4227563.355486, 4228187.003452,
               4228810.651418, 4229434.299384, 4230057.94735 , 4230681.595316,
               4231305.243282, 4231928.891248, 4232552.539214, 4233176.18718 ,
               4233799.835146, 4234423.483112, 4235047.131078, 4235670.779044,
               4236294.42701 , 4236918.074976, 4237541.722942, 4238165.370908,
               4238789.018874, 4239412.66684 , 4240036.314806, 4240659.962772,
               4241283.610737, 4241907.258703, 4242530.906669, 4243154.554635,
               4243778.202601, 4244401.850567, 4245025.498533, 4245649.146499,
               4246272.794465, 4246896.442431, 4247520.090397, 4248143.738363,
               4248767.386329, 4249391.034295, 4250014.682261, 4250638.330227,
               4251261.978193, 4251885.626159, 4252509.274125, 4253132.922091,
               4253756.570057, 4254380.218022, 4255003.865988, 4255627.513954,
               4256251.16192 , 4256874.809886, 4257498.457852, 4258122.105818,
               4258745.753784, 4259369.40175 , 4259993.049716, 4260616.697682,
               4261240.345648, 4261863.993614, 4262487.64158 , 4263111.289546])
        ```
        
    -   y
        
        (y)
        
        float64
        
        3.347e+06 3.346e+06 ... 3.317e+06
        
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
        array([3347070.627075, 3346446.979109, 3345823.331143, 3345199.683177,
               3344576.035211, 3343952.387245, 3343328.739279, 3342705.091314,
               3342081.443348, 3341457.795382, 3340834.147416, 3340210.49945 ,
               3339586.851484, 3338963.203518, 3338339.555552, 3337715.907586,
               3337092.25962 , 3336468.611654, 3335844.963688, 3335221.315722,
               3334597.667756, 3333974.01979 , 3333350.371824, 3332726.723858,
               3332103.075892, 3331479.427926, 3330855.77996 , 3330232.131994,
               3329608.484028, 3328984.836063, 3328361.188097, 3327737.540131,
               3327113.892165, 3326490.244199, 3325866.596233, 3325242.948267,
               3324619.300301, 3323995.652335, 3323372.004369, 3322748.356403,
               3322124.708437, 3321501.060471, 3320877.412505, 3320253.764539,
               3319630.116573, 3319006.468607, 3318382.820641, 3317759.172675,
               3317135.524709])
        ```
        
    -   band
        
        (band)
        
        int32
        
        1
        
        [ ] [ ] 
        
        ```
        array([1])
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
        
        4218520.4599801665 623.6479659533557 0.0 3347382.4510581554 0.0 -623.6479659533557
        
        ```
        array(0)
        ```
        
    -   year
        
        (year)
        
        int32
        
        1980
        
        [ ] [ ] 
        
        ```
        array([1980])
        ```
        
    -   scenario
        
        (scenario)
        
        <U8
        
        'baseline'
        
        [ ] [ ] 
        
        ```
        array(['baseline'], dtype='<U8')
        ```
        
    
-   [x] Data variables: (1)
    
    -   inun
        
        (scenario, year, band, y, x)
        
        float32
        
        nan 0.08386 nan ... 0.5001 nan
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        scale\_factor :
        
        1.0
        
        add\_offset :
        
        0.0
        
        \_FillValue :
        
        \-9999.0
        
        ```
        array([[[[[       nan, 0.08385767,        nan, ...,        nan,
                          nan,        nan],
                  [       nan, 0.08385767,        nan, ...,        nan,
                          nan,        nan],
                  [       nan, 0.08385767, 0.08385767, ...,        nan,
                          nan,        nan],
                  ...,
                  [       nan,        nan,        nan, ..., 0.5001273 ,
                   0.5001273 ,        nan],
                  [       nan,        nan,        nan, ..., 0.5001273 ,
                   0.5001273 ,        nan],
                  [       nan,        nan,        nan, ..., 0.5001273 ,
                   0.5001273 ,        nan]]]]], dtype=float32)
        ```
        
    
-   [ ] Indexes: (5)
    
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([ 4218832.283963143,  4219455.931929097,  4220079.579895049,
                4220703.227861003,  4221326.875826957,  4221950.523792909,
                4222574.171758863,  4223197.819724817,   4223821.46769077,
                4224445.115656723,  4225068.763622676,   4225692.41158863,
                4226316.059554583,  4226939.707520536,   4227563.35548649,
               4228187.0034524435,  4228810.651418396,   4229434.29938435,
                4230057.947350304,  4230681.595316256,   4231305.24328221,
                4231928.891248164, 4232552.5392141165,   4233176.18718007,
                4233799.835146024,  4234423.483111977,   4235047.13107793,
                4235670.779043883,  4236294.427009837,   4236918.07497579,
                4237541.722941743,  4238165.370907697,  4238789.018873651,
                4239412.666839603,  4240036.314805557,  4240659.962771511,
                4241283.610737463,  4241907.258703417,  4242530.906669371,
                4243154.554635324,  4243778.202601277,   4244401.85056723,
                4245025.498533184,  4245649.146499137,   4246272.79446509,
                4246896.442431044, 4247520.0903969975,   4248143.73836295,
                4248767.386328904,  4249391.034294858,   4250014.68226081,
                4250638.330226764,  4251261.978192718, 4251885.6261586705,
                4252509.274124624,  4253132.922090578,  4253756.570056531,
                4254380.218022484,  4255003.865988437,  4255627.513954391,
                4256251.161920344,  4256874.809886297,  4257498.457852251,
                4258122.105818205,  4258745.753784157,  4259369.401750111,
                4259993.049716065,  4260616.697682017,  4261240.345647971,
                4261863.993613925,  4262487.641579878,  4263111.289545831],
              dtype='float64', name='x'))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([3347070.6270751785, 3346446.9791092253, 3345823.3311432716,
               3345199.6831773184,  3344576.035211365,  3343952.387245412,
               3343328.7392794583,  3342705.091313505,  3342081.443347552,
                3341457.795381598,  3340834.147415645, 3340210.4994496917,
                3339586.851483738,  3338963.203517785, 3338339.5555518316,
               3337715.9075858784, 3337092.2596199247, 3336468.6116539715,
               3335844.9636880183, 3335221.3157220646, 3334597.6677561114,
                3333974.019790158,  3333350.371824205, 3332726.7238582512,
                3332103.075892298,  3331479.427926345,  3330855.779960391,
                3330232.131994438, 3329608.4840284847, 3328984.8360625315,
                3328361.188096578, 3327737.5401306245, 3327113.8921646713,
               3326490.2441987176, 3325866.5962327644,  3325242.948266811,
               3324619.3003008575, 3323995.6523349043,  3323372.004368951,
                3322748.356402998,  3322124.708437044,  3321501.060471091,
               3320877.4125051377,  3320253.764539184,  3319630.116573231,
               3319006.4686072776, 3318382.8206413244, 3317759.1726753707,
               3317135.5247094175],
              dtype='float64', name='y'))
        ```
        
    -   band
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([1], dtype='int32', name='band'))
        ```
        
    -   year
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([1980], dtype='int32', name='year'))
        ```
        
    -   scenario
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['baseline'], dtype='object', name='scenario'))
        ```
        
    
-   [ ] Attributes: (0)
    

We can make a plot to check the data resolution and agreement with the high-resolution dataset. Below the flood map for 1980, 1 in 250 year return period is plotted. We can see that the resolution is much coarser than the resolution of the JRC flood maps dataset. However, it will still be useful for comparing the effect of climate scenarios in qualitative way.

```python
# define discrete colormaps for plotting
cmap_flood = plt.get_cmap('Blues', 10) 
cmap_diff = plt.get_cmap('PuOr', 16) 
```

```python
# make plot of the baseline scenario flood map
cmap_flood = plt.get_cmap('Blues', 10) 
fig, ax = plt.subplots(figsize=(7, 5))
bs=aq_floodmap_base['inun'].plot(ax=ax,cmap=cmap_flood,alpha=0.7,vmin=0,vmax=np.ceil(np.nanmax(aq_floodmap_base['inun'].values)), cbar_kwargs={'label':'Inundation depth [m]'})
ctx.add_basemap(ax=ax,crs=aq_floodmap_base.rio.crs,source=ctx.providers.CartoDB.Positron, attribution_size=6)
plt.title(f'Flood map for the baseline scenario (ca. 1980) \n 1 in {return_period} years return period \n retrieved for the area of {areaname.replace("_"," ")}',fontsize=14);
```

![../../../../\_images/fb6d263b4a9ea3ce60a7a6f1a1cee8e66e3e2fb40fb5aba8abc2afe94ddb6e3b.png](https://handbook.climaax.eu/_images/fb6d263b4a9ea3ce60a7a6f1a1cee8e66e3e2fb40fb5aba8abc2afe94ddb6e3b.png)

### Load flood maps for all models and future scenarios from the Aqueduct Floods dataset

Now we can retrieve a collection of maps for the chosen return period, covering all available scenarios and models, to be able to estimate the change in river flood potential due to climate change. The code below loops over the scenarios, years and climate models to retrieve the data and save it locally for the area of interest.

```python
models = ['NorESM1-M','GFDL-ESM2M','HadGEM2-ES','IPSL-CM5A-LR','MIROC-ESM-CHEM']
years = [2030, 2050, 2080]
scenarios = ['rcp4p5','rcp8p5']
```

```python
for scenario in scenarios:
    for year in years:
        for model in models:
            aqueduct_filename = f'inunriver_{scenario}_{model.rjust(14,"0")}_{year}_rp{return_period:05}.tif'
            aqueduct_filepath = os.path.join(general_data_folder,aqueduct_filename)
            out_path = os.path.join(data_dir_aqueduct,aqueduct_filename.replace('.tif',f'_{areaname}.nc'))

            if not os.path.exists(out_path):
                # download global dataset
                if  not os.path.isfile(aqueduct_filepath):
                    url = f'https://aqueduct.wridata.org/AqueductFloods20/{aqueduct_filename}'
                    pooch.retrieve(url=url, known_hash=None, path=general_data_folder, fname=aqueduct_filename);
                    print(f'Dataset for {year}, {scenario}, {model} is dowloaded.')
                else:
                    print(f'Aqueduct flood map dataset for {year}, {scenario}, {model} already downloaded at {aqueduct_filepath}')

                # clip and reproject flood map, save to local data directory
                with rxr.open_rasterio(aqueduct_filepath) as aq_floodmap:
                    aq_floodmap_local = aq_floodmap.rio.clip_box(*bbox, crs=aq_floodmap.rio.crs)
                    aq_floodmap_local.load()
                    aq_floodmap_local = aq_floodmap_local.rio.reproject("epsg:3035")
                    aq_floodmap_local = aq_floodmap_local.where(aq_floodmap_local > 0)
                    aq_floodmap_local.name = 'inun'
                    
                    aq_floodmap_local = aq_floodmap_local.assign_coords(year=year); aq_floodmap_local = aq_floodmap_local.expand_dims('year') # write corresponding scenario year in the dataset coordinates
                    aq_floodmap_local = aq_floodmap_local.assign_coords(scenario=scenario); aq_floodmap_local = aq_floodmap_local.expand_dims('scenario') # write corresponding scenario 
                    aq_floodmap_local = aq_floodmap_local.assign_coords(model=model); aq_floodmap_local = aq_floodmap_local.expand_dims('model') # write corresponding model 
                    aq_floodmap_local = aq_floodmap_local.to_dataset()
                    aq_floodmap_local.to_netcdf(out_path)

                del aq_floodmap_local, aq_floodmap # delete variables that are no longer needed
                #os.remove(aqueduct_filepath) # delete global map files to save storage space
            else:
                print(f'Already exists: {out_path}')
```

```myst-ansi
Dataset for 2030, rcp4p5, NorESM1-M is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp4p5, GFDL-ESM2M is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp4p5, HadGEM2-ES is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp4p5, IPSL-CM5A-LR is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp4p5, MIROC-ESM-CHEM is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp4p5, NorESM1-M is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp4p5, GFDL-ESM2M is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp4p5, HadGEM2-ES is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp4p5, IPSL-CM5A-LR is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp4p5, MIROC-ESM-CHEM is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp4p5, NorESM1-M is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp4p5, GFDL-ESM2M is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp4p5, HadGEM2-ES is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp4p5, IPSL-CM5A-LR is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp4p5, MIROC-ESM-CHEM is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp8p5, NorESM1-M is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp8p5, GFDL-ESM2M is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp8p5, HadGEM2-ES is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp8p5, IPSL-CM5A-LR is dowloaded.
```

```myst-ansi
Dataset for 2030, rcp8p5, MIROC-ESM-CHEM is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp8p5, NorESM1-M is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp8p5, GFDL-ESM2M is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp8p5, HadGEM2-ES is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp8p5, IPSL-CM5A-LR is dowloaded.
```

```myst-ansi
Dataset for 2050, rcp8p5, MIROC-ESM-CHEM is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp8p5, NorESM1-M is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp8p5, GFDL-ESM2M is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp8p5, HadGEM2-ES is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp8p5, IPSL-CM5A-LR is dowloaded.
```

```myst-ansi
Dataset for 2080, rcp8p5, MIROC-ESM-CHEM is dowloaded.
```

Now we can average the flood maps over models to have just one flood depth map per scenario and year, and save these flood maps to disk:

```python
filenames=[]
for scenario in scenarios:
    for year in years:
        for mname in models:
            filenames.append(os.path.join(data_dir_aqueduct,f'inunriver_{scenario}_{mname.rjust(14,"0")}_{year}_rp{return_period:05}_{areaname}.nc'))

with xr.open_mfdataset(filenames) as aq_floodmap_local:
    aq_floodmap_allmodels = aq_floodmap_local.mean(dim='model')
    aq_floodmap_allmodels.to_netcdf(os.path.join(data_dir_aqueduct,f'inunriver_AllScenarios_AllModels_AllYears_rp{return_period:05}_{areaname}.nc'))
    del aq_floodmap_allmodels

    # remove model-specific files 
    #os.remove(filenames)
```

### Compare flood maps for different years and climate scenarios

To check the effect of climate change on the projected river flood depths corresponding to the extreme event with a given return period (in the example: 1 in 250 years event), we will plot the flood maps for different years (2030, 2050 and 2080) next to each other. We will do this for both climate scenarios (RCP4.5 and RCP8.5). We will also plot the difference against the baseline situation with the same return period (baseline is ca. 1980 in this dataset).

```python
# load baseline flood map
aq_floodmap_base = xr.open_dataset(os.path.join(data_dir_aqueduct,f'inunriver_historical_000000000WATCH_1980_rp{return_period:05}_{areaname}.nc'))
```

```python
# loop over scenarios and make plots
for scenario in scenarios:

    # open dataset containing flood maps for all years and models in this scenario
    aq_floodmaps = xr.open_dataset(os.path.join(data_dir_aqueduct,f'inunriver_AllScenarios_AllModels_AllYears_rp{return_period:05}_{areaname}.nc'))
    lims = [0,np.ceil(np.nanmax(aq_floodmaps['inun'].sel(year=years[-1],scenario=scenarios[-1]).values))]
    lims_diff = [-0.5, 0.5]

    # make figure
    fig, axs = plt.subplots(figsize=(11, 7),nrows=2,ncols=3,sharex=True,sharey=True, constrained_layout=True)
    fig.suptitle(f'Flood maps for scenario {scenario.upper().replace("P5",".5")}, 1 in {return_period} years return period',fontsize=14);
    
    for yy in range(len(years)):
        # plot inundation depth for the given scenario and year (mean of all models)
        if yy == len(years)-1:
            aq_floodmaps['inun'].sel(year=years[yy],scenario=scenario).plot(ax=axs[0,yy],alpha=0.7, cmap=cmap_flood,vmin=lims[0],vmax=lims[1],cbar_kwargs={'label': "Inundation depth [m]",'pad':0.01,'aspect':20})
        else:
            aq_floodmaps['inun'].sel(year=years[yy],scenario=scenario).plot(ax=axs[0,yy],alpha=0.7, cmap=cmap_flood,vmin=lims[0],vmax=lims[1],add_colorbar=False)
        ctx.add_basemap(axs[0,yy], crs=aq_floodmaps.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
        axs[0,yy].set_title(f'ca. {years[yy]}',fontsize=12);
        
        # Plot difference against baseline scenario
        aq_floodmaps_diff = aq_floodmaps['inun'].sel(year=years[yy],scenario=scenario) - aq_floodmap_base['inun']
        if yy == len(years)-1:
            aq_floodmaps_diff.plot(ax=axs[1,yy], cmap=cmap_diff,alpha=0.7, vmin=lims_diff[0],vmax=lims_diff[1], cbar_kwargs={'label': "Inundation depth difference [m]",'pad':0.01,'aspect':20})
        else:
            aq_floodmaps_diff.plot(ax=axs[1,yy], cmap=cmap_diff,alpha=0.7, vmin=lims_diff[0],vmax=lims_diff[1],add_colorbar=False)
        ctx.add_basemap(axs[1,yy], crs=aq_floodmaps.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
        axs[1,yy].set_title(f'{years[yy]} flood map vs. 1980 baseline',fontsize=12);

        if yy>0:
            axs[0,yy].set(ylabel=None)
            axs[1,yy].set(ylabel=None)
        axs[0,yy].xaxis.label.set_visible(False)
        
    fileout = os.path.join(plot_dir,f'Floodmaps_AqueductFloods_{areaname}_{scenario.upper().replace("P5",".5")}.png')
    fig.savefig(fileout) 
```

![../../../../\_images/e9392676d584f3f2750ecd4fd9fc7faf109e0d9ee1ce3f76dd3f920ff1dda0f7.png](https://handbook.climaax.eu/_images/e9392676d584f3f2750ecd4fd9fc7faf109e0d9ee1ce3f76dd3f920ff1dda0f7.png) ![../../../../\_images/a3b034eb0b99f27ff50d050fe20e2e98bcd9d33c84df52345a202d1d838727d6.png](https://handbook.climaax.eu/_images/a3b034eb0b99f27ff50d050fe20e2e98bcd9d33c84df52345a202d1d838727d6.png)

We see that for the example of Bremen, the Aqueduct Floods dataset predicts hardly any change in the flood maps under future scenarios, suggesting that the JRC flood maps for historical climate are a good first estimate for future flood hazard as well. In other locations in Europe the change may be more pronounced. Please note that the flood maps carry a high degree of uncertainty and should only be treated as a first indication of the climate change impact on the river flood hazard.

## Conclusions

In this hazard workflow we learned:

-   How to retrieve high-resolution river flood maps from JRC portal for your specific region.
    
-   Understanding the differences between river flood maps under extreme events with different return periods in the present-day scenario.
    
-   How to retrieve and compare the Aqueduct Floods coarse-resolution flood maps for your specific region to assess the change in flood hazard potential under different climate scenarios.
    

The river flood hazard maps that were retrieved and saved locally in this workflow will be further used in the river flood risk workflow (part of the risk toolbox).

## Contributors

Applied research institute Deltares (The Netherlands)

Institute for Environmental Studies, VU Amsterdam (The Netherlands)

Authors of the workflow:  
Natalia Aleksandrova (Deltares) Ted Buskop (Deltares, VU Amsterdam)
