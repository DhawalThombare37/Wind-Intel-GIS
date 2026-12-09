import requests


KARNATAKA_FOREST_URL = (
    "https://kgis.ksrsac.in/kgismaps2/rest/services/"
    "KFDC/KFDC_ForestClass/MapServer/0/query"
)


def check_karnataka_forest(latitude: float, longitude: float):
    """
    Check whether a coordinate intersects a mapped Karnataka
    KFDC forest polygon.
    """

    params = {
        "f": "json",
        "where": "1=1",
        "geometry": f"{longitude},{latitude}",
        "geometryType": "esriGeometryPoint",
        "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": (
            "OBJECTID,"
            "ForestClassName,"
            "KGISCode,"
            "KGISBeatID"
        ),
        "returnGeometry": "false",
    }

    try:
        response = requests.get(
            KARNATAKA_FOREST_URL,
            params=params,
            timeout=20,
        )

        response.raise_for_status()
        data = response.json()

        # ArcGIS itself returned an error
        if "error" in data:
            return {
                "status": "error",
                "severity": "YELLOW",
                "forest_class": None,
                "kgis_code": None,
                "kgis_beat_id": None,
                "source": "Karnataka KGIS KFDC ForestClass",
                "message": data["error"].get(
                    "message",
                    "Karnataka forest GIS query failed."
                ),
                "verification_required": True,
            }

        features = data.get("features", [])

        # No forest polygon at this coordinate
        if not features:
            return {
                "status": "not_detected",
                "severity": "GREEN",
                "forest_class": None,
                "kgis_code": None,
                "kgis_beat_id": None,
                "source": "Karnataka KGIS KFDC ForestClass",
                "message": (
                    "No mapped Karnataka forest area was "
                    "detected at this coordinate."
                ),
                "verification_required": True,
            }

        attributes = features[0].get("attributes", {})

        forest_class = attributes.get("ForestClassName")
        kgis_code = attributes.get("KGISCode")
        kgis_beat_id = attributes.get("KGISBeatID")

        return {
            "status": "intersects",
            "severity": "RED",
            "forest_class": forest_class,
            "kgis_code": kgis_code,
            "kgis_beat_id": kgis_beat_id,
            "source": "Karnataka KGIS KFDC ForestClass",
            "message": (
                "A mapped Karnataka forest area intersects "
                "the candidate coordinate."
            ),
            "verification_required": True,
        }

    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "severity": "YELLOW",
            "forest_class": None,
            "kgis_code": None,
            "kgis_beat_id": None,
            "source": "Karnataka KGIS KFDC ForestClass",
            "message": "Karnataka forest GIS service timed out.",
            "verification_required": True,
        }

    except requests.exceptions.RequestException as exc:
        return {
            "status": "error",
            "severity": "YELLOW",
            "forest_class": None,
            "kgis_code": None,
            "kgis_beat_id": None,
            "source": "Karnataka KGIS KFDC ForestClass",
            "message": f"Karnataka forest GIS request failed: {exc}",
            "verification_required": True,
        }

    except ValueError:
        return {
            "status": "error",
            "severity": "YELLOW",
            "forest_class": None,
            "kgis_code": None,
            "kgis_beat_id": None,
            "source": "Karnataka KGIS KFDC ForestClass",
            "message": "Invalid JSON received from Karnataka forest GIS.",
            "verification_required": True,
        }

    except Exception as exc:
        return {
            "status": "error",
            "severity": "YELLOW",
            "forest_class": None,
            "kgis_code": None,
            "kgis_beat_id": None,
            "source": "Karnataka KGIS KFDC ForestClass",
            "message": f"Unexpected Karnataka forest GIS error: {exc}",
            "verification_required": True,
        }