import os
import logging
import signal
import sys
import time
from datetime import datetime
from dotenv import load_dotenv

from my_final_project.crew import build_crew
from my_final_project.scheduler import create_default_scheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('financial_market_summary.log')
    ]
)
logger = logging.getLogger(__name__)

def run_financial_pipeline():
    """Run the financial news pipeline."""
    try:
        logger.info("=== STARTING FINANCIAL PIPELINE ===")
        logger.info(f"Execution time: {datetime.now().isoformat()}")
        
        # Build and run the crew
        crew = build_crew()
        logger.info("Crew built successfully. Starting tasks...")
        
        # Run the pipeline
        result = crew.kickoff()
        
        logger.info("\n=== PIPELINE EXECUTION COMPLETE ===")
        logger.info("Summary of results:")
        
        # Log the results in a structured way
        if isinstance(result, dict):
            for task_id, task_result in result.items():
                status = 'SUCCESS' if task_result.get('success', False) else 'FAILED'
                logger.info(f"Task '{task_id}': {status}")
                if 'error' in task_result:
                    logger.error(f"Error in {task_id}: {task_result['error']}")
        else:
            logger.info(f"Pipeline result: {result}")
            
        return result
        
    except Exception as e:
        logger.error(f"Error in financial pipeline: {e}", exc_info=True)
        raise

def setup_environment():
    """Set up environment and verify required variables."""
    # Load environment variables
    load_dotenv()
    
    # Verify required environment variables
    required_vars = [
        'TAVILY_API_KEY',
        'GEMINI_API_KEY',
        'TELEGRAM_BOT_TOKEN',
        'TELEGRAM_CHAT_ID'
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
    
    # Set LLM_PROVIDER and MODEL if not set (Gemini-only)
    os.environ.setdefault('LLM_PROVIDER', 'gemini')
    os.environ.setdefault('MODEL', 'gemini/gemini-1.5-flash')

def run_once():
    """Run the pipeline once and exit."""
    setup_environment()
    logger.info("Running financial pipeline once...")
    return run_financial_pipeline()

def run_scheduled():
    """Run the pipeline on a schedule after market close."""
    setup_environment()
    logger.info("Starting financial pipeline scheduler...")
    
    # Initialize scheduler
    scheduler = create_default_scheduler()
    
    # Schedule the pipeline to run after market close
    scheduler.schedule_daily_market_close_task(
        task_func=run_financial_pipeline,
        task_id="daily_financial_summary",
        hour=16,  # 4 PM ET
        minute=5   # 5 minutes after market close
    )
    
    # Register signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        logger.info("Shutting down scheduler...")
        scheduler.stop()
        sys.exit(0)
        
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start the scheduler
    if scheduler.start():
        logger.info("Scheduler started. Waiting for market close...")
        logger.info("Press Ctrl+C to exit")
        
        # Keep the main thread alive
        while True:
            time.sleep(1)
    else:
        logger.error("Failed to start scheduler")
        return False

def main():
    """Main entry point for the application."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Financial News Summary Pipeline')
    parser.add_argument('--once', action='store_true', help='Run once and exit')
    parser.add_argument('--schedule', action='store_true', 
                       help='Run on schedule after market close')
    
    args = parser.parse_args()
    
    try:
        if args.once:
            run_once()
        elif args.schedule:
            run_scheduled()
        else:
            # Default behavior: run once
            run_once()
            
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
