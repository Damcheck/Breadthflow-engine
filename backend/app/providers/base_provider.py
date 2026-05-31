"""Base Provider Interface for real and mock market data."""
from abc import ABC, abstractmethod
from typing import AsyncGenerator, List, Dict
from app.models.tick import Tick

class MarketDataProvider(ABC):
    """Interface that all market data providers must implement."""

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to the provider."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection cleanly."""
        pass

    @abstractmethod
    async def subscribe(self, symbols: List[str]) -> bool:
        """Subscribe to real-time ticks for the given symbols."""
        pass

    @abstractmethod
    async def unsubscribe(self, symbols: List[str]) -> bool:
        """Unsubscribe from symbols."""
        pass

    @abstractmethod
    async def stream_ticks(self) -> AsyncGenerator[Tick, None]:
        """Async generator yielding Tick objects as they arrive."""
        pass

    @abstractmethod
    def get_status(self) -> Dict[str, any]:
        """Return provider-specific status info (connected, active_subs, etc)."""
        pass

    @abstractmethod
    def get_latency(self) -> float:
        """Return current estimated latency in milliseconds."""
        pass

    @abstractmethod
    def get_error_state(self) -> str | None:
        """Return the current error state, if any."""
        pass
