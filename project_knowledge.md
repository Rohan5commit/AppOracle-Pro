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

### Phase 1: Core Setup
- [ ] Initialize database models (models.py)
- [ ] Set up SQLAlchemy configuration
- [ ] Create database migrations
- [ ] Implement RSS feed parser module
- [ ] Create data ingestion pipeline

### Phase 2: Data Collection
- [ ] Fetch Apple RSS feed data
- [ ] Fetch Google Challenges data
- [ ] Normalize and validate data
- [ ] Store in database
- [ ] Implement error handling and retries

### Phase 3: API & Backend
- [ ] Create data retrieval endpoints
- [ ] Implement metrics calculation logic
- [ ] Build trend analysis functions
- [ ] Create export functionality

### Phase 4: Frontend (Streamlit)
- [ ] Main dashboard page
- [ ] Apps browser page
- [ ] Trends analysis page
- [ ] Analytics page
- [ ] Settings/configuration page

### Phase 5: Advanced Features
- [ ] Machine learning for trend prediction
- [ ] Comparative analysis tools
- [ ] Custom alert system
- [ ] Report generation

### Phase 6: Deployment & Testing
- [ ] Write unit tests
- [ ] Write integration tests
- [ ] Set up CI/CD pipeline
- [ ] Docker deployment
- [ ] Kubernetes orchestration (optional)

## Key Metrics Calculated

- **App Growth Rate**: (New apps - Removed apps) / Previous total
- **Popularity Index**: Combination of rank, rating, review count
- **Trend Score**: Rate of change in rankings and metrics
- **Category Distribution**: Percentage breakdown by category
- **Update Frequency**: Average days between app updates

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

## Security

- Sanitize all user inputs
- Use parameterized queries (SQLAlchemy handles this)
- Validate RSS feed data before storage
- Secure API keys in environment variables
- Implement rate limiting for feeds
