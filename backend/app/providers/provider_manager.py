"""Provider Manager — loads and manages the active market data provider."""
from app.providers.base_provider import MarketDataProvider
from app.providers.mock_provider import MockProvider
from app.providers.replay_provider import ReplayProvider

class ProviderManager:
    @staticmethod
    def get_provider(cfg) -> MarketDataProvider:
        provider_name = cfg.live.provider.lower()
        
        if provider_name == "mock":
            return MockProvider(cfg)
        elif provider_name == "replay":
            return ReplayProvider(cfg)
        elif provider_name == "polygon":
            from app.providers.polygon_provider import PolygonProvider
            return PolygonProvider(cfg)
        elif provider_name == "tradier":
            from app.providers.tradier_provider import TradierProvider
            return TradierProvider(cfg)
        elif provider_name == "alpaca":
            from app.providers.alpaca_provider import AlpacaProvider
            return AlpacaProvider(cfg)
        else:
            raise ValueError(f"Unknown provider: {provider_name}")
