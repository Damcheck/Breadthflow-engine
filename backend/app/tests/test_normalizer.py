import time
from app.providers.normalizer import TickNormalizer

def test_normalizer_valid_tick():
    norm = TickNormalizer()
    raw = {
        "symbol": "AAPL",
        "price": 150.0,
        "bid": 149.9,
        "ask": 150.1,
        "timestamp": time.time(),
        "prev_close": 148.0,
        "sequence_id": 1
    }
    tick = norm.normalize(raw, "mock")
    assert tick is not None
    assert tick.symbol == "AAPL"
    assert tick.price == 150.0
    assert not tick.missing_bid_ask
    assert not tick.zero_or_negative_price
    assert not tick.delayed_tick

def test_normalizer_quality_flags():
    norm = TickNormalizer()
    ts = time.time() - 5.0 # Delayed
    
    raw = {
        "symbol": "MSFT",
        "price": -10.0, # Bad
        "timestamp": ts,
        "sequence_id": 1
    }
    
    tick = norm.normalize(raw, "mock")
    assert tick is not None
    assert tick.zero_or_negative_price == True
    assert tick.missing_bid_ask == True
    assert tick.missing_previous_close == True
    assert tick.delayed_tick == True

def test_normalizer_spike_detection():
    norm = TickNormalizer()
    ts = time.time()
    
    # Tick 1
    t1 = norm.normalize({"symbol": "SPY", "price": 100.0, "timestamp": ts, "sequence_id": 1}, "mock")
    assert not t1.suspicious_spike
    
    # Tick 2 - massive jump
    t2 = norm.normalize({"symbol": "SPY", "price": 110.0, "timestamp": ts+1, "sequence_id": 2}, "mock")
    assert t2.suspicious_spike == True # 10% jump

def test_normalizer_duplicate_and_out_of_order():
    norm = TickNormalizer()
    ts = time.time()
    
    t1 = norm.normalize({"symbol": "QQQ", "price": 100.0, "timestamp": ts, "sequence_id": 2}, "mock")
    assert not t1.out_of_order_tick
    assert not t1.duplicate_tick
    
    # Duplicate seq
    t2 = norm.normalize({"symbol": "QQQ", "price": 100.0, "timestamp": ts+1, "sequence_id": 2}, "mock")
    assert t2.duplicate_tick == True
    
    # Out of order ts
    t3 = norm.normalize({"symbol": "QQQ", "price": 100.0, "timestamp": ts-1, "sequence_id": 3}, "mock")
    assert t3.out_of_order_tick == True
