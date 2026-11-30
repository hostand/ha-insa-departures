"""Constants for the INSA Departures integration."""

DOMAIN = "insa_departures"

# INSA journey planner (NASA GmbH, Saxony-Anhalt): HAFAS "mgate" endpoint and the public client the INSA apps use.
API_URL = "https://reiseauskunft.insa.de/bin/mgate.exe"
API_CLIENT = {"type": "IPH", "id": "NASA", "v": "4000200", "name": "nasaPROD"}
API_AUTH = {"type": "AID", "aid": "nasa-apps"}
API_VERSION = "1.39"

CONF_STOP_ID = "stop_id"          # HAFAS extId, e.g. "5582"
CONF_STOP_NAME = "stop_name"      # e.g. "Gatersleben, Institut"
CONF_LINES = "lines"              # optional filter: line numbers, comma separated ("235, 145")
CONF_DIRECTION = "direction"      # optional filter: text the destination must contain
CONF_MAX_DEPARTURES = "max_departures"
CONF_WALK_MINUTES = "walk_minutes"  # leave out departures sooner than this
CONF_SCAN_SECONDS = "scan_seconds"

DEFAULT_MAX_DEPARTURES = 10
DEFAULT_WALK_MINUTES = 0
DEFAULT_SCAN_SECONDS = 120
WINDOW_MINUTES = 720  # how far ahead to ask: buses can be hours apart at night
