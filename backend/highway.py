import math
import requests


HIGHWAY_QUERY_URL = (
    "https://gsc.mrsac.org.in/webadpgis1/rest/services/"
    "gatishakti/Road_Network/MapServer/2/query"
)

# Prototype screening radius only.
# This is NOT a legal highway setback.
SEARCH_RADIUS_M = 50000


def point_to_segment_distance(
    px,
    py,
    x1,
    y1,
    x2,
    y2
):
    """
    Approximate point-to-line-segment distance in metres
    using local latitude/longitude scaling.
    """

    lat_scale = 111320.0
    lon_scale = 111320.0 * math.cos(
        math.radians(py)
    )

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


def geometry_distance(
    latitude,
    longitude,
    paths
):
    """
    Calculate approximate minimum distance
    from the candidate point to highway geometry.
    """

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


def check_highway(latitude, longitude):
    """
    Check proximity to mapped National Highway
    features from MRSAC.

    This is a prototype proximity screen only.
    It does NOT determine a legal highway setback.
    """

    result = {
        "status": "not_detected",
        "severity": "GREEN",
        "distance_m": None,
        "district": None,
        "taluka": None,
        "nh_validation": None,
        "road_type": None,
        "length": None,
        "source": "MRSAC GatiShakti National Highway",
        "message": (
            "No mapped National Highway was detected "
            "within the prototype screening distance."
        ),
        "verification_required": True
    }

    try:

        params = {
            "geometry": f"{longitude},{latitude}",
            "geometryType": "esriGeometryPoint",
            "inSR": "4326",

            "spatialRel":
                "esriSpatialRelIntersects",

            "distance": SEARCH_RADIUS_M,
            "units": "esriSRUnit_Meter",

            "outFields": (
                "District,Taluka,NH_Validat,"
                "Road_Type,Length"
            ),

            "returnGeometry": "true",
            "outSR": "4326",
            "f": "json"
        }

        response = requests.get(
            HIGHWAY_QUERY_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        if "error" in data:

            result["status"] = "error"
            result["severity"] = "UNKNOWN"

            result["message"] = (
                "National Highway data service "
                "returned an error."
            )

            return result

        features = data.get(
            "features",
            []
        )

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

        result["district"] = attributes.get(
            "District"
        )

        result["taluka"] = attributes.get(
            "Taluka"
        )

        result["nh_validation"] = attributes.get(
            "NH_Validat"
        )

        result["road_type"] = attributes.get(
            "Road_Type"
        )

        result["length"] = attributes.get(
            "Length"
        )

        result["message"] = (
            "A mapped National Highway was detected "
            "within the prototype screening distance. "
            "Highway-related requirements must be "
            "independently verified."
        )

        return result

    except requests.RequestException:

        result["status"] = "error"
        result["severity"] = "UNKNOWN"

        result["message"] = (
            "Unable to connect to the MRSAC "
            "National Highway data service."
        )

        return result

    except Exception as error:

        result["status"] = "error"
        result["severity"] = "UNKNOWN"

        result["message"] = (
            f"National Highway screening failed: "
            f"{str(error)}"
        )

        return result