const QUERY_URLS = {
  maharashtra: {
    airport:
      "https://gsc.mrsac.org.in/server/rest/services/smart_village/TRANSPORT_LOCA/MapServer/0/query",
    railway:
      "https://gsc.mrsac.org.in/server/rest/services/smart_village/TRANSPORT_LOCA/MapServer/3/query",
    highway:
      "https://gsc.mrsac.org.in/webadpgis1/rest/services/gatishakti/Road_Network/MapServer/2/query",
    forest:
      "https://gsc.mrsac.org.in/webadpgis1/rest/services/gatishakti/mh_forest/MapServer/5/query",
    waterbody:
      "https://gsc.mrsac.org.in/server/rest/services/smart_village/sv_water_cons/MapServer/8/query",
    river:
      "https://gsc.mrsac.org.in/server/rest/services/smart_village/sv_water_cons/MapServer/6/query",
  },
  karnataka: {
    airport:
      "https://kgis.ksrsac.in/kgismaps2/rest/services/State_Basemap/State_Basemap/MapServer/270/query",
    railway:
      "https://kgis.ksrsac.in/kgismaps2/rest/services/Transport/Railway_2023/MapServer/0/query",
    highway:
      "https://kgis.ksrsac.in/kgismaps2/rest/services/Transport/Road_Line_2023/MapServer/2/query",
    forest:
      "https://kgis.ksrsac.in/kgismaps2/rest/services/KFDC/KFDC_ForestClass/MapServer/0/query",
    waterbody:
      "https://kgis.ksrsac.in/kgismaps2/rest/services/Tank/Tank_Ownership_Cached/MapServer/0/query",
    river:
      "https://kgis.ksrsac.in/kgismaps2/rest/services/State_Basemap/State_Basemap/MapServer/310/query",
  },
};

const SEARCH_RADIUS_M = 50000;

async function queryLayer(url, latitude, longitude, options) {
  const params = new URLSearchParams({
    f: "json",
    geometry: `${longitude},${latitude}`,
    geometryType: "esriGeometryPoint",
    inSR: "4326",
    spatialRel: "esriSpatialRelIntersects",
    ...options,
  });
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 35000);

  try {
    const response = await fetch(`${url}?${params}`, {
      signal: controller.signal,
    });

    if (!response.ok) {
      throw new Error(`GIS provider returned HTTP ${response.status}`);
    }

    const data = await response.json();
    if (data.error) {
      throw new Error(data.error.message || "GIS provider query failed");
    }

    return data.features || [];
  } finally {
    clearTimeout(timeout);
  }
}

function noFeatures(source, message, fields) {
  return {
    status: "not_detected",
    severity: "GREEN",
    ...fields,
    source,
    message,
    verification_required: true,
  };
}

async function safeCheck(source, check) {
  try {
    return await check();
  } catch (error) {
    return {
      status: "unknown",
      severity: "YELLOW",
      source,
      message: `${source} GIS data could not be reached.`,
      error: error instanceof Error ? error.message : String(error),
      verification_required: true,
    };
  }
}

function haversineDistance(latitude1, longitude1, latitude2, longitude2) {
  const radians = (degrees) => (degrees * Math.PI) / 180;
  const dLatitude = radians(latitude2 - latitude1);
  const dLongitude = radians(longitude2 - longitude1);
  const a =
    Math.sin(dLatitude / 2) ** 2 +
    Math.cos(radians(latitude1)) *
      Math.cos(radians(latitude2)) *
      Math.sin(dLongitude / 2) ** 2;

  return 2 * 6371000 * Math.asin(Math.sqrt(a));
}

function pointToSegmentDistance(px, py, x1, y1, x2, y2) {
  const longitudeScale = 111320 * Math.cos((py * Math.PI) / 180);
  const pxMeters = px * longitudeScale;
  const pyMeters = py * 111320;
  const x1Meters = x1 * longitudeScale;
  const y1Meters = y1 * 111320;
  const x2Meters = x2 * longitudeScale;
  const y2Meters = y2 * 111320;
  const dx = x2Meters - x1Meters;
  const dy = y2Meters - y1Meters;

  if (dx === 0 && dy === 0) {
    return Math.hypot(pxMeters - x1Meters, pyMeters - y1Meters);
  }

  const t = Math.max(
    0,
    Math.min(
      1,
      ((pxMeters - x1Meters) * dx + (pyMeters - y1Meters) * dy) /
        (dx * dx + dy * dy),
    ),
  );
  return Math.hypot(
    pxMeters - (x1Meters + t * dx),
    pyMeters - (y1Meters + t * dy),
  );
}

function nearestPoint(features, latitude, longitude) {
  let nearest = null;
  let distance = Number.POSITIVE_INFINITY;

  for (const feature of features) {
    const geometry = feature.geometry || {};
    if (geometry.x == null || geometry.y == null) continue;

    const candidateDistance = haversineDistance(
      latitude,
      longitude,
      geometry.y,
      geometry.x,
    );
    if (candidateDistance < distance) {
      nearest = feature;
      distance = candidateDistance;
    }
  }

  return nearest ? { feature: nearest, distance } : null;
}

function nearestLine(features, latitude, longitude) {
  let nearest = null;
  let distance = Number.POSITIVE_INFINITY;

  for (const feature of features) {
    const paths = feature.geometry?.paths || [];
    for (const path of paths) {
      for (let index = 0; index < path.length - 1; index += 1) {
        const first = path[index];
        const second = path[index + 1];
        if (first.length < 2 || second.length < 2) continue;

        const candidateDistance = pointToSegmentDistance(
          longitude,
          latitude,
          first[0],
          first[1],
          second[0],
          second[1],
        );
        if (candidateDistance < distance) {
          nearest = feature;
          distance = candidateDistance;
        }
      }
    }
  }

  return nearest ? { feature: nearest, distance } : null;
}

function pointQuery(url, latitude, longitude, outFields, extra = {}) {
  return queryLayer(url, latitude, longitude, {
    outFields,
    returnGeometry: "false",
    ...extra,
  });
}

function nearbyQuery(url, latitude, longitude, outFields) {
  return queryLayer(url, latitude, longitude, {
    distance: String(SEARCH_RADIUS_M),
    units: "esriSRUnit_Meter",
    outFields,
    returnGeometry: "true",
    outSR: "4326",
  });
}

function areaResult(features, source, message, fields, status = "intersects") {
  if (!features.length) {
    return noFeatures(
      source,
      `No ${message} was detected at this coordinate.`,
      fields({}),
    );
  }

  return {
    status,
    severity: "RED",
    ...fields(features[0].attributes || {}),
    source,
    message: `A mapped ${message} intersects the candidate coordinate.`,
    verification_required: true,
  };
}

async function checkMaharashtra(latitude, longitude) {
  const urls = QUERY_URLS.maharashtra;
  const [forest, waterbody, river, airport, railway, highway] =
    await Promise.all([
      safeCheck("Maharashtra forest", async () =>
        areaResult(
          await pointQuery(
            urls.forest,
            latitude,
            longitude,
            "DISTRICT,CIRCLE,DIVISION,RANGE,ROUND,BEAT,COMP_NO,COMP_TYPE,MF_TYPE,SANCTUARY,CATEGORY,Status,COMP_AREA,ShpAreaHa,REMARK",
          ),
          "Maharashtra Forest Department / MRSAC",
          "forest compartment",
          (attributes) => ({
            forest_type: attributes.MF_TYPE || attributes.COMP_TYPE,
            district: attributes.DISTRICT,
            circle: attributes.CIRCLE,
            division: attributes.DIVISION,
            range: attributes.RANGE,
            round: attributes.ROUND,
            beat: attributes.BEAT,
            compartment_no: attributes.COMP_NO,
            category: attributes.CATEGORY,
            area_ha: attributes.ShpAreaHa || attributes.COMP_AREA,
          }),
        ),
      ),
      safeCheck("Maharashtra waterbody", async () =>
        areaResult(
          await pointQuery(
            urls.waterbody,
            latitude,
            longitude,
            "WB_CODE,WB_NAME,WB_TYPE,WB_QUALITY,PROJ_NAME,PROJECTID,OFFICEID,REMARK",
          ),
          "MRSAC Smart Village Waterbody",
          "waterbody",
          (attributes) => ({
            waterbody_code: attributes.WB_CODE,
            waterbody_name: attributes.WB_NAME,
            waterbody_type: attributes.WB_TYPE,
            water_quality: attributes.WB_QUALITY,
            project_name: attributes.PROJ_NAME,
          }),
        ),
      ),
      safeCheck("Maharashtra river", async () =>
        areaResult(
          await pointQuery(
            urls.river,
            latitude,
            longitude,
            "RIPCODE,RIVNAME,REMARK",
          ),
          "MRSAC Smart Village River",
          "river area",
          (attributes) => ({
            river_code: attributes.RIPCODE,
            river_name: attributes.RIVNAME || null,
            remark: attributes.REMARK || null,
          }),
        ),
      ),
      safeCheck("MRSAC airport", async () => {
        const features = await nearbyQuery(
          urls.airport,
          latitude,
          longitude,
          "NAME,STNCODE,DVNCODE,DTNCODE,THNCODE,VINCODE,VIL_NAME,GPNCODE",
        );
        const nearest = nearestPoint(features, latitude, longitude);
        const attributes = nearest?.feature.attributes || {};
        return {
          status: nearest ? "nearby" : "not_detected",
          severity: nearest ? "YELLOW" : "GREEN",
          distance_m: nearest ? Math.round(nearest.distance * 100) / 100 : null,
          name: attributes.NAME || null,
          village_name: attributes.VIL_NAME || null,
          district_code: attributes.DTNCODE || null,
          taluka_code: attributes.THNCODE || null,
          source: "MRSAC Smart Village Airport",
          message: nearest
            ? "A mapped airport feature was detected nearby. Aviation clearance must be independently verified."
            : "No mapped airport was detected within the prototype screening distance.",
          verification_required: true,
        };
      }),
      safeCheck("MRSAC railway", async () => {
        const features = await nearbyQuery(
          urls.railway,
          latitude,
          longitude,
          "RL_CODE,RAIL_TYPE,RAIL_DET,DETAIL,VIL_NAME,len_km",
        );
        const nearest = nearestLine(features, latitude, longitude);
        const attributes = nearest?.feature.attributes || {};
        return {
          status: nearest ? "nearby" : "not_detected",
          severity: nearest ? "YELLOW" : "GREEN",
          distance_m: nearest ? Math.round(nearest.distance * 100) / 100 : null,
          rail_code: attributes.RL_CODE || null,
          rail_type: attributes.RAIL_TYPE || null,
          rail_detail: attributes.RAIL_DET || null,
          detail: attributes.DETAIL || null,
          village_name: attributes.VIL_NAME || null,
          length_km: attributes.len_km || null,
          source: "MRSAC Smart Village Railway",
          message: nearest
            ? "A mapped railway line was detected nearby. Railway requirements must be independently verified."
            : "No mapped railway line was detected within the prototype screening distance.",
          verification_required: true,
        };
      }),
      safeCheck("MRSAC National Highway", async () => {
        const features = await nearbyQuery(
          urls.highway,
          latitude,
          longitude,
          "District,Taluka,NH_Validat,Road_Type,Length",
        );
        const nearest = nearestLine(features, latitude, longitude);
        const attributes = nearest?.feature.attributes || {};
        return {
          status: nearest ? "nearby" : "not_detected",
          severity: nearest ? "YELLOW" : "GREEN",
          distance_m: nearest ? Math.round(nearest.distance * 100) / 100 : null,
          district: attributes.District || null,
          taluka: attributes.Taluka || null,
          nh_validation: attributes.NH_Validat || null,
          road_type: attributes.Road_Type || null,
          length: attributes.Length || null,
          source: "MRSAC GatiShakti National Highway",
          message: nearest
            ? "A mapped National Highway was detected nearby. Highway requirements must be independently verified."
            : "No mapped National Highway was detected within the prototype screening distance.",
          verification_required: true,
        };
      }),
    ]);

  return { forest, waterbody, river, airport, railway, highway };
}

async function checkKarnataka(latitude, longitude) {
  const urls = QUERY_URLS.karnataka;
  const [forest, waterbody, river, airport, railway, highway] =
    await Promise.all([
      safeCheck("Karnataka forest", async () =>
        areaResult(
          await pointQuery(
            urls.forest,
            latitude,
            longitude,
            "OBJECTID,ForestClassName,KGISCode,KGISBeatID",
            { where: "1=1" },
          ),
          "Karnataka KGIS KFDC ForestClass",
          "Karnataka forest area",
          (attributes) => ({
            forest_class: attributes.ForestClassName || null,
            kgis_code: attributes.KGISCode || null,
            kgis_beat_id: attributes.KGISBeatID || null,
          }),
        ),
      ),
      safeCheck("Karnataka waterbody", async () =>
        areaResult(
          await pointQuery(
            urls.waterbody,
            latitude,
            longitude,
            "OBJECTID,TankName,KGISTankID,UniqueTankID,Category",
            { where: "1=1" },
          ),
          "Karnataka KGIS Tank Ownership",
          "Karnataka waterbody",
          (attributes) => ({
            tank_name: attributes.TankName || null,
            tank_id: attributes.KGISTankID || null,
            unique_tank_id: attributes.UniqueTankID || null,
            category: attributes.Category || null,
          }),
        ),
      ),
      safeCheck("Karnataka river", async () => {
        const features = await queryLayer(urls.river, latitude, longitude, {
          distance: "500",
          units: "esriSRUnit_Meter",
          outFields:
            "OBJECTID,KGISLULCID,LULC_Code,Name,Remarks,LULC_Desc_1,LULC_Desc_2,LULC_Desc_3,LULC_Desc_4,LULC_Desc_5",
          returnGeometry: "false",
          outSR: "4326",
        });
        const attributes = features[0]?.attributes || {};
        const descriptions = [
          attributes.LULC_Desc_1,
          attributes.LULC_Desc_2,
          attributes.LULC_Desc_3,
          attributes.LULC_Desc_4,
          attributes.LULC_Desc_5,
        ].filter((value) => value && value.trim());
        const description =
          descriptions.find((value) => value.trim().toUpperCase() === "RIVER") ||
          descriptions[0] ||
          null;
        return features.length
          ? {
              status: "intersects",
              severity: "RED",
              river_name: attributes.Name || null,
              lulc_code: attributes.LULC_Code || null,
              lulc_description: description,
              kgis_lulc_id: attributes.KGISLULCID || null,
              remarks: attributes.Remarks || null,
              source: "Karnataka KGIS State Basemap River",
              message:
                "A mapped Karnataka river/water feature occurs within the prototype screening distance.",
              verification_required: true,
            }
          : noFeatures(
              "Karnataka KGIS State Basemap River",
              "No mapped river area was detected within the prototype screening distance.",
              {
                river_name: null,
                lulc_code: null,
                lulc_description: null,
                kgis_lulc_id: null,
                remarks: null,
              },
            );
      }),
      safeCheck("Karnataka airport", async () => {
        const features = await nearbyQuery(
          urls.airport,
          latitude,
          longitude,
          "OBJECTID,KGISAirportID,DepartmentCode,KGISVillageID,KGISWardID,KGISCode,AirportName,KGISTownID,Grid5K_Code",
        );
        const nearest = nearestPoint(features, latitude, longitude);
        const attributes = nearest?.feature.attributes || {};
        return {
          status: nearest ? "nearby" : "not_detected",
          severity: nearest ? "YELLOW" : "GREEN",
          distance_m: nearest ? Math.round(nearest.distance * 100) / 100 : null,
          name: attributes.AirportName || null,
          village_id: attributes.KGISVillageID || null,
          district_code: attributes.KGISWardID || null,
          taluka_code: attributes.KGISTownID || null,
          airport_id: attributes.KGISAirportID || null,
          kgis_code: attributes.KGISCode || null,
          source: "Karnataka KGIS State Basemap Airport",
          message: nearest
            ? "A mapped Karnataka airport feature was detected nearby. Aviation clearance must be independently verified."
            : "No mapped airport was detected within the prototype screening distance.",
          verification_required: true,
        };
      }),
      safeCheck("Karnataka railway", async () => {
        const features = await nearbyQuery(
          urls.railway,
          latitude,
          longitude,
          "OBJECTID,RailwayID,RailwayCode,RailwayType,RailwayTrackType,AdditionalInformation,Length_Km",
        );
        const nearest = nearestLine(features, latitude, longitude);
        const attributes = nearest?.feature.attributes || {};
        const intersects = nearest && nearest.distance <= 1;
        return {
          status: intersects ? "intersects" : nearest ? "nearby" : "not_detected",
          severity: intersects ? "RED" : nearest ? "YELLOW" : "GREEN",
          distance_m: nearest ? Math.round(nearest.distance * 100) / 100 : null,
          railway_type: attributes.RailwayType || null,
          track_type: attributes.RailwayTrackType || null,
          railway_code: attributes.RailwayCode || null,
          length_km: attributes.Length_Km || null,
          source: "Karnataka KGIS Railway",
          message: nearest
            ? intersects
              ? "The candidate location intersects a mapped Karnataka railway line."
              : "A mapped Karnataka railway line was detected nearby. Railway requirements must be independently verified."
            : "No mapped Karnataka railway line was detected within the prototype screening distance.",
          verification_required: true,
        };
      }),
      safeCheck("Karnataka National Highway", async () => {
        const features = await nearbyQuery(
          urls.highway,
          latitude,
          longitude,
          "OBJECTID,KGIS_RoadType,KGIS_RoadCategory,RoadDetails,RoadName,ROW,MaintainedBy",
        );
        const nearest = nearestLine(features, latitude, longitude);
        const attributes = nearest?.feature.attributes || {};
        const intersects = nearest && nearest.distance <= 1;
        return {
          status: intersects ? "intersects" : nearest ? "nearby" : "not_detected",
          severity: intersects ? "RED" : nearest ? "YELLOW" : "GREEN",
          distance_m: nearest ? Math.round(nearest.distance * 100) / 100 : null,
          highway: attributes.RoadDetails || null,
          road_details: attributes.RoadName || attributes.RoadDetails || null,
          row: attributes.ROW || null,
          maintained_by: attributes.MaintainedBy || null,
          road_id: attributes.OBJECTID || null,
          road_unique_id: attributes.KGIS_RoadCategory || null,
          source: "Karnataka KGIS National Highway",
          message: nearest
            ? intersects
              ? "The candidate location intersects a mapped Karnataka National Highway."
              : "A mapped Karnataka National Highway was detected nearby. Highway requirements must be independently verified."
            : "No mapped Karnataka National Highway was detected within the prototype screening distance.",
          verification_required: true,
        };
      }),
    ]);

  return { forest, waterbody, river, airport, railway, highway };
}

export async function fetchBrowserProviderChecks(latitude, longitude, state) {
  const normalizedState = state?.trim().toLowerCase();
  if (normalizedState === "karnataka") {
    return checkKarnataka(latitude, longitude);
  }
  if (normalizedState === "maharashtra") {
    return checkMaharashtra(latitude, longitude);
  }

  throw new Error(`No GIS provider checks are available for ${state || "this state"}.`);
}

export function updateScreeningSummary(data) {
  const constraints = data.constraints || {};
  const red = [];
  const yellow = [];
  const unknown = [];

  for (const [name, result] of Object.entries(constraints)) {
    const severity = String(result?.severity || "").toUpperCase();
    const status = String(result?.status || "").toLowerCase();

    if (severity === "RED") {
      red.push(name);
    } else if (severity === "YELLOW" || ["unknown", "error"].includes(status)) {
      yellow.push(name);
      if (["unknown", "error"].includes(status)) unknown.push(name);
    }
  }

  const screening = red.length
    ? {
        status: "high_risk",
        severity: "RED",
        message: "One or more mapped constraints intersect the candidate location.",
      }
    : yellow.length
      ? {
          status: "review_required",
          severity: "YELLOW",
          message:
            "One or more mapped constraints were detected nearby or could not be fully evaluated. Further verification is required.",
        }
      : {
          status: "no_major_constraint",
          severity: "GREEN",
          message:
            "No major mapped screening constraint was detected within the prototype screening criteria.",
        };

  data.screening = {
    ...screening,
    red_constraints: red,
    yellow_constraints: yellow,
    unknown_constraints: unknown,
    verification_required: true,
  };
  data.summary = {
    overall_status: screening.status,
    severity: screening.severity,
    constraints_checked: Object.keys(constraints).length,
    red_count: Object.values(constraints).filter(
      (item) => String(item?.severity).toUpperCase() === "RED",
    ).length,
    yellow_count: Object.values(constraints).filter(
      (item) => String(item?.severity).toUpperCase() === "YELLOW",
    ).length,
    green_count: Object.values(constraints).filter(
      (item) => String(item?.severity).toUpperCase() === "GREEN",
    ).length,
  };
  return data;
}
