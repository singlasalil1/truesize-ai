#!/usr/bin/env python3
"""
Temporal scheduler for periodic size chart scraping.

This script sets up scheduled workflows to automatically
update size charts on a regular basis.

Usage:
    # Create daily schedule
    python temporal_scheduler.py --interval daily

    # Create weekly schedule
    python temporal_scheduler.py --interval weekly

    # Create custom schedule (every 6 hours)
    python temporal_scheduler.py --interval custom --hours 6

    # List existing schedules
    python temporal_scheduler.py --list

    # Delete schedule
    python temporal_scheduler.py --delete SCHEDULE_ID
"""
import asyncio
import argparse
import logging
import os
from datetime import timedelta
from temporalio.client import Client, Schedule, ScheduleActionStartWorkflow, ScheduleSpec, ScheduleIntervalSpec

from app.temporal_workflows.workflows import ScheduledScrapeWorkflow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def create_schedule(
    client: Client,
    schedule_id: str,
    interval: str,
    custom_hours: int = None
):
    """
    Create a scheduled workflow.

    Args:
        client: Temporal client
        schedule_id: Unique schedule ID
        interval: Interval type (daily, weekly, custom)
        custom_hours: Hours for custom interval
    """
    logger.info(f"Creating schedule: {schedule_id}")

    # Configure interval
    if interval == 'daily':
        schedule_spec = ScheduleSpec(
            intervals=[ScheduleIntervalSpec(every=timedelta(days=1))]
        )
        description = "Daily size chart scraping at midnight"
    elif interval == 'weekly':
        schedule_spec = ScheduleSpec(
            intervals=[ScheduleIntervalSpec(every=timedelta(weeks=1))]
        )
        description = "Weekly size chart scraping"
    elif interval == 'custom':
        if not custom_hours:
            raise ValueError("custom_hours required for custom interval")
        schedule_spec = ScheduleSpec(
            intervals=[ScheduleIntervalSpec(every=timedelta(hours=custom_hours))]
        )
        description = f"Size chart scraping every {custom_hours} hours"
    else:
        raise ValueError(f"Invalid interval: {interval}")

    # Create schedule
    await client.create_schedule(
        schedule_id,
        Schedule(
            action=ScheduleActionStartWorkflow(
                ScheduledScrapeWorkflow.run,
                id=f"{schedule_id}-workflow",
                task_queue="size-chart-scraper"
            ),
            spec=schedule_spec
        )
    )

    logger.info(f"✅ Schedule created: {schedule_id}")
    logger.info(f"   Description: {description}")


async def list_schedules(client: Client):
    """List all existing schedules."""
    logger.info("Listing all schedules:")

    # Note: This API might vary depending on Temporal version
    # You may need to use different methods to list schedules
    try:
        # This is a simplified version
        logger.info("  (Schedule listing requires Temporal Cloud or specific setup)")
        logger.info("  Check Temporal Web UI at http://localhost:8233")
    except Exception as e:
        logger.error(f"Error listing schedules: {e}")


async def delete_schedule(client: Client, schedule_id: str):
    """Delete a schedule."""
    logger.info(f"Deleting schedule: {schedule_id}")

    try:
        handle = client.get_schedule_handle(schedule_id)
        await handle.delete()
        logger.info(f"✅ Schedule deleted: {schedule_id}")
    except Exception as e:
        logger.error(f"Error deleting schedule: {e}")


async def main():
    """Main scheduler function."""
    parser = argparse.ArgumentParser(description="Temporal scheduler for size chart scraping")

    parser.add_argument('--interval', choices=['daily', 'weekly', 'custom'],
                        help='Schedule interval')
    parser.add_argument('--hours', type=int,
                        help='Hours for custom interval')
    parser.add_argument('--list', action='store_true',
                        help='List all schedules')
    parser.add_argument('--delete', type=str,
                        help='Delete schedule by ID')
    parser.add_argument('--schedule-id', type=str,
                        default='size-chart-scraper-schedule',
                        help='Schedule ID (default: size-chart-scraper-schedule)')

    args = parser.parse_args()

    # Get Temporal server address
    temporal_host = os.getenv('TEMPORAL_HOST', 'localhost:7233')

    logger.info(f"Connecting to Temporal server at {temporal_host}")

    # Connect to Temporal
    client = await Client.connect(temporal_host)

    # Execute command
    if args.list:
        await list_schedules(client)
    elif args.delete:
        await delete_schedule(client, args.delete)
    elif args.interval:
        await create_schedule(
            client,
            args.schedule_id,
            args.interval,
            args.hours
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    asyncio.run(main())
