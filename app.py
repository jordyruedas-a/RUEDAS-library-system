from flask import Flask, render_template, request, redirect, url_for, send_file, session, flash
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
from dotenv import load_dotenv
from flask_bcrypt import Bcrypt
from sendgrid.helpers.mail import Mail
from itsdangerous import URLSafeTimedSerializer as Serializer
import re
import io
import os
import pdfkit
import base64


load_dotenv()

app = Flask(__name__)

bcrypt = Bcrypt(app)
app.secret_key = os.getenv("SECRET_KEY", "tu_secret_key_aqui")


# Configuración MongoDB
client = MongoClient(os.getenv("MONGO_URI"))
db = client['db1']

# Colecciones
libros = db['libros']
usuarios = db['usuarios']
ventas = db['ventas']
collection = db['admin']


# Configuración PDFKit
path_wkhtmltopdf = r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe' # Ruta según tu OS
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)


SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY') 

# Serializador para crear y verificar tokens
serializer = Serializer(app.secret_key, salt='password-reset-salt')

# Función para enviar correos
def enviar_email(destinatario, asunto, cuerpo):
    mensaje = Mail(
        from_email=os.getenv('EMAIL_SENDER', 'default@example.com'),  # Cambia esto por tu correo
        to_emails=destinatario,
        subject=asunto,
        html_content=cuerpo
    )
    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)  # Usa tu clave API de SendGrid directamente
        response = sg.send(mensaje)
        print(f"Correo enviado con éxito! Status code: {response.status_code}")
    except Exception as e:
        print(f"Error al enviar el correo: {e}")


@app.route('/')
def inicio():
    if 'usuario' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('pagina_principal'))

@app.route('/home')
def home():
    if 'usuario' not in session:
        return redirect(url_for('login'))
    return render_template('home.html', usuario=session['usuario'])

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        usuario = request.form['usuario']
        email = request.form['email']
        contrasena = request.form['contrasena']

        # Verificar si el correo ya está registrado
        if collection.find_one({'email': email}):
            flash("El correo electrónico ya está registrado.")
            return redirect(url_for('registro'))

        # Hashear la contraseña
        hashed_password = bcrypt.generate_password_hash(contrasena).decode('utf-8')

        # Insertar usuario en la base de datos
        collection.insert_one({
            'usuario': usuario,
            'nombre': request.form.get('nombre',''),
            'email': email,
            'contrasena': hashed_password
        })
        
        session['usuario'] = usuario
        return redirect(url_for('pagina_principal'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']

        # Buscar al usuario en la base de datos
        user = collection.find_one({'usuario': usuario})
        
        # Verificar si las credenciales son correctas
        if user and bcrypt.check_password_hash(user['contrasena'], contrasena):
            session['usuario'] = usuario
            return redirect(url_for('pagina_principal'))
        else:
            flash("Usuario o contraseña incorrectos.")
            return render_template('login.html')

    return render_template('login.html')

@app.route('/pagina_principal')
def pagina_principal():
    if 'usuario' not in session:
        return redirect(url_for('login'))
    return render_template('home.html', usuario=session['usuario'])

@app.route('/mi_perfil')
def mi_perfil():
    if 'usuario' not in session:
        return redirect(url_for('login'))
    
    usuario = session['usuario']
    user_data = collection.find_one({'usuario': usuario})
    return render_template('mi_perfil.html', usuario=user_data['usuario'], email=user_data['email'])

@app.route('/recuperar_contrasena', methods=['GET', 'POST'])
def recuperar_contrasena():
    if request.method == 'POST':
        email = request.form['email']
        usuario = collection.find_one({'email': email})

        if usuario:
            token = serializer.dumps(email, salt='password-reset-salt')
            enlace = url_for('restablecer_contrasena', token=token, _external=True)
            asunto = "Recuperación de contraseña"
            cuerpo = f"""
            <p>Hola, hemos recibido una solicitud para restablecer tu contraseña.</p>
            <p>Si no has solicitado este cambio, ignora este mensaje.</p>
            <p>Para restablecer tu contraseña, haz clic en el siguiente enlace:</p>
            <a href="{enlace}">Restablecer contraseña</a>
            """
            enviar_email(email, asunto, cuerpo)
            flash("Te hemos enviado un correo para recuperar tu contraseña.", "success")
        else:
            flash("El correo electrónico no está registrado.", "error")

    return render_template('recuperar_contrasena.html')

@app.route('/restablecer_contrasena/<token>', methods=['GET', 'POST'])
def restablecer_contrasena(token):
    try:
        email = serializer.loads(token, salt='password-reset-salt', max_age=3600)
    except:
        flash("El enlace de restablecimiento ha caducado o es inválido.", "error")
        return redirect(url_for('recuperar_contrasena'))

    if request.method == 'POST':
        nueva_contrasena = request.form['nueva_contrasena']
        hashed_password = bcrypt.generate_password_hash(nueva_contrasena).decode('utf-8')
        collection.update_one({'email': email}, {'$set': {'contrasena': hashed_password}})
        flash("Tu contraseña ha sido restablecida con éxito.", "success")
        return redirect(url_for('login'))

    return render_template('restablecer_contrasena.html')

@app.route('/logout')
def logout():
    session.pop('usuario', None)
    return redirect(url_for('login'))

# Función para generar PDF
def generar_recibo_pdf(venta, usuario, libros_info):
    html = render_template('recibo.html', 
                         venta=venta,
                         usuario=usuario,
                         libros_info=libros_info)
    
    options = {
        'page-size': 'A4',
        'encoding': 'UTF-8',
        'enable-local-file-access': None
    }
    
    pdf = pdfkit.from_string(html, False, configuration=config, options=options)
    return pdf

# Función para enviar email con PDF
def enviar_email_con_recibo(destinatario, venta, usuario, libros_info):
    try:
        pdf = generar_recibo_pdf(venta, usuario, libros_info)
        
        message = Mail(
            from_email=os.getenv('EMAIL_SENDER', 'default@example.com'),
            to_emails=destinatario,
            subject=f'Recibo de compra #{venta["_id"]}',
            html_content=f'''<strong>Gracias por tu compra {usuario["nombre"]}!</strong><br><br>
            Adjuntamos tu recibo de compra.<br><br>
            <strong>Para cualquier duda o aclaración, contáctanos.</strong>''')
                
        encoded_file = base64.b64encode(pdf).decode()
        
        attachedFile = Attachment(
            FileContent(encoded_file),
            FileName(f'recibo_{venta["_id"]}.pdf'),
            FileType('application/pdf'),
            Disposition('attachment')
        )
        message.attachment = attachedFile
        
        sg = SendGridAPIClient(os.getenv('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"Email enviado a {destinatario}")
    except Exception as e:
        print(f"Error enviando email: {str(e)}")

# Nueva ruta para descargar recibo
@app.route('/descargar_recibo/<venta_id>')
def descargar_recibo(venta_id):
    venta = ventas.find_one({'_id': ObjectId(venta_id)})
    if venta and 'pdf_data' in venta:
        return send_file(
            io.BytesIO(venta['pdf_data']),
            download_name=f'recibo_{venta_id}.pdf',
            mimetype='application/pdf'
        )
    return "Recibo no encontrado", 404




# Función de validación de teléfono
def validar_telefono(numero):
    return re.match(r'^\d{10}$', numero)


# ========== LIBROS ==========
@app.route('/libros', methods=['GET', 'POST'])
def gestion_libros():
    if request.method == 'POST':
        libro_data = {
            'titulo': request.form['titulo'],
            'autor': request.form['autor'],
            'isbn': request.form['isbn'],
            'editorial': request.form['editorial'],
            'anio': int(request.form['anio']),
            'cantidad': int(request.form['cantidad']),
            'precio': float(request.form['precio'])
        }
        libros.insert_one(libro_data)
        return redirect(url_for('gestion_libros'))
    
    todos_libros = list(libros.find().sort('_id', -1))  # <- Cambio aquí
    return render_template('libros.html', libros=todos_libros)

@app.route('/eliminar_libro/<id>')
def eliminar_libro(id):
    libros.delete_one({'_id': ObjectId(id)})
    return redirect(url_for('gestion_libros'))




@app.route('/editar_libro/<id>', methods=['GET', 'POST'])
def editar_libro(id):
    libro = libros.find_one({'_id': ObjectId(id)})
    
    if request.method == 'POST':
        libros.update_one(
            {'_id': ObjectId(id)},
            {'$set': {
                'titulo': request.form['titulo'],
                'autor': request.form['autor'],
                'isbn': request.form['isbn'],
                'editorial': request.form['editorial'],
                'anio': int(request.form['anio']),
                'cantidad': int(request.form['cantidad']),
                'precio': float(request.form['precio'])
            }}
        )
        return redirect(url_for('gestion_libros'))
    
    return render_template('editar_libro.html', libro=libro)

# ========== USUARIOS ==========
@app.route('/usuarios', methods=['GET', 'POST'])
def gestion_usuarios():
    if request.method == 'POST':
        if not validar_telefono(request.form['telefono']):
            return "Teléfono inválido, debe tener 10 dígitos", 400
            
        usuario_data = {
            'nombre': request.form['nombre'],
            'apellido': request.form['apellido'],
            'email': request.form['email'],
            'telefono': request.form['telefono']
        }
        usuarios.insert_one(usuario_data)
        return redirect(url_for('gestion_usuarios'))
    
    todos_usuarios = list(usuarios.find().sort('_id', -1))  # <- Cambio aquí
    return render_template('usuarios.html', usuarios=todos_usuarios)

@app.route('/eliminar_usuario/<id>')
def eliminar_usuario(id):
    usuarios.delete_one({'_id': ObjectId(id)})
    return redirect(url_for('gestion_usuarios'))

@app.route('/editar_usuario/<id>', methods=['GET', 'POST'])
def editar_usuario(id):
    usuario = usuarios.find_one({'_id': ObjectId(id)})
    
    if request.method == 'POST':
        if not validar_telefono(request.form['telefono']):
            return "Teléfono inválido, debe tener 10 dígitos", 400
        
        usuarios.update_one(
            {'_id': ObjectId(id)},
            {'$set': {
                'nombre': request.form['nombre'],
                'apellido': request.form['apellido'],
                'email': request.form['email'],
                'telefono': request.form['telefono']
            }}
        )
        return redirect(url_for('gestion_usuarios'))
    
    return render_template('editar_usuario.html', usuario=usuario)

# ========== VENTAS ==========



# En la ruta de ventas (/ventas)
@app.route('/ventas', methods=['GET', 'POST'])
def gestion_ventas():
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            usuario_id = request.form['usuario']
            libros_ids = request.form.getlist('libro')
            cantidades = request.form.getlist('cantidad')
            monto_pagado = float(request.form['monto_pagado'])

            # Validaciones básicas
            if not libros_ids or not cantidades:
                return "Debe seleccionar al menos un libro", 400
                
            if len(libros_ids) != len(cantidades):
                return "Error en los datos enviados", 400

            total = 0
            libros_vendidos = []

            # Procesar cada libro
            for libro_id, cantidad in zip(libros_ids, cantidades):
                libro = libros.find_one({'_id': ObjectId(libro_id)})
                cantidad = int(cantidad)
                
                if not libro:
                    return f"Libro no encontrado: {libro_id}", 400
                
                if libro['cantidad'] < cantidad:
                    return f"Stock insuficiente para {libro['titulo']}", 400
                
                # Calcular subtotal
                subtotal = libro['precio'] * cantidad
                total += subtotal
                
                # Registrar libro vendido
                libros_vendidos.append({
                    'libro_id': ObjectId(libro_id),
                    'cantidad': cantidad,
                    'precio_unitario': libro['precio']
                })
                
                # Actualizar stock
                libros.update_one(
                    {'_id': ObjectId(libro_id)},
                    {'$inc': {'cantidad': -cantidad}}
                )

            # Calcular cambio
            cambio = monto_pagado - total
            if cambio < 0:
                return "El monto pagado es insuficiente", 400

            # Crear registro de venta
            venta_data = {
                'usuario_id': ObjectId(usuario_id),
                'libros': libros_vendidos,
                'fecha': datetime.now(),
                'total': total,
                'monto_pagado': monto_pagado,
                'cambio': cambio
            }
            
            # Insertar en la base de datos
            ventas.insert_one(venta_data)
            # Después de insertar la venta
            venta_insertada = ventas.find_one({'_id': venta_data['_id']})
    
    # Generar y guardar PDF
            usuario = usuarios.find_one({'_id': venta_data['usuario_id']})
            libros_info = list(libros.find({'_id': {'$in': [libro['libro_id'] for libro in venta_data['libros']]}}))
    
            pdf_data = generar_recibo_pdf(venta_insertada, usuario, libros_info)
            ventas.update_one(
                  {'_id': venta_insertada['_id']},
                  {'$set': {'pdf_data': pdf_data}}
    )
    
    # Enviar email
            enviar_email_con_recibo(usuario['email'], venta_insertada, usuario, libros_info)
    
            return redirect(url_for('gestion_ventas'))
            
        except Exception as e:
            return f"Error al procesar la venta: {str(e)}", 500

    # Obtener datos para el formulario (GET)
    todos_usuarios = list(usuarios.find())
    todos_libros = list(libros.find())
    
    # Obtener historial de ventas con lookups
    historial_ventas = list(ventas.aggregate([
        {
            '$lookup': {
                'from': 'usuarios',
                'localField': 'usuario_id',
                'foreignField': '_id',
                'as': 'usuario'
            }
        },
        {'$unwind': '$usuario'},
        {
            '$lookup': {
                'from': 'libros',
                'localField': 'libros.libro_id',
                'foreignField': '_id',
                'as': 'libros_info'
           }
    },
    {
        '$sort': {
            'fecha': -1  # Asumiendo que 'fecha' es el campo que contiene la fecha de la venta
        }
    }
]))

    
    return render_template('ventas.html',
                         usuarios=todos_usuarios,
                         libros=todos_libros,
                         ventas=historial_ventas)

@app.route('/eliminar_venta/<id>')
def eliminar_venta(id):
    try:
        venta = ventas.find_one({'_id': ObjectId(id)})
        
        # Restaurar stock
        for libro in venta['libros']:
            libros.update_one(
                {'_id': libro['libro_id']},
                {'$inc': {'cantidad': libro['cantidad']}}
            )
        
        ventas.delete_one({'_id': ObjectId(id)})
        return redirect(url_for('gestion_ventas'))
    except Exception as e:
        return f"Error: {str(e)}", 400







if __name__ == '__main__':
    app.run(debug=True)