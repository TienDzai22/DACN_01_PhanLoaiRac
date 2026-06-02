from functools import wraps
from flask import session, redirect, url_for, flash
from utils.db import execute_query

def login_required(f):
    """Decorator to require login for a route"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role for a route"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        
        if session.get('role') != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    """Get current logged-in user data"""
    if 'user_id' not in session:
        return None
    
    user = execute_query(
        "SELECT id, full_name, email, role, avatar, phone, address, bio, green_score, rank_name, created_at FROM users WHERE id = %s",
        (session['user_id'],),
        fetch_one=True
    )
    return user

def check_user_exists(email):
    """Check if user email already exists"""
    user = execute_query(
        "SELECT id FROM users WHERE email = %s",
        (email,),
        fetch_one=True
    )
    return user is not None

def create_user(full_name, email, hashed_password):
    """Create a new user"""
    user_id = execute_query(
        "INSERT INTO users (full_name, email, password) VALUES (%s, %s, %s)",
        (full_name, email, hashed_password),
        commit=True
    )
    return user_id

def verify_user(email, hashed_password):
    """Verify user credentials"""
    user = execute_query(
        "SELECT id, full_name, email, role FROM users WHERE email = %s AND password = %s",
        (email, hashed_password),
        fetch_one=True
    )
    return user