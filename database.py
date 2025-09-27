import sqlite3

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
            rating INTEGER, 
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create a new table for questions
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

    # Create a new table to store student answers
    c.execute('''
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY,
            student_id INTEGER,
            question_id INTEGER,
            answer_text TEXT,
            sentiment TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    ''')
    
    # Check if a default admin user exists, and create one if not
    c.execute("SELECT * FROM users WHERE username = 'admin'")
    if c.fetchone() is None:
        c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                  ('admin', 'adminpass', 'admin'))

    # Check if a default student user exists
    c.execute("SELECT * FROM users WHERE username = 'student'")
    if c.fetchone() is None:
        c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                  ('student', 'studentpass', 'student'))

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()