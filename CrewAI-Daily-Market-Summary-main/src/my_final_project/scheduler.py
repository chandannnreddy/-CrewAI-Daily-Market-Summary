"""Scheduler for running financial summary tasks after US market close."""
import logging
import time
from datetime import datetime, time as dt_time, timedelta
from typing import Callable, Optional

import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

class MarketScheduler:
    """Scheduler that runs tasks after US market close (4 PM ET / 8 PM UTC)."""
    
    def __init__(self, timezone: str = 'US/Eastern'):
        """Initialize the market scheduler.
        
        Args:
            timezone: Timezone for market hours (default: US/Eastern)
        """
        self.timezone = pytz.timezone(timezone)
        self.scheduler = BackgroundScheduler(timezone=self.timezone)
        self.jobs = {}

    def schedule_daily_market_close_task(
        self, 
        task_func: Callable,
        task_id: str,
        hour: int = 16,  # 4 PM ET
        minute: int = 0,
        **kwargs
    ) -> bool:
        """Schedule a task to run after market close.
        
        Args:
            task_func: The function to run
            task_id: Unique identifier for the task
            hour: Hour to run (24h format, in market timezone)
            minute: Minute to run
            **kwargs: Additional arguments to pass to task_func
            
        Returns:
            bool: True if scheduling was successful
        """
        try:
            trigger = CronTrigger(
                day_of_week='mon-fri',  # Only weekdays
                hour=hour,
                minute=minute,
                timezone=self.timezone
            )
            
            self.jobs[task_id] = self.scheduler.add_job(
                task_func,
                trigger=trigger,
                id=task_id,
                **kwargs
            )
            
            logger.info(
                f"Scheduled task '{task_id}' to run at {hour:02d}:{minute:02d} "
                f"{self.timezone.zone} (market time) on weekdays"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to schedule task '{task_id}': {e}")
            return False
    
    def start(self) -> bool:
        """Start the scheduler."""
        if not self.scheduler.running:
            try:
                self.scheduler.start()
                logger.info("Market scheduler started")
                return True
            except Exception as e:
                logger.error(f"Failed to start scheduler: {e}")
                return False
        return True
    
    def stop(self) -> bool:
        """Stop the scheduler."""
        if self.scheduler.running:
            try:
                self.scheduler.shutdown()
                logger.info("Market scheduler stopped")
                return True
            except Exception as e:
                logger.error(f"Error stopping scheduler: {e}")
                return False
        return True
    
    @staticmethod
    def is_market_open() -> bool:
        """Check if the US stock market is currently open."""
        ny_tz = pytz.timezone('US/Eastern')
        now = datetime.now(ny_tz)
        
        # Check if it's a weekday (0 = Monday, 6 = Sunday)
        if now.weekday() >= 5:  # Saturday or Sunday
            return False
            
        # Check if it's a market holiday (simplified - would need actual holiday calendar)
        # TODO: Implement proper holiday calendar
        
        # Market hours: 9:30 AM to 4:00 PM ET
        market_open = dt_time(9, 30, tzinfo=ny_tz)
        market_close = dt_time(16, 0, tzinfo=ny_tz)
        
        current_time = now.time()
        return market_open <= current_time <= market_close
    
    def run_after_market_close(self, task_func: Callable, task_id: str, **kwargs) -> bool:
        """Run a task after market close, or immediately if after hours."""
        if not self.is_market_open():
            logger.info(f"Market is closed, running task '{task_id}' immediately")
            try:
                task_func(**kwargs)
                return True
            except Exception as e:
                logger.error(f"Error running task '{task_id}': {e}")
                return False
        else:
            # Schedule for 5 minutes after market close
            return self.schedule_daily_market_close_task(
                task_func=task_func,
                task_id=task_id,
                hour=16,  # 4 PM ET
                minute=5,  # 5 minutes after close
                **kwargs
            )

def create_default_scheduler() -> MarketScheduler:
    """Create a pre-configured market scheduler."""
    scheduler = MarketScheduler()
    return scheduler

# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    def sample_task():
        print("Running sample task after market close!")
    
    scheduler = create_default_scheduler()
    
    # Schedule a sample task to run at 4:05 PM ET on weekdays
    scheduler.schedule_daily_market_close_task(
        task_func=sample_task,
        task_id="sample_task",
        hour=16,
        minute=5
    )
    
    try:
        scheduler.start()
        print("Scheduler running. Press Ctrl+C to exit.")
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        scheduler.stop()
        print("\nScheduler stopped.")
