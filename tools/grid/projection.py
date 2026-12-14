"""Pure-Python WGS84 <-> UTM Zone 44N (EPSG:32644) Transverse Mercator projection."""

from __future__ import annotations

import math

# WGS84 ellipsoid constants
_A = 6378137.0
_F = 1.0 / 298.257223563
_E2 = _F * (2.0 - _F)
_EP2 = _E2 / (1.0 - _E2)

# UTM Zone 44N parameters
_K0 = 0.9996
_LON0_DEG = 81.0
_LON0_RAD = math.radians(_LON0_DEG)
_FALSE_EASTING = 500000.0
_FALSE_NORTHING = 0.0

# Meridional arc coefficients
_E4 = _E2 * _E2
_E6 = _E4 * _E2
_M0 = 1.0 - _E2 / 4.0 - 3.0 * _E4 / 64.0 - 5.0 * _E6 / 256.0
_M2 = 3.0 * _E2 / 8.0 + 3.0 * _E4 / 32.0 + 45.0 * _E6 / 1024.0
_M4 = 15.0 * _E4 / 256.0 + 45.0 * _E6 / 1024.0
_M6 = 35.0 * _E6 / 3072.0

_E1 = (1.0 - math.sqrt(1.0 - _E2)) / (1.0 + math.sqrt(1.0 - _E2))
_E1_2 = _E1 * _E1
_E1_3 = _E1_2 * _E1
_E1_4 = _E1_3 * _E1


def wgs84_to_utm44n(lat_deg: float, lon_deg: float) -> tuple[float, float]:
    """Convert WGS84 latitude/longitude (degrees) to UTM Zone 44N (easting, northing) in meters."""
    if not (-80.0 <= lat_deg <= 84.0):
        raise ValueError(f"Latitude {lat_deg} out of valid UTM range [-80, 84].")

    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)

    sin_lat = math.sin(lat)
    cos_lat = math.cos(lat)
    tan_lat = math.tan(lat)

    n_val = _A / math.sqrt(1.0 - _E2 * sin_lat * sin_lat)
    t_val = tan_lat * tan_lat
    c_val = _EP2 * cos_lat * cos_lat
    a_val = cos_lat * (lon - _LON0_RAD)

    m_arc = _A * (
        _M0 * lat
        - _M2 * math.sin(2.0 * lat)
        + _M4 * math.sin(4.0 * lat)
        - _M6 * math.sin(6.0 * lat)
    )

    a2 = a_val * a_val
    a3 = a2 * a_val
    a4 = a3 * a_val
    a5 = a4 * a_val
    a6 = a5 * a_val

    easting = _FALSE_EASTING + _K0 * n_val * (
        a_val
        + (1.0 - t_val + c_val) * a3 / 6.0
        + (5.0 - 18.0 * t_val + t_val * t_val + 72.0 * c_val - 58.0 * _EP2) * a5 / 120.0
    )

    northing = _FALSE_NORTHING + _K0 * (
        m_arc
        + n_val
        * tan_lat
        * (
            a2 / 2.0
            + (5.0 - t_val + 9.0 * c_val + 4.0 * c_val * c_val) * a4 / 24.0
            + (61.0 - 58.0 * t_val + t_val * t_val + 600.0 * c_val - 330.0 * _EP2) * a6 / 720.0
        )
    )

    if lat_deg < 0.0:
        northing += 10000000.0

    return (easting, northing)


def utm44n_to_wgs84(easting: float, northing: float) -> tuple[float, float]:
    """Convert UTM Zone 44N (easting, northing) in meters to WGS84 (lat_deg, lon_deg)."""
    x = easting - _FALSE_EASTING
    y = northing - _FALSE_NORTHING

    m_arc = y / _K0
    mu = m_arc / (_A * _M0)

    phi1 = (
        mu
        + (3.0 * _E1 / 2.0 - 27.0 * _E1_3 / 32.0) * math.sin(2.0 * mu)
        + (21.0 * _E1_2 / 16.0 - 55.0 * _E1_4 / 32.0) * math.sin(4.0 * mu)
        + (151.0 * _E1_3 / 96.0) * math.sin(6.0 * mu)
        + (1097.0 * _E1_4 / 512.0) * math.sin(8.0 * mu)
    )

    sin_phi1 = math.sin(phi1)
    cos_phi1 = math.cos(phi1)
    tan_phi1 = math.tan(phi1)

    c1 = _EP2 * cos_phi1 * cos_phi1
    t1 = tan_phi1 * tan_phi1
    n1 = _A / math.sqrt(1.0 - _E2 * sin_phi1 * sin_phi1)
    r1 = _A * (1.0 - _E2) / ((1.0 - _E2 * sin_phi1 * sin_phi1) ** 1.5)
    d = x / (n1 * _K0)

    d2 = d * d
    d3 = d2 * d
    d4 = d3 * d
    d5 = d4 * d
    d6 = d5 * d

    lat = phi1 - (n1 * tan_phi1 / r1) * (
        d2 / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1 * c1 - 9.0 * _EP2) * d4 / 24.0
        + (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1 * t1 - 252.0 * _EP2 - 3.0 * c1 * c1)
        * d6
        / 720.0
    )

    lon = _LON0_RAD + (
        d
        - (1.0 + 2.0 * t1 + c1) * d3 / 6.0
        + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1 * c1 + 8.0 * _EP2 + 24.0 * t1 * t1) * d5 / 120.0
    ) / cos_phi1

    return (math.degrees(lat), math.degrees(lon))
