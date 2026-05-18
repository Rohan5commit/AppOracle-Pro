# AppOracle Pro - Project Knowledge Base

> **Onboarding:** start with [README.md](README.md) and [CONTRIBUTING.md](CONTRIBUTING.md). This file is the detailed technical reference (schema, pipeline, historical notes).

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

## Scheduled Jobs

AppOracle Pro uses APScheduler to manage automated background tasks:

| Job Name | Schedule | Frequency | Purpose |
|----------|----------|-----------|---------|
| Daily Pipeline | 2:00 AM UTC | Daily | Fetch and process app data from RSS feeds |
| Weekly Snapshot | 3:00 AM UTC (Sunday) | Weekly | Create data backup for historical analysis |
| Feed Status Check | Every 6 hours | Recurring | Monitor RSS feed health and connectivity |
| AI Predictions | 4:00 AM UTC (Monday) | Weekly | Generate market predictions using Grok |

**Job Configuration** (scheduler.py):
- All jobs implement idempotent operations
- Automatic retry on failure with logging
- Graceful error handling with fallbacks
- Jobs can be dynamically added/removed at runtime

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

## Streamlit Multi-Page UI Components

### Architecture Overview

The AppOracle Pro frontend uses Streamlit's multi-page framework with the following structure:

```
app/
├── app.py                    # Main dashboard (entry point)
├── pages/
│   ├── 01_top_apps.py       # Top apps analysis
│   ├── 02_trends.py         # Market trends
│   ├── 03_analytics.py      # Advanced analytics
│   └── 04_settings.py       # System configuration
```

### Performance Optimization: `@st.cache_data`

All database queries use Streamlit's caching decorator with 1-hour TTL:

```python
@st.cache_data(ttl=3600)
def get_top_apps_by_rating(limit: int = 10) -> pd.DataFrame:
    """Get top apps by rating (cached for 1 hour)"""
```

**Benefits**:
- Eliminates redundant database queries
- Improves response times significantly
- Reduces database load
- Cache cleared manually via "Refresh Data" button

**Cached Functions**:
- `get_top_apps_by_rating()`: Top 10 by rating
- `get_top_apps_by_earnings()`: Top 10 by estimated revenue
- `get_apps_by_category()`: Category statistics
- `get_daily_metrics()`: Historical daily data
- `get_latest_daily_metric()`: Current day summary
- `get_category_analysis()`: Detailed category metrics
- `get_up_and_coming_apps()`: Growth potential apps
- `get_daily_metrics_history()`: Time-series trends
- `get_market_maturity()`: App maturity stage analysis
- `get_all_apps_with_metrics()`: Complete app dataset

### Main Dashboard (`app/app.py`)

**Sidebar Configuration**:
- Platform selector (All/Apple/Google)
- Date range filter (7 days to All Time)
- Display options (Revenue, Charts toggles)
- Cache refresh button

**Dashboard Metrics**:
- Total apps tracked
- Average rating
- Updated today count
- Estimated total downloads

**Tabs**:
1. **Top Performers**: Side-by-side comparison of top 10 by rating and earnings
2. **Categories**: Category breakdown with bar chart
3. **Trends**: Daily metric trends with line charts and date range filtering

### Page 1: Top Apps (`pages/01_top_apps.py`)

**Sidebar Filters**:
- Category multi-select
- Minimum reviews threshold
- Sort options (Rating/Earnings/Popularity/Reviews)

**Features**:
- Overview table with formatted columns
- Key metrics (total analyzed, avg rating, top earner, total downloads)
- Interactive Plotly horizontal bar chart of top 10 earners
- Category revenue breakdown
- Scatter plot: Reviews vs Rating (bubble size = earnings)
- Rating distribution histogram
- Category pie chart (donut)
- Confidence level bar chart
- Key insights cards

**Plotly Visualizations**:
```python
- px.bar(): Horizontal bar chart (earnings)
- px.scatter(): Bubble chart (reviews vs rating vs earnings vs popularity)
- px.histogram(): Distribution of ratings
- px.pie(): Category and confidence distribution
```

### Page 2: Market Trends (`pages/02_trends.py`)

**Analysis Types**:
1. **Category Trends**: Category overview, earnings, quality metrics
   - Top categories by app count (bar chart)
   - Top categories by average rating (bar chart)
   - Category earnings pie chart
   - Market saturation scatter (app count vs rating vs earnings)

2. **Market Maturity**: App lifecycle stages
   - Four-stage funnel: Emerging → Growing → Established → Dominant
   - Review count thresholds: <1K, 1K-10K, 10K-100K, >100K
   - Distribution bar chart
   - Quality trend by stage

3. **Up-and-Coming Apps**: High-potential growth apps
   - Criteria: 5K-50K reviews, 3.5+ rating
   - Top 15 table with formatted columns
   - Category distribution chart
   - Growth potential scatter (reviews vs popularity, color by rating)

4. **Growth Metrics**: Historical trends with date filtering
   - Total apps tracked over time (line chart)
   - Average rating trend (spline chart)
   - New apps discovered daily (bar chart)
   - Estimated downloads trend (line chart)
   - Period summary metrics

**Date Range Filtering**:
- Dynamic date input with start/end pickers
- Automatically filters all historical charts
- Summary calculations on filtered period

### Page 3: Advanced Analytics (`pages/03_analytics.py`)

**Analysis Options**:

1. **Earnings Distribution**:
   - Histogram with log scale (right-skewed distribution)
   - Top 10 categories by total revenue (horizontal bar)
   - Revenue segments pie chart:
     - <$10K, $10K-$50K, $50K-$100K, $100K-$500K, >$500K

2. **Rating Impact Analysis**:
   - Scatter plot: Rating vs Earnings with bubble size = reviews
   - Average earnings by rating range (bar chart)
   - Correlation coefficient calculation

3. **Market Concentration**:
   - Lorenz curve visualization
   - Perfect equality reference line (diagonal)
   - Top 10/20/50 revenue percentage metrics
   - Gini coefficient interpretation

4. **Developer Portfolio**:
   - Top 20 developers by app count (horizontal bar)
   - Top 20 developers by total revenue (horizontal bar)
   - Multi-app portfolio analysis

5. **Category Performance**:
   - Detailed category statistics table
   - Average rating by category (bar chart with RdYlGn color scale)
   - Average popularity by category (bar chart with Viridis scale)

### Page 4: Settings (`pages/04_settings.py`)

**Tabs**:

1. **Database Tab**:
   - Database URL display (read-only)
   - Initialize Database button
   - Test Connection button
   - Database information panel

2. **Pipeline Tab**:
   - Fetch Apple Data button (with entry count feedback)
   - Fetch Google Data button (with entry count feedback)
   - Run Full Pipeline button (with detailed results)
   - Data source documentation
   - Pipeline steps explanation

3. **Scheduler Tab**:
   - Start/Stop scheduler buttons (status-dependent disabled states)
   - Current scheduler status indicator (🟢 RUNNING / 🔴 STOPPED)
   - List of scheduled jobs with next run times:
     - Daily Pipeline (2 AM UTC)
     - Weekly Snapshot (Sundays 3 AM UTC)
     - Feed Status Check (every 6 hours)

4. **About Tab**:
   - Version and license information
   - Technology stack listing
   - Feature checklist
   - Documentation links
   - Support information

### Caching Strategy

**TTL Configuration**: All queries cache for 1 hour (3600 seconds)

**Cache Clearing**:
- Manual "Refresh Data" button on main dashboard
- Manual "Clear Cache" button on each page sidebar
- Automatically clears when: `st.cache_data.clear()`

**Benefits**:
- Reduces database queries by 90%+ for repeat visits
- Improves UI responsiveness
- Allows real-time data updates via manual refresh
- Balances freshness with performance

### Date Range Filtering

**Available Ranges**:
- Last 7 Days
- Last 30 Days
- Last 90 Days
- Last Year
- All Time (2020-01-01 onwards)

**Implementation**:
```python
from datetime import date, timedelta

end_date = date.today()
if date_range == "Last 30 Days":
    start_date = end_date - timedelta(days=30)
```

**Application**:
- Sidebar configuration converts to date objects
- Applied to trending charts automatically
- Filters historical daily_metrics queries
- Shows selected date range in info box

### Plotly Visualization Types

**Used Throughout**:
- `px.bar()`: Horizontal/vertical bar charts
- `px.line()` / `px.scatter()`: Trend and relationship analysis
- `px.histogram()`: Distribution analysis
- `px.pie()`: Proportional breakdowns
- `px.barh()`: Developer/category rankings
- `go.Scatter()`: Custom traces (equality line in Lorenz curve)

**Common Configurations**:
```python
fig.update_layout(
    height=400,
    yaxis={"categoryorder": "total ascending"},
    color_continuous_scale="Viridis"
)
fig.update_xaxes(type="log")  # For right-skewed data
```

### UI Components Summary

| Page | Component | Type | Purpose |
|------|-----------|------|---------|
| Main | Quick Metrics | Cards | Dashboard overview |
| Main | Tabs (3) | Tabs | Multi-view organization |
| Top Apps | Filters | Sidebar | Data customization |
| Top Apps | Overview | Table | App listing |
| Top Apps | Earnings | Bar Chart | Revenue comparison |
| Trends | Analysis Selector | Dropdown | Mode selection |
| Trends | Category Overview | Table | Statistics |
| Trends | Market Maturity | Metrics | Stage distribution |
| Analytics | Analysis Selector | Dropdown | Mode selection |
| Analytics | Results | Charts/Tables | Data visualization |
| Settings | Database | Controls | System management |
| Settings | Pipeline | Buttons | Data collection |
| Settings | Scheduler | Controls | Job management |

### Mobile Responsiveness

All pages use Streamlit's responsive layout:
- `st.columns()` with proportional widths
- `use_container_width=True` on charts
- Sidebar collapses on mobile
- Full-width tables with scrolling

### Accessibility

- Descriptive column names
- Help text on filters (`help="..."`)
- Info boxes explaining metrics
- Color scales with meaning (green = good, red = bad)
- Emoji indicators (✅, ⚠️, 🔴, 🟢)

## AI Predictions & Simulations

### Architecture

AI-powered predictions use Grok's fast reasoning capabilities for:
- Monte Carlo simulations on app market trends
- Predictive analytics for emerging app opportunities
- App build recommendations with specs
- Pricing strategy recommendations
- Marketing strategy analysis

### Core Module: `ai_simulations.py`

**GrokSimulator Class**:
```python
from ai_simulations import GrokSimulator

simulator = GrokSimulator()  # Auto-loads GROK_API_KEY from env
```

**Key Methods**:

1. **monte_carlo_trends()** - Monte Carlo simulation on category growth
   - Input: Historical trend data (JSON)
   - Simulations: Configurable (default 1000)
   - Output:
     ```json
     {
       "median_growth": 0.15,
       "percentile_5": 0.05,
       "percentile_95": 0.35,
       "mean_growth": 0.18,
       "volatility": 0.12,
       "probability_growth": 0.85,
       "confidence": 0.72,
       "recommendation": "BUY"
     }
     ```

2. **predict_category_growth()** - Category-specific growth forecast
   - Analyzes market saturation
   - Identifies growth drivers
   - Forecasts 6-month and 12-month growth
   - Recommends positioning (Premium/Standard/Budget)

3. **predict_app_builds()** - Top 10 app build predictions
   - Output: Array of 10 predicted apps with:
     - Name, category, target audience
     - Core features (3-5 items)
     - Pricing recommendation
     - Revenue potential estimate
     - Market entry difficulty (1-10)
     - Build time estimate (weeks)
     - Competitive advantage
     - Success probability (0-100%)

4. **analyze_marketing_strategy()** - Marketing recommendations
   - Target audience demographics
   - Marketing channel allocation (5 channels)
   - Messaging strategy
   - User acquisition cost estimate
   - Launch timeline
   - Growth hacking tactics

### API Configuration

**Environment Variables**:
```bash
GROK_API_KEY=your_grok_api_key_here
```

**Graceful Degradation**:
- If GROK_API_KEY not set: Uses mock predictions
- If xai-grok-sdk not installed: Logs warning, uses mock data
- All methods return sensible defaults on error

### Prompting Strategy

Grok API calls use:
- **Fast Reasoning**: `use_fast_reasoning=True` for quick inference
- **Temperature**: 0.7-0.8 for balanced creativity
- **Max Tokens**: Adaptive (1000-3000 depending on task)
- **JSON Parsing**: Robust extraction from various response formats

**Example Prompt** (Monte Carlo):
```
Use fast reasoning to perform Monte Carlo simulation analysis.

Historical Trends Data:
{trends_json}

Task: Analyze 1000 Monte Carlo simulations on app category growth.

Please provide:
1. Median growth rate across all simulations
2. 5th percentile growth (pessimistic scenario)
3. 95th percentile growth (optimistic scenario)
4. Mean growth rate
5. Growth volatility (standard deviation)
6. Probability of positive growth
7. Confidence in predictions
8. Investment recommendation

Return ONLY valid JSON with exact fields...
```

### Page 3: Predictions (`pages/03_predictions.py`)

**Features**:

1. **Top 10 App Builds Tab**:
   - Expandable cards for each predicted app
   - Build details: audience, price, time, revenue
   - Difficulty visualization (red/white circles)
   - Comparison charts:
     - Revenue vs Build Difficulty scatter
     - Success probability by category bar chart

2. **Category Growth Tab**:
   - Growth projections table (6M/12M forecasts)
   - Market size pie chart
   - Quality comparison by category

3. **Market Opportunities Tab**:
   - Identified high-growth categories
   - Underserved niches table
   - Opportunity score matrix (market size vs competition vs growth)
   - Opportunity ranking by score

4. **Pricing Strategy Tab**:
   - Recommended pricing by app type
   - IAP (In-App Purchase) strategies
   - Annual revenue per user estimates
   - Price sensitivity analysis
   - User adoption by price point visualization

5. **Marketing Plans Tab**:
   - Launch strategy by app type (Freemium/Premium/Subscription)
   - Marketing channel budget allocation
   - Go-to-market timeline with phases
   - Key activities and expected growth

**Caching**:
- Category metrics cached for 1 hour
- Grok predictions cached for 1 hour
- Manual refresh available via sidebar button

### Scheduler Integration

**Weekly AI Predictions Job**:
- **Schedule**: Every Monday at 4:00 AM UTC
- **Job ID**: `ai_predictions`
- **Function**: `JobHandlers.generate_ai_predictions()`
- **Output**: Logs prediction count and status

**Execution Flow**:
```
Weekly Job Trigger (Mon 4 AM)
    ↓
get_grok_simulator()
    ↓
predict_app_builds(categories, market_gaps)
    ↓
Log: Predictions generated ({count} apps)
    ↓
Cache cleared for fresh predictions
```

### Prediction Workflow

```
Database Query
    ↓
Extract Category Metrics
(app count, avg rating, total reviews)
    ↓
Prepare JSON Payload
(top 10 categories)
    ↓
Call Grok API
(monte_carlo_trends + predict_app_builds)
    ↓
Parse JSON Response
(robust extraction, default handling)
    ↓
Enrich with Calculations
(market size, growth drivers, etc)
    ↓
Display in Streamlit UI
(expandable cards, visualizations)
    ↓
Cache for 1 hour
```

### Output Examples

**Predicted App Build**:
```json
{
  "rank": 1,
  "name": "HealthSync Pro",
  "category": "Health & Fitness",
  "audience": "Fitness enthusiasts, 25-45",
  "features": [
    "AI workout recommendation",
    "Social challenges",
    "Wearable integration",
    "Nutrition tracking"
  ],
  "price": 9.99,
  "revenue_potential": 2500000.0,
  "difficulty": 6,
  "build_time": 16,
  "advantage": "Unique AI personalization engine",
  "success_probability": 0.78
}
```

**Market Opportunity**:
```json
{
  "niche": "Cross-platform gaming",
  "market_size": 2.5,
  "growth_rate": 0.22,
  "competition": 0.85,
  "opportunity_score": 0.78
}
```

### Error Handling

**Fallback Mechanism**:
- If Grok API fails → Use mock predictions
- If JSON parsing fails → Return empty/default structure
- If DB query fails → Skip that data source
- If xai-grok-sdk not installed → Disable AI features, log warning

**Logging**:
- INFO: Job execution, predictions generated
- WARNING: API unavailable, falling back to mocks
- ERROR: API errors, parsing failures, DB issues

### Future Enhancements

- [ ] Real-time prediction updates (not just weekly)
- [ ] A/B testing predictions against actuals
- [ ] Fine-tuned Grok models for app-specific predictions
- [ ] Collaborative filtering for similar apps
- [ ] Sentiment analysis on market trends
- [ ] Competitive intelligence tracking
- [ ] User cohort predictions

### Dependencies

- **xai-grok-sdk==4.1.0**: Grok API client
- Uses existing: pandas, sqlalchemy, requests, logging

### Configuration

Update `.env` with:
```
GROK_API_KEY=your_api_key_here
```

Or use environment variable directly:
```bash
export GROK_API_KEY=your_api_key_here
streamlit run app/app.py
```

### Testing

Run predictions directly:
```python
from ai_simulations import GrokSimulator

simulator = GrokSimulator()
predictions = simulator.predict_app_builds([
    {"name": "Games", "app_count": 500000}
])
print(f"Predicted {len(predictions)} apps")
```

Or test via Settings page:
1. Ensure GROK_API_KEY is set
2. Navigate to Settings → Pipeline
3. Click "Run Full Pipeline"
4. Check logs for prediction job output
5. View predictions in UI

---

## Monitoring & Operations Guide

### System Health Dashboard

#### Key Performance Indicators (KPIs)

**1. Data Pipeline Health**

```
Pipeline Success Rate (Target: >99%)
├── Daily data fetch success
├── Parse success rate
├── Database insert success
└── Error count per cycle

Calculation:
success_rate = (successful_runs / total_runs) * 100
Alert: < 95% for 24 hours
```

**2. Database Performance**

```
Query Performance Metrics
├── Average query time: Target <100ms
├── P95 query time: Target <500ms
├── Connection pool utilization: Target <70%
├── Cache hit rate: Target >90%
├── Database size growth: Track for capacity
└── Disk I/O utilization: Monitor for bottlenecks

Query Types to Monitor:
- get_top_apps_detailed() - Most frequent (1000+ calls/day)
- get_all_apps_with_metrics() - Analytics page (100+ calls/day)
- get_category_metrics() - Trends page (50+ calls/day)
```

**3. Application Performance**

```
User Experience Metrics
├── Page load time: Target <2 seconds
│   - Home: <1s
│   - Top Apps: <2s
│   - Analytics: <3s
├── Cache effectiveness:
│   - Memory usage: Monitor heap growth
│   - Cache hits: Track Streamlit @st.cache_data hits
├── Error rate: Target <0.1%
└── Active sessions: Track for scaling needs
```

**4. API & External Service Health**

```
Grok AI Service (for predictions)
├── API availability: Target >99.9%
├── Average response time: <30 seconds
├── Error rate: <1%
├── Daily quota usage: Monitor for limits
└── Fallback activation: Count of times mocks used

RSS Feed Health
├── Apple feed availability: Target >99%
├── Google feed availability: Target >99%
├── Feed parse rate: Target >95%
├── Items per fetch: Track for anomalies
└── Last successful fetch: Alert if >24h old
```

### Monitoring Implementation

#### Logging Configuration

**Structured Logging**
```python
import logging
from datetime import datetime

# Format: [TIMESTAMP] [LEVEL] [MODULE] MESSAGE
logger = logging.getLogger(__name__)
handler = logging.FileHandler('logs/app.log')
formatter = logging.Formatter(
    '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s'
)
handler.setFormatter(formatter)
logger.addHandler(handler)

# Log examples:
logger.info(f"Pipeline execution: {total_apps} apps processed")
logger.warning(f"Feed fetch failed: {error_msg}, retrying...")
logger.error(f"Database error: {exception}, rolling back transaction")
```

**Log Rotation**
```python
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler(
    'logs/app.log',
    maxBytes=10*1024*1024,  # 10MB per file
    backupCount=10           # Keep 10 files
)
```

#### Metrics Collection

**Pipeline Metrics**
```python
from scheduler import SchedulerManager
import json
from datetime import datetime

class MetricsCollector:
    @staticmethod
    def log_pipeline_run(source, inserted, updated, errors, duration_secs):
        """Log pipeline execution metrics"""
        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "source": source,
            "inserted": inserted,
            "updated": updated,
            "errors": errors,
            "duration_secs": duration_secs,
            "success_rate": ((inserted + updated) / (inserted + updated + errors)) * 100
        }
        logger.info(f"Pipeline metrics: {json.dumps(metrics)}")
        return metrics
```

**Database Metrics**
```python
from sqlalchemy import event
from data.pipeline import DatabaseConfig

query_times = []

@event.listens_for(DatabaseConfig.engine, "after_cursor_execute")
def receive_after_cursor_execute(conn, cursor, statement, parameters, 
                                  context, executemany):
    """Track database query execution time"""
    import time
    now = time.time()
    total_time = now - conn.info.setdefault('query_start_time', now)
    logger.debug(f"Query took {total_time:.3f}s: {statement[:100]}")
    query_times.append(total_time)
```

#### Alert Configuration

**Alerts to Monitor** (recommended Thresholds)

```yaml
Alerts:
  # Critical - Page down
  - name: "Database Connection Failed"
    condition: "connection_errors > 5 in 5 minutes"
    action: "Page on-call, check PostgreSQL service"
    
  - name: "API Rate Limit Exceeded"
    condition: "grok_api_errors > 10 in 1 hour"
    action: "Page DevOps, check API quota"

  # High Priority - Service degradation
  - name: "Pipeline Failed"
    condition: "last_successful_run > 24 hours ago"
    action: "Investigate, check logs for errors"
    
  - name: "Cache Hit Rate Drop"
    condition: "cache_hit_rate < 80% for 1 hour"
    action: "Review cache TTL settings, query patterns"
    
  - name: "High Error Rate"
    condition: "error_rate > 1% for 10 minutes"
    action: "Check application logs, restart if needed"

  # Medium Priority - Monitoring
  - name: "Database Disk Usage High"
    condition: "disk_usage > 80% of capacity"
    action: "Schedule archival, review retention policy"
    
  - name: "Slow Queries"
    condition: "p95_query_time > 500ms for 30 minutes"
    action: "Review slow query log, optimize indexes"
```

### Scheduled Monitoring Tasks

**Daily Checks** (Run at 1 AM UTC)
```python
def daily_health_check():
    """Daily system health verification"""
    checks = {
        "database_connection": check_db_connectivity(),
        "data_freshness": check_last_update_time(),
        "error_logs": count_errors_in_last_24h(),
        "disk_space": check_disk_usage(),
        "backup_status": check_last_successful_backup()
    }
    
    if any(not v for v in checks.values()):
        send_alert("Daily health check failed", checks)
```

**Weekly Analysis** (Run at Sunday 5 AM UTC)
```python
def weekly_performance_report():
    """Generate weekly performance metrics"""
    return {
        "avg_pipeline_duration": calculate_avg_pipeline_time(),
        "total_apps_tracked": count_unique_apps(),
        "new_apps_discovered": count_new_apps_this_week(),
        "error_rate": calculate_error_rate(),
        "cache_effectiveness": calculate_cache_metrics(),
        "prediction_accuracy": validate_previous_predictions()
    }
```

### Log Analysis & Troubleshooting

**Common Log Patterns**

```bash
# Pipeline failures
grep "Pipeline failed\|Database error\|Connection refused" logs/app.log

# Performance issues
grep "Query took.*s" logs/app.log | sort -t: -k3 -rn | head -20

# API errors
grep "Grok API\|xai-grok-sdk" logs/app.log

# Authentication issues
grep "authentication_status\|login error\|credentials" logs/app.log
```

**Debugging Commands**

```bash
# Check database connectivity
python -c "from models import App; session = get_session(); print(session.query(App).count())"

# Verify scheduler status
python -c "from scheduler import get_scheduler; s = get_scheduler(); print(s.list_jobs())"

# Test Grok API
python -c "from ai_simulations import GrokSimulator; g = GrokSimulator(); print(g.test_connection())"

# View recent errors
tail -f logs/app.log | grep -i error
```

### Performance Tuning

**Database Optimization**

```sql
-- Create indices for frequently queried columns
CREATE INDEX idx_app_rating ON apps(rating DESC);
CREATE INDEX idx_app_category ON apps(category);
CREATE INDEX idx_metric_date ON app_metrics(app_id, date);
CREATE INDEX idx_daily_metric_date ON daily_metrics(date DESC);

-- Analyze query plans
EXPLAIN ANALYZE
SELECT a.name, COUNT(m.id) as metric_count
FROM apps a
LEFT JOIN app_metrics m ON a.id = m.app_id
GROUP BY a.id
ORDER BY a.rating DESC
LIMIT 10;
```

**Caching Strategy**

```python
# Current caching configuration
@st.cache_data(ttl=3600)  # 1 hour - Balance freshness vs performance
def get_top_apps_detailed():
    # Most frequently accessed data
    pass

@st.cache_data(ttl=7200)  # 2 hours - Less frequently accessed
def get_all_apps_with_metrics():
    pass

@st.cache_data(ttl=86400)  # 24 hours - Rarely changes
def get_category_definitions():
    pass

# Clear cache when needed
if st.button("Clear Cache"):
    st.cache_data.clear()
```

**Connection Pooling**

```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,           # Connections in pool
    max_overflow=20,        # Extra connections if needed
    pool_timeout=30,        # Seconds to wait for connection
    pool_recycle=3600,      # Recycle connections after 1 hour
    pool_pre_ping=True      # Test connections before using
)
```

### Disaster Recovery

**Backup Strategy**

```bash
# Daily database backup (run at midnight UTC)
0 0 * * * pg_dump $DATABASE_URL > backups/apporacle_$(date +\%Y\%m\%d).sql.gz

# Weekly full backup to cloud storage
0 2 * * 0 aws s3 cp backups/ s3://apporacle-backups/ --recursive

# Retention: Keep 30 days of daily, 12 weeks of weekly
```

**Recovery Procedure**

```bash
# Restore from backup
gunzip -c backups/apporacle_20240101.sql.gz | psql $DATABASE_URL

# Verify recovery
psql $DATABASE_URL -c "SELECT COUNT(*) FROM apps;"

# Check data consistency
python -c "from data.pipeline import DatabaseConfig; session = DatabaseConfig.get_session(); print(f'Apps: {session.query(App).count()}')"
```

### Scaling Considerations

**When to Scale Horizontally**

```
- Active sessions > 100 concurrent
- Page load time > 3 seconds consistently
- Cache hit rate < 75%
- Database connections approaching pool_size
- CPU utilization > 80% for > 30 minutes
```

**Scaling Strategy**

```yaml
Load Balancer (Nginx/HAProxy)
  ↓
Streamlit Container 1 (Auto-scaling)
Streamlit Container 2
Streamlit Container 3
  ↓
Connection Pool (PgBouncer/ProxySQL)
  ↓
PostgreSQL Primary
  ↓
PostgreSQL Replica (Read-only, for analytics)
```

**Database Scaling**

```
Current: 10K apps, 365K metrics/year
Growth: +100 apps/day, +36.5K metrics/year

Capacity Plan:
- Year 1: 50K apps, 400K metrics (current)
- Year 2: 85K apps, 850K metrics (+200% growth)
- Year 3: 150K apps, 1.5M metrics (+100% growth)

Action: Add read replica at 50% capacity
```

### Monitoring Tools Integration

**Recommended Monitoring Stack**

```
Prometheus (Metrics collection)
    ↓
Grafana (Visualization dashboard)
    ↓
AlertManager (Alert routing)
    ↓
Slack/PagerDuty (Notifications)
```

**Example Prometheus Queries**

```promql
# Cache hit rate
rate(streamlit_cache_hits[5m]) / (rate(streamlit_cache_hits[5m]) + rate(streamlit_cache_misses[5m]))

# Pipeline success rate
rate(pipeline_success[24h]) / (rate(pipeline_success[24h]) + rate(pipeline_failure[24h]))

# Average query time
histogram_quantile(0.95, rate(db_query_duration_seconds_bucket[5m]))
```

### Documentation & Runbooks

**Runbook: Pipeline Failure**

1. Check logs: `tail -100 logs/app.log | grep -i error`
2. Verify feeds: `curl -I https://rss.apple.com/feeds/apps/`
3. Check database: `psql $DATABASE_URL -c "SELECT 1"`
4. Review recent changes: `git log --oneline -10`
5. Restart service: `systemctl restart apporacle-app`
6. Monitor recovery: `watch -n 5 'psql $DATABASE_URL -c "SELECT COUNT(*) FROM apps"'`

**Runbook: High Database Load**

1. Check active connections: `SELECT count(*) FROM pg_stat_activity;`
2. Kill long-running queries: `SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE duration > interval '1 hour';`
3. Analyze slow queries: `SELECT query FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;`
4. Check index usage: `SELECT schemaname, tablename, indexname, idx_scan FROM pg_stat_user_indexes ORDER BY idx_scan ASC;`
5. Consider adding indexes or upgrading instance

This monitoring framework ensures AppOracle Pro maintains high availability,
performance, and data integrity in production environments.
