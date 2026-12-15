"""
API v1 Router package exports.
"""

from fastapi import APIRouter

from robo_market_api.app.api.v1.agent import router as agent_router
from robo_market_api.app.api.v1.alternatives import router as alternatives_router
from robo_market_api.app.api.v1.bom import router as bom_router
from robo_market_api.app.api.v1.engineering import router as engineering_router
from robo_market_api.app.api.v1.health import router as health_router
from robo_market_api.app.api.v1.optimize import router as optimize_router
from robo_market_api.app.api.v1.providers import router as providers_router
from robo_market_api.app.api.v1.search import router as search_router
from robo_market_api.app.api.v1.watchlist import router as watchlist_router
from robo_market_api.app.api.v1.workspaces import router as workspaces_router

v1_router = APIRouter()
v1_router.include_router(health_router)
v1_router.include_router(search_router)
v1_router.include_router(providers_router)
v1_router.include_router(optimize_router)
v1_router.include_router(agent_router)
v1_router.include_router(alternatives_router)
v1_router.include_router(engineering_router)
v1_router.include_router(bom_router)
v1_router.include_router(watchlist_router)
v1_router.include_router(workspaces_router)

__all__ = ["v1_router"]
