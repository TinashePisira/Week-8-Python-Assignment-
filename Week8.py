# ==============================================================================
# Step-by-Step CORD-19 Data Analysis and Streamlit App
# ==============================================================================

# Part 1: Data Loading and Basic Exploration
# ==============================================================================

import pandas as pd
import requests
from io import StringIO
import matplotlib.pyplot as plt
from wordcloud import WordCloud
from collections import Counter
import re
import streamlit as st

def load_data():
    """
    Downloads and loads the metadata.csv file into a pandas DataFrame.
    """
    # Direct URL to a CORD-19 metadata.csv file.
    # A stable source is the Kaggle dataset, but for this example,
    # we'll use a publicly available, smaller version of the dataset.
    url = "https://raw.githubusercontent.com/datasets/covid-19/main/data/cord-19-metadata-2020-03-24.csv"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        df = pd.read_csv(StringIO(response.text))
        print("Data loaded successfully! 🎉")
    except requests.exceptions.RequestException as e:
        print(f"Error downloading the file: {e}")
        # Fallback to a local file if download fails
        try:
            df = pd.read_csv('metadata.csv')
            print("Falling back to local file 'metadata.csv'.")
        except FileNotFoundError:
            print("Error: metadata.csv file not found locally. Please ensure the file exists.")
            return None
    
    print("\n--- First 5 rows of the DataFrame ---")
    print(df.head())
    
    print("\n--- DataFrame dimensions ---")
    print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")
    
    print("\n--- Data types and missing values ---")
    print(df.info())
    
    print("\n--- Basic statistics for numerical columns ---")
    print(df.describe())
    
    return df

# ==============================================================================
# Part 2: Data Cleaning and Preparation
# ==============================================================================

def clean_data(df):
    """
    Cleans the DataFrame by handling missing values and converting data types.
    """
    if df is None:
        return None
        
    df_cleaned = df.dropna(subset=['title', 'publish_time'])
    
    # Convert 'publish_time' to datetime, handling errors by coercing to NaT
    df_cleaned['publish_time'] = pd.to_datetime(df_cleaned['publish_time'], errors='coerce')
    
    # Drop rows where date conversion failed
    df_cleaned.dropna(subset=['publish_time'], inplace=True)
    
    # Extract the year
    df_cleaned['year'] = df_cleaned['publish_time'].dt.year.astype(int)
    
    # Create abstract word count column
    df_cleaned['abstract_word_count'] = df_cleaned['abstract'].fillna('').apply(lambda x: len(x.split()))
    
    print("\n--- Cleaned DataFrame info ---")
    print(df_cleaned.info())
    
    return df_cleaned

# ==============================================================================
# Part 3: Data Analysis and Visualization
# ==============================================================================

def analyze_and_visualize(df_cleaned):
    """
    Performs data analysis and generates visualizations.
    """
    if df_cleaned is None:
        return
        
    # Count papers by publication year
    year_counts = df_cleaned['year'].value_counts().sort_index()
    print("\n--- Papers published by year ---")
    print(year_counts)

    # Identify top journals
    top_journals = df_cleaned[df_cleaned['journal'].notnull()]['journal'].value_counts().head(10)
    print("\n--- Top 10 publishing journals ---")
    print(top_journals)

    # Find most frequent words in titles
    all_titles = ' '.join(df_cleaned['title'].tolist()).lower()
    stopwords = set(['a', 'an', 'the', 'and', 'in', 'of', 'to', 'for', 'with', 'on', 'from', 'as', 'by', 'at', 'with', 'that', 'this', 'is', 'are'])
    words = re.findall(r'\b\w{2,}\b', all_titles)
    filtered_words = [word for word in words if word not in stopwords]
    word_freq = Counter(filtered_words)
    print("\n--- 20 most frequent words in titles ---")
    print(word_freq.most_common(20))

    # --- Create visualizations ---
    plt.style.use('seaborn-v0_8-whitegrid')
    
    # Plot number of publications over time
    plt.figure(figsize=(10, 6))
    year_counts.plot(kind='bar', color='skyblue')
    plt.title('Number of Publications Over Time', fontsize=16)
    plt.xlabel('Publication Year', fontsize=12)
    plt.ylabel('Number of Papers', fontsize=12)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

    # Bar chart of top publishing journals
    plt.figure(figsize=(12, 8))
    top_journals.sort_values().plot(kind='barh', color='lightcoral')
    plt.title('Top 10 Journals Publishing COVID-19 Research', fontsize=16)
    plt.xlabel('Number of Papers', fontsize=12)
    plt.ylabel('Journal Name', fontsize=12)
    plt.tight_layout()
    plt.show()

    # Generate a word cloud of paper titles
    wordcloud = WordCloud(width=800, height=400, background_color='white').generate(all_titles)
    plt.figure(figsize=(10, 8))
    plt.imshow(wordcloud, interpolation='bilinear')
    plt.axis('off')
    plt.title('Word Cloud of Paper Titles', fontsize=16)
    plt.show()

    # Plot distribution of paper counts by source
    source_counts = df_cleaned['source_x'].value_counts()
    plt.figure(figsize=(8, 8))
    plt.pie(source_counts, labels=source_counts.index, autopct='%1.1f%%', startangle=140, colors=plt.cm.Pastel1.colors)
    plt.title('Distribution of Papers by Source', fontsize=16)
    plt.axis('equal')
    plt.show()

# ==============================================================================
# Part 4: Streamlit Application
# ==============================================================================

def run_streamlit_app():
    """
    Builds and runs the Streamlit application.
    To run, save this file as app.py and execute `streamlit run app.py` in your terminal.
    """
    st.set_page_config(layout="wide")
    st.title("CORD-19 Data Explorer 🔍")
    st.write("A simple app to explore and visualize the CORD-19 research dataset.")

    # Data loading and cleaning with caching for performance
    @st.cache_data
    def get_data():
        url = "https://raw.githubusercontent.com/datasets/covid-19/main/data/cord-19-metadata-2020-03-24.csv"
        try:
            response = requests.get(url)
            response.raise_for_status()
            df = pd.read_csv(StringIO(response.text))
        except requests.exceptions.RequestException:
            st.error("Error downloading data. Please check your connection or try again later.")
            st.stop()
        
        df_cleaned = df.dropna(subset=['title', 'publish_time'])
        df_cleaned['publish_time'] = pd.to_datetime(df_cleaned['publish_time'], errors='coerce')
        df_cleaned.dropna(subset=['publish_time'], inplace=True)
        df_cleaned['year'] = df_cleaned['publish_time'].dt.year.astype(int)
        
        return df_cleaned

    df_cleaned = get_data()

    if df_cleaned is not None:
        # --- Interactive Widgets ---
        st.sidebar.header("Filter Data")
        min_year, max_year = int(df_cleaned['year'].min()), int(df_cleaned['year'].max())
        year_range = st.sidebar.slider(
            "Select publication year range",
            min_value=min_year,
            max_value=max_year,
            value=(min_year, max_year)
        )

        filtered_df = df_cleaned[(df_cleaned['year'] >= year_range[0]) & (df_cleaned['year'] <= year_range[1])]

        # --- Display Data and Visualizations ---
        st.subheader("Data Preview")
        st.write(f"Displaying a sample of {len(filtered_df)} papers from {year_range[0]} to {year_range[1]}.")
        st.dataframe(filtered_df[['title', 'authors', 'journal', 'publish_time']].head(10))

        st.subheader("Key Visualizations")
        col1, col2 = st.columns(2)

        with col1:
            st.write("#### Publications by Year")
            year_counts = filtered_df['year'].value_counts().sort_index()
            fig, ax = plt.subplots(figsize=(8, 5))
            year_counts.plot(kind='bar', ax=ax, color='teal')
            ax.set_title('Number of Publications Over Time')
            ax.set_xlabel('Publication Year')
            ax.set_ylabel('Number of Papers')
            plt.xticks(rotation=45)
            st.pyplot(fig)

        with col2:
            st.write("#### Top Publishing Journals")
            top_journals = filtered_df[filtered_df['journal'].notnull()]['journal'].value_counts().head(10)
            fig, ax = plt.subplots(figsize=(8, 5))
            top_journals.sort_values().plot(kind='barh', ax=ax, color='coral')
            ax.set_title('Top 10 Journals')
            ax.set_xlabel('Number of Papers')
            ax.set_ylabel('Journal Name')
            st.pyplot(fig)

        st.write("#### Word Cloud of Paper Titles")
        all_titles = ' '.join(filtered_df['title'].tolist()).lower()
        stopwords = set(['a', 'an', 'the', 'and', 'in', 'of', 'to', 'for', 'with', 'on', 'from', 'as', 'by', 'at', 'with', 'that', 'this', 'is', 'are'])
        wordcloud = WordCloud(width=800, height=400, background_color='white', stopwords=stopwords).generate(all_titles)
        fig, ax = plt.subplots(figsize=(10, 8))
        ax.imshow(wordcloud, interpolation='bilinear')
        ax.axis('off')
        st.pyplot(fig)

# ==============================================================================
# Main execution block
# ==============================================================================
if __name__ == '__main__':
    # To run the full script for analysis and visualization (without Streamlit):
    #
    # df = load_data()
    # if df is not None:
    #     df_cleaned = clean_data(df)
    #     if df_cleaned is not None:
    #         analyze_and_visualize(df_cleaned)

    # To run the Streamlit app:
    # 1. Save this entire script as `app.py`.
    # 2. Open a terminal or command prompt.
    # 3. Navigate to the directory where you saved `app.py`.
    # 4. Run the command: `streamlit run app.py`
    
    # You can comment out the Streamlit part if you only want to run the analysis,
    # or vice-versa.
    
    # By default, this script is set up to be run as a Streamlit app.
    run_streamlit_app()