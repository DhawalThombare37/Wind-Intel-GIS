import math
import requests


RAILWAY_QUERY_URL = (
    "https://gsc.mrsac.org.in/server/rest/services/"
    "smart_village/TRANSPORT_LOCA/MapServer/3/query"
)

# Prototype search radius only.
# This is NOT a legal railway setback.
SEARCH_RADIUS_M = 50000


def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two WGS84 coordinates in metres."""

    earth_radius = 6371000

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * earth_radius * math.asin(math.sqrt(a))


def point_to_segment_distance(
    px,
    py,
    x1,
    y1,
    x2,
    y2
):
    """
    Approximate point-to-line-segment distance using
    latitude/longitude converted to local metres.
    """

    lat_scale = 111320.0
    lon_scale = 111320.0 * math.cos(math.radians(py))

    px_m = px * lon_scale
    py_m = py * lat_scale

    x1_m = x1 * lon_scale
    y1_m = y1 * lat_scale

    x2_m = x2 * lon_scale
    y2_m = y2 * lat_scale

    dx = x2_m - x1_m
    dy = y2_m - y1_m

    if dx == 0 and dy == 0:
        return math.sqrt(
            (px_m - x1_m) ** 2 +
            (py_m - y1_m) ** 2
        )

    t = (
        (px_m - x1_m) * dx +
        (py_m - y1_m) * dy
    ) / (dx * dx + dy * dy)

    t = max(0.0, min(1.0, t))

    closest_x = x1_m + t * dx
    closest_y = y1_m + t * dy

    return math.sqrt(
        (px_m - closest_x) ** 2 +
        (py_m - closest_y) ** 2
    )


def geometry_distance(latitude, longitude, paths):
    """Find approximate minimum distance from point to railway paths."""

    minimum_distance = float("inf")

    for path in paths:

        for i in range(len(path) - 1):

            p1 = path[i]
            p2 = path[i + 1]

            if len(p1) < 2 or len(p2) < 2:
                continue

            distance = point_to_segment_distance(
                longitude,
                latitude,
                p1[0],
                p1[1],
                p2[0],
                p2[1]
            )

            minimum_distance = min(
                minimum_distance,
                distance
            )

    return minimum_distance


def check_railway(latitude, longitude):
    """
    Check proximity to mapped MRSAC railway lines.

    This is a prototype proximity screen only.
    It does NOT determine a legal railway setback.
    """

    result = {
        "status": "not_detected",
        "severity": "GREEN",
        "distance_m": None,
        "rail_code": None,
        "rail_type": None,
        "rail_detail": None,
        "detail": None,
        "village_name": None,
        "length_km": None,
        "source": "MRSAC Smart Village Railway",
        "message": (
            "No mapped railway line was detected "
            "within the prototype screening distance."
        ),
        "verification_required": True
    }

    try:

        params = {
            "geometry": f"{longitude},{latitude}",
            "geometryType": "esriGeometryPoint",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",

            "distance": SEARCH_RADIUS_M,
            "units": "esriSRUnit_Meter",

            "outFields": (
                "RL_CODE,RAIL_TYPE,RAIL_DET,"
                "DETAIL,VIL_NAME,len_km"
            ),

            "returnGeometry": "true",
            "outSR": "4326",
            "f": "json"
        }

        response = requests.get(
            RAILWAY_QUERY_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        if "error" in data:

            result["status"] = "error"
            result["severity"] = "UNKNOWN"
            result["message"] = (
                "Railway data service returned an error."
            )

            return result

        features = data.get("features", [])

        if not features:
            return result

        nearest_feature = None
        nearest_distance = float("inf")

        for feature in features:

            geometry = feature.get(
                "geometry",
                {}
            )

            paths = geometry.get(
                "paths",
                []
            )

            if not paths:
                continue

            distance = geometry_distance(
                latitude,
                longitude,
                paths
            )

            if distance < nearest_distance:

                nearest_distance = distance
                nearest_feature = feature

        if nearest_feature is None:
            return result

        attributes = nearest_feature.get(
            "attributes",
            {}
        )

        result["status"] = "nearby"
        result["severity"] = "YELLOW"

        result["distance_m"] = round(
            nearest_distance,
            2
        )

        result["rail_code"] = attributes.get(
            "RL_CODE"
        )

        result["rail_type"] = attributes.get(
            "RAIL_TYPE"
        )

        result["rail_detail"] = attributes.get(
            "RAIL_DET"
        )

        result["detail"] = attributes.get(
            "DETAIL"
        )

        result["village_name"] = attributes.get(
            "VIL_NAME"
        )

        result["length_km"] = attributes.get(
            "len_km"
        )

        result["message"] = (
            "A mapped railway line was detected "
            "within the prototype screening distance. "
            "Railway-related requirements must be "
            "independently verified."
        )

        return result

    except requests.RequestException:

        result["status"] = "error"
        result["severity"] = "UNKNOWN"

        result["message"] = (
            "Unable to connect to the MRSAC railway "
            "data service."
        )

        return result

    except Exception as error:

        result["status"] = "error"
        result["severity"] = "UNKNOWN"

        result["message"] = (
            f"Railway screening failed: {str(error)}"
        )

        return result