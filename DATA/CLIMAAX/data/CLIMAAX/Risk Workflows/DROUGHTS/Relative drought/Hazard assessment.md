---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "DROUGHTS"
workflow: "Relative drought"
hierarchy: ["DROUGHTS","Relative drought","Hazard assessment"]
level: 3
title: "Hazard assessment"
url: "https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/01_relative_drought/Hazard_assessment_RELATIVE_DROUGHT.html"
scraped_at: "2026-11-18T12:07:36.849Z"
code_included: true
---

# Hazard assessment for relative drought

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [DROUGHTS](https://github.com/CLIMAAX/DROUGHTS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

In this workflow, drought hazard (dH) for a given region is estimated as the probability of exceedance of the median of regional (e.g., EU level) severe precipitation deficits for a historical reference period (e.g. 1981-2015) or for a future projection period (e.g. 2031-2060; 2071-2100). The methodology used here was developed and applied globally by [Carrão et al. (2016)](https://doi.org/10.1016/j.gloenvcha.2016.04.012).

A workflow on how to quantify drought risk as the product of drought hazard, exposure and vulnerability can be found in the [risk assessement](https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/01_relative_drought/Risk_assessment_RELATIVE_DROUGHT.html) notebook. Visualization tools based on preprocessed results for both drought hazard and drought risk can be found in the [risk visualization](https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/01_relative_drought/Risk_visualization_RELATIVE_DROUGHT.html) notebook.

Below is a description of the data and tools used to calculate drought hazard, both for the historic period and for future scenarios, and the outputs of this workflow.

![hazard.png](https://handbook.climaax.eu/_images/hazard.png)

## Input files

This workflows requires monthly total precipitation for each NUTS3 region during the historical reference period or future projection period in a selected country.

Pre-processed data is available for the historic workflow as well as future projections. The ensamble average from ISIMIP 3b bias-adjusted atmospheric climate input data ([https://doi.org/10.48364/ISIMIP.842396.1](https://doi.org/10.48364/ISIMIP.842396.1)) is used for both historical period (1981 -2015) and future projections (near-future (2050) 2031 -2060 and far-future (2080) 2071 -2100). Precipitation data is the average of five CMIP6 global climate models (GCMs; GFDL-ESM4, IPSL-CM6A-LR, MPI-ESM1-2-HR, MRI-ESM2-0, UKESM1-0-LL), for three SSP-RCPs combinations (SSP126, SSP370, SSP585) provided at a spatial resolution of 0.5°x0.5°.

Note

The expected data format is a table where each row represents the total precipitation in mm for a month/year combination, and each column represents an area of interest (e.g. NUTS3 region). The first column contains the date in this format DD/MM/YYYY (Other formats shall be specified in the notebook by using the time\_format = ‘%d/%m/%Y’ variable). The **title of the first columns has to be ‘timing’ and the rest of the titles have to be the codes of the areas of interest (e.g. NUTS3), which have to be identical to the codes as they appear in the NUTS3 spatial data from the [European Commission](https://ec.europa.eu/eurostat/en/web/nuts/background)**.

Tables with precipitation data were created for each dataset (historic and future projections) and saved as separate .csv files. Furthermore, for each of the selected SSP-RCPs combinations (SSP126, SSP370, SSP585) we created separate input files for the years 2031 -2060 (near-future) and 2071-2100 (far-future). Users are advised to use the provided data to preserve the consistency between the historical and projected data. Alternatively, users that prefer to use their precipitation data should make sure the historical and projected data are consistent (e.g., outputs of a single model).

## Methodology

We use the weighted anomaly of standardized precipitation (WASP) index to define the severity of precipitation deficit. The WASP-index takes into account the annual seasonality of the precipitation cycle and is computed by summing weighted standardized monthly precipitation anomalies (see Eq. 1). Where Pn,m is each region’s monthly precipitation, Tm is a monthly threshold defining precipitation severity, and TA is an annual threshold for precipitation severity. The thresholds are defined by dividing multi-annual monthly observed rain using the ‘Fisher-jenks’ classification algorithm.

Eq. 1:

WASPj=ΣPn,m<TmPn,m>=Tm(Pn,m−TmTm)∗TmTA

## Limitation

For future scenarios, model uncertainity is not taken into account as we used an average of 5 different CMIP6 global climate models (GFDL-ESM4, IPSL-CM6A-LR, MPI-ESM1-2-HR, MRI-ESM2-0, UKESM1-0-LL) for each of the three SSP-RCPs combinations (SSP126, SSP370, SSP585). We recommended that users explore model uncertainty on our workflow on their own.

## Workflow implementation

### Load libraries

Find more info about the libraries used in this workflow here

-   [os](https://docs.python.org/3/library/os.html) - To create directories and work with files
    
-   [pooch](https://www.fatiando.org/pooch/latest/index.html) - To access and download online resources
    
-   [pandas](https://pandas.pydata.org/docs/user_guide/index.html) - To create and manage data frames (tables) in Python
    
-   [numpy](https://numpy.org/doc/stable/) - For basic math tools and operations
    
-   [jenkspy](https://github.com/mthh/jenkspy) - To apply Fisher-Jenks alogrithm
    
-   [datetime](https://docs.python.org/3/library/datetime.html) - For handling dates in Python
    

```python
import os
import pooch
os.environ['USE_PYGEOS'] = '0'
import pandas as pd
import numpy as np
import jenkspy
from datetime import date
```

### Define working environment and global parameters

This workflow relies on pre-processed data. The user will define the path to the data folder and the code below would create a folder for outputs.

```python
# Set working environment
workflow_folder = './sample_data_nuts3/'

# Set time format of the 'timing' coloumn
time_format = '%d/%m/%Y'


# Define scenario 0: historic; 1: SSP1-2.6; 2: SSP3-7.0. 3: SSP5-8.5
scn = 0

# Define time (applicable only for the future): 0: near-future (2050); 1: far-future (2080)
time = 0

pattern = "historic"
pattern_h = "historic"
if scn != 0:
    pattern_h = ['ssp126', 'ssp370', 'ssp585'][scn - 1]
    pattern = ['ssp126', 'ssp370', 'ssp585'][scn - 1] + '_' + ['nf', 'ff'][time]

# debug if folder does not exist - issue an error to check path

# Create outputs folder
name_output_folder = 'outputs_hazards'
os.makedirs(os.path.join(workflow_folder, name_output_folder), exist_ok=True)
```

### Access to sample dataset

Load the file registry for the [`droughtrisk_sample_nuts3` dataset](https://handbook.climaax.eu/resources/datasets/droughtrisk_sample_nuts3.html) in the CLIMAAX cloud storage with pooch.

```python
sample_data_pooch = pooch.create(
    path=workflow_folder,
    base_url="https://object-store.os-api.cci1.ecmwf.int/climaax/droughtrisk_sample_nuts3/"
)
sample_data_pooch.load_registry("files_registry.txt")
```

If any files requested below were downloaded before, pooch will inspect the local file contents and skip the download if the contents match expectations.

### Choose country code

Choose country code from:  
‘HR’, ‘DE’, ‘BG’, ‘AT’, ‘AL’, ‘BE’, ‘ES’, ‘CH’, ‘CZ’, ‘EL’, ‘FR’, ‘FI’, ‘EE’, ‘DK’, ‘CY’, ‘HU’, ‘NL’, ‘NO’, ‘LV’, ‘LT’, ‘IS’, ‘MK’, ‘MT’, ‘IT’, ‘TR’, ‘PL’, ‘RO’, ‘SE’, ‘RS’, ‘PT’, ‘IE’, ‘UK’, ‘ME’, ‘LU’, ‘SK’, ‘SI’ ,‘LI’

```python
ccode = "AL"
```

### Load and visualize precipitation data

```python
# Download precipitation data for selected scenario
precip_file = sample_data_pooch.fetch(f"drought_hazard_{pattern_h}.csv")

print("Analyzing drought hazard. This process may take few minutes...")
print()

# Load precipitation data
precip = pd.read_csv(precip_file)
# Convert timing column to datetime
precip['timing'] = pd.to_datetime(precip['timing'], format= time_format)
#'%b-%Y'

# sort precip alphabetical order
precip = pd.concat([precip.iloc[:, 0], precip.iloc[:, 1:].reindex(sorted(precip.columns[1:]), axis=1)], axis=1)
# sort precip alphabetical order
# time  subset

if scn != 0:
    if time == 0:
        precip = precip.loc[(precip['timing'].dt.date >= date(2031,1,1)) & (precip['timing'].dt.date  < date(2060,1,1)), :]
    else:
        precip = precip.loc[(precip['timing'].dt.date >= date(2071,1,1)) & (precip['timing'].dt.date  < date(2100,1,1)), :]
else:
    precip = precip.loc[(precip['timing'].dt.date >= date(1981,1,1)) & (precip['timing'].dt.date  < date(2015,1,1)), :]

# col_subset aims to extract the relevant results
precip = precip.reset_index()

col_subset = list(precip.columns.str.contains(ccode))
col_subset[1] = True
precip = precip.loc[:, col_subset]

# clean NaN rows & missing columns
precip = precip.loc[~np.array(precip.isna().all(axis = 1)),:]

drop_regions = []

# missing data in columns
col_subset = np.array(precip.isna().all(axis = 0))
drop_regions += list(precip.columns[col_subset])
precip = precip.loc[:, ~col_subset]

regions = precip.columns[1:]
output = pd.DataFrame(regions, columns = ['NUTS_ID'])

print("The following regions are dropped due to missing data: "+ str(drop_regions))
print()
print('Input precipitation data (top 3 rows):')
print()
precip.head(3)
```

```myst-ansi
Analyzing drought hazard. This process may take few minutes...

The following regions are dropped due to missing data: []

Input precipitation data (top 3 rows):
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>timing</th><th>AL011</th><th>AL012</th><th>AL013</th><th>AL014</th><th>AL015</th><th>AL021</th><th>AL022</th><th>AL031</th><th>AL032</th><th>AL033</th><th>AL034</th><th>AL035</th></tr></thead><tbody><tr><th>0</th><td>1981-01-01</td><td>94.509786</td><td>103.177409</td><td>95.659491</td><td>118.158386</td><td>145.852112</td><td>95.855312</td><td>101.301849</td><td>109.709854</td><td>110.578285</td><td>113.682153</td><td>82.214381</td><td>120.947492</td></tr><tr><th>1</th><td>1981-02-01</td><td>99.241170</td><td>117.427653</td><td>94.274695</td><td>112.152197</td><td>124.374622</td><td>111.313041</td><td>114.888519</td><td>131.634750</td><td>135.891891</td><td>143.291309</td><td>87.761983</td><td>154.509487</td></tr><tr><th>2</th><td>1981-03-01</td><td>120.907837</td><td>131.979177</td><td>122.187512</td><td>142.389905</td><td>162.531689</td><td>126.032819</td><td>127.448021</td><td>147.864273</td><td>141.353043</td><td>168.668628</td><td>121.741007</td><td>172.366612</td></tr></tbody></table>

### Calculate WASP Index (Weighted Anomaly Standardized Precipitation) monthly threshold

```python
# create empty arrays and tables for intermediate and final results
WASP = []
WASP_global = []
drought_class = precip.copy()


t_m = pd.DataFrame(np.zeros((12, len(precip.columns) - 1)))
    
for i in range(1, len(precip.columns)):

    # For every NUTS3 out of all regions - do the following:

    for mon_ in range(1, 13):
        # For every month out of all all months (January, ..., December) - do the following:

        # calculate monthly drought threshold -\
            # using a division of the data into to clusters with the Jenks' (Natural breaks) algorithm
        r_idx = precip.index[precip.timing.dt.month == mon_].tolist()
        
        t_m_last = jenkspy.jenks_breaks(precip.iloc[r_idx, i], n_classes = 2)[1]
        t_m.iloc[mon_ - 1, i - 1] = t_m_last


        # Define every month with water deficity (precipitation < threshold) as a drought month
        drought_class.iloc[r_idx, i] = (drought_class.iloc[r_idx, i] < t_m.iloc[mon_ - 1, i - 1]).astype(int)

    # calculate annual water deficit threshold
    
    t_a = list(t_m.sum(axis = 0))

    t_m0 = t_m.iloc[:, i - 1]
    t_a0 = t_a[i-1]
    # calculate droughts' magnitude and duration using the WASP indicator
    WASP_tmp = []
    first_true=0
    index = []
    for k in range(1, len(precip)):
        # for every row (ordered month-year combinations):
            # check if drought month -> calculate drought accumulated magnitude (over 1+ months)
        if drought_class.iloc[k, i]== 1:
            # In case of a drought month
            # calculate monthly WASP index
            index = int(drought_class.timing.dt.month[k] - 1)
            # WASP monthly index: [(precipitation - month_threshold)/month_threshold)]*[month_threshold/annual_treshold]
            WASP_last=((precip.iloc[k,i] - t_m0[index])/t_m0[index])* (t_m0[index]/t_a0)

            if first_true==0:
                # if this is the first month in a drought event:
                # append calculated monthly wasp to WASP array.
                WASP_tmp.append(WASP_last)
                first_true=1
            else:
                # if this is NOT the first month in a drought event:
                # add the calculated monthly wasp to last element in the WASP array (accumulative drought).
                WASP_tmp[-1]=WASP_tmp[-1] + WASP_last
            WASP_global.append(WASP_last)
        else:
            # check if not drought month - do not calculate WASP
            first_true=0
    WASP.append(np.array(WASP_tmp))
```

```python
dH = []
WASP = np.array(WASP, dtype=object)
# calculate global median deficit severity -
    # set drought hazard (dH) as the probability of exceeding the global median water deficit.

median_global_wasp = np.nanmedian(WASP_global)

# calculate dH per region i
for i in range(WASP.shape[0]):
    # The more negative the WASP index, the more severe is the deficit event, so
    # probability of exceedence the severity is 1 - np.nansum(WASP[i] >= median_global_wasp) / len(WASP[i])
    if len(WASP[i]) > 0:
        # set minimum drought hazard as 0.05 to prevent the allocation of 0.0 to the regions with lowest hazard
        dH.append(np.maximum(round(1 - np.nansum(WASP[i] >= median_global_wasp) / len(WASP[i]), 3), 0.05))
    else:
        dH.append(0.05)


# https://agupubs.onlinelibrary.wiley.com/doi/pdf/10.1029/2004GL020901 - WASP Indicator description

output['wasp_raw_mean'] = [np.nan_to_num(np.nanmean(x), nan=0) for x in WASP]
output['wasp_raw_q25'] = [np.nan_to_num(np.nanquantile(x, q=0.25), nan=0) for x in WASP]
output['wasp_raw_median'] = [np.nan_to_num(np.nanmedian(x), nan=0) for x in WASP]
output['wasp_raw_q75'] = [np.nan_to_num(np.nanquantile(x, q=0.75), nan=0) for x in WASP]
output['wasp_raw_count'] = [x.shape[0] for x in WASP]

output['hazard_raw'] = dH
print('>>>>> Drought hazard is completed.')

output.to_csv(os.path.join(workflow_folder, name_output_folder, f'droughthazard_{ccode}_{pattern}.csv'),\
              index = False)
print('>>>>> Drought hazard indices were saved.')
```

```myst-ansi
>>>>> Drought hazard is completed.
>>>>> Drought hazard indices were saved.
```

## Conclusions

The above workflow calculates the drought hazard (dH) index that can be used as an input to calculate drought risk in the workflow described in the [risk assessment notebook](https://handbook.climaax.eu/notebooks/workflows/DROUGHTS/01_relative_drought/Risk_assessment_RELATIVE_DROUGHT.html).

Users can use the WASP raw values as a measure of absolute drought hazard for the selected regions. Comparing WASP values of different NUTS3 regions of the selected country will help users understand how drought hazard might change in the future. Examples on how to do this can be found in the visualization workflow.

## Contributors

The workflow has beend developed by [Silvia Artuso](https://iiasa.ac.at/staff/silvia-artuso) and [Dor Fridman](https://iiasa.ac.at/staff/dor-fridman) from [IIASA’s Water Security Research Group](https://iiasa.ac.at/programs/biodiversity-and-natural-resources-bnr/water-security), and supported by [Michaela Bachmann](https://iiasa.ac.at/staff/michaela-bachmann) from [IIASA’s Systemic Risk and Reslience Research Group](https://iiasa.ac.at/programs/advancing-systems-analysis-asa/systemic-risk-and-resilience).

## References

\[1\] Carrão, H., Naumann, G., & Barbosa, P. (2016). Mapping global patterns of drought risk: An empirical framework based on sub-national estimates of hazard, exposure and vulnerability. _Global Environmental Change_, 39, 108-124.
