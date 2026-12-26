import os
import secrets
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, session, url_for
from flask_mysqldb import MySQL
from flask_wtf import CSRFProtect, FlaskForm
from wtforms import IntegerField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, InputRequired, Length, NumberRange
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

# Without SECRET_KEY set, a random key is used and logins reset on restart.
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', '')
app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', 'flask_crud')

mysql = MySQL(app)
CSRFProtect(app)  # also protects the delete and logout buttons


def strip(value):
    return value.strip() if value else value


class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(max=50)], filters=[strip])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)], filters=[strip])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, max=128)])
    submit = SubmitField('Register')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()], filters=[strip])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class UserForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=100)], filters=[strip])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)], filters=[strip])
    age = IntegerField('Age', validators=[InputRequired(), NumberRange(min=0, max=120)])
    submit = SubmitField('Save')


def query(sql, args=(), one=False):
    cur = mysql.connection.cursor()
    cur.execute(sql, args)
    result = cur.fetchone() if one else cur.fetchall()
    cur.close()
    return result


def execute(sql, args=()):
    cur = mysql.connection.cursor()
    cur.execute(sql, args)
    mysql.connection.commit()
    cur.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped


@app.route('/')
@login_required
def index():
    users = query('SELECT id, name, email, age FROM users ORDER BY id')
    return render_template('index.html', users=users)


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if query('SELECT id FROM auth_users WHERE email = %s', (form.email.data,), one=True):
            flash('That email is already registered.', 'error')
        else:
            execute('INSERT INTO auth_users (username, email, password) VALUES (%s, %s, %s)',
                    (form.username.data, form.email.data,
                     generate_password_hash(form.password.data)))
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = query('SELECT id, username, password FROM auth_users WHERE email = %s',
                     (form.email.data,), one=True)
        if user and check_password_hash(user[2], form.password.data):
            session.clear()
            session['user_id'], session['username'] = user[0], user[1]
            flash('Login successful.', 'success')
            return redirect(url_for('index'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html', form=form)


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_user():
    form = UserForm()
    if form.validate_on_submit():
        execute('INSERT INTO users (name, email, age) VALUES (%s, %s, %s)',
                (form.name.data, form.email.data, form.age.data))
        flash('User added.', 'success')
        return redirect(url_for('index'))
    return render_template('add.html', form=form)


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_user(id):
    row = query('SELECT name, email, age FROM users WHERE id = %s', (id,), one=True)
    if row is None:
        abort(404)
    form = UserForm(data=dict(zip(('name', 'email', 'age'), row)))
    if form.validate_on_submit():
        execute('UPDATE users SET name = %s, email = %s, age = %s WHERE id = %s',
                (form.name.data, form.email.data, form.age.data, id))
        flash('User updated.', 'success')
        return redirect(url_for('index'))
    return render_template('edit.html', form=form)


@app.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_user(id):
    execute('DELETE FROM users WHERE id = %s', (id,))
    flash('User deleted.', 'success')
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
