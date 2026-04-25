#!/usr/bin/env python3
"""
Temporal worker for size chart scraping.

This worker:
1. Connects to Temporal server
2. Registers workflows and activities
3. Polls for and executes tasks
4. Can run scheduled workflows

Usage:
    # Start worker
    python temporal_worker.py

    # With custom Temporal server
    TEMPORAL_HOST=localhost:7233 python temporal_worker.py
"""
import asyncio
import logging
import os
from temporalio.client import Client
from temporalio.worker import Worker

from app.temporal_workflows.workflows import (
    ScrapeBrandWorkflow,
    ScrapeAllBrandsWorkflow,
    ScheduledScrapeWorkflow,
    ScrapeCustomUrlWorkflow,
    ScrapeMyntraAutoDiscoveryWorkflow
)

from app.temporal_workflows.activities import (
    scrape_brand_activity,
    scrape_all_brands_activity,
    scrape_custom_url_activity,
    scrape_myntra_auto_discovery_activity,
    init_myntra_browser_activity,
    discover_myntra_brands_activity,
    scrape_myntra_brand_activity,
    close_myntra_browser_activity,
    get_scraping_stats_activity,
    send_notification_activity
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    """Main worker function."""

    # Get Temporal server address from environment
    temporal_host = os.getenv('TEMPORAL_HOST', 'localhost:7233')
    task_queue = os.getenv('TEMPORAL_TASK_QUEUE', 'size-chart-scraper')

    logger.info(f"Connecting to Temporal server at {temporal_host}")

    # Connect to Temporal server
    client = await Client.connect(temporal_host)

    logger.info(f"Starting worker on task queue: {task_queue}")

    # Create worker
    worker = Worker(
        client,
        task_queue=task_queue,
        workflows=[
            ScrapeBrandWorkflow,
            ScrapeAllBrandsWorkflow,
            ScheduledScrapeWorkflow,
            ScrapeCustomUrlWorkflow,
            ScrapeMyntraAutoDiscoveryWorkflow
        ],
        activities=[
            scrape_brand_activity,
            scrape_all_brands_activity,
            scrape_custom_url_activity,
            scrape_myntra_auto_discovery_activity,
            init_myntra_browser_activity,
            discover_myntra_brands_activity,
            scrape_myntra_brand_activity,
            close_myntra_browser_activity,
            get_scraping_stats_activity,
            send_notification_activity
        ]
    )

    logger.info("✅ Worker started successfully")
    logger.info("Waiting for tasks...")

    # Run worker until interrupted
    await worker.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n👋 Worker stopped")
