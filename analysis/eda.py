"""
Exploratory Data Analysis (EDA) Module

This module performs comprehensive analysis of the movie dataset and generates
visualizations and statistical summaries. It creates a professional PDF report
that includes:
- Distribution visualizations (genres, ratings, years, box office)
- Statistical summaries
- Data insights and trends
- Top performers analysis

Author: Week 1 Assignment
Date: January 2026
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from typing import Dict, List
import ast


class EDAAnalyzer:
    """
    Exploratory Data Analysis analyzer for movie datasets.
    
    This class creates comprehensive visualizations and statistical summaries
    to understand the movie dataset better.
    """
    
    def __init__(self, output_dir: str = 'reports'):
        """
        Initialize the EDA analyzer.
        
        Args:
            output_dir: Directory where reports and visualizations will be saved
        """
        self.output_dir = output_dir
        self.viz_dir = os.path.join(output_dir, 'visualizations')
        
        # Create directories if they don't exist
        os.makedirs(self.viz_dir, exist_ok=True)
        
        # Set visualization style for better looking plots
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (12, 6)
        plt.rcParams['font.size'] = 10
        
        # Storage for statistics
        self.statistics = {}
        
        # Storage for visualization file paths
        self.viz_paths = {}
    
    def load_data(self, filepath: str = 'data/final/movies.csv') -> pd.DataFrame:
        """
        Load the final cleaned and validated dataset.
        
        Args:
            filepath: Path to the CSV file
        
        Returns:
            Pandas DataFrame containing the movie data
        """
        print(f"Loading data from {filepath}...")
        
        # Try the final location first, fallback to processed if not found
        try:
            df = pd.read_csv(filepath)
        except FileNotFoundError:
            print(f"File not found at {filepath}, trying processed directory...")
            df = pd.read_csv('data/processed/cleaned_data.csv')
        
        print(f"✓ Loaded {len(df)} movies")
        return df
    
    def parse_genres_list(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Parse genre column if it's stored as string representation of list.
        
        Some CSV readers store lists as strings like "['Action', 'Drama']"
        This function converts them back to actual lists.
        
        Args:
            df: DataFrame with genres column
        
        Returns:
            DataFrame with properly parsed genres
        """
        if 'genres' in df.columns:
            # Check if genres are stored as strings
            if df['genres'].dtype == object:
                try:
                    # Try to parse as Python literal
                    df['genres'] = df['genres'].apply(
                        lambda x: ast.literal_eval(x) if pd.notna(x) and x != '[]' else None
                    )
                except (ValueError, SyntaxError):
                    # If parsing fails, genres might already be in correct format
                    pass
        
        return df
    
    def calculate_statistics(self, df: pd.DataFrame) -> Dict:
        """
        Calculate comprehensive statistical summary of the dataset.
        
        Statistics calculated:
        - Total number of movies
        - Average IMDb and TMDb ratings
        - Most common genre
        - Year range (oldest to newest)
        - Percentage of complete records (all required fields present)
        - Average runtime
        - Average budget and revenue
        
        Args:
            df: DataFrame to analyze
        
        Returns:
            Dictionary containing all statistics
        """
        print("\nCalculating statistics...")
        
        stats = {}
        
        # === Basic Counts ===
        stats['total_movies'] = len(df)
        
        # === Rating Statistics ===
        # IMDb ratings
        if 'imdb_rating' in df.columns:
            imdb_ratings = df['imdb_rating'].dropna()
            if len(imdb_ratings) > 0:
                stats['avg_imdb_rating'] = round(imdb_ratings.mean(), 2)
                stats['median_imdb_rating'] = round(imdb_ratings.median(), 2)
                stats['min_imdb_rating'] = round(imdb_ratings.min(), 2)
                stats['max_imdb_rating'] = round(imdb_ratings.max(), 2)
            else:
                stats['avg_imdb_rating'] = 'N/A'
        
        # TMDb ratings
        if 'tmdb_rating' in df.columns:
            tmdb_ratings = df['tmdb_rating'].dropna()
            if len(tmdb_ratings) > 0:
                stats['avg_tmdb_rating'] = round(tmdb_ratings.mean(), 2)
            else:
                stats['avg_tmdb_rating'] = 'N/A'
        
        # === Genre Statistics ===
        if 'genres' in df.columns:
            # Extract all genres from all movies
            all_genres = []
            for genres_list in df['genres'].dropna():
                if isinstance(genres_list, list):
                    all_genres.extend(genres_list)
                elif isinstance(genres_list, str):
                    # If it's a comma-separated string
                    all_genres.extend([g.strip() for g in genres_list.split(',')])
            
            if all_genres:
                # Find most common genre
                genre_counts = pd.Series(all_genres).value_counts()
                stats['most_common_genre'] = genre_counts.index[0]
                stats['most_common_genre_count'] = int(genre_counts.iloc[0])
                stats['total_unique_genres'] = len(genre_counts)
            else:
                stats['most_common_genre'] = 'N/A'
        
        # === Year Statistics ===
        if 'year' in df.columns:
            years = df['year'].dropna()
            if len(years) > 0:
                stats['oldest_year'] = int(years.min())
                stats['newest_year'] = int(years.max())
                stats['year_range'] = f"{stats['oldest_year']} - {stats['newest_year']}"
            else:
                stats['year_range'] = 'N/A'
        
        # === Runtime Statistics ===
        if 'runtime' in df.columns:
            runtimes = df['runtime'].dropna()
            if len(runtimes) > 0:
                stats['avg_runtime'] = round(runtimes.mean(), 1)
                stats['median_runtime'] = round(runtimes.median(), 1)
            else:
                stats['avg_runtime'] = 'N/A'
        
        # === Financial Statistics ===
        if 'budget' in df.columns:
            budgets = df['budget'].dropna()
            if len(budgets) > 0:
                stats['avg_budget'] = f"${budgets.mean():,.0f}"
                stats['total_movies_with_budget'] = len(budgets)
            else:
                stats['avg_budget'] = 'N/A'
        
        if 'revenue' in df.columns:
            revenues = df['revenue'].dropna()
            if len(revenues) > 0:
                stats['avg_revenue'] = f"${revenues.mean():,.0f}"
                stats['total_movies_with_revenue'] = len(revenues)
                stats['highest_revenue'] = f"${revenues.max():,.0f}"
            else:
                stats['avg_revenue'] = 'N/A'
        
        # === Data Completeness ===
        # Define required fields
        required_fields = ['title', 'year', 'imdb_rating', 'director', 'genres']
        
        # Count movies with all required fields
        complete_movies = df.dropna(subset=[f for f in required_fields if f in df.columns])
        stats['complete_records'] = len(complete_movies)
        stats['completeness_percentage'] = round(
            (len(complete_movies) / len(df) * 100) if len(df) > 0 else 0, 
            2
        )
        
        self.statistics = stats
        
        print("✓ Statistics calculated")
        
        return stats
    
    def create_genre_distribution_chart(self, df: pd.DataFrame) -> str:
        """
        Create a bar chart showing distribution of movie genres.
        
        This visualization shows which genres are most represented in the dataset.
        
        Args:
            df: DataFrame with genres column
        
        Returns:
            Path to saved visualization image
        """
        print("Creating genre distribution chart...")
        
        # Extract all genres
        all_genres = []
        for genres_list in df['genres'].dropna():
            if isinstance(genres_list, list):
                all_genres.extend(genres_list)
            elif isinstance(genres_list, str):
                all_genres.extend([g.strip() for g in genres_list.split(',')])
        
        # Count genres
        genre_counts = pd.Series(all_genres).value_counts()
        
        # Create bar chart (top 15 genres for readability)
        plt.figure(figsize=(12, 6))
        top_genres = genre_counts.head(15)
        
        # Create horizontal bar chart for better label readability
        ax = top_genres.plot(kind='barh', color='steelblue', edgecolor='black')
        
        plt.title('Distribution of Movie Genres (Top 15)', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('Number of Movies', fontsize=12, fontweight='bold')
        plt.ylabel('Genre', fontsize=12, fontweight='bold')
        plt.tight_layout()
        
        # Add value labels on bars
        for i, v in enumerate(top_genres):
            ax.text(v + 1, i, str(int(v)), va='center', fontweight='bold')
        
        # Save figure
        filepath = os.path.join(self.viz_dir, 'genre_distribution.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.viz_paths['genre_distribution'] = filepath
        print(f"✓ Saved to {filepath}")
        
        return filepath
    
    def create_rating_distribution_chart(self, df: pd.DataFrame) -> str:
        """
        Create histograms showing distribution of IMDb and TMDb ratings.
        
        This shows the spread and central tendency of movie ratings.
        
        Args:
            df: DataFrame with rating columns
        
        Returns:
            Path to saved visualization image
        """
        print("Creating rating distribution chart...")
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        # IMDb ratings histogram
        if 'imdb_rating' in df.columns:
            ratings = df['imdb_rating'].dropna()
            axes[0].hist(ratings, bins=20, color='orange', edgecolor='black', alpha=0.7)
            axes[0].axvline(ratings.mean(), color='red', linestyle='--', linewidth=2, 
                           label=f'Mean: {ratings.mean():.2f}')
            axes[0].set_title('IMDb Rating Distribution', fontsize=14, fontweight='bold')
            axes[0].set_xlabel('Rating', fontsize=11)
            axes[0].set_ylabel('Number of Movies', fontsize=11)
            axes[0].legend()
            axes[0].grid(axis='y', alpha=0.3)
        
        # TMDb ratings histogram
        if 'tmdb_rating' in df.columns:
            ratings = df['tmdb_rating'].dropna()
            axes[1].hist(ratings, bins=20, color='green', edgecolor='black', alpha=0.7)
            axes[1].axvline(ratings.mean(), color='red', linestyle='--', linewidth=2, 
                           label=f'Mean: {ratings.mean():.2f}')
            axes[1].set_title('TMDb Rating Distribution', fontsize=14, fontweight='bold')
            axes[1].set_xlabel('Rating', fontsize=11)
            axes[1].set_ylabel('Number of Movies', fontsize=11)
            axes[1].legend()
            axes[1].grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        
        # Save figure
        filepath = os.path.join(self.viz_dir, 'rating_distribution.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.viz_paths['rating_distribution'] = filepath
        print(f"✓ Saved to {filepath}")
        
        return filepath
    
    def create_movies_per_year_chart(self, df: pd.DataFrame) -> str:
        """
        Create a line chart showing number of movies released per year.
        
        This shows trends in movie production over time in our dataset.
        
        Args:
            df: DataFrame with year column
        
        Returns:
            Path to saved visualization image
        """
        print("Creating movies per year chart...")
        
        # Count movies per year
        movies_per_year = df['year'].value_counts().sort_index()
        
        # Create line chart
        plt.figure(figsize=(14, 6))
        plt.plot(movies_per_year.index, movies_per_year.values, marker='o', 
                linewidth=2, markersize=4, color='darkblue')
        
        plt.title('Number of Movies Per Year in Dataset', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('Year', fontsize=12, fontweight='bold')
        plt.ylabel('Number of Movies', fontsize=12, fontweight='bold')
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        # Save figure
        filepath = os.path.join(self.viz_dir, 'movies_per_year.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.viz_paths['movies_per_year'] = filepath
        print(f"✓ Saved to {filepath}")
        
        return filepath
    
    def create_top_directors_chart(self, df: pd.DataFrame) -> str:
        """
        Create a bar chart showing top 10 directors by movie count.
        
        This identifies the most prolific directors in the dataset.
        
        Args:
            df: DataFrame with director column
        
        Returns:
            Path to saved visualization image
        """
        print("Creating top directors chart...")
        
        # Count movies per director
        director_counts = df['director'].value_counts().head(10)
        
        # Create horizontal bar chart
        plt.figure(figsize=(12, 6))
        ax = director_counts.plot(kind='barh', color='darkgreen', edgecolor='black')
        
        plt.title('Top 10 Directors by Movie Count', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('Number of Movies', fontsize=12, fontweight='bold')
        plt.ylabel('Director', fontsize=12, fontweight='bold')
        plt.tight_layout()
        
        # Add value labels
        for i, v in enumerate(director_counts):
            ax.text(v + 0.1, i, str(int(v)), va='center', fontweight='bold')
        
        # Save figure
        filepath = os.path.join(self.viz_dir, 'top_directors.png')
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.viz_paths['top_directors'] = filepath
        print(f"✓ Saved to {filepath}")
        
        return filepath
    
    def create_box_office_distribution_chart(self, df: pd.DataFrame) -> str:
        """
        Create a histogram of box office revenue with logarithmic scale.
        
        Box office data has a wide range (millions to billions), so log scale
        helps visualize the distribution better.
        
        Args:
            df: DataFrame with revenue or box_office column
        
        Returns:
            Path to saved visualization image
        """
        print("Creating box office distribution chart...")
        
        # Try revenue first, fallback to box_office
        revenue_col = None
        if 'revenue' in df.columns and df['revenue'].notna().sum() > 0:
            revenue_col = 'revenue'
        elif 'box_office' in df.columns and df['box_office'].notna().sum() > 0:
            revenue_col = 'box_office'
        
        if revenue_col:
            revenues = df[revenue_col].dropna()
            revenues = revenues[revenues > 0]  # Remove zero values for log scale
            
            if len(revenues) > 0:
                plt.figure(figsize=(12, 6))
                
                # Use log scale for better visualization
                plt.hist(np.log10(revenues), bins=30, color='purple', edgecolor='black', alpha=0.7)
                
                plt.title('Box Office Distribution (Log Scale)', fontsize=16, fontweight='bold', pad=20)
                plt.xlabel('Log10(Revenue in $)', fontsize=12, fontweight='bold')
                plt.ylabel('Number of Movies', fontsize=12, fontweight='bold')
                plt.grid(axis='y', alpha=0.3)
                
                # Add reference lines for common milestones
                plt.axvline(np.log10(1_000_000), color='red', linestyle='--', 
                           label='$1M', alpha=0.5)
                plt.axvline(np.log10(100_000_000), color='orange', linestyle='--', 
                           label='$100M', alpha=0.5)
                plt.axvline(np.log10(1_000_000_000), color='green', linestyle='--', 
                           label='$1B', alpha=0.5)
                plt.legend()
                
                plt.tight_layout()
                
                # Save figure
                filepath = os.path.join(self.viz_dir, 'box_office_distribution.png')
                plt.savefig(filepath, dpi=300, bbox_inches='tight')
                plt.close()
                
                self.viz_paths['box_office_distribution'] = filepath
                print(f"✓ Saved to {filepath}")
                
                return filepath
        
        # If no revenue data, create a placeholder
        print("⚠ No box office data available, skipping chart")
        return None
    
    def generate_pdf_report(self, df: pd.DataFrame, filepath: str = 'reports/eda_report.pdf'):
        """
        Generate a comprehensive PDF report with all visualizations and statistics.
        
        The report includes:
        - Executive summary
        - Dataset statistics
        - All visualizations
        - Key insights and findings
        
        Args:
            df: DataFrame that was analyzed
            filepath: Path where PDF should be saved
        """
        print(f"\nGenerating PDF report at {filepath}...")
        
        # Create PDF document
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        story = []
        
        # Get styles
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2e5c8a'),
            spaceAfter=12,
            spaceBefore=12
        )
        
        # === TITLE PAGE ===
        story.append(Paragraph("Movie Dataset", title_style))
        story.append(Paragraph("Exploratory Data Analysis Report", title_style))
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(
            f"Generated: {datetime.now().strftime('%B %d, %Y at %H:%M')}",
            styles['Normal']
        ))
        story.append(Spacer(1, 0.5*inch))
        
        # === EXECUTIVE SUMMARY ===
        story.append(Paragraph("Executive Summary", heading_style))
        summary_text = f"""
        This report presents a comprehensive analysis of a movie dataset containing 
        <b>{self.statistics.get('total_movies', 'N/A')}</b> films. The data spans 
        from {self.statistics.get('year_range', 'N/A')} and includes information about 
        ratings, genres, directors, and financial performance.
        <br/><br/>
        Key findings include an average IMDb rating of <b>{self.statistics.get('avg_imdb_rating', 'N/A')}</b>, 
        with <b>{self.statistics.get('most_common_genre', 'N/A')}</b> being the most common genre. 
        The dataset has a completeness rate of <b>{self.statistics.get('completeness_percentage', 'N/A')}%</b> 
        for core fields.
        """
        story.append(Paragraph(summary_text, styles['Normal']))
        story.append(PageBreak())
        
        # === DATASET STATISTICS ===
        story.append(Paragraph("Dataset Statistics", heading_style))
        
        # Create statistics table
        stats_data = [
            ['Metric', 'Value'],
            ['Total Movies', str(self.statistics.get('total_movies', 'N/A'))],
            ['Year Range', self.statistics.get('year_range', 'N/A')],
            ['Average IMDb Rating', str(self.statistics.get('avg_imdb_rating', 'N/A'))],
            ['Average TMDb Rating', str(self.statistics.get('avg_tmdb_rating', 'N/A'))],
            ['Most Common Genre', self.statistics.get('most_common_genre', 'N/A')],
            ['Total Unique Genres', str(self.statistics.get('total_unique_genres', 'N/A'))],
            ['Average Runtime (min)', str(self.statistics.get('avg_runtime', 'N/A'))],
            ['Average Budget', self.statistics.get('avg_budget', 'N/A')],
            ['Average Revenue', self.statistics.get('avg_revenue', 'N/A')],
            ['Data Completeness', f"{self.statistics.get('completeness_percentage', 'N/A')}%"],
        ]
        
        stats_table = Table(stats_data, colWidths=[3*inch, 3*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2e5c8a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        story.append(stats_table)
        story.append(PageBreak())
        
        # === VISUALIZATIONS ===
        story.append(Paragraph("Visualizations", heading_style))
        
        # Add each visualization if it exists
        viz_order = [
            ('genre_distribution', 'Genre Distribution'),
            ('rating_distribution', 'Rating Distribution'),
            ('movies_per_year', 'Movies Per Year'),
            ('top_directors', 'Top Directors'),
            ('box_office_distribution', 'Box Office Distribution')
        ]
        
        for viz_key, viz_title in viz_order:
            if viz_key in self.viz_paths and self.viz_paths[viz_key]:
                story.append(Paragraph(viz_title, styles['Heading3']))
                story.append(Spacer(1, 0.2*inch))
                
                # Add image (resize to fit page)
                img = Image(self.viz_paths[viz_key], width=6.5*inch, height=3.5*inch)
                story.append(img)
                story.append(Spacer(1, 0.3*inch))
        
        # Build PDF
        doc.build(story)
        
        print(f"✓ PDF report generated successfully: {filepath}")
    
    def run_analysis(self):
        """
        Run complete EDA analysis pipeline.
        
        This orchestrates all analysis steps:
        1. Load data
        2. Calculate statistics
        3. Create visualizations
        4. Generate PDF report
        """
        print(f"\n{'='*60}")
        print("Starting Exploratory Data Analysis")
        print(f"{'='*60}\n")
        
        # Load data
        df = self.load_data()
        
        # Parse genres if needed
        df = self.parse_genres_list(df)
        
        # Calculate statistics
        self.calculate_statistics(df)
        
        # Create visualizations
        print("\nCreating visualizations...")
        self.create_genre_distribution_chart(df)
        self.create_rating_distribution_chart(df)
        self.create_movies_per_year_chart(df)
        self.create_top_directors_chart(df)
        self.create_box_office_distribution_chart(df)
        
        # Generate PDF report
        self.generate_pdf_report(df)
        
        print(f"\n{'='*60}")
        print("EDA Complete!")
        print(f"{'='*60}")
        print(f"Report saved to: {os.path.join(self.output_dir, 'eda_report.pdf')}")
        print(f"Visualizations saved to: {self.viz_dir}")
        print(f"{'='*60}\n")


def main():
    """
    Main function to run EDA.
    
    This should be run AFTER data validation has been completed.
    """
    try:
        # Initialize analyzer
        print("Initializing EDA Analyzer...")
        analyzer = EDAAnalyzer()
        
        # Run complete analysis
        analyzer.run_analysis()
        
        print("✓ Exploratory Data Analysis completed successfully!")
        
    except FileNotFoundError as e:
        print(f"\n✗ Error: {e}")
        print("Please ensure you have run the data collection and processing scripts first!")
        
    except Exception as e:
        print(f"\n✗ Unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()


# Entry point for running this script directly
if __name__ == "__main__":
    main()
