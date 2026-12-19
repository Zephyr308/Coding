
import gps
import time
import logging
import signal
import queue
import threading

from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable

from ISStreamer.Streamer import Streamer


# ==========================================
# CONFIGURATION
# ==========================================

BUCKET_NAME = "YOUR_BUCKET_NAME"
BUCKET_KEY = "YOUR_BUCKET_KEY"
ACCESS_KEY = "YOUR_ACCESS_KEY"

GPS_UPDATE_INTERVAL = 0.1
GPS_RECONNECT_DELAY = 3

GEOCODE_INTERVAL = 60
GEOCODER_TIMEOUT = 10

GPS_SPEED_CONVERSION = 3.6

QUEUE_SIZE = 1000

running = threading.Event()
running.set()


# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# ==========================================
# DATA QUEUE
# ==========================================

data_queue = queue.Queue(maxsize=QUEUE_SIZE)


def enqueue_data(key, value):

    try:
        data_queue.put_nowait((key, value))

    except queue.Full:

        logger.warning(
            "Data queue full. Dropping oldest queued item."
        )

        try:
            data_queue.get_nowait()
            data_queue.task_done()
        except queue.Empty:
            pass

        try:
            data_queue.put_nowait((key, value))
        except queue.Full:
            logger.error("Unable to queue GPS data.")


# ==========================================
# SHUTDOWN
# ==========================================

def shutdown(signum, frame):

    logger.info("Stopping GPS tracking...")
    running.clear()


signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)


# ==========================================
# INITIALISE GEOCODER
# ==========================================

geolocator = Nominatim(
    user_agent="Live-GPS-Tracking-Project"
)


# ==========================================
# GPS CONNECTION
# ==========================================

def connect_gps():

    session = gps.gps(
        mode=gps.WATCH_ENABLE
    )

    session.stream(
        gps.WATCH_ENABLE | gps.WATCH_NEWSTYLE
    )

    logger.info("GPSD connected successfully.")

    return session


# ==========================================
# REVERSE GEOCODING
# ==========================================

def reverse_geocode(latitude, longitude):

    try:

        location = geolocator.reverse(
            (latitude, longitude),
            timeout=GEOCODER_TIMEOUT
        )

        if location:
            return location.address

    except (GeocoderTimedOut, GeocoderUnavailable):

        logger.warning("Geocoding service unavailable.")

    except Exception:

        logger.exception("Reverse geocoding error.")

    return None


# ==========================================
# GPS DATA PROCESSING
# ==========================================

def process_gps_data(data):

    if data.get("class") != "TPV":
        return

    latitude = data.get("lat")
    longitude = data.get("lon")

    # Latitude and longitude
    if latitude is not None and longitude is not None:

        if not (-90 <= latitude <= 90):
            return

        if not (-180 <= longitude <= 180):
            return

        logger.info(
            "Latitude: %.6f | Longitude: %.6f",
            latitude,
            longitude
        )

        coordinates = f"{latitude},{longitude}"

        enqueue_data("Location", coordinates)

        # Reverse geocoding
        address = reverse_geocode(
            latitude,
            longitude
        )

        if address:

            logger.info("Address: %s", address)

            enqueue_data(
                "Vehicle is located at",
                address
            )

    # Speed
    speed = data.get("speed")

    if speed is not None:

        speed_kmh = speed * GPS_SPEED_CONVERSION

        logger.info(
            "Vehicle speed: %.2f km/h",
            speed_kmh
        )

        enqueue_data(
            "Speed of the vehicle",
            speed_kmh
        )

    # Altitude
    altitude = data.get("alt")

    if altitude is not None:

        logger.info(
            "Altitude: %.2f m",
            altitude
        )

        enqueue_data(
            "Altitude",
            altitude
        )

    # GPS time
    gps_time = data.get("time")

    if gps_time is not None:

        logger.info("GPS time: %s", gps_time)

        enqueue_data(
            "Time",
            gps_time
        )


# ==========================================
# GPS TRACKING THREAD
# ==========================================

def gps_worker():

    session = None

    last_geocode_time = 0
    last_geocoded_coordinates = None

    logger.info("GPS tracking started.")

    while running.is_set():

        try:

            if session is None:
                session = connect_gps()

            raw_data = session.next()

            if raw_data and raw_data.get("class") == "TPV":

                latitude = raw_data.get("lat")
                longitude = raw_data.get("lon")

                if latitude is not None and longitude is not None:

                    coordinates = f"{latitude},{longitude}"

                    current_time = time.monotonic()

                    should_geocode = (
                        current_time - last_geocode_time
                        >= GEOCODE_INTERVAL
                        and coordinates != last_geocoded_coordinates
                    )

                    if should_geocode:

                        # Process all GPS information
                        process_gps_data(raw_data)

                        last_geocode_time = current_time
                        last_geocoded_coordinates = coordinates

                    else:

                        # Process GPS data without geocoding
                        process_gps_data_without_geocoding(raw_data)

            time.sleep(GPS_UPDATE_INTERVAL)

        except StopIteration:

            logger.warning("GPSD terminated. Reconnecting...")

            session = None
            time.sleep(GPS_RECONNECT_DELAY)

        except (ConnectionError, OSError):

            logger.exception("GPS connection lost.")

            session = None
            time.sleep(GPS_RECONNECT_DELAY)

        except Exception:

            logger.exception("Unexpected GPS tracking error.")

            time.sleep(1)


# ==========================================
# GPS PROCESSING WITHOUT GEOCODING
# ==========================================

def process_gps_data_without_geocoding(data):

    if data.get("class") != "TPV":
        return

    latitude = data.get("lat")
    longitude = data.get("lon")

    if latitude is not None and longitude is not None:

        if -90 <= latitude <= 90 and -180 <= longitude <= 180:

            coordinates = f"{latitude},{longitude}"

            logger.info(
                "Latitude: %.6f | Longitude: %.6f",
                latitude,
                longitude
            )

            enqueue_data("Location", coordinates)

    speed = data.get("speed")

    if speed is not None:

        speed_kmh = speed * GPS_SPEED_CONVERSION

        enqueue_data("Speed of the vehicle", speed_kmh)

        logger.info("Speed: %.2f km/h", speed_kmh)

    altitude = data.get("alt")

    if altitude is not None:

        enqueue_data("Altitude", altitude)

        logger.info("Altitude: %.2f m", altitude)

    gps_time = data.get("time")

    if gps_time is not None:

        enqueue_data("Time", gps_time)


# ==========================================
# INITIAL STATE PUBLISHING THREAD
# ==========================================

def publishing_worker():

    streamer = None

    try:

        streamer = Streamer(
            bucket_name=BUCKET_NAME,
            bucket_key=BUCKET_KEY,
            access_key=ACCESS_KEY
        )

        logger.info("Initial State Streamer started.")

        while running.is_set() or not data_queue.empty():

            try:

                key, value = data_queue.get(timeout=1)

                try:

                    streamer.log(key, value)

                except Exception:

                    logger.exception(
                        "Failed to publish: %s",
                        key
                    )

                    # Retry once by re-queueing the item
                    try:
                        data_queue.put_nowait((key, value))
                    except queue.Full:
                        logger.error("Publishing retry queue full.")

                    time.sleep(2)

                finally:

                    data_queue.task_done()

            except queue.Empty:
                continue

    finally:

        if streamer:

            try:
                streamer.close()
                logger.info("Initial State Streamer closed.")

            except Exception:
                logger.exception("Error closing Streamer.")


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

def main():

    logger.info("Live GPS Tracking Started.")

    gps_thread = threading.Thread(
        target=gps_worker,
        name="GPS-Worker"
    )

    publishing_thread = threading.Thread(
        target=publishing_worker,
        name="Publishing-Worker"
    )

    gps_thread.start()
    publishing_thread.start()

    gps_thread.join()

    publishing_thread.join()

    logger.info("GPS tracking application terminated.")


if __name__ == "__main__":

    try:

        print(
            "\nPlease wait... "
            "Live GPS Tracking Started.\n"
        )

        main()

    except KeyboardInterrupt:

        shutdown(None, None)
