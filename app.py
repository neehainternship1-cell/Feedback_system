from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import joblib
import matplotlib.pyplot as plt
import io
import base64
import pandas as pd
import re
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# Load the trained model and vectorizer
try:
    model = joblib.load('models/MultinomialNB_classifier.pkl')
    vectorizer = joblib.load('models/TfidfVectorizer.pkl') 
except FileNotFoundError:
    print("Model or vectorizer file not found. Please train the model first.")
    model = None
    vectorizer = None

def init_db():
    conn = sqlite3.connect('user_data.db')
    c = conn.cursor()
    # Create users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    # Create feedback table with the 'rating' column
    c.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY,
            feedback_text TEXT NOT NULL,
            sentiment INTEGER NOT NULL,
            department TEXT NOT NULL,
            rating INTEGER NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Create questions table for Q&A
    c.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY,
            question_text TEXT NOT NULL
        )
    ''')
    # Insert the 15 questions if they don't exist
    questions_count = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    if questions_count == 0:
        questions = [
            ("How satisfied are you with the course content?",),
            ("How well did the instructor explain concepts?",),
            ("Was the pace of the lectures appropriate?",),
            ("How helpful was the provided study material?",),
            ("Did the course help you achieve your learning goals?",),
            ("How challenging were the assignments?",),
            ("Was the feedback on assignments timely and useful?",),
            ("How accessible was the instructor for questions?",),
            ("How well did the course use technology for learning?",),
            ("How relevant is the course to your career path?",),
            ("Would you recommend this course to other students?",),
            ("How fair was the grading system?",),
            ("How well did the course manage group projects?",),
            ("Was the overall learning environment positive?",),
            ("How satisfied are you with the course overall?",)
        ]
        c.executemany("INSERT INTO questions (question_text) VALUES (?)", questions)

    # Create a new table to store student answers (Updated to include nlp_sentiment)
    c.execute('''
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY,
            student_id INTEGER,
            question_id INTEGER,
            answer_text TEXT,
            sentiment TEXT NOT NULL,
            nlp_sentiment TEXT,  
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    ''')

    # Insert a sample user for testing
    c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)", ('student1', 'password', 'student'))
    c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)", ('admin1', 'password', 'admin'))
    
    conn.commit()
    conn.close()

@app.route('/')
def home():
    if 'logged_in' in session:
        if session['role'] == 'student':
            return redirect(url_for('student_dashboard'))
        elif session['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('user_data.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['logged_in'] = True
            session['user_id'] = user[0]
            session['role'] = user[3]
            if user[3] == 'student':
                return redirect(url_for('student_dashboard'))
            else:
                return redirect(url_for('admin_dashboard'))
        return "Invalid credentials"
    return render_template('login.html')

@app.route('/student_dashboard')
def student_dashboard():
    if 'logged_in' in session and session['role'] == 'student':
        conn = sqlite3.connect('user_data.db')
        c = conn.cursor()
        c.execute("SELECT * FROM questions")
        questions = c.fetchall()
        conn.close()
        return render_template('student_dashboard.html', questions=questions)
    return redirect(url_for('login'))

@app.route('/submit_all_feedback', methods=['POST'])
def submit_all_feedback():
    if 'logged_in' in session and session['role'] == 'student':
        student_id = session.get('user_id')
        conn = sqlite3.connect('user_data.db')
        c = conn.cursor()

        # Handle General Feedback
        feedback_text = request.form['feedback_text']
        department = request.form['department']
        rating = int(request.form['rating'])
        if rating <= 2:
            sentiment_score = -1
        elif rating == 3:
            sentiment_score = 0
        else:
            sentiment_score = 1
        c.execute("INSERT INTO feedback (feedback_text, sentiment, department, rating) VALUES (?, ?, ?, ?)",
                  (feedback_text, sentiment_score, department, rating))

        # Handle Q&A Feedback with NLP Prediction
        for question_id in range(1, 16):
            answer_key = f'q{question_id}'
            sentiment_key = f'sentiment_q{question_id}'
            answer_text = request.form.get(answer_key)
            sentiment_text = request.form.get(sentiment_key)
            
            # Default value if no text is provided or model is missing
            nlp_predicted_sentiment = 'N/A'
            
            # --- START NLP PREDICTION LOGIC ---
            if answer_text and model and vectorizer:
                # 1. Preprocess the text (matching the logic in train_model.py)
                text_to_predict = re.sub(r'[^a-z\s]', '', answer_text.lower())
                
                if text_to_predict.strip():
                    # 2. Vectorize and Predict
                    vectorized_text = vectorizer.transform([text_to_predict])
                    prediction = model.predict(vectorized_text)[0] # Will be 1 (Positive) or -1 (Negative)
                    
                    # 3. Convert numerical prediction to a readable string
                    if prediction == 1:
                        nlp_predicted_sentiment = 'Positive'
                    elif prediction == -1:
                        nlp_predicted_sentiment = 'Negative'
                    else:
                        nlp_predicted_sentiment = 'Neutral' # Fallback
                
            # --- END NLP PREDICTION LOGIC ---

            if answer_text or sentiment_text:
                # Insert the student's text, their selected sentiment, AND the predicted sentiment
                c.execute("INSERT INTO answers (student_id, question_id, answer_text, sentiment, nlp_sentiment) VALUES (?, ?, ?, ?, ?)",
                          (student_id, question_id, answer_text, sentiment_text, nlp_predicted_sentiment))
        
        conn.commit()
        conn.close()
        return render_template('thank_you.html')
    return redirect(url_for('login'))


@app.route('/admin_dashboard')
def admin_dashboard():
    if 'logged_in' in session and session['role'] == 'admin':
        conn = sqlite3.connect('user_data.db')
        df = pd.read_sql_query("SELECT * FROM feedback", conn)
        conn.close()

        total_feedback = len(df)
        
        # Check if there's any feedback data to display
        if total_feedback == 0:
            return render_template('admin_dashboard.html', total_feedback=0, combined_chart_url=None, feedback_data=[])

        # Calculate average sentiment for each department
        department_sentiment = df.groupby('department')['sentiment'].mean().reset_index()

        # Define colors based on sentiment score
        colors = []
        for score in department_sentiment['sentiment']:
            # Use three categories for color
            if score > 0.5:
                colors.append('#4CAF50')  # Positive: green
            elif score < 0.5 and score >= 0:
                colors.append('#FFC107')  # Average/Neutral: yellow
            else:
                colors.append('#F44336')  # Negative: red

        # Generate a single bar chart for department sentiment
        plt.figure(figsize=(10, 6))
        plt.bar(department_sentiment['department'], department_sentiment['sentiment'], color=colors)
        
        plt.title('Average Sentiment by Department')
        plt.xlabel('Department')
        plt.ylabel('Average Sentiment Score')
        plt.xticks(rotation=45, ha='right')
        plt.grid(axis='y', linestyle='--')
        plt.tight_layout()

        # Save the combined chart to a BytesIO object
        combined_chart = io.BytesIO()
        plt.savefig(combined_chart, format='png')
        plt.close()
        combined_chart.seek(0)
        combined_chart_url = base64.b64encode(combined_chart.getvalue()).decode('utf8')

        return render_template('admin_dashboard.html', 
                               total_feedback=total_feedback,
                               feedback_data=df.to_dict('records'),
                               combined_chart_url=combined_chart_url)

    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('role', None)
    session.pop('user_id', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    # Make sure the database exists
    init_db()
    app.run(debug=True)