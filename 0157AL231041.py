import os
import sys
import random
from datetime import datetime
from collections import OrderedDict

STUDENTS_FILE = 'students.txt'
QUESTIONS_FILE = 'quiz_questions.txt'
RESULTS_FILE = 'quiz_results.txt'

logged_user = None
logged_role = None
QUESTIONS_PER_QUIZ = 8
ADMIN_USERNAME = 'admin'

STUDENT_FIELDS = ['username', 'password', 'role', 'name', 'student_id', 'branch', 'year', 'email', 'phone']
RESULT_FIELDS = ['enrollment_no', 'username', 'category', 'marks', 'total_marks', 'datetime']

def load_delimited_data(filepath, fieldnames, key_field=None):
    if not os.path.exists(filepath):
        return {} if key_field else []

    data = {} if key_field else []
    try:
        with open(filepath, 'r') as f:
            lines = f.readlines()
            for line in lines[1:]:
                line = line.strip()
                if not line:
                    continue
                
                values = line.split('|')
                
                
                if len(values) != len(fieldnames):
                    print(f"Skipping malformed line in {filepath}: {line}")
                    continue

                record = dict(zip(fieldnames, values))
                
                if key_field:
                    if record.get(key_field):
                        data[record[key_field]] = record # pyright: ignore[reportArgumentType, reportCallIssue]
                    else:
                        print(f"Skipping record with missing key_field ('{key_field}') in {filepath}.")
                else:
                    data.append(record) # type: ignore
    except Exception as e:
        print(f"Error loading delimited data from {filepath}: {e}")
    
    return data

def save_delimited_data(filepath, data, fieldnames):
    try:
        with open(filepath, 'w') as f:
            f.write('|'.join(fieldnames) + '\n')
            
            records = list(data.values()) if isinstance(data, dict) else data

            for record in records:
                values = [str(record.get(field, 'N/A')) for field in fieldnames]
                f.write('|'.join(values) + '\n')
    except Exception as e:
        print(f"Error saving delimited data to {filepath}: {e}")

def initialize_data_files():
    default_students = {
        ADMIN_USERNAME: {
            'username': ADMIN_USERNAME,
            'password': 'adminpassword',
            'role': 'admin',
            'name': 'System Admin',
            'student_id': 'N/A', 'branch': 'N/A', 'year': 'N/A', 'email': 'N/A', 'phone': 'N/A'
        }
    }
    if not os.path.exists(STUDENTS_FILE):
        save_delimited_data(STUDENTS_FILE, default_students, STUDENT_FIELDS)

    if not os.path.exists(RESULTS_FILE):
        save_delimited_data(RESULTS_FILE, [], RESULT_FIELDS)

def register():
    students = load_delimited_data(STUDENTS_FILE, STUDENT_FIELDS, 'username')
    print("\n--- Student Registration ---")
    
    while True:
        username = input("Enter a unique username: ").strip()
        if username in students:
            print("Username already exists. Please try a different one.")
        elif username == ADMIN_USERNAME:
            print("Username reserved for admin. Choose another.")
        elif not username:
            print("Username cannot be empty.")
        else:
            break

    password = input("Enter a password: ")
    name = input("Enter your full name: ")
    student_id = input("Enter your Student ID/Enrollment No.: ")
    branch = input("Enter your Branch (e.g., CSE, ME, ECE): ")
    year = input("Enter your current year of study: ")
    email = input("Enter your email address: ")
    phone = input("Enter your phone number: ")
    
    students[username] = { # type: ignore
        'username': username,
        'password': password,
        'role': 'user',
        'name': name,
        'student_id': student_id,
        'branch': branch,
        'year': year,
        'email': email,
        'phone': phone,
    }
    save_delimited_data(STUDENTS_FILE, students, STUDENT_FIELDS)
    print(f"\nRegistration successful for {name} ({username})!")
    main_menu()

def login():
    global logged_user, logged_role

    if logged_user:
        print(f"You are already logged in as {logged_user} ({logged_role}). Please log out first.")
        return
    
    print("\n--- Login ---")
    students = load_delimited_data(STUDENTS_FILE, STUDENT_FIELDS, 'username')
    username = input("Enter your username: ").strip()
    password = input("Enter your password: ")

    user = students.get(username) # type: ignore

    if user and user['password'] == password:
        logged_user = username
        logged_role = user.get('role', 'user')
        print(f"\nWelcome back, {user['name']}! You are logged in as {logged_role.upper()}.")
        quiz_menu()
    else:
        print("Invalid username or password.")
        main_menu()

def logout():
    global logged_user, logged_role
    if logged_user:
        students = load_delimited_data(STUDENTS_FILE, STUDENT_FIELDS, 'username')
        user_name = students.get(logged_user, {}).get('name', logged_user) # type: ignore
        print(f"\nGoodbye, {user_name}! You have been logged out.")
        logged_user = None
        logged_role = None
    else:
        print("\nNo user is currently logged in.")
    main_menu()

def load_questions():
    questions = {}
    if not os.path.exists(QUESTIONS_FILE):
        return {}

    try:
        with open(QUESTIONS_FILE, 'r') as f:
            content = f.read().strip()
            blocks = content.split('---')

            for block in blocks:
                block = block.strip()
                if not block:
                    continue

                lines = block.split('\n')
                category = None
                question_data = {}
                options = OrderedDict()
                
                for line in lines:
                    if line.startswith('CATEGORY:'):
                        category = line.split(': ', 1)[1].strip()
                        if category not in questions:
                            questions[category] = []
                    elif line.startswith('Q:'):
                        question_data['q'] = line.split(': ', 1)[1].strip()
                    elif line.startswith('O'):
                        option_text = line.split(': ', 1)[1].strip()
                        options[line.split(':')[0]] = option_text
                    elif line.startswith('A:'):
                        question_data['answer'] = line.split(': ', 1)[1].strip()

                if category and question_data and 'answer' in question_data:
                    question_data['options'] = list(options.values())
                    questions[category].append(question_data)

    except Exception as e:
        print(f"Error loading questions from {QUESTIONS_FILE}: {e}")
        
    return questions

def select_quiz_category(questions):
    print("\n--- Select Quiz Category () ---")
    categories = list(questions.keys())
    
    if not categories:
        print("No quiz categories available.")
        return None

    for i, cat in enumerate(categories):
        print(f"{i + 1}. {cat} ({len(questions[cat])} questions available)")
    
    while True:
        try:
            choice = input(f"Enter your choice (1-{len(categories)}): ")
            choice_index = int(choice) - 1
            if 0 <= choice_index < len(categories):
                return categories[choice_index]
            else:
                print("Invalid choice.")
        except ValueError:
            print("Invalid input. Please enter a number.")

def attempt_quiz():
    if not logged_user or logged_role != 'user':
        print("You must be logged in as a student to attempt a quiz.")
        quiz_menu()
        return

    questions_data = load_questions()
    category = select_quiz_category(questions_data)

    if not category:
        quiz_menu()
        return

    available_questions = questions_data.get(category, [])
    if not available_questions:
        print(f"No questions available for the '{category}' category. Please add questions to the quiz_questions.txt file.")
        quiz_menu()
        return
        
    if len(available_questions) < QUESTIONS_PER_QUIZ:
        print(f"Warning: Only {len(available_questions)} questions found for {category}. The quiz will proceed with all available questions.")
        quiz_set = available_questions
    else:
        random.shuffle(available_questions)
        quiz_set = available_questions[:QUESTIONS_PER_QUIZ]

    total_questions = len(quiz_set)
    score = 0
    
    print(f"\n--- Starting {category} Quiz ({total_questions} questions) ---")

    for i, q in enumerate(quiz_set):
        print(f"\nQuestion {i + 1}/{total_questions}: {q['q']}")
        
        options_map = {chr(65 + j): opt for j, opt in enumerate(q['options'])}
        
        for letter, option in options_map.items():
            print(f"  {letter}. {option}")

        while True:
            user_input = input("Your answer: ").strip().upper()
            if user_input in options_map:
                break
            else:
                print("Invalid input. Please choose a valid option letter (e.g., A, B, C).")

        if options_map.get(user_input) == q['answer']:
            print("Correct!")
            score += 1
        else:
            correct_letter = next((k for k, v in options_map.items() if v == q['answer']), 'N/A')
            print(f"Incorrect. The correct answer was {correct_letter}. ({q['answer']})")

    results = load_delimited_data(RESULTS_FILE, RESULT_FIELDS)
    student_data = load_delimited_data(STUDENTS_FILE, STUDENT_FIELDS, 'username').get(logged_user, {}) # type: ignore
    
    new_result = {
        'enrollment_no': student_data.get('student_id', logged_user),
        'username': logged_user,
        'category': category,
        'marks': str(score),
        'total_marks': str(total_questions),
        'datetime': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    results.append(new_result) # type: ignore
    save_delimited_data(RESULTS_FILE, results, RESULT_FIELDS)

    print("\n--- Quiz Complete ---")
    print(f"Final Score: {score}/{total_questions}")
    print("Your score has been recorded.")
    quiz_menu()

def show_scorecard():
    print("\n--- Quiz Scorecard ---")
    results = load_delimited_data(RESULTS_FILE, RESULT_FIELDS)
    
    if logged_role == 'admin':
        print("\n--- ADMIN VIEW: ALL QUIZ RESULTS ---")
        if not results:
            print("No quiz results recorded yet.")
            quiz_menu()
            return
            
        print(f"{'Enrollment No.':<18} {'Category':<10} {'Score':<15} {'Date/Time':<20} {'User':<10}")
        print("-" * 75)
        for r in results:
            score_str = f"{r['marks']}/{r['total_marks']}"
            print(f"{r['enrollment_no']:<18} {r['category']:<10} {score_str:<15} {r['datetime']:<20} {r['username']:<10}")
            
    elif logged_role == 'user':
        user_results = [r for r in results if r['username'] == logged_user]
        
        if not user_results:
            print("You have not completed any quizzes yet.")
            quiz_menu()
            return

        print(f"Score History for {logged_user}:")
        print(f"{'Date/Time':<20} {'Category':<10} {'Score':<15}")
        print("-" * 45)
        for r in user_results:
            score_str = f"{r['marks']}/{r['total_marks']}"
            print(f"{r['datetime']:<20} {r['category']:<10} {score_str:<15}")

    else:
        print("You must be logged in to view scores.")

    quiz_menu()

def view_profile():
    print("\n--- User Profile ---")
    if not logged_user:
        print("No user is currently logged in.")
        quiz_menu()
        return
        
    students = load_delimited_data(STUDENTS_FILE, STUDENT_FIELDS, 'username')
    profile = students.get(logged_user) # type: ignore

    if not profile or profile.get('role') == 'admin':
        print(f"Profile for {logged_user} not found or is admin (limited profile).")
        quiz_menu()
        return

    print(f"Username:        {logged_user}")
    print(f"Full Name:       {profile['name']}")
    print(f"Role:            {profile['role'].upper()}")
    print(f"Enrollment No:   {profile['student_id']}")
    print(f"Branch:          {profile['branch']}")
    print(f"Year:            {profile['year']}")
    print(f"Email:           {profile['email']}")
    print(f"Contact (Phone): {profile['phone']}")
    quiz_menu()

def update_profile():
    if not logged_user or logged_role != 'user':
        print("You must be logged in as a student to update your profile.")
        quiz_menu()
        return
        
    students = load_delimited_data(STUDENTS_FILE, STUDENT_FIELDS, 'username')
    profile = students[logged_user] # type: ignore

    print("\n--- Update Profile  ---")
    print("Select the detail you want to update:")
    
    fields = {
        '1': ('name', 'Full Name'),
        '2': ('email', 'Email'),
        '3': ('phone', 'Contact (Phone)'),
        '4': ('branch', 'Branch'),
        '5': ('year', 'Year of Study'),
        '6': ('password', 'Password'),
    }

    for key, (field, label) in fields.items():
        current = profile.get(field, 'N/A')
        print(f"{key}. {label} (current: {current})")
    print("7. Back to Quiz Menu")

    choice = input("Enter your choice (1-7): ")

    if choice in fields:
        field, label = fields[choice]
        new_value = input(f"Enter new {label.lower()}: ")
        profile[field] = new_value
        save_delimited_data(STUDENTS_FILE, students, STUDENT_FIELDS)
        print(f"\n{label} updated successfully!")
    elif choice == '7':
        pass
    else:
        print("Invalid choice.")
        
    quiz_menu()

def quiz_menu():
    global logged_role
    print("\n============================")
    print("      Quiz System Menu      ")
    print("============================")
    
    if logged_role == 'admin':
        print("Logged in as ADMIN.")
        response = input('''
            1. View All Quiz Scorecard
            2. Logout 
            3. Back to Main Menu

                Select option 1/2/3: ''')
        
        if response == '1':
            show_scorecard()
        elif response == '2':
            logout()
        elif response == '3':
            main_menu()
        else:
            print("\nInvalid Choice.")
            quiz_menu()
            
    elif logged_role == 'user':
        students = load_delimited_data(STUDENTS_FILE, STUDENT_FIELDS, 'username')
        user_name = students.get(logged_user, {}).get('name', logged_user) # type: ignore
        print(f"Logged in as {user_name}.")
        response = input('''
            1. Attempt Quiz 
            2. View My Scorecard 
            3. Update Profile 
            4. View Profile 
            5. Logout 
            6. Back to Main Menu

                Select option 1/2/3/4/5/6: ''')
        
        if response == '1':
            attempt_quiz()
        elif response == '2':
            show_scorecard()
        elif response == '3':
            update_profile()
        elif response == '4':
            view_profile()
        elif response == '5':
            logout()
        elif response == '6':
            main_menu()
        else:
            print("\nInvalid Choice.")
            quiz_menu()
            
    else:
        print("Error: Not logged in. Returning to Main Menu.")
        main_menu()

def main_menu():
    print("\n============================")
    print("     Main Application Menu    ")
    print("============================")
    response = input('''
        Choose an option:
        1. Registration (1)
        2. Login (2)
        3. Enter Quiz System (3)
        4. Exit (4)

            Select option 1/2/3/4: ''')

    if response == '1':
        register()
    elif response == '2':
        login()
    elif response == '3':
        if logged_user:
            quiz_menu()
        else:
            print("\nPlease log in first to access the Quiz System.")
            login()
    elif response == '4':
        terminate()
    else:
        print("\nInvalid Choice. Please select a correct option.")
        main_menu()

def terminate():
    print("\nThank you for using the Quiz Application. Exiting now.")
    sys.exit(0)

if __name__ == "__main__":
    initialize_data_files()
    main_menu()
