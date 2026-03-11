from flask import Flask, render_template, request, redirect, url_for, flash, session
from models import db, Admin, Student, LeaveRequest
from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(basedir, "instance", "database.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Create tables and default data
with app.app_context():
    db.create_all()
    
    # Create default admin if not exists
    if not Admin.query.filter_by(username='admin').first():
        admin = Admin(username='admin', password=generate_password_hash('admin123'))
        db.session.add(admin)
    
    # Create sample student if not exists
    if not Student.query.filter_by(roll_no='STU001').first():
        student = Student(
            roll_no='STU001',
            name='Abc Example',
            email='abc@example.com',
            password=generate_password_hash('123456')
        )
        db.session.add(student)
    
    db.session.commit()

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        roll_no = request.form['roll_no']
        password = request.form['password']
        
        student = Student.query.filter_by(roll_no=roll_no).first()
        if student and check_password_hash(student.password, password):
            session['student_id'] = student.roll_no
            session['student_name'] = student.name
            session['user_type'] = 'student'
            return redirect(url_for('leave_form'))
        flash('Invalid credentials!')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        roll_no = request.form['roll_no']
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        # Check if student already exists
        if Student.query.filter_by(roll_no=roll_no).first():
            flash('Roll number already registered!')
            return redirect(url_for('signup'))
        
        # Create new student
        new_student = Student(
            roll_no=roll_no,
            name=name,
            email=email,
            password=generate_password_hash(password)
        )
        db.session.add(new_student)
        db.session.commit()
        
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/leave_form', methods=['GET', 'POST'])
def leave_form():
    if 'student_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        leave = LeaveRequest(
            student_roll_no=session['student_id'],
            from_date=date.fromisoformat(request.form['from_date']),
            to_date=date.fromisoformat(request.form['to_date']),
            reason=request.form['reason']
        )
        db.session.add(leave)
        db.session.commit()
        flash('Leave request submitted successfully!')
        return redirect(url_for('leave_form'))
    
    return render_template('leave_form.html', student_name=session['student_name'])

@app.route('/my_leaves')
def my_leaves():
    if 'student_id' not in session:
        return redirect(url_for('login'))
    
    leaves = LeaveRequest.query.filter_by(student_roll_no=session['student_id']).all()
    return render_template('my_leaves.html', leaves=leaves)

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session['user_type'] = 'admin'
            return redirect(url_for('admin_dashboard'))
        flash('Invalid admin credentials!')
    
    return render_template('admin_login.html')

@app.route('/admin')
def admin_dashboard():
    if session.get('user_type') != 'admin':
        return redirect(url_for('admin_login'))
    
    leaves = LeaveRequest.query.all()
    return render_template('admin_dashboard.html', leaves=leaves)

@app.route('/approve/<int:leave_id>')
def approve(leave_id):
    if session.get('user_type') != 'admin':
        return redirect(url_for('admin_login'))
    
    leave = LeaveRequest.query.get_or_404(leave_id)
    leave.status = 'Approved'
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/reject/<int:leave_id>')
def reject(leave_id):
    if session.get('user_type') != 'admin':
        return redirect(url_for('admin_login'))
    
    leave = LeaveRequest.query.get_or_404(leave_id)
    leave.status = 'Rejected'
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)

