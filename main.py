# from fastapi import FastAPI

# app = FastAPI()

# @app.get("/")
# def read_root():
#     return {"message": "Hello World"}


from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
import requests
import math

app = FastAPI(title="Restaurant Density API", version="1.0.0")

# Pydantic models for request/response
class LocationRequest(BaseModel):
    lat: float
    lng: float
    radius: int = 1000

class RestaurantResponse(BaseModel):
    name: str
    lat: float
    lng: float
    cuisine: str

class ClusterResponse(BaseModel):
    cluster_id: int
    restaurant_count: int
    center: Dict[str, float]
    cluster_strength: float
    restaurants: List[RestaurantResponse]

class DensityAnalysisResponse(BaseModel):
    total_restaurants: int
    density_per_km2: float
    density_level: str
    clusters: List[ClusterResponse]
    cluster_count: int
    clustered_restaurants: int
    scattered_restaurants: int
    insights: List[str]

# OpenStreetMap functions
def get_restaurants_osm(lat: float, lng: float, radius: int = 1000) -> List[Dict]:
    """Get restaurants from OpenStreetMap"""
    url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json][timeout:10];
    (
      node["amenity"="restaurant"](around:{radius},{lat},{lng});
      way["amenity"="restaurant"](around:{radius},{lat},{lng});
    );
    out center;
    """
    
    try:
        response = requests.post(url, data=query)
        data = response.json()
        restaurants = []
        
        for element in data.get('elements', []):
            if element.get('tags', {}).get('name'):
                restaurants.append({
                    'name': element['tags']['name'],
                    'lat': element.get('lat') or element.get('center', {}).get('lat'),
                    'lng': element.get('lon') or element.get('center', {}).get('lon'),
                    'cuisine': element['tags'].get('cuisine', 'unknown')
                })
        
        return restaurants
    
    except Exception as e:
        print(f"Error fetching restaurants: {e}")
        return []

def calculate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two points in meters"""
    lat1, lng1, lat2, lng2 = map(math.radians, [lat1, lng1, lat2, lng2])
    
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
    c = 2 * math.asin(math.sqrt(a))
    r = 6371000  # Radius of earth in meters
    return c * r

def find_restaurant_clusters(restaurants: List[Dict], max_distance: float = 200) -> List[Dict]:
    """Find restaurant clusters"""
    if len(restaurants) < 2:
        return []
    
    clusters = []
    used_restaurants = set()
    
    for i, restaurant in enumerate(restaurants):
        if i in used_restaurants:
            continue
            
        current_cluster = [restaurant]
        used_restaurants.add(i)
        
        for j, other_restaurant in enumerate(restaurants):
            if j in used_restaurants or i == j:
                continue
                
            distance = calculate_distance(
                restaurant['lat'], restaurant['lng'],
                other_restaurant['lat'], other_restaurant['lng']
            )
            
            if distance <= max_distance:
                current_cluster.append(other_restaurant)
                used_restaurants.add(j)
        
        if len(current_cluster) >= 3:
            center_lat = sum(r['lat'] for r in current_cluster) / len(current_cluster)
            center_lng = sum(r['lng'] for r in current_cluster) / len(current_cluster)
            
            clusters.append({
                'cluster_id': len(clusters),
                'restaurant_count': len(current_cluster),
                'restaurants': current_cluster,
                'center': {
                    'lat': center_lat,
                    'lng': center_lng
                },
                'cluster_strength': len(current_cluster) / len(restaurants)
            })
    
    return clusters

def analyze_restaurant_density_with_clusters(restaurants: List[Dict], search_radius: int = 1000) -> Dict[str, Any]:
    """Complete density analysis"""
    area_km2 = math.pi * (search_radius/1000)**2
    basic_density = len(restaurants) / area_km2 if area_km2 > 0 else 0
    
    clusters = find_restaurant_clusters(restaurants, max_distance=200)
    
    clustered_restaurants = sum(cluster['restaurant_count'] for cluster in clusters)
    scattered_restaurants = len(restaurants) - clustered_restaurants
    
    if basic_density >= 50:
        density_level = "Very High"
    elif basic_density >= 25:
        density_level = "High"  
    elif basic_density >= 10:
        density_level = "Medium"
    else:
        density_level = "Low"
    
    insights = []
    insights.append(f"This area has {density_level.lower()} store restaurant density")
    
    if len(clusters) == 0:
        insights.append("Restaurants are scattered - no clear dining districts")
        insights.append("Good opportunity for creating a food hub")
    elif len(clusters) == 1:
        largest_cluster = clusters[0]
        insights.append(f"Main dining hotspot has {largest_cluster['restaurant_count']} restaurants")
        insights.append("Concentrated dining area - high competition but good foot traffic")
    else:
        largest_cluster = max(clusters, key=lambda x: x['restaurant_count'])
        insights.append(f"Found {len(clusters)} dining districts")
        insights.append(f"Largest hotspot has {largest_cluster['restaurant_count']} restaurants")
        insights.append("Multiple dining options spread across the area")
    
    if density_level in ["Very High", "High"] and len(clusters) > 0:
        insights.append("⚠️ High competition - consider unique concept or different location")
    elif density_level == "Medium" and len(clusters) <= 1:
        insights.append("✅ Balanced market - good opportunity for new restaurant")
    elif density_level == "Low":
        insights.append("✅ Underserved area - great opportunity for new dining establishment")
    
    return {
        'total_restaurants': len(restaurants),
        'density_per_km2': round(basic_density, 2),
        'density_level': density_level,
        'clusters': clusters,
        'cluster_count': len(clusters),
        'clustered_restaurants': clustered_restaurants,
        'scattered_restaurants': scattered_restaurants,
        'insights': insights
    }

# FastAPI Endpoints
@app.get("/")
def root():
    return {
        "message": "Restaurant Density API", 
        "docs": "/docs",
        "endpoints": [
            "POST /analyze-density - Analyze restaurant density for a location",
            "GET /test-lagos - Test with predefined Lagos locations"
        ]
    }

@app.post("/analyze-density", response_model=DensityAnalysisResponse)
def analyze_density(request: LocationRequest):
    """
    Analyze restaurant density for a given location
    
    Example request:
    {
        "lat": 6.4281,
        "lng": 3.4219,
        "radius": 1000
    }
    """
    try:
        # Get restaurants from OpenStreetMap
        restaurants = get_restaurants_osm(request.lat, request.lng, request.radius)
        
        if not restaurants:
            raise HTTPException(status_code=404, detail="No restaurants found in this area")
        
        # Analyze density and clusters
        analysis = analyze_restaurant_density_with_clusters(restaurants, request.radius)
        
        return DensityAnalysisResponse(**analysis)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.get("/test-lagos")
def test_lagos_areas():
    """Test endpoint with predefined Lagos locations"""
    areas = {
        "Victoria Island": {"lat": 6.4281, "lng": 3.4219},
        "Lekki": {"lat": 6.4474, "lng": 3.4713}, 
        "Ikeja": {"lat": 6.5833, "lng": 3.3500},
        "Surulere": {"lat": 6.5039, "lng": 3.3593}
    }
    
    results = {}
    
    for area_name, coords in areas.items():
        try:
            restaurants = get_restaurants_osm(coords["lat"], coords["lng"])
            analysis = analyze_restaurant_density_with_clusters(restaurants)
            results[area_name] = {
                "total_restaurants": analysis['total_restaurants'],
                "density_level": analysis['density_level'],
                "cluster_count": analysis['cluster_count'],
                "top_insight": analysis['insights'][0] if analysis['insights'] else "No insights"
            }
        except Exception as e:
            results[area_name] = {"error": str(e)}
    
    return {"lagos_areas": results}

@app.get("/restaurants/{lat}/{lng}")
def get_raw_restaurants(lat: float, lng: float, radius: int = 1000):
    """Get raw restaurant data for debugging"""
    try:
        restaurants = get_restaurants_osm(lat, lng, radius)
        return {
            "location": {"lat": lat, "lng": lng, "radius": radius},
            "count": len(restaurants),
            "restaurants": restaurants[:10]  # Limit to first 10 for readability
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch restaurants: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
