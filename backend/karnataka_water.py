import requests


KARNATAKA_WATER_URL = (
    "https://kgis.ksrsac.in/kgismaps2/rest/services/"
    "Tank/Tank_Ownership_Cached/MapServer/0/query"
)


def check_karnataka_water(latitude: float, longitude: float):
    params = {
        "f": "json",
        "where": "1=1",
        "geometry": f"{longitude},{latitude}",
        "geometryType": "esriGeometryPoint",
        "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": (
            "OBJECTID,TankName,KGISTankID,"
            "UniqueTankID,Category"
        ),
        "returnGeometry": "false",
    }

    try:
        response = requests.get(
            KARNATAKA_WATER_URL,
            params=params,
            timeout=20,
        )

        response.raise_for_status()
        data = response.json()

        if "error" in data:
            return {
                "status": "error",
                "severity": "YELLOW",
                "tank_name": None,
                "tank_id": None,
                "unique_tank_id": None,
                "category": None,
                "source": "Karnataka KGIS Tank Ownership",
                "message": data["error"].get(
                    "message",
                    "Karnataka waterbody GIS query failed."
                ),
                "verification_required": True,
            }

        features = data.get("features", [])

        if not features:
            return {
                "status": "not_detected",
                "severity": "GREEN",
                "tank_name": None,
                "tank_id": None,
                "unique_tank_id": None,
                "category": None,
                "source": "Karnataka KGIS Tank Ownership",
                "message": (
                    "No mapped Karnataka waterbody was "
                    "detected at this coordinate."
                ),
                "verification_required": True,
            }

        attributes = features[0].get("attributes", {})

        return {
            "status": "intersects",
            "severity": "RED",
            "tank_name": attributes.get("TankName"),
            "tank_id": attributes.get("KGISTankID"),
            "unique_tank_id": attributes.get("UniqueTankID"),
            "category": attributes.get("Category"),
            "source": "Karnataka KGIS Tank Ownership",
            "message": (
                "A mapped Karnataka waterbody intersects "
                "the candidate coordinate."
            ),
            "verification_required": True,
        }

    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "severity": "YELLOW",
            "tank_name": None,
            "tank_id": None,
            "unique_tank_id": None,
            "category": None,
            "source": "Karnataka KGIS Tank Ownership",
            "message": "Karnataka waterbody GIS service timed out.",
            "verification_required": True,
        }

    except requests.exceptions.RequestException as exc:
        return {
            "status": "error",
            "severity": "YELLOW",
            "tank_name": None,
            "tank_id": None,
            "unique_tank_id": None,
            "category": None,
            "source": "Karnataka KGIS Tank Ownership",
            "message": f"Karnataka waterbody GIS request failed: {exc}",
            "verification_required": True,
        }

    except ValueError:
        return {
            "status": "error",
            "severity": "YELLOW",
            "tank_name": None,
            "tank_id": None,
            "unique_tank_id": None,
            "category": None,
            "source": "Karnataka KGIS Tank Ownership",
            "message": "Invalid JSON received from Karnataka waterbody GIS.",
            "verification_required": True,
        }

    except Exception as exc:
        return {
            "status": "error",
            "severity": "YELLOW",
            "tank_name": None,
            "tank_id": None,
            "unique_tank_id": None,
            "category": None,
            "source": "Karnataka KGIS Tank Ownership",
            "message": f"Unexpected Karnataka waterbody GIS error: {exc}",
            "verification_required": True,
        }