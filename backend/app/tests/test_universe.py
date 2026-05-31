import os
from app.universe.universe_loader import UniverseLoader
from app.models.config import AppConfig
from app.universe.universe_repository import UniverseRepository

def test_universe_loader():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    loader = UniverseLoader(os.path.join(base_dir, "universe", "universes"))
    
    spy_syms = loader.load("SPY")
    assert len(spy_syms) > 0
    
    # Check AAPL is in there
    aapl = next((s for s in spy_syms if s.symbol == "AAPL"), None)
    assert aapl is not None
    assert aapl.sector == "Technology"
    assert aapl.active == True

def test_universe_repository():
    cfg = AppConfig()
    repo = UniverseRepository(cfg)
    
    syms = repo.get_all_symbols()
    assert len(syms) > 0
    assert "AAPL" in syms
    assert "IWM" in syms
    
    info = repo.get_symbol_info("MSFT")
    assert info is not None
    assert info.symbol == "MSFT"
