---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "MULTI"
workflow: "Heatwave and precipitation risk assessment for infrastructure (airports)"
hierarchy: ["MULTI","Heatwave and precipitation risk assessment for infrastructure (airports)","Hazard assessment: Prepare climate datasets (EURO-CORDEX)"]
level: 3
title: "Hazard assessment: Prepare climate datasets (EURO-CORDEX)"
url: "https://handbook.climaax.eu/notebooks/workflows/MULTI/01_Infrastructure_heat_precipitation/Hazard_prepare_climate_data_CORDEX.html"
scraped_at: "2026-11-18T12:08:48.935Z"
code_included: true
---

# Hazard assessment: Prepare climate datasets (EURO-CORDEX)

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [MULTI\_HAZARD](https://github.com/CLIMAAX/MULTI_HAZARD) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

## Preparation Work

### Load libraries

```python
import os
import zipfile

import cdsapi
import dask.diagnostics
import gisco_geodata
import numpy as np
import regionmask
import xarray as xr
```

### Define the area of interest

Specify a name for your area of interest (`region_name`) and load a corresponding shape with geopandas (`region_gdf`).

For example, access NUTS regions from [GISCO](https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics):

```python
# Specify a name for labelling outputs
region_name = 'IT'

nuts = gisco_geodata.NUTS()
# Geopandas dataframe with the shape of the region
region_gdf = nuts.get(
    countries=region_name,  # put a NUTS ID here
    nuts_level='LEVL_0',  # adjust the NUTS level to match your ID
    scale='20M',  # select data resolution (1M, 3M, 10M, 20M or 60M)
    spatial_type='RG',
    projection='4326'
)
region_gdf.plot()
```

### Path configuration

```python
# Download folder for CORDEX datasets (inputs for preprocessing)
input_folder = 'data'
os.makedirs(input_folder, exist_ok=True)

# Local data after preprocessing
output_folder = f'data_{region_name}'
os.makedirs(output_folder, exist_ok=True)
```

### CDS client setup

To access the data on CDS, you need an ECMWF account. See the [guide on how to set up the API](https://cds.climate.copernicus.eu/how-to-api) for more information.

```python
URL = 'https://cds.climate.copernicus.eu/api'
KEY = None  # add your key or provide via ~/.cdsapirc

cds_client = cdsapi.Client(url=URL, key=KEY)
```

## EURO-CORDEX projections

The EURO-CORDEX (Coordinated Regional Climate Downscaling Experiment for Europe) project is a set of high-resolution regional climate projections for Europe, designed to support impact, adaptation, and vulnerability assessments under various climate change scenarios. The EURO-CORDEX integrate global climate model (GCM) outputs with regional climate models (RCMs), enabling the simulation of climatic patterns and extremes. The models explore different Representative Concentration Pathways (RCPs) from CMIP5 (RCP2.6, RCP4.5, RCP8.5) and Shared Socioeconomic Pathways (SSPs) from CMIP6 (SSP1-2.6, SSP5-8.5). The simulations cover historical periods (1950–2005) and future projections (2006–2100).

### Limitations

-   EURO-CORDEX offers high-resolution data (typically 0.11° ~ 12.5 km and 0.44° ~ 50 km), but it may still not fully capture localized phenomena such as urban heat islands, small-scale topographic effects, and small meteorological events.
    
-   Like all climate models, EURO-CORDEX RCMs and their driving GCMs exhibit biases compared to observed data. These biases can vary regionally and seasonally.
    
-   Climate models may struggle to accurately simulate extreme weather events such as heatwaves, heavy precipitation, or storms.
    
-   While the dataset captures trends in extremes, very high thresholds (>45°C or >100 mm/day rainfall) may have higher uncertainty due to limited observational data.
    

### Model, scenario and period

Data from the CDS: [CORDEX regional climate model data on single levels](https://cds.climate.copernicus.eu/datasets/projections-cordex-domains-single-levels?tab=download).

```python
# Global (GCM) and regional (RCM) climate model combination and the ensemble member
gcm = 'mpi_m_mpi_esm_lr'
rcm = 'clmcom_clm_cclm4_8_17'
ens = 'r1i1p1'

# Optional: define a custom shorthand for this model configuration
cordex_id = f'{gcm}-{rcm}-{ens}'

# Representative concentration pathway
scenario = 'rcp_4_5'

# Historical period start and end years (both inclusive; 1950-2005 typically available)
hist_start = 1976
hist_end = 2005

# Future period start and end years (both inclusive; 2006-2000 typically available)
future_start = 2041
future_end = 2070

# Optional: define a custom shorthand for this scenario and period configuration
scenario_id = f'{scenario}-{future_start}-{future_end}'

# Optional: select which months of the year to download data for (default: all)
months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12']

# Optional: set a custom bounding box for the data download. The preconfigured default
# automatically adapts to the area of interest defined above
bbox_w, bbox_s, bbox_e, bbox_n = region_gdf.total_bounds
area_bbox = [np.ceil(bbox_n), np.floor(bbox_w), np.floor(bbox_s), np.ceil(bbox_e)]
```

For the historical period, we retrieve data between 1976 and 2005 by default.

Tip

Use the CDS download form to see which combinations of GCM, RCM, ensemble member, and scenario are valid. The API request code at the bottom contains the values that need to be inserted here.

Approx 4 GB per 30 year time period of daily values.

### Helper functions

Show code cell source

Hide code cell source

```python
cordex_dataset_name = 'projections-cordex-domains-single-levels'

cordex_default_request_parameters = {
    'format': 'zip',
    'domain': 'europe',
    'gcm_model': gcm,
    'rcm_model': rcm,
    'ensemble_member': ens,
    'horizontal_resolution': '0_11_degree_x_0_11_degree',
    'temporal_resolution': 'daily_mean',
    'month': months,
    'area': area_bbox,
}

def cordex_request_hist(variable, abbrev):
    request = {
        **cordex_default_request_parameters,
        'experiment': 'historical',
        'year': [str(y) for y in range(hist_start, hist_end+1, 1)],
        'variable': variable,
    }
    filename = os.path.join(input_folder, f'CORDEX-historical-{cordex_id}-{abbrev}.zip')
    return cds_client.retrieve(cordex_dataset_name, request).download(filename)


def cordex_request_future(variable, abbrev):
    request = {
        **cordex_default_request_parameters,
        'experiment': scenario,
        'year': [str(y) for y in range(future_start, future_end+1, 1)],
        'variable': variable,
    }
    filename = os.path.join(input_folder, f'CORDEX-{cordex_id}-{scenario_id}-{abbrev}.zip')
    return cds_client.retrieve(cordex_dataset_name, request).download(filename)
```

Show code cell source

Hide code cell source

```python
def extract(path, delete_archive=False):
    '''Extract all files into a folder with the archive's name'''
    out_folder, _ = os.path.splitext(path)
    os.makedirs(out_folder, exist_ok=True)
    with zipfile.ZipFile(path) as archive:
        archive.extractall(out_folder)
    if delete_archive:
        os.remove(path)
    return out_folder
```

Show code cell source

Hide code cell source

```python
def bbox_islice(mask):
    '''Slices for bounding box of a masked area'''
    idxs = np.where(mask.notnull())
    slc = {
        'y': slice(np.min(idxs[0]), np.max(idxs[0])+1),
        'x': slice(np.min(idxs[1]), np.max(idxs[1])+1),
    }
    return mask.isel(slc), slc


def clip_and_mask(ds, gdf):
    '''Mask the data with the given shape and crop to bbox'''
    mask = regionmask.mask_geopandas(gdf, ds)
    mask, slc = bbox_islice(mask)
    return ds.isel(slc).where(mask.notnull())
```

### Maximum Temperature

```python
def load_and_preprocess_temperature(path):
    ds = xr.open_mfdataset(os.path.join(path, '*.nc'), chunks='auto')
    ds = ds.rename({'rlon': 'x', 'rlat': 'y', 'lat': 'latitude', 'lon': 'longitude', 'tasmax': 'tmax2m'})
    ds = clip_and_mask(ds, region_gdf)
    ds = ds['tmax2m'] - 273.15  # temperature from Kelvin to Celsius
    ds.attrs = {'units': 'C', 'gcm': gcm, 'rcm': rcm, 'ens': ens}
    return ds
```

Data for the historical period:

```python
# Submit a CDS request, download the zip archive with the data and unpack
zip_tasmax_hist = cordex_request_hist('maximum_2m_temperature_in_the_last_24_hours', abbrev='tasmax')
path_tasmax_hist = extract(zip_tasmax_hist, delete_archive=False)

# Load the data, clip to the region of interest, and adapt the structure
# for compatibility with the next steps of the workflow
ds_tmax2m = load_and_preprocess_temperature(path_tasmax_hist)
ds_tmax2m.attrs['scenario'] = 'historical'

# Save the processed and clipped data to a new NetCDF file
with dask.diagnostics.ProgressBar():
    output_file_path = os.path.join(output_folder, f'CORDEX-{cordex_id}-historical-tmax2m.nc')
    ds_tmax2m.to_netcdf(output_file_path, encoding={'tmax2m': {'compression': 'zlib'}})

print(f'Saved processed file to: {output_file_path}')
```

Data for the future period:

```python
# Submit a CDS request, download the zip archive with the data and unpack
zip_tasmax_future = cordex_request_future('maximum_2m_temperature_in_the_last_24_hours', abbrev='tasmax')
path_tasmax_future = extract(zip_tasmax_future, delete_archive=False)

# Load the data, clip to the region of interest, and adapt the structure
# for compatibility with the next steps of the workflow
ds_tmax2m = load_and_preprocess_temperature(path_tasmax_future)
ds_tmax2m.attrs['scenario'] = scenario
ds_tmax2m.attrs['period'] = f"{future_start}-{future_end}"

# Save the processed and clipped data to a new NetCDF file
with dask.diagnostics.ProgressBar():
    output_file_path = os.path.join(output_folder, f'CORDEX-{cordex_id}-{scenario_id}-tmax2m.nc')
    ds_tmax2m.to_netcdf(output_file_path, encoding={'tmax2m': {'compression': 'zlib'}})

print(f'Saved processed file to: {output_file_path}')
```

### Total Precipitation

```python
def load_and_preprocess_precipitation(path):
    ds = xr.open_mfdataset(os.path.join(path, '*.nc'), chunks='auto')
    ds = ds.rename({'rlon': 'x', 'rlat': 'y', 'lat': 'latitude', 'lon': 'longitude', 'pr': 'tp'})
    ds = clip_and_mask(ds, region_gdf)
    ds = ds["tp"] * (60 * 60 * 24)  # precipitation flux from kg/m²/s to mm/day
    ds.attrs= {'units': 'mm/d', 'gcm': gcm, 'rcm': rcm, 'ens': ens}
    return ds
```

Data for the historical period:

```python
# Submit a CDS request, download the zip archive with the data and unpack
zip_pr_hist = cordex_request_hist('mean_precipitation_flux', abbrev='pr')
path_pr_hist = extract(zip_pr_hist, delete_archive=False)

# Load the data, clip to the region of interest, and adapt the structure
# for compatibility with the next steps of the workflow
ds_tp = load_and_preprocess_precipitation(path_pr_hist)
ds_tp.attrs['scenario'] = 'historical'

# Save the processed and clipped data to a new NetCDF file
with dask.diagnostics.ProgressBar():
    output_file_path = os.path.join(output_folder, f'CORDEX-{cordex_id}-historical-tp.nc')
    ds_tp.to_netcdf(output_file_path, encoding={'tp': {'compression': 'zlib'}})

print(f'Saved processed file to: {output_file_path}')
```

Data for the future period:

```python
# Submit a CDS request, download the zip archive with the data and unpack
zip_pr_future = cordex_request_future('mean_precipitation_flux', abbrev='pr')
path_pr_future = extract(zip_pr_future, delete_archive=False)

# Load the data, clip to the region of interest, and adapt the structure
# for compatibility with the next steps of the workflow
ds_tp = load_and_preprocess_precipitation(path_pr_future)
ds_tp.attrs['scenario'] = scenario
ds_tp.attrs['period'] = f"{future_start}-{future_end}"

# Save the processed and clipped data to a new NetCDF file
with dask.diagnostics.ProgressBar():
    output_file_path = os.path.join(output_folder, f'CORDEX-{cordex_id}-{scenario_id}-tp.nc')
    ds_tp.to_netcdf(output_file_path, encoding={'tp': {'compression': 'zlib'}})

print(f'Saved processed file to: {output_file_path}')
```

## Next step

Continue with [computing climate indicators](https://handbook.climaax.eu/notebooks/workflows/MULTI/01_Infrastructure_heat_precipitation/Hazard_indicators_compute.html) from the data prepared here.
