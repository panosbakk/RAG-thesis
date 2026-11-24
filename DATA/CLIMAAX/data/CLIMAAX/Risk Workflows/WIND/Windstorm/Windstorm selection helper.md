---
source: "CLIMAAX Handbook"
collection: "Risk Workflows"
category: "WIND"
workflow: "Windstorm"
hierarchy: ["WIND","Windstorm","Windstorm selection helper"]
level: 3
title: "Windstorm selection helper"
url: "https://handbook.climaax.eu/notebooks/workflows/STORMS/01_windstorm/Selection_helper_STORMS.html"
scraped_at: "2026-11-18T12:08:41.147Z"
code_included: true
---

# Windstorm selection helper

-   A workflow from the CLIMAAX [Handbook](https://handbook.climaax.eu/) and [STORMS](https://github.com/CLIMAAX/STORMS) GitHub repository.
    
-   See our [how to use risk workflows](https://handbook.climaax.eu/notebooks/workflows_how_to.html) page for information on how to run this notebook.
    

This notebook supports the [Hazard assessment for windstorms](https://handbook.climaax.eu/notebooks/workflows/STORMS/01_windstorm/Hazard_assessment_STORMS.html): select storms based on proximity to a location of interest from a storm track database on CDS: [Windstorm tracks and footprints derived from reanalysis over Europe between 1940 to present](https://doi.org/10.24381/bf1f06a9) .

```python
import pathlib
import io
import zipfile

import cdsapi
import cartopy.crs as ccrs
import matplotlib.pyplot as plt
import earthkit.geo
import numpy as np
import pandas as pd
```

## Preparation

Define the download folder:

```python
data_dir = pathlib.Path("./STORM_event_raster")
data_dir.mkdir(parents=True, exist_ok=True)

# Where to download storm track dataset:
tracks_zip = data_dir / "windstorm_tracks_cds.zip"
```

## Step 1: Download storm track data

Retrieve the windstorm tracks from CDS. See the [CDS user guide](https://cds.climate.copernicus.eu/user-guide) for more information on data access. Skip this step if the file is already available at the location specified in `tracks_zip`.

```python
URL = "https://cds.climate.copernicus.eu/api"
KEY = None  # put your key if required

client = cdsapi.Client(url=URL, key=KEY)

tracks_zip = client.retrieve("sis-european-wind-storm-reanalysis", {
    "product": "windstorm_track",
    "variable": "all",
    "tracking_algorithm": ["hodges", "tempestextremes"],
    "event_aggregation": "all_events"
}).download(tracks_zip)
```

## Step 2: Read storm track data

There are two tracking algorithms used to define events in the database. Both report the position of the storm as the locaiton of a mean sea level pressure minimum, but they differ in how they search for the minimum:

-   `"hodges"`: identify 850 hPa relative vorticity maximum, then find mean sea level pressure minimum within a 5° radius. Captures more small-scale processes and therefore detects more events.
    
-   `"tempest_extremes"`: identify directly by mean sea level pressure minimum.
    

More information about the tracking algorithms can be found in the dataset’s [product user guide](https://confluence.ecmwf.int/display/CKB/Windstorm+tracks+and+footprints+derived+from+reanalysis+over+Europe+between+1940+to+present%3A+Product+User+Guide#WindstormtracksandfootprintsderivedfromreanalysisoverEuropebetween1940topresent:ProductUserGuide-Trackingalgorithms).

```python
tracking_algorithm = "hodges"
```

Read the table of storms for the selected tracking algorithm from the downloaded database:

```python
def select_by_prefix(xs, prefix):
    for x in xs:
        if x.startswith(prefix):
            return x
    raise ValueError(f"No file found for prefix '{prefix}'")


with zipfile.ZipFile(tracks_zip) as archive:
    tracks_file = select_by_prefix(archive.namelist(), f"storm_track-{tracking_algorithm}-")
    with archive.open(tracks_file, "r") as f:
        storms = pd.read_csv(
            io.TextIOWrapper(f),
            index_col=["id", "time"],
            parse_dates=["time"]
        ).sort_index()
```

Preview of the table:

```python
storms.head()
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th></th><th>latitude</th><th>longitude</th><th>fg10</th><th>lsm</th><th>msl</th><th>algorithm</th></tr><tr><th>id</th><th>time</th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th rowspan="5" valign="top">1</th><th>1940-02-22 00:00:00</th><td>63.25</td><td>-24.00</td><td>10.452867</td><td>0.0</td><td>98962.875</td><td>hodges</td></tr><tr><th>1940-02-22 06:00:00</th><td>63.50</td><td>-25.00</td><td>12.599429</td><td>0.0</td><td>98905.190</td><td>hodges</td></tr><tr><th>1940-02-22 12:00:00</th><td>62.75</td><td>-11.25</td><td>5.919555</td><td>0.0</td><td>98809.125</td><td>hodges</td></tr><tr><th>1940-02-22 18:00:00</th><td>63.00</td><td>-12.00</td><td>7.741296</td><td>0.0</td><td>98755.560</td><td>hodges</td></tr><tr><th>1940-02-23 00:00:00</th><td>62.75</td><td>-12.25</td><td>4.190840</td><td>0.0</td><td>98655.310</td><td>hodges</td></tr></tbody></table>

Tip

You can explore the database here or filter it before continuing. For example, you can select only storms that occurred after 2010 with:

```python
storms = storms.loc[storms.index.get_level_values("time") > pd.to_datetime("2010-01-01")]
```

## Step 3: Order storms by distance to location

Define the coordinates of your location of interest (`lat`, `lon`):

```python
lat = 52.012  # °N
lon =  4.359  # °E
```

Reorder the list of storms such that the geographically closest storms are at the top:

```python
def minimum_distance(track):
    """Shortest distance between the storm track and the location of interest"""
    dist = earthkit.geo.distance.haversine_distance(
        [lat, lon],
        [track.loc[:,"latitude"], track.loc[:,"longitude"]]
    )
    return np.nanmin(dist)

# Add minimum distance of each storm track to the location of interest
# to the table, then sort the table so the closest storms are at the top
sorted_storms = (
    storms
    .join(
        storms
        .groupby("id")
        .apply(minimum_distance)
        .rename("min_distance")
    )
    .sort_values("min_distance")
)
```

Caveat

The strength of the storm along the track is not taken into account in the `minimum_distance` function implemented here, only the geographical distance between the chosen location and the storm center at its closest point.

```python
sorted_storm_ids = list(sorted_storms.groupby("id", sort=False).groups.keys())

# The IDs of the ten closest storms
sorted_storm_ids[:10]
```

```myst-ansi
[358, 288, 1616, 426, 1366, 1526, 1367, 1484, 1549, 684]
```

## Step 4: Visualize tracks of closest storms

Display the tracks of the closest storms on a map together with the chosen location:

```python
fig, ax = plt.subplots(1, 1, figsize=(8, 5), subplot_kw={
    "projection": ccrs.LambertConformal(central_longitude=0)
})
plate = ccrs.PlateCarree()

# Marker for the location of interest
ax.scatter(x=[lon], y=[lat], marker="*", c="black", s=250, zorder=10, transform=plate)

marker_x = []
marker_y = []
marker_c = []

# Number of storms to show
n = 3

for storm_id in sorted_storm_ids[:n]:
    storm_track = storms.loc[storm_id].sort_index()
    x = storm_track.loc[:,"longitude"].values
    y = storm_track.loc[:,"latitude"].values
    # Line for the track
    ax.plot(x, y, label=f"Storm ID {storm_id}", zorder=4, transform=plate)
    # Collect track information so storm strength markers can be plotted together
    # with a consistent colorscale
    marker_x.extend(x)
    marker_y.extend(y)
    marker_c.extend(storm_track.loc[:,"msl"] / 100)  # hPa
    n = n - 1
    if n == 0:
        break

# Markers indicating the value of reference variable to represent storm strength
sc = ax.scatter(x=marker_x, y=marker_y, c=marker_c, marker="o", edgecolor="k", cmap="Greys_r", zorder=5, transform=plate)

fig.colorbar(sc, label="storm center mean sea level pressure [hPa]")
ax.legend()

ax.set_extent([-60, 40, 30, 75], crs=plate)
ax.coastlines(alpha=0.5)
ax.gridlines()

fig.tight_layout()
```

![../../../../\_images/54a04d5a06d6be5a57994d3f33ebe15530318feb518928d8feddbbcb25791d26.png](https://handbook.climaax.eu/_images/54a04d5a06d6be5a57994d3f33ebe15530318feb518928d8feddbbcb25791d26.png)

Lower values of mean sea level pressure generally indicate a stronger storm.

## Step 5: Find the corresponding storm(s) on CDS

To download the gridded storm footprint for a storm from the tracks database, the date under which the data has been filed on CDS must be found. It is _usually_ the date at which the storm is first tracked.

```python
storm_id = 358

storms.loc[storm_id]  # enter a storm ID to see the data for the corresponding track
```

<table border="1" class="dataframe"><thead><tr style="text-align: right;"><th></th><th>latitude</th><th>longitude</th><th>fg10</th><th>lsm</th><th>msl</th><th>algorithm</th></tr><tr><th>time</th><th></th><th></th><th></th><th></th><th></th><th></th></tr></thead><tbody><tr><th>1958-12-09 12:00:00</th><td>53.25</td><td>-36.00</td><td>16.655293</td><td>0.000000</td><td>98054.375</td><td>hodges</td></tr><tr><th>1958-12-09 18:00:00</th><td>54.75</td><td>-31.75</td><td>17.521915</td><td>0.000000</td><td>97930.000</td><td>hodges</td></tr><tr><th>1958-12-10 00:00:00</th><td>55.50</td><td>-27.75</td><td>14.142773</td><td>0.000000</td><td>97696.625</td><td>hodges</td></tr><tr><th>1958-12-10 06:00:00</th><td>55.75</td><td>-24.25</td><td>13.544517</td><td>0.000000</td><td>97608.560</td><td>hodges</td></tr><tr><th>1958-12-10 12:00:00</th><td>55.00</td><td>-20.50</td><td>11.378557</td><td>0.000000</td><td>97627.625</td><td>hodges</td></tr><tr><th>1958-12-10 18:00:00</th><td>54.00</td><td>-16.25</td><td>9.302895</td><td>0.000000</td><td>97836.560</td><td>hodges</td></tr><tr><th>1958-12-11 00:00:00</th><td>54.25</td><td>-4.50</td><td>9.535096</td><td>0.207638</td><td>98216.875</td><td>hodges</td></tr><tr><th>1958-12-11 06:00:00</th><td>53.25</td><td>0.50</td><td>11.224004</td><td>0.167126</td><td>98017.190</td><td>hodges</td></tr><tr><th>1958-12-11 12:00:00</th><td>52.50</td><td>4.00</td><td>11.516340</td><td>0.000000</td><td>98184.375</td><td>hodges</td></tr><tr><th>1958-12-11 18:00:00</th><td>52.00</td><td>4.25</td><td>8.077083</td><td>0.636478</td><td>98628.940</td><td>hodges</td></tr></tbody></table>

Use the [data selection interface](https://cds.climate.copernicus.eu/datasets/sis-european-wind-storm-reanalysis?tab=download) on the CDS website to configure the request interactively or try the configuration generated by the next cell directly in the [Hazard assessment for windstorms](https://handbook.climaax.eu/notebooks/workflows/STORMS/01_windstorm/Hazard_assessment_STORMS.html).

```python
date = storms.loc[storm_id].index.min()

print(f"""
year = '{date.year}'
month = '{date.month:0>2}'
day = '{date.day:0>2}'
""")
```

```myst-ansi
year = '1958'
month = '12'
day = '09'
```

Important

When loading the downloaded storm footprint, confirm that the `track_id` in the dataset is the same as your expected storm ID. If not, use the interactive request page on CDS to find data from nearby dates and try these as well.
