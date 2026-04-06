"""
Google Earth Engine: Sentinel-2 NDVI forest analysis for a Telangana region.

Computes median NDVI for two short windows, masks forest (NDVI > 0.5 on baseline),
flags loss where NDVI drop exceeds seasonal threshold, and returns loss % plus
GeoJSON of affected vectors (simplified).

Falls back to deterministic simulation when GEE is disabled or errors occur.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import date
from pathlib import Path
from typing import Any

import ee

from app.config import Config
from app.regions_data import get_region_by_slug
from app.utils_ndvi import (
    classify_status,
    geojson_empty_feature_collection,
    ndvi_drop_threshold_for_dates,
)

logger = logging.getLogger(__name__)

_ee_ready = False


def _ndvi_thumb_url(image: ee.Image, aoi: ee.Geometry) -> str | None:
    """Build a preview URL for NDVI image over the region."""
    try:
        return image.getThumbURL(
            {
                "region": aoi,
                "dimensions": 768,
                "format": "png",
                "min": 0,
                "max": 1,
                "palette": [
                    "8b0000",
                    "d73027",
                    "fdae61",
                    "fee08b",
                    "d9ef8b",
                    "66bd63",
                    "1a9850",
                    "006400",
                ],
            }
        )
    except Exception:
        logger.exception("Failed to generate NDVI thumbnail URL")
        return None


def _ensure_ee() -> None:
    global _ee_ready
    if _ee_ready:
        return
    if not Config.GEE_ENABLED:
        raise RuntimeError("GEE disabled")
    if not Config.GEE_PROJECT:
        raise RuntimeError("GEE_PROJECT not set")
    cred_path = Config.GEE_CREDENTIALS_JSON
    try:
        if cred_path:
            p = Path(cred_path)
            sa = json.loads(p.read_text(encoding="utf-8"))
            creds = ee.ServiceAccountCredentials(sa["client_email"], str(p))
            ee.Initialize(creds, project=Config.GEE_PROJECT)
        else:
            ee.Initialize(project=Config.GEE_PROJECT)
        _ee_ready = True
        logger.info("Earth Engine initialized for %s", Config.GEE_PROJECT)
    except Exception:
        logger.exception("Earth Engine init failed")
        raise


def _region_geometry(region: dict) -> ee.Geometry:
    gj = region["geojson"]
    return ee.Geometry(json.dumps(gj))


def run_gee_analysis(
    region_slug: str,
    d1: date,
    e1: date,
    d2: date,
    e2: date,
) -> dict[str, Any]:
    """
    Returns analysis dict: loss_pct, geojson (FeatureCollection), ndvi stats,
    threshold used, forests list, simulated flag, error optional.
    """
    region = get_region_by_slug(region_slug)
    if not region:
        return _error_payload("Region not found", region_slug)

    threshold = ndvi_drop_threshold_for_dates(d1, e1, d2, e2)
    forest_min = Config.FOREST_NDVI_MIN

    try:
        _ensure_ee()
    except Exception as exc:
        logger.warning("GEE unavailable (%s); using simulation", exc)
        return _simulated_analysis(region, d1, e1, d2, e2, threshold, forest_min, str(exc))

    try:
        aoi = _region_geometry(region)
        coll_id = Config.GEE_S2_COLLECTION
        s2 = (
            ee.ImageCollection(coll_id)
            .filterBounds(aoi)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 85))
            .select(["B8", "B4"])
        )

        p1_start, p1_end = d1.isoformat(), e1.isoformat()
        p2_start, p2_end = d2.isoformat(), e2.isoformat()

        im1 = s2.filterDate(p1_start, p1_end).median()
        im2 = s2.filterDate(p2_start, p2_end).median()

        ndvi1 = im1.normalizedDifference(["B8", "B4"]).rename("ndvi")
        ndvi2 = im2.normalizedDifference(["B8", "B4"]).rename("ndvi")
        before_img = _ndvi_thumb_url(ndvi1, aoi)
        after_img = _ndvi_thumb_url(ndvi2, aoi)

        forest = ndvi1.gt(forest_min).rename("forest")
        delta = ndvi2.subtract(ndvi1).rename("delta")
        # Pixels flagged as loss: forest AND NDVI dropped below seasonal threshold
        loss_mask = delta.lt(threshold).multiply(forest).rename("loss")

        forest_px = forest.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=30,
            maxPixels=1e13,
            tileScale=2,
        )
        loss_px = loss_mask.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=30,
            maxPixels=1e13,
            tileScale=2,
        )
        fpi = forest_px.getInfo() or {}
        lpi = loss_px.getInfo() or {}
        fsum = float(fpi.get("forest", 0) or 0)
        lsum = float(lpi.get("loss", 0) or 0)
        loss_pct = (lsum / fsum * 100.0) if fsum > 0 else 0.0

        ndvi_mean = ndvi1.updateMask(forest).reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=30,
            maxPixels=1e13,
            tileScale=2,
        )
        ndvi_mean2 = ndvi2.updateMask(forest).reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=30,
            maxPixels=1e13,
            tileScale=2,
        )
        n1 = float((ndvi_mean.getInfo() or {}).get("ndvi", 0) or 0)
        n2 = float((ndvi_mean2.getInfo() or {}).get("ndvi", 0) or 0)

        # Vectors for affected areas (may be heavy; cap features)
        vectors = loss_mask.selfMask().reduceToVectors(
            geometry=aoi,
            scale=30,
            maxPixels=1e9,
            tileScale=2,
        )
        gj = vectors.getInfo() or {}
        if gj.get("type") != "FeatureCollection":
            fc = geojson_empty_feature_collection()
        else:
            feats = gj.get("features") or []
            fc = {"type": "FeatureCollection", "features": feats[:200]}

        status = classify_status(loss_pct)

        return {
            "region_slug": region_slug,
            "region_name": region["name"],
            "forests": region["forests"],
            "period1": {"start": p1_start, "end": p1_end},
            "period2": {
                "start": p2_start,
                "end": p2_end,
                "derived_from_period1": True,
            },
            "ndvi_mean_period1_forest": round(n1, 4),
            "ndvi_mean_period2_forest": round(n2, 4),
            "ndvi_change_forest": round(n2 - n1, 4),
            "ndvi_loss_threshold_used": threshold,
            "forest_mask_ndvi_min": forest_min,
            "loss_percent": round(loss_pct, 2),
            "status": status,
            "affected_geojson": fc,
            "period_images": {
                "before_url": before_img,
                "after_url": after_img,
            },
            "simulated": False,
            "error": None,
        }
    except Exception as exc:
        logger.exception("GEE analysis failed")
        return _simulated_analysis(region, d1, e1, d2, e2, threshold, forest_min, str(exc))


def _error_payload(msg: str, slug: str) -> dict[str, Any]:
    return {
        "region_slug": slug,
        "error": msg,
        "simulated": True,
        "affected_geojson": geojson_empty_feature_collection(),
        "loss_percent": 0.0,
        "status": "Normal",
        "period_images": {
            "before_url": None,
            "after_url": None,
        },
    }


def _simulated_analysis(
    region: dict,
    d1: date,
    e1: date,
    d2: date,
    e2: date,
    threshold: float,
    forest_min: float,
    reason: str,
) -> dict[str, Any]:
    """
    Deterministic pseudo-metrics from dates + slug (for demo without GEE).
    """
    key = f"{region['slug']}|{d1}|{e1}|{d2}|{e2}"
    h = hashlib.sha256(key.encode()).hexdigest()
    # 0–17.999% loss spread (matches comment; hash-stable demo when GEE is off)
    loss_pct = (int(h[:4], 16) % 18000) / 1000.0
    n1 = 0.55 + (int(h[4:8], 16) % 500) / 10000.0
    n2 = n1 - (loss_pct / 200.0)  # rough drop
    status = classify_status(loss_pct)
    lon, lat = region["center_lon"], region["center_lat"]
    # tiny box GeoJSON around center for "affected"
    d = 0.06
    fc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"simulated": True, "note": "Simulated AOI fragment"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [lon - d, lat - d],
                            [lon + d, lat - d],
                            [lon + d, lat + d],
                            [lon - d, lat + d],
                            [lon - d, lat - d],
                        ]
                    ],
                },
            }
        ],
    }
    return {
        "region_slug": region["slug"],
        "region_name": region["name"],
        "forests": region["forests"],
        "period1": {"start": d1.isoformat(), "end": e1.isoformat()},
        "period2": {
            "start": d2.isoformat(),
            "end": e2.isoformat(),
            "derived_from_period1": True,
        },
        "ndvi_mean_period1_forest": round(n1, 4),
        "ndvi_mean_period2_forest": round(n2, 4),
        "ndvi_change_forest": round(n2 - n1, 4),
        "ndvi_loss_threshold_used": threshold,
        "forest_mask_ndvi_min": forest_min,
        "loss_percent": round(loss_pct, 2),
        "status": status,
        "affected_geojson": fc,
        "period_images": {
            "before_url": None,
            "after_url": None,
        },
        "simulated": True,
        "error": reason,
    }
