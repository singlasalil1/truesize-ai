"""
Temporal workflows for size chart scraping.

Workflows orchestrate activities and define the business logic
for size chart updates.
"""
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy
from typing import List, Dict
import asyncio

# Import activity stubs
with workflow.unsafe.imports_passed_through():
    from app.temporal_workflows.activities import (
        scrape_brand_activity,
        scrape_all_brands_activity,
        scrape_custom_url_activity,
        scrape_myntra_direct_activity,
        scrape_myntra_auto_discovery_activity,
        init_myntra_browser_activity,
        discover_myntra_brands_activity,
        scrape_myntra_brand_activity,
        close_myntra_browser_activity,
        get_scraping_stats_activity,
        send_notification_activity
    )


@workflow.defn
class ScrapeBrandWorkflow:
    """
    Workflow to scrape size charts for a single brand.

    This workflow:
    1. Scrapes the brand's size chart
    2. Sends notification on completion
    """

    @workflow.run
    async def run(self, brand_name: str) -> Dict:
        """
        Run the scrape brand workflow.

        Args:
            brand_name: Name of brand to scrape

        Returns:
            Scraping result dict
        """
        workflow.logger.info(f"Starting ScrapeBrandWorkflow for {brand_name}")

        # Configure retry policy
        retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=10),
            maximum_interval=timedelta(minutes=5),
            maximum_attempts=3,
            backoff_coefficient=2.0
        )

        # Execute scraping activity
        result = await workflow.execute_activity(
            scrape_brand_activity,
            brand_name,
            start_to_close_timeout=timedelta(minutes=10),
            retry_policy=retry_policy
        )

        # Send notification
        if result.get('success'):
            message = (
                f"✅ Successfully scraped {brand_name}: "
                f"{result.get('entries_saved', 0)} entries saved"
            )
            level = "info"
        else:
            message = (
                f"❌ Failed to scrape {brand_name}: "
                f"{result.get('error', 'Unknown error')}"
            )
            level = "error"

        await workflow.execute_activity(
            send_notification_activity,
            args=[message, level],
            start_to_close_timeout=timedelta(seconds=30)
        )

        return result


@workflow.defn
class ScrapeAllBrandsWorkflow:
    """
    Workflow to scrape size charts for all brands.

    This workflow:
    1. Scrapes all available brands in parallel
    2. Generates summary report
    3. Sends notification with results
    """

    @workflow.run
    async def run(self, parallel: bool = True) -> List[Dict]:
        """
        Run the scrape all brands workflow.

        Args:
            parallel: Whether to scrape brands in parallel (default: True)

        Returns:
            List of scraping results for each brand
        """
        workflow.logger.info("Starting ScrapeAllBrandsWorkflow")

        retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=10),
            maximum_interval=timedelta(minutes=5),
            maximum_attempts=3,
            backoff_coefficient=2.0
        )

        if parallel:
            # Option 1: Scrape all brands in parallel (faster but more resource intensive)
            # Get list of brands first
            stats = await workflow.execute_activity(
                get_scraping_stats_activity,
                start_to_close_timeout=timedelta(seconds=30)
            )

            # For now, just use the single activity that scrapes all
            results = await workflow.execute_activity(
                scrape_all_brands_activity,
                start_to_close_timeout=timedelta(minutes=30),
                retry_policy=retry_policy
            )
        else:
            # Option 2: Use the single activity
            results = await workflow.execute_activity(
                scrape_all_brands_activity,
                start_to_close_timeout=timedelta(minutes=30),
                retry_policy=retry_policy
            )

        # Generate summary
        total_brands = len(results)
        successful = sum(1 for r in results if r.get('success', False))
        total_entries = sum(r.get('entries_saved', 0) for r in results)

        summary = (
            f"📊 Size Chart Scraping Complete\n"
            f"   Brands: {successful}/{total_brands} successful\n"
            f"   Entries: {total_entries} total saved\n"
        )

        # Add failed brands if any
        failed = [r for r in results if not r.get('success', False)]
        if failed:
            summary += f"\n❌ Failed brands:\n"
            for r in failed:
                summary += f"   - {r.get('brand')}: {r.get('error', 'Unknown')}\n"

        # Send notification
        level = "info" if successful == total_brands else "warning"
        await workflow.execute_activity(
            send_notification_activity,
            args=[summary, level],
            start_to_close_timeout=timedelta(seconds=30)
        )

        workflow.logger.info(summary)

        return results


@workflow.defn
class ScheduledScrapeWorkflow:
    """
    Scheduled workflow to periodically scrape all brands.

    This workflow runs on a schedule (e.g., daily, weekly) and:
    1. Scrapes all brands
    2. Compares with previous data
    3. Sends notifications about changes
    """

    @workflow.run
    async def run(self) -> Dict:
        """
        Run the scheduled scrape workflow.

        Returns:
            Dict with workflow results
        """
        workflow.logger.info("Starting ScheduledScrapeWorkflow")

        # Get current stats (before scraping)
        stats_before = await workflow.execute_activity(
            get_scraping_stats_activity,
            start_to_close_timeout=timedelta(seconds=30)
        )

        # Scrape all brands
        results = await workflow.execute_activity(
            scrape_all_brands_activity,
            start_to_close_timeout=timedelta(minutes=30),
            retry_policy=RetryPolicy(
                initial_interval=timedelta(seconds=10),
                maximum_interval=timedelta(minutes=5),
                maximum_attempts=3
            )
        )

        # Get stats after scraping
        stats_after = await workflow.execute_activity(
            get_scraping_stats_activity,
            start_to_close_timeout=timedelta(seconds=30)
        )

        # Calculate changes
        entries_before = stats_before.get('total_entries', 0)
        entries_after = stats_after.get('total_entries', 0)
        change = entries_after - entries_before

        # Generate report
        report = (
            f"🔄 Scheduled Size Chart Update\n"
            f"   Total entries: {entries_after} ({change:+d})\n"
            f"   Brands updated: {len(results)}\n"
        )

        successful = sum(1 for r in results if r.get('success', False))
        if successful < len(results):
            report += f"   ⚠️  {len(results) - successful} brands failed\n"

        # Send notification
        await workflow.execute_activity(
            send_notification_activity,
            args=[report, "info"],
            start_to_close_timeout=timedelta(seconds=30)
        )

        return {
            'success': True,
            'results': results,
            'stats_before': stats_before,
            'stats_after': stats_after,
            'entries_change': change
        }


@workflow.defn
class ScrapeCustomUrlWorkflow:
    """
    Workflow to scrape a custom URL.

    Useful for adding new brands or testing scrapers.
    """

    @workflow.run
    async def run(
        self,
        brand_name: str,
        url: str,
        category: str = 'tops',
        gender: str = 'unisex',
        region: str = 'US'
    ) -> Dict:
        """
        Run the custom URL scrape workflow.

        Args:
            brand_name: Brand name
            url: URL to scrape
            category: Product category
            gender: Gender
            region: Region

        Returns:
            Scraping result dict
        """
        workflow.logger.info(f"Starting ScrapeCustomUrlWorkflow for {brand_name}")

        result = await workflow.execute_activity(
            scrape_custom_url_activity,
            args=[brand_name, url, category, gender, region],
            start_to_close_timeout=timedelta(minutes=10),
            retry_policy=RetryPolicy(
                initial_interval=timedelta(seconds=10),
                maximum_attempts=3
            )
        )

        # Send notification
        if result.get('success'):
            message = (
                f"✅ Custom scrape successful for {brand_name}\n"
                f"   URL: {url}\n"
                f"   Entries: {result.get('entries_saved', 0)}"
            )
            level = "info"
        else:
            message = (
                f"❌ Custom scrape failed for {brand_name}\n"
                f"   URL: {url}\n"
                f"   Error: {result.get('error', 'Unknown')}"
            )
            level = "error"

        await workflow.execute_activity(
            send_notification_activity,
            args=[message, level],
            start_to_close_timeout=timedelta(seconds=30)
        )

        return result

@workflow.defn
class ScrapeMyntraAutoDiscoveryWorkflow:
    """
    Workflow to scrape Myntra using automatic brand discovery with granular activities.

    This workflow:
    1. Initializes browser
    2. Discovers brands from Myntra category pages
    3. For each brand:
       - Scrapes products directly (handles new windows)
       - Extracts size charts with product name and URL
       - Saves to database immediately
    4. Closes browser
    5. Sends notification on completion
    
    Uses granular activities for better observability, error handling, and retry control.
    """

    @workflow.run
    async def run(self, max_brands: int = 5, products_per_brand: int = 2) -> Dict:
        """
        Run the Myntra auto-discovery workflow with granular activities.

        Args:
            max_brands: Maximum number of brands to discover (default: 5)
            products_per_brand: Products to scrape per brand (default: 2)

        Returns:
            Scraping result dict
        """
        workflow.logger.info(
            f"Starting ScrapeMyntraAutoDiscoveryWorkflow with granular activities "
            f"(max_brands={max_brands}, products_per_brand={products_per_brand})"
        )

        all_brands = []
        total_entries = 0
        failed_brands = []

        # Configure retry policies
        browser_retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=5),
            maximum_interval=timedelta(minutes=2),
            maximum_attempts=3,
            backoff_coefficient=2.0
        )
        
        discovery_retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=10),
            maximum_interval=timedelta(minutes=3),
            maximum_attempts=2,
            backoff_coefficient=2.0
        )
        
        scrape_retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=10),
            maximum_interval=timedelta(minutes=5),
            maximum_attempts=2,
            backoff_coefficient=2.0
        )

        try:
            # Step 1: Initialize browser
            workflow.logger.info("Step 1: Initializing browser...")
            init_result = await workflow.execute_activity(
                init_myntra_browser_activity,
                start_to_close_timeout=timedelta(minutes=2),
                retry_policy=browser_retry_policy
            )
            
            if not init_result.get('success'):
                raise Exception(f"Failed to initialize browser: {init_result.get('error')}")
            
            workflow.logger.info("✅ Browser initialized")

            # Step 2: Discover brands from categories
            workflow.logger.info("Step 2: Discovering brands...")
            
            categories = [
                ("men-tshirts", "tops", "male"),
                ("women-tops", "tops", "female")
            ]
            
            for category_slug, category_type, gender in categories:
                workflow.logger.info(f"Discovering brands from {category_slug}...")
                
                discovery_result = await workflow.execute_activity(
                    discover_myntra_brands_activity,
                    args=[category_slug, max_brands],
                    start_to_close_timeout=timedelta(minutes=5),
                    retry_policy=discovery_retry_policy
                )
                
                if discovery_result.get('success'):
                    brands = discovery_result.get('brands', [])
                    workflow.logger.info(f"Discovered {len(brands)} brands from {category_slug}")
                    
                    # Step 3: Scrape each brand
                    for brand in brands:
                        if brand in all_brands:
                            workflow.logger.info(f"Brand {brand} already scraped, skipping")
                            continue
                        
                        workflow.logger.info(f"Step 3: Scraping brand {brand} from {category_slug}...")
                        
                        scrape_result = await workflow.execute_activity(
                            scrape_myntra_brand_activity,
                            args=[brand, category_slug, products_per_brand],
                            start_to_close_timeout=timedelta(minutes=10),
                            retry_policy=scrape_retry_policy
                        )
                        
                        if scrape_result.get('success'):
                            entries_saved = scrape_result.get('entries_saved', 0)
                            total_entries += entries_saved
                            all_brands.append(brand)
                            workflow.logger.info(
                                f"✅ Scraped {brand}: {entries_saved} entries saved"
                            )
                        else:
                            failed_brands.append({
                                'brand': brand,
                                'error': scrape_result.get('error', 'Unknown error')
                            })
                            workflow.logger.warning(
                                f"⚠️  Failed to scrape {brand}: {scrape_result.get('error')}"
                            )
                        
                        # Check if we've reached max brands
                        if len(all_brands) >= max_brands:
                            workflow.logger.info(f"Reached max brands limit ({max_brands})")
                            break
                    
                    # Check if we've reached max brands
                    if len(all_brands) >= max_brands:
                        break
                else:
                    workflow.logger.warning(
                        f"Failed to discover brands from {category_slug}: "
                        f"{discovery_result.get('error')}"
                    )

        finally:
            # Step 4: Always close browser
            workflow.logger.info("Step 4: Closing browser...")
            try:
                close_result = await workflow.execute_activity(
                    close_myntra_browser_activity,
                    start_to_close_timeout=timedelta(minutes=1),
                    retry_policy=browser_retry_policy
                )
                
                if close_result.get('success'):
                    workflow.logger.info("✅ Browser closed")
                else:
                    workflow.logger.warning(f"Failed to close browser: {close_result.get('error')}")
            except Exception as e:
                workflow.logger.warning(f"Error closing browser: {e}")

        # Step 5: Send notification
        success = len(all_brands) > 0
        
        if success:
            message = (
                f"✅ Myntra Auto-Discovery Complete\n"
                f"   Brands scraped: {', '.join(all_brands)}\n"
                f"   Total entries saved: {total_entries}\n"
                f"   Products per brand: {products_per_brand}"
            )
            
            if failed_brands:
                message += f"\n\n⚠️  Failed brands ({len(failed_brands)}):\n"
                for fb in failed_brands:
                    message += f"   - {fb['brand']}: {fb['error']}\n"
            
            level = "info"
        else:
            message = (
                f"❌ Myntra Auto-Discovery Failed\n"
                f"   No brands successfully scraped\n"
                f"   Max brands attempted: {max_brands}"
            )
            
            if failed_brands:
                message += f"\n\nFailed brands:\n"
                for fb in failed_brands:
                    message += f"   - {fb['brand']}: {fb['error']}\n"
            
            level = "error"

        await workflow.execute_activity(
            send_notification_activity,
            args=[message, level],
            start_to_close_timeout=timedelta(seconds=30)
        )

        workflow.logger.info(message)

        return {
            'success': success,
            'entries_scraped': total_entries,
            'entries_saved': total_entries,
            'brands': all_brands,
            'failed_brands': failed_brands,
            'max_brands': max_brands,
            'products_per_brand': products_per_brand
        }
