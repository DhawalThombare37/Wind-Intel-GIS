import requests


FOREST_LAYER_URL = (
    "https://gsc.mrsac.org.in/webadpgis1/"
    "rest/services/gatishakti/mh_forest/MapServer/5"
)


def check_forest(latitude: float, longitude: float):

    query_url = f"{FOREST_LAYER_URL}/query"

    params = {
        "geometry": f"{longitude},{latitude}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": (
            "DISTRICT,CIRCLE,DIVISION,RANGE,"
            "ROUND,BEAT,COMP_NO,COMP_TYPE,MF_TYPE,"
            "SANCTUARY,CATEGORY,Status,COMP_AREA,"
            "ShpAreaHa,REMARK"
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

        # ----------------------------------------------------
        # FOREST FOUND
        # ----------------------------------------------------

        if features:

            attributes = features[0].get(
                "attributes",
                {}
            )

            return {
                "status": "intersects",
                "severity": "RED",

                "forest_type": (
                    attributes.get("MF_TYPE")
                    or attributes.get("COMP_TYPE")
                ),

                "district": attributes.get(
                    "DISTRICT"
                ),

                "circle": attributes.get(
                    "CIRCLE"
                ),

                "division": attributes.get(
                    "DIVISION"
                ),

                "range": attributes.get(
                    "RANGE"
                ),

                "round": attributes.get(
                    "ROUND"
                ),

                "beat": attributes.get(
                    "BEAT"
                ),

                "compartment_no": attributes.get(
                    "COMP_NO"
                ),

                "category": attributes.get(
                    "CATEGORY"
                ),

                "area_ha": (
                    attributes.get("ShpAreaHa")
                    or attributes.get("COMP_AREA")
                ),

                "source": (
                    "Maharashtra Forest Department "
                    "/ MRSAC"
                ),

                "message": (
                    "The candidate location intersects "
                    "a mapped forest compartment."
                ),

                "verification_required": True
            }

        # ----------------------------------------------------
        # NO FOREST FOUND
        # ----------------------------------------------------

        return {
            "status": "not_detected",
            "severity": "GREEN",

            "forest_type": None,
            "district": None,
            "circle": None,
            "division": None,
            "range": None,
            "round": None,
            "beat": None,
            "compartment_no": None,
            "category": None,
            "area_ha": None,

            "source": (
                "Maharashtra Forest Department "
                "/ MRSAC"
            ),

            "message": (
                "No mapped forest compartment "
                "was detected at this coordinate."
            ),

            "verification_required": True
        }

    except requests.RequestException as error:

        return {
            "status": "unknown",
            "severity": "YELLOW",

            "forest_type": None,
            "district": None,
            "circle": None,
            "division": None,
            "range": None,
            "round": None,
            "beat": None,
            "compartment_no": None,
            "category": None,
            "area_ha": None,

            "source": (
                "Maharashtra Forest Department "
                "/ MRSAC"
            ),

            "message": (
                "Forest boundary service could "
                "not be reached."
            ),

            "error": str(error),

            "verification_required": True
        }

    except Exception as error:

        return {
            "status": "unknown",
            "severity": "YELLOW",

            "forest_type": None,
            "district": None,
            "circle": None,
            "division": None,
            "range": None,
            "round": None,
            "beat": None,
            "compartment_no": None,
            "category": None,
            "area_ha": None,

            "source": (
                "Maharashtra Forest Department "
                "/ MRSAC"
            ),

            "message": (
                "Forest analysis could not "
                "be completed."
            ),

            "error": str(error),

            "verification_required": True
        }