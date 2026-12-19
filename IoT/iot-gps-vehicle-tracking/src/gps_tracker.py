
import gps
import time
import logging
import signal
import sys
from datetime import datetime, timezone

from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable

from ISStreamer.Streamer import Streamer


# ==========================================
# CONFIGURATION
# ==========================================

BUCKET_NAME = "put your own"
BUCKET_KEY = "put your own"
ACCESS_KEY = "put your own"

GPS_UPDATE_INTERVAL = 0.1
GEOCODE_INTERVAL = 60       # Reverse geocode once per minute
GPS_RECONNECT_DELAY = 5
GEOCODER_TIMEOUT = 10

GPS_SPEED_TO_KMH = 3.6


# ==========================================
# LOGGING CONFIGURATION
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# ==========================================
# INITIALISE SERVICES
# ==========================================

geolocator = Nominatim(
    user_agent="Live-GPS-Tracking-Project"
)

streamer = Streamer(
    bucket_name=BUCKET_NAME,
    bucket_key=BUCKET_KEY,
    access_key=ACCESS_KEY
)

gps_session = None
running = True
last_geocode_time = 0
last_coordinates = None


# ==========================================
# GRACEFUL SHUTDOWN
# ==========================================

def shutdown(signum=None, frame=None):
    global running
    running = False
    logger.info("Shutting down GPS tracker...")


signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)


# ==========================================
# GPS CONNECTION
# ==========================================

def connect_gps():
    """Connect to GPSD."""

    session = gps.gps(mode=gps.WATCH_ENABLE)

    session.stream(
        gps.WATCH_ENABLE | gps.WATCH_NEWSTYLE
    )

    logger.info("Connected to GPSD.")

    return session


# ==========================================
# REVERSE GEOCODING
# ==========================================

def reverse_geocode(latitude, longitude):
    """Convert GPS coordinates into a physical address."""

    global last_geocode_time, last_coordinates

    current_time = time.monotonic()

    if current_time - last_geocode_time < GEOCODE_INTERVAL:
        return None

    coordinates = f"{latitude},{longitude}"

    try:
        location = geolocator.reverse(
            coordinates,
            timeout=GEOCODER_TIMEOUT
        )

        last_geocode_time = current_time
        last_coordinates = coordinates

        if location:
            return location.address

    except (GeocoderTimedOut, GeocoderUnavailable) as error:
        logger.warning("Geocoding failed: %s", error)

    except Exception:
        logger.exception("Unexpected geocoding error")

    return None


# ==========================================
# PROCESS GPS DATA
# ==========================================

def process_gps_data(data):

    if data.get("class") != "TPV":
        return

    gps_data = {}

    latitude = data.get("lat")
    longitude = data.get("lon")

    # Coordinates
    if latitude is not None and longitude is not None:

        gps_data["Location"] = f"{latitude},{longitude}"

        logger.info("Latitude: %s", latitude)
        logger.info("Longitude: %s", longitude)

        # Reverse geocoding
        address = reverse_geocode(latitude, longitude)

        if address:
            gps_data["Vehicle is located at"] = address
            logger.info("Address: %s", address)

    # Speed: GPSD reports speed in metres per second.
    speed = data.get("speed")

    if speed is not None:

        speed_kmh = speed * GPS_SPEED_TO_KMH

        gps_data["Speed of the vehicle"] = speed_kmh

        logger.info(
            "Vehicle speed: %.2f km/h",
            speed_kmh
        )

    # Altitude
    altitude = data.get("alt")

    if altitude is not None:

        gps_data["Altitude"] = altitude

        logger.info(
            "Altitude: %.2f metres",
            altitude
        )

    # GPS timestamp
    gps_time = data.get("time")

    if gps_time is not None:

        gps_data["Time"] = gps_time

        logger.info("GPS time: %s", gps_time)

    # Publish available GPS information
    for key, value in gps_data.items():

        try:
            streamer.log(key, value)

        except Exception:
            logger.exception(
                "Failed to publish %s",
                key
            )


# ==========================================
# MAIN GPS TRACKING LOOP
# ==========================================

def main():

    global gps_session

    logger.info("Starting Live GPS Tracking...")

    while running:

        try:

            if gps_session is None:
                gps_session = connect_gps()

            raw_data = gps_session.next()

            if raw_data:
                process_gps_data(raw_data)

            time.sleep(GPS_UPDATE_INTERVAL)

        except StopIteration:

            logger.warning(
                "GPSD terminated. Reconnecting..."
            )

            gps_session = None

            time.sleep(GPS_RECONNECT_DELAY)

        except (ConnectionError, OSError):

            logger.exception(
                "GPS connection lost."
            )

            gps_session = None

            time.sleep(GPS_RECONNECT_DELAY)

        except Exception:

            logger.exception(
                "Unexpected error in GPS tracking loop."
            )

            time.sleep(1)

    logger.info("GPS tracking stopped.")


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:
        main()

    finally:

        try:
            streamer.close()
            logger.info("Streamer closed.")

        except Exception:
            logger.exception(
                "Error closing streamer."
            )

        logger.info("Application terminated.")
