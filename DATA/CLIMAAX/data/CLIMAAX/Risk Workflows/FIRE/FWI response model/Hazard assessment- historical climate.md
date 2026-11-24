---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "FIRE"
workflow: "FWI response model"
hierarchy: ["FIRE","FWI response model","Hazard assessment: historical climate"]
level: 3
title: "Hazard assessment: historical climate"
url: "https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/hazard_assessment_historical.html"
scraped_at: "2026-11-18T12:08:17.322Z"
code_included: true
---

# Hazard assessment: historical climate

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FIRE](https://github.com/CLIMAAX/FIRE) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this notebook, we extract data for a location of interest from the Fire Weather Index (FWI) dataset of [El Garroussi et al. (2024)](https://doi.org/10.1038/s41612-024-00575-8) and explore the historical timeseries contained in the dataset.

## Preparation work

### Load libraries

Information about the libraries used in this workflow

-   [pathlib](https://docs.python.org/3/library/pathlib.html) - Convenient file path representation and manipulation.
    
-   [cartopy](https://scitools.org.uk/cartopy/docs/latest/) - Geospatial data visualization with map projections.
    
-   [matplotlib](https://matplotlib.org/) - Comprehensive plotting library for Python.
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations, widely used for array operations and mathematical functions.
    
-   [pandas](https://pandas.pydata.org/) - A data manipulation and analysis library, essential for working with structured data in tabular form.
    
-   [geopandas](https://geopandas.org/en/stable/index.html) - Geometric operations for geospatial data in pandas.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - Library for working with labelled multi-dimensional arrays.
    
-   [earthkit.meteo](https://earthkit-plots.readthedocs.io/en/latest/) - Meteorological computations and statistical analysis.
    
-   [gisco\_geodata](https://github.com/alecsandrei/gisco-geodata) - Access to the European Commission’s GISCO geospatial data.
    

Most of these libraries depend on other libraries in the background, e.g., [scipy.stats](https://docs.scipy.org/doc/scipy/reference/stats.html) for statistical data processing, [matplotlib](https://matplotlib.org/) for plotting via earthkit.plots or [dask](https://www.dask.org/) and [zarr](https://zarr.readthedocs.io/) to read data with xarray.

```python
import pathlib

import cartopy.crs as ccrs
import earthkit.meteo.stats as ekm_stats
import geopandas as gpd
import gisco_geodata
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
```

### Path configuration

```python
data_dir = pathlib.Path("./data")
```

## Step 1: Load FWI dataset

We use the perturbed historical Fire Weather Index simulations of [El Garroussi (2024)](https://doi.org/10.5281/zenodo.10458186) to construct our FWI response model. The original dataset is a collection of GRIB files where each file contains one perturbed simulation and each GRIB message inside the files represents a horizontal slice for an output timestep.

### Option 1A: zarr dataset from CLIMAAX cloud storage (recommended)

For the purposes of this workflow, the layout of the dataset as available on Zenodo is inconvenient, as we are interested in accessing all simulations and all timesteps but only for a specific location and not the full horizontal slice. CLIMAAX provides a [mirror of the original dataset](https://handbook.climaax.eu/resources/datasets/fwi_1981-2010_europe.html) in a zarr format and with reordered and chunked dimensions specifically to make the local-in-space access pattern in this workflow efficient. This avoids the need to download the full dataset (~50 GB) only to subsequently discard most of the data in an analysis for a limited spatial domain. We load the access-optimized dataset here:

```python
fwi = xr.open_zarr("https://object-store.os-api.cci1.ecmwf.int/climaax/fwi_1981-2010_europe/", chunks={}, decode_timedelta=True)
```

### Option 1B: original dataset from Zenodo

If you have the original dataset from Zenodo and do not wish to use the CLIMAAX-provided cloud dataset, you can use the following cell to load the GRIB files with xarray into a compatible dataset instead: (uncomment the code first)

```python
#def add_delta_coords(ds):
#    """Add dp and dt coordinates based on values in filenames"""
#    path = ds.encoding["source"]
#    assert path[-27] == "T" and path[-22] == "P"
#    return ds.assign_coords({
#        "dt": [float(path[-26:-23])],
#        "dp": [float(path[-21:-18])]
#    })

## Needs earthkit or cfgrib engine to read GRIB files with xarray
#fwi = xr.open_mfdataset(
#    "data/FWI_EU_1981-2010/FWI_T*_P*_EU_1981_2010.grib",
#    engine="earthkit",
#    preprocess=add_delta_coords,
#    chunks={}
#)
#fwi = fwi.dropna("values", how="any")
```

Warning

The option to run the workflow based on the original Zenodo data is provided here for completeness. You will experience significantly higher memory consumption and computing times when using this dataset compared to the zarr dataset in Option A.

### Adding convenience

Preselect the `fwinx` variable (fire weather index) for all future access:

```python
fwi = fwi["fwinx"]
```

Shift the longitude coordinate into the range (-180, 180) from (0, 360) to avoid a discontinuity at the prime meridian in the middle of Europe:

```python
fwi["longitude"] = (fwi["longitude"] + 180) % 360 - 180
```

Convert the precipitation change coordinate to relative percentages:

```python
fwi = fwi.assign_coords({"dp": 100 * (fwi.coords["dp"] - 1)})
```

### Dataset information

```python
fwi
```

```
<xarray.DataArray 'fwinx' (values: 12235, dp: 6, dt: 6, time: 10957)> Size: 39GB
dask.array<open_dataset-fwinx, shape=(12235, 6, 6, 10957), dtype=float64, chunksize=(32, 6, 6, 10957), chunktype=numpy.ndarray>
Coordinates:
    latitude    (values) float64 98kB dask.array<chunksize=(12235,), meta=np.ndarray>
    longitude   (values) float64 98kB dask.array<chunksize=(12235,), meta=np.ndarray>
  * dp          (dp) float64 48B -40.0 -20.0 0.0 20.0 40.0 60.0
  * dt          (dt) float64 48B 0.0 1.0 2.0 3.0 4.0 5.0
  * time        (time) datetime64[ns] 88kB 1981-01-01 1981-01-02 ... 2010-12-31
    valid_time  (time) datetime64[ns] 88kB dask.array<chunksize=(10957,), meta=np.ndarray>
    step        timedelta64[ns] 8B ...
    surface     float64 8B ...
Dimensions without coordinates: values
Attributes: (12/20)
    GRIB_N:                          320
    GRIB_NV:                         0
    GRIB_cfName:                     unknown
    GRIB_cfVarName:                  fwinx
    GRIB_dataType:                   fc
    GRIB_gridDefinitionDescription:  Gaussian latitude/longitude
    ...                              ...
    GRIB_stepUnits:                  1
    GRIB_typeOfLevel:                surface
    GRIB_units:                      Numeric
    long_name:                       Forest fire weather index (as defined by...
    standard_name:                   unknown
    units:                           Numeric
```

xarray.DataArray

'fwinx'

-   values: 12235
-   dp: 6
-   dt: 6
-   time: 10957

-   dask.array<chunksize=(32, 6, 6, 10957), meta=np.ndarray>
    
    <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>35.96 GiB</td><td>96.30 MiB</td></tr><tr><th>Shape</th><td>(12235, 6, 6, 10957)</td><td>(32, 6, 6, 10957)</td></tr><tr><th>Dask graph</th><td colspan="2">383 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="552" height="90" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="25" x2="120" y2="25" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="25" style="stroke-width:2"></line><line x1="3" y1="0" x2="3" y2="25"></line><line x1="7" y1="0" x2="7" y2="25"></line><line x1="10" y1="0" x2="10" y2="25"></line><line x1="14" y1="0" x2="14" y2="25"></line><line x1="18" y1="0" x2="18" y2="25"></line><line x1="22" y1="0" x2="22" y2="25"></line><line x1="26" y1="0" x2="26" y2="25"></line><line x1="29" y1="0" x2="29" y2="25"></line><line x1="33" y1="0" x2="33" y2="25"></line><line x1="37" y1="0" x2="37" y2="25"></line><line x1="41" y1="0" x2="41" y2="25"></line><line x1="44" y1="0" x2="44" y2="25"></line><line x1="48" y1="0" x2="48" y2="25"></line><line x1="52" y1="0" x2="52" y2="25"></line><line x1="56" y1="0" x2="56" y2="25"></line><line x1="59" y1="0" x2="59" y2="25"></line><line x1="63" y1="0" x2="63" y2="25"></line><line x1="67" y1="0" x2="67" y2="25"></line><line x1="71" y1="0" x2="71" y2="25"></line><line x1="75" y1="0" x2="75" y2="25"></line><line x1="78" y1="0" x2="78" y2="25"></line><line x1="82" y1="0" x2="82" y2="25"></line><line x1="86" y1="0" x2="86" y2="25"></line><line x1="90" y1="0" x2="90" y2="25"></line><line x1="93" y1="0" x2="93" y2="25"></line><line x1="97" y1="0" x2="97" y2="25"></line><line x1="101" y1="0" x2="101" y2="25"></line><line x1="105" y1="0" x2="105" y2="25"></line><line x1="108" y1="0" x2="108" y2="25"></line><line x1="112" y1="0" x2="112" y2="25"></line><line x1="116" y1="0" x2="116" y2="25"></line><line x1="120" y1="0" x2="120" y2="25" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,25.412616514582485 0.0,25.412616514582485" style="fill:#8B4903A0;stroke-width:0"></polygon><text x="60.0" y="45.41261651458248" font-size="1.0rem" font-weight="100" text-anchor="middle">12235</text> <text x="140.0" y="12.706308257291242" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.0,12.706308257291242)">1</text> <line x1="190" y1="0" x2="204" y2="14" style="stroke-width:2"></line><line x1="190" y1="25" x2="204" y2="40" style="stroke-width:2"></line><line x1="190" y1="0" x2="190" y2="25" style="stroke-width:2"></line><line x1="204" y1="14" x2="204" y2="40" style="stroke-width:2"></line><polygon points="190.0,0.0 204.9485979497544,14.948597949754403 204.9485979497544,40.36121446433689 190.0,25.412616514582485" style="fill:#ECB172A0;stroke-width:0"></polygon><line x1="190" y1="0" x2="297" y2="0" style="stroke-width:2"></line><line x1="204" y1="14" x2="312" y2="14" style="stroke-width:2"></line><line x1="190" y1="0" x2="204" y2="14" style="stroke-width:2"></line><line x1="297" y1="0" x2="312" y2="14" style="stroke-width:2"></line><polygon points="190.0,0.0 297.4654679199019,0.0 312.4140658696563,14.948597949754403 204.9485979497544,14.948597949754403" style="fill:#ECB172A0;stroke-width:0"></polygon><line x1="204" y1="14" x2="312" y2="14" style="stroke-width:2"></line><line x1="204" y1="40" x2="312" y2="40" style="stroke-width:2"></line><line x1="204" y1="14" x2="204" y2="40" style="stroke-width:2"></line><line x1="312" y1="14" x2="312" y2="40" style="stroke-width:2"></line><polygon points="204.9485979497544,14.948597949754403 312.4140658696563,14.948597949754403 312.4140658696563,40.36121446433689 204.9485979497544,40.36121446433689" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="258.68133190970536" y="60.36121446433689" font-size="1.0rem" font-weight="100" text-anchor="middle">10957</text> <text x="332.4140658696563" y="27.654906207045645" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,332.4140658696563,27.654906207045645)">6</text> <text x="187.4742989748772" y="52.88691548945969" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(45,187.4742989748772,52.88691548945969)">6</text></svg></td></tr></tbody></table>
    
-   [x] Coordinates: (8)
    
    -   latitude
        
        (values)
        
        float64
        
        dask.array<chunksize=(12235,), meta=np.ndarray>
        
        [ ] [ ] 
        
        long\_name :
        
        latitude
        
        standard\_name :
        
        latitude
        
        units :
        
        degrees\_north
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>95.59 kiB</td><td>95.59 kiB</td></tr><tr><th>Shape</th><td>(12235,)</td><td>(12235,)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="75" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="25" x2="120" y2="25" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="25" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="25" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,25.412616514582485 0.0,25.412616514582485" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.0" y="45.41261651458248" font-size="1.0rem" font-weight="100" text-anchor="middle">12235</text> <text x="140.0" y="12.706308257291242" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.0,12.706308257291242)">1</text></svg></td></tr></tbody></table>
        
    -   longitude
        
        (values)
        
        float64
        
        dask.array<chunksize=(12235,), meta=np.ndarray>
        
        [ ] [ ] 
        
        long\_name :
        
        longitude
        
        standard\_name :
        
        longitude
        
        units :
        
        degrees\_east
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>95.59 kiB</td><td>95.59 kiB</td></tr><tr><th>Shape</th><td>(12235,)</td><td>(12235,)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 5 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="75" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="25" x2="120" y2="25" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="25" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="25" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,25.412616514582485 0.0,25.412616514582485" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.0" y="45.41261651458248" font-size="1.0rem" font-weight="100" text-anchor="middle">12235</text> <text x="140.0" y="12.706308257291242" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.0,12.706308257291242)">1</text></svg></td></tr></tbody></table>
        
    -   dp
        
        (dp)
        
        float64
        
        \-40.0 -20.0 0.0 20.0 40.0 60.0
        
        [ ] [ ] 
        
        ```
        array([-40., -20.,   0.,  20.,  40.,  60.])
        ```
        
    -   dt
        
        (dt)
        
        float64
        
        0.0 1.0 2.0 3.0 4.0 5.0
        
        [ ] [ ] 
        
        ```
        array([0., 1., 2., 3., 4., 5.])
        ```
        
    -   time
        
        (time)
        
        datetime64\[ns\]
        
        1981-01-01 ... 2010-12-31
        
        [ ] [ ] 
        
        long\_name :
        
        initial time of forecast
        
        standard\_name :
        
        forecast\_reference\_time
        
        ```
        array(['1981-01-01T00:00:00.000000000', '1981-01-02T00:00:00.000000000',
               '1981-01-03T00:00:00.000000000', ..., '2010-12-29T00:00:00.000000000',
               '2010-12-30T00:00:00.000000000', '2010-12-31T00:00:00.000000000'],
              dtype='datetime64[ns]')
        ```
        
    -   valid\_time
        
        (time)
        
        datetime64\[ns\]
        
        dask.array<chunksize=(10957,), meta=np.ndarray>
        
        [ ] [ ] 
        
        long\_name :
        
        time
        
        standard\_name :
        
        time
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>85.60 kiB</td><td>85.60 kiB</td></tr><tr><th>Shape</th><td>(10957,)</td><td>(10957,)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 2 graph layers</td></tr><tr><th>Data type</th><td colspan="2">datetime64[ns] numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="75" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="25" x2="120" y2="25" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="25" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="25" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,25.412616514582485 0.0,25.412616514582485" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.0" y="45.41261651458248" font-size="1.0rem" font-weight="100" text-anchor="middle">10957</text> <text x="140.0" y="12.706308257291242" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.0,12.706308257291242)">1</text></svg></td></tr></tbody></table>
        
    -   step
        
        ()
        
        timedelta64\[ns\]
        
        ...
        
        [ ] [ ] 
        
        long\_name :
        
        time since forecast\_reference\_time
        
        standard\_name :
        
        forecast\_period
        
        ```
        [1 values with dtype=timedelta64[ns]]
        ```
        
    -   surface
        
        ()
        
        float64
        
        ...
        
        [ ] [ ] 
        
        long\_name :
        
        original GRIB coordinate for key: level(surface)
        
        units :
        
        1
        
        ```
        [1 values with dtype=float64]
        ```
        
    
-   [ ] Attributes: (20)
    
    GRIB\_N :
    
    320
    
    GRIB\_NV :
    
    0
    
    GRIB\_cfName :
    
    unknown
    
    GRIB\_cfVarName :
    
    fwinx
    
    GRIB\_dataType :
    
    fc
    
    GRIB\_gridDefinitionDescription :
    
    Gaussian latitude/longitude
    
    GRIB\_gridType :
    
    reduced\_gg
    
    GRIB\_missingValue :
    
    3.4028234663852886e+38
    
    GRIB\_name :
    
    Forest fire weather index (as defined by the Canadian Forest Service)
    
    GRIB\_numberOfPoints :
    
    542080
    
    GRIB\_paramId :
    
    260540
    
    GRIB\_pl :
    
    \[18, 25, 36, 40, 45, 50, 60, 64, 72, 72, 75, 81, 90, 96, 100, 108, 120, 120, 125, 135, 144, 144, 150, 160, 180, 180, 180, 192, 192, 200, 216, 216, 216, 225, 240, 240, 240, 250, 256, 270, 270, 288, 288, 288, 300, 300, 320, 320, 320, 324, 360, 360, 360, 360, 360, 360, 375, 375, 384, 384, 400, 400, 405, 432, 432, 432, 432, 450, 450, 450, 480, 480, 480, 480, 480, 486, 500, 500, 500, 512, 512, 540, 540, 540, 540, 540, 576, 576, 576, 576, 576, 576, 600, 600, 600, 600, 640, 640, 640, 640, 640, 640, 640, 648, 648, 675, 675, 675, 675, 720, 720, 720, 720, 720, 720, 720, 720, 720, 729, 750, 750, 750, 750, 768, 768, 768, 768, 800, 800, 800, 800, 800, 800, 810, 810, 864, 864, 864, 864, 864, 864, 864, 864, 864, 864, 864, 900, 900, 900, 900, 900, 900, 900, 900, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 972, 972, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1024, 1024, 1024, 1024, 1024, 1024, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1152, 1152, 1152, 1152, 1152, 1152, 1152, 1152, 1152, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1215, 1215, 1215, 1215, 1215, 1215, 1215, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1280, 1215, 1215, 1215, 1215, 1215, 1215, 1215, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200, 1152, 1152, 1152, 1152, 1152, 1152, 1152, 1152, 1152, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1125, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1080, 1024, 1024, 1024, 1024, 1024, 1024, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 972, 972, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 960, 900, 900, 900, 900, 900, 900, 900, 900, 864, 864, 864, 864, 864, 864, 864, 864, 864, 864, 864, 810, 810, 800, 800, 800, 800, 800, 800, 768, 768, 768, 768, 750, 750, 750, 750, 729, 720, 720, 720, 720, 720, 720, 720, 720, 720, 675, 675, 675, 675, 648, 648, 640, 640, 640, 640, 640, 640, 640, 600, 600, 600, 600, 576, 576, 576, 576, 576, 576, 540, 540, 540, 540, 540, 512, 512, 500, 500, 500, 486, 480, 480, 480, 480, 480, 450, 450, 450, 432, 432, 432, 432, 405, 400, 400, 384, 384, 375, 375, 360, 360, 360, 360, 360, 360, 324, 320, 320, 320, 300, 300, 288, 288, 288, 270, 270, 256, 250, 240, 240, 240, 225, 216, 216, 216, 200, 192, 192, 180, 180, 180, 160, 150, 144, 144, 135, 125, 120, 120, 108, 100, 96, 90, 81, 75, 72, 72, 64, 60, 50, 45, 40, 36, 25, 18\]
    
    GRIB\_shortName :
    
    fwinx
    
    GRIB\_stepType :
    
    instant
    
    GRIB\_stepUnits :
    
    1
    
    GRIB\_typeOfLevel :
    
    surface
    
    GRIB\_units :
    
    Numeric
    
    long\_name :
    
    Forest fire weather index (as defined by the Canadian Forest Service)
    
    standard\_name :
    
    unknown
    
    units :
    
    Numeric
    

Note

The precipitation and temperature perturbations in the simulations are quantified by the `dp` and `dt` coordinates:

-   `dp`: precipitation, relative change (`-20` = 20% less, `0` = no change, `20` = 20% more, etc.)
    
-   `dt`: temperature, absolute change (`0.0` = no warming, `1.0` = warming by 1°C, etc.)
    

Each parameter is specified relative to the actual historical climate as represented in ERA5 (unperturbed simulation with `dp=0.0`, `dt=0.0`).

We extract some basic information from the dataset for later use:

```python
data_year_start = fwi.coords["time"].dt.year.min().values
data_year_end = fwi.coords["time"].dt.year.max().values

grid_lat = fwi.coords["latitude"].values
grid_lon = fwi.coords["longitude"].values
```

## Step 2: Extract and aggregate regional data

We extract data for a region of interest. The goal in this step is to obtain a single timeseries per simulation experiment for further processing by reducing the data along the latitude and longitude dimensions.

Here, we compute the average conditions of all grid points of a [NUTS](https://ec.europa.eu/eurostat/web/nuts/) region.

Note

A reduction of the dimensionality of the dataset arises as a requirement of the data presentation/visualization. The input dataset has 5 dimensions (latitude, longitude, time and two for the perturbations) and the method of analysis employed in the hazard assessment workflow introduces additional parameters (FWI threshold, climate projection scenario). A reduction to a dimensionality suitable for visualization therefore requires a reduction.

Here, we start the analysis with an aggregation in space, but other schemes can can be implemented on top of the full-dimensional dataset loaded in Step 1.

Specify a NUTS region and retrieve the required geographical information for selecting grid points:

```python
nuts = gisco_geodata.NUTS()
region = nuts.get(
    countries="ES61",  # put a NUTS ID here
    nuts_level="LEVL_2",  # adjust the NUTS level to match your ID
    scale="10M",  # select data resolution (1M, 3M, 10M, 20M or 60M)
    spatial_type="RG",
    projection="4326"
)

# Extract a label from the NUTS data (override with a custom name if desired)
location = "+".join(region["NUTS_ID"])

print(f"Selected NUTS domain: {location}")
```

```myst-ansi
Selected NUTS domain: ES61
```

Tip

To customize the workflow,

-   put the ID of a NUTS region of your choice for the `countries` argument and make sure the `nuts_level` argument is adjusted appropriately or
    
-   load a shapefile of your choice into the variable `region` instead and assign a label to the variable `location`.
    

Select all grid points inside the chosen NUTS domain:

```python
grid_points = gpd.GeoDataFrame().set_geometry(
    gpd.points_from_xy(fwi.coords["longitude"], fwi.coords["latitude"], crs="EPSG:4326")
)
nuts_grid_points = gpd.sjoin(grid_points, region, how="inner")

nuts_grid_lon = nuts_grid_points.geometry.x
nuts_grid_lat = nuts_grid_points.geometry.y
```

Visualize all selected grid points:

```python
fig, ax = plt.subplots(1, 1, figsize=(10, 6), subplot_kw={
    "projection": ccrs.LambertConformal(central_longitude=10)
})

ax.scatter(nuts_grid_lon, nuts_grid_lat, s=5, transform=ccrs.PlateCarree(),
        label=f"selected grid points\nfor {location} ({len(nuts_grid_points)})")

ax.legend()
ax.set_extent([-15, 40, 30, 70], crs=ccrs.PlateCarree())
ax.coastlines()
ax.gridlines()
```

```myst-ansi
<cartopy.mpl.gridliner.Gridliner at 0x17f802990>
```

![../../../../\_images/7ad48f4bfead6561668e00d312f762261f6cd35d428b6f56d034f744892af8e1.png](https://handbook.climaax.eu/_images/7ad48f4bfead6561668e00d312f762261f6cd35d428b6f56d034f744892af8e1.png)

To reduce the dataset, take the mean over all selected grid points:

```python
nuts_lon_mask = np.isin(grid_lon, nuts_grid_lon)
nuts_lat_mask = np.isin(grid_lat, nuts_grid_lat)

location_fwi = fwi[nuts_lon_mask & nuts_lat_mask].mean(dim="values").load()
```

Important

The method of aggregation chosen here has significant impact on the interpretation of the results of following analysis. The mean taken by default generally dampens the magnitude of the largest extrema of the dataset, resulting in a more conservative estimate of fire danger for the region. Other options to consider are taking the maximum as a highest-hazard scenario or the minimum as a lowest-hazard scenario for the region.

## Step 3: Select simulation

The FWI timeseries data from the historical model simulations is now ready for processing. Take data from the unperturbed simulation to explore the properties of the historical reference climate:

```python
fwi_series = location_fwi.sel({"dp": 0.0, "dt": 0.0}).to_series()
```

Tip

You can replace the values of `dp` and `dt` in the cell above to consider data from a perturbed scenario in the plots of the next section.

## Step 4: Analysis

### Yearly variation of FWI

Visualize the yearly evolution of FWI for the 30-year timeseries in terms of the minimum, median, maximum and intermediate 25 and 75 percentiles on each day of the year.

```python
fwi_series_years = fwi_series.set_axis(
    pd.MultiIndex.from_arrays([
        fwi_series.index.year,
        fwi_series.index.dayofyear
    ], names=["year", "dayofyear"])
).to_xarray()
```

```python
fig, ax = plt.subplots(1, 1, figsize=(10, 4))

ax.set_title(f"Day-of-year statistics of FWI in {location} ({data_year_start}-{data_year_end})")

ax.fill_between(fwi_series_years["dayofyear"], fwi_series_years.min(dim="year"), fwi_series_years.max(dim="year"), facecolor="#CCC", label="min-max")
ax.fill_between(fwi_series_years["dayofyear"], fwi_series_years.quantile(0.25, dim="year"), fwi_series_years.quantile(0.75, dim="year"), facecolor="#999", label="25-75%")
ax.plot(fwi_series_years["dayofyear"], fwi_series_years.median(dim="year"), color="k", label="median")

ax.legend()
ax.grid(axis="y", color="k", alpha=0.2)
ax.set_xlabel("day of year")
ax.set_ylabel("FWI")
```

```myst-ansi
Text(0, 0.5, 'FWI')
```

![../../../../\_images/3014beedd12433d506b7a4d001ef5759de4cb4e1df5585b045f86d63815e1b6c.png](https://handbook.climaax.eu/_images/3014beedd12433d506b7a4d001ef5759de4cb4e1df5585b045f86d63815e1b6c.png)

### Return period estimation

Estimate the return period of the maximum FWI in a given year based on the historical timeseries:

```python
def ranked_table(fwi_series):
    # Yearly maximum FWI
    fwi_max = fwi_series.groupby(fwi_series.index.year).max()
    # Prepare DataFrame for analysis
    df = fwi_max.to_frame(name="FWI")
    df["rank"] = df.rank(method="min", ascending=False)
    # Probability of exceedance (in %) with Weibull formula
    df["PE"] = (df["rank"] / (len(df) + 1)) * 100
    # Convert probability to return period (in years)
    df["RP"] = 100. / df["PE"]
    # Sort the DataFrame based on rank (i.e. FWI values)
    return df.reset_index().set_index("rank").sort_index()
```

```python
fwi_ranked = ranked_table(fwi_series)

# Display table of ranked years
fwi_ranked.round(1)
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>time</th><th>FWI</th><th>PE</th><th>RP</th></tr><tr><th>rank</th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>1.0</th><td>1994</td><td>69.0</td><td>3.2</td><td>31.0</td></tr><tr><th>2.0</th><td>2009</td><td>67.3</td><td>6.5</td><td>15.5</td></tr><tr><th>3.0</th><td>1995</td><td>62.0</td><td>9.7</td><td>10.3</td></tr><tr><th>4.0</th><td>2000</td><td>61.5</td><td>12.9</td><td>7.8</td></tr><tr><th>5.0</th><td>2003</td><td>60.8</td><td>16.1</td><td>6.2</td></tr><tr><th>6.0</th><td>1981</td><td>60.0</td><td>19.4</td><td>5.2</td></tr><tr><th>7.0</th><td>1998</td><td>58.5</td><td>22.6</td><td>4.4</td></tr><tr><th>8.0</th><td>2005</td><td>58.4</td><td>25.8</td><td>3.9</td></tr><tr><th>9.0</th><td>1983</td><td>58.1</td><td>29.0</td><td>3.4</td></tr><tr><th>10.0</th><td>2001</td><td>57.7</td><td>32.3</td><td>3.1</td></tr><tr><th>11.0</th><td>1996</td><td>57.1</td><td>35.5</td><td>2.8</td></tr><tr><th>12.0</th><td>2010</td><td>57.1</td><td>38.7</td><td>2.6</td></tr><tr><th>13.0</th><td>1988</td><td>57.0</td><td>41.9</td><td>2.4</td></tr><tr><th>14.0</th><td>1992</td><td>56.9</td><td>45.2</td><td>2.2</td></tr><tr><th>15.0</th><td>2007</td><td>56.9</td><td>48.4</td><td>2.1</td></tr><tr><th>16.0</th><td>1989</td><td>56.8</td><td>51.6</td><td>1.9</td></tr><tr><th>17.0</th><td>2006</td><td>56.7</td><td>54.8</td><td>1.8</td></tr><tr><th>18.0</th><td>1985</td><td>56.4</td><td>58.1</td><td>1.7</td></tr><tr><th>19.0</th><td>1999</td><td>56.1</td><td>61.3</td><td>1.6</td></tr><tr><th>20.0</th><td>1982</td><td>54.5</td><td>64.5</td><td>1.6</td></tr><tr><th>21.0</th><td>1991</td><td>54.3</td><td>67.7</td><td>1.5</td></tr><tr><th>22.0</th><td>1990</td><td>53.1</td><td>71.0</td><td>1.4</td></tr><tr><th>23.0</th><td>1993</td><td>53.0</td><td>74.2</td><td>1.3</td></tr><tr><th>24.0</th><td>1984</td><td>52.7</td><td>77.4</td><td>1.3</td></tr><tr><th>25.0</th><td>1986</td><td>52.5</td><td>80.6</td><td>1.2</td></tr><tr><th>26.0</th><td>2002</td><td>52.3</td><td>83.9</td><td>1.2</td></tr><tr><th>27.0</th><td>2008</td><td>52.1</td><td>87.1</td><td>1.1</td></tr><tr><th>28.0</th><td>1987</td><td>51.0</td><td>90.3</td><td>1.1</td></tr><tr><th>29.0</th><td>2004</td><td>49.3</td><td>93.5</td><td>1.1</td></tr><tr><th>30.0</th><td>1997</td><td>47.8</td><td>96.8</td><td>1.0</td></tr></tbody></table>

For example, an entry of

-   **rank**: 10.0
    
-   **year**: 2001
    
-   **FWI**: 57.7
    
-   **PE**: 32.3
    
-   **RP**: 3.1
    

in the table would mean that the highest value of the FWI seen in the year 2001 at the selected location was approximately 57.7, making it the 10th highest-ranking year of the full timeseries. The **probability of exceedance (PE)** for experiencing a FWI larger or equal to 57.7 in any given year is estimated around 32.3% based on the data with a corresponding **return period (RP)** of 3.1 years.

Note

The length of the timeseries restricts the length of the maximum return period unless further assumptions are made.

### Continuous model for probability of exceedance

We “fill the gaps” in the table above by fitting a Gumbel distribution as a statistical model for extreme values to the yearly FWI maxima. This results in a continuous curve for the probability of exceedance.

```python
# Fit the statistical model
fwi_dist = ekm_stats.GumbelDistribution.fit(fwi_ranked["FWI"].values)

# Evaluate the fitted distribution for plotting
fwi_samples = pd.DataFrame({
    "FWI": np.linspace(min(fwi_ranked["FWI"])-5, max(fwi_ranked["FWI"])+5, 100)
})
fwi_samples["PE"] = 100. * fwi_dist.cdf(fwi_samples["FWI"].values)
fwi_samples["RP"] = ekm_stats.value_to_return_period(fwi_dist, fwi_samples["FWI"].values)
```

Check the quality of the fit by plotting the probability of exceedance based on the fitted distribution model together with the estimated probability of exceedance from the ranked table above:

```python
fig, ax = plt.subplots(1, 1, figsize=(8, 6))
ax.set_title(f"FWI probability of exceedance in {location} ({data_year_start}-{data_year_end})")

ax.plot(fwi_samples["FWI"], fwi_samples["PE"], label="distribution fit")
ax.scatter(fwi_ranked["FWI"], fwi_ranked["PE"], label="data")

ax.legend()
ax.grid(color="k", alpha=0.2)
ax.set_xlabel("FWI")
ax.set_ylabel("probability of exceedance (%)")
```

```myst-ansi
Text(0, 0.5, 'probability of exceedance (%)')
```

![../../../../\_images/9822b6c1edad2001117aecf38997356fae4c026b680c13c010b2ccaa19fe1ab9.png](https://handbook.climaax.eu/_images/9822b6c1edad2001117aecf38997356fae4c026b680c13c010b2ccaa19fe1ab9.png)

The fittted distribution should follow the data closely (though not necessarily exactly). It allows us to fill the gaps between the samples from the table and to extrapolate to return periods longer than the 30 year span of the dataset.

### Duration of the average fire season

Define the length of the average fire season as the number of days where the FWI exceeds half the value of the 20-year return period, following [El Garroussi et al. (2024)](https://doi.org/10.1038/s41612-024-00575-8).

First, determine the FWI of the 20-year return period based on the maximum values distribution:

```python
fwi_20yr = ekm_stats.return_period_to_value(fwi_dist, 20.)

print(f"FWI of the 20-year return period in {location}: {fwi_20yr:.1f}")
```

```myst-ansi
FWI of the 20-year return period in ES61: 65.4
```

Note

The 20-year return period corresponds to a 5% probability of exceedance.

Then, count the number of days in each year where the FWI exceeded half the value of the 20-year return period:

```python
def yearly_fire_season_length(fwi_series, threshold):
    return (fwi_series > threshold).groupby(fwi_series.index.year).sum()
```

```python
fire_season_length = yearly_fire_season_length(fwi_series, threshold=(0.5 * fwi_20yr))
```

```python
fig, ax = plt.subplots(1, 1, figsize=(10, 4))
ax.set_title(f"Number of days in fire season in {location}")

ax.bar(fire_season_length.index, fire_season_length)

ax.grid(axis="y", color="k", alpha=0.2)
```

![../../../../\_images/011ac1007be8b9b9a294b1cd76078e21052af9d751f4c147f5529331b158de55.png](https://handbook.climaax.eu/_images/011ac1007be8b9b9a294b1cd76078e21052af9d751f4c147f5529331b158de55.png)

The average over all years yields the average fire season length for the selected location:

```python
print(f"{data_year_start}-{data_year_end} average fire season length in {location}: {fire_season_length.mean():.1f} days")
```

```myst-ansi
1981-2010 average fire season length in ES61: 87.1 days
```

Note

This definition of the average fire season length is _relative_, as it depends on the value of the FWI for the location-specific 20-year return period.

## Step 5: Export data

Create an output folder for the selected region:

```python
out_dir = data_dir / location
out_dir.mkdir(parents=True, exist_ok=True)
```

Export the extracted FWI timeseries for all scenarios:

```python
out = location_fwi.to_dataset()
out.attrs["location"] = location
out.to_netcdf(out_dir / "fwi_timeseries.nc")

print(f"Data written to '{out_dir}'")
```

```myst-ansi
Data written to 'data/ES61'
```

Save the region geometry for use in next steps of the workflow:

```python
region.to_file(out_dir / "region")
```

## Summary

In this first part of the hazard assessment of the workflow, a regional dataset of Fire Weather Index was extracted from the simulations of [El Garroussi et al. (2024)](https://doi.org/10.1038/s41612-024-00575-8). Important statistical concepts for the following analysis were introduced with an initial look at the historical timeseries of FWI from the unperturbed simulation.

In the next part of the hazard assessment ([response surface methodology](https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/hazard_assessment_response.html)), the regional dataset saved here is picked up and processed to yield a response surface model of FWI in dependence of temperature and precipitation.
