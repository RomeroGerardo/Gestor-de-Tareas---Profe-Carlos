from flask import Flask, render_template, request, redirect, session, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'Clave secreta para la sesion'

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db' 
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    tasks = db.relationship('Task', backref='owner', lazy=True)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    completed = db.Column(db.Boolean, default=False, nullable=False)
    urgent = db.Column(db.Boolean, default=False, nullable=False)  # Nuevo campo para urgencia
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@app.route('/')
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))
    user = User.query.get(session["user_id"])
    return render_template('index.html', tareas=user.tasks, usuario=user.username)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['usuario']
        password = request.form['contraseña']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            return redirect('/')
        else:
            flash("Usuario o Contraseña incorrectos")
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['usuario']
        password = request.form['contraseña']
        if User.query.filter_by(username=username).first():
            flash("El nombre de usuario ya existe.")
            return redirect(url_for('register'))
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash("¡Registro exitoso! Por favor, inicia sesión.")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop("user_id", None)
    return redirect(url_for("login"))

@app.route('/agregar', methods=['POST'])
def agregar_tarea():
    if "user_id" not in session:
        return redirect(url_for("login"))
    tarea_titulo = request.form['tarea']
    nueva_tarea = Task(title=tarea_titulo, owner=User.query.get(session["user_id"]), urgent=False)  # Inicializamos urgente como False
    db.session.add(nueva_tarea)
    db.session.commit()
    return redirect('/')

@app.route("/completar/<int:task_id>")
def completar(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    tarea = Task.query.filter_by(id=task_id, user_id=session["user_id"]).first()
    if not tarea:
        flash("La tarea no existe o no te pertenece.")
        return redirect(url_for("index"))
    tarea.completed = True
    db.session.commit()
    return redirect(url_for("index"))

@app.route('/eliminar/<int:task_id>')
def eliminar(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    tarea = Task.query.filter_by(id=task_id, user_id=session['user_id']).first()
    if tarea:
        db.session.delete(tarea)
        db.session.commit()
        flash("Tarea eliminada correctamente")
    return redirect(url_for('index'))

@app.route('/editar/<int:task_id>', methods=['GET', 'POST'])
def editar(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    tarea = Task.query.filter_by(id=task_id, user_id=session["user_id"]).first()
    if not tarea:
        flash('La tarea no existe o no te pertenece')
        return redirect(url_for('index'))
    if request.method == 'POST':
        nuevo_titulo = request.form.get('titulo','').strip()
        tarea_completed = 'completed' in request.form
        tarea_urgent = 'urgent' in request.form  # Nuevo campo para urgencia
        if nuevo_titulo:
            tarea.title = nuevo_titulo
            tarea.completed = tarea_completed
            tarea.urgent = tarea_urgent  # Actualizamos el estado de urgencia
            db.session.commit()
            flash('Tarea Actualizada correctamente')
        return redirect(url_for('index'))
    return render_template('editar.html', tarea=tarea)

@app.route('/urgente/<int:task_id>', methods=['GET'])
def urgente(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    tarea = Task.query.filter_by(id=task_id, user_id=session["user_id"]).first()
    if not tarea:
        flash("La tarea no existe o no te pertenece.")
        return redirect(url_for("index"))
    tarea.urgent = not tarea.urgent
    db.session.commit()
    return redirect(url_for("index"))

@app.route('/filtrar', methods=['GET', 'POST'])
def filtrar():
    if "user_id" not in session:
        return redirect(url_for('login'))
    user = User.query.get(session["user_id"])
    if request.method == 'POST':
        filtro = request.form.get('filtro', '').lower()  # Usamos get para evitar KeyError
        if filtro:
            tareas_filtradas = [t for t in user.tasks if filtro in t.title.lower()]
        else:
            tareas_filtradas = user.tasks
        return render_template('index.html', tareas=tareas_filtradas, usuario=user.username)
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)