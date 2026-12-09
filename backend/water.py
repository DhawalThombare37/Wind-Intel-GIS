import requests


WATERBODY_LAYER_URL = (
    "https://gsc.mrsac.org.in/server/rest/services/"
    "smart_village/sv_water_cons/MapServer/8"
)


def check_waterbody(latitude: float, longitude: float):

    query_url = f"{WATERBODY_LAYER_URL}/query"

    params = {
        "geometry": f"{longitude},{latitude}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",

        "outFields": (
            "WB_CODE,WB_NAME,WB_TYPE,"
            "WB_QUALITY,PROJ_NAME,"
            "PROJECTID,OFFICEID,REMARK"
        ),

        "returnGeometry": "false",
        "f": "json"
    }

    try:

        response = requests.get(
            query_url,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        features = data.get(
            "features",
            []
        )

        # ================================================
        # WATERBODY FOUND
        # ================================================

        if features:

            attributes = features[0].get(
                "attributes",
                {}
            )

            return {
                "status": "intersects",
                "severity": "RED",

                "waterbody_code":
                    attributes.get("WB_CODE"),

                "waterbody_name":
                    attributes.get("WB_NAME"),

                "waterbody_type":
                    attributes.get("WB_TYPE"),

                "water_quality":
                    attributes.get("WB_QUALITY"),

                "project_name":
                    attributes.get("PROJ_NAME"),

                "source":
                    "MRSAC Smart Village Waterbody",

                "message":
                    "A mapped waterbody intersects "
                    "the candidate coordinate.",

                "verification_required": True
            }

        # ================================================
        # NO WATERBODY FOUND
        # ================================================

        return {
            "status": "not_detected",
            "severity": "GREEN",

            "waterbody_code": None,
            "waterbody_name": None,
            "waterbody_type": None,
            "water_quality": None,
            "project_name": None,

            "source":
                "MRSAC Smart Village Waterbody",

            "message":
                "No mapped waterbody was detected "
                "at this coordinate.",

            "verification_required": True
        }

    except requests.RequestException as error:

        return {
            "status": "unknown",
            "severity": "YELLOW",

            "waterbody_code": None,
            "waterbody_name": None,
            "waterbody_type": None,
            "water_quality": None,
            "project_name": None,

            "source":
                "MRSAC Smart Village Waterbody",

            "message":
                "Waterbody service could not "
                "be reached.",

            "error": str(error),

            "verification_required": True
        }

    except Exception as error:

        return {
            "status": "unknown",
            "severity": "YELLOW",

            "waterbody_code": None,
            "waterbody_name": None,
            "waterbody_type": None,
            "water_quality": None,
            "project_name": None,

            "source":
                "MRSAC Smart Village Waterbody",

            "message":
                "Waterbody analysis could not "
                "be completed.",

            "error": str(error),

            "verification_required": True
        }