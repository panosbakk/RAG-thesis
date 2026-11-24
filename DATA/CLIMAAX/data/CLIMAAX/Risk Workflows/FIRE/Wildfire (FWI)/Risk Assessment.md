---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "FIRE"
workflow: "Wildfire (FWI)"
hierarchy: ["FIRE","Wildfire (FWI)","Risk Assessment"]
level: 3
title: "Risk Assessment"
url: "https://handbook.climaax.eu/notebooks/workflows/FIRE/02_wildfire_FWI/FWI_Risk_Assessment.html"
scraped_at: "2026-11-18T12:08:13.457Z"
code_included: true
---

# FWI Wildfire Workflow - Risk

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [FIRE](https://github.com/CLIMAAX/FIRE) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this workflow we will produce an assessment of wildfire development risk based on the seasonal Fire Weather Index (FWI) and a range of parameters linked to wildfire vulnerability. On one hand, this workflow provides a simple tool to assess which areas of a region have the most suitable setting for wildfire development based on climatic conditions and fuel availability. On the other, it informs the users on which areas are the most vulnerable to wildfire from a human, economic and environmental point of view. Synthetizing information about wildfire danger and vulnerability, the workflow finally produces an assessment of wildfire risk, pointing out which areas should be prioritised by adaptation measures.

[YouTube video player](https://www.youtube-nocookie.com/embed/0rVRCiFv4hM?si=DqGNCCBhEfBLTqRt)

## Risk Assessment Methodology

Wildfire risk is defined following the approach of the European Forest Fire Information System (EFFIS), characterizing it as the combination of wildfire danger and vulnerability (Jacome Felix Oom, 2022). A full explanation of the risk index calculation methodology can be found in the [description](https://handbook.climaax.eu/notebooks/workflows/FIRE/02_wildfire_FWI/FWI_Risk_Description.html) document.

In summary, wildfire danger is first calculated as the combination of climatic danger, here represented by the seasonal FWI, and fuel availability given by the abundance of burnable vegetation. The two danger indicators are normalised and averaged to produce a spatialised fire danger index. This composite danger indicator will be combined with a range of wildfire vulnerability indicators to produce a risk index. The vulnerability indicators used here are representative of the human, economic and ecological dimensions that could be directly impacted by wildfires. To produce the risk index from the danger index and the vulnerability indicators, a Pareto analysis is performed to find which areas across the region have the highest overall risk given the selected indicators.

As an important element of novelty, this workflow makes the selection of the vulnerability indicators fully customisable, allowing the users to focus their wildfire risk assessment on the most relevant dimension (human, economic, ecological) for their region.

## Limitations

By definition, this risk assessment only provides information on wildfire development risk related to weather conditions. It cannot be used to predict fire spread or intensity as it does not consider any parameter related to fire evolution after ignition. In this sense, this work is aligned with other wildfire risk assessments, like the one produced by EFFIS, analysing the factors contributing to the regional sensitivity to wildfire occurrence.

Differently from the EFFIS methodology, this workflow does not consider the past occurrence of wildfires as an additional indicator of fire danger. In EFFIS and other wildfire risk assessments, the burnt area extent is used as a proxy of the historical frequency and magnitude of wildfires, showing a good correlation with the probability of new wildfire development. In this assessment, the burnt area indicator is left out of the fire danger definition since this would produce a strong gradient between northern and southern european regions, with the former having experienced very little or no wildfires in the historical period. Since this assessment is aimed at informing regions about the possible future evolution of wildfire risk, including the burnt area as a component of fire danger was considered a possible source of bias, making risk predictions in historically fire-free regions too optimistic despite the rapid spatial changes in the wildfire regimes brought by climate change ([Jones et al., 2022](https://doi.org/10.1002/fee.2359) ; [Lund et al., 2023](https://iopscience.iop.org/article/10.1088/2515-7620/acdfad/meta)).

## Load libraries

In this notebook we will use the following Python libraries:

```python
import json
import os
import re
import urllib
import zipfile

import shapefile
import cdsapi
import numpy as np
import geopandas as gpd
import pooch
import xarray as xr
import pyproj
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from rasterio.enums import Resampling
from paretoset import paretoset
```

Find more info about the libraries used in this workflow here

-   [numpy](https://numpy.org/doc/stable/index.html) - To make calculations and handle data in the form of arrays.
    
-   [geopandas](https://geopandas.org/en/stable/index.html) - To read georeferenced files as DataFrames.
    
-   [os](https://docs.python.org/3/library/os.html) - To create directories and work with files
    
-   [urllib](https://docs.python.org/3/library/urllib.html) and [pooch](https://pypi.org/project/pooch/)\- To download data from various repositories.
    
-   [json](https://docs.python.org/3/library/json.html) - To read GeoJson files.
    
-   [xarray](https://docs.xarray.dev/en/stable/) - To access data in netCDF4 format.
    
-   [cartopy](https://scitools.org.uk/cartopy/docs/latest/) and [pyproj](https://pyproj4.github.io/pyproj/stable/) - To reproject data between different coordinate systems.
    
-   [matplotlib](https://matplotlib.org/) - For plotting.
    
-   [rasterio](https://rasterio.readthedocs.io/en/stable/index.html) - To handle data in raster (.tiff) format.
    
-   [paretoset](https://pypi.org/project/paretoset/) - To calculate the risk index
    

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

The cells below allow to download the boundaries of any NUTS2 or NUTS3 region in the EU as a GeoJson file given the region code (in this case ES51 for Catalunya). You can look up the NUTS code for all EU regions [here](https://ec.europa.eu/eurostat/documents/3859598/15193590/KS-GQ-22-010-EN-N.pdf) by simply searching the document for the region name.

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
# set the scale parameter
scale=0.5

#defining region bounding box
bbox=[np.min(coords_user[:,0])-scale,np.min(coords_user[:,1])-scale,np.max(coords_user[:,0])+scale,np.max(coords_user[:,1])+scale]

#setting up the projection transformation tool
crs = ccrs.RotatedPole(pole_latitude=39.25, pole_longitude=-162)
transformer = pyproj.Transformer.from_crs('epsg:4326',crs)

# New bbox coordinates matching EURO-CORDEX projection.
RLON_MIN, RLAT_MIN = transformer.transform(bbox[1], bbox[0])
RLON_MAX, RLAT_MAX = transformer.transform(bbox[3], bbox[2])
```

## Defining Fire Danger

In line with EFFIS methodology, fire danger is expressed as the combination of fuel availability and climatic conditions: the former is essential for wildfire development and determines the resulting fire regime, the latter regulates the rate of fire spread by controlling the fuel moisture.

### 1\. Fire Weather Index

The climatic suitability for the development of wildfire is represented here by the seasonal Fire Weather Index, combining information on weather and fuel moisture conditions. The first step in the Risk Assessment entails defining a FWI threshold for fire danger that is relevant for the region. The threshold is user-defined and should be based on local expert and stakeholder knowledge.

The user can consult the table below for guidance on selecting the most appropriate FWI threshold. **N.B.** The categorization applied to the FWI values in the table is representative of [pan-European](https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/fire-danger-forecast#:~:text=The%20Fire%20Weather%20Index%20is,Middle%20East%20and%20North%20Africa) conditions and should only be interpreted as a general guideline. High latitude regions are unlikely to experience FWI values above 30, but this does not mean that they are not at risk of wildfire.

<table class="table"><thead><tr class="row-odd"><th class="head"><p>FWI value</p></th><th class="head"><p>Fire Danger Class</p></th></tr></thead><tbody><tr class="row-even"><td><p>&lt; 11.2</p></td><td><p>Low</p></td></tr><tr class="row-odd"><td><p>11.2 - 21.3</p></td><td><p>Moderate</p></td></tr><tr class="row-even"><td><p>21.3 - 38.0</p></td><td><p>High</p></td></tr><tr class="row-odd"><td><p>38.0 - 50.0</p></td><td><p>Very High</p></td></tr><tr class="row-even"><td><p>50.0 - 70.0</p></td><td><p>Extreme</p></td></tr><tr class="row-odd"><td><p>&gt; 70</p></td><td><p>Very Extreme</p></td></tr></tbody></table>

#### Import the FWI datasets

The seasonal FWI data is sourced from the [Copenicus Climate Data Store](https://cds.climate.copernicus.eu/cdsapp#!/dataset/sis-tourism-fire-danger-indicators?tab=form). The projections are readily accessible to the public through the Climate Data Store (CDS) portal. The EURO-CORDEX data can be downloaded through the CDS API as shown in the [Hazard Workflow](https://handbook.climaax.eu/notebooks/workflows/FIRE/02_wildfire_FWI/FWI_Hazard_Assessment.html).

In the cell below, specify the RCP scenario you are interested in.

```python
rcp='rcp26'
```

In the cell below the FWI datasets are concatenated (if more than one), then cut for the studied region.

```python
# Auxiliary function to slice each dataset to a particular region with rotated coordinates.
def cut_to_region(ds):
    ds = ds.sel(rlat = slice(RLAT_MIN, RLAT_MAX), rlon = slice(RLON_MIN, RLON_MAX))
    return ds
```

```python
# Import the FWI file, concatenate years and cut for the chosen region
ds_FWI=xr.open_mfdataset(f'{data_dir}/mean-model_{rcp}_fwi-mean-jjas*.nc', combine='nested',
                         concat_dim='time',
                         decode_coords='all',
                         preprocess=cut_to_region)

# Extract the FWI variable from the imported dataset
FWI=ds_FWI['fwi-mean-jjas']
```

In the cell below, specify the FWI value you want to use as threshold to define a fire weather day as done in the [Hazard](https://handbook.climaax.eu/notebooks/workflows/FIRE/02_wildfire_FWI/FWI_Hazard_Assessment.html) workflow.

```python
#Define the FWI threshold
user_thresh=20

#Filter the FWI data using the threshold
mask=FWI > user_thresh
clim_danger=FWI.where(mask.compute(),drop=True)
```

#### Filtering bare areas

Since FWI is a climatic index, it does not take into account the fact that not all land covers have burnable material (i.e., lakes, bare areas etc.). Filter the FWI data removing non-flammable areas (as defined by EFFIS) extracted from the [ESA-CCI Land Cover](https://cds.climate.copernicus.eu/datasets/satellite-land-cover?tab=overview) dataset. The dataset is retrieved from the Climate Data Store:

```python
land_cover_nc = os.path.join(data_dir, f'{nuts_name}_C3S-LC-L4-LCCS-Map-300m-P1Y-2022-v2.1.1.nc')
land_cover_zip = os.path.join(data_dir, f'C3S-LC-L4-LCCS-Map-300m-P1Y-2022-v2.1.1.zip')
```

```python
CDS_URL = 'https://cds.climate.copernicus.eu/api'
CDS_KEY = None  # insert your key or leave None to load from ~/.cdsapirc

cds_client = cdsapi.Client(url=CDS_URL, key=CDS_KEY)
```

```python
cds_client.retrieve(
    "satellite-land-cover",
    {
        "variable": "all",
        "year": ["2022"],
        "version": ["v2_1_1"],
        # Download data for the area of interest only
        "area": [bbox[3], bbox[0], bbox[1], bbox[2]],
    }
).download(land_cover_zip)

with zipfile.ZipFile(land_cover_zip, 'r') as zObject:
    # The downloaded archive contains one file with the data in NetCDF format
    extract_filename = zObject.namelist()[0]
    # Rename the file and extract to the data directory
    zObject.getinfo(extract_filename).filename = land_cover_nc
    zObject.extract(extract_filename)

# Remove the downloaded zip file (only keep the nc file)
os.remove(land_cover_zip)
```

```python
#create a mask for the non-flammable land covers
esa=xr.open_dataset(land_cover_nc, chunks="auto")
esa_class=esa['lccs_class']
coordinates_dict = {
    'lon': clim_danger['lon'],
    'lat': clim_danger['lat']}
esa_int=esa_class.interp(coords=coordinates_dict) #interpolate ESA dataset to FWI resolution
esa_bare=esa_int < 199 #create mask

#Apply the mask to the raw FWI data
clim_esa=clim_danger.mean(dim='time')*esa_bare.squeeze() 
clim_esa=clim_esa.where(clim_esa>0) #filter out invalid data
```

Finally, the filtered FWI dataset is stored in a common risk dataset where all the variables making up wildfire risk will be compiled.

```python
# Create dataset where to store all the danger and vulnerability variables
risk=clim_esa.to_dataset(name='clim_danger')
```

### 2\. Burnable Area

Fuel availability is estimated here using the percentage of burnable vegetation as a proxy. The higher the fraction of burnable vegetation, the more fuel will be available for fire development and spreading. The burnable area dataset is produced by [EFFIS](https://forest-fire.emergency.copernicus.eu/apps/fire.risk.viewer/) and covers the whole european domain. The extracted burnable area data will be reprojected and interpolated to match the coordinate system and resolution of the FWI dataset.

```python
# Setting up the projection transformation tool
crs = ccrs.LambertAzimuthalEqualArea(central_longitude=10,central_latitude=52,
                                    false_easting=4321000,false_northing=3210000)
transformer = pyproj.Transformer.from_crs('epsg:4326',crs)

# New bbox coordinates matching EFFIS projection.
XLON_MIN, YLAT_MIN = transformer.transform(bbox[1], bbox[0])
XLON_MAX, YLAT_MAX = transformer.transform(bbox[3], bbox[2])

def cut_to_region_EFFIS(ds):
    ds = ds.sel(y = slice(YLAT_MAX, YLAT_MIN), x = slice(XLON_MIN, XLON_MAX))
    return ds
```

```python
# Create a mask to match the dataset extent with the FWI
mask=clim_esa>0

# Define function to extract data from the EFFIS datasets
def extract_EFFIS(ds_file):
    ds=ds_file['band_data'].mean(dim='band')
    ds_wgs84=ds.rio.reproject("EPSG:4326",resampling=Resampling.average,nodata=np.nan) #reproject to WGS84
    coordinates_dict = {
        'x': clim_esa['lon'],
        'y': clim_esa['lat']}
    ds_int=ds_wgs84.interp(coords=coordinates_dict) #Interpolate to danger data resolution
    ds_final=ds_int*mask #Apply danger mask
    ds_final=xr.where(ds_final>0,ds_final,np.nan) #Remove invalid data
    return ds_final
```

#### Download

All the EFFIS data used in the workflow are downloaded from the CLIMAAX mirror using a pooch registry. The cell below downloads the burnable vegetation data and saves it locally with the same name as the original dataset.

```python
url = 'https://object-store.os-api.cci1.ecmwf.int/climaax/effis_mirror/var-PBAP_unit-dimensionless.tiff'
filename = 'var-PBAP_unit-dimensionless.tiff'
pooch.retrieve(
    url=url,fname=filename,
    known_hash='e6cc28bd01a65bab3a15ac23fd29994f1c36ef78862a27ef592831587c3d385c',
    path=data_dir)
```

```python
#Import dataset
burn_file=xr.open_mfdataset(f'{data_dir}/var-PBAP_unit-dimensionless.tiff',
                           preprocess=cut_to_region_EFFIS, engine="rasterio")
```

```python
#Apply the extraction function
burn_final=extract_EFFIS(burn_file)
burn_final=burn_final*100 #convert to percentage

#Assign the result to the risk dataset
risk=risk.assign(burn_area=burn_final)
```

### 3\. Combining danger indicators

Once we extracted the climatic and fuel danger components, we can combine them to produce a wildfire danger index. The index is produced normalising the climate and fuel datasets with the min-max method, then taking their average assigning equal weights.

```python
#Normalise the components
clim_norm=(risk['clim_danger']-risk['clim_danger'].min())/(risk['clim_danger'].max()-risk['clim_danger'].min())
burn_norm=(risk['burn_area']-risk['burn_area'].min())/(risk['burn_area'].max()-risk['burn_area'].min())
#Take the average
danger_index=(clim_norm+burn_norm)/2

#Assign the danger index to the risk dataset
risk=risk.assign(dg_index=danger_index)
```

### Plot fire danger

The cells below allow you to plot the fire danger index along with the climatic and fuel components.

Tip

Use the ‘zoom’ paramerter to set how much you would like the final plot to be zoomed-out from the region boundaries (0=no zoom out,1=100 km). Here a zoom of 0.5 degrees (50 km) is used.

```python
# Variables and configurations
variables = [danger_index, clim_esa, burn_final]
labels = ['Fire Danger Index', 'Seasonal FWI', 'Burnable vegetation (%)']
colors = ['YlOrRd', 'Greys', 'YlGn']
name = ['DangerInd', 'FWI', 'BurnVeg']

ystart = ds_FWI['time.year'][0].to_numpy()  # Identify the projection start year
yend = ds_FWI['time.year'][-1].to_numpy()  # Identify the projection end year
# Zoom parameter
zoom = 0.5

# Define the longitude and latitude coordinates
lon_plot = clim_danger['lon'].to_numpy()
lat_plot = clim_danger['lat'].to_numpy()

# Plot
for a, b in zip(variables, np.arange(len(variables))):
    fig, ax = plt.subplots(
        figsize=(10, 8),
        subplot_kw={'projection': ccrs.PlateCarree()}
    )
    
    # Set extent (bounding box with zoom)
    ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())
    
    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=1)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    
    # Plot data
    mesh = ax.pcolormesh(lon_plot, lat_plot, a, cmap=colors[b], transform=ccrs.PlateCarree(), zorder=1)
    cbar = plt.colorbar(mesh, ax=ax, orientation='vertical', pad=0.05)
    cbar.set_label(labels[b], fontsize=13)
    
    # Plot shapefile boundaries
    sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
    for shape in sf.shapes():
        x = [point[0] for point in shape.points]
        y = [point[1] for point in shape.points]
        ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)
    
    # Titles and layout
    plt.suptitle(str(nuts.iloc[0, 4]), fontweight='bold')
    plt.title(rcp + ' ' + str(ystart) + '-' + str(yend) + '  FWI>' + str(user_thresh))
    plt.tight_layout()
    
    # Save the plot
    plt.savefig(f'{results_dir}/' + str(nuts.iloc[0, 4]) + name[b] + '.png')
    plt.show()
```

![../../../../\_images/6934032d1be10de3971fe960f86ef3f698086fa50e6b06b90050fd6f49f62d73.png](https://handbook.climaax.eu/_images/6934032d1be10de3971fe960f86ef3f698086fa50e6b06b90050fd6f49f62d73.png) ![../../../../\_images/21d8724c12b47cb00c47fa541e8662fa9ea0f46659a07864254f6128c69f3739.png](https://handbook.climaax.eu/_images/21d8724c12b47cb00c47fa541e8662fa9ea0f46659a07864254f6128c69f3739.png) ![../../../../\_images/d76e0e1fa9712e962a0fcdc7ace22e8f1143a7afc477d9e19a67de6f78bb85f3.png](https://handbook.climaax.eu/_images/d76e0e1fa9712e962a0fcdc7ace22e8f1143a7afc477d9e19a67de6f78bb85f3.png)

## Vulnerability

The cells below download and extract vulnerability data from a series of datasets produced by the European Forest Fire Information Service [(EFFIS)](https://forest-fire.emergency.copernicus.eu/apps/fire.risk.viewer/). The extraction and reprojection procedure is the same as for the burnable vegetation. The processed vulnerability components will also be compiled to the risk dataset.

The chosen vulnerability indicators are:

-   **Population** living in the **Wildland Urban Interface**, representing the share of total population living in the periurban areas bounding forested or vegetated areas
    
-   **Protected Areas** distribution, representing the share of each pixel of the map covered by a protected natural area
    
-   **Ecosystem Irreplaceability Index**, representing the uniqueness and inherent value of the ecosystems present in each pixel
    
-   **Population Density**
    
-   **Ecosystem Restoration Cost** Index, representing the relative restoration cost of land in case of loss by wildfire
    

The choice of vulnerability indicators follows the methodology of the latest EFFIS [Pan-European Wildfire Risk Assessment](https://publications.jrc.ec.europa.eu/repository/handle/JRC130136) (Jacome Felix Oom et al., 2022).

### 1\. Population at the Wildland Urban Interface (WUI)

```python
url = 'https://object-store.os-api.cci1.ecmwf.int/climaax/effis_mirror/var-WUI-prop_unit-dimensionless.tiff'
filename = 'var-WUI-prop_unit-dimensionless.tiff'
pooch.retrieve(
    url=url,fname=filename,
    known_hash='8c0a8a13151c4b1d812c59d9a450058c2e0c1aefd461648f0a05079c466b6346',
    path=data_dir)
```

```python
#open the dataset and apply the same preprocessing function used for the burnable area
wui_file=xr.open_mfdataset(f'{data_dir}/var-WUI-prop_unit-dimensionless.tiff',
                           preprocess=cut_to_region_EFFIS, engine="rasterio")
```

```python
#Apply the extraction function
wui_final=extract_EFFIS(wui_file)
wui_final=wui_final*100 #convert to percentage

#Assign the result to the risk dataset
risk=risk.assign(wu_interf=wui_final)
```

### 2\. Protected areas fraction

```python
url = 'https://object-store.os-api.cci1.ecmwf.int/climaax/effis_mirror/var-PAF_unit-dimensionless.tiff'
filename = 'var-PAF_unit-dimensionless.tiff'
pooch.retrieve(
    url=url,fname=filename,
    known_hash='b17213da99dcb935c38d3b726a9a562ab1af3be058938b7de07f58bb0b860a36',
    path=data_dir)
```

```python
prot_area_file=xr.open_mfdataset(f'{data_dir}/var-PAF_unit-dimensionless.tiff',
                           preprocess=cut_to_region_EFFIS, engine="rasterio")
```

```python
#Apply the extraction function
prot_area_final=extract_EFFIS(prot_area_file)
prot_area_final=prot_area_final*100  #convert to percentage

#Assign to the risk dataset
risk=risk.assign(prot_area=prot_area_final)
```

### 3\. Ecosystems Irreplaceability

```python
url = 'https://object-store.os-api.cci1.ecmwf.int/climaax/effis_mirror/var-Irr_unit-dimensionless.tiff'
filename = 'var-Irr_unit-dimensionless.tiff'
pooch.retrieve(
    url=url,fname=filename,
    known_hash='99f7a29c8098658f9f7ffb85158b0c96cc9030e842642c2d1e66a84699eeae14',
    path=data_dir)
```

```python
irrep_file=xr.open_mfdataset(f'{data_dir}/var-Irr_unit-dimensionless.tiff',
                           preprocess=cut_to_region_EFFIS, engine="rasterio")
```

```python
#Apply the extraction function
irrep_final=extract_EFFIS(irrep_file)

#Assign to the risk dataset
risk=risk.assign(ecol_irrep=irrep_final)
```

### 4\. Population density

```python
url = 'https://object-store.os-api.cci1.ecmwf.int/climaax/effis_mirror/var-pop_unit-people-per-km2.tiff'
filename = 'var-pop_unit-people-per-km2.tiff'
pooch.retrieve(
    url=url,fname=filename,
    known_hash='069a345182b14e23f2035407b4123828a92c024dd00b5629379ae0d23008e877',
    path=data_dir)
```

```python
pop_file=xr.open_mfdataset(f'{data_dir}/var-pop_unit-people-per-km2.tiff',
                           preprocess=cut_to_region_EFFIS, engine="rasterio")
```

```python
#Apply the extraction function
pop_final=extract_EFFIS(pop_file)

#Assign to the risk dataset
risk=risk.assign(pop_dens=pop_final)
```

### 5\. Restoration cost

```python
url = 'https://object-store.os-api.cci1.ecmwf.int/climaax/effis_mirror/var-vuln-econ_unit-dimensionless.tiff'
filename = 'var-vuln-econ_unit-dimensionless.tiff'
pooch.retrieve(
    url=url,fname=filename,
    known_hash='044c03392da32e690cdfd3bd8d12652f30f4344c81cdc412f235753323cb969d',
    path=data_dir)
```

```python
cost_file=xr.open_mfdataset(f'{data_dir}/var-vuln-econ_unit-dimensionless.tiff',
                           preprocess=cut_to_region_EFFIS, engine="rasterio")
```

```python
#Apply the extraction function
cost_final=extract_EFFIS(cost_file)

#Assign to the risk dataset
risk=risk.assign(restor_cost=cost_final)
```

### Plot vulnerability indicators

Plot all the extracted vulnerability variables and save them in the results directory.

```python
# Variables and configurations
variables = [wui_final, prot_area_final, irrep_final, pop_final, cost_final]
colors = ['PuRd', 'viridis', 'plasma', 'Blues', 'Oranges']
labels = ['People living in WU interface (%)',
    'Protected land area (%)',
    'Irreplaceability Index',
    'Population density (people/km2)',
    'Restoration cost Index']

outp_name = ['Wui', 'ProtArea', 'Irrep', 'PopDens', 'RestCost']

zoom = 0.5

# Define the longitude and latitude coordinates
lon_plot = clim_esa['lon'].to_numpy()
lat_plot = clim_esa['lat'].to_numpy()

# Plot
for i, a in zip(variables, np.arange(len(variables))):
    fig, ax = plt.subplots(
        figsize=(10, 8),
        subplot_kw={'projection': ccrs.PlateCarree()}
    )
    
    # Set extent (bounding box with zoom)
    ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())
    
    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=1)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    ax.add_feature(cfeature.LAKES, color='aqua', alpha=0.5)
    ax.add_feature(cfeature.LAND, color='white')
    ax.add_feature(cfeature.OCEAN, color='aqua')
    
    # Plot data
    mesh = ax.pcolormesh(lon_plot, lat_plot, i, cmap=colors[a], transform=ccrs.PlateCarree(), zorder=1)
    cbar = plt.colorbar(mesh, ax=ax, orientation='vertical', pad=0.05)
    cbar.set_label(labels[a], fontsize=13)
    
    # Plot shapefile boundaries
    sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
    for shape in sf.shapes():
        x = [point[0] for point in shape.points]
        y = [point[1] for point in shape.points]
        ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)
    
    # Titles and layout
    plt.suptitle(str(nuts.iloc[0, 4]), fontweight='bold')
    plt.tight_layout()
    
    # Save the plot
    plt.savefig(f'{results_dir}/' + str(nuts.iloc[0, 4]) + outp_name[a] + '.png')
    plt.show()
```

![../../../../\_images/5da67a59b7b16df78b8d7279b133af5a1f640c87fac93e1bbeebca5054583f24.png](https://handbook.climaax.eu/_images/5da67a59b7b16df78b8d7279b133af5a1f640c87fac93e1bbeebca5054583f24.png) ![../../../../\_images/29ec92be2a4809075aed1f500a8cde06e9d87f7d0c255a9f2a4ff493a590e859.png](https://handbook.climaax.eu/_images/29ec92be2a4809075aed1f500a8cde06e9d87f7d0c255a9f2a4ff493a590e859.png) ![../../../../\_images/39c7d5e1e2ab450369aef811dc35c46ca60e681c5616efb9f88cb36001fc01d3.png](https://handbook.climaax.eu/_images/39c7d5e1e2ab450369aef811dc35c46ca60e681c5616efb9f88cb36001fc01d3.png) ![../../../../\_images/d3b65203279442ca80f00416b4b7ebfd41cc658bd7d0df818c7211d6ea8a14a6.png](https://handbook.climaax.eu/_images/d3b65203279442ca80f00416b4b7ebfd41cc658bd7d0df818c7211d6ea8a14a6.png) ![../../../../\_images/f62f51af52835bd599f10188239f0344d46d32c5696f467b8e997eb9112cb3f4.png](https://handbook.climaax.eu/_images/f62f51af52835bd599f10188239f0344d46d32c5696f467b8e997eb9112cb3f4.png)

```python
#Display the final risk Dataarray
risk
```

```
<xarray.Dataset> Size: 74kB
Dimensions:       (rlon: 32, rlat: 24)
Coordinates:
  * rlon          (rlon) float64 256B -14.07 -13.96 -13.86 ... -10.77 -10.55
  * rlat          (rlat) float64 192B -8.965 -8.855 -8.745 ... -6.545 -6.435
    rotated_pole  |S1 1B b''
    lon           (rlat, rlon) float64 6kB -0.2876 -0.15 -0.01225 ... 3.226 3.52
    lat           (rlat, rlon) float64 6kB 40.04 40.07 40.1 ... 43.24 43.28
    time          datetime64[ns] 8B 2022-01-01
    spatial_ref   int32 4B 0
    x             (rlat, rlon) float64 6kB -0.2876 -0.15 -0.01225 ... 3.226 3.52
    y             (rlat, rlon) float64 6kB 40.04 40.07 40.1 ... 43.24 43.28
Data variables:
    clim_danger   (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
    burn_area     (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
    dg_index      (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
    wu_interf     (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
    prot_area     (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
    ecol_irrep    (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
    pop_dens      (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
    restor_cost   (rlat, rlon) float64 6kB dask.array<chunksize=(24, 32), meta=np.ndarray>
```

xarray.Dataset

-   [ ] Dimensions:
    
    -   rlon: 32
    -   rlat: 24
    
-   [x] Coordinates: (9)
    
    -   rlon
        
        (rlon)
        
        float64
        
        \-14.07 -13.96 ... -10.77 -10.55
        
        [ ] [ ] 
        
        ```
        array([-14.075, -13.965, -13.855, -13.745, -13.635, -13.525, -13.415, -13.305,
               -13.195, -13.085, -12.975, -12.865, -12.755, -12.645, -12.535, -12.425,
               -12.315, -12.205, -12.095, -11.985, -11.875, -11.765, -11.655, -11.545,
               -11.435, -11.325, -11.215, -11.105, -10.995, -10.885, -10.775, -10.555])
        ```
        
    -   rlat
        
        (rlat)
        
        float64
        
        \-8.965 -8.855 ... -6.545 -6.435
        
        [ ] [ ] 
        
        ```
        array([-8.965, -8.855, -8.745, -8.635, -8.525, -8.415, -8.305, -8.195, -8.085,
               -7.975, -7.865, -7.755, -7.645, -7.535, -7.425, -7.315, -7.205, -7.095,
               -6.985, -6.875, -6.765, -6.655, -6.545, -6.435])
        ```
        
    -   rotated\_pole
        
        ()
        
        |S1
        
        b''
        
        [ ] [ ] 
        
        grid\_mapping\_name :
        
        rotated\_latitude\_longitude
        
        grid\_north\_pole\_latitude :
        
        39.25
        
        grid\_north\_pole\_longitude :
        
        \-162.0
        
        ```
        array(b'', dtype='|S1')
        ```
        
    -   lon
        
        (rlat, rlon)
        
        float64
        
        \-0.2876 -0.15 ... 3.226 3.52
        
        [ ] [ ] 
        
        standard\_name :
        
        longitude
        
        long\_name :
        
        longitude
        
        units :
        
        degrees\_east
        
        ```
        array([[-0.28762321, -0.14999411, -0.01224735,  0.12561639,  0.26359644,
                 0.40169213,  0.53990276,  0.67822765,  0.81666611,  0.95521743,
                 1.0938809 ,  1.23265582,  1.37154147,  1.51053713,  1.64964208,
                 1.78885557,  1.92817688,  2.06760527,  2.20713998,  2.34678027,
                 2.48652537,  2.62637453,  2.76632699,  2.90638196,  3.04653867,
                 3.18679634,  3.32715419,  3.46761142,  3.60816723,  3.74882083,
                 3.8895714 ,  4.17136025],
               [-0.32302558, -0.18515287, -0.0471618 ,  0.09094696,  0.22917274,
                 0.36751485,  0.5059726 ,  0.6445453 ,  0.78323225,  0.92203275,
                 1.06094609,  1.19997155,  1.33910842,  1.47835597,  1.61771348,
                 1.7571802 ,  1.8967554 ,  2.03643832,  2.17622823,  2.31612437,
                 2.45612596,  2.59623226,  2.73644249,  2.87675587,  3.01717162,
                 3.15768895,  3.29830708,  3.43902521,  3.57984254,  3.72075827,
                 3.86177157,  4.14408768],
               [-0.35853926, -0.22042234, -0.08218633,  0.05616807,  0.19464019,
                 0.33322935,  0.47193485,  0.610756  ,  0.7496921 ,  0.88874243,
                 1.02790629,  1.16718296,  1.30657172,  1.44607184,  1.58568258,
                 1.72540321,  1.86523298,  2.00517114,  2.14521694,  2.28536963,
                 2.42562842,  2.56599257,  2.70646129,  2.84703379,  2.98770931,
                 3.12848704,  3.26936619,  3.41034597,  3.55142556,  3.69260416,
        ...
                -0.33978239, -0.19624386, -0.05257536,  0.09122233,  0.23514844,
                 0.3792022 ,  0.52338281,  0.66768948,  0.81212142,  0.95667783,
                 1.10135788,  1.24616076,  1.39108566,  1.53613173,  1.68129814,
                 1.82658406,  1.97198863,  2.117511  ,  2.2631503 ,  2.40890567,
                 2.55477625,  2.70076114,  2.84685946,  2.99307033,  3.13939284,
                 3.2858261 ,  3.57902121],
               [-1.09340761, -0.95027302, -0.80700391, -0.663601  , -0.52006504,
                -0.37639679, -0.232597  , -0.08866644,  0.05539413,  0.19958392,
                 0.34390217,  0.48834806,  0.63292082,  0.77761963,  0.92244369,
                 1.06739218,  1.21246429,  1.35765917,  1.50297601,  1.64841396,
                 1.79397216,  1.93964978,  2.08544595,  2.2313598 ,  2.37739047,
                 2.52353708,  2.66979874,  2.81617456,  2.96266365,  3.10926511,
                 3.25597802,  3.54973457],
               [-1.13144466, -0.98805225, -0.84452447, -0.70086207, -0.55706579,
                -0.41313639, -0.26907463, -0.12488127,  0.0194429 ,  0.16389712,
                 0.30848059,  0.45319252,  0.59803211,  0.74299855,  0.88809104,
                 1.03330874,  1.17865084,  1.32411651,  1.4697049 ,  1.61541518,
                 1.76124648,  1.90719796,  2.05326874,  2.19945797,  2.34576476,
                 2.49218823,  2.6387275 ,  2.78538167,  2.93214983,  3.07903109,
                 3.22602453,  3.52034426]])
        ```
        
    -   lat
        
        (rlat, rlon)
        
        float64
        
        40.04 40.07 40.1 ... 43.24 43.28
        
        [ ] [ ] 
        
        standard\_name :
        
        latitude
        
        long\_name :
        
        latitude
        
        units :
        
        degrees\_north
        
        ```
        array([[40.04377164, 40.07040389, 40.09684163, 40.12308453, 40.14913227,
                40.17498454, 40.20064103, 40.22610143, 40.25136542, 40.2764327 ,
                40.30130295, 40.32597588, 40.35045119, 40.37472857, 40.39880771,
                40.42268834, 40.44637014, 40.46985283, 40.49313612, 40.51621971,
                40.53910332, 40.56178666, 40.58426944, 40.6065514 , 40.62863224,
                40.65051169, 40.67218948, 40.69366532, 40.71493895, 40.7360101 ,
                40.75687851, 40.79800601],
               [40.15038594, 40.17706801, 40.20355526, 40.22984737, 40.25594401,
                40.28184487, 40.30754963, 40.33305798, 40.35836962, 40.38348422,
                40.40840148, 40.43312109, 40.45764276, 40.48196617, 40.50609103,
                40.53001704, 40.55374389, 40.5772713 , 40.60059897, 40.62372661,
                40.64665394, 40.66938065, 40.69190648, 40.71423113, 40.73635432,
                40.75827578, 40.77999522, 40.80151238, 40.82282697, 40.84393874,
                40.8648474 , 40.90605435],
               [40.25698943, 40.28372147, 40.31025837, 40.33659983, 40.36274551,
                40.3886951 , 40.41444828, 40.44000474, 40.46536415, 40.49052622,
                40.51549063, 40.54025707, 40.56482524, 40.58919483, 40.61336553,
                40.63733706, 40.6611091 , 40.68468137, 40.70805356, 40.73122539,
                40.75419656, 40.77696679, 40.79953578, 40.82190326, 40.84406893,
                40.86603253, 40.88779376, 40.90935236, 40.93070805, 40.95186055,
        ...
                42.41683581, 42.44353754, 42.47003645, 42.49633219, 42.52242441,
                42.54831276, 42.5739969 , 42.59947649, 42.62475119, 42.64982065,
                42.67468456, 42.69934256, 42.72379433, 42.74803955, 42.77207787,
                42.79590898, 42.81953256, 42.84294827, 42.86615581, 42.88915486,
                42.9119451 , 42.93452622, 42.95689791, 42.97905986, 43.00101178,
                43.02275334, 43.06560424],
               [42.38666773, 42.41443137, 42.44199365, 42.46935421, 42.49651268,
                42.52346871, 42.55022195, 42.57677203, 42.60311862, 42.62926135,
                42.65519988, 42.68093387, 42.70646297, 42.73178684, 42.75690513,
                42.78181752, 42.80652367, 42.83102323, 42.85531589, 42.8794013 ,
                42.90327915, 42.92694911, 42.95041086, 42.97366407, 42.99670842,
                43.01954361, 43.04216931, 43.06458521, 43.08679101, 43.1087864 ,
                43.13057107, 43.17350705],
               [42.49302576, 42.52084268, 42.54845792, 42.57587111, 42.6030819 ,
                42.63008992, 42.65689483, 42.68349625, 42.70989385, 42.73608726,
                42.76207613, 42.78786013, 42.8134389 , 42.8388121 , 42.86397938,
                42.88894041, 42.91369486, 42.93824237, 42.96258263, 42.98671529,
                43.01064004, 43.03435653, 43.05786446, 43.08116349, 43.1042533 ,
                43.12713359, 43.14980402, 43.17226429, 43.19451408, 43.21655309,
                43.23838101, 43.28140237]])
        ```
        
    -   time
        
        ()
        
        datetime64\[ns\]
        
        2022-01-01
        
        [ ] [ ] 
        
        standard\_name :
        
        time
        
        long\_name :
        
        time
        
        axis :
        
        T
        
        bounds :
        
        time\_bounds
        
        ```
        array('2022-01-01T00:00:00.000000000', dtype='datetime64[ns]')
        ```
        
    -   spatial\_ref
        
        ()
        
        int32
        
        0
        
        [ ] [ ] 
        
        ```
        array(0)
        ```
        
    -   x
        
        (rlat, rlon)
        
        float64
        
        \-0.2876 -0.15 ... 3.226 3.52
        
        [ ] [ ] 
        
        ```
        array([[-0.28762321, -0.14999411, -0.01224735,  0.12561639,  0.26359644,
                 0.40169213,  0.53990276,  0.67822765,  0.81666611,  0.95521743,
                 1.0938809 ,  1.23265582,  1.37154147,  1.51053713,  1.64964208,
                 1.78885557,  1.92817688,  2.06760527,  2.20713998,  2.34678027,
                 2.48652537,  2.62637453,  2.76632699,  2.90638196,  3.04653867,
                 3.18679634,  3.32715419,  3.46761142,  3.60816723,  3.74882083,
                 3.8895714 ,  4.17136025],
               [-0.32302558, -0.18515287, -0.0471618 ,  0.09094696,  0.22917274,
                 0.36751485,  0.5059726 ,  0.6445453 ,  0.78323225,  0.92203275,
                 1.06094609,  1.19997155,  1.33910842,  1.47835597,  1.61771348,
                 1.7571802 ,  1.8967554 ,  2.03643832,  2.17622823,  2.31612437,
                 2.45612596,  2.59623226,  2.73644249,  2.87675587,  3.01717162,
                 3.15768895,  3.29830708,  3.43902521,  3.57984254,  3.72075827,
                 3.86177157,  4.14408768],
               [-0.35853926, -0.22042234, -0.08218633,  0.05616807,  0.19464019,
                 0.33322935,  0.47193485,  0.610756  ,  0.7496921 ,  0.88874243,
                 1.02790629,  1.16718296,  1.30657172,  1.44607184,  1.58568258,
                 1.72540321,  1.86523298,  2.00517114,  2.14521694,  2.28536963,
                 2.42562842,  2.56599257,  2.70646129,  2.84703379,  2.98770931,
                 3.12848704,  3.26936619,  3.41034597,  3.55142556,  3.69260416,
        ...
                -0.33978239, -0.19624386, -0.05257536,  0.09122233,  0.23514844,
                 0.3792022 ,  0.52338281,  0.66768948,  0.81212142,  0.95667783,
                 1.10135788,  1.24616076,  1.39108566,  1.53613173,  1.68129814,
                 1.82658406,  1.97198863,  2.117511  ,  2.2631503 ,  2.40890567,
                 2.55477625,  2.70076114,  2.84685946,  2.99307033,  3.13939284,
                 3.2858261 ,  3.57902121],
               [-1.09340761, -0.95027302, -0.80700391, -0.663601  , -0.52006504,
                -0.37639679, -0.232597  , -0.08866644,  0.05539413,  0.19958392,
                 0.34390217,  0.48834806,  0.63292082,  0.77761963,  0.92244369,
                 1.06739218,  1.21246429,  1.35765917,  1.50297601,  1.64841396,
                 1.79397216,  1.93964978,  2.08544595,  2.2313598 ,  2.37739047,
                 2.52353708,  2.66979874,  2.81617456,  2.96266365,  3.10926511,
                 3.25597802,  3.54973457],
               [-1.13144466, -0.98805225, -0.84452447, -0.70086207, -0.55706579,
                -0.41313639, -0.26907463, -0.12488127,  0.0194429 ,  0.16389712,
                 0.30848059,  0.45319252,  0.59803211,  0.74299855,  0.88809104,
                 1.03330874,  1.17865084,  1.32411651,  1.4697049 ,  1.61541518,
                 1.76124648,  1.90719796,  2.05326874,  2.19945797,  2.34576476,
                 2.49218823,  2.6387275 ,  2.78538167,  2.93214983,  3.07903109,
                 3.22602453,  3.52034426]])
        ```
        
    -   y
        
        (rlat, rlon)
        
        float64
        
        40.04 40.07 40.1 ... 43.24 43.28
        
        [ ] [ ] 
        
        ```
        array([[40.04377164, 40.07040389, 40.09684163, 40.12308453, 40.14913227,
                40.17498454, 40.20064103, 40.22610143, 40.25136542, 40.2764327 ,
                40.30130295, 40.32597588, 40.35045119, 40.37472857, 40.39880771,
                40.42268834, 40.44637014, 40.46985283, 40.49313612, 40.51621971,
                40.53910332, 40.56178666, 40.58426944, 40.6065514 , 40.62863224,
                40.65051169, 40.67218948, 40.69366532, 40.71493895, 40.7360101 ,
                40.75687851, 40.79800601],
               [40.15038594, 40.17706801, 40.20355526, 40.22984737, 40.25594401,
                40.28184487, 40.30754963, 40.33305798, 40.35836962, 40.38348422,
                40.40840148, 40.43312109, 40.45764276, 40.48196617, 40.50609103,
                40.53001704, 40.55374389, 40.5772713 , 40.60059897, 40.62372661,
                40.64665394, 40.66938065, 40.69190648, 40.71423113, 40.73635432,
                40.75827578, 40.77999522, 40.80151238, 40.82282697, 40.84393874,
                40.8648474 , 40.90605435],
               [40.25698943, 40.28372147, 40.31025837, 40.33659983, 40.36274551,
                40.3886951 , 40.41444828, 40.44000474, 40.46536415, 40.49052622,
                40.51549063, 40.54025707, 40.56482524, 40.58919483, 40.61336553,
                40.63733706, 40.6611091 , 40.68468137, 40.70805356, 40.73122539,
                40.75419656, 40.77696679, 40.79953578, 40.82190326, 40.84406893,
                40.86603253, 40.88779376, 40.90935236, 40.93070805, 40.95186055,
        ...
                42.41683581, 42.44353754, 42.47003645, 42.49633219, 42.52242441,
                42.54831276, 42.5739969 , 42.59947649, 42.62475119, 42.64982065,
                42.67468456, 42.69934256, 42.72379433, 42.74803955, 42.77207787,
                42.79590898, 42.81953256, 42.84294827, 42.86615581, 42.88915486,
                42.9119451 , 42.93452622, 42.95689791, 42.97905986, 43.00101178,
                43.02275334, 43.06560424],
               [42.38666773, 42.41443137, 42.44199365, 42.46935421, 42.49651268,
                42.52346871, 42.55022195, 42.57677203, 42.60311862, 42.62926135,
                42.65519988, 42.68093387, 42.70646297, 42.73178684, 42.75690513,
                42.78181752, 42.80652367, 42.83102323, 42.85531589, 42.8794013 ,
                42.90327915, 42.92694911, 42.95041086, 42.97366407, 42.99670842,
                43.01954361, 43.04216931, 43.06458521, 43.08679101, 43.1087864 ,
                43.13057107, 43.17350705],
               [42.49302576, 42.52084268, 42.54845792, 42.57587111, 42.6030819 ,
                42.63008992, 42.65689483, 42.68349625, 42.70989385, 42.73608726,
                42.76207613, 42.78786013, 42.8134389 , 42.8388121 , 42.86397938,
                42.88894041, 42.91369486, 42.93824237, 42.96258263, 42.98671529,
                43.01064004, 43.03435653, 43.05786446, 43.08116349, 43.1042533 ,
                43.12713359, 43.14980402, 43.17226429, 43.19451408, 43.21655309,
                43.23838101, 43.28140237]])
        ```
        
    
-   [x] Data variables: (8)
    
    -   clim\_danger
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 35 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    -   burn\_area
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 41 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    -   dg\_index
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 61 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    -   wu\_interf
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 41 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    -   prot\_area
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 41 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    -   ecol\_irrep
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 40 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    -   pop\_dens
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 40 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    -   restor\_cost
        
        (rlat, rlon)
        
        float64
        
        dask.array<chunksize=(24, 32), meta=np.ndarray>
        
        [ ] [ ] 
        
        <table><tbody><tr><td><table style="border-collapse: collapse;"><thead><tr><td></td><th>Array</th><th>Chunk</th></tr></thead><tbody><tr><th>Bytes</th><td>6.00 kiB</td><td>6.00 kiB</td></tr><tr><th>Shape</th><td>(24, 32)</td><td>(24, 32)</td></tr><tr><th>Dask graph</th><td colspan="2">1 chunks in 40 graph layers</td></tr><tr><th>Data type</th><td colspan="2">float64 numpy.ndarray</td></tr></tbody></table></td><td><svg width="170" height="140" style="stroke:rgb(0,0,0);stroke-width:1"><line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2"></line><line x1="0" y1="90" x2="120" y2="90" style="stroke-width:2"></line><line x1="0" y1="0" x2="0" y2="90" style="stroke-width:2"></line><line x1="120" y1="0" x2="120" y2="90" style="stroke-width:2"></line><polygon points="0.0,0.0 120.0,0.0 120.0,90.0 0.0,90.0" style="fill:#ECB172A0;stroke-width:0"></polygon><text x="60.000000" y="110.000000" font-size="1.0rem" font-weight="100" text-anchor="middle">32</text> <text x="140.000000" y="45.000000" font-size="1.0rem" font-weight="100" text-anchor="middle" transform="rotate(0,140.000000,45.000000)">24</text></svg></td></tr></tbody></table>
        
    
-   [ ] Indexes: (2)
    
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
               -10.774999999999999,             -10.555],
              dtype='float64', name='rlon'))
        ```
        
    -   rlat
        
        PandasIndex
        
        [ ] 
        
        ```
        PandasIndex(Index([            -8.965,             -8.855,             -8.745,
                           -8.635,             -8.525,             -8.415,
                           -8.305,             -8.195, -8.084999999999999,
                           -7.975,             -7.865, -7.755000000000001,
                           -7.645,             -7.535, -7.425000000000001,
               -7.315000000000001, -7.204999999999998, -7.094999999999999,
               -6.984999999999999,             -6.875, -6.765000000000001,
               -6.655000000000001, -6.544999999999998, -6.434999999999999],
              dtype='float64', name='rlat'))
        ```
        
    
-   [ ] Attributes: (0)
    

## Pareto analysis of risk

After extracting the vulnerability indicators, these need to be combined among them and with the danger indicators to assess which areas of the region have the highest (or lowest) overall risk. To produce a uniform ranking of risk considering all the different indicators, a dedicated module is used to find the “Pareto front” of risk (see the [Risk description](https://handbook.climaax.eu/notebooks/workflows/FIRE/02_wildfire_FWI/FWI_Risk_Description.html) document for more info). In summary, the Pareto front represents the group of pixels having the highest risk profile assuming that all factors considered in the analysis equally contribute to wildfire risk.

Important

Changing the factors considered in the Pareto analysis, the result changes. Thus, users can decide to include or exclude any vulnerability parameters in the analysis if they want to focus on a specific risk. For instance, if they wanted to focus on the risk to natural habitats they could consider only the fraction of protected area and the irreplaceability index as the vulnerability terms. In this way, the result will be the group of pixels having the highest “ecological risk”. **N.B.** You should **always keep the danger** component in the Pareto analysis, as this represents the baseline for which risk itself develops.

Tip

The Pareto analysis method allows users to introduce any additional vulnerability parameter not yet included in the assessment. If the additional vulnerability data are in the same .tiff format as the EFFIS data, users can follow the same import and extraction process to use them in the assessment (i.e., copy the import and extraction cells and change the file names).

For the Pareto analysis we are using the [paretoset](https://pypi.org/project/paretoset/) module, which needs data in [pandas DataFrame](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html) format to operate. The module does not handle missing values, so we need to replace them with 0.

```python
#Convert the risk DataArray to a pandas DataFrame, fill missing values with 0.
risk_df=risk.to_dataframe().fillna(0)
```

In the cell below, specify which variables you would like to include in the analysis. Here all the vulnerability variables but population density are selected. The names of the variables are those assigned to the risk datset.

```python
variables_list=['dg_index','wu_interf','prot_area','ecol_irrep','restor_cost']
```

The cell below performs the Pareto analysis to identify the pixels with the highest and lowest risk. For the highest risk, the module is set to look for the “max” of each indicator across the region since all indicators are directly correlated with risk. The opposite applies when the lowest risk is calculated.

If you would like to add a parameter that is inversely correlated with wildfire risk, such as the distribution of fire fighters, this parameter would need to be ranked as “min” for the highest risk calculation and as “max” for the lowest risk.

```python
#Pixels with highest risk
paret_max=paretoset(risk_df[variables_list],sense=[max,max,max,max,max]) #find index of highest vuln pixels
max_pareto=risk_df[paret_max].to_xarray() #apply index to dataframe and convert back to xarray
max_pareto_sorted=max_pareto.sortby('rlon') #sort pixels (needed for plotting)
rmax=max_pareto_sorted['dg_index'] #select any of the variables (needed for plotting)

#Pixels with lowest risk
paret_min=paretoset(risk_df[variables_list],sense=[min,min,min,min,min]) #find index of lowest vuln pixels
min_pareto=risk_df[paret_min].to_xarray() #apply index to dataframe and convert back to xarray
min_pareto_sorted=min_pareto.sortby('rlon') #sort pixels (needed for plotting)
rmin=min_pareto_sorted['dg_index'] #select any of the variables (needed for plotting)
```

### Plot wildfire risk

The cell below plots the results of the risk analysis combining them with the danger dataset. The resulting plot gives an indication of the areas across the region with the highest wildfire risk and how this compares with the climatic danger represented by the FWI. Since the assessment is based on FWI data with 11x11 km resolution, the identified highest-risk areas also have this spatial resolution.

Below the risk plot, an interactive map helps you visualising wildfire risk in the geographical context of the region. Zooming in the map the size of the red dots decreases as well. The location of the dots is not indicative of the exact location of the highest wildfire risk, but as shown in the risk map above, it indicates the centre of a 11x11 km radius where highest risk is found.

```python
# Zoom parameter
zoom = 0.5 

# Define the longitude and latitude coordinates
lon_plot = clim_esa['lon'].to_numpy()
lat_plot = clim_esa['lat'].to_numpy()

lon_max = max_pareto_sorted['lon'].squeeze()
lat_max = max_pareto_sorted['lat'].squeeze()

lon_min = min_pareto_sorted['lon'].squeeze()
lat_min = min_pareto_sorted['lat'].squeeze()

# Set up the map
fig, ax = plt.subplots(
    figsize=(10, 8),
    subplot_kw={'projection': ccrs.PlateCarree()}
)

# Set extent (bounding box with zoom)
ax.set_extent([bbox[0] - zoom, bbox[2] + zoom, bbox[1] - zoom, bbox[3] + zoom], crs=ccrs.PlateCarree())

# Add map features
ax.add_feature(cfeature.COASTLINE, linewidth=1)
ax.add_feature(cfeature.BORDERS, linewidth=0.5)
ax.add_feature(cfeature.LAKES, color='aqua', alpha=0.5)
ax.add_feature(cfeature.LAND, color='white')
ax.add_feature(cfeature.OCEAN, color='aqua')

# Plot the danger dataset as a grey raster
mesh = ax.pcolormesh(lon_plot, lat_plot, clim_esa, cmap='Greys', transform=ccrs.PlateCarree())

# Plot highest and lowest risk points
ax.scatter(lon_max, lat_max, s=8, color='r', label='Highest Risk', transform=ccrs.PlateCarree())
ax.scatter(lon_min, lat_min, s=8, color='lime', label='Lowest Risk', transform=ccrs.PlateCarree())

# Plot shapefile boundaries
sf = shapefile.Reader(f'{data_dir}/{nuts_name}')
for shape in sf.shapes():
    x = [point[0] for point in shape.points]
    y = [point[1] for point in shape.points]
    ax.plot(x, y, transform=ccrs.PlateCarree(), color='b', linewidth=2)

# Set colorbar, title, and legend
cbar = plt.colorbar(mesh, ax=ax, orientation='vertical', pad=0.05)
cbar.set_label('Seasonal FWI', fontsize=13)
plt.suptitle('Fire Risk ' + str(nuts.iloc[0, 4]), fontweight='bold')

# Handle legend
handles, labels = plt.gca().get_legend_handles_labels()
by_label = dict(zip(labels, handles))
plt.legend(by_label.values(), by_label.keys(), loc='best', edgecolor='k', framealpha=1)
plt.tight_layout()

# Save plots in results directory
plt.savefig(f'{results_dir}/' + str(nuts.iloc[0, 4]) + '_FireRisk.png')
plt.show()
```

![../../../../\_images/0faf9b2658ab360ed5d06f3c6da41719075b93f0d950d59120c68dac34576c37.png](https://handbook.climaax.eu/_images/0faf9b2658ab360ed5d06f3c6da41719075b93f0d950d59120c68dac34576c37.png)

## Interpretation and Conclusions

The plot highlights which areas in the region have the highest wildfire risk given the specified vulnerability parameters. All the pixels with a red dot have an equally high risk profile, as they score equally high in different vulnerability indicators that have been selected here. In most cases the highest risk is observed in areas with the highest wildfire danger, here represented by the seasonal FWI (grey pixels). However, this is not always the case, with several pixels in the centre-west part of Catalunya not appearing among those with the highest fire risk profile depsite having relatively high FWI values. Once again, this discrepancy shows how wildfire risk, and climate-related risks in general, do not depend on a single factor but from the interplay between the natural (danger) and human (vulnerability) dimensions.

The map above can help regional authorities understanding where wildfire risk might be the highest, guiding them towards an effective planning and allocation of resources for wildfire risk adaptation. By customising the vulnerability indicators considered in the Pareto analysis, users can produce different maps according to the most relevant type of risk or to compare how different risks are spread across the regional territory. Being based on continental-scale datasets, this map might not have the resolution nor the accuracy to be fully consistent with real-world conditions. Thus, we advise to compare the present results with local expertise to double check the robustness of the assessment and to replace, whenever possible, the datasets used here with local, higher-reosolution equivalents to increase the accuracy of the reuslts. Users are also invited to add other danger and vulnerability components to the assessment to make it more comprehensive and aligned with local conditions. In this sense, the structure of the workflow facilitates the addition of new components that can be simply added to the existing list before computing the Pareto analysis of risk.

### Contributors

Euro-Mediterranean Centre on Climate Change (CMCC), Italy

Authors of the workflow: Andrea Rivosecchi, Antonio Trabucco

### References

Jacome Felix Oom, D., De Rigo, D., Pfeiffer, H., Branco, A., Ferrari, D., Grecchi, R., Artes Vivancos, T., Durrant, T., Boca, R., Maianti, P., Libertà, G. and San-Miguel-Ayanz, J. (2022). Pan-European wildfire risk assessment, EUR 31160 EN, Publications Office of the European Union, Luxembourg, ISBN 978-92-76-55138-6, doi:10.2760/437309, JRC130136.

Jones, M. W., Abatzoglou, J. T., Veraverbeke, S., Andela, N., Lasslop, G., Forkel, M., et al. (2022). Global and regional trends and drivers of fire under climate change. Reviews of Geophysics, 60, e2020RG000726. [https://doi.org/10.1029/2020RG000726](https://doi.org/10.1029/2020RG000726)

Lund, M. T., Nordling, K., Gjelsvik, A. B., & Samset, B. H. (2023). The influence of variability on fire weather conditions in high latitude regions under present and future global warming. Environmental Research Communications, 5(6), 065016. [https://doi.org/10.1088/2515-7620/acdfad](https://doi.org/10.1088/2515-7620/acdfad)
