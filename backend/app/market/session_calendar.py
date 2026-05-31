"""Market Session Calendar for tracking open/close and boundaries."""
import datetime
import pytz
from typing import Dict, Any

class SessionCalendar:
    """Tracks current market session and triggers session resets."""
    def __init__(self, timezone_str: str = "America/New_York"):
        self.tz = pytz.timezone(timezone_str)
        self.current_session = "CLOSED"  # REGULAR, PREMARKET, AFTERHOURS, CLOSED
        self.last_reset_date = None

    def get_market_state(self, timestamp: float) -> Dict[str, Any]:
        """Determine market state from a unix timestamp."""
        dt = datetime.datetime.fromtimestamp(timestamp, self.tz)
        
        # Simplistic checks (no holiday calendar yet)
        if dt.weekday() >= 5: # Saturday/Sunday
            return {"session": "CLOSED", "needs_reset": False}

        time_val = dt.time()
        
        # 04:00 to 09:30
        premarket_start = datetime.time(4, 0)
        regular_start = datetime.time(9, 30)
        regular_end = datetime.time(16, 0)
        afterhours_end = datetime.time(20, 0)

        new_session = "CLOSED"
        if premarket_start <= time_val < regular_start:
            new_session = "PREMARKET"
        elif regular_start <= time_val < regular_end:
            new_session = "REGULAR"
        elif regular_end <= time_val < afterhours_end:
            new_session = "AFTERHOURS"

        needs_reset = False
        # Reset session highs/lows if crossing into regular from another state 
        # (or first time on a new day)
        date_str = dt.strftime("%Y-%m-%d")
        if new_session == "REGULAR" and self.last_reset_date != date_str:
            needs_reset = True
            self.last_reset_date = date_str

        self.current_session = new_session

        return {
            "session": new_session,
            "needs_reset": needs_reset,
            "date": date_str
        }
