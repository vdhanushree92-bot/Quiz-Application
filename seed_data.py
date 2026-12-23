from database import get_db,init_db

sample_questions = [
    (1, "Which keyword defines a function in Python?",
     "function", "def", "fun", "define", "B"),

    (1, "Which data type stores True or False?",
     "int", "str", "bool", "list", "C"),

    (2, "Which keyword is used to create a class in Java?",
     "class", "define", "struct", "object", "A"),

    (2, "Which method is the entry point of a Java program?",
     "start()", "run()", "main()", "init()", "C"),

    (3, "Which function prints output in C?",
     "input()", "printf()", "print()", "display()", "B"),

    (3, "Which symbol ends a C statement?",
     ".", ",", ";", ":", "C"),

    (4, "What is the capital of India?",
     "Mumbai", "New Delhi", "Chennai", "Kolkata", "B"),

    (4, "Which planet is known as the Red Planet?",
     "Earth", "Venus", "Mars", "Jupiter", "C")
]
init_db()
db = get_db()

for question in sample_questions:
    db.execute("""
        INSERT INTO questions(
            category_id, question, option_a, option_b,
            option_c, option_d, correct_answer
        )
        SELECT ?,?,?,?,?,?,?
        WHERE NOT EXISTS (
            SELECT 1 FROM questions
            WHERE category_id=? AND question=?
        )
    """, question + (question[0], question[1]))

db.commit()
db.close()

print("Sample questions added successfully.")