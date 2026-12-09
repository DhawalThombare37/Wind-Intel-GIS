import os
import requests
import rasterio
import numpy as np

from dotenv import load_dotenv
from rasterio.warp import (
    calculate_default_transform,
    reproject,
    Resampling,
)
from rasterio.crs import CRS
from pyproj import Transformer


load_dotenv()

API_KEY = os.getenv("OPENTOPOGRAPHY_API_KEY")

OPENTOPOGRAPHY_URL = (
    "https://portal.opentopography.org/API/globaldem"
)


def get_utm_crs(longitude, latitude):
    """
    Automatically determine the appropriate UTM CRS
    from the supplied WGS84 coordinate.
    """

    utm_zone = int((longitude + 180) / 6) + 1

    if latitude >= 0:
        epsg_code = 32600 + utm_zone
    else:
        epsg_code = 32700 + utm_zone

    return CRS.from_epsg(epsg_code)


def get_terrain(lat, lon):
    """
    Get elevation and slope for a location using
    OpenTopography COP30 DEM.

    This function is state-independent and can be used
    for Maharashtra, Karnataka, or any other supported
    location.
    """

    if API_KEY is None:
        raise Exception(
            "OPENTOPOGRAPHY_API_KEY is not configured."
        )

    offset = 0.02

    params = {
        "demtype": "COP30",
        "south": lat - offset,
        "north": lat + offset,
        "west": lon - offset,
        "east": lon + offset,
        "outputFormat": "GTiff",
        "API_Key": API_KEY,
    }

    response = requests.get(
        OPENTOPOGRAPHY_URL,
        params=params,
        timeout=30,
    )

    if response.status_code != 200:
        raise Exception(
            f"OpenTopography error: {response.status_code} "
            f"{response.text[:300]}"
        )

    os.makedirs(
        "data/raw/terrain",
        exist_ok=True,
    )

    output_file = "data/raw/terrain/site_dem.tif"

    with open(output_file, "wb") as file:
        file.write(response.content)

    with rasterio.open(output_file) as src:

        # --------------------------------------------------
        # Select UTM CRS automatically from location
        # --------------------------------------------------

        target_crs = get_utm_crs(
            longitude=lon,
            latitude=lat,
        )

        transform, width, height = (
            calculate_default_transform(
                src.crs,
                target_crs,
                src.width,
                src.height,
                *src.bounds,
            )
        )

        elevation_data = np.empty(
            (height, width),
            dtype=np.float32,
        )

        reproject(
            source=rasterio.band(src, 1),
            destination=elevation_data,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=transform,
            dst_crs=target_crs,
            resampling=Resampling.bilinear,
        )

        # --------------------------------------------------
        # Convert requested WGS84 location into UTM
        # --------------------------------------------------

        transformer = Transformer.from_crs(
            "EPSG:4326",
            target_crs,
            always_xy=True,
        )

        x, y = transformer.transform(
            lon,
            lat,
        )

        # --------------------------------------------------
        # Find corresponding raster cell
        # --------------------------------------------------

        col = int(
            (x - transform.c) / transform.a
        )

        row = int(
            (y - transform.f) / transform.e
        )

        # --------------------------------------------------
        # Validate raster coordinates
        # --------------------------------------------------

        if (
            row < 0
            or row >= elevation_data.shape[0]
            or col < 0
            or col >= elevation_data.shape[1]
        ):
            raise Exception(
                "Requested coordinate falls outside "
                "the downloaded DEM."
            )

        elevation = float(
            elevation_data[row, col]
        )

        # --------------------------------------------------
        # Calculate slope in degrees
        # --------------------------------------------------

        pixel_size_x = abs(transform.a)
        pixel_size_y = abs(transform.e)

        dy, dx = np.gradient(
            elevation_data,
            pixel_size_y,
            pixel_size_x,
        )

        slope = np.degrees(
            np.arctan(
                np.sqrt(
                    dx ** 2 + dy ** 2
                )
            )
        )

        site_slope = float(
            slope[row, col]
        )

    return {
        "elevation_m": elevation,
        "slope_deg": site_slope,
    }


# ----------------------------------------------------------
# Local testing
# ----------------------------------------------------------

if __name__ == "__main__":

    # Example: Bengaluru, Karnataka
    latitude = 12.9716
    longitude = 77.5946

    terrain = get_terrain(
        latitude,
        longitude,
    )

    print("Terrain Analysis")
    print("----------------------")
    print(f"Latitude: {latitude}")
    print(f"Longitude: {longitude}")
    print(
        f"Elevation: "
        f"{terrain['elevation_m']:.2f} m"
    )
    print(
        f"Slope: "
        f"{terrain['slope_deg']:.2f}°"
    )