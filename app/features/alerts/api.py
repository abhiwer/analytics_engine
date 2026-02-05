"""
FastAPI routes for alerts endpoints.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.features.alerts.services import AlertService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/alerts",
    tags=["Alerts"],
    responses={404: {"description": "Not found"}}
)


@router.get("/")
async def get_all_alerts(
    deviation_threshold: float = Query(5.0, ge=0.1, le=50.0, description="Price deviation threshold %"),
    volume_threshold: float = Query(2.0, ge=1.1, le=10.0, description="Volume spike threshold multiplier"),
    limit: int = Query(50, ge=1, le=200, description="Maximum alerts to return"),
    db: Session = Depends(get_db)
):
    """
    Get all active alerts across sectors.

    Returns price deviations and volume spikes that exceed thresholds.
    """
    try:
        service = AlertService(db)
        result = service.get_all_alerts(
            deviation_threshold=deviation_threshold,
            volume_threshold=volume_threshold,
            limit=limit
        )

        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/symbol/{symbol}")
async def get_symbol_alerts(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get alerts for a specific symbol.

    Returns deviations from sector/industry averages and volume anomalies.
    """
    try:
        service = AlertService(db)
        result = service.get_symbol_alerts(symbol)

        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting symbol alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/deviations")
async def get_price_deviations_alert(
    group: str = Query(..., description="Group by: sector, industry, or marketcap"),
    value: str = Query(..., description="Group value"),
    threshold_pct: float = Query(5.0, ge=0.1, le=50.0),
    db: Session = Depends(get_db)
):
    """
    Get price deviation alerts for a specific group.
    """
    try:
        from app.features.live.services import LiveDataService
        service = LiveDataService(db)
        result = service.get_price_deviations(group, value, threshold_pct)

        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting price deviations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/volume-spikes")
async def get_volume_spikes_alert(
    group: str = Query(..., description="Group by: sector, industry, or marketcap"),
    value: str = Query(..., description="Group value"),
    threshold_multiplier: float = Query(2.0, ge=1.1, le=10.0),
    db: Session = Depends(get_db)
):
    """
    Get volume spike alerts for a specific group.
    """
    try:
        from app.features.live.services import LiveDataService
        service = LiveDataService(db)
        result = service.get_volume_spikes(group, value, threshold_multiplier)

        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting volume spikes: {e}")
        raise HTTPException(status_code=500, detail=str(e))
