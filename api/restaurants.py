from fastapi import APIRouter
from models.schemas import Restaurants
from services import restaurants as restaurant_service

router = APIRouter()

@router.post("/restaurants")
async def add_restaurant(payload: Restaurants):
    return await restaurant_service.create_restaurant(payload)

@router.get("/restaurants")
async def list_restaurants():
    return await restaurant_service.get_all_restaurants()

@router.get("/restaurants/cluster/{cluster_id}")
async def list_restaurants_by_cluster(cluster_id: int):
    return await restaurant_service.get_restaurants_by_cluster(cluster_id)