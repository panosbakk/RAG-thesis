---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "RIVER & COASTAL FLOODS"
workflow: "River floods (flood maps)"
hierarchy: ["RIVER & COASTAL FLOODS","River floods (flood maps)","Risk assessment for river flooding"]
level: 3
title: "Risk assessment for river flooding"
url: "https://handbook.climaax.eu/notebooks/workflows/FLOODS/02_River_flooding/Risk_assessment_FLOOD_RIVER.html"
scraped_at: "2026-11-18T12:06:35.869Z"
code_included: true
---

# Risk assessment for river flooding

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FLOODS](https://github.com/CLIMAAX/FLOODS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this workflow we will visualize risks to built infrastructure presented by river flooding (fluvial flooding). Risk is expressed in this workflow in the form of economic damages. The damages are calculated using the methodology described in the [risk workflow description](https://handbook.climaax.eu/notebooks/workflows/FLOODS/02_River_flooding/Risk_workflow_description_FLOOD_RIVER.html) (can also be found on [GitHub](https://github.com/CLIMAAX/FLOODS/blob/main/02_River_flooding/Risk_workflow_description_FLOOD_RIVER.md)). We will use pre-processed river flood maps and combine these with land use maps, as well as information on economic vulnerability (damage curves) to quantify the order of the damages in economic terms.

[YouTube video player](https://www.youtube-nocookie.com/embed/bgr1l2xsqPw?si=HUPbnyJZ7hFECJ7K)

Note

Country-specific information is required to calculate the economic damages. As a minimum, GDP should be adjusted in the accompanying Excel sheet. A copy of the Excel sheet will be made as part of this workflow and stored in the dedicated folder for regional assessment `LUISA_damage_info_curves_[*area name*].xlsx`. In this file you will need to make adjustments.

## Preparation work

### Select area of interest

Before accessing the data we will define the area of interest. Before starting with this workflow, you have already prepared by downloading the river flood hazard map to your local directory (using the [hazard assessment workflow](https://handbook.climaax.eu/notebooks/workflows/FLOODS/02_River_flooding/Hazard_assessment_FLOOD_RIVER.html) for river flooding or using your own data). Please specify below the area name for the river flood maps.

```python
areaname = 'Bremen_Germany' 
```

### Load libraries

Find out about the Python libraries we will use in this notebook.

In this notebook we will use the following Python libraries:

-   [os](https://docs.python.org/3/library/os.html) - Provides a way to interact with the operating system, allowing the creation of directories and file manipulation.
    
-   [pooch](https://www.fatiando.org/pooch/latest/index.html) - A data retrieval and storage utility that simplifies downloading and managing datasets.
    
-   [shutil](https://docs.python.org/3/library/shutil.html) - package for file operation (e.g. copying of files).
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations in Python, widely used for array operations and mathematical functions.
    
-   [pandas](https://pandas.pydata.org/) - A data manipulation and analysis library, essential for working with structured data in tabular form.
    
-   [rasterio](https://rasterio.readthedocs.io/en/stable/) - A library for reading and writing geospatial raster data, providing functionalities to explore and manipulate raster datasets.
    
-   [rioxarray](https://corteva.github.io/rioxarray/stable/) - An extension of the xarray library that simplifies working with geospatial raster data in GeoTIFF format.
    
-   [damagescanner](https://damagescanner.readthedocs.io/en/latest/#) - A library designed for calculating flood damages based on geospatial data, particularly suited for analyzing flood impact.
    
-   [matplotlib](https://matplotlib.org/) - A versatile plotting library in Python, commonly used for creating static, animated, and interactive visualizations.
    
-   [contextily](https://contextily.readthedocs.io/en/latest/) A library for adding basemaps to plots, enhancing geospatial visualizations.
    

These libraries collectively enable the download, processing, analysis, and visualization of geospatial and numerical data, making them crucial for this risk workflow.

```python
# Package for downloading data and managing files
import os
import pooch
import shutil

# Packages for working with numerical data and tables
import numpy as np
import pandas as pd

# Packages for handling geospatial maps and data
import xarray as xr
import rioxarray as rxr
import rasterio
from rasterio.enums import Resampling

# Package for calculating flood damages
from damagescanner.core import RasterScanner

# Ppackages used for plotting maps
import matplotlib.pyplot as plt
import contextily as ctx
```

### Create the directory structure

For this workflow to work, even if you download and use just this notebook, we need to have the directory structure for accessing and storing data. If you have already executed the hazard assessment workflow for river flooding, you would already have created the workflow folder `FLOOD_RIVER_hazard` where the hazard data is stored. We create an additional folder for the risk workflow, called `FLOOD_RIVER_risk`.

```python
# Define folder containing hazard data
hazard_folder = 'FLOOD_RIVER_hazard'
hazard_data_dir = os.path.join(hazard_folder, f'data_{areaname}')
```

```python
# Define the folder for the risk workflow
workflow_folder = 'FLOOD_RIVER_risk'

# Check if the workflow folder exists, if not, create it
if not os.path.exists(workflow_folder):
    os.makedirs(workflow_folder)
```

```python
# Define directories for data and results within the previously defined workflow folder
data_general_dir = os.path.join(workflow_folder,f'general_data')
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

## Hazard data - river flood maps

As the default option, we use the potential river flood depth maps from the [Joint Research Centre](https://data.jrc.ec.europa.eu/dataset/1d128b6c-a4ee-4858-9e34-6210707f3c81), that we have downloaded using the [hazard assessment workflow](https://handbook.climaax.eu/notebooks/workflows/FLOODS/02_River_flooding/Hazard_assessment_FLOOD_RIVER.html) for river floods.

Below we load the flood maps and visualize them to check the contents.

Attention

If the step below does not find the flood maps, you need to first run the hazard assessment notebook and check that the area name specified above corresponds to the one you used in the hazard assessment. Or, if you want to use your own flood maps, you need to adjust the code to load the flood maps.

```python
floodmaps_path = os.path.join(hazard_data_dir,f'floodmaps_all_JRC_PresentScenario_{areaname}.nc')
floodmaps = xr.open_dataset(floodmaps_path)
floodmaps
```

```
<xarray.Dataset>
Dimensions:      (x: 707, y: 474, band: 1)
Coordinates:
  * x            (x) float64 4.219e+06 4.219e+06 ... 4.263e+06 4.263e+06
  * y            (y) float64 3.346e+06 3.346e+06 ... 3.317e+06 3.317e+06
  * band         (band) int32 1
    spatial_ref  int32 ...
Data variables:
    RP10         (band, y, x) float64 ...
    RP50         (band, y, x) float64 ...
    RP100        (band, y, x) float64 ...
    RP200        (band, y, x) float64 ...
    RP500        (band, y, x) float64 ...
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
        
        ...
        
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
        [1 values with dtype=int32]
        ```
        
    
-   [x] Data variables: (5)
    
    -   RP10
        
        (band, y, x)
        
        float64
        
        ...
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        ```
        [335118 values with dtype=float64]
        ```
        
    -   RP50
        
        (band, y, x)
        
        float64
        
        ...
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        ```
        [335118 values with dtype=float64]
        ```
        
    -   RP100
        
        (band, y, x)
        
        float64
        
        ...
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        ```
        [335118 values with dtype=float64]
        ```
        
    -   RP200
        
        (band, y, x)
        
        float64
        
        ...
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        ```
        [335118 values with dtype=float64]
        ```
        
    -   RP500
        
        (band, y, x)
        
        float64
        
        ...
        
        [ ] [ ] 
        
        AREA\_OR\_POINT :
        
        Area
        
        ```
        [335118 values with dtype=float64]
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
    

```python
# make a plot of one map in the dataset
fig, ax = plt.subplots(figsize=(7, 6))
bs=floodmaps['RP500'].plot(ax=ax,cmap='Blues',add_colorbar=False,vmax=5)
ctx.add_basemap(ax=ax,crs=floodmaps.rio.crs,source=ctx.providers.CartoDB.Positron, attribution_size=6)
plt.title(f'Example of a floodmap retrieved from JRC \n for the area of {areaname}',fontsize=10);
fig.colorbar(bs, ax=ax, orientation="vertical", label='Inundation depth [m]');
```

![../../../../\_images/30cf51881dafbda5cbcbff1842c1aa623bf14b978da003ca60c51fbed84dac13.png](https://handbook.climaax.eu/_images/30cf51881dafbda5cbcbff1842c1aa623bf14b978da003ca60c51fbed84dac13.png)

Based on the hazard map extent we will define the coordinates of the area of interest (in projected coordinates, EPSG:3035).

```python
bbox = [np.min(floodmaps.x.values),np.min(floodmaps.y.values),np.max(floodmaps.x.values),np.max(floodmaps.y.values)]
bbox
```

```myst-ansi
[4218916.465706296, 3317050.856218687, 4262816.98524781, 3346462.960670721]
```

### Impact of climate change on river discharges and estimated flood hazard

We will use coarse-resolution dataset from Aqueduct Floods to assess the impact of climate change on the projected extreme river flooding. These flood maps were already pre-processed in the [hazard assessment workflow](https://handbook.climaax.eu/notebooks/workflows/FLOODS/02_River_flooding/Hazard_assessment_FLOOD_RIVER.html). If you have not yet ran the Hazard assessment script fully, you can do that now to retrieve the flood maps for climate scenarios.

```python
data_dir_aqueduct = os.path.join(hazard_data_dir,'aqueduct_floods')
return_period=250
```

```python
aq_floodmap_base = xr.open_dataset(os.path.join(data_dir_aqueduct,f'inunriver_historical_000000000WATCH_1980_rp{return_period:05}_{areaname}.nc'))
aq_floodmaps = xr.open_dataset(os.path.join(data_dir_aqueduct,f'inunriver_AllScenarios_AllModels_AllYears_rp{return_period:05}_{areaname}.nc'))
```

```python
# define discrete colormaps
cmap_flood = plt.get_cmap('Blues', 10) 
cmap_diff = plt.get_cmap('PuOr', 16) 
```

```python
# Plot baseline flood map
cmap_flood = plt.get_cmap('Blues', 10) 
fig, ax = plt.subplots(figsize=(7, 5))
bs=aq_floodmap_base['inun'].plot(ax=ax,cmap=cmap_flood,alpha=0.7,vmin=0,vmax=np.ceil(np.nanmax(aq_floodmap_base['inun'].values)), cbar_kwargs={'label':'Inundation depth [m]'})
ctx.add_basemap(ax=ax,crs=aq_floodmap_base.rio.crs,source=ctx.providers.CartoDB.Positron, attribution_size=6)
plt.title(f'Flood map for the baseline scenario (ca. 1980) \n 1 in {return_period} years return period',fontsize=14);
```

![../../../../\_images/cc3b6143371a4463fd069220cddcf94b927ba1999b08744d585313933aca4cfe.png](https://handbook.climaax.eu/_images/cc3b6143371a4463fd069220cddcf94b927ba1999b08744d585313933aca4cfe.png)

```python
# choose scenario to visualize
scenario = 'rcp8p5' # 'rcp8p5' or 'rcp4p5'
```

```python
aq_floodmaps['year'].values.tolist()
```

```myst-ansi
[2030, 2050, 2080]
```

```python
# make plot

# open dataset containing flood maps for all years and models in this scenario
lims = [0,np.ceil(np.nanmax(aq_floodmaps['inun'].isel(year=-1,scenario=-1).values))]
lims_diff = [-0.5, 0.5]

# make figure
fig, axs = plt.subplots(figsize=(11, 7),nrows=2,ncols=3,sharex=True,sharey=True, constrained_layout=True)
fig.suptitle(f'Flood maps for scenario {scenario.upper().replace("P5",".5")}, 1 in {return_period} years return period',fontsize=14);

years_all = aq_floodmaps['year'].values.tolist()

for ii,year in enumerate(years_all):
    # plot inundation depth for the given scenario and year (mean of all models)
    if ii == len(years_all)-1:
        aq_floodmaps['inun'].sel(year=year,scenario=scenario).plot(ax=axs[0,ii],alpha=0.7, cmap=cmap_flood,vmin=lims[0],vmax=lims[1],cbar_kwargs={'label': "Inundation depth [m]",'pad':0.01,'aspect':20})
    else:
        aq_floodmaps['inun'].sel(year=year,scenario=scenario).plot(ax=axs[0,ii],alpha=0.7, cmap=cmap_flood,vmin=lims[0],vmax=lims[1],add_colorbar=False)
    ctx.add_basemap(axs[0,ii], crs=aq_floodmaps.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
    axs[0,ii].set_title(f'ca. {year}',fontsize=12);
    
    # Plot difference against baseline scenario
    aq_floodmaps_diff = aq_floodmaps['inun'].sel(year=year,scenario=scenario) - aq_floodmap_base['inun']
    if ii == len(years_all)-1:
        aq_floodmaps_diff.plot(ax=axs[1,ii], cmap=cmap_diff,alpha=0.7, vmin=lims_diff[0],vmax=lims_diff[1], cbar_kwargs={'label': "Inundation depth difference [m]",'pad':0.01,'aspect':20})
    else:
        aq_floodmaps_diff.plot(ax=axs[1,ii], cmap=cmap_diff,alpha=0.7, vmin=lims_diff[0],vmax=lims_diff[1],add_colorbar=False)
    ctx.add_basemap(axs[1,ii], crs=aq_floodmaps.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
    axs[1,ii].set_title(f'{year} flood map vs. 1980 baseline',fontsize=12);

    if ii>0:
        axs[0,ii].set(ylabel=None)
        axs[1,ii].set(ylabel=None)
    axs[0,ii].xaxis.label.set_visible(False)
```

![../../../../\_images/b15ded8d30a8ccdce8274a32b5b283337675d665553d428dce64ad0479fd5246.png](https://handbook.climaax.eu/_images/b15ded8d30a8ccdce8274a32b5b283337675d665553d428dce64ad0479fd5246.png)

The figure above provides a comparison between the projected inundation depths in the future under climate scenarios and the baseline maps (1980 climate). Where negative values are shown in the comparison, it means that the inundation depth is expected to decrease, possibly due to reduced river flow. In this case we can assume that the further analysis using the JRC floodmaps for the present climate are representative (or concervatively-representative) of the future risks as well.

In case a significant increase in inundation depth is seen in the comparison maps above, it is expected that the river flood hazard at this location will increase with climate change. While not quantifying the future risk directly in this workflow, we need to keep this in mind when interpreting the results.

## Exposure - land-use data

Next we need the information on land use. We will download the land use dataset from the JRC data portal, a copy of the dataset will be saved locally for ease of access. In this notebook we use the land use maps with 100 m resolution. The land use maps can also be downloaded manually from the [JRC portal](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/LUISA/EUROPE/Basemaps/LandUse/2018/LATEST/).

```python
landuse_res = 100 # choose resolution (options: 50 or 100 m)
luisa_filename = f'LUISA_Basemap_2018_{landuse_res}m_rev0726.tif'

# Check if land use dataset has not yet been downloaded
if  not os.path.isfile(os.path.join(data_general_dir,luisa_filename)):
    # , define the URL for the LUISA basemap and download it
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

![../../../../\_images/02a8b47a189305704cec3d935d67cfc0dd53c5a138ab4f423acac8ae1a2ccb5d.png](https://handbook.climaax.eu/_images/02a8b47a189305704cec3d935d67cfc0dd53c5a138ab4f423acac8ae1a2ccb5d.png)

## Vulnerability - damage curves for land use

We will use damage curve files from the JRC that are already available in the GitHub repository folder. See the Handbook page on [vulnerability curves](https://handbook.climaax.eu/resources/FAQ/vulnerability_curves.html) for more information.

```python
# Import damage curves of the JRC from a CSV file into a pandas DataFrame
JRC_curves = pd.read_csv(os.path.join('..','00_Input_files_for_damage_analysis','JRC_damage_curves.csv'), index_col=0)

# Plot the JRC depth-damage curves
JRC_curves.plot()

# Set the title and labels for the plot
plt.title('JRC depth-damage curves for different damage classes');
plt.xlabel('Flood depth [m]');
plt.ylabel('Damage ratio [%]');
```

![../../../../\_images/2704288911be8f297f94141de0b365dc6f744b71ae96143525075bb9f8173c8a.png](https://handbook.climaax.eu/_images/2704288911be8f297f94141de0b365dc6f744b71ae96143525075bb9f8173c8a.png)

# Processing data

The maps of flooding, land use and infrastructure can be combined to assess multipe types of risk from river flooding in a region. This way we can estimate the exposure of population, infrastructure and economic assets to river floods. In this section we will align the resolutions of the datasets, prepare vulnerability curvers and calculate the damage maps.

## Combining datasets with different resolution

Before we can calculate risk indices, we will prepare the data by aligning the spatial resolution of the datasets and by calculating the vulnerability curves for economic damages based on specified information.

The flood and land use datasets have different spatial resolutions. Flood extent maps are at a resolution of 30-75 m (resolution varies with latitude), while land use data is at a constant 100 m (or 50 m) resolution. We can bring them to the same resolution. It is preferable to interpolate the flood map onto the land use grid (and not the other way around), because land use is defined in terms of discrete values and on a more convenient regularly spaced grid. We will interpolate the flood data onto the land use map grid in order to be able to calculate the damages.

```python
# Reproject the flood map to match the resolution and extent of the land use map
rps = list(floodmaps.data_vars) # available return periods

for rp in rps:
    ori_map = floodmaps[rp]
    new_map = ori_map.rio.reproject_match(land_use_local, resampling=Resampling.bilinear); del ori_map
    ds = new_map.to_dataset(); del new_map

    if (rp==rps[0]):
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
floodmaps_resampled['RP500'][0]
```

```
<xarray.DataArray 'RP500' (y: 295, x: 440)>
array([[nan, nan, nan, ..., nan, nan, nan],
       [nan, nan, nan, ..., nan, nan, nan],
       [nan, nan, nan, ..., nan, nan, nan],
       ...,
       [nan, nan, nan, ..., nan, nan, nan],
       [nan, nan, nan, ..., nan, nan, nan],
       [nan, nan, nan, ..., nan, nan, nan]])
Coordinates:
    band         int32 1
    spatial_ref  int32 0
  * x            (x) float64 4.219e+06 4.219e+06 ... 4.263e+06 4.263e+06
  * y            (y) float64 3.346e+06 3.346e+06 ... 3.317e+06 3.317e+06
Attributes:
    AREA_OR_POINT:  Area
```

xarray.DataArray

'RP500'

-   y: 295
-   x: 440

-   nan nan nan nan nan nan 1.372 ... 1.277 1.402 1.001 nan nan nan nan
    
    ```
    array([[nan, nan, nan, ..., nan, nan, nan],
           [nan, nan, nan, ..., nan, nan, nan],
           [nan, nan, nan, ..., nan, nan, nan],
           ...,
           [nan, nan, nan, ..., nan, nan, nan],
           [nan, nan, nan, ..., nan, nan, nan],
           [nan, nan, nan, ..., nan, nan, nan]])
    ```
    
-   [x] Coordinates: (4)
    
    -   band
        
        ()
        
        int32
        
        1
        
        [ ] [ ] 
        
        ```
        array(1)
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
        
        4218900.0 100.0 0.0 3346500.0 0.0 -100.0
        
        ```
        array(0)
        ```
        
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
        array([4218950., 4219050., 4219150., ..., 4262650., 4262750., 4262850.])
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
        array([3346450., 3346350., 3346250., ..., 3317250., 3317150., 3317050.])
        ```
        
    
-   [ ] Indexes: (2)
    
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([4218950.0, 4219050.0, 4219150.0, 4219250.0, 4219350.0, 4219450.0,
               4219550.0, 4219650.0, 4219750.0, 4219850.0,
               ...
               4261950.0, 4262050.0, 4262150.0, 4262250.0, 4262350.0, 4262450.0,
               4262550.0, 4262650.0, 4262750.0, 4262850.0],
              dtype='float64', name='x', length=440))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([3346450.0, 3346350.0, 3346250.0, 3346150.0, 3346050.0, 3345950.0,
               3345850.0, 3345750.0, 3345650.0, 3345550.0,
               ...
               3317950.0, 3317850.0, 3317750.0, 3317650.0, 3317550.0, 3317450.0,
               3317350.0, 3317250.0, 3317150.0, 3317050.0],
              dtype='float64', name='y', length=295))
        ```
        
    
-   [x] Attributes: (1)
    
    AREA\_OR\_POINT :
    
    Area
    

```python
rps
```

```myst-ansi
['RP10', 'RP50', 'RP100', 'RP200', 'RP500']
```

```python
for rp in rps:
    data_tif = floodmaps_resampled[rp][0]
    with rasterio.open(
        f'{tif_dir}/floodmap_resampled_{areaname}_{rp}.tif',  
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
'FLOOD_RIVER_risk/data_Bremen_Germany/LUISA_damage_info_curves_Bremen_Germany.xlsx'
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
for rp in rps:
    inun_map = os.path.join(tif_dir, f'floodmap_resampled_{areaname}_{rp}.tif') # Define file path for the flood map input 

    # Do the damage calculation and save the results
    loss_df = RasterScanner(landuse_map,
                            inun_map,
                            curve_path,
                            maxdam_path, 
                            save = True, 
                            nan_value = None, 
                            scenario_name= '{}/flood_{}_{}'.format(results_dir,areaname,rp),
                            dtype = np.int64)
    loss_df_renamed = loss_df[0].rename(columns={"damages": "{}".format(rp)})
    
    if (rp==rps[0]):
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
category_damage.sort_values(by='RP500', ascending=False, inplace=True)

# Display the resulting DataFrame (top 10 rows)
category_damage.head(10)
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>Description</th><th>RP10</th><th>RP50</th><th>RP100</th><th>RP200</th><th>RP500</th></tr></thead><tbody><tr><th>2310</th><td>Pastures</td><td>4698.974641</td><td>5744.857274</td><td>6094.357939</td><td>6407.647669</td><td>6765.933147</td></tr><tr><th>1210</th><td>Industrial or commercial units</td><td>2274.929233</td><td>3120.440346</td><td>3430.820420</td><td>3695.248569</td><td>4058.027537</td></tr><tr><th>2110</th><td>Non irrigated arable land</td><td>1471.629179</td><td>1764.365096</td><td>1857.027352</td><td>1940.347536</td><td>2035.443695</td></tr><tr><th>1241</th><td>Airport areas</td><td>1096.360942</td><td>1262.334853</td><td>1324.085906</td><td>1364.980393</td><td>1414.002736</td></tr><tr><th>1122</th><td>Low density urban fabric</td><td>403.919659</td><td>690.638972</td><td>805.677847</td><td>915.602886</td><td>1114.693493</td></tr><tr><th>1121</th><td>Medium density urban fabric</td><td>255.824227</td><td>432.829828</td><td>534.488669</td><td>602.903184</td><td>698.766489</td></tr><tr><th>1230</th><td>Port areas</td><td>258.010731</td><td>355.075402</td><td>400.671206</td><td>436.423368</td><td>474.834081</td></tr><tr><th>1123</th><td>Isolated or very low density urban fabric</td><td>228.109824</td><td>328.320560</td><td>364.583819</td><td>399.164863</td><td>450.223199</td></tr><tr><th>1421</th><td>Sport and leisure green</td><td>158.104018</td><td>196.754318</td><td>209.638689</td><td>221.788568</td><td>247.810330</td></tr><tr><th>1410</th><td>Green urban areas</td><td>121.683475</td><td>154.151736</td><td>163.692225</td><td>171.895627</td><td>184.388469</td></tr></tbody></table>

## Plot the results

Now we can plot the damages to get a spatial view of what places can potentially be most affected economically. To do this, first the damage maps for all scenarios will be loaded into memory and formatted:

```python
# load all damage maps and merge into one dataset
for rp in rps:
    damagemap = rxr.open_rasterio('{}/flood_{}_{}_damagemap.tif'.format(results_dir,areaname,rp)).squeeze()
    damagemap = damagemap.where(damagemap > 0)/10**6
    damagemap.load()
    
    # prepare for merging
    damagemap.name = 'damages'
    damagemap = damagemap.assign_coords(return_period=rp); 
    ds = damagemap.to_dataset(); del damagemap
    ds = ds.expand_dims(dim={'return_period':1})

    # merge
    if (rp==rps[0]):
        damagemap_all = ds
    else:
        damagemap_all = damagemap_all.merge(ds)
damagemap_all.x.attrs['long_name'] = 'X coordinate'; damagemap_all.x.attrs['units'] = 'm'
damagemap_all.y.attrs['long_name'] = 'Y coordinate'; damagemap_all.y.attrs['units'] = 'm'
damagemap_all.load()
```

```
<xarray.Dataset> Size: 5MB
Dimensions:        (x: 440, y: 295, return_period: 5)
Coordinates:
  * x              (x) float64 4kB 4.219e+06 4.219e+06 ... 4.263e+06 4.263e+06
  * y              (y) float64 2kB 3.346e+06 3.346e+06 ... 3.317e+06 3.317e+06
  * return_period  (return_period) <U5 100B 'RP10' 'RP100' ... 'RP50' 'RP500'
    band           int64 8B 1
    spatial_ref    int64 8B 0
Data variables:
    damages        (return_period, y, x) float64 5MB nan nan nan ... nan nan nan
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   x: 440
    -   y: 295
    -   return\_period: 5
    
-   [x] Coordinates: (5)
    
    -   x
        
        (x)
        
        float64
        
        4.219e+06 4.219e+06 ... 4.263e+06
        
        [ ] [ ] 
        
        long\_name :
        
        X coordinate
        
        units :
        
        m
        
        ```
        array([4218950., 4219050., 4219150., ..., 4262650., 4262750., 4262850.])
        ```
        
    -   y
        
        (y)
        
        float64
        
        3.346e+06 3.346e+06 ... 3.317e+06
        
        [ ] [ ] 
        
        long\_name :
        
        Y coordinate
        
        units :
        
        m
        
        ```
        array([3346450., 3346350., 3346250., ..., 3317250., 3317150., 3317050.])
        ```
        
    -   return\_period
        
        (return\_period)
        
        <U5
        
        'RP10' 'RP100' ... 'RP50' 'RP500'
        
        [ ] [ ] 
        
        ```
        array(['RP10', 'RP100', 'RP200', 'RP50', 'RP500'], dtype='<U5')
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
        
        4218900.0 100.0 0.0 3346500.0 0.0 -100.0
        
        ```
        array(0)
        ```
        
    
-   [x] Data variables: (1)
    
    -   damages
        
        (return\_period, y, x)
        
        float64
        
        nan nan nan nan ... nan nan nan nan
        
        [ ] [ ] 
        
        ```
        array([[[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]],
        
               [[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]],
        
               [[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]],
        
               [[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]],
        
               [[nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                ...,
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan],
                [nan, nan, nan, ..., nan, nan, nan]]])
        ```
        
    
-   [ ] Indexes: (3)
    
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([4218950.0, 4219050.0, 4219150.0, 4219250.0, 4219350.0, 4219450.0,
               4219550.0, 4219650.0, 4219750.0, 4219850.0,
               ...
               4261950.0, 4262050.0, 4262150.0, 4262250.0, 4262350.0, 4262450.0,
               4262550.0, 4262650.0, 4262750.0, 4262850.0],
              dtype='float64', name='x', length=440))
        ```
        
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([3346450.0, 3346350.0, 3346250.0, 3346150.0, 3346050.0, 3345950.0,
               3345850.0, 3345750.0, 3345650.0, 3345550.0,
               ...
               3317950.0, 3317850.0, 3317750.0, 3317650.0, 3317550.0, 3317450.0,
               3317350.0, 3317250.0, 3317150.0, 3317050.0],
              dtype='float64', name='y', length=295))
        ```
        
    -   return\_period
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['RP10', 'RP100', 'RP200', 'RP50', 'RP500'], dtype='object', name='return_period'))
        ```
        
    
-   [ ] Attributes: (0)
    

Now we can plot the damage maps to compare:

```python
# select return periods to plot
rps_sel = [10,50,100]

# Plot damage maps for different scenarios and return periods
fig,axs = plt.subplots(figsize=(10, 4),nrows=1,ncols=len(rps_sel),constrained_layout=True,sharex=True,sharey=True)

# define limits for the damage axis based on the map with highest damages
vrange = [0,np.nanmax(damagemap_all.isel(return_period=-1)['damages'].values)]

for rr,rp in enumerate(rps_sel):
    
    # Plot the damagemap with a color map representing damages and a color bar
    bs=damagemap_all.sel(return_period=f'RP{rps_sel[rr]}')['damages'].plot(ax=axs[rr], vmin=vrange[0], vmax=vrange[1], cmap='Reds', add_colorbar=False)
    
    ctx.add_basemap(axs[rr],crs=damagemap_all.rio.crs.to_string(),source=ctx.providers.CartoDB.Positron, attribution_size=6) # add basemap
    axs[rr].set_title(f'1 in {rps_sel[rr]} years event',fontsize=12)
    if rr>0:
        axs[rr].yaxis.label.set_visible(False)
   
fig.colorbar(bs,ax=axs[:],orientation="vertical",pad=0.01,shrink=0.9,aspect=30).set_label(label=f'Damage [mln. €]',size=14)  
fig.suptitle('River flood damages for extreme river flow scenarios in current day climate',fontsize=12);

fileout = os.path.join(plot_dir,'Result_map_{}_damages_overview.png'.format(areaname))
fig.savefig(fileout) 
```

![../../../../\_images/718a1c9129ab5a73db41cf82f482f5de30b057e9300b0f36bed5951ee8abd299.png](https://handbook.climaax.eu/_images/718a1c9129ab5a73db41cf82f482f5de30b057e9300b0f36bed5951ee8abd299.png)

To get a better indication of why certain areas are damaged more than others, we can also plot the floodmap and land use maps in one figure for a given return period.

```python
# Select year and return period to plot:
year = 2050
rp = 100

# load damage map
damagemap = rxr.open_rasterio('{}/flood_{}_RP{}_damagemap.tif'.format(results_dir,areaname,rp))
damagemap = damagemap.where(damagemap > 0)/10**6
```

```python
fig, ([ax1, ax2, ax3]) = plt.subplots(figsize=(12, 4),nrows=1,ncols=3,sharex=True,sharey=True,layout='constrained')

# Plot flood damages on the first plot
damagemap.plot(ax=ax1, cmap='Reds', cbar_kwargs={'label': "Damage [mln. €]",'pad':0.01,'shrink':0.95,'aspect':30})
ax1.set_title(f'Flood damages')
ax1.set_xlabel('X coordinate in the projection'); ax1.set_ylabel('Y coordinate in the projection')

# Plot inundation depth on the second plot
max_inun=5 # set max depth to include in the colorbar
floodmaps_resampled[f'RP{rp}'].plot(ax=ax2, cmap='Blues', vmax=max_inun, cbar_kwargs={'label': "Inundation depth [m]",'pad':0.01,'shrink':0.95,'aspect':30})
ax2.set_title(f'Flood depth')
ax2.set_xlabel('X coordinate in the projection'); ax2.set_ylabel('Y coordinate in the projection')
ax2.yaxis.label.set_visible(False)

# Plot land use on the third plot with custom colors
land_use_local.plot(ax=ax3, levels=LUISA_values, colors=LUISA_colors, cbar_kwargs={'label': "Land use class [-]",'pad':0.01,'shrink':0.95,'aspect':30})
ax3.set_title('LUISA land cover')
ax3.set_xlabel('X coordinate in the projection'); ax3.set_ylabel('Y coordinate in the projection')
ax3.yaxis.label.set_visible(False)

plt.suptitle(f'Maps of flood and associated damages for extreme river water level scenarios in current climate \n 1 in {rp} year extreme event',fontsize=12)

# Add a map background to each plot using Contextily
ctx.add_basemap(ax1, crs=damagemap.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
ctx.add_basemap(ax2, crs=floodmaps_resampled.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)
ctx.add_basemap(ax3, crs=land_use_local.rio.crs.to_string(), source=ctx.providers.CartoDB.Positron)

# Display the plot
plt.show()

fileout = os.path.join(plot_dir,'Result_map_{}_rp{}.png'.format(areaname,rp))
fig.savefig(fileout) 
```

![../../../../\_images/ae494346876cc7591bc9d1b1e9fbebc6d55748447fca910674dd2d4d13ebcf4f.png](https://handbook.climaax.eu/_images/ae494346876cc7591bc9d1b1e9fbebc6d55748447fca910674dd2d4d13ebcf4f.png)

Here we see both the the potential flood depths and the associated economic damages. This overview helps to see which areas carry the most economic risk under the flooding scenarios.

Make sure to check the results and try to explain why high damages do or do not occur in case of high innundation.

## Conclusions

Now that you were able to calculate damage maps based on flood maps and view the results, it is time to revisit the information about the accuracy and applicability of European flood maps to local contexts.

Consider the following questions:

-   How accurate do you think this result is for your local context? Are there geographical and/or infrastructural factors that make this result less accurate?
    
-   What information are you missing that could make this assessment more accurate?
    
-   What can you already learn from these maps of river flood potential and maps of potential damages?
    
-   How do you expect the projected damages due to river flooding to change under climate change in this region?
    

Important

In this risk workflow we learned:

-   How to access use European-scale land use datasets.
    
-   How to assign each land use with a vulnerability curve and maximum damage.
    
-   Combining the flood (hazard), land use (exposure), and the vulnerability curves (vulnerability) to obtain an economic damage estimate.
    
-   Understand where damage comes from and how exposure and vulnerability are an important determinant of risk.
    

## Contributors

Applied research institute Deltares (The Netherlands)

Institute for Environmental Studies, VU Amsterdam (The Netherlands)

Authors of the workflow:  
Natalia Aleksandrova (Deltares) Ted Buskop (Deltares, VU Amsterdam)
