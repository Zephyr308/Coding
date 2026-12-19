
# Live GPS Vehicle Tracking System

A Python-based GPS vehicle tracking system using GPSD and a GPS receiver connected to a Raspberry Pi. The project demonstrates real-time GPS data acquisition, vehicle monitoring, reverse geocoding, cloud data publishing, and remote vehicle tracking.

The system supports integration with **Initial State** and **Ubidots IoT Platform** for cloud-based GPS data monitoring and visualisation.

---

## 1. Project Overview

The project uses Python to collect and process GPS information from a GPS receiver through GPSD.

The collected information can be displayed locally or transmitted to cloud platforms for remote monitoring.

### Main Features

- Real-time GPS position monitoring.
- Latitude and longitude acquisition.
- Vehicle speed monitoring.
- Altitude monitoring.
- GPS date and time acquisition.
- Reverse geocoding to identify physical addresses.
- Cloud data publishing using Initial State.
- Cloud data publishing using Ubidots.
- GPSD automatic reconnection.
- GPS coordinate validation.
- Error handling and application logging.
- Multithreaded GPS acquisition and cloud publishing.
- Temporary telemetry buffering.
- Graceful application shutdown.

---

## 2. System Architecture

The overall system consists of the following components:

1. GPS receiver module.
2. Raspberry Pi.
3. GPSD service.
4. Python application.
5. Geopy and Nominatim geocoding service.
6. Initial State cloud platform.
7. Ubidots IoT cloud platform.

### Data Flow

    GPS Receiver
         |
         v
       GPSD
         |
         v
    Python Application
         |
         +----------------------+
         |                      |
         v                      v
    GPS Data Processing    Reverse Geocoding
         |                      |
         +----------+-----------+
                    |
                    v
             Cloud Publishing
                    |
          +---------+---------+
          |                   |
          v                   v
      Initial State        Ubidots
          |                   |
          v                   v
      Data Dashboard      IoT Dashboard

---

## 3. Hardware Requirements

| Component | Description |
|---|---|
| Raspberry Pi | Main processing unit |
| GPS Receiver | USB or UART GPS module |
| Internet Connection | Cloud communication |
| Power Supply | Raspberry Pi power supply |
| GPS Antenna | GPS signal reception, if required |

---

## 4. Software Requirements

- Python 3
- Raspberry Pi OS or compatible Linux distribution
- GPSD
- Python GPSD client library
- Geopy
- Initial State Streamer
- Ubidots Python client

### Python Dependencies

Install the required packages:

```bash
sudo apt update

sudo apt install gpsd gpsd-clients python3-gps

pip install geopy ISStreamer
```

For the Ubidots implementation, install the compatible Ubidots client:

```bash
pip install ubidots
```

Note: The Ubidots example uses the legacy `ApiClient` interface. Check compatibility with the version of the Ubidots Python client being installed.

---

## 5. GPSD Configuration

GPSD provides an interface between the GPS receiver and Python application.

Check whether GPSD is installed:

```bash
gpsd --version
```

Start GPSD:

```bash
sudo systemctl start gpsd
```

Enable GPSD at startup:

```bash
sudo systemctl enable gpsd
```

Check GPSD status:

```bash
sudo systemctl status gpsd
```

Verify incoming GPS data:

```bash
cgps -s
```

Alternatively:

```bash
gpsmon
```

The GPS receiver must have a valid GPS fix to provide usable latitude and longitude coordinates.

---

## 6. Project Implementations

The project contains four main implementations.

### 6.1 Basic GPS Monitoring

The first implementation establishes a connection with GPSD and continuously retrieves GPS information.

It displays:

- Latitude
- Longitude
- Speed
- Altitude
- GPS date and time

The Python application uses:

```python
import gps
import time
```

GPSD is initialised using:

```python
session = gps.gps(mode=gps.WATCH_ENABLE)

session.stream(
    gps.WATCH_ENABLE | gps.WATCH_NEWSTYLE
)
```

The application continuously reads GPS information:

```python
raw_data = session.next()
```

Only Time-Position-Velocity (TPV) reports are processed.

```python
if raw_data.get("class") == "TPV":
    latitude = raw_data.get("lat")
    longitude = raw_data.get("lon")
    speed = raw_data.get("speed")
    altitude = raw_data.get("alt")
    gps_time = raw_data.get("time")
```

GPSD reports speed in metres per second (m/s).

Conversion to kilometres per hour:

```python
speed_kmh = speed * 3.6
```

This implementation provides the foundation for subsequent vehicle tracking applications.

### 6.2 GPS Tracking with Ubidots

The second implementation integrates GPS tracking with the Ubidots IoT cloud platform.

GPS coordinates are transmitted to an Ubidots variable.

Required configuration:

```python
from ubidots import ApiClient

api = ApiClient(
    token="YOUR_UBIDOTS_TOKEN"
)

variable = api.get_variable(
    "YOUR_VARIABLE_ID"
)
```

GPS location data is published using:

```python
variable.save_value({
    "value": 10,
    "context": {
        "lat": latitude,
        "lng": longitude
    }
})
```

The latitude and longitude are stored in the variable context.

This implementation enables remote monitoring of vehicle location through Ubidots.

### 6.3 GPS Tracking with Initial State

The third implementation integrates GPS tracking with Initial State.

It uses the Initial State Streamer library to publish GPS telemetry.

Required Python library:

```python
from ISStreamer.Streamer import Streamer
```

Initialise the cloud connection:

```python
publish_data = Streamer(
    bucket_name="YOUR_BUCKET_NAME",
    bucket_key="YOUR_BUCKET_KEY",
    access_key="YOUR_ACCESS_KEY"
)
```

GPS coordinates are published as:

```python
publish_data.log(
    "Location",
    f"{latitude},{longitude}"
)
```

Other telemetry values include:

```python
publish_data.log(
    "Speed of the vehicle",
    speed_kmh
)

publish_data.log(
    "Altitude",
    altitude
)

publish_data.log(
    "Time",
    gps_time
)
```

Reverse geocoding is implemented using Geopy and Nominatim:

```python
from geopy.geocoders import Nominatim

geolocator = Nominatim(
    user_agent="Live-GPS-Tracking-Project"
)
```

Convert GPS coordinates into a physical address:

```python
location = geolocator.reverse(
    (latitude, longitude),
    timeout=10
)

if location:
    address = location.address

    publish_data.log(
        "Vehicle is located at",
        address
    )
```

This allows GPS coordinates to be associated with a readable geographical address.

### 6.4 Optimised Multithreaded GPS Tracking

The fourth implementation improves the original GPS tracking application by separating GPS acquisition, reverse geocoding, and cloud publishing.

The architecture includes:

- GPS acquisition thread.
- GPS data processing.
- Reverse geocoding with caching.
- Thread-safe telemetry queue.
- Independent cloud publishing thread.
- Automatic GPSD reconnection.
- Error handling and logging.
- Graceful application shutdown.

#### GPS Acquisition

The GPS worker continuously receives GPSD reports and processes valid GPS information.

#### Reverse Geocoding

Reverse geocoding is limited to one request per configured interval to reduce unnecessary external API requests.

Example configuration:

```python
GEOCODE_INTERVAL = 60
GEOCODER_TIMEOUT = 10
```

#### Data Queue

A thread-safe queue temporarily stores GPS telemetry before cloud publishing.

```python
import queue

data_queue = queue.Queue(
    maxsize=1000
)
```

#### Cloud Publishing

A separate worker retrieves telemetry from the queue and publishes it to Initial State.

This architecture reduces the impact of network delays on GPS acquisition.

Note: The example implementation uses an in-memory queue. Persistent storage is recommended for production deployments.

---

## 7. GPS Data Description

The system collects the following GPS information:

| Parameter | Description | Unit |
|---|---|---|
| Latitude | Geographic latitude | Degrees |
| Longitude | Geographic longitude | Degrees |
| Speed | Vehicle movement speed | km/h |
| Altitude | Height above the GPS reference datum | Metres |
| GPS Time | GPS-reported timestamp | UTC |
| Location | Latitude and longitude | Coordinates |
| Physical Address | Reverse-geocoded location | Address |

### Speed Conversion

GPSD provides speed in metres per second.

The conversion formula is:

    Speed (km/h) = Speed (m/s) x 3.6

---

## 8. Running the Application

### Step 1: Connect the GPS Receiver

Connect the GPS module to the Raspberry Pi using USB or UART.

### Step 2: Verify GPSD

Run:

```bash
cgps -s
```

Ensure the GPS receiver is detected and receiving GPS information.

### Step 3: Configure Cloud Credentials

Configure the required cloud credentials and variable identifiers.

For better security, use environment variables instead of hardcoding API credentials.

Example:

```python
import os

ACCESS_KEY = os.getenv("INITIAL_STATE_ACCESS_KEY")

UBIDOTS_TOKEN = os.getenv("UBIDOTS_TOKEN")
```

### Step 4: Execute the Python Application

For basic GPS monitoring:

```bash
python3 gps_monitor.py
```

For Ubidots integration:

```bash
python3 gps_ubidots.py
```

For Initial State integration:

```bash
python3 gps_initial_state.py
```

For the optimised implementation:

```bash
python3 gps_tracker_optimized.py
```

### Step 5: Monitor GPS Data

Check the terminal output for:

- GPS coordinates.
- Vehicle speed.
- Altitude.
- GPS timestamp.
- Reverse-geocoded address.
- Cloud publishing status.

Access the configured cloud dashboard to visualise the transmitted data.

---

## 9. Error Handling and Reliability

The applications include several error-handling mechanisms.

| Error | Handling |
|---|---|
| GPSD termination | Attempt GPSD reconnection |
| Missing GPS coordinates | Ignore incomplete position data |
| Invalid coordinates | Reject invalid values |
| Geocoder timeout | Handle geocoding failure |
| Internet connectivity issue | Handle cloud publishing failure |
| Keyboard interruption | Graceful application shutdown |

For improved production reliability, additional features should include:

- Exponential reconnection backoff.
- Persistent telemetry storage.
- Cloud publishing retry management.
- GPS signal quality monitoring.
- GPS fix validation.
- Internet connectivity monitoring.
- Application watchdog.

---

## 10. Performance Optimisation

The following improvements have been introduced across the implementations:

| Optimisation | Benefit |
|---|---|
| Consolidated TPV processing | Reduces repeated checks |
| Modular Python functions | Improves maintainability |
| GPS coordinate validation | Prevents invalid location publishing |
| Speed unit conversion | Provides correct speed measurements |
| Reverse-geocoding interval | Reduces API requests |
| Multithreading | Separates GPS and cloud operations |
| Queue-based publishing | Provides temporary buffering |
| Structured logging | Simplifies troubleshooting |
| Automatic reconnection | Improves operational continuity |

---

## 11. Security Considerations

Cloud API credentials should never be committed to a public Git repository.

Recommended practices:

- Store API tokens in environment variables.
- Use restricted cloud access credentials where available.
- Avoid exposing authentication tokens in terminal logs.
- Revoke credentials if they become publicly exposed.
- Protect the Raspberry Pi and its network connections.
- Use HTTPS for cloud communication.

---

## 12. Future Enhancements

The system can be extended into a more comprehensive IoT-based vehicle tracking platform.

Potential enhancements include:

1. Real-time vehicle tracking on Google Maps or OpenStreetMap.
2. GPS signal strength and satellite monitoring.
3. Vehicle movement and stationary detection.
4. Automatic vehicle trip recording.
5. Distance travelled calculation.
6. Geofencing and location alerts.
7. Overspeed detection and notifications.
8. Persistent offline GPS data storage.
9. Automatic internet connectivity recovery.
10. Vehicle journey history and reporting.
11. Multiple vehicle monitoring.
12. Real-time dashboard integration.

### Recommended Future Architecture

    GPS Receiver
         |
         v
       GPSD
         |
         v
    Raspberry Pi
         |
         v
    Python GPS Application
         |
         +----------------------+
         |                      |
         v                      v
    GPS Processing        Reverse Geocoding
         |
         v
    Telemetry Buffer
         |
         v
    Cloud IoT Platform
         |
         v
    Vehicle Tracking Dashboard
         |
         v
    Location Monitoring
    Journey History
    Alerts and Notifications

---

## 13. Project Limitations

- GPS accuracy depends on satellite visibility and receiver quality.
- GPS positioning may be unreliable indoors or in obstructed environments.
- Reverse geocoding requires internet connectivity.
- Cloud publishing depends on network availability and service limits.
- The in-memory telemetry queue does not survive application restarts.
- GPS timestamps and measurements should be validated before operational use.
- The Initial State and Ubidots implementations require valid platform credentials and compatible client libraries.

---

## 14. Conclusion

This project demonstrates the development of a GPS-based vehicle tracking application using Python and Raspberry Pi.

The system retrieves real-time GPS information through GPSD and provides vehicle location, speed, altitude, and timestamp monitoring.

Geopy and Nominatim provide reverse geocoding functionality, while Initial State and Ubidots enable cloud-based telemetry publishing and remote monitoring.

The optimised implementation introduces modular programming, improved error handling, automatic GPS reconnection, data buffering, and multithreaded processing.

These implementations provide a foundation for developing a scalable IoT-based vehicle tracking and monitoring system.

---

## 15. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Application development |
| Raspberry Pi | Embedded computing platform |
| GPS Receiver | Location acquisition |
| GPSD | GPS data communication |
| Geopy | Geocoding library |
| Nominatim | Reverse geocoding service |
| Initial State | Cloud telemetry visualisation |
| Ubidots | IoT cloud platform |
| Threading | Concurrent processing |
| Queue | Telemetry buffering |
| Linux | Operating system |

---

## 16. Author and Project Information

**Project:** Live GPS Vehicle Tracking System

**Platform:** Raspberry Pi

**Programming Language:** Python

**Application Domain:** Internet of Things (IoT), GPS Tracking and Vehicle Monitoring

**Primary Objective:** To acquire, process, and transmit real-time vehicle GPS information to cloud platforms for remote monitoring and visualisation.
