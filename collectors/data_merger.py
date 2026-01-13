"""
Data Merger Module

This module intelligently merges movie data from multiple sources (OM Db and TMDb).
It handles:
- Matching movies using IMDb ID as the primary key
- Resolving conflicts between data sources
- Maintaining data provenance (tracking which field came from which source)
- Enriching OMDb data with additional TMDb information

Author: Week 1 Assignment
Date: January 2026
"""

import os
import json
from typing import Dict, List, Optional
from datetime import datetime


class DataMerger:
    """
    Intelligent data merger for combining movie information from multiple APIs.
    
    Merging Strategy:
    - Use IMDb ID as the primary key for matching
    - Prefer OMDb for basic info (rating, plot, actors)
    - Prefer TMDb for financial data (budget, revenue)
    - Keep both sources' genre lists
    - Document data provenance for each field
    """
    
    def __init__(self):
        """Initialize the data merger."""
        self.merged_data = []
        self.merge_statistics = {
            'total_omdb': 0,
            'total_tmdb': 0,
            'successfully_merged': 0,
            'omdb_only': 0,
            'conflicts_resolved': 0
        }
    
    def load_omdb_data(self, filepath: str = 'data/raw/omdb_responses.json') -> List[Dict]:
        """
        Load OMDb data from JSON file.
        
        Args:
            filepath: Path to OMDb responses file
        
        Returns:
            List of OMDb movie dictionaries
        
        Raises:
            FileNotFoundError: If file doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        print(f"Loading OMDb data from {filepath}...")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.merge_statistics['total_omdb'] = len(data)
        print(f"✓ Loaded {len(data)} movies from OMDb")
        
        return data
    
    def load_tmdb_data(self, filepath: str = 'data/raw/tmdb_responses.json') -> List[Dict]:
        """
        Load TMDb data from JSON file.
        
        Args:
            filepath: Path to TMDb responses file
        
        Returns:
            List of TMDb movie dictionaries
        
        Raises:
            FileNotFoundError: If file doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        print(f"Loading TMDb data from {filepath}...")
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.merge_statistics['total_tmdb'] = len(data)
            print(f"✓ Loaded {len(data)} movies from TMDb")
            
            return data
            
        except FileNotFoundError:
            print(f"⚠ Warning: TMDb data not found at {filepath}")
            print("  Proceeding with OMDb data only")
            return []
    
    def create_tmdb_lookup(self, tmdb_data: List[Dict]) -> Dict[str, Dict]:
        """
        Create a lookup dictionary for TMDb data using IMDb ID as key.
        
        This enables O(1) lookup time when merging, rather than O(n) for each movie.
        
        Args:
            tmdb_data: List of TMDb movie dictionaries
        
        Returns:
            Dictionary mapping IMDb ID to TMDb movie data
        """
        print("Creating TMDb lookup index...")
        
        lookup = {}
        
        for movie in tmdb_data:
            # Try to get IMDb ID from various possible fields
            imdb_id = (
                movie.get('imdb_id') or 
                movie.get('imdb_id_from_omdb') or
                None
            )
            
            if imdb_id:
                lookup[imdb_id] = movie
        
        print(f"✓ Indexed {len(lookup)} TMDb movies by IMDb ID")
        
        return lookup
    
    def merge_single_movie(self, omdb_movie: Dict, tmdb_movie: Optional[Dict]) -> Dict:
        """
        Merge data for a single movie from OMDb and TMDb sources.
        
        Conflict Resolution Strategy:
        - Title, Year, Director: Prefer OMDb (more accurate English titles)
        - Plot: Prefer OMDb (more detailed)
        - Budget, Revenue: Use TMDb (only source with this data)
        - Genres: Combine both sources
        - Ratings: Keep both OMDb (IMDb rating) and TMDb (user rating)
        
        Args:
            omdb_movie: Movie data from OMDb
            tmdb_movie: Movie data from TMDb (can be None if not found)
        
        Returns:
            Merged movie dictionary with enriched data
        """
        # Start with base data structure
        merged = {
            # Data provenance tracking
            'data_sources': {
                'omdb': True,
                'tmdb': tmdb_movie is not None
            },
            'merged_at': datetime.now().isoformat()
        }
        
        # === Primary Identifiers ===
        # IMDb ID is the primary key for matching across sources
        merged['imdb_id'] = omdb_movie.get('imdbID')
        
        # Add TMDb ID if available (useful for future lookups)
        if tmdb_movie:
            merged['tmdb_id'] = tmdb_movie.get('id')
        
        # === Basic Information (prefer OMDb) ===
        merged['title'] = omdb_movie.get('Title')
        merged['year'] = omdb_movie.get('Year')
        merged['rated'] = omdb_movie.get('Rated')  # MPAA rating (PG, R, etc.)
        merged['released'] = omdb_movie.get('Released')
        merged['runtime'] = omdb_movie.get('Runtime')
        merged['director'] = omdb_movie.get('Director')
        merged['writer'] = omdb_movie.get('Writer')
        merged['actors'] = omdb_movie.get('Actors')
        merged['plot'] = omdb_movie.get('Plot')
        merged['language'] = omdb_movie.get('Language')
        merged['country'] = omdb_movie.get('Country')
        merged['awards'] = omdb_movie.get('Awards')
        
        # === Genres (combine both sources for richness) ===
        genres = []
        
        # OMDb genres (comma-separated string)
        omdb_genres = omdb_movie.get('Genre', '')
        if omdb_genres and omdb_genres != 'N/A':
            genres.extend([g.strip() for g in omdb_genres.split(',')])
        
        # TMDb genres (list of genre objects)
        if tmdb_movie:
            tmdb_genres = tmdb_movie.get('genres', [])
            for genre in tmdb_genres:
                genre_name = genre.get('name')
                if genre_name and genre_name not in genres:
                    genres.append(genre_name)
        
        merged['genres'] = genres if genres else None
        
        # === Ratings (keep both sources) ===
        merged['ratings'] = {
            'imdb_rating': omdb_movie.get('imdbRating'),
            'imdb_votes': omdb_movie.get('imdbVotes')
        }
        
        # Add TMDb ratings if available
        if tmdb_movie:
            merged['ratings']['tmdb_rating'] = tmdb_movie.get('vote_average')
            merged['ratings']['tmdb_vote_count'] = tmdb_movie.get('vote_count')
        
        # Also extract Rotten Tomatoes from OMDb if present
        omdb_ratings = omdb_movie.get('Ratings', [])
        for rating in omdb_ratings:
            if rating.get('Source') == 'Rotten Tomatoes':
                merged['ratings']['rotten_tomatoes'] = rating.get('Value')
        
        # === Financial Data (TMDb only) ===
        merged['box_office'] = omdb_movie.get('BoxOffice')  # OMDb domestic box office
        
        if tmdb_movie:
            # TMDb has more detailed financial data
            merged['budget'] = tmdb_movie.get('budget')
            merged['revenue'] = tmdb_movie.get('revenue')  # Worldwide revenue
            
            # If OMDb has BoxOffice but TMDb doesn't have revenue, resolve conflict
            if merged['box_office'] and merged['box_office'] != 'N/A' and not merged['revenue']:
                self.merge_statistics['conflicts_resolved'] += 1
        
        # === Additional TMDb Data ===
        if tmdb_movie:
            merged['tmdb_popularity'] = tmdb_movie.get('popularity')
            merged['tagline'] = tmdb_movie.get('tagline')
            merged['poster_path'] = tmdb_movie.get('poster_path')
            merged['backdrop_path'] = tmdb_movie.get('backdrop_path')
            merged['original_language'] = tmdb_movie.get('original_language')
            merged['production_companies'] = [
                company.get('name') 
                for company in tmdb_movie.get('production_companies', [])
            ]
        
        # === Additional OMDb Data ===
        merged['metascore'] = omdb_movie.get('Metascore')
        merged['type'] = omdb_movie.get('Type')  # Should be 'movie'
        merged['dvd'] = omdb_movie.get('DVD')
        merged['production'] = omdb_movie.get('Production')
        merged['website'] = omdb_movie.get('Website')
        
        return merged
    
    def merge_datasets(
        self, 
        omdb_data: List[Dict], 
        tmdb_data: List[Dict]
    ) -> List[Dict]:
        """
        Merge complete OMDb and TMDb datasets.
        
        Process:
        1. Create TMDb lookup index for fast matching
        2. Iterate through OMDb movies
        3. Find matching TMDb data by IMDb ID
        4. Merge individual movies
        5. Track statistics
        
        Args:
            omdb_data: List of OMDb movie dictionaries
            tmdb_data: List of TMDb movie dictionaries
        
        Returns:
            List of merged movie dictionaries
        """
        print(f"\n{'='*60}")
        print("Starting data merge process")
        print(f"{'='*60}\n")
        
        # Create TMDb lookup for efficient matching
        tmdb_lookup = self.create_tmdb_lookup(tmdb_data)
        
        # Merge each OMDb movie with its TMDb counterpart
        for idx, omdb_movie in enumerate(omdb_data, 1):
            if idx % 50 == 0:  # Progress update every 50 movies
                print(f"Progress: {idx}/{len(omdb_data)} movies merged")
            
            # Get IMDb ID for matching
            imdb_id = omdb_movie.get('imdbID')
            
            # Find corresponding TMDb data
            tmdb_movie = tmdb_lookup.get(imdb_id) if imdb_id else None
            
            # Merge the movie data
            merged_movie = self.merge_single_movie(omdb_movie, tmdb_movie)
            self.merged_data.append(merged_movie)
            
            # Update statistics
            if tmdb_movie:
                self.merge_statistics['successfully_merged'] += 1
            else:
                self.merge_statistics['omdb_only'] += 1
        
        print(f"\n✓ Merged {len(self.merged_data)} movies")
        
        return self.merged_data
    
    def save_merged_data(self, filepath: str = 'data/processed/merged_data.json'):
        """
        Save merged data to JSON file.
        
        Args:
            filepath: Path where merged data should be saved
        """
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Write merged data to JSON
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(
                self.merged_data, 
                f, 
                indent=2,
                ensure_ascii=False
            )
        
        print(f"\n✓ Merged data saved to: {filepath}")
    
    def print_statistics(self):
        """
        Print detailed merge statistics.
        
        This helps understand:
        - How many movies were successfully merged
        - How many only had OMDb data
        - Data quality and completeness
        """
        print(f"\n{'='*60}")
        print("MERGE STATISTICS")
        print(f"{'='*60}")
        print(f"Total OMDb movies:        {self.merge_statistics['total_omdb']}")
        print(f"Total TMDb movies:        {self.merge_statistics['total_tmdb']}")
        print(f"Successfully merged:      {self.merge_statistics['successfully_merged']}")
        print(f"OMDb only (no TMDb):      {self.merge_statistics['omdb_only']}")
        print(f"Conflicts resolved:       {self.merge_statistics['conflicts_resolved']}")
        
        # Calculate merge success rate
        if self.merge_statistics['total_omdb'] > 0:
            merge_rate = (
                self.merge_statistics['successfully_merged'] / 
                self.merge_statistics['total_omdb'] * 100
            )
            print(f"Merge success rate:       {merge_rate:.1f}%")
        
        print(f"{'='*60}\n")


def main():
    """
    Main function to run the data merger.
    
    This should be run AFTER both omdb_collector.py and tmdb_collector.py
    have been executed.
    """
    try:
        # Initialize merger
        print("Initializing Data Merger...")
        merger = DataMerger()
        
        # Load data from both sources
        omdb_data = merger.load_omdb_data()
        tmdb_data = merger.load_tmdb_data()
        
        # Merge datasets
        merged_data = merger.merge_datasets(omdb_data, tmdb_data)
        
        # Save merged data
        merger.save_merged_data()
        
        # Print statistics
        merger.print_statistics()
        
        print("✓ Data merge completed successfully!")
        print("You can find the merged data at: data/processed/merged_data.json")
        
    except FileNotFoundError as e:
        print(f"\n✗ Error: {e}")
        print("Please ensure you have run omdb_collector.py first!")
        
    except Exception as e:
        print(f"\n✗ Unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()


# Entry point for running this script directly
if __name__ == "__main__":
    main()
