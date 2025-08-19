# Pydantic Model(requests, response)

from pydantic import BaseModel
from typing import List, Optional

class LocationRequest(BaseModel):
    lat: float
    Ing: float
    radius: int = 1000

    
class BusinessLocation(BaseModel):
    name: str
    lat: float
    Ing: float
    rating: Optional[float]
    price_level: Optional[int]
    business_type: str    


class DensityResponse(BaseModel):
    density_score: float
    business_count: int
    businesses: List[BusinessLocation]
    insights: List[str]     

class MarketGapResponse(BaseModel):
    cuisine_type: str
    competitor_count: int
    market_saturation: float
    opportunity_score: float
    recommendations: List[str]
    target_areas: List[dict]