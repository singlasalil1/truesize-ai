#!/usr/bin/env python3
"""
Run Myntra scraper as a Temporal workflow.

This script:
1. Connects to Temporal server
2. Starts the Myntra auto-discovery workflow
3. Waits for completion
4. Shows results

Usage:
    # Basic usage (5 brands, 2 products each)
    python3 run_myntra_temporal.py

    # Custom configuration
    python3 run_myntra_temporal.py --max-brands 10 --products-per-brand 3

Prerequisites:
    # 1. Start Temporal server (in separate terminal)
    temporal server start-dev

    # 2. Start Temporal worker (in separate terminal)
    python3 temporal_worker.py
"""
import asyncio
import argparse
import os
from temporalio.client import Client
from app.temporal_workflows.workflows import ScrapeMyntraAutoDiscoveryWorkflow


async def main():
    parser = argparse.ArgumentParser(description="Run Myntra scraper as Temporal workflow")
    parser.add_argument(
        '--max-brands',
        type=int,
        default=5,
        help='Maximum number of brands to discover (default: 5)'
    )
    parser.add_argument(
        '--products-per-brand',
        type=int,
        default=2,
        help='Products to scrape per brand (default: 2)'
    )
    parser.add_argument(
        '--temporal-host',
        default='localhost:7233',
        help='Temporal server host (default: localhost:7233)'
    )

    args = parser.parse_args()

    print("=" * 70)
    print("MYNTRA SCRAPER - TEMPORAL WORKFLOW")
    print("=" * 70)
    print()
    print(f"Configuration:")
    print(f"  Max brands: {args.max_brands}")
    print(f"  Products per brand: {args.products_per_brand}")
    print(f"  Temporal server: {args.temporal_host}")
    print()
    print("=" * 70)
    print()

    # Connect to Temporal server
    print(f"Connecting to Temporal server at {args.temporal_host}...")
    client = await Client.connect(args.temporal_host)
    print("✅ Connected to Temporal server")
    print()

    # Start workflow
    print("🚀 Starting Myntra auto-discovery workflow...")
    print("   (Browser will open automatically)")
    print()

    workflow_id = f"myntra-auto-discovery-{asyncio.get_event_loop().time()}"

    handle = await client.start_workflow(
        ScrapeMyntraAutoDiscoveryWorkflow.run,
        args=[args.max_brands, args.products_per_brand],
        id=workflow_id,
        task_queue="size-chart-scraper"
    )

    print(f"✅ Workflow started")
    print(f"   Workflow ID: {workflow_id}")
    print(f"   Run ID: {handle.result_run_id}")
    print()
    print("⏳ Waiting for workflow to complete...")
    print("   (This may take several minutes)")
    print()

    # Wait for result
    result = await handle.result()

    # Display results
    print()
    print("=" * 70)
    print("WORKFLOW COMPLETE!")
    print("=" * 70)
    print()

    if result.get('success'):
        print(f"✅ SUCCESS!")
        print()
        print(f"📊 Results:")
        print(f"   Brands discovered: {', '.join(result.get('brands', []))}")
        print(f"   Total entries scraped: {result.get('entries_scraped', 0)}")
        print(f"   Total entries saved: {result.get('entries_saved', 0)}")
        print()
        print(f"Configuration:")
        print(f"   Max brands: {result.get('max_brands', args.max_brands)}")
        print(f"   Products per brand: {result.get('products_per_brand', args.products_per_brand)}")
        print()
        print("=" * 70)
        print()
        print("💾 Data saved to database!")
        print("   View at: http://localhost:8000/dashboard")
        print("   (Start server with: uvicorn app.main:app --reload)")
    else:
        print(f"❌ FAILED!")
        print()
        print(f"Error: {result.get('error', 'Unknown error')}")
        print()
        print("=" * 70)

    print()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n❌ Workflow cancelled by user")
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
