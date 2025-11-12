#!/usr/bin/env python3
"""
SWPC Prometheus Exporter
Exports NOAA Space Weather Prediction Center real-time data to Prometheus.
"""

import json
import time
import urllib.request
from datetime import datetime, timedelta
from prometheus_client import start_http_server, Gauge, Info
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Prometheus metrics
# Solar wind plasma metrics
solar_wind_speed = Gauge('swpc_solar_wind_speed_kmps', 'Solar wind speed in km/s')
solar_wind_density = Gauge('swpc_solar_wind_density', 'Solar wind proton density in particles/cm^3')
solar_wind_temperature = Gauge('swpc_solar_wind_temperature_kelvin', 'Solar wind proton temperature in Kelvin')

# Magnetic field metrics
magnetic_field_bt = Gauge('swpc_magnetic_field_bt_nt', 'Total magnetic field strength in nT')
magnetic_field_bz_gsm = Gauge('swpc_magnetic_field_bz_gsm_nt', 'Bz component in GSM coordinates in nT')
magnetic_field_by_gsm = Gauge('swpc_magnetic_field_by_gsm_nt', 'By component in GSM coordinates in nT')
magnetic_field_bx_gsm = Gauge('swpc_magnetic_field_bx_gsm_nt', 'Bx component in GSM coordinates in nT')

# Geomagnetic activity
kp_index = Gauge('swpc_kp_index', 'Planetary K-index (0-9 scale)')

# Metadata
spacecraft_info = Info('swpc_spacecraft', 'Active spacecraft providing real-time solar wind data')

# Data freshness metrics
last_mag_update = Gauge('swpc_last_mag_update_timestamp', 'Timestamp of last magnetic field data update')
last_plasma_update = Gauge('swpc_last_plasma_update_timestamp', 'Timestamp of last plasma data update')
last_kp_update = Gauge('swpc_last_kp_update_timestamp', 'Timestamp of last Kp index update')

class SWPCExporter:
    def __init__(self, update_interval=60):
        """
        Initialize SWPC exporter.

        Args:
            update_interval: How often to fetch data in seconds (default 60)
        """
        self.update_interval = update_interval
        # Use 7-day endpoints for better reliability
        self.mag_url = 'https://services.swpc.noaa.gov/products/solar-wind/mag-7-day.json'
        self.plasma_url = 'https://services.swpc.noaa.gov/products/solar-wind/plasma-7-day.json'
        self.kp_url = 'https://services.swpc.noaa.gov/text/daily-geomagnetic-indices.txt'

    def fetch_json(self, url):
        """Fetch JSON data from URL."""
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                return json.load(response)
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None

    def fetch_text(self, url):
        """Fetch text data from URL."""
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                return response.read().decode('utf-8')
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None

    def update_magnetic_field_data(self):
        """Fetch and update magnetic field metrics."""
        data = self.fetch_json(self.mag_url)
        if not data or len(data) < 2:
            logger.warning("No magnetic field data available")
            return

        # First row is headers, get the most recent data point (last row)
        headers = data[0]
        latest = data[-1]

        try:
            # Parse the data
            time_tag = latest[headers.index('time_tag')]
            bt = latest[headers.index('bt')]
            bz_gsm = latest[headers.index('bz_gsm')]
            by_gsm = latest[headers.index('by_gsm')]
            bx_gsm = latest[headers.index('bx_gsm')]

            # Update metrics if values are not None
            if bt is not None:
                magnetic_field_bt.set(float(bt))
            if bz_gsm is not None:
                magnetic_field_bz_gsm.set(float(bz_gsm))
            if by_gsm is not None:
                magnetic_field_by_gsm.set(float(by_gsm))
            if bx_gsm is not None:
                magnetic_field_bx_gsm.set(float(bx_gsm))

            # Update timestamp
            if time_tag:
                dt = datetime.fromisoformat(time_tag.replace('.000', ''))
                last_mag_update.set(dt.timestamp())

            logger.info(f"Updated magnetic field data: Bt={bt}, Bz={bz_gsm}, time={time_tag}")

        except (ValueError, IndexError) as e:
            logger.error(f"Error parsing magnetic field data: {e}")

    def update_plasma_data(self):
        """Fetch and update plasma metrics."""
        data = self.fetch_json(self.plasma_url)
        if not data or len(data) < 2:
            logger.warning("No plasma data available")
            return

        # First row is headers, get the most recent data point (last row)
        headers = data[0]
        latest = data[-1]

        try:
            # Parse the data
            time_tag = latest[headers.index('time_tag')]
            speed = latest[headers.index('speed')]
            density = latest[headers.index('density')]
            temperature = latest[headers.index('temperature')]

            # Update metrics if values are not None
            if speed is not None:
                solar_wind_speed.set(float(speed))
            if density is not None:
                solar_wind_density.set(float(density))
            if temperature is not None:
                solar_wind_temperature.set(float(temperature))

            # Update timestamp
            if time_tag:
                dt = datetime.fromisoformat(time_tag.replace('.000', ''))
                last_plasma_update.set(dt.timestamp())

            logger.info(f"Updated plasma data: speed={speed}, density={density}, temp={temperature}, time={time_tag}")

        except (ValueError, IndexError) as e:
            logger.error(f"Error parsing plasma data: {e}")

    def update_kp_index(self):
        """Fetch and update Kp index."""
        content = self.fetch_text(self.kp_url)
        if not content:
            logger.warning("No Kp data available")
            return

        try:
            lines = content.strip().split('\n')
            latest_kp = None
            latest_time = None

            for line in reversed(lines):
                # Skip header and comment lines
                if line.startswith('#') or line.startswith(':') or 'Issued' in line or len(line.strip()) == 0:
                    continue

                parts = line.split()
                if len(parts) >= 30:
                    year = int(parts[0])
                    month = int(parts[1])
                    day = int(parts[2])

                    # Planetary Kp indices are in the last 8 columns
                    kp_values = parts[22:30]

                    # Find the most recent valid Kp value
                    for i in range(7, -1, -1):  # Start from most recent 3-hour window
                        if kp_values[i] != '-1':
                            latest_kp = float(kp_values[i])
                            hour = i * 3
                            latest_time = datetime(year, month, day, hour, 0, 0)
                            break

                    if latest_kp is not None:
                        break

            if latest_kp is not None:
                kp_index.set(latest_kp)
                last_kp_update.set(latest_time.timestamp())
                logger.info(f"Updated Kp index: {latest_kp} at {latest_time}")

        except Exception as e:
            logger.error(f"Error parsing Kp data: {e}")

    def update_all_metrics(self):
        """Update all metrics."""
        logger.info("Updating all metrics...")
        self.update_magnetic_field_data()
        self.update_plasma_data()
        self.update_kp_index()
        # Set spacecraft info (SWPC automatically uses active spacecraft)
        spacecraft_info.info({'source': 'SWPC_AUTO', 'note': 'Automatically selects DSCOVR or ACE'})

    def run(self, port=9101):
        """Run the exporter."""
        # Start Prometheus HTTP server
        start_http_server(port)
        logger.info(f"SWPC Exporter started on port {port}")
        logger.info(f"Metrics available at http://localhost:{port}/metrics")

        # Initial update
        self.update_all_metrics()

        # Continuous update loop
        while True:
            time.sleep(self.update_interval)
            self.update_all_metrics()


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='SWPC Prometheus Exporter')
    parser.add_argument('--port', type=int, default=9101,
                        help='Port to expose metrics on (default: 9101)')
    parser.add_argument('--interval', type=int, default=60,
                        help='Update interval in seconds (default: 60)')

    args = parser.parse_args()

    exporter = SWPCExporter(update_interval=args.interval)
    exporter.run(port=args.port)
