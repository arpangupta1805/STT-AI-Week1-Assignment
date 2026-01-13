"""
Data Validation Module

This module validates cleaned movie data against predefined rules and criteria.
It ensures data quality by:
- Checking value ranges (years, ratings, runtime)
- Validating required fields
- Detecting invalid or suspicious data
- Generating comprehensive validation reports

Author: Week 1 Assignment
Date: January 2026
"""

import os
import pandas as pd
from typing import Dict, List, Tuple
from datetime import datetime


class DataValidator:
    """
    Data validator for ensuring movie dataset quality.
    
    Validation Rules:
    - Year: Must be between 1900 and current year
    - Rating (IMDb/TMDb): Must be between 0 and 10
    - Runtime: Must be positive integer (> 0)
    - Genre: Must be non-empty list
    - Budget/Revenue: Must be positive or null
    - Title: Must be non-empty
    """
    
    def __init__(self):
        """Initialize the data validator."""
        # Get current year for validation
        self.current_year = datetime.now().year
        
        # Validation statistics
        self.validation_stats = {
            'total_records': 0,
            'valid_records': 0,
            'invalid_records': 0,
            'validation_failures': {
                'year': 0,
                'rating': 0,
                'runtime': 0,
                'genre': 0,
                'budget_revenue': 0,
                'title': 0
            },
            'field_completeness': {}
        }
        
        # Store invalid records for reporting
        self.invalid_records = []
    
    def validate_year(self, year: any, movie_title: str = "Unknown") -> Tuple[bool, str]:
        """
        Validate movie release year.
        
        Rules:
        - Must be a number
        - Must be between 1900 and current year
        - Movies before 1900 are considered invalid (cinema started ~1895)
        - Future years are invalid
        
        Args:
            year: Year value to validate
            movie_title: Movie title for error reporting
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Allow None (missing data is acceptable)
        if year is None or pd.isna(year):
            return True, ""
        
        try:
            year = int(year)
            
            # Check range
            if year < 1900:
                return False, f"Year {year} is before 1900 (cinema era)"
            
            if year > self.current_year:
                return False, f"Year {year} is in the future"
            
            # Valid year
            return True, ""
            
        except (ValueError, TypeError):
            return False, f"Year '{year}' is not a valid integer"
    
    def validate_rating(self, rating: any, rating_type: str) -> Tuple[bool, str]:
        """
        Validate rating values (IMDb or TMDb).
        
        Rules:
        - Must be a number
        - Must be between 0 and 10 (standard scale for both IMDb and TMDb)
        - Decimal values are allowed
        
        Args:
            rating: Rating value to validate
            rating_type: Type of rating (e.g., "IMDb", "TMDb") for error messages
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Allow None (missing ratings are acceptable)
        if rating is None or pd.isna(rating):
            return True, ""
        
        try:
            rating = float(rating)
            
            # Check range
            if rating < 0:
                return False, f"{rating_type} rating {rating} is negative"
            
            if rating > 10:
                return False, f"{rating_type} rating {rating} exceeds maximum of 10"
            
            # Valid rating
            return True, ""
            
        except (ValueError, TypeError):
            return False, f"{rating_type} rating '{rating}' is not a valid number"
    
    def validate_runtime(self, runtime: any) -> Tuple[bool, str]:
        """
        Validate movie runtime in minutes.
        
        Rules:
        - Must be a positive integer
        - Minimum: 1 minute (short films can be very short)
        - Maximum: 1000 minutes (~16 hours, extremely long films exist)
        
        Args:
            runtime: Runtime value to validate
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Allow None (missing runtime is acceptable)
        if runtime is None or pd.isna(runtime):
            return True, ""
        
        try:
            runtime = int(runtime)
            
            # Check if positive
            if runtime <= 0:
                return False, f"Runtime {runtime} must be positive"
            
            # Check reasonable maximum (some experimental films are very long)
            if runtime > 1000:
                return False, f"Runtime {runtime} minutes seems unreasonably long (>16 hours)"
            
            # Valid runtime
            return True, ""
            
        except (ValueError, TypeError):
            return False, f"Runtime '{runtime}' is not a valid integer"
    
    def validate_genre(self, genres: any) -> Tuple[bool, str]:
        """
        Validate genre field.
        
        Rules:
        - Should be a non-empty list
        - Each genre should be a non-empty string
        - Allow None (missing genre acceptable, but not ideal)
        
        Args:
            genres: Genre value to validate (should be list)
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Allow None, but it's a quality issue
        if genres is None or pd.isna(genres):
            return True, ""  # Not invalid, but not ideal
        
        # Check if it's a list
        if not isinstance(genres, list):
            return False, f"Genre '{genres}' should be a list, got {type(genres).__name__}"
        
        # Check if list is empty
        if len(genres) == 0:
            return False, "Genre list is empty"
        
        # Check each genre is a non-empty string
        for genre in genres:
            if not isinstance(genre, str) or not genre.strip():
                return False, f"Invalid genre value: '{genre}'"
        
        # Valid genres
        return True, ""
    
    def validate_budget_revenue(self, value: any, field_name: str) -> Tuple[bool, str]:
        """
        Validate budget or revenue values.
        
        Rules:
        - Must be None or a positive number
        - Cannot be negative (no such thing as negative budget/revenue in this context)
        - Can be zero (e.g., some indie films have no documented budget)
        
        Args:
            value: Budget or revenue value to validate
            field_name: Name of field ("budget" or "revenue") for error messages
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Allow None (many movies don't have budget/revenue data)
        if value is None or pd.isna(value):
            return True, ""
        
        try:
            value = float(value)
            
            # Check if non-negative
            if value < 0:
                return False, f"{field_name} {value} cannot be negative"
            
            # Valid budget/revenue
            return True, ""
            
        except (ValueError, TypeError):
            return False, f"{field_name} '{value}' is not a valid number"
    
    def validate_title(self, title: any) -> Tuple[bool, str]:
        """
        Validate movie title.
        
        Rules:
        - Must not be None
        - Must not be empty string
        - Must be a string
        
        Args:
            title: Title value to validate
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Title is a required field
        if title is None or pd.isna(title):
            return False, "Title is missing (required field)"
        
        # Check if string
        if not isinstance(title, str):
            return False, f"Title must be a string, got {type(title).__name__}"
        
        # Check if non-empty after stripping whitespace
        if not title.strip():
            return False, "Title is empty"
        
        # Valid title
        return True, ""
    
    def validate_record(self, record: pd.Series, index: int) -> Dict:
        """
        Validate a single movie record against all validation rules.
        
        Args:
            record: Pandas Series representing one movie
            index: Row index for reporting
        
        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'index': index,
            'title': record.get('title', 'Unknown'),
            'is_valid': True,
            'errors': []
        }
        
        # Validate title (required field)
        is_valid, error = self.validate_title(record.get('title'))
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Title: {error}")
            self.validation_stats['validation_failures']['title'] += 1
        
        # Validate year
        is_valid, error = self.validate_year(
            record.get('year'), 
            record.get('title', 'Unknown')
        )
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Year: {error}")
            self.validation_stats['validation_failures']['year'] += 1
        
        # Validate IMDb rating
        is_valid, error = self.validate_rating(record.get('imdb_rating'), 'IMDb')
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"IMDb Rating: {error}")
            self.validation_stats['validation_failures']['rating'] += 1
        
        # Validate TMDb rating
        is_valid, error = self.validate_rating(record.get('tmdb_rating'), 'TMDb')
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"TMDb Rating: {error}")
            self.validation_stats['validation_failures']['rating'] += 1
        
        # Validate runtime
        is_valid, error = self.validate_runtime(record.get('runtime'))
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Runtime: {error}")
            self.validation_stats['validation_failures']['runtime'] += 1
        
        # Validate genres
        is_valid, error = self.validate_genre(record.get('genres'))
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Genre: {error}")
            self.validation_stats['validation_failures']['genre'] += 1
        
        # Validate budget
        is_valid, error = self.validate_budget_revenue(record.get('budget'), 'Budget')
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Budget: {error}")
            self.validation_stats['validation_failures']['budget_revenue'] += 1
        
        # Validate revenue
        is_valid, error = self.validate_budget_revenue(record.get('revenue'), 'Revenue')
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Revenue: {error}")
            self.validation_stats['validation_failures']['budget_revenue'] += 1
        
        # Validate box_office
        is_valid, error = self.validate_budget_revenue(record.get('box_office'), 'Box Office')
        if not is_valid:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Box Office: {error}")
            self.validation_stats['validation_failures']['budget_revenue'] += 1
        
        return validation_result
    
    def calculate_field_completeness(self, df: pd.DataFrame):
        """
        Calculate completeness percentage for each field.
        
        Completeness = (non-null values / total values) * 100
        
        This helps understand data quality and which fields have most missing data.
        
        Args:
            df: DataFrame to analyze
        """
        total_records = len(df)
        
        for column in df.columns:
            # Count non-null values
            non_null_count = df[column].notna().sum()
            
            # Calculate percentage
            completeness = (non_null_count / total_records * 100) if total_records > 0 else 0
            
            self.validation_stats['field_completeness'][column] = {
                'non_null_count': int(non_null_count),
                'completeness_percent': round(completeness, 2)
            }
    
    def validate_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Validate entire dataset.
        
        Process:
        1. Validate each record
        2. Track invalid records
        3. Calculate field completeness
        4. Compute statistics
        
        Args:
            df: DataFrame to validate
        
        Returns:
            Same DataFrame (validation doesn't modify data, just reports issues)
        """
        print(f"\n{'='*60}")
        print("Starting data validation process")
        print(f"{'='*60}\n")
        
        self.validation_stats['total_records'] = len(df)
        
        # Validate each record
        print(f"Validating {len(df)} records...")
        
        for index, record in df.iterrows():
            if (index + 1) % 50 == 0:
                print(f"Progress: {index + 1}/{len(df)} records validated")
            
            # Validate record
            validation_result = self.validate_record(record, index)
            
            # Track statistics
            if validation_result['is_valid']:
                self.validation_stats['valid_records'] += 1
            else:
                self.validation_stats['invalid_records'] += 1
                self.invalid_records.append(validation_result)
        
        print(f"✓ Validated all {len(df)} records")
        
        # Calculate field completeness
        print("\nCalculating field completeness...")
        self.calculate_field_completeness(df)
        print("✓ Field completeness calculated")
        
        return df
    
    def generate_report(self, filepath: str = 'reports/validation_report.txt'):
        """
        Generate a comprehensive validation report.
        
        The report includes:
        - Overall validation statistics
        - Breakdown of validation failures by type
        - List of invalid records with specific errors
        - Field completeness analysis
        - Data quality recommendations
        
        Args:
            filepath: Path where report should be saved
        """
        # Create directory if needed
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Build report content
        report_lines = []
        
        # Header
        report_lines.append("=" * 70)
        report_lines.append("MOVIE DATASET VALIDATION REPORT")
        report_lines.append("=" * 70)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # Overall Statistics
        report_lines.append("OVERALL STATISTICS")
        report_lines.append("-" * 70)
        report_lines.append(f"Total Records:           {self.validation_stats['total_records']}")
        report_lines.append(f"Valid Records:           {self.validation_stats['valid_records']}")
        report_lines.append(f"Invalid Records:         {self.validation_stats['invalid_records']}")
        
        # Calculate percentages
        if self.validation_stats['total_records'] > 0:
            valid_percent = (
                self.validation_stats['valid_records'] / 
                self.validation_stats['total_records'] * 100
            )
            invalid_percent = (
                self.validation_stats['invalid_records'] / 
                self.validation_stats['total_records'] * 100
            )
            report_lines.append(f"Valid Percentage:        {valid_percent:.2f}%")
            report_lines.append(f"Invalid Percentage:      {invalid_percent:.2f}%")
        
        report_lines.append("")
        
        # Validation Failures Breakdown
        report_lines.append("VALIDATION FAILURES BY TYPE")
        report_lines.append("-" * 70)
        for failure_type, count in self.validation_stats['validation_failures'].items():
            report_lines.append(f"{failure_type.replace('_', ' ').title():25} {count}")
        report_lines.append("")
        
        # Field Completeness
        report_lines.append("FIELD COMPLETENESS ANALYSIS")
        report_lines.append("-" * 70)
        report_lines.append(f"{'Field Name':30} {'Non-Null':>12} {'Completeness':>15}")
        report_lines.append("-" * 70)
        
        # Sort by completeness (lowest first to highlight gaps)
        sorted_fields = sorted(
            self.validation_stats['field_completeness'].items(),
            key=lambda x: x[1]['completeness_percent']
        )
        
        for field_name, stats in sorted_fields:
            report_lines.append(
                f"{field_name:30} "
                f"{stats['non_null_count']:>12} "
                f"{stats['completeness_percent']:>14.2f}%"
            )
        
        report_lines.append("")
        
        # Invalid Records Details
        if self.invalid_records:
            report_lines.append("INVALID RECORDS DETAILS")
            report_lines.append("-" * 70)
            report_lines.append(f"Total Invalid Records: {len(self.invalid_records)}")
            report_lines.append("")
            
            # Show first 50 invalid records
            max_show = min(50, len(self.invalid_records))
            report_lines.append(f"Showing first {max_show} invalid records:")
            report_lines.append("")
            
            for i, invalid in enumerate(self.invalid_records[:max_show], 1):
                report_lines.append(f"{i}. [{invalid['index']}] {invalid['title']}")
                for error in invalid['errors']:
                    report_lines.append(f"   - {error}")
                report_lines.append("")
        else:
            report_lines.append("No invalid records found! ✓")
            report_lines.append("")
        
        # Data Quality Recommendations
        report_lines.append("DATA QUALITY RECOMMENDATIONS")
        report_lines.append("-" * 70)
        
        # Check for low completeness fields
        low_completeness = [
            (field, stats) 
            for field, stats in self.validation_stats['field_completeness'].items()
            if stats['completeness_percent'] < 50
        ]
        
        if low_completeness:
            report_lines.append("Fields with low completeness (<50%):")
            for field, stats in low_completeness:
                report_lines.append(
                    f"  - {field}: {stats['completeness_percent']:.2f}% "
                    f"({stats['non_null_count']} of {self.validation_stats['total_records']})"
                )
        else:
            report_lines.append("All fields have good completeness (≥50%) ✓")
        
        report_lines.append("")
        
        # Invalid record recommendations
        if self.validation_stats['invalid_records'] > 0:
            report_lines.append("Action items:")
            report_lines.append(f"  - Review and fix {self.validation_stats['invalid_records']} invalid records")
            report_lines.append("  - Consider dropping records with critical errors")
            report_lines.append("  - Investigate data source quality for problematic fields")
        else:
            report_lines.append("No validation errors found! Dataset is ready for analysis ✓")
        
        report_lines.append("")
        report_lines.append("=" * 70)
        report_lines.append("END OF REPORT")
        report_lines.append("=" * 70)
        
        # Write report to file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        print(f"\n✓ Validation report saved to: {filepath}")
    
    def print_summary(self):
        """Print a concise validation summary to console."""
        print(f"\n{'='*60}")
        print("VALIDATION SUMMARY")
        print(f"{'='*60}")
        print(f"Total Records:     {self.validation_stats['total_records']}")
        print(f"Valid Records:     {self.validation_stats['valid_records']}")
        print(f"Invalid Records:   {self.validation_stats['invalid_records']}")
        
        if self.validation_stats['total_records'] > 0:
            valid_percent = (
                self.validation_stats['valid_records'] / 
                self.validation_stats['total_records'] * 100
            )
            print(f"Valid Percentage:  {valid_percent:.2f}%")
        
        print(f"{'='*60}\n")


def main():
    """
    Main function to run the data validator.
    
    This should be run AFTER data_cleaner.py has been executed.
    """
    try:
        # Initialize validator
        print("Initializing Data Validator...")
        validator = DataValidator()
        
        # Load cleaned data
        print("Loading cleaned data...")
        df = pd.read_csv('data/processed/cleaned_data.csv')
        print(f"✓ Loaded {len(df)} records")
        
        # Validate dataset
        validator.validate_dataset(df)
        
        # Generate report
        validator.generate_report()
        
        # Print summary
        validator.print_summary()
        
        print("✓ Data validation completed successfully!")
        print("You can find the validation report at: reports/validation_report.txt")
        
    except FileNotFoundError as e:
        print(f"\n✗ Error: {e}")
        print("Please ensure you have run data_cleaner.py first!")
        
    except Exception as e:
        print(f"\n✗ Unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()


# Entry point for running this script directly
if __name__ == "__main__":
    main()
