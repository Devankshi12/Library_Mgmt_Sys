# Library_Mgmt_Sys
## 🔗 Live Demo
Check out the live project: [Library Management System]([https://your-app-name.onrender.com])


📚 Library Management System
A web-based Library Management System built with Flask, SQLAlchemy, and SQLite. This system allows users to register, borrow and return books, while administrators can manage books and users through a dedicated admin dashboard.

🚀 Features
👤 User Functionality
Register as a student or request admin access
Login/logout system using Flask-Login
Browse available books
Borrow a book (if available)
View borrowed books and return them

🛠 Admin Functionality
Approve or reject admin requests
Add, edit, or delete books
View all users and their roles
Access to a dashboard panel

📦 CSV Import
On first run, the system loads books from combined_library_dataset.csv (if available)

🧱 Tech Stack
Backend: Python, Flask, Flask-Login, Flask-WTF, SQLAlchemy
Database: SQLite
Frontend: HTML, CSS (Jinja2 templating)
Extras: Flask-CORS for deployment, Werkzeug security

/project-root
│
├── app.py                  # Main Flask application
├── requirements.txt        # Project dependencies
├── combined_library_dataset.csv  # (Optional) Initial book data
├── /templates              # Jinja2 HTML templates
│   ├── home.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── my_books.html
│   ├── admin_books.html
│   ├── add_book.html
│   ├── edit_book.html
│   ├── admin_users.html
├── /static   

🛠 Setup Instructions
1. 🔧 Clone the Repo
git clone https://github.com/Devankshi12/Library_Mgmt_Sys.git
cd library-management-system

2. 📦 Create Virtual Environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

3. 📥 Install Dependencies
 pip install -r requirements.txt

5. ▶ Run the App
 python app.py
🌐 Deployment Notes
On Render or Replit:
Add CORS support:
from flask_cors import CORS
CORS(app)

Ensure SQLite database can be written to or change to PostgreSQL if needed

📌 To-Do (Suggestions)
Add pagination and search for books
Email notifications for due books
Book cover images
Role-based dashboard stats
REST API version (optional)


