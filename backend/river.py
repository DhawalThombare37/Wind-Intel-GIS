import requests


RIVER_LAYER_URL = (
    "https://gsc.mrsac.org.in/server/rest/services/"
    "smart_village/sv_water_cons/MapServer/6"
)


def check_river(latitude: float, longitude: float):

    query_url = f"{RIVER_LAYER_URL}/query"

    params = {
        "geometry": f"{longitude},{latitude}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",

        "outFields": (
            "RIPCODE,RIVNAME,REMARK"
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

        # ====================================================
        # RIVER FOUND
        # ====================================================

        if features:

            attributes = features[0].get(
                "attributes",
                {}
            )

            river_name = (
                attributes.get("RIVNAME")
                or None
            )

            river_code = (
                attributes.get("RIPCODE")
                or None
            )

            remark = (
                attributes.get("REMARK")
                or None
            )

            return {

                "status": "intersects",

                "severity": "RED",

                "river_code":
                    river_code,

                "river_name":
                    river_name,

                "remark":
                    remark,

                "source":
                    "MRSAC Smart Village River",

                "message":
                    "A mapped river area intersects "
                    "the candidate coordinate.",

                "verification_required":
                    True
            }

        # ====================================================
        # NO RIVER FOUND
        # ====================================================

        return {

            "status": "not_detected",

            "severity": "GREEN",

            "river_code": None,

            "river_name": None,

            "remark": None,

            "source":
                "MRSAC Smart Village River",

            "message":
                "No mapped river area was detected "
                "at this coordinate.",

            "verification_required":
                True
        }

    # ========================================================
    # API / NETWORK ERROR
    # ========================================================

    except requests.RequestException as error:

        return {

            "status": "unknown",

            "severity": "YELLOW",

            "river_code": None,

            "river_name": None,

            "remark": None,

            "source":
                "MRSAC Smart Village River",

            "message":
                "River service could not "
                "be reached.",

            "error":
                str(error),

            "verification_required":
                True
        }

    # ========================================================
    # OTHER ERROR
    # ========================================================

    except Exception as error:

        return {

            "status": "unknown",

            "severity": "YELLOW",

            "river_code": None,

            "river_name": None,

            "remark": None,

            "source":
                "MRSAC Smart Village River",

            "message":
                "River analysis could not "
                "be completed.",

            "error":
                str(error),

            "verification_required":
                True
        }