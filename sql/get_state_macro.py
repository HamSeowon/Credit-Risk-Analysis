# Author: Seowon Selene Ham
# Downloads two public data sets that show how hard each state was hit by a shock:
#   hpi     FHFA all-transactions house price index (not seasonally adjusted)
#   unrate  unemployment rate in percent, average of the quarter's months (BLS, through FRED)
# Writes one row per state and quarter to results/analysis/state_macro.csv. No API key is needed.
# The CSV is already in the repository, so this only has to be run to refresh it.
# Run from the project root: python sql/get_state_macro.py
import io
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

HPI_URL = "https://www.fhfa.gov/hpi/download/quarterly_datasets/hpi_at_state.csv"
UR_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}UR"


def download(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return io.StringIO(r.read().decode())


def unemployment(state):
    d = pd.read_csv(download(UR_URL.format(state)), na_values=".")
    d.columns = ["date", "unrate"]
    date = pd.to_datetime(d["date"])
    d = d.assign(state=state, year=date.dt.year, quarter=date.dt.quarter)
    return d.groupby(["state", "year", "quarter"], as_index=False)["unrate"].mean()


hpi = pd.read_csv(download(HPI_URL), header=None, names=["state", "year", "quarter", "hpi"], na_values="-")
hpi = hpi[hpi["year"] >= 2005]
states = sorted(hpi["state"].unique())

# A few downloads at a time, to go easy on the server.
with ThreadPoolExecutor(6) as pool:
    unrate = pd.concat(pool.map(unemployment, states))

macro = hpi.merge(unrate, on=["state", "year", "quarter"], how="left").sort_values(["state", "year", "quarter"])
assert len(states) == 51 and macro["hpi"].notna().all()     # 50 states and DC
macro.round(2).to_csv("results/analysis/state_macro.csv", index=False)
print(len(macro), "rows,", len(states), "states, missing unemployment:", int(macro["unrate"].isna().sum()))
