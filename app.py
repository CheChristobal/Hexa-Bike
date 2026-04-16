from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
app.secret_key = "hexa_bike_secret_key_2026"

# --- CONFIGURACIÓN DE SEGURIDAD Y CARPETAS ---
ADMIN_PASSWORD = "hexa2026"
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Límite de 16MB por imagen

# Asegurar que la carpeta de imágenes exista
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# --- CONFIGURACIÓN DE BASE DE DATOS ---
db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance', 'taller.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- MODELO DE DATOS ---
class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    categoria = db.Column(db.String(50))
    precio = db.Column(db.Integer, nullable=False)
    descripcion = db.Column(db.Text)
    imagen = db.Column(db.String(200)) # Guarda el nombre del archivo

# --- UTILIDADES Y DECORADORES ---
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- RUTAS DE ACCESO ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('password') == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_panel'))
        else:
            flash("Contraseña incorrecta", "error")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))

# --- PANEL DE ADMINISTRACIÓN (PROTEGIDO) ---
@app.route('/admin-hexa-2026', methods=['GET', 'POST'])
@admin_required
def admin_panel():
    if request.method == 'POST':
        file = request.files.get('imagen')
        filename = None
        
        # Procesar la imagen si existe
        if file and file.filename != '' and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        nuevo_p = Producto(
            nombre=request.form.get('nombre'),
            categoria=request.form.get('categoria'),
            precio=int(request.form.get('precio')),
            descripcion=request.form.get('descripcion'),
            imagen=filename
        )
        
        try:
            db.session.add(nuevo_p)
            db.session.commit()
            flash("Producto publicado con éxito", "success")
        except Exception as e:
            flash(f"Error en la base de datos: {e}", "error")
            
        return redirect(url_for('admin_panel'))

    productos = Producto.query.all()
    return render_template('admin_upload.html', productos=productos)

@app.route('/eliminar-producto/<int:id>')
@admin_required
def eliminar(id):
    p = Producto.query.get_or_404(id)
    # Opcional: eliminar el archivo físico de la carpeta uploads
    if p.imagen:
        try:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], p.imagen))
        except:
            pass
            
    db.session.delete(p)
    db.session.commit()
    flash("Producto eliminado", "info")
    return redirect(url_for('admin_panel'))

# --- RUTAS PÚBLICAS ---
@app.route('/')
def index():
    mantenimientos = [
        {
            'nombre': 'Ajuste General', 
            'precio': 15000,
            'detalles': ['Ajuste de cambios y frenos', 'Lubricación de cadena', 'Centrado de ruedas']
        },
        {
            'nombre': 'Lavado Full + Transmisión', 
            'precio': 25000,
            'detalles': ['Limpieza profunda de cuadro', 'Desengrase de transmisión', 'Lubricación premium']
        },
        {
            'nombre': 'Sangrado de Frenos Hidráulicos (Par)', 
            'precio': 20000,
            'detalles': ['Cambio de líquido mineral/DOT', 'Limpieza de pistones', 'Ajuste de tacto y potencia']
        },
        {
            'nombre': 'Mantenimiento de Mazas (Par)', 
            'precio': 18000,
            'detalles': ['Limpieza de rodamientos', 'Engrase de conos y bolas', 'Ajuste de holgura']
        },
        {
            'nombre': 'Centrado de Ruedas (Par)', 
            'precio': 15000,
            'detalles': ['Ajuste de tensión de rayos', 'Corrección de salto lateral', 'Revisión de llantas']
        },
        {
            'nombre': 'Mantenimiento Motor y Dirección', 
            'precio': 22000,
            'detalles': ['Engrase de motor (pedalier)', 'Limpieza de dirección', 'Ajuste de torques']
        },
        {
            'nombre': 'Instalación de Transmisión', 
            'precio': 30000,
            'detalles': ['Montaje de piñón y cadena', 'Instalación de volante', 'Sincronización de cambios']
        },
        {
            'nombre': 'Servicio Express (1 hr)', 
            'precio': 10000,
            'detalles': ['Regulación de aire', 'Ajuste de pernos rápido', 'Aceitado de puntos móviles']
        }
    ]
    return render_template('index.html', mantenimientos=mantenimientos)

@app.route('/repuestos')
def repuestos():
    productos = Producto.query.all()
    return render_template('repuestos.html', productos=productos)

@app.route('/producto/<int:id>')
def detalle_producto(id):
    producto = Producto.query.get_or_404(id)
    # Productos relacionados (opcional: misma categoría, excluyendo el actual)
    relacionados = Producto.query.filter(Producto.categoria == producto.categoria, Producto.id != id).limit(4).all()
    return render_template('detalle.html', producto=producto, relacionados=relacionados)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)