import datetime
import pytz
from app.market.session_calendar import SessionCalendar

def test_session_calendar_weekend():
    cal = SessionCalendar("America/New_York")
    
    # Oct 18, 2025 is a Saturday
    dt = datetime.datetime(2025, 10, 18, 12, 0, tzinfo=pytz.timezone("America/New_York"))
    ts = dt.timestamp()
    
    state = cal.get_market_state(ts)
    assert state["session"] == "CLOSED"
    assert state["needs_reset"] == False

def test_session_calendar_premarket():
    cal = SessionCalendar("America/New_York")
    
    # Oct 17, 2025 is a Friday
    dt = datetime.datetime(2025, 10, 17, 8, 30, tzinfo=pytz.timezone("America/New_York"))
    ts = dt.timestamp()
    
    state = cal.get_market_state(ts)
    assert state["session"] == "PREMARKET"
    assert state["needs_reset"] == False

def test_session_calendar_regular_reset():
    cal = SessionCalendar("America/New_York")
    
    # Enter Regular
    dt = datetime.datetime(2025, 10, 17, 9, 31, tzinfo=pytz.timezone("America/New_York"))
    ts = dt.timestamp()
    
    state = cal.get_market_state(ts)
    assert state["session"] == "REGULAR"
    assert state["needs_reset"] == True # First time entering regular on this day
    
    # Second tick in regular
    dt2 = datetime.datetime(2025, 10, 17, 9, 32, tzinfo=pytz.timezone("America/New_York"))
    ts2 = dt2.timestamp()
    
    state2 = cal.get_market_state(ts2)
    assert state2["session"] == "REGULAR"
    assert state2["needs_reset"] == False # No reset needed again
