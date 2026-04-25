#!/usr/bin/env python3
"""
CLI for size chart scraping.

Provides command-line interface for:
- Running scrapers manually
- Testing scrapers
- Triggering Temporal workflows
- Managing size chart data

Usage:
    # Scrape a single brand
    python scraper_cli.py scrape --brand "H&M"

    # Scrape all brands
    python scraper_cli.py scrape-all

    # Test scraper without saving
    python scraper_cli.py test --brand "H&M"

    # Scrape custom URL
    python scraper_cli.py custom --brand "Nike" --url "https://..."

    # Trigger Temporal workflow
    python scraper_cli.py workflow --brand "H&M"

    # Show stats
    python scraper_cli.py stats
"""
import asyncio
import argparse
import sys
import logging
from app.database import SessionLocal
from app.scraper_service import ScraperService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def scrape_brand(brand_name: str, update_db: bool = True):
    """Scrape a single brand."""
    logger.info(f"Scraping {brand_name}...")

    db = SessionLocal()
    try:
        service = ScraperService(db)
        result = service.scrape_brand(brand_name, update_db=update_db)

        if result['success']:
            print(f"\n✅ Success!")
            print(f"   Brand: {result['brand']}")
            print(f"   Entries scraped: {result['entries_scraped']}")
            if update_db:
                print(f"   Entries saved: {result['entries_saved']}")
        else:
            print(f"\n❌ Failed!")
            print(f"   Brand: {result['brand']}")
            print(f"   Error: {result.get('error', 'Unknown error')}")
            sys.exit(1)

    finally:
        db.close()


def scrape_all_brands(update_db: bool = True):
    """Scrape all brands."""
    logger.info("Scraping all brands...")

    db = SessionLocal()
    try:
        service = ScraperService(db)
        results = service.scrape_all_brands(update_db=update_db)

        print(f"\n📊 Results Summary:")
        print(f"   Total brands: {len(results)}")

        successful = [r for r in results if r['success']]
        failed = [r for r in results if not r['success']]

        print(f"   Successful: {len(successful)}")
        print(f"   Failed: {len(failed)}")

        if successful:
            total_entries = sum(r.get('entries_saved', 0) for r in successful)
            print(f"   Total entries saved: {total_entries}")

        if failed:
            print(f"\n❌ Failed brands:")
            for r in failed:
                print(f"   - {r['brand']}: {r.get('error', 'Unknown')}")

    finally:
        db.close()


def scrape_custom_url(brand_name: str, url: str, category: str, gender: str, region: str):
    """Scrape a custom URL."""
    logger.info(f"Scraping custom URL for {brand_name}...")

    db = SessionLocal()
    try:
        service = ScraperService(db)
        result = service.scrape_custom_url(
            brand_name=brand_name,
            url=url,
            category=category,
            gender=gender,
            region=region,
            update_db=True
        )

        if result['success']:
            print(f"\n✅ Success!")
            print(f"   Brand: {result['brand']}")
            print(f"   Entries scraped: {result['entries_scraped']}")
            print(f"   Entries saved: {result['entries_saved']}")
        else:
            print(f"\n❌ Failed!")
            print(f"   Error: {result.get('error', 'Unknown error')}")
            sys.exit(1)

    finally:
        db.close()


def show_stats():
    """Show scraping statistics."""
    db = SessionLocal()
    try:
        service = ScraperService(db)
        stats = service.get_scraping_stats()

        print(f"\n📊 Size Chart Database Stats:")
        print(f"   Total brands: {stats['total_brands']}")
        print(f"   Total entries: {stats['total_entries']}")

        print(f"\n   By brand:")
        for brand, count in stats['by_brand'].items():
            print(f"   - {brand}: {count} entries")

    finally:
        db.close()


async def trigger_workflow(brand_name: str = None):
    """Trigger Temporal workflow."""
    try:
        from temporalio.client import Client
        from app.temporal_workflows.workflows import ScrapeBrandWorkflow, ScrapeAllBrandsWorkflow

        temporal_host = 'localhost:7233'
        logger.info(f"Connecting to Temporal at {temporal_host}")

        client = await Client.connect(temporal_host)

        if brand_name:
            logger.info(f"Starting workflow for {brand_name}")
            result = await client.execute_workflow(
                ScrapeBrandWorkflow.run,
                brand_name,
                id=f"scrape-{brand_name}-{asyncio.get_event_loop().time()}",
                task_queue="size-chart-scraper"
            )
        else:
            logger.info("Starting workflow for all brands")
            result = await client.execute_workflow(
                ScrapeAllBrandsWorkflow.run,
                True,  # parallel
                id=f"scrape-all-{asyncio.get_event_loop().time()}",
                task_queue="size-chart-scraper"
            )

        print(f"\n✅ Workflow completed!")
        print(f"   Result: {result}")

    except Exception as e:
        logger.error(f"Error triggering workflow: {e}")
        print(f"\n❌ Failed to trigger workflow!")
        print(f"   Error: {e}")
        print(f"\n   Make sure:")
        print(f"   1. Temporal server is running (temporal server start-dev)")
        print(f"   2. Worker is running (python temporal_worker.py)")
        sys.exit(1)


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Size chart scraper CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Scrape single brand
    scrape_parser = subparsers.add_parser('scrape', help='Scrape a single brand')
    scrape_parser.add_argument('--brand', required=True, help='Brand name (e.g., "H&M")')
    scrape_parser.add_argument('--no-save', action='store_true', help='Test without saving to DB')

    # Scrape all brands
    scrape_all_parser = subparsers.add_parser('scrape-all', help='Scrape all brands')
    scrape_all_parser.add_argument('--no-save', action='store_true', help='Test without saving to DB')

    # Scrape custom URL
    custom_parser = subparsers.add_parser('custom', help='Scrape a custom URL')
    custom_parser.add_argument('--brand', required=True, help='Brand name')
    custom_parser.add_argument('--url', required=True, help='URL to scrape')
    custom_parser.add_argument('--category', default='tops', help='Category (default: tops)')
    custom_parser.add_argument('--gender', default='unisex', help='Gender (default: unisex)')
    custom_parser.add_argument('--region', default='US', help='Region (default: US)')

    # Show stats
    subparsers.add_parser('stats', help='Show database statistics')

    # Trigger workflow
    workflow_parser = subparsers.add_parser('workflow', help='Trigger Temporal workflow')
    workflow_parser.add_argument('--brand', help='Brand name (optional, scrapes all if not specified)')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Execute command
    if args.command == 'scrape':
        scrape_brand(args.brand, update_db=not args.no_save)
    elif args.command == 'scrape-all':
        scrape_all_brands(update_db=not args.no_save)
    elif args.command == 'custom':
        scrape_custom_url(args.brand, args.url, args.category, args.gender, args.region)
    elif args.command == 'stats':
        show_stats()
    elif args.command == 'workflow':
        asyncio.run(trigger_workflow(args.brand))


if __name__ == "__main__":
    main()
