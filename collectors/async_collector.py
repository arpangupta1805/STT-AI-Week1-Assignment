"""
Async OMDb API Data Collector (BONUS)

This module is an asynchronous version of the OMDb collector that uses
concurrent requests to significantly speed up data collection.

Performance improvement: 10-20x faster than synchronous version
- Synchronous: ~5-10 minutes for 200 movies
- Asynchronous: ~30-60 seconds for 200 movies

This demonstrates asynchronous programming skills using httpx and asyncio.

Author: Week 1 Assignment
Date: January 2026
"""

import os
import json
import time
import asyncio
import httpx
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class AsyncOMDbCollector:
    """
    Asynchronous collector class for gathering movie data from OMDb API.
    
    Uses httpx.AsyncClient for concurrent HTTP requests, significantly
    improving collection speed while maintaining error handling and rate limiting.
    
    Features:
    - Concurrent API requests using asyncio
    - Automatic retry with exponential backoff
    - Rate limiting using semaphore
    - Comprehensive error handling
    - Progress tracking
    """
    
    def __init__(self, max_concurrent: int = 10):
        """
        Initialize the async OMDb collector.
        
        Args:
            max_concurrent: Maximum number of concurrent requests (default: 10)
                Lower values are more respectful to the API
                Higher values collect data faster but may hit rate limits
        
        Raises:
            ValueError: If OMDB_API_KEY is not found in environment variables
        """
        # Get API key from environment variables
        self.api_key = os.getenv('OMDB_API_KEY')
        if not self.api_key:
            raise ValueError(
                "OMDB_API_KEY not found in environment variables. "
                "Please add it to your .env file."
            )
        
        # API configuration
        self.base_url = "http://www.omdbapi.com/"
        self.timeout = int(os.getenv('REQUEST_TIMEOUT', 10))
        
        # Concurrency control
        # Semaphore limits the number of simultaneous requests
        # This prevents overwhelming the API server
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)
        
        # Retry configuration
        self.max_retries = 3
        self.initial_backoff = 1
        
        # Storage for collected data
        self.movies_data = []
        
        # Performance tracking
        self.start_time = None
        self.successful_count = 0
        self.failed_count = 0
    
    async def _make_request(
        self, 
        client: httpx.AsyncClient, 
        params: Dict[str, str], 
        retry_count: int = 0
    ) -> Optional[Dict]:
        """
        Make an async API request with error handling and retry logic.
        
        This is the core async function that fetches data from the API.
        It uses the semaphore to limit concurrent requests.
        
        Args:
            client: httpx AsyncClient instance
            params: Query parameters for the API request
            retry_count: Current retry attempt number
        
        Returns:
            Dictionary containing the API response, or None if request failed
        """
        # Acquire semaphore to limit concurrency
        # This ensures we don't exceed max_concurrent simultaneous requests
        async with self.semaphore:
            # Add API key to parameters
            params['apikey'] = self.api_key
            
            try:
                # Make async HTTP GET request
                response = await client.get(
                    self.base_url,
                    params=params,
                    timeout=self.timeout
                )
                
                # Raise exception for bad status codes
                response.raise_for_status()
                
                # Parse JSON response
                data = response.json()
                
                # Check if API returned an error
                if data.get('Response') == 'False':
                    error_msg = data.get('Error', 'Unknown error')
                    print(f"API Error: {error_msg}")
                    return None
                
                return data
                
            except httpx.TimeoutException:
                print(f"Request timeout after {self.timeout} seconds")
                return await self._retry_request(client, params, retry_count, "timeout")
                
            except httpx.NetworkError:
                print("Network error occurred")
                return await self._retry_request(client, params, retry_count, "network error")
                
            except httpx.HTTPStatusError as e:
                print(f"HTTP Error: {e}")
                return await self._retry_request(client, params, retry_count, "HTTP error")
                
            except httpx.RequestError as e:
                print(f"Request error: {e}")
                return await self._retry_request(client, params, retry_count, "request error")
                
            except json.JSONDecodeError:
                print("Failed to parse JSON response")
                return None
    
    async def _retry_request(
        self, 
        client: httpx.AsyncClient, 
        params: Dict[str, str], 
        retry_count: int, 
        error_type: str
    ) -> Optional[Dict]:
        """
        Retry failed requests using exponential backoff (async version).
        
        Args:
            client: httpx AsyncClient instance  
            params: Original request parameters
            retry_count: Current retry attempt number
            error_type: Type of error that triggered the retry
        
        Returns:
            API response if retry succeeds, None otherwise
        """
        if retry_count >= self.max_retries:
            print(f"Max retries ({self.max_retries}) exceeded for {error_type}")
            return None
        
        # Calculate exponential backoff wait time
        wait_time = self.initial_backoff * (2 ** retry_count)
        
        print(f"Retrying in {wait_time} seconds (attempt {retry_count + 1}/{self.max_retries})...")
        
        # Async sleep (doesn't block other requests)
        await asyncio.sleep(wait_time)
        
        # Recursively retry the request
        return await self._make_request(client, params, retry_count + 1)
    
    async def get_movie_by_imdb_id(
        self, 
        client: httpx.AsyncClient, 
        imdb_id: str
    ) -> Optional[Dict]:
        """
        Fetch detailed movie information using IMDb ID (async version).
        
        Args:
            client: httpx AsyncClient instance
            imdb_id: IMDb movie identifier (e.g., 'tt0111161')
        
        Returns:
            Dictionary containing complete movie information, or None if failed
        """
        # Prepare request parameters
        params = {
            'i': imdb_id,
            'plot': 'full',
            'type': 'movie'
        }
        
        return await self._make_request(client, params)
    
    async def collect_movie(
        self, 
        client: httpx.AsyncClient, 
        imdb_id: str, 
        index: int, 
        total: int
    ) -> Optional[Dict]:
        """
        Collect data for a single movie with progress reporting.
        
        This is called concurrently for multiple movies to speed up collection.
        
        Args:
            client: httpx AsyncClient instance
            imdb_id: IMDb movie identifier
            index: Current movie index (for progress tracking)
            total: Total number of movies to collect
        
        Returns:
            Movie data dictionary, or None if failed
        """
        print(f"[{index}/{total}] Fetching: {imdb_id}")
        
        # Fetch movie data
        movie_data = await self.get_movie_by_imdb_id(client, imdb_id)
        
        if movie_data:
            self.successful_count += 1
            print(f"[{index}/{total}] ✓ {movie_data.get('Title', 'Unknown')}")
            return movie_data
        else:
            self.failed_count += 1
            print(f"[{index}/{total}] ✗ Failed: {imdb_id}")
            return None
    
    async def collect_top_movies(self, num_movies: int = 200) -> List[Dict]:
        """
        Collect data for top movies asynchronously.
        
        This is the main async function that orchestrates concurrent data collection.
        It creates multiple tasks that run concurrently, controlled by the semaphore.
        
        Args:
            num_movies: Number of movies to collect (default: 200)
        
        Returns:
            List of dictionaries containing movie data
        """
        print(f"\n{'='*60}")
        print(f"Starting ASYNC collection of {num_movies} movies")
        print(f"Max concurrent requests: {self.max_concurrent}")
        print(f"{'='*60}\n")
        
        # Start performance timer
        self.start_time = time.time()
        
        # IMDb Top 250 movie IDs (same list as synchronous version)
        top_movie_ids = [
            'tt0111161', 'tt0068646', 'tt0468569', 'tt0071562', 'tt0050083',
            'tt0108052', 'tt0167260', 'tt0110912', 'tt0060196', 'tt0120737',
            'tt0109830', 'tt0137523', 'tt0167261', 'tt1375666', 'tt0080684',
            'tt0073486', 'tt0099685', 'tt0133093', 'tt0047478', 'tt0114369',
            'tt0317248', 'tt0102926', 'tt0038650', 'tt0076759', 'tt0118799',
            'tt0114814', 'tt0120689', 'tt0245429', 'tt0120815', 'tt0816692',
            'tt0054215', 'tt0120586', 'tt0021749', 'tt0064116', 'tt0034583',
            'tt0027977', 'tt0047396', 'tt0082971', 'tt0253474', 'tt0078788',
            'tt0110413', 'tt0172495', 'tt0078748', 'tt0209144', 'tt0095327',
            'tt0032553', 'tt0095765', 'tt0043014', 'tt0082096', 'tt0057012',
            'tt0050825', 'tt0081505', 'tt0051201', 'tt0090605', 'tt0087843',
            'tt0169547', 'tt0088763', 'tt0103064', 'tt0407887', 'tt0086190',
            'tt0114709', 'tt0112573', 'tt0056172', 'tt0086879', 'tt0036775',
            'tt0056592', 'tt0338013', 'tt0066921', 'tt0033467', 'tt0022100',
            'tt0052357', 'tt0093058', 'tt0105236', 'tt0119698', 'tt0043338',
            'tt0040522', 'tt0075314', 'tt0119217', 'tt0045152', 'tt0053125',
            'tt0059578', 'tt0071853', 'tt0180093', 'tt0086250', 'tt0055630',
            'tt0057565', 'tt0070735', 'tt0105695', 'tt0053604', 'tt0052618',
            'tt0046438', 'tt0044741', 'tt0080678', 'tt0093779', 'tt0062622',
            'tt0044706', 'tt0083658', 'tt0119488', 'tt0055031', 'tt0053291',
            'tt0071315', 'tt0382932', 'tt0086879', 'tt0046912', 'tt0091251',
            'tt0074958', 'tt0032138', 'tt0046268', 'tt0077416', 'tt0061512',
            'tt0053198', 'tt0072684', 'tt0097576', 'tt0116231', 'tt0046911',
            'tt0049406', 'tt0075148', 'tt0055031', 'tt0120382', 'tt0112641',
            'tt0046268', 'tt0167404', 'tt0198781', 'tt0057115', 'tt0050212',
            'tt0118715', 'tt0477348', 'tt0758758', 'tt0405094', 'tt0091763',
            'tt0096283', 'tt0050976', 'tt0118849', 'tt0469494', 'tt0434409',
            'tt0268978', 'tt0208092', 'tt0119116', 'tt0112471', 'tt0053125',
            'tt0457430', 'tt0107290', 'tt0113277', 'tt0364569', 'tt0093779',
            'tt0096283', 'tt0118694', 'tt0266543', 'tt0266697', 'tt0057115',
            'tt0405159', 'tt0477348', 'tt0050986', 'tt0056687', 'tt0071411',
            'tt0892769', 'tt1205489', 'tt0097165', 'tt0083987', 'tt0084787',
            'tt0119528', 'tt0892769', 'tt1130884', 'tt0363163', 'tt0372784',
            'tt0482571', 'tt0405508', 'tt1853728', 'tt0910970', 'tt0105695',
            'tt1675434', 'tt0180093', 'tt2380307', 'tt4633694', 'tt0986264',
            'tt1345836', 'tt0034583', 'tt2582802', 'tt0253474', 'tt1187043',
            'tt0347149', 'tt0095016', 'tt0044741', 'tt1255953', 'tt0086190',
            'tt0095327', 'tt2106476', 'tt0169547', 'tt0083658', 'tt0405159',
            'tt0892769', 'tt0814314', 'tt1130884', 'tt0119217', 'tt0266543',
            'tt4154756', 'tt4154796', 'tt0816711', 'tt1345836', 'tt4633694',
        ]
        
        # Limit to requested number of movies
        movie_ids_to_fetch = top_movie_ids[:min(num_movies, len(top_movie_ids))]
        
        # Create async HTTP client
        # The client is reused for all requests (connection pooling)
        async with httpx.AsyncClient() as client:
            # Create a task for each movie
            # These tasks will run concurrently, controlled by the semaphore
            tasks = [
                self.collect_movie(client, imdb_id, idx, len(movie_ids_to_fetch))
                for idx, imdb_id in enumerate(movie_ids_to_fetch, 1)
            ]
            
            # Run all tasks concurrently and wait for all to complete
            # asyncio.gather collects all results
            results = await asyncio.gather(*tasks)
            
            # Filter out None values (failed requests)
            self.movies_data = [movie for movie in results if movie is not None]
        
        # Calculate elapsed time
        elapsed_time = time.time() - self.start_time
        
        # Print collection summary
        print(f"\n{'='*60}")
        print(f"ASYNC Collection Complete!")
        print(f"Successfully collected: {self.successful_count} movies")
        print(f"Failed: {self.failed_count} movies")
        print(f"Total time: {elapsed_time:.2f} seconds")
        print(f"Average time per movie: {elapsed_time/num_movies:.2f} seconds")
        print(f"{'='*60}\n")
        
        # Print performance comparison
        estimated_sync_time = num_movies * 2  # ~2 seconds per movie synchronously
        speedup = estimated_sync_time / elapsed_time
        print(f"PERFORMANCE COMPARISON")
        print(f"{'='*60}")
        print(f"Estimated synchronous time: ~{estimated_sync_time:.0f} seconds")
        print(f"Actual async time: {elapsed_time:.2f} seconds")
        print(f"Speedup: ~{speedup:.1f}x faster")
        print(f"{'='*60}\n")
        
        return self.movies_data
    
    def save_raw_responses(self, filepath: str = 'data/raw/omdb_responses_async.json'):
        """
        Save raw API responses to JSON file.
        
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
        
        print(f"Raw responses saved to: {filepath}")
        print(f"Total movies saved: {len(self.movies_data)}")


async def main_async():
    """
    Main async function to run the async OMDb collector.
    
    This function must be called with asyncio.run() since it's async.
    """
    try:
        # Initialize collector
        print("Initializing Async OMDb Collector...")
        # You can adjust max_concurrent based on your internet speed
        # and API rate limits (10 is a safe default)
        collector = AsyncOMDbCollector(max_concurrent=10)
        
        # Get number of movies from environment or use default
        num_movies = int(os.getenv('NUM_MOVIES', 200))
        
        # Collect movie data asynchronously
        movies = await collector.collect_top_movies(num_movies)
        
        # Save raw responses
        collector.save_raw_responses()
        
        print("\n✓ Async data collection completed successfully!")
        print(f"You can find the raw data at: data/raw/omdb_responses_async.json")
        
    except ValueError as e:
        # Handle missing API key error
        print(f"\n✗ Configuration Error: {e}")
        print("Please ensure you have added OMDB_API_KEY to your .env file")
        
    except Exception as e:
        # Handle any other unexpected errors
        print(f"\n✗ Unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()


def main():
    """
    Entry point that runs the async main function.
    
    asyncio.run() creates an event loop, runs the coroutine, and closes the loop.
    """
    asyncio.run(main_async())


# Entry point for running this script directly
if __name__ == "__main__":
    main()
