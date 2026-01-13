"""
Helper Script to Prepare Final Deliverables

This script copies the cleaned data to the final directory and prepares
the dataset for submission.

Author: Week 1 Assignment
Date: January 2026
"""

import os
import shutil
import pandas as pd


def prepare_final_dataset():
    """
    Copy cleaned data to final directory and prepare for submission.
    
    This ensures the final dataset is in the correct location with the
    correct filename as required by the assignment.
    """
    print("Preparing final dataset for submission...")
    
    # Source file (cleaned data)
    source_file = 'data/processed/cleaned_data.csv'
    
    # Destination file (final location)
    dest_file = 'data/final/movies.csv'
    
    # Check if source exists
    if not os.path.exists(source_file):
        print(f"Error: Source file not found: {source_file}")
        print("Please run the data processing scripts first!")
        return False
    
    # Create final directory if it doesn't exist
    os.makedirs(os.path.dirname(dest_file), exist_ok=True)
    
    # Copy file
    shutil.copy2(source_file, dest_file)
    
    # Verify the copy
    if os.path.exists(dest_file):
        # Load and print statistics
        df = pd.read_csv(dest_file)
        
        print(f"\n✓ Final dataset created successfully!")
        print(f"Location: {dest_file}")
        print(f"Total movies: {len(df)}")
        print(f"Total columns: {len(df.columns)}")
        
        # Check for required fields
        required_fields = ['title', 'year', 'genres', 'imdb_rating', 'director', 
                          'actors', 'plot', 'runtime', 'box_office']
        
        missing_fields = [field for field in required_fields if field not in df.columns]
        
        if missing_fields:
            print(f"\n⚠ Warning: Missing required fields: {missing_fields}")
        else:
            print(f"\n✓ All required fields present!")
        
        return True
    else:
        print(f"\n✗ Error: Failed to create {dest_file}")
        return False


if __name__ == "__main__":
    prepare_final_dataset()
