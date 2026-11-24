---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "FIRE"
workflow: "FWI response model"
hierarchy: ["FIRE","FWI response model","Risk assessment: affected population"]
level: 3
title: "Risk assessment: affected population"
url: "https://handbook.climaax.eu/notebooks/workflows/FIRE/03_response_model_FWI/risk_assessment_population.html"
scraped_at: "2026-11-18T12:08:23.260Z"
code_included: true
---

# Risk assessment: affected population

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FIRE](https://github.com/CLIMAAX/FIRE) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

Combine projections of wildfire hazard with projections of population and count the population affected by a specific level of hazard in the future.

## Preparation work

### Load libraries

Information about the libraries used in this workflow

-   [os](https://docs.python.org/3/library/os.html) - Operating system interaction and file path manipulation.
    
-   [pathlib](https://docs.python.org/3/library/pathlib.html) - Convenient file path manipulation.
    
-   [zipfile](https://docs.python.org/3/library/zipfile.html) - Zip archive handling.
    
-   [cartopy](https://scitools.org.uk/cartopy/docs/latest/) - Geospatial data visualization with map projections.
    
-   [matplotlib](https://matplotlib.org/) - Comprehensive plotting library for Python.
    
-   [numpy](https://numpy.org/) - A powerful library for numerical computations, widely used for array operations and mathematical functions.
    
-   [geopandas](https://geopandas.org/en/stable/index.html) - Geometric operations for geospatial data in [pandas](https://pandas.pydata.org/).
    
-   [xarray](https://docs.xarray.dev/en/stable/) - Library for working with labelled multi-dimensional arrays.
    
-   [rioxarray](https://corteva.github.io/rioxarray/html/index.html) - Geospatial operations for xarray based on GDAL/rasterio.
    
-   [pooch](https://www.fatiando.org/pooch/latest/index.html) - Data download utility with DOI support.
    

```python
import os
import pathlib
import zipfile

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pooch
import xarray as xr
```

### Set location

Used for labelling and to locate data from previous steps of the workflow.

```python
location = "ES61"
```

### Path configuration

```python
data_dir = pathlib.Path("./data")

# Shapefile of region that is analysed
region_path = data_dir / location / "region"

# Folder for population data
pop_dir = data_dir / "population"
```

### Load region geometry

```python
region = gpd.read_file(region_path)
```

## Step 1: Import population projections

[Wang et al. (2022)](https://doi.org/10.6084/m9.figshare.19608594.v3) have modelled the global population distribution from 2020 to 2100 in 5-year steps under five shared socioeconomic pathway (SSP) scenarios:

-   `SSP1`: “Taking the Green Road”
    
-   `SSP2`: “Middle of the Road”
    
-   `SSP3`: “A Rocky Road”
    
-   `SSP4`: “A Road Divided”
    
-   `SSP5`: “Taking the Highway”
    

### Select a scenario

```python
ssp = "SSP1"
```

### Download data

Projections are available in GeoTIFF format packaged into a zip archive per SSP.

Tip

You can skip this substep if you already downloaded the data.

```python
population_pooch = pooch.create(
    base_url="doi:10.6084/m9.figshare.19608594.v3",
    path=pop_dir,
    registry={
        "SPP1.zip": "3ec4587810b7ca5201d2a19bf37fc447a88559b3841aadbf675d9c3a738c285e",
        "SSP2.zip": "00d7f9e79504c1936ba86b0857c7e7ac4015f9a05a3e13d328f9487bec6eddd7",
        "SSP3.zip": "f8de3ef275d3fb40b11a0d65259639f40286f95a42d57d60fde5a7967a2d91d1",
        "SSP4.zip": "e307e0eff29c1ae91d99bd9a8ae4498b122b01e59329d75e544d11641db8defb",
        "SSP5.zip": "2af4b5f9886db0153d4dbd0ba229078baeeab3fe355906d40eb034835cad5190",
    }
)
```

```python
# Exception for a typo in the scenario names in the data repository
population_filename = "SPP1.zip" if ssp == "SSP1" else f"{ssp}.zip"

# Download from repository
population_filename = population_pooch.fetch(population_filename, progressbar=True)
```

Unpack all GeoTIFF files from the downloaded archive into the population data folder:

```python
with zipfile.ZipFile(population_filename) as zobj:
    # Extract without keeping structure (https://stackoverflow.com/a/47632134)
    for zinfo in zobj.infolist():
        if not zinfo.filename.endswith(".tif"):
            continue
        zinfo.filename = os.path.basename(zinfo.filename)
        zobj.extract(zinfo, path=pop_dir)
```

Remove the archive to reduce disk usage:

```python
os.remove(population_filename)
```

### Import and clip data

Load the population projections for all years:

```python
def assign_year(ds):
    """Assign a year coordinate based on value extracted from the filename"""
    year = int(ds.encoding["source"][-8:-4])
    return ds.squeeze().assign_coords({"year": year})

population = xr.open_mfdataset(
    sorted(pop_dir.glob(f"{ssp}_*.tif")),
    engine="rasterio",
    preprocess=assign_year,
    concat_dim="year",
    combine="nested",
    chunks="auto"
)
```

Preselect and set metadata for convenience:

```python
population = population["band_data"].rename("population").squeeze()
```

Only keep population data for the region of interest:

```python
# Data is on a lat-lon grid. Preselect with the bounding box of
# the region shapefile to speed up clipping with rasterio 
bbox = region.total_bounds
population = population.sel({
    "x": slice(bbox[0], bbox[2]),
    "y": slice(bbox[3], bbox[1])
}).compute()

# Now clip to the actual region boundaries
population = population.rio.clip(region.geometry, all_touched=True)
```

### Evolution of the total population

Sum across the region to get the total population:

```python
total_population = population.sum(dim=["x", "y"])
```

For a first look at the population data, visualize the projected evolution of the total population and a population map for one year as an example:

```python
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 3.5))
fig.suptitle(f"{location} | {ssp}")

# Determine the year at which the population is largest (or choose a year of interest)
year = int(total_population.idxmax().item())

# Temporal evolution of the total population
ax1.set_title("Total population")
ax1.plot(population["year"].values, total_population.values)
ax1.axvline(year, color="black", alpha=0.33, linestyle="dashed")
ax1.grid(axis="y", color="k", alpha=0.2)

# Population map for the year of interest
ax2.set_title(f"Population {year}")
pc = ax2.pcolormesh(population["x"], population["y"], population.sel({"year": year}), cmap="plasma")
region.plot(ax=ax2, edgecolor="black", facecolor="none")
ax2.xaxis.set_major_formatter('{x}°E')
ax2.yaxis.set_major_formatter('{x}°N')
fig.colorbar(pc, ax=ax2, shrink=0.8)

fig.tight_layout()
```

![../../../../\_images/33d41e75984753a91862b01061f1893aae2ba11dd0051f8da222af6ff035e1a9.png](https://handbook.climaax.eu/_images/33d41e75984753a91862b01061f1893aae2ba11dd0051f8da222af6ff035e1a9.png)

Note

The values in the population map indicate the number of inhabitants per grid cell.

## Step 2: Import hazard projections

Import the hazard projections constructed in the final notebook of the hazard assessment. Specify the name of a response model as assigned during its export and the RCP scenario of the climate projections it has been evaluated with:

```python
# Response model
hazard_name = "hazard_pe_60.0"

# Climate scenario
rcp = "RCP4.5"

hazard_dir = data_dir / location / hazard_name
```

Load the corresponding hazard indicator data:

```python
hazard = xr.open_dataarray(hazard_dir / f"response_{rcp}.nc", decode_coords="all")
hazard
```

```
<xarray.DataArray 'response' (decade: 10, run: 9, y: 12, x: 24)> Size: 207kB
[25920 values with dtype=float64]
Coordinates:
  * y            (y) float64 96B 36.0 36.25 36.5 36.75 ... 38.0 38.25 38.5 38.75
  * x            (x) float64 192B -7.5 -7.25 -7.0 -6.75 ... -2.25 -2.0 -1.75
  * run          (run) <U28 1kB 'ec_earth-hirham5-r3i1p1' ... 'noresm1_m-hirh...
  * decade       (decade) int64 80B 2000 2010 2020 2030 ... 2060 2070 2080 2090
    spatial_ref  int64 8B ...
Attributes:
    location:   ES61
    threshold:  60.0
    variable:   pe
    label:      probability of exceeding FWI 60.0 in a year
    units:      %
    rcp:        RCP4.5
```

xarray.DataArray

'response'

-   decade: 10
-   run: 9
-   y: 12
-   x: 24

-   ...
    
    ```
    [25920 values with dtype=float64]
    ```
    
-   [x] Coordinates: (5)
    
    -   y
        
        (y)
        
        float64
        
        36.0 36.25 36.5 ... 38.5 38.75
        
        [ ] [ ] 
        
        ```
        array([36.  , 36.25, 36.5 , 36.75, 37.  , 37.25, 37.5 , 37.75, 38.  , 38.25,
               38.5 , 38.75])
        ```
        
    -   x
        
        (x)
        
        float64
        
        \-7.5 -7.25 -7.0 ... -2.0 -1.75
        
        [ ] [ ] 
        
        ```
        array([-7.5 , -7.25, -7.  , -6.75, -6.5 , -6.25, -6.  , -5.75, -5.5 , -5.25,
               -5.  , -4.75, -4.5 , -4.25, -4.  , -3.75, -3.5 , -3.25, -3.  , -2.75,
               -2.5 , -2.25, -2.  , -1.75])
        ```
        
    -   run
        
        (run)
        
        <U28
        
        'ec\_earth-hirham5-r3i1p1' ... 'n...
        
        [ ] [ ] 
        
        ```
        array(['ec_earth-hirham5-r3i1p1', 'ec_earth-racmo22e-r1i1p1',
               'ec_earth-rca4-r12i1p1', 'hadgem2_es-racmo22e-r1i1p1',
               'hadgem2_es-rca4-r1i1p1', 'ipsl_cm5a_mr-wrf381p-r1i1p1',
               'mpi_esm_lr-cclm4_8_17-r1i1p1', 'mpi_esm_lr-rca4-r1i1p1',
               'noresm1_m-hirham5-r1i1p1'], dtype='<U28')
        ```
        
    -   decade
        
        (decade)
        
        int64
        
        2000 2010 2020 ... 2070 2080 2090
        
        [ ] [ ] 
        
        ```
        array([2000, 2010, 2020, 2030, 2040, 2050, 2060, 2070, 2080, 2090])
        ```
        
    -   spatial\_ref
        
        ()
        
        int64
        
        ...
        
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
        
        ```
        [1 values with dtype=int64]
        ```
        
    
-   [ ] Indexes: (4)
    
    -   y
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([36.0, 36.25, 36.5, 36.75, 37.0, 37.25, 37.5, 37.75, 38.0, 38.25, 38.5,
               38.75],
              dtype='float64', name='y'))
        ```
        
    -   x
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([ -7.5, -7.25,  -7.0, -6.75,  -6.5, -6.25,  -6.0, -5.75,  -5.5, -5.25,
                -5.0, -4.75,  -4.5, -4.25,  -4.0, -3.75,  -3.5, -3.25,  -3.0, -2.75,
                -2.5, -2.25,  -2.0, -1.75],
              dtype='float64', name='x'))
        ```
        
    -   run
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index(['ec_earth-hirham5-r3i1p1', 'ec_earth-racmo22e-r1i1p1',
               'ec_earth-rca4-r12i1p1', 'hadgem2_es-racmo22e-r1i1p1',
               'hadgem2_es-rca4-r1i1p1', 'ipsl_cm5a_mr-wrf381p-r1i1p1',
               'mpi_esm_lr-cclm4_8_17-r1i1p1', 'mpi_esm_lr-rca4-r1i1p1',
               'noresm1_m-hirham5-r1i1p1'],
              dtype='object', name='run'))
        ```
        
    -   decade
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([2000, 2010, 2020, 2030, 2040, 2050, 2060, 2070, 2080, 2090], dtype='int64', name='decade'))
        ```
        
    
-   [x] Attributes: (6)
    
    location :
    
    ES61
    
    threshold :
    
    60.0
    
    variable :
    
    pe
    
    label :
    
    probability of exceeding FWI 60.0 in a year
    
    units :
    
    %
    
    rcp :
    
    RCP4.5
    

Tip

While this population-based risk assessment is preconfigured for a wildfire hazard indicator, it can easily be adapted for indicators of other hazards.

## Step 3: Count the affected population

Combine the projections of wildfire hazard and population to determine the future risk of wildfire conditions for the inhabitants of the region of interest.

```python
def sum_where_level_exceeded(data, data_where, level):
    counts = data.where(data_where >= level).sum(dim=["y", "x"])
    return counts.assign_coords({"level": level})


def affected_population(hazard, population, levels, decade):
    # Hazard data is given in 10 year steps with each data point representative of a decade,
    # e.g., decade 2030 represents years 2030-2039 (inclusive). The population data is given
    # in 5 year steps with each value representing the year for which it is valid. To align,
    # select the middle year of each decade to represent the population of that decade. E.g.,
    # for decade 2030-2039, take the population projection for 2035.
    population = population.sel({"year": decade + 5})
    
    # Resample to the grid of the highest-resolution dataset. This usually means resampling
    # the hazard data to match the population data.
    hazard = hazard.sel({"decade": decade}).rio.reproject_match(population)
    
    # Sum the population for each level (could also be implemented with numpy's digitize,
    # bincount and cumsum, but not all have xarray equivalents)
    counts = xr.concat(
        [sum_where_level_exceeded(population, hazard, level) for level in levels],
        dim="level"
    )
    return counts.assign_coords({"decade": decade}).rename("affected_population")
```

Split the value range of the hazard indicator into a set of thresholds and count the population where the the hazard indicator exceeds each threshold.

```python
# Decades to evaluate
decades = [2020, 2030, 2040, 2050, 2060, 2070, 2080, 2090]

# Levels for the hazard exceedance (adapt to the selected hazard indicator)
# Default: probability of exceedance from 0% to 100% in steps of 1%
hazard_levels = np.linspace(0, 100, 101)

# Count for all decades and model runs
counts = xr.concat(
    [affected_population(hazard, population, hazard_levels, decade) for decade in decades],
    dim="decade"
)
```

Tip

Adapt the hazard levels to the imported hazard indicator.

## Step 4: Risk analysis

### Affected population for all hazard levels

For a specific decade, show the number of inhabitants in areas where a hazard level is exceeded plotted against all sampled hazard levels. An uncertainty estimate based on the ensemble of hazard projections can be made.

Show code cell source

Hide code cell source

```python
def plot_quantile_bands(ax, da, xdim, qdim, cmap="Greys", alpha=1):
    cmap = plt.get_cmap(cmap)
    qs = da.quantile([0.0, 0.25, 0.5, 0.75, 1.0], dim=qdim)
    ax.fill_between(qs[xdim], qs.sel(quantile=0.0), qs.sel(quantile=1.0), facecolor=cmap(0.25), alpha=alpha, label="min-max")
    ax.fill_between(qs[xdim], qs.sel(quantile=0.25), qs.sel(quantile=0.75), facecolor=cmap(0.5), alpha=alpha, label="25-75%")
    ax.plot(qs[xdim], qs.sel(quantile=0.5), color=cmap(1.), label="median")
    ax.grid(axis="y", color="k", alpha=0.2)
    ax.set_xlim(qs[xdim].min(), qs[xdim].max())
```

```python
# Choose two decades to compare
decade_1 = 2030
decade_2 = 2090

fig, ax = plt.subplots(figsize=(8, 4))
ax.set_title(
    f"{location} | {rcp} | {ssp}\n"
    f"Hazard affected population {decade_1}s (black) and {decade_2}s (red)"
)

plot_quantile_bands(ax, counts.sel({"decade": decade_1}), xdim="level", qdim="run", cmap="Greys", alpha=0.5)
plot_quantile_bands(ax, counts.sel({"decade": decade_2}), xdim="level", qdim="run", cmap="Reds", alpha=0.5)

ax.legend()
ax.set_xticks(np.linspace(0, 100, 11))
ax.set_xlabel("{label} ({units})".format(**hazard.attrs))
ax.set_ylabel("affected population (#)")
fig.tight_layout()
```

![../../../../\_images/596f8c62a3772662c25eb5337635d3b53479e4352dfb088c338cce57edd06d36.png](https://handbook.climaax.eu/_images/596f8c62a3772662c25eb5337635d3b53479e4352dfb088c338cce57edd06d36.png)

Each point along the graph indicates how many people (read from y-axis) inhabit the areas where a hazard level (read from x-axis) is exceeded. The line shows the median projection, while the shaded regions indicate the 25-75 percentile (dark) and total (light) range of all projections.

-   As the affected area generally becomes smaller with increasing threshold (going left to right in the plot), the affected population also decreases.
    
-   The affected population decreases sharply when a densely populated area drops out of the affected area as the hazard level decreases.
    
-   If there is a **minimum threshold** that the entire population is affected by, the line will start at the total population count on the left and stay there until this threshold value is reached, after which the affected population count decreases.
    
-   If there is a **maximum threshold** that no part of the population is affected by, the line will go to 0 and stay there after this threshold value has been reached.
    

### Evolution of the affected population for a specific hazard level

For a specific hazard level, determine the affected population over time.

```python
# Choose a hazard level to evaluate. Has units of the hazard indicator,
# e.g., % for a probability of exceedance.
level = 30

fig, ax = plt.subplots(figsize=(8, 4))
ax.set_title(
    f"{location} | {rcp} | {ssp}\n"
    f"Population affected by: {hazard.attrs['label']} ≥ {level} {hazard.attrs['units']}"
)

plot_quantile_bands(ax, counts.sel({"level": level}), xdim="decade", qdim="run")

ax.legend()
ax.set_xlabel("decade")
ax.set_ylabel("affected population (#)")
fig.tight_layout()
```

![../../../../\_images/e2c7a38966405944bdca74678b0d1e0ab35bfb0c7c31cc98e7699444c46dfe1f.png](https://handbook.climaax.eu/_images/e2c7a38966405944bdca74678b0d1e0ab35bfb0c7c31cc98e7699444c46dfe1f.png)

The plot shows the median count of the affected population (line) and the uncertainty in form of the 25-75 percentile (dark shading) and total (light shading) range of all projections.

Note

The uncertainty range only considers the uncertainty associated with the hazard indicator. Information on the uncertainty of the population projections is not available for the preconfigured dataset.

## Step 5: Export data

Write the affected population counts for all sampled hazard levels:

```python
counts.attrs = {
    "location": location,
    "RCP": rcp,
    "SSP": ssp,
    "hazard": hazard.attrs["label"]
}
counts.to_netcdf(hazard_dir / f"affected_population_{ssp}_{rcp}.nc")
```

## Summary

By combining projections of wildfire hazard and population, we have estimated the population-at-risk for wildfire hazard until the end of the century for a region of interest. An uncertainty range for the population counts was determined from the ensemble of hazard projections.
