"""
TMDb API Data Collector

This module collects supplementary movie data from TMDb (The Movie Database) API.
TMDb provides additional information not available in OMDb, such as:
- Production budget
- More detailed revenue information
- User ratings and vote counts
- Poster and backdrop images

Author: Week 1 Assignment
Date: January 2026
"""

import os
import json
import time
import requests
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class TMDbCollector:
    """
    Collector class for gathering supplementary movie data from TMDb API.
    
    Features:
    - Matches movies using IMDb ID for accurate cross-referencing
    - Retrieves additional financial and rating data
    - Implements error handling and rate limiting
    - Maintains data provenance (which fields come from TMDb)
    """
    
    def __init__(self):
        """
        Initialize the TMDb collector with API credentials and configuration.
        
        Raises:
            ValueError: If TMDB_API_KEY is not found in environment variables
        """
        # Get API key from environment variables
        self.api_key = os.getenv('TMDB_API_KEY')
        if not self.api_key:
            raise ValueError(
                "TMDB_API_KEY not found in environment variables. "
                "Please add it to your .env file."
            )
        
        # TMDb API v3 base URL
        self.base_url = "https://api.themoviedb.org/3"
        
        # Request timeout in seconds
        self.timeout = int(os.getenv('REQUEST_TIMEOUT', 10))
        
        # Rate limiting configuration
        self.max_requests_per_second = 10  # TMDb has generous limits
        self.last_request_time = 0
        
        # Retry configuration
        self.max_retries = 3
        self.initial_backoff = 1
        
        # Storage for collected data
        self.movies_data = []
    
    def _rate_limit(self):
        """
        Implement rate limiting to avoid overwhelming the API.
        TMDb has more generous limits than OMDb, but we still respect them.
        """
        min_interval = 1.0 / self.max_requests_per_second
        elapsed = time.time() - self.last_request_time
        
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        
        self.last_request_time = time.time()
    
    def _make_request(
        self, 
        endpoint: str, 
        params: Optional[Dict] = None, 
        retry_count: int = 0
    ) -> Optional[Dict]:
        """
        Make an API request with error handling and retry logic.
        
        Args:
            endpoint: API endpoint path (e.g., '/find/{external_id}')
            params: Optional query parameters
            retry_count: Current retry attempt number
        
        Returns:
            Dictionary containing the API response, or None if request failed
        """
        self._rate_limit()
        
        # Initialize params if not provided
        if params is None:
            params = {}
        
        # Add API key to all requests
        params['api_key'] = self.api_key
        
        # Construct full URL
        url = f"{self.base_url}{endpoint}"
        
        try:
            # Make HTTP GET request
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            # Parse JSON response
            data = response.json()
            return data
            
        except requests.exceptions.Timeout:
            print(f"Request timeout after {self.timeout} seconds")
            return self._retry_request(endpoint, params, retry_count, "timeout")
            
        except requests.exceptions.ConnectionError:
            print("Connection error occurred")
            return self._retry_request(endpoint, params, retry_count, "connection error")
            
        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error: {e}")
            
            # Check for specific HTTP status codes
            if response.status_code == 404:
                print("Movie not found in TMDb")
                return None
            elif response.status_code == 401:
                print("Invalid API key")
                return None
            
            return self._retry_request(endpoint, params, retry_count, "HTTP error")
            
        except requests.exceptions.RequestException as e:
            print(f"Request error: {e}")
            return self._retry_request(endpoint, params, retry_count, "request error")
            
        except json.JSONDecodeError:
            print("Failed to parse JSON response")
            return None
    
    def _retry_request(
        self, 
        endpoint: str, 
        params: Optional[Dict], 
        retry_count: int, 
        error_type: str
    ) -> Optional[Dict]:
        """
        Retry failed requests using exponential backoff.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            retry_count: Current retry attempt
            error_type: Type of error that triggered retry
        
        Returns:
            API response if retry succeeds, None otherwise
        """
        if retry_count >= self.max_retries:
            print(f"Max retries ({self.max_retries}) exceeded for {error_type}")
            return None
        
        wait_time = self.initial_backoff * (2 ** retry_count)
        print(f"Retrying in {wait_time} seconds (attempt {retry_count + 1}/{self.max_retries})...")
        time.sleep(wait_time)
        
        return self._make_request(endpoint, params, retry_count + 1)
    
    def find_movie_by_imdb_id(self, imdb_id: str) -> Optional[Dict]:
        """
        Find a movie in TMDb database using its IMDb ID.
        
        This is the preferred method for matching movies across databases
        as IMDb IDs are unique and consistent.
        
        Args:
            imdb_id: IMDb movie identifier (e.g., 'tt0111161')
        
        Returns:
            Dictionary containing TMDb movie data, or None if not found
        """
        print(f"Finding TMDb data for IMDb ID: {imdb_id}")
        
        # Use TMDb's /find endpoint which supports external IDs
        endpoint = f"/find/{imdb_id}"
        params = {
            'external_source': 'imdb_id'  # Specify we're using IMDb ID
        }
        
        result = self._make_request(endpoint, params)
        
        if not result:
            return None
        
        # TMDb returns results in 'movie_results' array
        movie_results = result.get('movie_results', [])
        
        if not movie_results:
            print(f"No TMDb data found for {imdb_id}")
            return None
        
        # Get the first result (should be the only one for exact IMDb ID match)
        movie = movie_results[0]
        tmdb_id = movie.get('id')
        
        # Fetch detailed movie information using TMDb's internal ID
        return self.get_movie_details(tmdb_id)
    
    def get_movie_details(self, tmdb_id: int) -> Optional[Dict]:
        """
        Get detailed movie information from TMDb using its internal ID.
        
        This provides comprehensive information including:
        - Budget and revenue
        - Production companies
        - Genres (TMDb format)
        - Vote average and count
        - Poster and backdrop paths
        
        Args:
            tmdb_id: TMDb's internal movie ID
        
        Returns:
            Dictionary containing detailed movie information
        """
        endpoint = f"/movie/{tmdb_id}"
        
        # Request additional data with the append_to_response parameter
        params = {
            'append_to_response': 'credits'  # Include cast and crew information
        }
        
        return self._make_request(endpoint, params)
    
    def collect_from_omdb_data(self, omdb_filepath: str) -> List[Dict]:
        """
        Collect TMDb data for movies already collected from OMDb.
        
        This function:
        1. Reads the OMDb responses JSON file
        2. Extracts IMDb IDs from each movie
        3. Fetches corresponding TMDb data
        4. Stores and returns the enriched data
        
        Args:
            omdb_filepath: Path to the OMDb responses JSON file
        
        Returns:
            List of dictionaries containing TMDb movie data
        """
        print(f"\n{'='*60}")
        print("Starting TMDb data collection based on OMDb movies")
        print(f"{'='*60}\n")
        
        # Read OMDb data
        try:
            with open(omdb_filepath, 'r', encoding='utf-8') as f:
                omdb_movies = json.load(f)
        except FileNotFoundError:
            print(f"Error: OMDb data file not found at {omdb_filepath}")
            print("Please run omdb_collector.py first!")
            return []
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in {omdb_filepath}")
            return []
        
        print(f"Found {len(omdb_movies)} movies in OMDb data")
        
        # Collect TMDb data for each movie
        successful_count = 0
        failed_count = 0
        
        for idx, omdb_movie in enumerate(omdb_movies, 1):
            # Extract IMDb ID from OMDb data
            imdb_id = omdb_movie.get('imdbID')
            
            if not imdb_id:
                print(f"⚠ Skipping movie without IMDb ID: {omdb_movie.get('Title', 'Unknown')}")
                failed_count += 1
                continue
            
            print(f"\nProgress: {idx}/{len(omdb_movies)}")
            
            # Fetch TMDb data
            tmdb_data = self.find_movie_by_imdb_id(imdb_id)
            
            if tmdb_data:
                # Add IMDb ID to TMDb data for easier merging later
                tmdb_data['imdb_id_from_omdb'] = imdb_id
                tmdb_data['omdb_title'] = omdb_movie.get('Title')
                
                self.movies_data.append(tmdb_data)
                successful_count += 1
                print(f"✓ Successfully collected TMDb data for: {omdb_movie.get('Title')}")
            else:
                failed_count += 1
                print(f"✗ Failed to collect TMDb data for: {omdb_movie.get('Title')} ({imdb_id})")
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"TMDb Collection Complete!")
        print(f"Successfully collected: {successful_count} movies")
        print(f"Failed: {failed_count} movies")
        print(f"{'='*60}\n")
        
        return self.movies_data
    
    def save_raw_responses(self, filepath: str = 'data/raw/tmdb_responses.json'):
        """
        Save raw TMDb API responses to JSON file.
        
        Args:
            filepath: Path where JSON file should be saved
        """
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Write data to JSON file with pretty formatting
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(
                self.movies_data, 
                f, 
                indent=2,
                ensure_ascii=False
            )
        
        print(f"Raw TMDb responses saved to: {filepath}")
        print(f"Total movies saved: {len(self.movies_data)}")


def main():
    """
    Main function to run the TMDb collector.
    
    This function should be run AFTER omdb_collector.py has been executed,
    as it reads the OMDb data to get IMDb IDs for matching.
    """
    try:
        # Initialize collector
        print("Initializing TMDb Collector...")
        collector = TMDbCollector()
        
        # Path to OMDb data (from previous collection)
        omdb_filepath = 'data/raw/omdb_responses.json'
        
        # Collect TMDb data based on OMDb movies
        movies = collector.collect_from_omdb_data(omdb_filepath)
        
        # Save raw responses
        collector.save_raw_responses()
        
        print("\n✓ TMDb data collection completed successfully!")
        print(f"You can find the raw data at: data/raw/tmdb_responses.json")
        
    except ValueError as e:
        # Handle missing API key error
        print(f"\n✗ Configuration Error: {e}")
        print("Please ensure you have added TMDB_API_KEY to your .env file")
        
    except Exception as e:
        # Handle any other unexpected errors
        print(f"\n✗ Unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()


# Entry point for running this script directly
if __name__ == "__main__":
    main()
