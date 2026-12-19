
import gps
import time
import logging
import signal


# ==========================================
# CONFIGURATION
# ==========================================

GPS_UPDATE_INTERVAL = 0.5
GPS_RECONNECT_DELAY = 3

SPEED_CONVERSION = 3.6  # m/s to km/h


# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)


# ==========================================
# APPLICATION CONTROL
# ==========================================

running = True


def shutdown(signum, frame):
    global running
    running = False
    logger.info("Stopping GPS tracking...")


signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)


# ==========================================
# GPS CONNECTION
# ==========================================

def connect_gps():

    session = gps.gps(mode=gps.WATCH_ENABLE)

    session.stream(
        gps.WATCH_ENABLE | gps.WATCH_NEWSTYLE
    )

    logger.info("GPS module connected.")

    return session


# ==========================================
# GPS DATA PROCESSING
# ==========================================

def process_gps_data(data):

    if data.get("class") != "TPV":
        return

    latitude = data.get("lat")
    longitude = data.get("lon")
    speed = data.get("speed")
    altitude = data.get("alt")
    gps_time = data.get("time")

    print("\n========== GPS DATA ==========")

    if latitude is not None:
        print(f"Latitude  : {latitude:.6f}")

    if longitude is not None:
        print(f"Longitude : {longitude:.6f}")

    if speed is not None:
        speed_kmh = speed * SPEED_CONVERSION

        print(f"Speed     : {speed_kmh:.2f} km/h")

    if altitude is not None:
        print(f"Altitude  : {altitude:.2f} m")

    if gps_time is not None:
        print(f"GPS Time  : {gps_time}")

    print("==============================\n")


# ==========================================
# MAIN TRACKING LOOP
# ==========================================

def main():

    session = None

    logger.info("Starting GPS tracking...")

    while running:

        try:

            # Connect or reconnect to GPSD
            if session is None:
                session = connect_gps()

            # Read GPS data
            raw_data = session.next()

            # Process incoming GPS data
            if raw_data:
                process_gps_data(raw_data)

            time.sleep(GPS_UPDATE_INTERVAL)

        except StopIteration:

            logger.warning(
                "No incoming GPS data. Reconnecting..."
            )

            session = None
            time.sleep(GPS_RECONNECT_DELAY)

        except (ConnectionError, OSError):

            logger.exception(
                "GPS connection lost."
            )

            session = None
            time.sleep(GPS_RECONNECT_DELAY)

        except Exception:

            logger.exception(
                "Unexpected GPS tracking error."
            )

            time.sleep(1)

    logger.info("GPS tracking terminated.")


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        logger.info("GPS tracking interrupted.")

