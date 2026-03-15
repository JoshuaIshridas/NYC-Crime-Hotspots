# Configuration knobs for quick experimentation

# NYC Open Data endpoints (CSV exports with SoQL queries)
# Historic complaints: https://data.cityofnewyork.us/Public-Safety/NYPD-Complaint-Data-Historic/qgea-i56i
# Current YTD:        https://data.cityofnewyork.us/Public-Safety/NYPD-Complaint-Data-Current-Year-To-Date/5uac-w243

HISTORIC_BASE = "https://data.cityofnewyork.us/resource/qgea-i56i.csv"
CURRENT_BASE = "https://data.cityofnewyork.us/resource/5uac-w243.csv"

# Precinct polygons (GeoJSON)
# NYC Police Precincts (GIS) - commonly mirrored on city GIS portals or GitHub.
# You may replace with a local path if needed.
PRECINCT_GEOJSON_URL = "https://data.cityofnewyork.us/api/geospatial/kmep-waad?method=export&type=GeoJSON"
# Columns we need from NYPD complaints
COLUMNS = [
    "cmplnt_fr_dt",   # complaint date (string)
    "law_cat_cd",     # felony/misdemeanor/violation
    "ofns_desc",      # offense description
    "pd_desc",        # PD description
    "boro_nm",        # borough
    "addr_pct_cd",    # precinct code
    "latitude",
    "longitude"
]

# Default app parameters
DEFAULT_CRIME_TYPES = [
    "ROBBERY", "BURGLARY", "GRAND LARCENY", "FELONY ASSAULT", "GRAND LARCENY OF MOTOR VEHICLE"
]

# How many months of history to pull for a quick baseline
HISTORY_MONTHS = 24  # 2 years
ROLLING_WINDOW = 3   # 3-month rolling average for prediction