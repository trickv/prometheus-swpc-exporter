# SWPC Prometheus Exporter

A Prometheus exporter for real-time space weather data from NOAA's Space Weather Prediction Center (SWPC).

## Metrics Exported

### Solar Wind Plasma
- `swpc_solar_wind_speed_kmps` - Solar wind velocity in km/s
- `swpc_solar_wind_density` - Proton density in particles/cm³
- `swpc_solar_wind_temperature_kelvin` - Proton temperature in Kelvin

### Magnetic Field (GSM coordinates)
- `swpc_magnetic_field_bt_nt` - Total magnetic field strength in nT
- `swpc_magnetic_field_bz_gsm_nt` - Bz component (key for aurora predictions)
- `swpc_magnetic_field_by_gsm_nt` - By component
- `swpc_magnetic_field_bx_gsm_nt` - Bx component

### Geomagnetic Activity
- `swpc_kp_index` - Planetary K-index (0-9 scale, 3-hour resolution)

### Metadata
- `swpc_spacecraft_info` - Information about the active spacecraft
- `swpc_last_mag_update_timestamp` - Timestamp of last magnetic field update
- `swpc_last_plasma_update_timestamp` - Timestamp of last plasma update
- `swpc_last_kp_update_timestamp` - Timestamp of last Kp index update

## Data Sources

- **Solar Wind Data**: 1-minute resolution from DSCOVR or ACE spacecraft
- **Kp Index**: 3-hour resolution geomagnetic activity index
- **Latency**: Typically 1-2 minutes for real-time monitoring

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd prometheus-swpc-exporter

# Install dependencies with uv
uv sync
```

## Usage

### Basic Usage

```bash
# Run with default settings (port 9101, 60-second updates)
uv run swpc_exporter.py

# Custom port and update interval
uv run swpc_exporter.py --port 9102 --interval 120
```

### Command Line Options

- `--port` - Port to expose metrics on (default: 9101)
- `--interval` - Update interval in seconds (default: 60)

### Access Metrics

Once running, metrics are available at:
```
http://localhost:9101/metrics
```

## Prometheus Configuration

Add to your `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'swpc'
    static_configs:
      - targets: ['localhost:9101']
    scrape_interval: 60s
```

## Example Queries

### Current Solar Wind Speed
```promql
swpc_solar_wind_speed_kmps
```

### Aurora Likelihood (Bz southward)
```promql
swpc_magnetic_field_bz_gsm_nt < -5
```

### High Geomagnetic Activity
```promql
swpc_kp_index > 5
```

### Solar Wind Speed over Time
```promql
rate(swpc_solar_wind_speed_kmps[5m])
```

## Data Freshness

The exporter tracks data freshness using timestamp metrics. To alert on stale data:

```promql
time() - swpc_last_plasma_update_timestamp > 300
```

## API Endpoints Used

- `https://services.swpc.noaa.gov/products/solar-wind/mag-1-day.json`
- `https://services.swpc.noaa.gov/products/solar-wind/plasma-1-day.json`
- `https://services.swpc.noaa.gov/text/daily-geomagnetic-indices.txt`

## License

MIT
