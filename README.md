# AppOracle Pro

A comprehensive data analytics platform for monitoring and analyzing application metrics, tracking tech trends, and generating insights from Apple and Google app ecosystems.

## Features

- **Real-time Metrics Collection**: Track daily metrics from multiple data sources
- **Data Aggregation**: Consolidate data from Apple RSS feeds and Google Challenges
- **Analytics Dashboard**: Interactive visualizations and insights
- **Historical Analysis**: Track trends over time
- **Export Capabilities**: Generate reports in multiple formats

## Tech Stack

- **Frontend**: Streamlit 2.4.0
- **Backend**: Python with SQLAlchemy 2.0.23
- **Data Processing**: Pandas 2.3.0, NumPy 1.24.3
- **Database**: PostgreSQL/MySQL (via SQLAlchemy)
- **Visualization**: Plotly 5.17.0
- **APIs & Feeds**: feedparser 6.0.10, requests 2.31.0

## Project Structure

```
AppOracle-Pro/
├── app/
│   ├── app.py           # Main Streamlit application
│   └── pages/           # Multi-page Streamlit pages
├── data/                # Data files and exports
├── tests/               # Test suite
├── models.py            # SQLAlchemy ORM models
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variables template
├── Dockerfile           # Docker containerization
├── README.md            # This file
└── project_knowledge.md # Data sources and schema documentation
```

## Setup

### Prerequisites
- Python 3.11+
- PostgreSQL or MySQL (optional, uses SQLite by default)
- Git

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd AppOracle-Pro
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Run the application:
```bash
streamlit run app/app.py
```

### Docker Setup

```bash
docker build -t apporacle-pro .
docker run -p 8501:8501 --env-file .env apporacle-pro
```

## Running Tests

```bash
pytest tests/
```

## Data Sources

- **Apple RSS**: App Store trends and updates
- **Google Challenges**: Development challenges and announcements
- **Daily Metrics**: Custom tracking and analytics

## Contributing

1. Create a feature branch
2. Make your changes
3. Submit a pull request

## License

See LICENSE file for details.

## Documentation

See `project_knowledge.md` for detailed schema information and data source documentation.
