#!/usr/bin/env python3
"""
Simple automated scraper using schedule library.

No Temporal or cron needed - just run this script and it will
scrape on a schedule automatically.

Usage:
    # Install schedule library
    pip3 install schedule

    # Run the scraper
    python3 auto_scraper.py

    # Run in background (Linux/Mac)
    nohup python3 auto_scraper.py > scraper.log 2>&1 &
"""
import schedule
import time
import logging
from datetime import datetime
from run_myntra_auto_discovery import run_auto_discovery

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def scrape_job():
    """
    Execute scraping job.

    Configure scraping parameters here:
    - max_brands: Number of brands to discover
    - products_per_brand: Products to scrape per brand
    - save_to_db: Whether to save results to database
    """
    logger.info("=" * 70)
    logger.info("Starting scheduled scrape job")
    logger.info(f"Time: {datetime.now()}")
    logger.info("=" * 70)

    try:
        # Run the scraper
        results = run_auto_discovery(
            max_brands=5,              # Discover 5 brands
            products_per_brand=2,      # 2 products per brand
            save_to_db=True            # Save to database
        )

        if results:
            logger.info(f"✅ Scrape completed successfully!")
            logger.info(f"   Total entries: {len(results)}")
            brands = set(entry['brand'] for entry in results)
            logger.info(f"   Brands: {', '.join(sorted(brands))}")
        else:
            logger.warning("⚠️  Scrape completed but no results")

    except Exception as e:
        logger.error(f"❌ Scrape failed: {e}")
        import traceback
        logger.error(traceback.format_exc())

    logger.info("=" * 70)
    logger.info(f"Next scrape scheduled at: {schedule.next_run()}")
    logger.info("=" * 70)
    logger.info("")


def main():
    """Set up schedule and run."""
    logger.info("")
    logger.info("=" * 70)
    logger.info("MYNTRA SCRAPER - AUTOMATED SCHEDULER")
    logger.info("=" * 70)
    logger.info("")

    # ============================================================
    # CONFIGURE YOUR SCHEDULE HERE
    # ============================================================

    # Option 1: Every N hours
    schedule.every(6).hours.do(scrape_job)
    logger.info("📅 Schedule: Every 6 hours")

    # Option 2: Daily at specific time (uncomment to use)
    # schedule.every().day.at("02:00").do(scrape_job)
    # logger.info("📅 Schedule: Daily at 2:00 AM")

    # Option 3: Weekly (uncomment to use)
    # schedule.every().monday.at("10:00").do(scrape_job)
    # logger.info("📅 Schedule: Every Monday at 10:00 AM")

    # Option 4: Multiple schedules (uncomment to use)
    # schedule.every().monday.at("09:00").do(scrape_job)
    # schedule.every().thursday.at("09:00").do(scrape_job)
    # logger.info("📅 Schedule: Monday and Thursday at 9:00 AM")

    # ============================================================

    logger.info("")
    logger.info("🚀 Scheduler started!")
    logger.info(f"   First run: {schedule.next_run()}")
    logger.info("")
    logger.info("Press Ctrl+C to stop")
    logger.info("")

    # Optional: Run immediately on startup
    run_immediately = True  # Set to False to wait for first scheduled time
    if run_immediately:
        logger.info("Running initial scrape now...")
        scrape_job()

    # Main loop - check schedule every minute
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("")
        logger.info("👋 Scheduler stopped by user")
        logger.info("")


if __name__ == "__main__":
    main()
