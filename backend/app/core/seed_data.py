"""
Seed database with initial interview questions.
"""
from sqlalchemy.orm import Session
from app.models.question import InterviewQuestion, QuestionCategory, QuestionDifficulty


def seed_interview_questions(db: Session):
    """
    Populate the database with predefined interview questions.
    Only adds questions if none exist.
    """
    # Check if questions already exist
    existing_count = db.query(InterviewQuestion).count()
    if existing_count > 0:
        print(f"Database already contains {existing_count} questions. Skipping seed.")
        return

    questions = [
        # Technical - Easy
        {
            "question_text": "What is the difference between a list and a tuple in Python?",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.EASY,
            "description": "Explain the key differences between lists and tuples in Python.",
            "expected_duration": 90
        },
        {
            "question_text": "Explain what HTTP status codes are and give examples of common ones.",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.EASY,
            "description": "Describe HTTP status codes and their purposes.",
            "expected_duration": 120
        },
        {
            "question_text": "What is Git and why is version control important?",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.EASY,
            "description": "Explain the purpose and importance of version control systems.",
            "expected_duration": 90
        },
        
        # Technical - Medium
        {
            "question_text": "Explain the concept of RESTful APIs and their key principles.",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Describe REST architecture and its principles like statelessness and resource-based URLs.",
            "expected_duration": 150
        },
        {
            "question_text": "What is the difference between SQL and NoSQL databases? When would you use each?",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Compare SQL and NoSQL databases and explain use cases for each.",
            "expected_duration": 180
        },
        {
            "question_text": "Explain the concept of asynchronous programming and give an example of when you would use it.",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Describe async programming and practical use cases.",
            "expected_duration": 150
        },
        {
            "question_text": "What is dependency injection and why is it useful in software development?",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Explain dependency injection pattern and its benefits.",
            "expected_duration": 120
        },
        
        # Technical - Hard
        {
            "question_text": "Explain the CAP theorem and how it applies to distributed systems design.",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.HARD,
            "description": "Describe the CAP theorem (Consistency, Availability, Partition tolerance) and trade-offs.",
            "expected_duration": 180
        },
        {
            "question_text": "How would you design a URL shortening service like bit.ly? Consider scalability and performance.",
            "category": QuestionCategory.TECHNICAL,
            "difficulty": QuestionDifficulty.HARD,
            "description": "System design question about building a scalable URL shortener.",
            "expected_duration": 240
        },
        
        # Behavioral - Easy
        {
            "question_text": "Tell me about yourself and your background in software development.",
            "category": QuestionCategory.BEHAVIORAL,
            "difficulty": QuestionDifficulty.EASY,
            "description": "Brief introduction to your professional background.",
            "expected_duration": 120
        },
        {
            "question_text": "What motivates you to work in technology and software development?",
            "category": QuestionCategory.BEHAVIORAL,
            "difficulty": QuestionDifficulty.EASY,
            "description": "Share your passion and motivation for the field.",
            "expected_duration": 90
        },
        
        # Behavioral - Medium
        {
            "question_text": "Describe a challenging bug you encountered and how you resolved it.",
            "category": QuestionCategory.BEHAVIORAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Share a specific example of problem-solving and debugging.",
            "expected_duration": 150
        },
        {
            "question_text": "Tell me about a time when you had to work with a difficult team member. How did you handle it?",
            "category": QuestionCategory.BEHAVIORAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Demonstrate interpersonal skills and conflict resolution.",
            "expected_duration": 150
        },
        {
            "question_text": "Describe a project where you had to learn a new technology quickly. How did you approach it?",
            "category": QuestionCategory.BEHAVIORAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Show your ability to learn and adapt.",
            "expected_duration": 120
        },
        
        # Situational - Medium
        {
            "question_text": "If you discovered a security vulnerability in production code, what steps would you take?",
            "category": QuestionCategory.SITUATIONAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Demonstrate your approach to handling critical security issues.",
            "expected_duration": 120
        },
        {
            "question_text": "How would you prioritize tasks if you had multiple urgent deadlines at the same time?",
            "category": QuestionCategory.SITUATIONAL,
            "difficulty": QuestionDifficulty.MEDIUM,
            "description": "Show time management and prioritization skills.",
            "expected_duration": 90
        },
        
        # General - Easy
        {
            "question_text": "What are your career goals for the next 3-5 years?",
            "category": QuestionCategory.GENERAL,
            "difficulty": QuestionDifficulty.EASY,
            "description": "Share your professional aspirations.",
            "expected_duration": 90
        },
        {
            "question_text": "What do you consider your greatest professional strength?",
            "category": QuestionCategory.GENERAL,
            "difficulty": QuestionDifficulty.EASY,
            "description": "Highlight your key professional strengths.",
            "expected_duration": 60
        },
    ]

    # Create question objects
    for q_data in questions:
        question = InterviewQuestion(**q_data)
        db.add(question)

    # Commit all questions
    db.commit()
    print(f"Successfully seeded {len(questions)} interview questions.")


def initialize_database(db: Session):
    """
    Main initialization function.
    Seeds the database with initial data.
    """
    print("Starting database initialization...")
    seed_interview_questions(db)
    print("Database initialization complete.")
