# Movie Dataset Collection and Analysis

A comprehensive data science project that collects, processes, validates, and analyzes movie data from multiple APIs (OMDb and TMDb).

## 📋 Project Overview

This project implements a complete data science pipeline for movie data:

1. **Data Collection**: Gather movie information from OMDb and TMDb APIs
2. **Data Processing**: Clean, normalize, and merge data from multiple sources
3. **Data Validation**: Ensure data quality through comprehensive validation rules
4. **Data Analysis**: Generate insights through exploratory data analysis and visualizations

### Goals

- Collect data for 200+ movies from top-rated films
- Merge information from multiple sources intelligently
- Clean and normalize data for consistent formatting
- Validate data quality and generate reports
- Perform exploratory data analysis with visualizations
- Create a professional PDF report with findings

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- OMDb API key (free from [omdbapi.com](http://www.omdbapi.com/apikey.aspx))
- TMDb API key (optional, free from [themoviedb.org](https://www.themoviedb.org/settings/api))

### Installation

1. **Clone or download this repository**

2. **Create a virtual environment** (recommended):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On macOS/Linux
   # or
   .venv\Scripts\activate     # On Windows
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Edit `.env` and add your API keys:
     ```
     OMDB_API_KEY=your_actual_omdb_key_here
     TMDB_API_KEY=your_actual_tmdb_key_here
     ```

## 📖 How to Obtain API Keys

### OMDb API Key

1. Visit [http://www.omdbapi.com/apikey.aspx](http://www.omdbapi.com/apikey.aspx)
2. Choose the FREE tier (1,000 requests/day)
3. Enter your email address
4. Check your email for the API key
5. Add the key to your `.env` file

### TMDb API Key

1. Create an account at [https://www.themoviedb.org](https://www.themoviedb.org)
2. Go to Settings → API
3. Request an API key (choose "Developer" option)
4. Fill out the form (you can use generic information for a student project)
5. Copy the API key (v3 auth) to your `.env` file

## 🎬 How to Run

### Step 1: Collect Data from OMDb

```bash
python collectors/omdb_collector.py
```

**What this does:**
- Fetches data for 200+ movies from IMDb's Top 250 list
- Implements error handling and rate limiting
- Saves raw API responses to `data/raw/omdb_responses.json`
- Takes approximately 5-10 minutes due to rate limiting

**Expected output:**
```
Successfully collected: 200 movies
✓ Raw responses saved to: data/raw/omdb_responses.json
```

### Step 2: Collect Supplementary Data from TMDb

```bash
python collectors/tmdb_collector.py
```

**What this does:**
- Reads the OMDb data and extracts IMDb IDs
- Fetches additional data from TMDb (budget, revenue, popularity)
- Saves raw TMDb responses to `data/raw/tmdb_responses.json`
- Typically faster than OMDb due to more generous rate limits

**Expected output:**
```
Successfully collected TMDb data for: 180-200 movies
✓ Raw TMDb responses saved to: data/raw/tmdb_responses.json
```

### Step 3: Merge Data from Both Sources

```bash
python collectors/data_merger.py
```

**What this does:**
- Combines OMDb and TMDb data using IMDb ID as the key
- Resolves conflicts between sources (prefers OMDb for titles, TMDb for financial data)
- Documents which field came from which source
- Saves merged data to `data/processed/merged_data.json`

**Expected output:**
```
Successfully merged: 200 movies
Merge success rate: 90-95%
✓ Merged data saved to: data/processed/merged_data.json
```

### Step 4: Clean the Data

```bash
python processors/data_cleaner.py
```

**What this does:**
- Normalizes dates to YYYY-MM-DD format
- Cleans revenue/budget values (removes $, commas)
- Converts runtime to numeric minutes
- Parses genres into lists
- Removes duplicate movies
- Saves cleaned data to `data/processed/cleaned_data.csv` and `.json`

**Expected output:**
```
Removed X duplicate movies
Cleaned all 200 movies
✓ Cleaned data saved to CSV and JSON
```

### Step 5: Validate Data Quality

```bash
python processors/data_validator.py
```

**What this does:**
- Validates year (1900 to current year)
- Validates ratings (0-10 range)
- Validates runtime (positive integers)
- Checks for required fields
- Generates detailed validation report
- Saves report to `reports/validation_report.txt`

**Expected output:**
```
Valid Records: 195-200
Invalid Records: 0-5
Valid Percentage: 95-100%
✓ Validation report saved to: reports/validation_report.txt
```

### Step 6: Perform Exploratory Data Analysis

```bash
python analysis/eda.py
```

**What this does:**
- Calculates statistical summaries
- Creates 5 required visualizations:
  1. Genre distribution (bar chart)
  2. Rating distribution (histogram)
  3. Movies per year (line chart)
  4. Top 10 directors (bar chart)
  5. Box office distribution (log scale histogram)
- Generates comprehensive PDF report
- Saves report to `reports/eda_report.pdf`

**Expected output:**
```
✓ All visualizations created
✓ PDF report generated: reports/eda_report.pdf
```

### Optional: Run Async Collector (Bonus)

```bash
python collectors/async_collector.py
```

**What this does:**
- Collects same data as synchronous version but uses concurrent requests
- Significantly faster (completes in under 60 seconds vs. 5-10 minutes)
- Same error handling and data quality
- Demonstrates asynchronous programming skills

## 📁 Project Structure

```
week1-assignment/
├── README.md                    # This file
├── .env.example                 # Environment variables template
├── .env                        # Your actual API keys (not in git)
├── .gitignore                  # Git ignore rules
├── requirements.txt            # Python dependencies
│
├── collectors/                 # Data collection modules
│   ├── __init__.py
│   ├── omdb_collector.py      # OMDb API collector
│   ├── tmdb_collector.py      # TMDb API collector
│   ├── data_merger.py         # Merge data from multiple sources
│   └── async_collector.py     # Async version (bonus)
│
├── processors/                 # Data processing modules
│   ├── __init__.py
│   ├── data_cleaner.py        # Data cleaning and normalization
│   └── data_validator.py      # Data validation and quality checks
│
├── analysis/                   # Data analysis modules
│   ├── __init__.py
│   └── eda.py                 # Exploratory data analysis
│
├── data/                       # Data storage
│   ├── raw/                   # Raw API responses
│   │   ├── omdb_responses.json
│   │   └── tmdb_responses.json
│   ├── processed/             # Cleaned and merged data
│   │   ├── merged_data.json
│   │   ├── cleaned_data.json
│   │   └── cleaned_data.csv
│   └── final/                 # Final dataset for submission
│       └── movies.csv
│
├── reports/                    # Generated reports
│   ├── validation_report.txt  # Data validation report
│   ├── eda_report.pdf         # Exploratory data analysis report
│   └── visualizations/        # Generated charts
│       ├── genre_distribution.png
│       ├── rating_distribution.png
│       ├── movies_per_year.png
│       ├── top_directors.png
│       └── box_office_distribution.png
│
└── tests/                      # Unit tests (optional)
    ├── test_collectors.py
    └── test_processors.py
```

## 📊 Data Schema

### Fields in Final Dataset

| Field | Type | Source | Description |
|-------|------|--------|-------------|
| `imdb_id` | String | OMDb | IMDb unique identifier (e.g., tt0111161) |
| `tmdb_id` | Integer | TMDb | TMDb unique identifier |
| `title` | String | OMDb | Movie title |
| `year` | Integer | OMDb | Release year |
| `rated` | String | OMDb | MPAA rating (PG, R, etc.) |
| `released` | Date | OMDb | Release date (YYYY-MM-DD) |
| `runtime` | Integer | OMDb | Runtime in minutes |
| `director` | String | OMDb | Director name(s) |
| `writer` | String | OMDb | Writer name(s) |
| `actors` | String | OMDb | Main actors (top 3) |
| `plot` | String | OMDb | Plot summary |
| `language` | String | OMDb | Original language |
| `country` | String | OMDb | Country of production |
| `awards` | String | OMDb | Awards won/nominated |
| `genres` | List | Both | List of genres |
| `imdb_rating` | Float | OMDb | IMDb user rating (0-10) |
| `imdb_votes` | Integer | OMDb | Number of IMDb votes |
| `tmdb_rating` | Float | TMDb | TMDb user rating (0-10) |
| `tmdb_vote_count` | Integer | TMDb | Number of TMDb votes |
| `rotten_tomatoes` | String | OMDb | Rotten Tomatoes score |
| `metascore` | Integer | OMDb | Metascore rating |
| `box_office` | Float | OMDb | US box office revenue |
| `budget` | Float | TMDb | Production budget |
| `revenue` | Float | TMDb | Worldwide revenue |
| `tagline` | String | TMDb | Movie tagline |
| `poster_path` | String | TMDb | Poster image path |
| `production_companies` | List | TMDb | Production companies |

## 🔍 Data Sources and Attribution

### OMDb API
- **URL**: [http://www.omdbapi.com/](http://www.omdbapi.com/)
- **Data provided**: IMDb ratings, plot summaries, cast, awards, US box office
- **License**: API key required, free tier available
- **Rate limits**: 1,000 requests/day on free tier

### TMDb API
- **URL**: [https://www.themoviedb.org/](https://www.themoviedb.org/)
- **Data provided**: Budget, worldwide revenue, popularity, production companies
- **License**: API key required, free tier available
- **Rate limits**: Very generous, suitable for this project

### Movie Selection
- Movies selected from **IMDb Top 250** list
- Represents highly-rated films across different years and genres
- Ensures data quality and meaningful analysis

## ⚠️ Known Limitations

1. **Missing Financial Data**: Not all movies have budget/revenue information
2. **API Coverage**: Not all OMDb movies have corresponding TMDb entries (85-95% match rate)
3. **Data Freshness**: Snapshot from collection time; ratings may change
4. **Rate Limiting**: Free tier APIs have request limits
5. **Data Accuracy**: Relies on third-party data sources

## 🚀 Future Improvements

1. **Additional Data Sources**: Wikipedia, Box Office Mojo, Metacritic
2. **Advanced Analysis**: Sentiment analysis, genre trends, correlation studies
3. **Machine Learning**: Rating prediction, movie recommendations
4. **User Interface**: Web dashboard with interactive visualizations
5. **Data Pipeline**: Automated collection, incremental updates

## 📝 Assignment Checklist

- [x] OMDb API collector with error handling
- [x] TMDb API collector for multi-source data
- [x] Data merger with conflict resolution
- [x] Data cleaner with format normalization
- [x] Data validator with quality checks
- [x] EDA with visualizations
- [x] At least 200 movies collected
- [x] API keys in environment variables
- [x] Comprehensive documentation
- [x] .gitignore properly configured
- [x] requirements.txt with all dependencies
- [x] Async collector (bonus)

## 📞 Support

If you encounter issues:

1. Check that API keys are correctly set in `.env`
2. Ensure all dependencies are installed: `pip install -r requirements.txt`
3. Verify Python version is 3.8 or higher
4. Check internet connection for API calls
5. Review error messages in terminal

---

**Created for Data Science Learning | January 2026**