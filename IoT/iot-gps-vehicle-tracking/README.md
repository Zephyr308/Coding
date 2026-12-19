# IoT-Based Real-Time GPS Vehicle Tracking System

A Raspberry Pi Zero W-based vehicle tracking solution using GPS, Python, GPSD, and cloud-based IoT dashboards.

## 📌 Project Overview

This project focuses on developing a portable **IoT-based GPS vehicle tracking system** capable of acquiring, processing, transmitting, and visualising real-time geographical location information.

The system uses a **Raspberry Pi Zero W** interfaced with an external GPS receiver to collect positioning data from GPS satellites. GPSD manages GPS communication, while Python processes the received information and transmits vehicle telemetry to cloud-based IoT platforms for remote monitoring.

The project explores embedded Linux configuration, hardware interfacing, serial communication, GPS data processing, network connectivity, and cloud-based data visualisation.

## ✨ Key Features

- Real-time GPS data acquisition using GPSD.
- GPS receiver interfacing through USB-to-UART serial communication.
- Python-based GPS data extraction and processing.
- Latitude and longitude monitoring.
- Vehicle speed and altitude monitoring.
- GPS timestamp extraction.
- Reverse geocoding using Geopy and OpenStreetMap Nominatim.
- Cloud data transmission using Initial State and Ubidots.
- Remote vehicle location monitoring through web dashboards.
- Headless Raspberry Pi configuration and remote access.
- Automatic GPS service and application startup.
- Improved application error handling and reconnection logic.

## 🔧 Hardware Requirements

| Component | Quantity |
|---|---:|
| Raspberry Pi Zero W | 1 |
| GPS receiver module with external antenna | 1 |
| PL2303 or CP2102 USB-to-UART converter | 1 |
| Power bank (5V, 2A output) | 1 |
| Micro USB cable | 1 |
| Micro USB OTG adapter | 1 |
| Female-to-female jumper wires | 4 |
| Portable Wi-Fi dongle (optional) | 1 |
| Protective enclosure | 1 |

## 💻 Software and Technologies

| Category | Technologies |
|---|---|
| Hardware platform | Raspberry Pi Zero W |
| Operating system | Raspberry Pi OS |
| Programming language | Python |
| GPS communication | GPSD |
| GPS data format | NMEA |
| Serial communication | UART |
| Data processing | Python GPS library |
| Reverse geocoding | Geopy, Nominatim |
| Cloud platforms | Ubidots, Initial State |
| Networking | Wi-Fi, TCP/IP, SSH |
| Remote access | PuTTY, Remote Desktop |

## 🏗️ System Architecture

The overall data flow follows this sequence:

1. GPS satellites transmit positioning signals.
2. The GPS receiver calculates geographical positioning information.
3. The GPS module sends GPS data through serial communication.
4. GPSD retrieves and manages the incoming GPS information.
5. Python processes the GPS data and extracts the required parameters.
6. Geopy and Nominatim convert coordinates into readable addresses.
7. Processed GPS information is transmitted to the cloud platform.
8. The web dashboard displays vehicle location and tracking information.

### System Workflow

```text
GPS Satellites
      |
      v
 GPS Receiver
      |
      v
     UART
      |
      v
 Raspberry Pi
      |
      v
    GPSD
      |
      v
    Python
      |
      v
 Cloud Platform
      |
      v
 Live Dashboard
