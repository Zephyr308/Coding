
import gps
import time
import logging
import signal

from ubidots import ApiClient


# ==========================================
# CONFIGURATION
# ==========================================

UBIDOTS_TOKEN = "YOUR_UBIDOTS_TOKEN"
VARIABLE_ID = "YOUR_VARIABLE_ID"

GPS_UPDATE_INTERVAL = 1.0
GPS_RECONNECT_DELAY = 3
API_RETRY_DELAY = 5

running = True


# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# ==========================================
# GRACEFUL SHUTDOWN
# ==========================================

def shutdown(signum, frame):
    global running
    running = False
    logger.info("Stopping GPS tracking...")


signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)


# ==========================================
# UBIDOTS CONNECTION
# ==========================================

def connect_ubidots():

    api = ApiClient(token=UBIDOTS_TOKEN)

    variable = api.get_variable(VARIABLE_ID)

    logger.info("Connected to Ubidots.")

    return variable


# ==========================================
# GPS CONNECTION
# ==========================================

def connect_gps():

    session = gps.gps(mode=gps.WATCH_ENABLE)

    session.stream(
        gps.WATCH_ENABLE | gps.WATCH_NEWSTYLE
    )

    logger.info("Connected to GPSD.")

    return session


# ==========================================
# SEND DATA TO UBIDOTS
# ==========================================

def send_location(variable, latitude, longitude):

    payload = {
        "value": 10,
        "context": {
            "lat": latitude,
            "lng": longitude
        }
    }

    try:

        response = variable.save_value(payload)

        logger.info(
            "Location successfully published to Ubidots."
        )

        return True

    except Exception:

        logger.exception(
            "Failed to publish GPS coordinates."
        )

        return False


# ==========================================
# GPS DATA PROCESSING
# ==========================================

def process_gps_data(data, variable):

    if data.get("class") != "TPV":
        return

    latitude = data.get("lat")
    longitude = data.get("lon")

    # Validate GPS coordinates
    if latitude is None or longitude is None:
        return

    if not (-90 <= latitude <= 90):
        return

    if not (-180 <= longitude <= 180):
        return

    logger.info("Latitude  : %.6f", latitude)
    logger.info("Longitude : %.6f", longitude)

    # Publish coordinates
    send_location(
        variable,
        latitude,
        longitude
    )


# ==========================================
# MAIN TRACKING LOOP
# ==========================================

def main():

    gps_session = None
    ubidots_variable = None

    logger.info("Starting GPS tracking application...")

    while running:

        try:

            # Establish GPS connection
            if gps_session is None:
                gps_session = connect_gps()

            # Establish Ubidots connection
            if ubidots_variable is None:
                ubidots_variable = connect_ubidots()

            # Read GPS data
            raw_data = gps_session.next()

            if raw_data:
                process_gps_data(
                    raw_data,
                    ubidots_variable
                )

            time.sleep(GPS_UPDATE_INTERVAL)

        except StopIteration:

            logger.warning(
                "GPSD terminated. Reconnecting..."
            )

            gps_session = None
            time.sleep(GPS_RECONNECT_DELAY)

        except (ConnectionError, OSError):

            logger.exception(
                "GPS connection error."
            )

            gps_session = None
            time.sleep(GPS_RECONNECT_DELAY)

        except Exception:

            logger.exception(
                "Unexpected tracking error."
            )

            # Allow the next iteration to reconnect
            # to Ubidots if the API operation failed.
            time.sleep(API_RETRY_DELAY)


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        print(
            "\nPlease wait... "
            "GPS Tracking Program Started\n"
        )

        main()

    except KeyboardInterrupt:

        logger.info("Tracking interrupted.")

    finally:

        logger.info("GPS tracking application stopped.")

