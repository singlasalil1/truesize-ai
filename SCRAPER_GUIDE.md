# Size Chart Scraper & Temporal Automation Guide

Complete guide to the automated size chart scraping system with Temporal workflows.

---

## 🎯 Overview

The scraping system automatically fetches and updates size charts from brand websites using:

- **Web Scrapers**: Extract size data from brand websites
- **Temporal Workflows**: Orchestrate and schedule scraping jobs
- **CLI Tools**: Manual scraping and testing
- **Automated Scheduling**: Periodic updates (daily/weekly)

---

## 📁 Project Structure

```
app/
├── scrapers/
│   ├── base_scraper.py          # Base scraper class
│   ├── hm_scraper.py             # H&M scraper
│   ├── uniqlo_scraper.py         # Uniqlo scraper
│   └── generic_scraper.py        # Generic scraper for any brand
├── temporal_workflows/
│   ├── workflows.py              # Temporal workflow definitions
│   └── activities.py             # Temporal activities
├── scraper_service.py            # Scraper service layer
└── size_chart_repository.py     # Database access layer

Scripts:
├── scraper_cli.py                # CLI for manual scraping
├── temporal_worker.py            # Temporal worker process
└── temporal_scheduler.py         # Schedule management
```

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Manual Scraping (No Temporal Required)

```bash
# Scrape a single brand
python scraper_cli.py scrape --brand "H&M"

# Scrape all brands
python scraper_cli.py scrape-all

# Test scraper without saving to DB
python scraper_cli.py scrape --brand "H&M" --no-save

# Show database stats
python scraper_cli.py stats
```

### 3. Set Up Temporal (For Automation)

**Step 1: Install Temporal**

```bash
# macOS
brew install temporal

# Or download from https://temporal.io
```

**Step 2: Start Temporal Server**

```bash
temporal server start-dev
```

This starts:
- Temporal server on `localhost:7233`
- Web UI on `http://localhost:8233`

**Step 3: Start Worker**

```bash
python temporal_worker.py
```

**Step 4: Create Schedule**

```bash
# Daily scraping at midnight
python temporal_scheduler.py --interval daily

# Weekly scraping
python temporal_scheduler.py --interval weekly

# Every 6 hours
python temporal_scheduler.py --interval custom --hours 6
```

---

## 📖 Detailed Usage

### CLI Commands

#### Scrape Single Brand

```bash
python scraper_cli.py scrape --brand "H&M"
```

**Output:**
```
✅ Success!
   Brand: H&M
   Entries scraped: 6
   Entries saved: 6
```

#### Scrape All Brands

```bash
python scraper_cli.py scrape-all
```

**Output:**
```
📊 Results Summary:
   Total brands: 2
   Successful: 2
   Failed: 0
   Total entries saved: 12
```

#### Scrape Custom URL

For brands without dedicated scrapers:

```bash
python scraper_cli.py custom \
  --brand "Nike" \
  --url "https://www.nike.com/size-fit/mens-tops" \
  --category "tops" \
  --gender "male" \
  --region "US"
```

#### Trigger Temporal Workflow

```bash
# Scrape single brand via Temporal
python scraper_cli.py workflow --brand "H&M"

# Scrape all brands via Temporal
python scraper_cli.py workflow
```

---

## 🔄 Temporal Workflows

### Available Workflows

1. **ScrapeBrandWorkflow**: Scrape single brand
2. **ScrapeAllBrandsWorkflow**: Scrape all brands in parallel
3. **ScheduledScrapeWorkflow**: Periodic scraping with change detection
4. **ScrapeCustomUrlWorkflow**: Scrape custom URL

### Workflow Features

- **Automatic retries**: 3 attempts with exponential backoff
- **Timeout handling**: 10 minutes per scraper
- **Notifications**: Success/failure alerts (placeholder for email/Slack)
- **Change detection**: Tracks and reports size chart updates

### Monitor Workflows

Visit Temporal Web UI:
```
http://localhost:8233
```

Features:
- View running/completed workflows
- See workflow history and logs
- Retry failed workflows
- Cancel running workflows

---

## 📅 Scheduling

### Create Scheduled Workflows

```bash
# Daily at midnight
python temporal_scheduler.py --interval daily --schedule-id daily-scraper

# Weekly on Sundays
python temporal_scheduler.py --interval weekly --schedule-id weekly-scraper

# Every 6 hours
python temporal_scheduler.py --interval custom --hours 6 --schedule-id hourly-scraper
```

### Manage Schedules

```bash
# List schedules
python temporal_scheduler.py --list

# Delete schedule
python temporal_scheduler.py --delete daily-scraper
```

---

## 🔧 Adding New Brand Scrapers

### Option 1: Create Dedicated Scraper

Create `app/scrapers/brand_scraper.py`:

```python
from app.scrapers.base_scraper import BaseScraper
from bs4 import BeautifulSoup
from typing import List, Dict

class BrandScraper(BaseScraper):
    def __init__(self):
        super().__init__("BrandName")

    def get_size_chart_urls(self) -> List[Dict[str, str]]:
        return [{
            'url': 'https://brand.com/size-guide',
            'category': 'tops',
            'gender': 'male',
            'region': 'US'
        }]

    def parse_size_chart(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        charts = []

        # Find size chart table
        table = soup.find('table', class_='size-chart')

        # Parse table rows
        for row in table.find_all('tr')[1:]:
            cells = row.find_all('td')

            charts.append({
                'brand': self.brand_name,
                'category': metadata['category'],
                'size': self.normalize_size(cells[0].text),
                'chest_cm': self.clean_measurement(cells[1].text),
                'waist_cm': self.clean_measurement(cells[2].text),
                'gender': metadata['gender'],
                'region': metadata['region']
            })

        return charts
```

### Option 2: Use Generic Scraper

```bash
python scraper_cli.py custom \
  --brand "BrandName" \
  --url "https://brand.com/size-guide" \
  --category "tops"
```

The generic scraper uses heuristics to extract size charts from most websites.

---

## 🛡️ Error Handling & Reliability

### Scraper Features

- **Rate limiting**: 2-second delay between requests
- **Retry logic**: 3 attempts with exponential backoff (via Temporal)
- **Timeout handling**: 10-minute timeout per scraper
- **User-agent rotation**: Realistic browser headers
- **Graceful degradation**: Continues even if some brands fail

### Temporal Reliability

- **Durable execution**: Workflows survive process restarts
- **Automatic retries**: Failed activities retry automatically
- **Visibility**: Full audit trail in Web UI
- **Alerting**: Notifications on failures (customizable)

---

## 📊 Monitoring & Observability

### Database Stats

```bash
python scraper_cli.py stats
```

**Output:**
```
📊 Size Chart Database Stats:
   Total brands: 5
   Total entries: 29

   By brand:
   - H&M: 6 entries
   - Zara: 6 entries
   - Uniqlo: 6 entries
   - Gap: 6 entries
   - Myntra: 5 entries
```

### Temporal Web UI

Navigate to `http://localhost:8233`:

- **Workflows**: See all workflow executions
- **Schedules**: View and manage schedules
- **Task Queues**: Monitor task queue backlogs
- **Namespaces**: Isolate different environments

### Logs

Scrapers log to stdout:

```
INFO: Fetching: https://www2.hm.com/en_us/...
INFO: Extracted 6 sizes from https://www2.hm.com/...
INFO: Scraping complete. Total entries: 6
INFO: Updating database for H&M
INFO: Saved 6 entries to database
```

---

## ⚙️ Configuration

### Environment Variables

```bash
# Temporal server address (default: localhost:7233)
export TEMPORAL_HOST=localhost:7233

# Temporal task queue (default: size-chart-scraper)
export TEMPORAL_TASK_QUEUE=size-chart-scraper

# Database URL (default: sqlite:///./truesize.db)
export DATABASE_URL=sqlite:///./truesize.db

# For PostgreSQL:
export DATABASE_URL=postgresql://user:password@localhost/truesize
```

### Scraper Configuration

Edit scrapers in `app/scrapers/`:

- `base_scraper.py`: Change rate limiting, timeouts, headers
- Brand-specific scrapers: Update URLs, parsing logic

---

## 🧪 Testing

### Test Scraper Without Saving

```bash
python scraper_cli.py scrape --brand "H&M" --no-save
```

### Test Workflow Locally

```bash
# Start Temporal server
temporal server start-dev

# In another terminal, start worker
python temporal_worker.py

# In another terminal, trigger workflow
python scraper_cli.py workflow --brand "H&M"
```

---

## 🚨 Troubleshooting

### Issue: "Connection refused" when running workflows

**Solution:**
1. Ensure Temporal server is running: `temporal server start-dev`
2. Ensure worker is running: `python temporal_worker.py`
3. Check Temporal is on `localhost:7233`

### Issue: Scraper returns 0 entries

**Causes:**
1. Website structure changed (HTML parsing failed)
2. Website blocking requests (rate limit/bot detection)
3. Incorrect URL

**Solutions:**
1. Test manually: `python scraper_cli.py scrape --brand "H&M" --no-save`
2. Check logs for errors
3. Update scraper parsing logic
4. Try generic scraper: `python scraper_cli.py custom --brand "..." --url "..."`

### Issue: Worker not picking up tasks

**Solution:**
1. Check task queue name matches: `size-chart-scraper`
2. Restart worker: `python temporal_worker.py`
3. Check Temporal Web UI for worker status

---

## 📝 Legal & Ethical Considerations

### Web Scraping Best Practices

1. **Respect robots.txt**: Check brand's robots.txt before scraping
2. **Rate limiting**: Don't overwhelm servers (2-second delay implemented)
3. **Terms of Service**: Review each brand's ToS
4. **Caching**: Store data to minimize requests
5. **Attribution**: Credit brands for their data

### Alternative Approaches

Instead of scraping, consider:
1. **Official APIs**: Some brands provide size chart APIs
2. **Partnerships**: Contact brands for data access
3. **Manual entry**: Maintain curated size charts
4. **User-contributed**: Crowdsource size data

---

## 🔮 Future Enhancements

### Planned Features

- [ ] Proxy rotation for large-scale scraping
- [ ] Selenium/Playwright for JavaScript-heavy sites
- [ ] OCR for size chart images
- [ ] Machine learning for parsing detection
- [ ] Slack/email notifications
- [ ] Prometheus metrics
- [ ] Multi-region scraping
- [ ] Version control for size chart changes

### Integration Ideas

- **Kafka**: Stream size chart updates to analytics pipeline
- **S3**: Store historical size chart snapshots
- **Datadog**: Monitoring and alerting
- **Airflow**: Alternative to Temporal for scheduling

---

## 🆘 Support

### Documentation

- **Temporal Docs**: https://docs.temporal.io
- **BeautifulSoup Docs**: https://www.crummy.com/software/BeautifulSoup/bs4/doc/
- **SQLAlchemy Docs**: https://docs.sqlalchemy.org/

### Common Commands Cheatsheet

```bash
# Manual scraping
python scraper_cli.py scrape --brand "H&M"
python scraper_cli.py scrape-all
python scraper_cli.py stats

# Temporal
temporal server start-dev          # Start Temporal
python temporal_worker.py          # Start worker
python scraper_cli.py workflow     # Trigger workflow

# Scheduling
python temporal_scheduler.py --interval daily
python temporal_scheduler.py --list
```

---

**Built with care for accurate size recommendations! 👔**
