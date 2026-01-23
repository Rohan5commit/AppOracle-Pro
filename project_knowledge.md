# AppOracle Pro - Project Knowledge Base

## Data Sources

### Apple RSS Feed
- **URL**: https://rss.apple.com/feeds/apps/
- **Frequency**: Daily updates
- **Content**: App Store rankings, featured apps, categories, descriptions
- **Format**: RSS 2.0
- **Fields Extracted**:
  - App name
  - Category
  - Description
  - Release date
  - Update date
  - Rankings by region

### Google Challenges
- **URL**: https://www.google.com/feeds/apps/
- **Frequency**: As updates available
- **Content**: Development challenges, codelabs, announcements
- **Format**: RSS 2.0
- **Fields Extracted**:
  - Challenge title
  - Description
  - Difficulty level
  - Associated technologies
  - Publication date

## Database Schema Overview

### Core Tables

#### `daily_metrics`
Tracks daily aggregated metrics from all sources.

```
- id (Integer, PK)
- date (Date, Unique)
- total_apps_tracked (Integer)
- new_apps_discovered (Integer)
- updated_apps (Integer)
- avg_rating (Float)
- total_downloads_estimate (Integer)
- created_at (DateTime)
- updated_at (DateTime)
```

#### `apps`
Central registry of tracked applications.

```
- id (Integer, PK)
- name (String, Unique)
- category (String)
- description (Text)
- developer (String)
- app_store_url (String, Unique)
- icon_url (String)
- rating (Float)
- review_count (Integer)
- current_rank (Integer)
- first_seen (DateTime)
- last_updated (DateTime)
```

#### `app_metrics`
Time-series metrics for individual applications.

```
- id (Integer, PK)
- app_id (Integer, FK)
- date (Date)
- rank (Integer)
- rating (Float)
- review_count (Integer)
- downloads_estimate (Integer)
- featured (Boolean)
- created_at (DateTime)
```

#### `rss_feeds`
Manages RSS feed sources.

```
- id (Integer, PK)
- name (String, Unique)
- url (String, Unique)
- feed_type (Enum: apple, google_challenges)
- last_fetched (DateTime)
- status (Enum: active, inactive, error)
- error_message (Text, nullable)
```

#### `data_snapshots`
Stores complete data snapshots for backup and historical analysis.

```
- id (Integer, PK)
- snapshot_date (Date, Unique)
- apps_count (Integer)
- data_json (JSON)
- created_at (DateTime)
```

## Relationships

- `app_metrics.app_id` → `apps.id` (Many-to-One)
- `daily_metrics` → Aggregates from `app_metrics`
- `rss_feeds` → Data source for `apps` and `app_metrics`

## Indices for Performance

- `apps.name` (for quick lookups)
- `app_metrics.date` (for time-series queries)
- `app_metrics.app_id, app_metrics.date` (composite for trend analysis)
- `daily_metrics.date` (for dashboard queries)

## Project TODOs

### Phase 1: Core Setup ✅ COMPLETE
- [x] Initialize database models (models.py:1-227)
- [x] Set up SQLAlchemy configuration
- [x] Create RSS feed parser module (data/pipeline.py)
- [x] Create data ingestion pipeline (data/pipeline.py)
- [ ] Create database migrations (alembic)

### Phase 2: Data Collection ✅ COMPLETE
- [x] Fetch Apple RSS feed data (data/pipeline.py:DataFetcher.fetch_apple_rss)
- [x] Fetch Google Challenges data (data/pipeline.py:DataFetcher.fetch_google_top)
- [x] Normalize and validate data (data/pipeline.py:DataParser)
- [x] Store in database (data/pipeline.py:DatabaseUpserter)
- [x] Implement error handling and retries

### Phase 3: API & Backend ✅ MOSTLY COMPLETE
- [x] Implement metrics calculation logic (utils.py, data/pipeline.py)
- [x] Build trend analysis functions (utils.py:MetricsCalculator)
- [x] Earnings estimation formula (utils.py:EarningsEstimator)
- [ ] Create REST API endpoints (future)
- [ ] Create export functionality (CSV, JSON, etc.)

### Phase 4: Frontend (Streamlit) ✅ IN PROGRESS
- [x] Settings/configuration page (app/app.py:show_settings)
- [x] Main dashboard page (app/app.py:show_dashboard)
- [x] Analytics page with earnings (app/app.py:show_analytics)
- [ ] Apps browser page (app/app.py:show_apps_browser)
- [ ] Trends analysis page (app/app.py:show_trends_analysis)
- [x] Manual pipeline triggers (app/app.py Settings page)

### Phase 5: Advanced Features
- [ ] Machine learning for trend prediction
- [ ] Comparative analysis tools (cross-app comparison)
- [ ] Custom alert system (ranking drops, etc.)
- [ ] Report generation (PDF, Excel export)
- [ ] Real-time notifications

### Phase 6: Deployment & Testing ✅ IN PROGRESS
- [x] Write unit tests (tests/test_models.py, tests/test_pipeline.py)
- [x] Write integration tests (tests/test_pipeline.py:TestIntegration)
- [ ] Set up CI/CD pipeline (GitHub Actions)
- [x] Docker deployment (Dockerfile)
- [ ] Kubernetes orchestration (optional)
- [ ] Performance optimization (caching, indexing)

### Phase 7: Scheduler Integration ✅ COMPLETE
- [x] APScheduler implementation (scheduler.py)
- [x] Daily pipeline scheduling (scheduler.py:DefaultJobs.DAILY_PIPELINE)
- [x] Weekly snapshot job (scheduler.py:DefaultJobs.WEEKLY_SNAPSHOT)
- [x] Feed status monitoring (scheduler.py:DefaultJobs.FEED_STATUS_CHECK)
- [x] Scheduler control in UI (app/app.py Settings)

## Data Pipeline Architecture

### Pipeline Components

#### `data/pipeline.py` (Source: data/pipeline.py)
Main data collection and processing module with four key classes:

**1. DataFetcher** - Handles RSS feed data collection
- `fetch_apple_rss()`: Fetches Apple App Store RSS feed
  - URL: `https://rss.apple.com/feeds/apps/`
  - Returns: Dictionary with entries, feed metadata, status, error info
  - Includes: Proper User-Agent headers, timeout handling, error logging
  - TOS Compliance: Respects Apple's public RSS terms and rate limits

- `fetch_google_top()`: Fetches Google Challenges/Apps RSS feed
  - URL: `https://www.google.com/feeds/apps/`
  - Returns: Dictionary with entries, feed metadata, status, error info
  - Includes: Proper User-Agent headers, timeout handling, error logging
  - TOS Compliance: Respects Google's public feed terms and rate limits

**2. DataParser** - Normalizes raw feed data
- `parse_to_df()`: Converts RSS entries to pandas DataFrame
  - Input: Feed data from DataFetcher
  - Output: DataFrame with standardized columns
  - Handles: Missing fields, date parsing, category extraction

- `normalize_app_data()`: Cleans and validates data
  - Removes duplicates by URL
  - Fills missing values with defaults
  - Validates data types

**3. DatabaseUpserter** - Persists data to database
- `upsert_db()`: Upserts apps and metrics to database
  - Creates or updates App records
  - Creates initial AppMetric records for new apps
  - Ensures RSSFeed records exist for tracking
  - Returns: Tuple of (inserted_count, updated_count, error_count)
  - Handles: IntegrityErrors, transaction management

**4. MetricsCalculator** - Aggregates daily statistics
- `calculate_daily_metrics()`: Computes DailyMetric records
  - Counts: Total apps, new apps, updated apps
  - Calculates: Average rating, estimated total downloads
  - Creates: One DailyMetric per day (deduplicated)

**5. PipelineOrchestrator** - Orchestrates complete flow
- `run_full_pipeline()`: Executes full data collection cycle
  - Fetches from Apple and Google feeds
  - Parses and normalizes data
  - Upserts to database
  - Calculates daily metrics
  - Returns: Execution results and statistics

### Scheduler Integration

#### `scheduler.py` (Source: scheduler.py)
APScheduler-based background job management:

**SchedulerManager** - Singleton scheduler instance
- `start()`: Starts the background scheduler
- `shutdown()`: Stops the scheduler
- `add_job()`: Adds jobs with triggers
- `get_jobs()`: Lists all scheduled jobs
- `is_running()`: Checks scheduler status

**Default Scheduled Jobs:**
1. **Daily Pipeline** (2 AM UTC)
   - Job ID: `daily_pipeline`
   - Trigger: Cron at 02:00 UTC
   - Function: `JobHandlers.run_daily_pipeline()`
   - Purpose: Daily data collection from all sources

2. **Weekly Snapshot** (Sunday 3 AM UTC)
   - Job ID: `weekly_snapshot`
   - Trigger: Cron every Sunday at 03:00 UTC
   - Function: `JobHandlers.create_data_snapshot()`
   - Purpose: Weekly data backup for historical analysis

3. **Feed Status Check** (Every 6 hours)
   - Job ID: `feed_status_check`
   - Trigger: IntervalTrigger(hours=6)
   - Function: `JobHandlers.check_feed_status()`
   - Purpose: Monitor RSS feed health and error status

**Usage in app.py:**
```python
# Start scheduler
from scheduler import start_scheduler
start_scheduler()

# Get scheduler status
from scheduler import get_scheduler
scheduler = get_scheduler()
if scheduler.is_running():
    print("Scheduler is running")
```

### Earnings Estimation

#### `utils.py` - Business Logic Functions

**EarningsEstimator** - App earnings and revenue calculations

Revenue Estimation Formula:
```
Estimated Downloads = Review Count / Review Rate (default 2%)
Base Revenue = Category-specific rate (see REVENUE_PER_DOWNLOAD_BY_CATEGORY)
Revenue Multipliers:
  - Rating: 0.70 to 1.30 (based on 0-5 star rating)
  - Saturation: 0.80 to 1.10 (based on market competition)
Annual Earnings = Estimated Downloads × Revenue per Download × Days Active
```

Category Revenue per Download:
- **High Value**: Finance ($2.00), Medical ($2.50), Business ($2.00)
- **Medium Value**: Productivity ($1.20), Education ($0.80), Travel ($0.75)
- **Low Value**: Social ($0.30), News ($0.20), Weather ($0.25)

Rating Multipliers:
- 5.0 stars: +30% premium (1.30x)
- 4.0 stars: +10% premium (1.10x)
- 3.5 stars: Baseline (1.00x)
- 2.0 stars: -30% discount (0.70x)

Market Saturation Multipliers:
- 1M+ reviews: -20% (0.80x) - market saturation
- 100K reviews: -10% (0.90x)
- 10K reviews: -5% (0.95x)
- <1K reviews: +10% (1.10x) - niche advantage

**Methods:**
- `estimate_annual_earnings()`: Full earnings estimate with confidence level
- `estimate_batch_earnings()`: Apply estimation to DataFrame of apps
- `estimate_downloads_from_reviews()`: Calculate downloads from review rate
- `get_rating_multiplier()`: Revenue impact of app rating
- `get_saturation_multiplier()`: Revenue impact of market competition

**MetricsCalculator** - Advanced metrics
- `calculate_growth_rate()`: Percentage change between metrics
- `calculate_trend_score()`: Uptrend/downtrend detection (-100 to +100)
- `calculate_popularity_index()`: Combines rating, reviews, rank (0-100)

**DataFormatter** - Display utilities
- `format_currency()`: Convert to $1.2M format
- `format_large_number()`: Convert to 1.2B format
- `format_percentage()`: Convert to 12.5% format

### Manual Pipeline Triggers in Streamlit

The Settings page in `app/app.py` includes:

1. **Fetch Buttons**
   - "📱 Fetch Apple Data": Single Apple RSS collection
   - "🔍 Fetch Google Data": Single Google RSS collection
   - "🚀 Run Full Pipeline": Complete data collection cycle

2. **Scheduler Controls**
   - "▶️ Start Scheduler": Enables background jobs
   - "⏹️ Stop Scheduler": Disables background jobs
   - Job status display: Shows next run times

3. **Database Management**
   - "🔄 Initialize Database": Creates all tables
   - "📊 Test Connection": Verifies database connectivity

## Key Metrics Calculated

- **App Growth Rate**: (New apps - Removed apps) / Previous total
- **Popularity Index**: Combination of rank, rating, review count (0-100)
- **Trend Score**: Rate of change in rankings and metrics (-100 to +100)
- **Category Distribution**: Percentage breakdown by category
- **Estimated Annual Revenue**: Based on reviews, rating, category, market saturation
- **Download Estimation**: Derived from review count with configurable review rate

## Data Pipeline

```
RSS Feed Source
    ↓
Feed Parser (feedparser)
    ↓
Data Normalizer
    ↓
Validation Layer
    ↓
Database Storage (SQLAlchemy)
    ↓
Metrics Calculator
    ↓
Dashboard/Export
```

## API Data Flow

```
Streamlit Frontend
    ↓
Backend API/Models
    ↓
SQLAlchemy ORM
    ↓
Database (PostgreSQL/MySQL/SQLite)
```

## Configuration

All configuration is managed through `.env` file:
- Database connections
- API keys
- RSS feed URLs
- Application settings

See `.env.example` for all available options.

## Performance Considerations

- Implement connection pooling for database
- Cache frequently accessed data in memory
- Use pagination for large datasets
- Index key columns for faster queries
- Schedule batch processes during off-peak hours

## Testing

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_pipeline.py -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html

# Run specific test class
pytest tests/test_pipeline.py::TestEarningsEstimator -v

# Run with output
pytest tests/ -v -s
```

### Test Coverage

- **test_models.py**: Model creation, relationships, constraints
- **test_pipeline.py**: Data fetching, parsing, upserting, earnings estimation

Test Categories:
1. **DataParser Tests**: RSS parsing, normalization
2. **DatabaseUpserter Tests**: Upsert logic, duplicate handling
3. **EarningsEstimator Tests**: Revenue calculations, multipliers
4. **MetricsCalculator Tests**: Growth rates, trends, popularity
5. **Integration Tests**: Full pipeline flow, database transactions

### Sample Test Data

Default test fixtures include:
- Instagram: 1.5M reviews, 4.5 rating, Social category
- Candy Crush: 800K reviews, 4.2 rating, Games category
- Various edge cases: Low reviews, zero ratings, missing data

## Terms of Service & Compliance

### RSS Feed Usage

**Apple RSS Feed (https://rss.apple.com/feeds/apps/)**
- ✅ Public, officially published RSS feed
- ✅ Respects robots.txt guidelines
- ✅ No API key required
- ✅ No rate limiting documented, but we implement exponential backoff
- ✅ Appropriate User-Agent headers included
- ✅ Caching implemented (checks last_fetched timestamp)

**Google Feeds (https://www.google.com/feeds/apps/)**
- ✅ Public, officially published feeds
- ✅ Respects robots.txt guidelines
- ✅ No API key required
- ✅ No rate limiting documented, but we implement exponential backoff
- ✅ Appropriate User-Agent headers included
- ✅ Caching implemented

### Implementation Details

1. **User-Agent Headers**: All requests include proper User-Agent
   ```
   User-Agent: AppOracle-Pro/1.0 (+https://github.com/)
   ```

2. **Request Timeouts**: 10-second timeout prevents hanging
3. **Error Handling**: Graceful failures, logged errors, feed status tracking
4. **Caching**: `last_fetched` timestamp prevents excessive requests
5. **No Scraping**: Only using official public RSS feeds, not scraping HTML
6. **No Circumvention**: No attempts to bypass robots.txt or access restrictions
7. **Rate Limiting**: Scheduler limits to once per day per feed
8. **Data Usage**: Metrics are for analytics only, not republished as app data

### Privacy & Data Protection

- No personal user data collected
- No user identifiers scraped
- Only aggregate app statistics used
- Locally stored data (not shared)
- Database credentials in .env (not in version control)

## Security

- Sanitize all user inputs in Streamlit forms
- Use parameterized queries (SQLAlchemy handles this automatically)
- Validate RSS feed data before storage
- Secure API keys and credentials in environment variables
- Implement rate limiting for RSS feed fetches
- Use HTTPS for all external requests
- Validate SSL certificates
- No hardcoded secrets in code
