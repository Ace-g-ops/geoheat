# routers/ai_density.py
from fastapi import APIRouter, HTTPException, Query
from typing import List
from services.ai_density import fetch_points, run_dbscan

router = APIRouter()

@router.get("/ai/density")
async def ai_density(
    collections: List[str] = Query(["restaurants", "banks", "hospittals", "Pharmacy", "PetrolStation"], description="Mongo collections to use"),
    radius_km: float = Query(0.5, gt=0, description="Neighborhood radius in km"),
    min_samples: int = Query(5, ge=1, description="Min points to form a dense region"),
    top_k: int = Query(3, ge=1, description="Mark top-k clusters as high-density")
):
    points = await fetch_points(collections)
    result = run_dbscan(points, radius_km=radius_km, min_samples=min_samples)

    if result["summary"]["n_points"] == 0:
        raise HTTPException(status_code=404, detail="No geo points found in selected collections.")

    # flag top-k clusters
    for i, c in enumerate(result["clusters"]):
        c["high_density"] = (i < top_k)

    return result
