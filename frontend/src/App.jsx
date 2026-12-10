import { useState, useEffect } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  useMap,
  useMapEvents,
} from "react-leaflet";

import "leaflet/dist/leaflet.css";
import L from "leaflet";
import {
  fetchBrowserProviderChecks,
  updateScreeningSummary,
} from "./gisProviderChecks";
import "./App.css";

/* =========================================================
   LEAFLET MARKER FIX
========================================================= */

delete L.Icon.Default.prototype._getIconUrl;

L.Icon.Default.mergeOptions({
  iconRetinaUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",

  iconUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",

  shadowUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});


/* =========================================================
   DEFAULT LOCATION
========================================================= */

const DEFAULT_LOCATION = [12.9716, 77.5946];
const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";


/* =========================================================
   SIMPLE SVG ICON
   No lucide-react dependency required.
========================================================= */

function Icon({ type, size = 18 }) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.7,
    strokeLinecap: "round",
    strokeLinejoin: "round",
  };

  switch (type) {
    case "map":
      return (
        <svg {...common}>
          <path d="M9 18 3.8 20.5V5.5L9 3l6 3 5.2-2.5v15L15 21l-6-3Z" />
          <path d="M9 3v15" />
          <path d="M15 6v15" />
        </svg>
      );

    case "grid":
      return (
        <svg {...common}>
          <rect x="4" y="4" width="6" height="6" rx="1" />
          <rect x="14" y="4" width="6" height="6" rx="1" />
          <rect x="4" y="14" width="6" height="6" rx="1" />
          <rect x="14" y="14" width="6" height="6" rx="1" />
        </svg>
      );

    case "folder":
      return (
        <svg {...common}>
          <path d="M3.5 6.5h6l2 2h9v9a2 2 0 0 1-2 2h-15Z" />
          <path d="M3.5 6.5v-1a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v1" />
        </svg>
      );

    case "file":
      return (
        <svg {...common}>
          <path d="M6 3h8l4 4v14H6Z" />
          <path d="M14 3v5h5" />
          <path d="M9 13h6" />
          <path d="M9 17h6" />
        </svg>
      );

    case "database":
      return (
        <svg {...common}>
          <ellipse cx="12" cy="5" rx="7" ry="3" />
          <path d="M5 5v7c0 1.7 3.1 3 7 3s7-1.3 7-3V5" />
          <path d="M5 12v7c0 1.7 3.1 3 7 3s7-1.3 7-3v-7" />
        </svg>
      );

    case "settings":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="3" />
          <path d="M19.4 15a1.8 1.8 0 0 0 .3 2l.1.1-1.8 1.8-.1-.1a1.8 1.8 0 0 0-2-.3 1.8 1.8 0 0 0-1.1 1.7v.2h-2.6v-.2a1.8 1.8 0 0 0-1.1-1.7 1.8 1.8 0 0 0-2 .3l-.1.1-1.8-1.8.1-.1a1.8 1.8 0 0 0 .3-2 1.8 1.8 0 0 0-1.7-1.1h-.2v-2.6h.2a1.8 1.8 0 0 0 1.7-1.1 1.8 1.8 0 0 0-.3-2l-.1-.1 1.8-1.8.1.1a1.8 1.8 0 0 0 2 .3A1.8 1.8 0 0 0 12.2 5v-.2h2.6V5a1.8 1.8 0 0 0 1.1 1.7 1.8 1.8 0 0 0 2-.3l.1-.1 1.8 1.8-.1.1a1.8 1.8 0 0 0-.3 2 1.8 1.8 0 0 0 1.7 1.1h.2v2.6h-.2a1.8 1.8 0 0 0-1.7 1.1Z" />
        </svg>
      );

    case "activity":
      return (
        <svg {...common}>
          <path d="M3 12h4l2.2-6 4.2 12 2.2-6H21" />
        </svg>
      );

    case "pin":
      return (
        <svg {...common}>
          <path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z" />
          <circle cx="12" cy="10" r="2.5" />
        </svg>
      );

    case "chevron":
      return (
        <svg {...common}>
          <path d="m9 18 6-6-6-6" />
        </svg>
      );

    case "chevron-left":
      return (
        <svg {...common}>
          <path d="m15 18-6-6 6-6" />
        </svg>
      );

    case "info":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5" />
          <path d="M12 8h.01" />
        </svg>
      );

    case "wind":
      return (
        <svg {...common}>
          <path d="M3 8h10a2.5 2.5 0 1 0-2.5-2.5" />
          <path d="M3 12h15a2.5 2.5 0 1 1-2.5 2.5" />
          <path d="M3 16h8" />
        </svg>
      );

    case "terrain":
      return (
        <svg {...common}>
          <path d="m3 19 6-9 4 5 3-4 5 8" />
          <path d="M3 19h18" />
        </svg>
      );

    case "water":
      return (
        <svg {...common}>
          <path d="M12 3s6 6.3 6 11a6 6 0 0 1-12 0c0-4.7 6-11 6-11Z" />
        </svg>
      );

    case "rail":
      return (
        <svg {...common}>
          <path d="M7 3h10l2 15H5L7 3Z" />
          <path d="M8 7h8" />
          <path d="M7 11h10" />
          <path d="m8 18-2 3" />
          <path d="m16 18 2 3" />
        </svg>
      );

    case "road":
      return (
        <svg {...common}>
          <path d="M8 3 4 21" />
          <path d="M16 3 20 21" />
          <path d="M12 4v3" />
          <path d="M12 10v4" />
          <path d="M12 17v3" />
        </svg>
      );

    case "airport":
      return (
        <svg {...common}>
          <path d="m3 14 7-2V5a2 2 0 0 1 4 0v7l7 2v2l-7-1v4l2 1v1H8v-1l2-1v-4l-7 1v-2Z" />
        </svg>
      );

    default:
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="8" />
        </svg>
      );
  }
}


/* =========================================================
   MAP CLICK HANDLER
========================================================= */

function LocationPicker({ onSelect }) {
  useMapEvents({
    click(e) {
      onSelect([e.latlng.lat, e.latlng.lng]);
    },
  });

  return null;
}


/* =========================================================
   MAP CENTER UPDATER
========================================================= */

function MapCenterUpdater({ position }) {
  const map = useMap();

  useEffect(() => {
    map.flyTo(position, Math.max(map.getZoom(), 11), {
      duration: 0.7,
    });
  }, [position, map]);

  return null;
}


/* =========================================================
   APP
========================================================= */

function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const [position, setPosition] =
    useState(DEFAULT_LOCATION);

  const [latitude, setLatitude] =
    useState("12.9716");

  const [longitude, setLongitude] =
    useState("77.5946");

  const [loading, setLoading] =
    useState(false);

  const [result, setResult] =
    useState(null);

  const [error, setError] =
    useState("");


  /* -------------------------------------------------------
     MAP / LOCATION
  ------------------------------------------------------- */

  const selectLocation = ([lat, lng]) => {
    setPosition([lat, lng]);

    setLatitude(lat.toFixed(6));
    setLongitude(lng.toFixed(6));
  };


  /* -------------------------------------------------------
     ANALYZE
  ------------------------------------------------------- */

  const analyzeLocation = async () => {
    const lat = Number(latitude);
    const lng = Number(longitude);

    if (
      !Number.isFinite(lat) ||
      !Number.isFinite(lng)
    ) {
      setError(
        "Please enter valid latitude and longitude."
      );
      return;
    }

    if (lat < -90 || lat > 90) {
      setError(
        "Latitude must be between -90 and 90."
      );
      return;
    }

    if (lng < -180 || lng > 180) {
      setError(
        "Longitude must be between -180 and 180."
      );
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        `${API_BASE_URL}/analyze-location`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            latitude: lat,
            longitude: lng,
            browser_provider_checks: import.meta.env.PROD,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data?.detail
            ? typeof data.detail === "string"
              ? data.detail
              : JSON.stringify(data.detail)
            : "Unable to analyze location."
        );
      }

      if (
        import.meta.env.PROD &&
        data.status === "success" &&
        data.administrative?.state
      ) {
        const providerResults = await fetchBrowserProviderChecks(
          lat,
          lng,
          data.administrative.state,
        );
        data.constraints = {
          ...data.constraints,
          ...providerResults,
        };
        updateScreeningSummary(data);
      }

      setResult(data);

      setPosition([lat, lng]);

      window.scrollTo({
        top: 0,
        behavior: "smooth",
      });

    } catch (err) {
      setError(
        err.message ||
          "Unable to connect to WindIntel backend."
      );
    } finally {
      setLoading(false);
    }
  };


  /* -------------------------------------------------------
     SUMMARY
  ------------------------------------------------------- */

  const constraints =
    result?.constraints || {};

  const constraintItems =
    Object.entries(constraints);


  const calculatedCounts = {
    green: constraintItems.filter(
      ([, item]) =>
        String(item?.severity).toUpperCase() ===
        "GREEN"
    ).length,

    yellow: constraintItems.filter(
      ([, item]) =>
        String(item?.severity).toUpperCase() ===
        "YELLOW"
    ).length,

    red: constraintItems.filter(
      ([, item]) =>
        String(item?.severity).toUpperCase() ===
        "RED"
    ).length,
  };


  const severity =
    String(
      result?.summary?.severity ||
        result?.screening?.severity ||
        "GREEN"
    ).toLowerCase();


  return (
    <div
      className={`windintel-app ${
        sidebarCollapsed
          ? "sidebar-is-collapsed"
          : ""
      }`}
    >

      {/* ==================================================
          SIDEBAR
      ================================================== */}

      <aside
        className={`windintel-sidebar ${
          sidebarCollapsed
            ? "collapsed"
            : ""
        }`}
      >

        {/* BRAND */}

        <div className="sidebar-brand">

          <div className="windintel-logo">
            W
          </div>

          {!sidebarCollapsed && (
            <div className="brand-copy">
              <strong>WindIntel</strong>
              <span>
                Renewable Intelligence
              </span>
            </div>
          )}

          <button
            className="sidebar-collapse"
            onClick={() =>
              setSidebarCollapsed(
                !sidebarCollapsed
              )
            }
            aria-label="Toggle sidebar"
          >
            <Icon
              type={
                sidebarCollapsed
                  ? "chevron"
                  : "chevron-left"
              }
              size={14}
            />
          </button>

        </div>


        {/* NAVIGATION */}

        <div className="sidebar-section-label">
          WORKSPACE
        </div>

        <nav className="sidebar-nav">

          <button className="nav-link active">

            <span className="nav-link-icon">
              <Icon
                type="map"
                size={17}
              />
            </span>

            {!sidebarCollapsed && (
              <>
                <span>
                  Site Screening
                </span>

                <i className="nav-active-dot" />
              </>
            )}

          </button>


          <button className="nav-link">

            <span className="nav-link-icon">
              <Icon
                type="grid"
                size={17}
              />
            </span>

            {!sidebarCollapsed && (
              <span>
                Dashboard
              </span>
            )}

          </button>


          <button className="nav-link">

            <span className="nav-link-icon">
              <Icon
                type="folder"
                size={17}
              />
            </span>

            {!sidebarCollapsed && (
              <span>
                Projects
              </span>
            )}

          </button>


          <button className="nav-link">

            <span className="nav-link-icon">
              <Icon
                type="file"
                size={17}
              />
            </span>

            {!sidebarCollapsed && (
              <span>
                Reports
              </span>
            )}

          </button>


          <button className="nav-link">

            <span className="nav-link-icon">
              <Icon
                type="database"
                size={17}
              />
            </span>

            {!sidebarCollapsed && (
              <span>
                Data Layers
              </span>
            )}

          </button>


          <button className="nav-link">

            <span className="nav-link-icon">
              <Icon
                type="settings"
                size={17}
              />
            </span>

            {!sidebarCollapsed && (
              <span>
                Settings
              </span>
            )}

          </button>

        </nav>


        {/* SIDEBAR BOTTOM */}

        {!sidebarCollapsed && (
          <div className="sidebar-bottom">

            <div className="supported-card">

              <div className="sidebar-mini-title">
                CURRENTLY SUPPORTED
              </div>

              <div className="supported-state">
                <i />
                Maharashtra
              </div>

              <div className="supported-state">
                <i />
                Karnataka
              </div>

            </div>


            <div className="intelligence-card">

              <div className="intelligence-icon">
                <Icon
                  type="activity"
                  size={17}
                />
              </div>

              <div>
                <strong>
                  Site intelligence
                </strong>

                <span>
                  Data-driven renewable
                  energy screening.
                </span>
              </div>

            </div>


            <div className="sidebar-footer">
              © 2026 WindIntel
            </div>

          </div>
        )}

      </aside>


      {/* ==================================================
          MAIN
      ================================================== */}

      <main className="windintel-main">

        <div className="main-inner">


          {/* ==================================================
              TOP BAR
          ================================================== */}

          <header className="topbar">

            <div className="topbar-left">

              <div className="platform-label">
                SITE INTELLIGENCE PLATFORM
              </div>

              <div className="page-title">
                Renewable Site Screening
              </div>

            </div>


            <div className="topbar-right">

              <div className="system-status">

                <span className="status-light" />

                <div>
                  <small>
                    SYSTEM STATUS
                  </small>

                  <strong>
                    All services operational
                  </strong>
                </div>

              </div>


              <div className="supported-pill">

                <span>
                  SUPPORTED
                </span>

                <strong>
                  MH · KA
                </strong>

              </div>

            </div>

          </header>


          {/* ==================================================
              HERO
          ================================================== */}

          <section className="hero">

            <div className="hero-grid-pattern" />

            <div className="hero-glow hero-glow-one" />
            <div className="hero-glow hero-glow-two" />

            <div className="hero-content">

              <div className="hero-eyebrow">
                <span className="eyebrow-dot" />
                LOCATION INTELLIGENCE
              </div>

              <h1>
                Evaluate a{" "}
                <span>
                  renewable-energy
                </span>{" "}
                site
              </h1>

              <p>
                Screen terrain, wind, land
                characteristics and mapped
                environmental & infrastructure
                constraints before detailed
                assessment.
              </p>

            </div>

            <div className="hero-decoration">
              <div className="orbit orbit-one" />
              <div className="orbit orbit-two" />
              <div className="orbit-core" />
            </div>

          </section>


          {/* ==================================================
              LOCATION + MAP
          ================================================== */}

          <section className="analysis-grid">


            {/* LOCATION CARD */}

            <div className="location-card">

              <div className="card-top">

                <div className="step-badge">
                  01
                </div>

                <div>

                  <div className="card-eyebrow">
                    LOCATION
                  </div>

                  <h2>
                    Choose a location
                  </h2>

                  <p>
                    Enter coordinates or
                    select a point directly
                    on the map.
                  </p>

                </div>

              </div>


              <div className="coordinate-grid">

                <div className="input-group">

                  <label>
                    LATITUDE
                  </label>

                  <div className="input-wrapper">

                    <span>
                      LAT
                    </span>

                    <input
                      type="number"
                      step="any"
                      value={latitude}
                      onChange={(e) =>
                        setLatitude(
                          e.target.value
                        )
                      }
                    />

                  </div>

                </div>


                <div className="input-group">

                  <label>
                    LONGITUDE
                  </label>

                  <div className="input-wrapper">

                    <span>
                      LNG
                    </span>

                    <input
                      type="number"
                      step="any"
                      value={longitude}
                      onChange={(e) =>
                        setLongitude(
                          e.target.value
                        )
                      }
                    />

                  </div>

                </div>

              </div>


              <button
                className="analyze-button"
                onClick={analyzeLocation}
                disabled={loading}
              >

                <span>
                  {loading
                    ? "Analyzing site..."
                    : "Analyze Site"}
                </span>

                {!loading && (
                  <Icon
                    type="chevron"
                    size={16}
                  />
                )}

              </button>


              {error && (
                <div className="error-box">

                  <Icon
                    type="info"
                    size={15}
                  />

                  <span>
                    {error}
                  </span>

                </div>
              )}


              <div className="selected-location">

                <div className="selected-icon">
                  <Icon
                    type="pin"
                    size={18}
                  />
                </div>

                <div className="selected-content">

                  <div className="selected-label">
                    SELECTED LOCATION
                  </div>

                  <strong>
                    {Number(latitude).toFixed(6)}
                    <span>,</span>{" "}
                    {Number(longitude).toFixed(6)}
                  </strong>

                  <small>
                    WGS84 · Decimal degrees
                  </small>

                </div>

              </div>


              <div className="map-instruction">

                <span className="instruction-icon">
                  <Icon
                    type="info"
                    size={12}
                  />
                </span>

                Click anywhere on the map
                to select a new site.

              </div>

            </div>


            {/* MAP */}

            <div className="map-card">

              <div className="map-header">

                <div>

                  <div className="map-eyebrow">
                    LOCATION
                  </div>

                  <h2>
                    Site map
                  </h2>

                </div>


                <div className="map-coordinate-pill">

                  <Icon
                    type="pin"
                    size={12}
                  />

                  {Number(latitude).toFixed(4)}
                  {" · "}
                  {Number(longitude).toFixed(4)}

                </div>

              </div>


              <div className="map-container">

                <MapContainer
                  center={DEFAULT_LOCATION}
                  zoom={11}
                  className="leaflet-map"
                  scrollWheelZoom={true}
                >

                  <TileLayer
                    attribution="&copy; OpenStreetMap contributors"
                    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  />

                  <LocationPicker
                    onSelect={selectLocation}
                  />

                  <MapCenterUpdater
                    position={position}
                  />

                  <Marker position={position}>

                    <Popup>
                      <strong>
                        WindIntel candidate site
                      </strong>

                      <br />

                      {position[0].toFixed(6)}
                      {", "}
                      {position[1].toFixed(6)}

                    </Popup>

                  </Marker>

                </MapContainer>


                <div className="map-overlay">

                  <span className="map-live-dot" />

                  Interactive GIS

                </div>

              </div>

            </div>

          </section>


          {/* ==================================================
              RESULTS
          ================================================== */}

          {result && (
            <section className="results-section">


              {/* OVERALL */}

              <div
                className={`overall-result ${severity}`}
              >

                <div className="overall-copy">

                  <div className="result-eyebrow">
                    SCREENING RESULT
                  </div>

                  <h2>
                    {formatText(
                      result.summary
                        ?.overall_status ||
                        result.screening
                          ?.status ||
                        "review_required"
                    )}
                  </h2>

                  <p>
                    {result.screening
                      ?.message ||
                      "Screening completed."}
                  </p>

                </div>


                <div className="result-counts">

                  <ResultCount
                    value={
                      result.summary
                        ?.green_count ??
                      calculatedCounts.green
                    }
                    label="Green"
                    type="green"
                  />

                  <ResultCount
                    value={
                      result.summary
                        ?.yellow_count ??
                      calculatedCounts.yellow
                    }
                    label="Yellow"
                    type="yellow"
                  />

                  <ResultCount
                    value={
                      result.summary
                        ?.red_count ??
                      calculatedCounts.red
                    }
                    label="Red"
                    type="red"
                  />

                </div>

              </div>


              {/* SITE METRICS */}

              <div className="site-metrics">

                <Metric
                  label="STATE"
                  value={
                    result.administrative
                      ?.state || "—"
                  }
                />

                <Metric
                  label="DISTRICT"
                  value={
                    result.administrative
                      ?.district || "—"
                  }
                />

                <Metric
                  label="WIND"
                  value={
                    result.wind
                      ?.speed_mps != null
                      ? `${result.wind.speed_mps.toFixed(
                          2
                        )} m/s`
                      : "—"
                  }
                  icon="wind"
                />

                <Metric
                  label="ELEVATION"
                  value={
                    result.terrain
                      ?.elevation_m != null
                      ? `${result.terrain.elevation_m.toFixed(
                          1
                        )} m`
                      : "—"
                  }
                  icon="terrain"
                />

                <Metric
                  label="SLOPE"
                  value={
                    result.terrain
                      ?.slope_deg != null
                      ? `${result.terrain.slope_deg.toFixed(
                          2
                        )}°`
                      : "—"
                  }
                />

                <Metric
                  label="LAND"
                  value={
                    result.land
                      ?.class_name || "—"
                  }
                />

              </div>


              {/* CONSTRAINTS */}

              <div className="section-heading">

                <div>

                  <div className="section-eyebrow">
                    RISK & CONSTRAINT ANALYSIS
                  </div>

                  <h2>
                    Site constraints
                  </h2>

                </div>

                <span>
                  {constraintItems.length}
                  {" "}checks evaluated
                </span>

              </div>


              <div className="constraint-grid">

                {constraintItems.map(
                  ([name, data]) => (
                    <ConstraintCard
                      key={name}
                      name={name}
                      data={data}
                    />
                  )
                )}

              </div>


              {/* VERIFICATION NOTE */}

              <div className="verification-note">

                <div className="verification-icon">
                  <Icon
                    type="info"
                    size={18}
                  />
                </div>

                <div>

                  <strong>
                    Verification required
                  </strong>

                  <p>
                    WindIntel provides
                    preliminary site screening
                    using mapped datasets.
                    Results do not replace
                    statutory approvals,
                    surveys, environmental
                    clearances or engineering
                    assessments.
                  </p>

                </div>

              </div>

            </section>
          )}


          {!result && (
            <div className="empty-state">

              <div className="empty-icon">
                <Icon
                  type="activity"
                  size={24}
                />
              </div>

              <div>
                <strong>
                  Ready for site analysis
                </strong>

                <span>
                  Choose a location above
                  and run the screening
                  engine to see terrain,
                  wind and constraint
                  intelligence.
                </span>
              </div>

            </div>
          )}

        </div>

      </main>

    </div>
  );
}


/* =========================================================
   RESULT COUNT
========================================================= */

function ResultCount({
  value,
  label,
  type,
}) {
  return (
    <div className={`result-count ${type}`}>

      <strong>
        {value}
      </strong>

      <span>
        {label}
      </span>

    </div>
  );
}


/* =========================================================
   METRIC
========================================================= */

function Metric({
  label,
  value,
  icon,
}) {
  return (
    <div className="metric">

      {icon && (
        <div className="metric-icon">
          <Icon
            type={icon}
            size={15}
          />
        </div>
      )}

      <span>
        {label}
      </span>

      <strong>
        {value}
      </strong>

    </div>
  );
}


/* =========================================================
   CONSTRAINT CARD
========================================================= */

function ConstraintCard({
  name,
  data,
}) {
  const severity =
    String(
      data?.severity || "UNKNOWN"
    ).toLowerCase();

  const iconMap = {
    protected_area: "terrain",
    forest: "terrain",
    waterbody: "water",
    river: "water",
    airport: "airport",
    railway: "rail",
    highway: "road",
  };

  return (
    <article
      className={`constraint-card ${severity}`}
    >

      <div className="constraint-top">

        <div className="constraint-icon">
          <Icon
            type={
              iconMap[name] ||
              "info"
            }
            size={18}
          />
        </div>

        <span className="constraint-status">
          {data?.severity ||
            "UNKNOWN"}
        </span>

      </div>


      <h3>
        {formatText(name)}
      </h3>


      <p>
        {data?.message ||
          "No additional information available."}
      </p>


      {data?.distance_m != null && (
        <div className="constraint-distance">

          <span>
            DISTANCE
          </span>

          <strong>
            {Number(
              data.distance_m
            ).toFixed(2)}
            {" "}m
          </strong>

        </div>
      )}


      <ConstraintDetails
        data={data}
        name={name}
      />

    </article>
  );
}


/* =========================================================
   CONSTRAINT DETAILS
========================================================= */

function ConstraintDetails({
  data,
  name,
}) {
  const fields = [];

  if (name === "airport") {
    if (data?.name)
      fields.push([
        "Airport",
        data.name,
      ]);

    if (data?.airport_id)
      fields.push([
        "Airport ID",
        data.airport_id,
      ]);
  }

  if (name === "railway") {
    if (data?.railway_type)
      fields.push([
        "Type",
        data.railway_type,
      ]);

    if (data?.track_type)
      fields.push([
        "Track",
        data.track_type,
      ]);
  }

  if (name === "highway") {
    if (data?.highway)
      fields.push([
        "Highway",
        data.highway,
      ]);

    if (data?.maintained_by)
      fields.push([
        "Maintained by",
        data.maintained_by,
      ]);
  }

  if (name === "forest") {
    if (data?.forest_type)
      fields.push([
        "Forest type",
        data.forest_type,
      ]);

    if (data?.district)
      fields.push([
        "District",
        data.district,
      ]);
  }

  if (name === "waterbody") {
    if (data?.waterbody_name)
      fields.push([
        "Name",
        data.waterbody_name,
      ]);

    if (data?.waterbody_type)
      fields.push([
        "Type",
        data.waterbody_type,
      ]);
  }

  if (name === "river") {
    if (data?.river_name)
      fields.push([
        "River",
        data.river_name,
      ]);
  }

  if (fields.length === 0) {
    return null;
  }

  return (
    <div className="constraint-details">

      {fields
        .slice(0, 2)
        .map(([label, value]) => (
          <div
            className="constraint-detail"
            key={label}
          >

            <span>
              {label}
            </span>

            <strong>
              {String(value)}
            </strong>

          </div>
        ))}

    </div>
  );
}


/* =========================================================
   TEXT FORMATTER
========================================================= */

function formatText(value) {
  if (!value) return "";

  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (c) =>
      c.toUpperCase()
    );
}


export default App;