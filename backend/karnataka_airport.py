import math
import requests


AIRPORT_QUERY_URL = (
    "https://kgis.ksrsac.in/kgismaps2/rest/services/"
    "State_Basemap/State_Basemap/MapServer/270/query"
)

# SAME as Maharashtra airport module
# Screening distance only — NOT a legal aviation setback.
SEARCH_RADIUS_M = 50000


def haversine_distance(lat1, lon1, lat2, lon2):
    """Return distance between two WGS84 coordinates in metres."""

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


def check_airport(latitude, longitude):
    """
    Check whether a mapped Karnataka KGIS airport
    is within the prototype screening distance.

    This is a proximity screening check only.
    It does NOT determine legal aviation clearance.
    """

    result = {
        "status": "not_detected",
        "severity": "GREEN",
        "distance_m": None,
        "name": None,
        "village_id": None,
        "district_code": None,
        "taluka_code": None,
        "airport_id": None,
        "kgis_code": None,
        "source": "Karnataka KGIS State Basemap Airport",
        "message": (
            "No mapped airport was detected within the "
            "prototype screening distance."
        ),
        "verification_required": True,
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
                "OBJECTID,KGISAirportID,DepartmentCode,"
                "KGISVillageID,KGISWardID,KGISCode,"
                "AirportName,KGISTownID,Grid5K_Code"
            ),
            "returnGeometry": "true",
            "outSR": "4326",
            "f": "json",
        }

        response = requests.get(
            AIRPORT_QUERY_URL,
            params=params,
            timeout=35,
        )

        response.raise_for_status()

        data = response.json()

        if "error" in data:
            result["status"] = "error"
            result["severity"] = "UNKNOWN"
            result["message"] = (
                "Karnataka KGIS airport data service returned an error."
            )
            return result

        features = data.get("features", [])

        if not features:
            return result

        nearest = None
        nearest_distance = float("inf")

        for feature in features:
            attributes = feature.get("attributes", {})
            geometry = feature.get("geometry", {})

            airport_x = geometry.get("x")
            airport_y = geometry.get("y")

            if airport_x is None or airport_y is None:
                continue

            distance = haversine_distance(
                latitude,
                longitude,
                airport_y,
                airport_x,
            )

            if distance < nearest_distance:
                nearest_distance = distance
                nearest = feature

        if nearest is None:
            return result

        attributes = nearest.get("attributes", {})

        result["status"] = "nearby"
        result["severity"] = "YELLOW"
        result["distance_m"] = round(nearest_distance, 2)

        result["name"] = attributes.get("AirportName")
        result["village_id"] = attributes.get("KGISVillageID")
        result["district_code"] = attributes.get("KGISWardID")
        result["taluka_code"] = attributes.get("KGISTownID")
        result["airport_id"] = attributes.get("KGISAirportID")
        result["kgis_code"] = attributes.get("KGISCode")

        result["message"] = (
            "A mapped Karnataka airport feature was detected "
            "within the prototype screening distance. Aviation "
            "clearance must be independently verified."
        )

        return result

    except requests.RequestException:
        result["status"] = "error"
        result["severity"] = "UNKNOWN"
        result["message"] = (
            "Unable to connect to the Karnataka KGIS airport "
            "data service."
        )
        return result

    except Exception as exc:
        result["status"] = "error"
        result["severity"] = "UNKNOWN"
        result["message"] = (
            f"Airport screening failed: {str(exc)}"
        )
        return result