import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
import joblib
import os
import re

def train_model():
    # 1. Load the dataset from the 'data' folder
    try:
        # Use pd.read_csv to read the .csv file
        df = pd.read_csv('data/my_training_data.csv')
        print("Dataset loaded successfully.")
    except FileNotFoundError:
        print("Error: The dataset file was not found. Please check the file path and name.")
        return
    except Exception as e:
        print(f"Error reading the file: {e}")
        print("Please ensure your file is a valid CSV (.csv) file.")
        return

    # 2. Preprocess the data and select the 'text' and 'target' columns
    if 'text' not in df.columns or 'target' not in df.columns:
        print("Error: The required 'text' or 'target' columns were not found in the dataset.")
        print("Please check your CSV file's column names and update the script accordingly.")
        return

    df = df[['text', 'target']].copy()
    df['target'] = df['target'].replace({0: -1, 1: 1})

    def preprocess_text(text):
        if isinstance(text, str):
            text = text.lower()
            text = re.sub(r'[^a-z\s]', '', text)
            return text
        return ""

    df['text'] = df['text'].apply(preprocess_text)

    # 3. Split the data
    X_train, X_test, y_train, y_test = train_test_split(df['text'], df['target'], test_size=0.2, random_state=42)

    # 4. Train the vectorizer and model
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=10000)
    X_train_vectorized = vectorizer.fit_transform(X_train)

    model = MultinomialNB()
    model.fit(X_train_vectorized, y_train)

    # 5. Save the trained model and vectorizer
    if not os.path.exists('models'):
        os.makedirs('models')

    joblib.dump(model, 'models/MultinomialNB_classifier.pkl')
    joblib.dump(vectorizer, 'models/TfidfVectorizer.pkl')

    print("Model and vectorizer trained and saved successfully in the 'models' directory.")
    print(f"Model Accuracy on Test Set: {model.score(vectorizer.transform(X_test), y_test):.2f}")

if __name__ == '__main__':
    train_model()