"""NEXORA API Routers Package."""

from .audit import router as audit_router
from .chat import router as chat_router
from .costs import router as costs_router
from .health import router as health_router
from .resources import router as resources_router
from .security import router as security_router
from .settings import router as settings_router
from .terraform import router as terraform_router
from .voice import router as voice_router

__all__ = [
    "audit_router",
    "chat_router",
    "costs_router",
    "health_router",
    "resources_router",
    "security_router",
    "settings_router",
    "terraform_router",
    "voice_router",
]
