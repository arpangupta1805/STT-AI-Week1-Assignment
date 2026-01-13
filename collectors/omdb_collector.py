import os
import json
import time
import requests
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class OMDbCollector:
    def __init__(self):
        """
        Raise ValueError: If OMDB_API_KEY is not found in environment variables
        """
        self.api_key = os.getenv('OMDB_API_KEY')
        if not self.api_key:
            raise ValueError(
                "OMDB_API_KEY not found in environment variables. "
                "Please add it to your .env file."
            )
        
        self.base_url = "http://www.omdbapi.com/"
        
        self.timeout = int(os.getenv('REQUEST_TIMEOUT', 10)) # Fetch timeout from the env else by default 10
        
        self.max_requests_per_second = 5
        self.last_request_time = 0
        
        self.max_retries = 3
        self.initial_backoff = 1 
        
        self.movies_data = []
        self.failed_movies_ids = []
    
    def _rate_limit(self):
        min_interval = 1.0 / self.max_requests_per_second
        
        # Calculate time since last request
        elapsed = time.time() - self.last_request_time
        
        # If we're making requests too fast, sleep for the remaining time
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        
        # Update last request time
        self.last_request_time = time.time()
    
    def _make_request(
        self, 
        params: Dict[str, str], 
        retry_count: int = 0
    ) -> Optional[Dict]:
        """
        Returns:
            Dictionary containing the API response, or None if request failed
        
        Raises:
            Exception: After max retries are exhausted
        """
        self._rate_limit()
        
        params['apikey'] = self.api_key
        
        try:
            response = requests.get(
                self.base_url,
                params=params,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('Response') == 'False':
                error_msg = data.get('Error', 'Unknown error')
                print(f"Omdb fetching Error: {error_msg}")
                return None
            
            return data
        #  Exception handling
        except requests.exceptions.Timeout:
            print(f"Request timeout after {self.timeout} seconds")
            return self._retry_request(params, retry_count, "timeout")
            
        except requests.exceptions.ConnectionError:
            print("Connection error occurred")
            return self._retry_request(params, retry_count, "connection error")
            
        except requests.exceptions.HTTPError as e:
            # Handle HTTP errors (4xx, 5xx status codes)
            print(f"HTTP Error: {e}")
            return self._retry_request(params, retry_count, "HTTP error")
            
        except requests.exceptions.RequestException as e:
            # Handle any other request-related errors
            print(f"Request error: {e}")
            return self._retry_request(params, retry_count, "request error")
            
        except json.JSONDecodeError:
            # Handle invalid JSON responses
            print("Failed to parse JSON response")
            return None
    
    def _retry_request(
        self, 
        params: Dict[str, str], 
        retry_count: int, 
        error_type: str
    ) -> Optional[Dict]:
        """
        Retry failed requests using exponential backoff strategy.
        Exponential backoff: Wait time doubles with each retry
        Example: 1s, 2s, 4s, 8s...
        Returns:
            API response if retry succeeds, None otherwise
        """
        # Check if we've exceeded max retry attempts
        if retry_count >= self.max_retries:
            print(f"Max retries ({self.max_retries}) exceeded for {error_type}")
            return None
        
        # Calculate exponential backoff wait time
        # Formula: initial_backoff * (2 ^ retry_count)
        wait_time = self.initial_backoff * (2 ** retry_count)
        
        print(f"Retrying in {wait_time} seconds (attempt {retry_count + 1}/{self.max_retries})...")
        time.sleep(wait_time)
        
        # Recursively retry the request with incremented retry count
        return self._make_request(params, retry_count + 1)
    
    def get_movie_by_imdb_id(self, imdb_id: str) -> Optional[Dict]:
        """
        Fetch detailed movie information using IMDb ID.
        
        Args:
            imdb_id: IMDb movie identifier (e.g., 'tt0111161' for Shawshank Redemption)
        
        Returns:
            Dictionary containing complete movie information, or None if failed
        """
        # Prepare request parameters
        params = {
            'i': imdb_id,        # IMDb ID parameter
            'plot': 'full',      # Request full plot summary
            'type': 'movie'      # Only fetch movies (not series)
        }
        
        print(f"Fetching data for IMDb ID: {imdb_id}")
        return self._make_request(params)
    
    def get_movie_by_title(self, title: str, year: Optional[int] = None) -> Optional[Dict]:
        """
        Fetch movie information using title (and optionally year).
        
        Args:
            title: Movie title to search for
            year: Optional release year for more accurate matching
        
        Returns:
            Dictionary containing movie information, or None if not found
        """
        # Prepare request parameters
        params = {
            't': title,          # Title parameter
            'plot': 'full',      # Request full plot summary
            'type': 'movie'      # Only fetch movies
        }
        
        # Add year if provided (helps with disambiguation)
        if year:
            params['y'] = str(year)
        
        print(f"Fetching data for title: {title}" + (f" ({year})" if year else ""))
        return self._make_request(params)


    def search_movies(self, title: str, max_results: int = 200) -> List[str]:
        """
        Search movie by the cutted string and then sort it and return some specific count of ids

        Top max results movies are fetched from the omdb api and then sorted based on the 
        """

        movie_ids = []


        params = {
            's': title,
            'type': 'movie',
            'apikey': self.api_key
        }
        response = self._make_request(params)

        if response is None:
            return []
        if response.get('Response') == 'False':
            return []
        
        max_movies_on_title = response.get('totalResults', 0)

        tp = min(max_results, max_movies_on_title)/10

        for page in range(1, int(tp)+1):
            params['page'] = page
            response = self._make_request(params)
            if response.get('Response') == 'True':
                data = response.json().get("Search", [])
                for movie in data:
                    movie_ids.append(movie.get('imdbID'))
        
        return movie_ids


    def collect_top_movies(self, num_movies: int = 200) -> List[Dict]:
        
        # Get a list of ids for whom we have to search for in details.
        movie_ids_to_fetch = self.search_movies("batman", num_movies) # From here we have fetched the top 250 movies for the batman 

        # Counter for successful collections
        successful_count = 0
        failed_count = 0
        
        # Iterate through movie IDs and collect data
        for idx, imdb_id in enumerate(movie_ids_to_fetch, 1):
            print(f"\nProgress: {idx}/{len(movie_ids_to_fetch)}")
            
            # Fetch movie data
            movie_data = self.get_movie_by_imdb_id(imdb_id)
            
            # Store + Logging
            if movie_data:
                self.movies_data.append(movie_data) # Load the movie in the list
                successful_count += 1
                print(f"✓ Successfully collected: {movie_data.get('Title', 'Unknown')}")
            else:
                # Failed to retrieve data
                failed_count += 1
                self.failed_movies_ids.append(imdb_id)
                print(f"✗ Failed to collect data for {imdb_id}")
        
        # Print collection summary
        print(f"\n{'-'*60}")
        print(f"Collection Complete!")
        print(f"Successfully collected: {successful_count} movies")
        print(f"Failed: {failed_count} movies")
        print(self.failed_movies_ids)
        print(f"{'-'*60}\n")
        
        return self.movies_data
    

    def save_raw_responses(self, filepath: str = 'data/raw/omdb_responses.json'):
        """
        Save raw API responses to JSON file for debugging and data provenance.
        """
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.movies_data, f, indent=2, ensure_ascii=False)
            f.write("\n Failed Movies IDs: ")
            f.write(json.dumps(self.failed_movies_ids, indent=2, ensure_ascii=False))
        print(f"Raw responses saved to: {filepath}")
        print(f"Total movies saved: {len(self.movies_data)} Failed Movies IDs: {len(self.failed_movies_ids)}")


def main():
    try:
        print("Initializing OMDb Collector...")
        collector = OMDbCollector()
        
        num_movies = int(os.getenv('NUM_MOVIES', 200))
        
        movies = collector.collect_top_movies(num_movies)
        # Movies has also the list of the movies the response recieved from the omdb api
        # Save raw responses
        collector.save_raw_responses()
        
        print("\n✓ Data collection completed successfully!")
        print(f"You can find the raw data at: data/raw/omdb_responses.json")
        
    except ValueError as e:
        print(f"\n✗ Configuration Error: {e}")
        print("Please ensure you have added OMDB_API_KEY to your .env file")
        
    except Exception as e:
        print(f"\n✗ Unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()


# Entry point for running this script directly
if __name__ == "__main__":
    main()
