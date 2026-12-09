import math
import requests


HIGHWAY_QUERY_URL = (
    "https://kgis.ksrsac.in/kgismaps2/rest/services/"
    "Transport/Road_Line_2023/MapServer/2/query"
)

# Prototype search radius only.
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

    lon_scale = (
        111320.0 *
        math.cos(math.radians(py))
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
    ) / (
        dx * dx +
        dy * dy
    )

    t = max(
        0.0,
        min(1.0, t)
    )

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
    Calculate minimum distance from the candidate
    point to the highway geometry.
    """

    minimum_distance = float("inf")

    for path in paths:

        for i in range(
            len(path) - 1
        ):

            p1 = path[i]
            p2 = path[i + 1]

            if (
                len(p1) < 2
                or len(p2) < 2
            ):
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


def check_karnataka_highway(
    latitude: float,
    longitude: float
):

    result = {

        "status": "not_detected",

        "severity": "GREEN",

        "distance_m": None,

        "highway": None,

        "road_details": None,

        "row": None,

        "maintained_by": None,

        "road_id": None,

        "road_unique_id": None,

        "source":
            "Karnataka KGIS National Highway",

        "message": (
            "No mapped Karnataka National Highway "
            "was detected within the prototype "
            "screening distance."
        ),

        "verification_required": True
    }

    try:

        params = {

            "geometry":
                f"{longitude},{latitude}",

            "geometryType":
                "esriGeometryPoint",

            "inSR":
                "4326",

            "spatialRel":
                "esriSpatialRelIntersects",

            "distance":
                SEARCH_RADIUS_M,

            "units":
                "esriSRUnit_Meter",

            "outFields": (
                "OBJECTID,"
                "KGIS_RoadType,"
                "KGIS_RoadCategory,"
                "RoadDetails,"
                "RoadName,"
                "ROW,"
                "MaintainedBy"
            ),

            "returnGeometry":
                "true",

            "outSR":
                "4326",

            "f":
                "json"
        }

        response = requests.get(
            HIGHWAY_QUERY_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        if "error" in data:

            result["status"] = "unknown"
            result["severity"] = "YELLOW"

            result["message"] = (
                "Karnataka National Highway "
                "data service returned an error."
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

            attributes = feature.get(
                "attributes",
                {}
            )

            # --------------------------------------------
            # NATIONAL HIGHWAY ONLY
            # --------------------------------------------

            road_category = (
                attributes.get(
                    "KGIS_RoadCategory"
                )
            )

            if road_category != "TPNH":

                continue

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

        # --------------------------------------------
        # CLASSIFICATION
        # --------------------------------------------

        if nearest_distance <= 1:

            result["status"] = "intersects"
            result["severity"] = "RED"

            result["message"] = (
                "The candidate location intersects "
                "a mapped Karnataka National Highway."
            )

        else:

            result["status"] = "nearby"
            result["severity"] = "YELLOW"

            result["message"] = (
                "A mapped Karnataka National Highway "
                "was detected within the prototype "
                "screening distance. Highway-related "
                "requirements must be independently "
                "verified."
            )

        result["distance_m"] = round(
            nearest_distance,
            2
        )

        result["highway"] = (
            attributes.get(
                "RoadDetails"
            )
        )

        result["road_details"] = (
            attributes.get(
                "RoadName"
            )
            or attributes.get(
                "RoadDetails"
            )
        )

        result["row"] = (
            attributes.get(
                "ROW"
            )
        )

        result["maintained_by"] = (
            attributes.get(
                "MaintainedBy"
            )
        )

        result["road_id"] = (
            attributes.get(
                "OBJECTID"
            )
        )

        result["road_unique_id"] = (
            attributes.get(
                "KGIS_RoadCategory"
            )
        )

        return result

    except requests.RequestException as error:

        result["status"] = "unknown"
        result["severity"] = "YELLOW"

        result["message"] = (
            "Karnataka National Highway service "
            "could not be reached."
        )

        result["error"] = str(error)

        return result

    except Exception as error:

        result["status"] = "unknown"
        result["severity"] = "YELLOW"

        result["message"] = (
            "Karnataka National Highway analysis "
            "could not be completed."
        )

        result["error"] = str(error)

        return result