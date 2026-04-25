# Scraping Automation Guide

## 🎯 Current State

✅ **Automation Infrastructure Built** - You have a complete Temporal-based automation system
❌ **Not Running Yet** - Needs to be activated

---

## 🏗️ What's Already Built

### 1. **Temporal Workflows** ✅
Located in: `app/temporal_workflows/workflows.py`

Available workflows:
- `ScrapeBrandWorkflow` - Scrape a single brand
- `ScrapeAllBrandsWorkflow` - Scrape all brands in parallel
- `ScheduledScrapeWorkflow` - Run scheduled scraping
- `ScrapeCustomUrlWorkflow` - Scrape specific URLs

### 2. **Temporal Worker** ✅
File: `temporal_worker.py`

The worker:
- Connects to Temporal server
- Polls for tasks
- Executes scraping workflows
- Runs in background

### 3. **Scheduler** ✅
File: `temporal_scheduler.py`

Can schedule scraping:
- Daily (every 24 hours)
- Weekly (every 7 days)
- Custom (every N hours)

---

## 🚀 Quick Setup (3 Options)

### **Option 1: Simple Cron Job** (Easiest)

No Temporal needed - just use system cron:

```bash
# Edit crontab
crontab -e

# Add this line to scrape daily at 2 AM
0 2 * * * cd /Users/salilsingla/Desktop/personal/truesize-ai && /usr/bin/python3 run_myntra_auto_discovery.py >> /tmp/scraper.log 2>&1

# Or scrape every 6 hours
0 */6 * * * cd /Users/salilsingla/Desktop/personal/truesize-ai && /usr/bin/python3 run_myntra_auto_discovery.py >> /tmp/scraper.log 2>&1
```

**Pros:**
- ✅ No setup needed
- ✅ Works on any Mac/Linux
- ✅ Simple and reliable

**Cons:**
- ❌ No real-time monitoring
- ❌ No retry logic
- ❌ No distributed execution

---

### **Option 2: Temporal (Full Featured)**

Professional workflow orchestration:

#### Step 1: Install Temporal
```bash
# Option A: Using Homebrew (Mac)
brew install temporal

# Option B: Using Docker
docker run -d -p 7233:7233 -p 8233:8233 temporalio/auto-setup:latest
```

#### Step 2: Start Temporal Server
```bash
# If using Homebrew
temporal server start-dev

# If using Docker, it's already running
```

#### Step 3: Start the Worker
```bash
# In terminal 1
cd /Users/salilsingla/Desktop/personal/truesize-ai
python3 temporal_worker.py
```

#### Step 4: Set Up Schedule
```bash
# In terminal 2
# Daily scraping
python3 temporal_scheduler.py --interval daily

# Or weekly
python3 temporal_scheduler.py --interval weekly

# Or custom (every 6 hours)
python3 temporal_scheduler.py --interval custom --hours 6
```

#### Step 5: Monitor
```bash
# Open Temporal Web UI
open http://localhost:8233
```

**Pros:**
- ✅ Built-in retry logic
- ✅ Real-time monitoring UI
- ✅ Distributed execution
- ✅ Workflow history
- ✅ Error handling

**Cons:**
- ❌ Requires Temporal server
- ❌ More complex setup

---

### **Option 3: systemd Service** (Linux Auto-Start)

Run scraper as a system service:

#### Create service file:
```bash
sudo nano /etc/systemd/system/myntra-scraper.service
```

```ini
[Unit]
Description=Myntra Size Chart Scraper
After=network.target

[Service]
Type=simple
User=salilsingla
WorkingDirectory=/Users/salilsingla/Desktop/personal/truesize-ai
ExecStart=/usr/bin/python3 run_myntra_auto_discovery.py
Restart=on-failure
RestartSec=3600

[Install]
WantedBy=multi-user.target
```

#### Enable and start:
```bash
sudo systemctl enable myntra-scraper
sudo systemctl start myntra-scraper
sudo systemctl status myntra-scraper
```

---

## 📊 Comparison Table

| Feature | Cron Job | Temporal | systemd |
|---------|----------|----------|---------|
| **Setup Difficulty** | Easy | Medium | Medium |
| **Scheduling** | ✅ Yes | ✅ Yes | ⚠️ Timer needed |
| **Retry Logic** | ❌ No | ✅ Yes | ⚠️ Basic |
| **Monitoring UI** | ❌ No | ✅ Yes | ❌ No |
| **Error Handling** | ❌ Manual | ✅ Automatic | ⚠️ Basic |
| **Distributed** | ❌ No | ✅ Yes | ❌ No |
| **Auto-restart** | ❌ No | ✅ Yes | ✅ Yes |
| **Best For** | Simple schedule | Production | Background service |

---

## 🎯 Recommended Setup (Step-by-Step)

### For Development/Testing: **Use Cron**

```bash
# 1. Make script executable
chmod +x run_myntra_auto_discovery.py

# 2. Test it manually first
python3 run_myntra_auto_discovery.py

# 3. Add to cron (scrape every 6 hours)
crontab -e

# Add this line:
0 */6 * * * cd /Users/salilsingla/Desktop/personal/truesize-ai && /usr/bin/python3 run_myntra_auto_discovery.py >> /tmp/myntra_scraper.log 2>&1

# 4. Verify cron is set
crontab -l
```

**Done!** Scraper will run every 6 hours automatically.

---

### For Production: **Use Temporal**

```bash
# 1. Install Temporal
brew install temporal

# 2. Start Temporal server
temporal server start-dev

# 3. Start worker (keep running)
python3 temporal_worker.py

# 4. Create schedule
python3 temporal_scheduler.py --interval daily

# 5. Monitor
open http://localhost:8233
```

---

## 🛠️ Additional Automation Features

### 1. **Slack/Email Notifications**

Edit `app/temporal_workflows/activities.py` to add notifications:

```python
async def send_notification_activity(message: str, level: str = "info"):
    """Send notification when scraping completes."""

    # Option 1: Slack
    import requests
    webhook_url = "YOUR_SLACK_WEBHOOK_URL"
    requests.post(webhook_url, json={"text": message})

    # Option 2: Email
    import smtplib
    from email.message import EmailMessage

    msg = EmailMessage()
    msg.set_content(message)
    msg['Subject'] = f'Scraper {level.upper()}'
    msg['From'] = 'scraper@yourcompany.com'
    msg['To'] = 'you@yourcompany.com'

    with smtplib.SMTP('smtp.gmail.com', 587) as server:
        server.starttls()
        server.login('your_email', 'your_password')
        server.send_message(msg)
```

### 2. **Webhook Triggers**

Trigger scraping via API:

```python
# Add to app/main.py
@app.post("/api/v1/trigger-scrape")
async def trigger_scrape(brand: str = None):
    """Trigger scraping manually."""
    from temporalio.client import Client

    client = await Client.connect('localhost:7233')

    if brand:
        # Scrape specific brand
        result = await client.execute_workflow(
            ScrapeBrandWorkflow.run,
            brand,
            id=f"scrape-{brand}-manual",
            task_queue="size-chart-scraper"
        )
    else:
        # Scrape all brands
        result = await client.execute_workflow(
            ScrapeAllBrandsWorkflow.run,
            True,
            id=f"scrape-all-manual",
            task_queue="size-chart-scraper"
        )

    return {"status": "triggered", "result": result}
```

Then trigger via:
```bash
curl -X POST http://localhost:8000/api/v1/trigger-scrape?brand=Nike
```

### 3. **Smart Scheduling (Only Scrape When Needed)**

Create a workflow that checks if scraping is needed:

```python
@workflow.defn
class SmartScrapeWorkflow:
    """Only scrape if data is stale (> 7 days old)."""

    @workflow.run
    async def run(self) -> Dict:
        # Check last scrape time
        stats = await workflow.execute_activity(
            get_scraping_stats_activity,
            start_to_close_timeout=timedelta(seconds=30)
        )

        last_updated = stats.get('last_updated')
        if is_stale(last_updated, days=7):
            # Data is old, scrape
            return await workflow.execute_activity(
                scrape_all_brands_activity,
                start_to_close_timeout=timedelta(hours=2)
            )
        else:
            # Data is fresh, skip
            return {"status": "skipped", "reason": "data is fresh"}
```

---

## 📝 Simple Automation Script (No Dependencies)

If you don't want Temporal or cron, create a simple loop:

```python
# auto_scraper.py
import time
import schedule
from run_myntra_auto_discovery import run_auto_discovery

def job():
    print("Starting scheduled scrape...")
    run_auto_discovery(max_brands=5, products_per_brand=2, save_to_db=True)
    print("Scrape complete!")

# Schedule every 6 hours
schedule.every(6).hours.do(job)

# Or daily at 2 AM
schedule.every().day.at("02:00").do(job)

print("Scheduler started. Press Ctrl+C to stop.")
while True:
    schedule.run_pending()
    time.sleep(60)  # Check every minute
```

Run it:
```bash
pip3 install schedule
python3 auto_scraper.py
```

---

## 🎯 Summary

### What You Have:
- ✅ Scraper with automatic link discovery
- ✅ Temporal workflows (ready to use)
- ✅ Temporal worker (ready to run)
- ✅ Scheduler (ready to configure)

### What You Need to Do:
**Pick ONE option:**

1. **Cron** (Easiest) - Add 1 line to crontab
2. **Temporal** (Best) - Install + run 2 commands
3. **Simple Loop** (No dependencies) - Run `auto_scraper.py`

### My Recommendation:
```bash
# For now (quick testing):
crontab -e
# Add: 0 */6 * * * cd /path/to/project && python3 run_myntra_auto_discovery.py

# Later (production):
# Set up Temporal for better monitoring and error handling
```

---

## 🚀 Quick Start Commands

### Option 1: Cron (1 minute setup)
```bash
crontab -e
# Add this line:
0 2 * * * cd /Users/salilsingla/Desktop/personal/truesize-ai && /usr/bin/python3 run_myntra_auto_discovery.py
```

### Option 2: Temporal (5 minute setup)
```bash
# Terminal 1: Start Temporal
brew install temporal
temporal server start-dev

# Terminal 2: Start Worker
python3 temporal_worker.py

# Terminal 3: Create Schedule
python3 temporal_scheduler.py --interval daily

# Monitor: http://localhost:8233
```

### Option 3: Simple Loop (2 minute setup)
```bash
pip3 install schedule
python3 -c "
import schedule
import time
from run_myntra_auto_discovery import run_auto_discovery

schedule.every(6).hours.do(lambda: run_auto_discovery(5, 2, True))
while True:
    schedule.run_pending()
    time.sleep(60)
"
```

**Pick one and you're automated! 🎉**
