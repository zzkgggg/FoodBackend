from fastapi import APIRouter
from . import routes_auth, routes_users, routes_friends, routes_posts, routes_points


api_router = APIRouter()
api_router.include_router(routes_auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(routes_users.router, prefix="/users", tags=["users"])
api_router.include_router(routes_friends.router, prefix="/friends", tags=["friends"])
api_router.include_router(routes_posts.router, prefix="/posts", tags=["posts"])
api_router.include_router(routes_points.router, prefix="/points", tags=["points"])

