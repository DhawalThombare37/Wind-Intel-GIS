from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import geopandas as gpd
from shapely.geometry import Point
import rasterio
import glob


# ============================================================
# COMMON / EXISTING MODULES
# ============================================================

from backend.terrain import get_terrain

from backend.constraints import (
    check_protected_area
)

from backend.forest import (
    check_forest
)

from backend.water import (
    check_waterbody
)

from backend.river import (
    check_river as check_maharashtra_river
)

from backend.airport import (
    check_airport as check_maharashtra_airport
)

from backend.railway import (
    check_railway as check_maharashtra_railway
)

from backend.highway import (
    check_highway as check_maharashtra_highway
)


# ============================================================
# KARNATAKA MODULES
# ============================================================

from backend.karnataka_airport import (
    check_airport as check_karnataka_airport
)

from backend.karnataka_forest import (
    check_karnataka_forest
)

from backend.karnataka_highway import (
    check_karnataka_highway
)

from backend.karnataka_railway import (
    check_karnataka_railway
)

from backend.karnataka_river import (
    check_river as check_karnataka_river
)

from backend.karnataka_water import (
    check_karnataka_water
)


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="WindIntel GIS",
    description=(
        "Wind site screening API for Maharashtra and Karnataka. "
        "Provides terrain, wind, land-cover and environmental/"
        "infrastructure constraint screening."
    ),
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://wind-intel-gis-1.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# LOAD ADMINISTRATIVE GIS DATA
# ============================================================

states = gpd.read_file(
    "data/processed/Indian_States.geojson"
)

districts = gpd.read_file(
    "data/processed/india-districts.geojson"
)


# ============================================================
# LOAD WIND RASTER
# ============================================================

wind_raster = rasterio.open(
    "data/raw/wind/IND_wind-speed_100m.tif"
)


# ============================================================
# LOAD LAND-COVER RASTERS
# ============================================================

LAND_RASTERS = {}

for file_path in glob.glob(
    "data/raw/land/*.tif"
):

    try:

        LAND_RASTERS[file_path] = rasterio.open(
            file_path
        )

        print(
            f"Loaded land raster: {file_path}"
        )

    except Exception as error:

        print(
            f"Could not load land raster "
            f"{file_path}: {error}"
        )


# ============================================================
# ESA WORLDCOVER CLASS NAMES
# ============================================================

LAND_COVER_CLASSES = {

    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow / ice",
    80: "Permanent water",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss / lichen"
}


# ============================================================
# REQUEST MODEL
# ============================================================

class LocationRequest(BaseModel):

    latitude: float = Field(
        ...,
        ge=-90,
        le=90,
        description="Latitude in decimal degrees"
    )

    longitude: float = Field(
        ...,
        ge=-180,
        le=180,
        description="Longitude in decimal degrees"
    )


# ============================================================
# HOME
# ============================================================

@app.get("/")
def home():

    return {

        "message": "WindIntel GIS backend is running",

        "status": "success",

        "supported_states": [
            "Maharashtra",
            "Karnataka"
        ]
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    return {

        "status": "healthy",

        "supported_states": [
            "Maharashtra",
            "Karnataka"
        ]
    }


# ============================================================
# HELPER:
# GET STATE NAME
# ============================================================

def get_state_name(
    point: Point
):

    try:

        matching_state = states[
            states.geometry.covers(point)
        ]

        if not matching_state.empty:

            return str(
                matching_state.iloc[0]["NAME_1"]
            ).strip()

    except Exception as error:

        print(
            "State analysis error:",
            error
        )

    return None


# ============================================================
# HELPER:
# GET DISTRICT NAME
# ============================================================

def get_district_name(
    point: Point
):

    try:

        matching_district = districts[
            districts.geometry.covers(point)
        ]

        if not matching_district.empty:

            return str(
                matching_district.iloc[0]["district"]
            ).strip()

    except Exception as error:

        print(
            "District analysis error:",
            error
        )

    return None


# ============================================================
# HELPER:
# UNKNOWN CONSTRAINT RESULT
# ============================================================

def unknown_constraint(
    source: str,
    message: str,
    extra_fields: dict | None = None
):

    result = {

        "status": "unknown",

        "severity": "YELLOW",

        "source": source,

        "message": message,

        "verification_required": True
    }

    if extra_fields:

        result.update(
            extra_fields
        )

    return result


# ============================================================
# HELPER:
# MAHARASHTRA FOREST FALLBACK
# ============================================================

def maharashtra_forest_fallback():

    return unknown_constraint(

        "Maharashtra Forest Department / MRSAC",

        "Forest analysis could not be completed.",

        {

            "forest_type": None,
            "district": None,
            "circle": None,
            "division": None,
            "range": None,
            "round": None,
            "beat": None,
            "compartment_no": None,
            "category": None,
            "area_ha": None
        }
    )


# ============================================================
# HELPER:
# KARNATAKA FOREST FALLBACK
# ============================================================

def karnataka_forest_fallback():

    return unknown_constraint(

        "Karnataka KGIS KFDC ForestClass",

        "Karnataka forest analysis could not be completed.",

        {

            "forest_class": None,
            "kgis_code": None,
            "kgis_beat_id": None
        }
    )


# ============================================================
# HELPER:
# MAHARASHTRA WATER FALLBACK
# ============================================================

def maharashtra_water_fallback():

    return unknown_constraint(

        "MRSAC Smart Village Waterbody",

        "Waterbody analysis could not be completed.",

        {

            "waterbody_code": None,
            "waterbody_name": None,
            "waterbody_type": None,
            "water_quality": None,
            "project_name": None
        }
    )


# ============================================================
# HELPER:
# KARNATAKA WATER FALLBACK
# ============================================================

def karnataka_water_fallback():

    return unknown_constraint(

        "Karnataka KGIS Tank Master",

        "Karnataka waterbody analysis could not be completed.",

        {

            "tank_name": None,
            "tank_id": None,
            "unique_tank_id": None,
            "category": None
        }
    )


# ============================================================
# HELPER:
# MAHARASHTRA RIVER FALLBACK
# ============================================================

def maharashtra_river_fallback():

    return unknown_constraint(

        "MRSAC Smart Village River",

        "River analysis could not be completed.",

        {

            "river_code": None,
            "river_name": None,
            "remark": None
        }
    )


# ============================================================
# HELPER:
# KARNATAKA RIVER FALLBACK
# ============================================================

def karnataka_river_fallback():

    return unknown_constraint(

        "Karnataka KGIS State Basemap River",

        "Karnataka river analysis could not be completed.",

        {

            "river_name": None,
            "lulc_code": None,
            "lulc_description": None,
            "kgis_lulc_id": None,
            "remarks": None
        }
    )


# ============================================================
# HELPER:
# MAHARASHTRA AIRPORT FALLBACK
# ============================================================

def maharashtra_airport_fallback():

    return unknown_constraint(

        "MRSAC Smart Village Airport",

        "Airport analysis could not be completed.",

        {

            "distance_m": None,
            "name": None,
            "village_name": None,
            "district_code": None,
            "taluka_code": None
        }
    )


# ============================================================
# HELPER:
# KARNATAKA AIRPORT FALLBACK
# ============================================================

def karnataka_airport_fallback():

    return unknown_constraint(

        "Karnataka KGIS State Basemap Airport",

        "Karnataka airport analysis could not be completed.",

        {

            "distance_m": None,
            "name": None,
            "village_id": None,
            "district_code": None,
            "taluka_code": None,
            "airport_id": None,
            "kgis_code": None
        }
    )


# ============================================================
# HELPER:
# MAHARASHTRA RAILWAY FALLBACK
# ============================================================

def maharashtra_railway_fallback():

    return unknown_constraint(

        "MRSAC Smart Village Railway",

        "Railway analysis could not be completed.",

        {

            "distance_m": None,
            "rail_code": None,
            "rail_type": None,
            "rail_detail": None,
            "detail": None,
            "village_name": None,
            "length_km": None
        }
    )


# ============================================================
# HELPER:
# KARNATAKA RAILWAY FALLBACK
# ============================================================

def karnataka_railway_fallback():

    return unknown_constraint(

        "Karnataka KGIS Railway",

        "Karnataka railway analysis could not be completed.",

        {

            "railway_type": None,
            "track_type": None,
            "railway_code": None,
            "length_km": None
        }
    )


# ============================================================
# HELPER:
# MAHARASHTRA HIGHWAY FALLBACK
# ============================================================

def maharashtra_highway_fallback():

    return unknown_constraint(

        "MRSAC GatiShakti National Highway",

        "National Highway analysis could not be completed.",

        {

            "distance_m": None,
            "district": None,
            "taluka": None,
            "nh_validation": None,
            "road_type": None,
            "length": None
        }
    )


# ============================================================
# HELPER:
# KARNATAKA HIGHWAY FALLBACK
# ============================================================

def karnataka_highway_fallback():

    return unknown_constraint(

        "Karnataka KGIS National Highway",

        "Karnataka highway analysis could not be completed.",

        {

            "highway": None,
            "road_details": None,
            "row": None,
            "maintained_by": None,
            "road_id": None,
            "road_unique_id": None
        }
    )


def calculate_screening_decision(constraints):
    """
    Generate an overall prototype screening decision.

    RED    -> HIGH RISK
    YELLOW -> REVIEW REQUIRED
    GREEN  -> NO MAJOR SCREENING CONSTRAINT

    UNKNOWN/ERROR results are treated as REVIEW REQUIRED.
    """

    red_constraints = []
    yellow_constraints = []
    unknown_constraints = []

    for name, result in constraints.items():

        if not isinstance(result, dict):
            continue

        severity = str(
            result.get("severity", "")
        ).upper()

        status = str(
            result.get("status", "")
        ).lower()

        if severity == "RED":

            red_constraints.append(name)

        elif (
            severity == "YELLOW"
            or status in ("unknown", "error")
        ):

            yellow_constraints.append(name)

            if status in ("unknown", "error"):
                unknown_constraints.append(name)

    # --------------------------------------------------------
    # RED
    # --------------------------------------------------------

    if red_constraints:

        return {

            "status": "high_risk",

            "severity": "RED",

            "message": (
                "One or more mapped constraints "
                "intersect the candidate location."
            ),

            "red_constraints":
                red_constraints,

            "yellow_constraints":
                yellow_constraints,

            "unknown_constraints":
                unknown_constraints,

            "verification_required": True
        }

    # --------------------------------------------------------
    # YELLOW / UNKNOWN
    # --------------------------------------------------------

    if yellow_constraints:

        return {

            "status": "review_required",

            "severity": "YELLOW",

            "message": (
                "One or more mapped constraints "
                "were detected nearby or could not "
                "be fully evaluated. Further verification "
                "is required."
            ),

            "red_constraints":
                red_constraints,

            "yellow_constraints":
                yellow_constraints,

            "unknown_constraints":
                unknown_constraints,

            "verification_required": True
        }

    # --------------------------------------------------------
    # ALL GREEN
    # --------------------------------------------------------

    return {

        "status": "no_major_constraint",

        "severity": "GREEN",

        "message": (
            "No major mapped screening constraint "
            "was detected within the prototype "
            "screening criteria."
        ),

        "red_constraints":
            [],

        "yellow_constraints":
            [],

        "unknown_constraints":
            [],

        "verification_required": True
    }

# ============================================================
# ANALYZE LOCATION
# ============================================================



@app.post("/analyze-location")
def analyze_location(
    location: LocationRequest
):

    latitude = location.latitude
    longitude = location.longitude

    point = Point(
        longitude,
        latitude
    )


    # ========================================================
    # STATE
    # ========================================================

    state_name = get_state_name(
        point
    )


    # ========================================================
    # DISTRICT
    # ========================================================

    district_name = get_district_name(
        point
    )


    # ========================================================
    # NORMALIZE STATE
    # ========================================================

    normalized_state = ""

    if state_name:

        normalized_state = (
            str(state_name)
            .strip()
            .lower()
        )


    is_karnataka = (
        normalized_state == "karnataka"
    )

    is_maharashtra = (
        normalized_state == "maharashtra"
    )


    # ========================================================
    # UNSUPPORTED STATE
    #
    # IMPORTANT:
    # Never silently run Maharashtra logic for another state.
    # ========================================================

    if not is_karnataka and not is_maharashtra:

        return {

            "status": "unsupported_state",

            "location": {

                "latitude": latitude,
                "longitude": longitude
            },

            "administrative": {

                "state": state_name,
                "district": district_name
            },

            "message": (
                "Detailed site screening is currently "
                "available for Maharashtra and Karnataka only."
            ),

            "supported_states": [

                "Maharashtra",
                "Karnataka"
            ],

            "verification_required": True
        }


    # ========================================================
    # WIND SPEED
    # ========================================================

    wind_speed = None

    try:

        point_gdf = gpd.GeoDataFrame(
            geometry=[point],
            crs="EPSG:4326"
        )

        point_in_raster_crs = (
            point_gdf
            .to_crs(wind_raster.crs)
            .geometry
            .iloc[0]
        )

        values = list(
            wind_raster.sample(
                [
                    (
                        point_in_raster_crs.x,
                        point_in_raster_crs.y
                    )
                ]
            )
        )

        if values:

            value = values[0][0]

            if (
                wind_raster.nodata is not None
                and value == wind_raster.nodata
            ):

                wind_speed = None

            else:

                wind_speed = float(
                    value
                )

    except Exception as error:

        print(
            "Wind analysis error:",
            error
        )


    # ========================================================
    # TERRAIN
    # ========================================================

    terrain = None

    try:

        terrain = get_terrain(
            latitude,
            longitude
        )

    except Exception as error:

        print(
            "Terrain analysis error:",
            error
        )

        terrain = {

            "elevation_m": None,
            "slope_deg": None
        }


    # ========================================================
    # LAND COVER
    # ========================================================

    land_class_code = None
    land_class_name = None
    land_source = None

    try:

        point_gdf = gpd.GeoDataFrame(
            geometry=[point],
            crs="EPSG:4326"
        )

        for file_path, raster in LAND_RASTERS.items():

            point_in_raster_crs = (
                point_gdf
                .to_crs(raster.crs)
                .geometry
                .iloc[0]
            )

            x = point_in_raster_crs.x
            y = point_in_raster_crs.y

            bounds = raster.bounds

            if not (
                bounds.left <= x <= bounds.right
                and
                bounds.bottom <= y <= bounds.top
            ):

                continue

            row, col = raster.index(
                x,
                y
            )

            if (
                row < 0
                or
                row >= raster.height
                or
                col < 0
                or
                col >= raster.width
            ):

                continue

            value = next(
                raster.sample([(x, y)])
            )[0]

            if (
                raster.nodata is not None
                and
                value == raster.nodata
            ):

                continue

            land_class_code = int(
                value
            )

            land_class_name = (
                LAND_COVER_CLASSES.get(
                    land_class_code,
                    "Unknown"
                )
            )

            land_source = (
                "ESA WorldCover 2021"
            )

            break

    except Exception as error:

        print(
            "Land-cover analysis error:",
            error
        )


    # ========================================================
    # PROTECTED AREA
    #
    # COMMON FOR CURRENT MVP
    # ========================================================

    try:

        protected_area = (
            check_protected_area(
                latitude,
                longitude
            )
        )

    except Exception as error:

        print(
            "Protected-area analysis error:",
            error
        )

        protected_area = unknown_constraint(

            "Protected-area dataset",

            "Protected-area analysis could not be completed.",

            {

                "name": None,
                "type": None,
                "distance_m": None
            }
        )


    # ========================================================
    # FOREST
    # ========================================================

    if is_karnataka:

        try:

            forest = check_karnataka_forest(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Karnataka forest analysis error:",
                error
            )

            forest = karnataka_forest_fallback()

    else:

        try:

            forest = check_forest(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Forest analysis error:",
                error
            )

            forest = maharashtra_forest_fallback()


    # ========================================================
    # WATERBODY
    # ========================================================

    if is_karnataka:

        try:

            waterbody = check_karnataka_water(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Karnataka waterbody analysis error:",
                error
            )

            waterbody = karnataka_water_fallback()

    else:

        try:

            waterbody = check_waterbody(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Waterbody analysis error:",
                error
            )

            waterbody = maharashtra_water_fallback()


    # ========================================================
    # RIVER
    # ========================================================

    if is_karnataka:

        try:

            river = check_karnataka_river(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Karnataka river analysis error:",
                error
            )

            river = karnataka_river_fallback()

    else:

        try:

            river = check_maharashtra_river(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "River analysis error:",
                error
            )

            river = maharashtra_river_fallback()


    # ========================================================
    # AIRPORT
    # ========================================================

    if is_karnataka:

        try:

            airport = check_karnataka_airport(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Karnataka airport analysis error:",
                error
            )

            airport = karnataka_airport_fallback()

    else:

        try:

            airport = check_maharashtra_airport(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Airport analysis error:",
                error
            )

            airport = maharashtra_airport_fallback()


    # ========================================================
    # RAILWAY
    # ========================================================

    if is_karnataka:

        try:

            railway = check_karnataka_railway(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Karnataka railway analysis error:",
                error
            )

            railway = karnataka_railway_fallback()

    else:

        try:

            railway = check_maharashtra_railway(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Railway analysis error:",
                error
            )

            railway = maharashtra_railway_fallback()


    # ========================================================
    # HIGHWAY
    # ========================================================

    if is_karnataka:

        try:

            highway = check_karnataka_highway(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "Karnataka highway analysis error:",
                error
            )

            highway = karnataka_highway_fallback()

    else:

        try:

            highway = check_maharashtra_highway(
                latitude,
                longitude
            )

        except Exception as error:

            print(
                "National Highway analysis error:",
                error
            )

            highway = maharashtra_highway_fallback()


    # ========================================================
    # OVERALL SCREENING
    # ========================================================

    constraints = {

        "protected_area": protected_area,

        "forest": forest,

        "waterbody": waterbody,

        "river": river,

        "airport": airport,

        "railway": railway,

        "highway": highway
    }

    screening = calculate_screening_decision(
        constraints
    )

    
    # ========================================================
    # SCREENING SUMMARY
    # ========================================================

    red_count = sum(
        1
        for result in constraints.values()
        if isinstance(result, dict)
        and str(result.get("severity", "")).upper() == "RED"
    )

    yellow_count = sum(
        1
        for result in constraints.values()
        if isinstance(result, dict)
        and str(result.get("severity", "")).upper() == "YELLOW"
    )

    green_count = sum(
        1
        for result in constraints.values()
        if isinstance(result, dict)
        and str(result.get("severity", "")).upper() == "GREEN"
    )

    summary = {

        "overall_status":
            screening["status"],

        "severity":
            screening["severity"],

        "constraints_checked":
            len(constraints),

        "red_count":
            red_count,

        "yellow_count":
            yellow_count,

        "green_count":
            green_count
    }

    # ========================================================
    # FINAL RESPONSE
    # ========================================================

    return {

        "status": "success",

        "location": {

            "latitude": latitude,

            "longitude": longitude
        },

        "administrative": {

            "state": state_name,

            "district": district_name
        },

        "screening": screening,

        "summary": summary,

        "wind": {

            "height_m": 100,

            "speed_mps": wind_speed,

            "source": "Global Wind Atlas"
        },

        "terrain": terrain,

        "land": {

            "class_code": land_class_code,

            "class_name": land_class_name,

            "source": land_source,

            "resolution_m": 10
        },

        "constraints": constraints
    }