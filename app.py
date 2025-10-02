from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Task
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv('./env')
SECRET_KEY = os.getenv('SECRET_KEY')
# Get the current year
current_year = datetime.now().year
# print(current_year)
app = Flask(__name__, instance_relative_config=True)

DB_NAME = "tasks.db"
app.config['SECRET_KEY'] = SECRET_KEY or "dev-secret"
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///" + os.path.join(app.instance_path, DB_NAME)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db.init_app(app)

# Create database/tables if they don’t exist yet
with app.app_context():
    db.create_all()

#  Login Manager
login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

"""Functions"""
# get current year to make it available on templates
@app.context_processor
def inject_current_year():
    return {'current_year': datetime.now().year}
# log in manager
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User,int(user_id))


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=['GET', 'POST'])
def register():
    if request.method == 'POST':

        username = request.form.get("username")
        password = request.form.get("password")
        password2 = request.form.get("password2")

        # check if passwords match
        if password != password2:
            flash("Passwords do not match!", "error")
            return render_template("register.html")

        # Check if username already exist:
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash("User name already registered", "error")
            return render_template("register.html")

        # Create new user with hashed password
        hashed_pw = generate_password_hash(password, method="pbkdf2:sha256")
        new_user = User(username=username, password_hash=hashed_pw)

        db.session.add(new_user)
        db.session.commit()

        # login user immediately after registration
        login_user(new_user)
        # Redirect to Success
        return render_template("success.html", user=new_user)

    return render_template("register.html")


@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get("username")
        password = request.form.get("password")

        # look for user by username
        user = User.query.filter_by(username=username).first()

        # if user exist, check password hash
        if user and check_password_hash(user.password_hash, password):
            login_user(user)   # log in user
            # case one, password matches
            flash("You are Logged in", "success")
            return redirect(url_for("dashboard"))
        else:
            #  Case 2, Invalid Login
            flash("Invalid username or password", "error")
            return render_template("login.html")

    return render_template("login.html")

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    if request.method == "POST":
            title = request.form.get("title")
            done = request.form.get("done") == "on"

            new_task = Task(
                user_id=current_user.id,  #links to logged-in user
                title=title,
                done=done
            )

            db.session.add(new_task)
            db.session.commit()
            flash("New Task added!", "success")
            return redirect(url_for("dashboard")) # Redirect after post
    # GET request -----> shows tasks for this user
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    return render_template("dashboard.html", tasks=tasks)

@app.route("/toggle_task/<int:task_id>", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = Task.query.get_or_404(task_id)

    # Only allow updating your own tasks
    if task.user_id != current_user.id:
        flash("You cannot edit this task.", "error")
        return redirect(url_for("dashboard"))

    # Update status
    task.done = "done" in request.form or "on" in request.form or "checked" in request.form
    db.session.commit()

    return redirect(url_for("dashboard"))

# HTTP DELETE - Delete Record

@app.route("/delete_task/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):

    task = Task.query.get_or_404(task_id)

    # only allow deleting own tasks
    if task.user_id != current_user.id:
        flash("You cannot delete this task", "error")
        return redirect(url_for("dashboard"))

    # Delete and commit
    db.session.delete(task)
    db.session.commit()
    flash("Task Deleted.", "info")

    return redirect(url_for("dashboard"))


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
