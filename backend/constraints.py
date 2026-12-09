import geopandas as gpd
from shapely.geometry import Point


PROTECTED_AREAS_FILE = (
    "data/raw/constraints/protected-areas.geojson"
)


# ============================================================
# LOAD PROTECTED AREAS
# ============================================================

protected_areas = gpd.read_file(
    PROTECTED_AREAS_FILE
)

if protected_areas.crs is None:
    protected_areas = protected_areas.set_crs("EPSG:4326")

protected_areas = protected_areas.to_crs("EPSG:4326")


# ============================================================
# AUTOMATIC UTM ZONE
# ============================================================

def get_utm_epsg(longitude: float, latitude: float):

    zone = int((longitude + 180) / 6) + 1

    if latitude >= 0:
        return 32600 + zone
    else:
        return 32700 + zone


# ============================================================
# PROTECTED AREA CHECK
# ============================================================

def check_protected_area(
    latitude: float,
    longitude: float
):

    point = Point(
        longitude,
        latitude
    )

    # --------------------------------------------------------
    # Direct intersection
    # --------------------------------------------------------

    matches = protected_areas[
        protected_areas.geometry.contains(point)
    ]

    if not matches.empty:

        area = matches.iloc[0]

        name = area.get("nameEn")

        if not name:
            name = area.get("name")

        protection_type = area.get(
            "protectionTitle"
        )

        return {

            "status": "intersects",

            "severity": "RED",

            "name": name,

            "type": protection_type,

            "distance_m": 0,

            "message": (
                "The candidate location intersects "
                "a mapped protected area."
            ),

            "verification_required": True
        }

    # --------------------------------------------------------
    # Select appropriate metric CRS
    # --------------------------------------------------------

    utm_epsg = get_utm_epsg(
        longitude,
        latitude
    )

    projected_areas = protected_areas.to_crs(
        f"EPSG:{utm_epsg}"
    )

    point_gdf = gpd.GeoDataFrame(
        geometry=[point],
        crs="EPSG:4326"
    )

    projected_point = point_gdf.to_crs(
        f"EPSG:{utm_epsg}"
    ).geometry.iloc[0]

    # --------------------------------------------------------
    # Calculate distances
    # --------------------------------------------------------

    distances = projected_areas.geometry.distance(
        projected_point
    )

    nearest_index = distances.idxmin()

    nearest_distance = float(
        distances.loc[nearest_index]
    )

    nearest_area = protected_areas.loc[
        nearest_index
    ]

    # --------------------------------------------------------
    # Get name
    # --------------------------------------------------------

    name = nearest_area.get(
        "nameEn"
    )

    if not name:
        name = nearest_area.get(
            "name"
        )

    protection_type = nearest_area.get(
        "protectionTitle"
    )

    # --------------------------------------------------------
    # Prototype screening threshold
    # --------------------------------------------------------

    SCREENING_DISTANCE_M = 5000

    if nearest_distance <= SCREENING_DISTANCE_M:

        return {

            "status": "nearby",

            "severity": "YELLOW",

            "name": name,

            "type": protection_type,

            "distance_m": round(
                nearest_distance,
                2
            ),

            "message": (
                "The candidate location is within "
                "5 km of a mapped protected area. "
                "Applicable environmental requirements "
                "must be verified."
            ),

            "verification_required": True
        }

    # --------------------------------------------------------
    # No nearby protected area
    # --------------------------------------------------------

    return {

        "status": "not_detected",

        "severity": "GREEN",

        "name": None,

        "type": None,

        "distance_m": round(
            nearest_distance,
            2
        ),

        "message": (
            "No protected area was detected within "
            "the prototype screening distance."
        ),

        "verification_required": True
    }