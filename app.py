import os
from pathlib import Path

from flask import Flask, render_template, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, instance_relative_config=True)

os.makedirs(app.instance_path, exist_ok=True)

default_sqlite_dir = Path("/home/site/data") if os.environ.get("WEBSITE_HOSTNAME") else Path(app.instance_path)
os.makedirs(default_sqlite_dir, exist_ok=True)

default_sqlite_path = default_sqlite_dir / "stlms.db"
database_url = os.environ.get("DATABASE_URL", f"sqlite:///{default_sqlite_path.as_posix()}")

if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")

# ✅ SQLite Configuration
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# ✅ MYSQL Configuration
'''
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:vijay@localhost/stlms'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
'''
db = SQLAlchemy(app)

# ================= MODELS =================
class User(db.Model):
    __tablename__='users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(255))
    role = db.Column(db.String(10), default='student')

class Task(db.Model):
    __tablename__='tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255))
    status = db.Column(db.String(50), default='Pending')
    user_id = db.Column(db.Integer)

# ================= ROUTES =================
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect('/login')

    tasks = Task.query.filter_by(user_id=session['user_id']).all()
    return render_template('dashboard.html', tasks=tasks)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        hashed = generate_password_hash(request.form['password'])

        user = User(
            username=request.form['username'],
            password=hashed,
            role=request.form['role']
        )

        db.session.add(user)
        db.session.commit()
        flash("Registered Successfully")
        return redirect('/login')

    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()

        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            session['role'] = user.role

            if user.role == 'admin':
                return redirect('/admin')
            return redirect('/')

        flash("Invalid Credentials")

    return render_template('login.html')

@app.route('/admin')
def admin():
    if session.get('role') != 'admin':
        return redirect('/login')

    users = User.query.filter(User.role != 'admin').all()
    tasks = Task.query.all()

    return render_template('admin_dashboard.html', users=users, tasks=tasks)

@app.route('/delete_user/<int:id>')
def delete_user(id):
    if session.get('role') != 'admin':
        return redirect('/login')

    user = User.query.get(id)
    db.session.delete(user)
    db.session.commit()

    return redirect('/admin')

@app.route('/add', methods=['POST'])
def add():
    if 'user_id' not in session:
        return redirect('/login')

    task = Task(title=request.form['title'], user_id=session['user_id'])
    db.session.add(task)
    db.session.commit()

    return redirect('/')

@app.route('/complete/<int:id>')
def complete(id):
    task = Task.query.get(id)
    task.status = "Completed"
    db.session.commit()
    return redirect('/')

@app.route('/delete/<int:id>')
def delete(id):
    task = Task.query.get(id)
    db.session.delete(task)
    db.session.commit()
    return redirect('/')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ✅ Create DB Automatically (IMPORTANT for SQLite), this is not required for MYSQL
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
