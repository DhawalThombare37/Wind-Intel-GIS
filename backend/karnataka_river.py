import requests


RIVER_QUERY_URL = (
    "https://kgis.ksrsac.in/kgismaps2/rest/services/"
    "State_Basemap/State_Basemap/MapServer/310/query"
)

# Prototype screening distance only.
# This is NOT a legal/environmental river setback.
SEARCH_RADIUS_M = 500


def check_river(latitude, longitude):
    """
    Check whether a mapped Karnataka KGIS River feature
    intersects or occurs near the supplied coordinate.

    This is a proximity screening check only.
    It does NOT determine legal environmental clearance.
    """

    result = {
        "status": "not_detected",
        "severity": "GREEN",
        "river_name": None,
        "lulc_code": None,
        "lulc_description": None,
        "kgis_lulc_id": None,
        "remarks": None,
        "source": "Karnataka KGIS State Basemap River",
        "message": (
            "No mapped river area was detected within the "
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
                "OBJECTID,"
                "KGISLULCID,"
                "LULC_Code,"
                "Name,"
                "Remarks,"
                "LULC_Desc_1,"
                "LULC_Desc_2,"
                "LULC_Desc_3,"
                "LULC_Desc_4,"
                "LULC_Desc_5"
            ),
            "returnGeometry": "false",
            "outSR": "4326",
            "f": "json",
        }

        response = requests.get(
            RIVER_QUERY_URL,
            params=params,
            timeout=20,
        )

        response.raise_for_status()

        data = response.json()

        # ArcGIS returned an error
        if "error" in data:
            result["status"] = "error"
            result["severity"] = "UNKNOWN"
            result["message"] = (
                "Karnataka KGIS river data service returned an error."
            )
            return result

        features = data.get("features", [])

        # No river feature found
        if not features:
            return result

        # Use the first matching feature
        feature = features[0]
        attributes = feature.get("attributes", {})

        # Collect all LULC descriptions
        descriptions = [
            attributes.get("LULC_Desc_1"),
            attributes.get("LULC_Desc_2"),
            attributes.get("LULC_Desc_3"),
            attributes.get("LULC_Desc_4"),
            attributes.get("LULC_Desc_5"),
        ]

        # Prefer the description explicitly identifying the
        # feature as a River.
        river_description = next(
            (
                value
                for value in descriptions
                if value
                and value.strip().upper() == "RIVER"
            ),
            None,
        )

        # Otherwise use the first available description
        fallback_description = next(
            (
                value.strip()
                for value in descriptions
                if value and value.strip()
            ),
            None,
        )

        result["status"] = "intersects"
        result["severity"] = "RED"

        result["river_name"] = (
            attributes.get("Name")
            or None
        )

        result["lulc_code"] = (
            attributes.get("LULC_Code")
            or None
        )

        result["lulc_description"] = (
            river_description
            or fallback_description
        )

        result["kgis_lulc_id"] = (
            attributes.get("KGISLULCID")
            or None
        )

        result["remarks"] = (
            attributes.get("Remarks")
            or None
        )

        result["message"] = (
            "A mapped Karnataka river/water feature intersects "
            "or occurs within the prototype screening distance "
            "of the candidate coordinate."
        )

        return result

    except requests.RequestException:
        result["status"] = "error"
        result["severity"] = "UNKNOWN"
        result["message"] = (
            "Unable to connect to the Karnataka KGIS river "
            "data service."
        )
        return result

    except Exception as exc:
        result["status"] = "error"
        result["severity"] = "UNKNOWN"
        result["message"] = (
            f"Karnataka river screening failed: {str(exc)}"
        )
        return result