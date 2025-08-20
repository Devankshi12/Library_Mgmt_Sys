from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import csv
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-123'  # Change this to a secure secret key
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///library.db'
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    admin_requested = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=True)  # Regular users are auto-approved
    borrowed_books = db.relationship('BorrowRecord', backref='user', lazy=True)

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.String(10), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    isbn = db.Column(db.String(13), unique=True)
    category = db.Column(db.String(50), nullable=False)
    cabinet = db.Column(db.Integer)
    rack = db.Column(db.Integer)
    row = db.Column(db.Integer)
    status = db.Column(db.String(20), default='Present')
    quantity = db.Column(db.Integer, default=1)
    available = db.Column(db.Integer, default=1)
    borrow_records = db.relationship('BorrowRecord', backref='book', lazy=True)

class BorrowRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    borrow_date = db.Column(db.DateTime, nullable=False)
    return_date = db.Column(db.DateTime)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def home():
    books = Book.query.all()
    return render_template('home.html', books=books)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')
        
        # Here you would typically send an email or save to database
        # For now, we'll just show a success message
        flash('Thank you for your message! We will get back to you soon.', 'success')
        return redirect(url_for('contact'))
    
    return render_template('contact.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('home'))
        flash('Invalid username or password')
    return render_template('login.html')

@app.route('/admin/book/update_status/<int:book_id>', methods=['POST'])
@login_required
def admin_update_book_status(book_id):
    if not current_user.is_admin:
        flash('Only administrators can update book status.')
        return redirect(url_for('admin_books'))
    
    book = Book.query.get_or_404(book_id)
    new_status = request.form.get('status')
    
    if new_status in ['Present', 'Checked Out', 'Under Maintenance', 'Lost']:
        old_status = book.status
        book.status = new_status
        
        # Update available quantity based on status
        if new_status in ['Under Maintenance', 'Lost']:
            book.available = max(0, book.available - 1)
        elif old_status in ['Under Maintenance', 'Lost'] and new_status == 'Present':
            book.available = min(book.quantity, book.available + 1)
            
        db.session.commit()
        flash(f'Book status updated to {new_status}')
    else:
        flash('Invalid status')
    
    return redirect(url_for('admin_books'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered')
            return redirect(url_for('register'))
            
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            is_admin=False,  # Always false initially
            admin_requested=role == 'admin',
            is_approved=role != 'admin'  # Only regular users are auto-approved
        )
        db.session.add(user)
        db.session.commit()
        
        if role == 'admin':
            flash('Your administrator account request has been submitted and is pending approval.')
        else:
            flash('Registration successful! You can now login.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

# Admin routes
@app.route('/admin/books')
@login_required
def admin_books():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    books = Book.query.all()
    return render_template('admin_books.html', books=books)

@app.route('/admin/book/add', methods=['GET', 'POST'])
@login_required
def add_book():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    if request.method == 'POST':
        # Generate a unique book_id (format: B followed by 3 digits)
        last_book = Book.query.order_by(Book.book_id.desc()).first()
        if last_book and last_book.book_id.startswith('B'):
            last_num = int(last_book.book_id[1:])
            new_num = last_num + 1
        else:
            new_num = 1
        book_id = f'B{new_num:03d}'  # Pad with zeros to make it 3 digits

        book = Book(
            book_id=book_id,
            title=request.form.get('title'),
            author=request.form.get('author'),
            isbn=request.form.get('isbn'),
            category=request.form.get('category'),
            cabinet=request.form.get('cabinet'),
            rack=request.form.get('rack'),
            row=request.form.get('row'),
            quantity=int(request.form.get('quantity', 1)),
            available=int(request.form.get('quantity', 1)),
            status='Present'
        )
        try:
            db.session.add(book)
            db.session.commit()
            flash('Book added successfully')
            return redirect(url_for('admin_books'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding book: {str(e)}')
            return redirect(url_for('add_book'))
    return render_template('add_book.html')

@app.route('/admin/book/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
    
    book = Book.query.get_or_404(book_id)
    if request.method == 'POST':
        book.title = request.form.get('title')
        book.author = request.form.get('author')
        
        # Handle ISBN properly
        isbn = request.form.get('isbn')
        if isbn and isbn.strip():  # Only update ISBN if it's not empty
            book.isbn = isbn.strip()
            
        # Get the new quantity and update available books
        new_quantity = int(request.form.get('quantity', 1))
        if new_quantity < 0:
            flash('Quantity cannot be negative', 'error')
            return render_template('edit_book.html', book=book)
            
        quantity_difference = new_quantity - book.quantity
        book.quantity = new_quantity
        book.available = max(0, book.available + quantity_difference)  # Ensure available doesn't go negative
        
        try:
            db.session.commit()
            flash('Book updated successfully', 'success')
            return redirect(url_for('admin_books'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating book. Please check the ISBN is unique.', 'error')
            return render_template('edit_book.html', book=book)
            
    return render_template('edit_book.html', book=book)

@app.route('/admin/book/delete/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
    
    book = Book.query.get_or_404(book_id)
    if book.quantity != book.available:
        flash('Cannot delete book while it is borrowed')
        return redirect(url_for('admin_books'))
    
    db.session.delete(book)
    db.session.commit()
    flash('Book deleted successfully')
    return redirect(url_for('admin_books'))

@app.route('/book/borrow/<int:book_id>', methods=['POST'])
@login_required
def borrow_book(book_id):
    book = Book.query.get_or_404(book_id)
    if book.available > 0:
        borrow_record = BorrowRecord(
            user_id=current_user.id,
            book_id=book_id,
            borrow_date=datetime.now()
        )
        book.available -= 1
        db.session.add(borrow_record)
        db.session.commit()
        flash('Book borrowed successfully')
    else:
        flash('Book is not available')
    return redirect(url_for('home'))

@app.route('/my-books')
@login_required
def my_books():
    borrowed_books = BorrowRecord.query.filter_by(
        user_id=current_user.id,
        return_date=None
    ).all()
    return render_template('my_books.html', borrowed_books=borrowed_books)

@app.route('/book/return/<int:borrow_id>', methods=['POST'])
@login_required
def return_book(borrow_id):
    borrow_record = BorrowRecord.query.get_or_404(borrow_id)
    if borrow_record.user_id != current_user.id:
        flash('Unauthorized action')
        return redirect(url_for('my_books'))
    
    borrow_record.return_date = datetime.now()
    borrow_record.book.available += 1
    db.session.commit()
    flash('Book returned successfully')
    return redirect(url_for('my_books'))

@app.route('/admin/users')
@login_required
def admin_users():
    if not current_user.is_admin:
        flash('Access denied.')
        return redirect(url_for('home'))
    users = User.query.all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/approve_user/<int:user_id>', methods=['POST'])
@login_required
def approve_user(user_id):
    if not current_user.is_admin:
        flash('Access denied.')
        return redirect(url_for('home'))
    
    user = User.query.get_or_404(user_id)
    if user.admin_requested:
        user.is_admin = True
        user.is_approved = True
        db.session.commit()
        flash(f'User {user.username} has been approved as administrator.')
    return redirect(url_for('admin_users'))

@app.route('/admin/reject_user/<int:user_id>', methods=['POST'])
@login_required
def reject_user(user_id):
    if not current_user.is_admin:
        flash('Access denied.')
        return redirect(url_for('home'))
    
    user = User.query.get_or_404(user_id)
    if user.admin_requested:
        user.admin_requested = False
        user.is_approved = True  # Approve as regular user
        db.session.commit()
        flash(f'User {user.username} has been rejected as administrator but approved as regular user.')
    return redirect(url_for('admin_users'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if not current_user.is_admin:
        flash('Access denied.')
        return redirect(url_for('home'))
    
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete your own account.')
        return redirect(url_for('admin_users'))
    
    # Delete associated borrow records
    BorrowRecord.query.filter_by(user_id=user.id).delete()
    # Delete the user
    db.session.delete(user)
    db.session.commit()
    flash(f'User {user.username} has been deleted.')
    return redirect(url_for('admin_users'))

@app.route('/dashboard')
@login_required
def dashboard():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.')
        return redirect(url_for('home'))
    return render_template('dashboard.html')

def init_db():
    with app.app_context():
        db.create_all()
        
        # Create admin user if it doesn't exist
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@library.com',
                password_hash=generate_password_hash('admin123'),
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()
        
        # Import books from CSV if the books table is empty
        if Book.query.count() == 0 and os.path.exists('combined_library_dataset.csv'):
            with open('combined_library_dataset.csv', 'r') as file:
                csv_reader = csv.DictReader(file)
                unique_books = {}
                for row in csv_reader:
                    book_id = row['Book_ID']
                    if book_id not in unique_books:
                        unique_books[book_id] = {
                            'book_id': book_id,
                            'title': row['Title'],
                            'author': row['Author'],
                            'category': row['Category'],
                            'cabinet': int(row['Cabinet']),
                            'rack': int(row['Rack']),
                            'row': int(row['Row']),
                            'status': row['Status'],
                            'quantity': 1,
                            'available': 1 if row['Status'] == 'Present' else 0
                        }
                
                for book_data in unique_books.values():
                    book = Book(**book_data)
                    db.session.add(book)
                
                db.session.commit()

if __name__ == '__main__':
    init_db()
    app.run(debug=True) 