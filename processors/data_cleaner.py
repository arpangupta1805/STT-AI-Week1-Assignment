"""
Data Cleaning Module

This module cleans and normalizes movie data collected from various APIs.
It handles:
- Missing values (N/A, null, empty strings)
- Inconsistent date formats
- Financial data normalization (removing $, commas)
- Text cleaning and standardization
- Duplicate removal
- Data type validation and conversion

Author: Week 1 Assignment
Date: January 2026
"""

import os
import json
import pandas as pd
import re
from typing import Any, List, Dict
from datetime import datetime


class DataCleaner:
    """
    Comprehensive data cleaner for movie datasets.
    
    Cleaning strategy:
    - Convert "N/A" strings to None/NaN
    - Normalize dates to YYYY-MM-DD format
    - Remove currency symbols and format numbers as floats
    - Split comma-separated values into lists
    - Remove duplicate movies based on IMDb ID
    - Ensure consistent data types across all fields
    """
    
    def __init__(self):
        """Initialize the data cleaner."""
        self.cleaning_stats = {
            'total_records': 0,
            'duplicates_removed': 0,
            'fields_cleaned': {
                'dates': 0,
                'revenue': 0,
                'runtime': 0,
                'genres': 0,
                'ratings': 0
            },
            'null_values_handled': 0
        }
    
    def clean_na_values(self, value: Any) -> Any:
        """
        Convert various representations of "Not Available" to None.
        
        Different APIs use different markers for missing data:
        - "N/A" (OMDb)
        - Empty strings ""
        - None/null
        - "None" as string
        
        Args:
            value: Input value to clean
        
        Returns:
            None if value represents missing data, otherwise original value
        """
        # Check if value is already None
        if value is None:
            self.cleaning_stats['null_values_handled'] += 1
            return None
        
        # Convert value to string for comparison
        if isinstance(value, str):
            # Strip whitespace and convert to uppercase for comparison
            cleaned = value.strip().upper()
            
            # List of strings that represent "Not Available"
            na_markers = ['N/A', 'NA', 'NONE', '', 'NULL', 'UNKNOWN']
            
            if cleaned in na_markers:
                self.cleaning_stats['null_values_handled'] += 1
                return None
        
        return value
    
    def clean_date(self, date_str: Any) -> str:
        """
        Normalize dates to YYYY-MM-DD format.
        
        Input formats handled:
        - "01 Jan 2020"
        - "2020-01-01"
        - "Jan 1, 2020"
        - "1/1/2020"
        - "2020"
        
        Args:
            date_str: Date string in various formats
        
        Returns:
            Normalized date string in YYYY-MM-DD format, or None if invalid
        """
        # Handle None and N/A values
        date_str = self.clean_na_values(date_str)
        if date_str is None:
            return None
        
        # Convert to string if not already
        date_str = str(date_str).strip()
        
        # List of date formats to try (in order of likelihood)
        date_formats = [
            '%d %b %Y',      # "01 Jan 2020"
            '%Y-%m-%d',      # "2020-01-01"
            '%b %d, %Y',     # "Jan 1, 2020"
            '%m/%d/%Y',      # "1/1/2020"
            '%Y/%m/%d',      # "2020/1/1"
            '%d-%m-%Y',      # "01-01-2020"
            '%Y',            # "2020" (year only)
        ]
        
        # Try each format
        for fmt in date_formats:
            try:
                # Parse date string
                date_obj = datetime.strptime(date_str, fmt)
                # Return in standardized format
                self.cleaning_stats['fields_cleaned']['dates'] += 1
                return date_obj.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        # If no format matches, try to extract just the year
        year_match = re.search(r'\b(19|20)\d{2}\b', date_str)
        if year_match:
            year = year_match.group()
            self.cleaning_stats['fields_cleaned']['dates'] += 1
            return f"{year}-01-01"  # Default to January 1st
        
        # If all parsing attempts fail, return None
        return None
    
    def clean_revenue(self, revenue_str: Any) -> float:
        """
        Clean and normalize revenue/budget values.
        
        Handles:
        - Currency symbols ($)
        - Thousands separators (commas)
        - String to numeric conversion
        - "N/A" values
        
        Examples:
        - "$123,456,789" → 123456789.0
        - "N/A" → None
        - "$50M" → 50000000.0 (if M suffix present)
        
        Args:
            revenue_str: Revenue string with currency symbols
        
        Returns:
            Float value of revenue, or None if not available
        """
        # Handle None and N/A values
        revenue_str = self.clean_na_values(revenue_str)
        if revenue_str is None:
            return None
        
        # Convert to string
        revenue_str = str(revenue_str).strip()
        
        # Remove currency symbols ($, €, £, etc.)
        revenue_str = re.sub(r'[^\d.,MmKkBb]', '', revenue_str)
        
        # Handle empty string after symbol removal
        if not revenue_str:
            return None
        
        try:
            # Handle million/billion suffixes
            multiplier = 1
            
            # Check for million (M)
            if 'M' in revenue_str.upper():
                multiplier = 1_000_000
                revenue_str = revenue_str.upper().replace('M', '')
            
            # Check for thousand (K)
            elif 'K' in revenue_str.upper():
                multiplier = 1_000
                revenue_str = revenue_str.upper().replace('K', '')
            
            # Check for billion (B)
            elif 'B' in revenue_str.upper():
                multiplier = 1_000_000_000
                revenue_str = revenue_str.upper().replace('B', '')
            
            # Remove remaining commas
            revenue_str = revenue_str.replace(',', '')
            
            # Convert to float and apply multiplier
            value = float(revenue_str) * multiplier
            
            self.cleaning_stats['fields_cleaned']['revenue'] += 1
            return value
            
        except (ValueError, AttributeError):
            # If conversion fails, return None
            return None
    
    def clean_runtime(self, runtime_str: Any) -> int:
        """
        Extract numeric runtime value in minutes.
        
        Handles formats:
        - "142 min" → 142
        - "2h 22min" → 142
        - "N/A" → None
        
        Args:
            runtime_str: Runtime string with units
        
        Returns:
            Integer runtime in minutes, or None if not available
        """
        # Handle None and N/A values
        runtime_str = self.clean_na_values(runtime_str)
        if runtime_str is None:
            return None
        
        runtime_str = str(runtime_str).strip()
        
        # Try to extract hours and minutes
        # Pattern: "2h 22min" or "2 h 22 min"
        hours_match = re.search(r'(\d+)\s*h', runtime_str, re.IGNORECASE)
        minutes_match = re.search(r'(\d+)\s*m', runtime_str, re.IGNORECASE)
        
        total_minutes = 0
        
        if hours_match:
            hours = int(hours_match.group(1))
            total_minutes += hours * 60
        
        if minutes_match:
            minutes = int(minutes_match.group(1))
            total_minutes += minutes
        
        if total_minutes > 0:
            self.cleaning_stats['fields_cleaned']['runtime'] += 1
            return total_minutes
        
        # If no hours/minutes pattern, try to extract just a number
        # Pattern: "142" or "142 min"
        number_match = re.search(r'(\d+)', runtime_str)
        if number_match:
            self.cleaning_stats['fields_cleaned']['runtime'] += 1
            return int(number_match.group(1))
        
        return None
    
    def clean_genres(self, genres: Any) -> List[str]:
        """
        Normalize genre data into a clean list.
        
        Handles:
        - Comma-separated strings: "Action, Drama" → ["Action", "Drama"]
        - Already list format: ["Action", "Drama"] → ["Action", "Drama"]
        - Single strings: "Action" → ["Action"]
        - "N/A" → None
        
        Args:
            genres: Genre data in various formats
        
        Returns:
            List of genre strings, or None if not available
        """
        # Handle None and N/A values
        genres = self.clean_na_values(genres)
        if genres is None:
            return None
        
        # If already a list, clean each element
        if isinstance(genres, list):
            # Filter out None and empty strings
            cleaned_genres = [
                g.strip() 
                for g in genres 
                if g and isinstance(g, str) and g.strip()
            ]
            
            if cleaned_genres:
                self.cleaning_stats['fields_cleaned']['genres'] += 1
                return cleaned_genres
            return None
        
        # If string, split by comma
        if isinstance(genres, str):
            genre_list = [g.strip() for g in genres.split(',')]
            # Filter out empty strings
            genre_list = [g for g in genre_list if g]
            
            if genre_list:
                self.cleaning_stats['fields_cleaned']['genres'] += 1
                return genre_list
        
        return None
    
    def clean_rating(self, rating: Any) -> float:
        """
        Clean and normalize rating values.
        
        Handles:
        - String to float conversion
        - "N/A" values
        - Validation (ratings should be 0-10 for IMDb scale)
        
        Args:
            rating: Rating value as string or number
        
        Returns:
            Float rating value, or None if invalid
        """
        # Handle None and N/A values
        rating = self.clean_na_values(rating)
        if rating is None:
            return None
        
        try:
            # Convert to float
            rating_value = float(rating)
            
            # Validate range (IMDb ratings are 0-10)
            # TMDb ratings are also 0-10
            if 0 <= rating_value <= 10:
                self.cleaning_stats['fields_cleaned']['ratings'] += 1
                return rating_value
            else:
                # Invalid rating range
                return None
                
        except (ValueError, TypeError):
            return None
    
    def clean_number_string(self, number_str: Any) -> int:
        """
        Clean numeric strings (e.g., vote counts, year).
        
        Handles:
        - Comma separators: "1,234,567" → 1234567
        - "N/A" → None
        
        Args:
            number_str: Number as string with possible formatting
        
        Returns:
            Integer value, or None if invalid
        """
        # Handle None and N/A values
        number_str = self.clean_na_values(number_str)
        if number_str is None:
            return None
        
        try:
            # Remove commas and convert to int
            clean_num = str(number_str).replace(',', '').strip()
            return int(clean_num)
        except (ValueError, AttributeError):
            return None
    
    def clean_movie_record(self, movie: Dict) -> Dict:
        """
        Clean all fields in a single movie record.
        
        This function applies appropriate cleaning to each field type.
        
        Args:
            movie: Raw movie dictionary
        
        Returns:
            Cleaned movie dictionary
        """
        cleaned = {}
        
        # === Identifiers (no cleaning needed) ===
        cleaned['imdb_id'] = movie.get('imdb_id')
        cleaned['tmdb_id'] = movie.get('tmdb_id')
        
        # === Basic Information ===
        cleaned['title'] = self.clean_na_values(movie.get('title'))
        cleaned['year'] = self.clean_number_string(movie.get('year'))
        cleaned['rated'] = self.clean_na_values(movie.get('rated'))
        
        # === Dates ===
        cleaned['released'] = self.clean_date(movie.get('released'))
        
        # === Runtime ===
        cleaned['runtime'] = self.clean_runtime(movie.get('runtime'))
        
        # === People ===
        cleaned['director'] = self.clean_na_values(movie.get('director'))
        cleaned['writer'] = self.clean_na_values(movie.get('writer'))
        cleaned['actors'] = self.clean_na_values(movie.get('actors'))
        
        # === Text Fields ===
        cleaned['plot'] = self.clean_na_values(movie.get('plot'))
        cleaned['language'] = self.clean_na_values(movie.get('language'))
        cleaned['country'] = self.clean_na_values(movie.get('country'))
        cleaned['awards'] = self.clean_na_values(movie.get('awards'))
        cleaned['tagline'] = self.clean_na_values(movie.get('tagline'))
        
        # === Genres ===
        cleaned['genres'] = self.clean_genres(movie.get('genres'))
        
        # === Ratings ===
        ratings = movie.get('ratings', {})
        if isinstance(ratings, dict):
            cleaned['imdb_rating'] = self.clean_rating(ratings.get('imdb_rating'))
            cleaned['imdb_votes'] = self.clean_number_string(ratings.get('imdb_votes'))
            cleaned['tmdb_rating'] = self.clean_rating(ratings.get('tmdb_rating'))
            cleaned['tmdb_vote_count'] = self.clean_number_string(ratings.get('tmdb_vote_count'))
            cleaned['rotten_tomatoes'] = self.clean_na_values(ratings.get('rotten_tomatoes'))
        
        # === Financial Data ===
        cleaned['box_office'] = self.clean_revenue(movie.get('box_office'))
        cleaned['budget'] = self.clean_revenue(movie.get('budget'))
        cleaned['revenue'] = self.clean_revenue(movie.get('revenue'))
        
        # === Additional Fields ===
        cleaned['metascore'] = self.clean_number_string(movie.get('metascore'))
        cleaned['type'] = movie.get('type')
        cleaned['tmdb_popularity'] = movie.get('tmdb_popularity')
        cleaned['poster_path'] = self.clean_na_values(movie.get('poster_path'))
        cleaned['backdrop_path'] = self.clean_na_values(movie.get('backdrop_path'))
        cleaned['original_language'] = self.clean_na_values(movie.get('original_language'))
        cleaned['production_companies'] = movie.get('production_companies')
        
        # === Metadata ===
        cleaned['data_sources'] = movie.get('data_sources')
        cleaned['merged_at'] = movie.get('merged_at')
        
        return cleaned
    
    def remove_duplicates(self, movies: List[Dict]) -> List[Dict]:
        """
        Remove duplicate movies based on IMDb ID.
        
        If multiple entries have the same IMDb ID, keep the first one.
        
        Args:
            movies: List of movie dictionaries
        
        Returns:
            List with duplicates removed
        """
        seen_ids = set()
        unique_movies = []
        duplicates = 0
        
        for movie in movies:
            imdb_id = movie.get('imdb_id')
            
            # If no IMDb ID, keep the movie (can't determine if duplicate)
            if not imdb_id:
                unique_movies.append(movie)
                continue
            
            # Check if we've seen this IMDb ID before
            if imdb_id not in seen_ids:
                seen_ids.add(imdb_id)
                unique_movies.append(movie)
            else:
                duplicates += 1
        
        self.cleaning_stats['duplicates_removed'] = duplicates
        print(f"Removed {duplicates} duplicate movies")
        
        return unique_movies
    
    def clean_dataset(self, input_filepath: str) -> pd.DataFrame:
        """
        Clean entire dataset from merged JSON file.
        
        Process:
        1. Load merged data
        2. Remove duplicates
        3. Clean each movie record
        4. Convert to pandas DataFrame
        5. Sort by title for better organization
        
        Args:
            input_filepath: Path to merged data JSON file
        
        Returns:
            Cleaned pandas DataFrame
        """
        print(f"\n{'='*60}")
        print("Starting data cleaning process")
        print(f"{'='*60}\n")
        
        # Load merged data
        print(f"Loading data from {input_filepath}...")
        with open(input_filepath, 'r', encoding='utf-8') as f:
            movies = json.load(f)
        
        self.cleaning_stats['total_records'] = len(movies)
        print(f"✓ Loaded {len(movies)} movies")
        
        # Remove duplicates
        print("\nRemoving duplicates...")
        movies = self.remove_duplicates(movies)
        print(f"✓ {len(movies)} unique movies remain")
        
        # Clean each movie
        print("\nCleaning movie records...")
        cleaned_movies = []
        
        for idx, movie in enumerate(movies, 1):
            if idx % 50 == 0:
                print(f"Progress: {idx}/{len(movies)} movies cleaned")
            
            cleaned_movie = self.clean_movie_record(movie)
            cleaned_movies.append(cleaned_movie)
        
        print(f"✓ Cleaned all {len(cleaned_movies)} movies")
        
        # Convert to DataFrame for easier manipulation
        print("\nConverting to DataFrame...")
        df = pd.DataFrame(cleaned_movies)
        
        # Sort by title for better organization
        if 'title' in df.columns:
            df = df.sort_values('title').reset_index(drop=True)
        
        print(f"✓ DataFrame created with {len(df)} rows and {len(df.columns)} columns")
        
        return df
    
    def save_cleaned_data(
        self, 
        df: pd.DataFrame, 
        csv_path: str = 'data/processed/cleaned_data.csv',
        json_path: str = 'data/processed/cleaned_data.json'
    ):
        """
        Save cleaned data in both CSV and JSON formats.
        
        CSV is better for data analysis and spreadsheet usage.
        JSON preserves complex structures like nested lists.
        
        Args:
            df: Cleaned DataFrame
            csv_path: Path to save CSV file
            json_path: Path to save JSON file
        """
        # Create directory if needed
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        
        # Save as CSV
        df.to_csv(csv_path, index=False, encoding='utf-8')
        print(f"\n✓ Cleaned data saved to CSV: {csv_path}")
        
        # Save as JSON (preserves structure better)
        df.to_json(json_path, orient='records', indent=2)
        print(f"✓ Cleaned data saved to JSON: {json_path}")
    
    def print_statistics(self):
        """Print detailed cleaning statistics."""
        print(f"\n{'='*60}")
        print("CLEANING STATISTICS")
        print(f"{'='*60}")
        print(f"Total records processed:    {self.cleaning_stats['total_records']}")
        print(f"Duplicates removed:         {self.cleaning_stats['duplicates_removed']}")
        print(f"Null values handled:        {self.cleaning_stats['null_values_handled']}")
        print(f"\nFields cleaned:")
        print(f"  - Dates:                  {self.cleaning_stats['fields_cleaned']['dates']}")
        print(f"  - Revenue/Budget:         {self.cleaning_stats['fields_cleaned']['revenue']}")
        print(f"  - Runtime:                {self.cleaning_stats['fields_cleaned']['runtime']}")
        print(f"  - Genres:                 {self.cleaning_stats['fields_cleaned']['genres']}")
        print(f"  - Ratings:                {self.cleaning_stats['fields_cleaned']['ratings']}")
        print(f"{'='*60}\n")


def main():
    """
    Main function to run the data cleaner.
    
    This should be run AFTER data_merger.py has been executed.
    """
    try:
        # Initialize cleaner
        print("Initializing Data Cleaner...")
        cleaner = DataCleaner()
        
        # Clean the dataset
        df = cleaner.clean_dataset('data/processed/merged_data.json')
        
        # Save cleaned data
        cleaner.save_cleaned_data(df)
        
        # Print statistics
        cleaner.print_statistics()
        
        print("✓ Data cleaning completed successfully!")
        print("You can find the cleaned data at:")
        print("  - data/processed/cleaned_data.csv")
        print("  - data/processed/cleaned_data.json")
        
    except FileNotFoundError as e:
        print(f"\n✗ Error: {e}")
        print("Please ensure you have run data_merger.py first!")
        
    except Exception as e:
        print(f"\n✗ Unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()


# Entry point for running this script directly
if __name__ == "__main__":
    main()
