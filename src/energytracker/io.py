"""Dataset registry.

Store locations are deliberately unset. Confirm each one against its catalog
page, check the licence, and fill in `url` before first use. Candidates found
while scoping (not yet verified by opening them):

- ECMWF IFS ENS and AIFS ENS, NOAA GEFS as Icechunk: https://dynamical.org/catalog/
- ECMWF IFS ENS (Brightband) and ERA5: https://app.earthmover.io/marketplace
- NOAA REFS (GRIB2): s3://noaa-rrfs-ops-pds
- Weekly storage: EIA open data API (needs a free key in EIA_API_KEY)

Open questions to settle per dataset: archive start, init cycles per day,
whether 500 hPa heights are available per member, and update latency.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Dataset:
    key: str
    kind: str            # "physics" or "ai" or "reanalysis"
    members: int | None
    url: str | None = None
    notes: str = ""


REGISTRY = {
    "ifs_ens": Dataset("ifs_ens", "physics", 51),
    "aifs_ens": Dataset("aifs_ens", "ai", 51, notes="Operational since 2025-07-01, so history is short."),
    "gefs": Dataset("gefs", "physics", 31),
    "era5": Dataset("era5", "reanalysis", None, notes="Free tier lags; use stations for recent verification."),
}


def open_store(key: str):
    """Open a dataset lazily with xarray. Needs the `data` extra installed."""
    ds = REGISTRY[key]
    if not ds.url:
        raise RuntimeError(
            f"No location set for '{key}'. Confirm it against the catalog and set REGISTRY['{key}'].url."
        )
    import xarray as xr

    return xr.open_zarr(ds.url, chunks={})
