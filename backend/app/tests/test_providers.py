import pytest
from app.providers.provider_manager import ProviderManager
from app.providers.mock_provider import MockProvider
from app.providers.polygon_provider import PolygonProvider
from app.models.config import AppConfig

def test_provider_manager_mock():
    cfg = AppConfig()
    cfg.live.provider = "mock"
    provider = ProviderManager.get_provider(cfg)
    assert isinstance(provider, MockProvider)

def test_provider_manager_polygon():
    cfg = AppConfig()
    cfg.live.provider = "polygon"
    provider = ProviderManager.get_provider(cfg)
    assert isinstance(provider, PolygonProvider)

def test_polygon_provider_safety_block():
    cfg = AppConfig()
    cfg.live.provider = "polygon"
    cfg.live.live_market_data_enabled = False # Default is false
    provider = ProviderManager.get_provider(cfg)
    
    import pytest
    with pytest.raises(ValueError, match="Live market data is disabled"):
        import asyncio
        asyncio.run(provider.connect())
