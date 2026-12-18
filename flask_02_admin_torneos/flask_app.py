# --- servidor de la web de torneos (flask)
# Este archivo es el "cerebro" del servidor. Hace dos cosas:
#   1) API REST: le da datos en formato JSON a la parte publica (Angular).
#   2) ADMINISTRACION: paginas HTML para crear, editar y borrar
#      torneos y reservas.
#
# Para que funcione hay que instalar Flask y Stripe una vez:
#      pip install -r requirements.txt     (instala Flask y stripe)
# Y para arrancarlo:  python flask_app.py
#
# Las contraseñas y la clave de Stripe estan en claves.py (ver claves_ejemplo.py)

# --- Importamos las herramientas de Flask que vamos a usar ---
from flask import Flask            # la aplicacion web en si
from flask import render_template  # para devolver una pagina HTML (las de la carpeta templates)
from flask import request          # para leer lo que nos envia el navegador (formularios, datos...)
from flask import redirect         # para mandar al navegador a otra pagina
from flask import url_for          # para obtener la direccion de una ruta por el nombre de su funcion
from flask import jsonify          # para devolver datos en formato JSON (lo que lee Angular)
from flask import session          # la "sesion": recuerda datos de cada visitante entre una pagina y otra
from flask import send_from_directory  # para devolver un archivo de una carpeta (las fuentes)

import re   # "expresiones regulares": sirven para comprobar si un texto tiene el formato correcto
import os   # para trabajar con carpetas y archivos del ordenador
from functools import wraps   # necesario para crear nuestro propio decorador (@validar_admin)
from werkzeug.utils import secure_filename  # limpia el nombre de un archivo subido (quita caracteres raros)

import stripe   # la libreria de pagos. Se instala una vez con:  pip install stripe

# Nuestro archivo con todas las consultas a la base de datos
import model.repositorio_torneos as repositorio

# Las contraseñas y claves secretas estan en claves.py (que NO se sube a GitHub).
# Si no existe, usamos la plantilla claves_ejemplo.py para que la web arranque igual.
try:
    import claves
except ImportError:
    import claves_ejemplo as claves

# Creamos la aplicacion web.
# En java seria algo como:  Flask app = new Flask(rutaArchivoActual);
app = Flask(__name__)

# Para usar la sesion, Flask necesita una clave secreta con la que "firma" la cookie
# (asi nadie puede falsificarla y hacerse pasar por admin)
app.secret_key = claves.SECRET_KEY

# Le damos a Stripe nuestra clave secreta (de MODO PRUEBA: el dinero no es real)
stripe.api_key = claves.STRIPE_SECRET_KEY


# --- constantes (valores fijos que se usan en varios sitios)
# Se escriben en MAYUSCULAS para que se vea que no cambian nunca.

# Carpetas donde se guardan las imagenes
RUTA_ACTUAL = os.path.dirname(__file__)                          # la carpeta donde esta este archivo
RUTA_IMAGENES = os.path.join( RUTA_ACTUAL , "static" , "imagenes" )  # portadas: static/imagenes/1.jpg, 2.jpg...
RUTA_GALERIA = os.path.join( RUTA_IMAGENES , "galeria" )             # imagenes del carrusel

# Valores permitidos en los desplegables
ESTADOS_TORNEO = ["Abierto", "Completo", "Cancelado"]
EDADES_PEGI = ["3", "7", "12", "16", "18"]
VALORACIONES = ["1", "2", "3", "4", "5"]

# Expresiones regulares: "plantillas" que dicen que caracteres se admiten y cuantos.
# Ejemplo: ^[a-zA-Z]{2,50}$  significa "solo letras, entre 2 y 50".
# Las guardamos aqui una sola vez para no repetirlas en cada validacion.
LETRAS = "a-zA-ZáéíóúñüÁÉÍÓÚÑÜ"   # letras normales, con tildes, ñ y ü
REGEX_NOMBRE = r'^[' + LETRAS + r'\s]{2,50}$'                 # nombre: letras y espacios
REGEX_APELLIDOS = r'^[' + LETRAS + r'\s\-]{2,80}$'            # apellidos: letras, espacios y guiones
REGEX_CIUDAD = r'^[' + LETRAS + r'\s\-]{2,50}$'               # ciudad de un jugador
REGEX_EMAIL = r'^[\w\.\-]+@[\w\-]+(\.[\w\-]+)+$'              # algo@algo.algo
REGEX_TELEFONO = r'^[6789]\d{8}$'                             # 9 cifras empezando por 6, 7, 8 o 9
REGEX_NICK = r'^[a-zA-Z0-9_\-\.]{3,20}$'                      # nick de jugador, sin espacios
REGEX_EQUIPO = r'^[' + LETRAS + r'0-9\s\-]{2,40}$'            # nombre de equipo, admite numeros
REGEX_EDAD = r'^\d{1,3}$'                                     # de 1 a 3 cifras
REGEX_TEXTO_CORTO = r'^[' + LETRAS + r'0-9\s\-]{2,40}$'       # genero y modo de juego
REGEX_TEXTO_MEDIO = r'^[' + LETRAS + r'0-9\s\-]{2,50}$'       # plataforma y ciudad del torneo
REGEX_JUEGO = r'^[' + LETRAS + r'0-9\s\-:\.]{2,50}$'          # nombre del juego (admite : y .)
REGEX_DESARROLLADORA = r'^[' + LETRAS + r'0-9\s\-\.&]{2,40}$' # admite . y & (ej. "Bandai Namco")
REGEX_FECHA = r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}$'           # 2027-05-22T18:30 o 2027-05-22 18:30
REGEX_PRECIO = r'^\d{1,4}(\.\d{1,2})?$'                       # 10 o 10.50


# --- filtro para las plantillas
# En el HTML se usa asi:  {{ t.fecha | fecha }}
# Convierte "2027-05-22 18:30" (como se guarda) en "22/05/2027 18:30" (como se lee en España)
@app.template_filter("fecha")
def formatear_fecha(fecha):
    # si no hay fecha o no tiene el formato esperado, la devolvemos tal cual
    if not fecha or not re.match( r'^\d{4}-\d{2}-\d{2}' , str(fecha) ):
        return fecha
    # separamos el dia de la hora por el espacio
    dia, _, hora = str(fecha).replace("T", " ").partition(" ")
    # separamos año, mes y dia por los guiones
    anio, mes, d = dia.split("-")
    # lo juntamos al reves: dia/mes/año (y la hora si la hay)
    return d + "/" + mes + "/" + anio + ( " " + hora[:5] if hora else "" )


# --- validaciones
# Cada funcion comprueba unos datos y devuelve:
#   - un texto explicando el error, si algo esta mal
#   - None (nada), si todo esta bien

def validar_torneo(juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas,
                   genero, modo, desarrolladora, pegi):
    # re.match(plantilla, texto) devuelve algo si el texto cumple la plantilla.
    # "if not re.match(...)" significa "si NO la cumple" -> devolvemos el error
    if not re.match( REGEX_JUEGO , juego ):
        return "juego debe tener entre 2 y 50 caracteres"
    if not re.match( REGEX_TEXTO_MEDIO , plataforma ):
        return "plataforma debe tener entre 2 y 50 caracteres"
    if not re.match( REGEX_TEXTO_MEDIO , ciudad ):
        return "ciudad debe tener entre 2 y 50 caracteres"
    if not re.match( REGEX_FECHA , fecha ):
        return "debes indicar la fecha y la hora del torneo"
    if not re.match( REGEX_PRECIO , precio_inscripcion ):
        return "el precio de inscripcion debe ser un numero (ej. 10 o 10.50)"
    if estado not in ESTADOS_TORNEO:
        return "el estado debe ser Abierto, Completo o Cancelado"
    if len(notas) > 200:   # len() cuenta los caracteres de un texto
        return "las notas no pueden tener mas de 200 caracteres"
    if not re.match( REGEX_TEXTO_CORTO , genero ):
        return "genero debe tener entre 2 y 40 caracteres"
    if not re.match( REGEX_TEXTO_CORTO , modo ):
        return "modo de juego debe tener entre 2 y 40 caracteres"
    if not re.match( REGEX_DESARROLLADORA , desarrolladora ):
        return "desarrolladora debe tener entre 2 y 40 caracteres"
    if pegi not in EDADES_PEGI:
        return "la edad PEGI debe ser 3, 7, 12, 16 o 18"
    return None   # si llegamos aqui es que todo esta bien

def edad_valida(edad):
    # la edad tiene que ser un numero y estar entre 12 y 99
    return re.match( REGEX_EDAD , edad ) and 12 <= int(edad) <= 99

def validar_reserva(reserva):
    # "reserva" es un diccionario: { "nombre": "Ana", "edad": 21, ... }
    # Sacamos cada dato como texto (str) y le quitamos los espacios de los lados (strip)
    nombre = str(reserva.get("nombre", "")).strip()
    apellidos = str(reserva.get("apellidos", "")).strip()
    telefono = str(reserva.get("telefono", "")).strip()
    email = str(reserva.get("email", "")).strip()
    nick = str(reserva.get("nick", "")).strip()
    equipo = str(reserva.get("equipo", "")).strip()
    edad = str(reserva.get("edad", "")).strip()
    ciudad = str(reserva.get("ciudad", "")).strip()
    valoracion = str(reserva.get("valoracion", "")).strip()

    if not re.match( REGEX_NOMBRE , nombre ):
        return "nombre debe tener entre 2 y 50 letras"
    if not re.match( REGEX_APELLIDOS , apellidos ):
        return "apellidos debe tener entre 2 y 80 letras"
    if not re.match( REGEX_EMAIL , email ):
        return "el email no tiene un formato valido"
    if not re.match( REGEX_TELEFONO , telefono ):
        return "el telefono debe tener 9 cifras y empezar por 6, 7, 8 o 9"
    if not re.match( REGEX_NICK , nick ):
        return "el nick debe tener entre 3 y 20 caracteres (letras, numeros, _ - .)"
    if not re.match( REGEX_EQUIPO , equipo ):
        return "equipo debe tener entre 2 y 40 caracteres"
    if not edad_valida(edad):
        return "la edad debe ser un numero entre 12 y 99"
    if not re.match( REGEX_CIUDAD , ciudad ):
        return "ciudad debe tener entre 2 y 50 letras"
    if valoracion not in VALORACIONES:
        return "valora el juego de 1 a 5 estrellas"
    return None

def validar_edad_pegi(reserva, torneo):
    # El jugador tiene que tener al menos la edad PEGI del juego.
    # Ejemplo: si el juego es PEGI 16 y el jugador tiene 15 -> error
    pegi = torneo.get("pegi")
    if pegi and int(reserva.get("edad")) < int(pegi):
        return "este juego es PEGI " + str(pegi) + ": tienes que tener al menos " + str(pegi) + " años"
    return None

# --- funciones de ayuda para las imagenes

def guardar_imagenes_galeria(id_torneo):
    # Guarda las imagenes extra del carrusel que vienen del formulario
    # (el <input type="file" name="imagenes" multiple> permite elegir varias)

    # crea la carpeta galeria si todavia no existe
    os.makedirs( RUTA_GALERIA , exist_ok = True )

    # recorremos cada imagen que se ha subido
    for imagen in request.files.getlist("imagenes"):
        # si el campo vino vacio (no se eligio ninguna), la saltamos
        if imagen and imagen.filename:
            # se guarda con el mismo nombre que tiene en tu ordenador (ej. CarruselTekken1.jpg)
            # secure_filename quita caracteres peligrosos del nombre
            archivo = secure_filename(imagen.filename)

            # si ya existe una imagen con ese nombre, le añadimos _2, _3... para no machacarla
            nombre, extension = os.path.splitext(archivo)   # "foto.jpg" -> "foto" y ".jpg"
            contador = 2
            while os.path.exists( os.path.join( RUTA_GALERIA , archivo ) ):
                archivo = nombre + "_" + str(contador) + extension
                contador += 1

            # guardamos el archivo en la carpeta y lo apuntamos en la base de datos
            imagen.save( os.path.join( RUTA_GALERIA , archivo ) )
            repositorio.registrar_imagen( archivo , id_torneo )

def borrar_archivo(ruta):
    # borra un archivo del ordenador, pero solo si existe (si no, daria error)
    if os.path.exists(ruta):
        os.remove(ruta)


# --- proteccion de la administracion
# validar_admin es un "decorador": se pone encima de una ruta con
# @validar_admin y se ejecuta ANTES que ella. Es lo mismo que un
# interceptor de Spring:
#    - si ya has entrado como admin (session["admin"] == "ok") -> te deja pasar
#    - si no -> te manda a la pagina de login
def validar_admin(f):
    @wraps(f)   # mantiene el nombre de la funcion original (lo necesita url_for)
    def funcion_decoradora(*args, **kwargs):
        if session.get("admin") != "ok":
            return redirect( url_for("login_admin") )
        # todo bien: ejecutamos la funcion de la ruta que se habia pedido
        return f(*args, **kwargs)
    return funcion_decoradora


# --- api rest  (rutas que empiezan por /rest/)
# Las usa la parte publica hecha en Angular. No devuelven paginas HTML,
# devuelven datos en formato JSON.

@app.route("/rest/obtener-torneos")
def obtener_torneos_rest():
    # lista de todos los torneos
    torneos = repositorio.obtener_torneos_json()
    return jsonify(torneos)

@app.route("/rest/obtener-detalles-torneo")
def obtener_detalles_torneo():
    # los datos de un solo torneo. La id llega en la direccion: ?id=3
    id = request.args.get("id")
    torneo = repositorio.obtener_torneo_por_id(id)
    return jsonify(torneo)

@app.route("/rest/obtener-imagenes-torneo")
def obtener_imagenes_torneo():
    # devuelve la lista de nombres de archivo de las imagenes del carrusel del torneo
    id = request.args.get("id")
    imagenes = repositorio.obtener_imagenes_torneo(id)
    # solo devolvemos las imagenes cuyo archivo existe de verdad en la carpeta galeria
    # (si alguien borra o renombra un archivo a mano, no sale una imagen rota)
    return jsonify( [ i.get("archivo") for i in imagenes
                     if os.path.exists( os.path.join( RUTA_GALERIA , i.get("archivo") ) ) ] )

@app.route("/rest/obtener-estadisticas-torneo")
def obtener_estadisticas_torneo():
    # Datos de los jugadores apuntados a un torneo, ya preparados para las graficas
    id = request.args.get("id")
    reservas = repositorio.obtener_reservas_de_torneo(id)

    # --- 1. Jugadores por tramo de edad (grafica circular) ---
    tramos = { "Menores de 18" : 0 , "18 a 29" : 0 , "30 a 64" : 0 , "65 o más" : 0 }
    edades = []   # aqui guardamos todas las edades para calcular la media
    for r in reservas:
        if r.get("edad") is None:   # si una reserva no tiene edad, la saltamos
            continue
        edad = int(r.get("edad"))
        edades.append(edad)
        # sumamos 1 al tramo que le corresponde
        if edad < 18:
            tramos["Menores de 18"] += 1
        elif edad < 30:
            tramos["18 a 29"] += 1
        elif edad < 65:
            tramos["30 a 64"] += 1
        else:
            tramos["65 o más"] += 1

    # --- 2. Jugadores por ciudad (grafica de barras) ---
    ciudades = {}   # diccionario ciudad -> numero de jugadores. Ej: { "Madrid": 3 }
    for r in reservas:
        # .title() pone la primera letra en mayuscula: "madrid" -> "Madrid"
        ciudad = ( r.get("ciudad") or "Sin ciudad" ).strip().title()
        ciudades[ciudad] = ciudades.get(ciudad, 0) + 1
    # ordenamos de mas a menos jugadores y nos quedamos con las 5 primeras
    ranking = sorted( ciudades.items() , key = lambda c : c[1] , reverse = True )[:5]

    # --- 3. Equipos distintos ---
    # un "set" (conjunto) no admite repetidos, asi contamos cada equipo una sola vez
    equipos = { ( r.get("equipo") or "" ).strip().lower() for r in reservas if r.get("equipo") }

    # --- 4. Valoracion media del juego (de 1 a 5 estrellas) ---
    valoraciones = [ int(r.get("valoracion")) for r in reservas if r.get("valoracion") ]

    # Devolvemos todo junto. Si no hay datos, ponemos 0 para no dividir entre 0
    return jsonify({
        "total" : len(reservas),
        "edad_media" : round( sum(edades) / len(edades) ) if edades else 0,
        "equipos" : len(equipos),
        "valoracion_media" : round( sum(valoraciones) / len(valoraciones) , 1 ) if valoraciones else 0,
        "valoraciones" : len(valoraciones),
        "edades" : [ { "nombre" : n , "total" : t } for n, t in tramos.items() ],
        "ciudades" : [ { "nombre" : n , "total" : t } for n, t in ranking ]
    })

# --- reserva + pago con stripe
# Funciona igual que el ejemplo de clase (python_stripe), pero con las reservas:
#   1. Angular envia la reserva a /rest/registrar-reserva-torneo
#      -> se valida y se guarda como "Pendiente" (aun no ha pagado)
#   2. Angular manda al usuario a /create-checkout-session?id_reserva=5
#      -> se crea el pago en Stripe y se redirige a la pagina de pago
#   3. Stripe le devuelve a:
#      /gracias -> la reserva pasa a "Pagado"
#      /repetir -> se borra la reserva (no ha pagado)
# Tarjeta de prueba: 4242 4242 4242 4242, cualquier fecha futura y cualquier CVC

# direccion de la web. EN EL HOSTING hay que cambiarla por la de pythonanywhere
# (ej. "https://tuusuario.pythonanywhere.com")
DOMINIO = "http://localhost:5000"

# @app.route, si no le digo nada mas, solo funciona para peticiones GET (leer).
# @app.post es para peticiones POST (enviar datos para guardarlos).
@app.post("/rest/registrar-reserva-torneo")
def registrar_reserva_torneo():
    # Angular nos envia: { "id_torneo": 3, "reserva": { nombre, apellidos, ... } }
    data = request.get_json()
    reserva = data.get("reserva")

    # 1. comprobamos que los datos tengan el formato correcto
    error = validar_reserva(reserva)
    if error:
        return jsonify(error)   # le devolvemos el texto del error a Angular

    # 2. comprobamos que el torneo existe y que esta abierto
    torneo = repositorio.obtener_torneo_por_id( data.get("id_torneo") )
    if not torneo:
        return jsonify("el torneo no existe")
    if torneo.get("estado") != "Abierto":
        return jsonify("no se puede reservar: el torneo esta " + torneo.get("estado").lower())

    # 3. comprobamos que el jugador tiene la edad PEGI del juego
    error = validar_edad_pegi(reserva, torneo)
    if error:
        return jsonify(error)

    # 4. todo bien: guardamos la reserva como "Pendiente" de pago
    #    y le devolvemos a Angular la id de la reserva (un numero) para que vaya a pagar
    id_reserva = repositorio.registrar_reserva_torneo(data, "Pendiente", torneo.get("precio_inscripcion"))
    return jsonify(id_reserva)

@app.route("/create-checkout-session")
def create_checkout_session():
    # buscamos la reserva y su torneo para saber el precio
    id_reserva = request.args.get("id_reserva")
    reserva = repositorio.obtener_reserva_por_id(id_reserva)
    if not reserva:
        return redirect("/")
    torneo = repositorio.obtener_torneo_por_id( reserva.get("id_torneo") )

    # Stripe no deja cobrar menos de 50 centimos: si el torneo es gratis, no se paga
    if float(torneo.get("precio_inscripcion") or 0) < 0.5:
        return redirect( DOMINIO + "/gracias?id_reserva=" + str(id_reserva) )

    try:
        sesion = stripe.checkout.Session.create(
            line_items = [
                {
                    "price_data" : {
                        "currency" : "eur" ,
                        "product_data" : {
                            "name" : "Inscripcion torneo " + torneo.get("juego")
                        } ,
                        # Stripe trabaja en centimos: 12 euros -> 1200
                        "unit_amount" : round( float(torneo.get("precio_inscripcion")) * 100 )
                    } ,
                    "quantity" : 1
                }
            ] ,
            mode = "payment" ,
            # le pasamos la id de la reserva para saber cual hay que marcar al volver
            success_url = DOMINIO + "/gracias?id_reserva=" + str(id_reserva),
            cancel_url = DOMINIO + "/repetir?id_reserva=" + str(id_reserva)
        ) # end sesion
    except stripe.StripeError:
        # si falla (por ejemplo, falta la clave en claves.py), no se puede pagar:
        # vamos a /repetir avisando del error
        return redirect( DOMINIO + "/repetir?id_reserva=" + str(id_reserva) + "&error=stripe" )

    # mandamos al usuario a la pagina de pago de Stripe
    return redirect(sesion.url, code=303)

@app.route("/gracias")
def gracias():
    # el usuario ha pagado: la reserva pasa a "Pagado"
    id_reserva = request.args.get("id_reserva")
    repositorio.marcar_reserva_pagada(id_reserva)
    reserva = repositorio.obtener_reserva_por_id(id_reserva)
    if not reserva:
        return redirect("/")
    torneo = repositorio.obtener_torneo_por_id( reserva.get("id_torneo") )
    return render_template("gracias.html", reserva = reserva, torneo = torneo)

@app.route("/repetir")
def repetir():
    # el usuario ha cancelado el pago: borramos la reserva si estaba sin pagar
    id_reserva = request.args.get("id_reserva")
    reserva = repositorio.obtener_reserva_por_id(id_reserva)
    if reserva and reserva.get("estado_pago") == "Pendiente":
        repositorio.borrar_reserva(id_reserva)
    # si venimos de un error de Stripe, lo mostramos
    error = None
    if request.args.get("error") == "stripe":
        error = "no se ha podido conectar con Stripe. Revisa la clave en claves.py"
    return render_template("repetir.html", reserva = reserva, error = error)

# --- parte publica
# Cuando se entra en la raiz "/" se devuelve la app de Angular ya compilada.
# Tambien en las direcciones de Angular (/torneos, /detalles-torneo/3...):
# asi, si alguien recarga la pagina o entra con un enlace directo en el
# hosting, Flask le da la app y Angular pinta la pagina que toque.
# (<path:resto> acepta cualquier cosa detras, por ejemplo "3")
@app.route("/")
@app.route("/torneos")
@app.route("/detalles-torneo/<path:resto>")
@app.route("/registro-reserva/<path:resto>")
def inicio(resto = None):
    return render_template("index.html")

@app.route("/fonts/<path:archivo>")
def fuentes(archivo):
    # El CSS de Angular pide las fuentes en /fonts/... y en Flask estan en
    # static/fonts. Esta ruta las devuelve desde ahi.
    return send_from_directory( os.path.join( RUTA_ACTUAL , "static" , "fonts" ) , archivo )


# --- administracion: entrar y salir

@app.route("/login-admin", methods = ["GET", "POST"])
def login_admin():
    # GET  -> muestra el formulario de la contraseña
    # POST -> comprueba la contraseña que se ha escrito
    if request.method == "POST":
        if request.form.get("pass", "") == claves.ADMIN_PASS:
            session["admin"] = "ok"   # a partir de ahora, validar_admin le deja pasar
            return redirect( url_for("listar_torneos") )
        return render_template("login.html", error = "contraseña incorrecta")
    return render_template("login.html")

@app.route("/salir-admin")
def salir_admin():
    # borramos la marca de admin de la sesion y volvemos a la parte publica
    session.pop("admin", None)
    return redirect("/")


# --- administracion: torneos
# Al igual que en java definiamos rutas que atender con @RequestMapping.
# TODAS llevan @validar_admin: sin haber entrado con la contraseña,
# no se puede ver ni cambiar nada.

@app.route("/admin")
@validar_admin
def inicio_admin():
    # pagina de bienvenida de la administracion
    return render_template("admin.html")

@app.route("/listar-torneos")
@validar_admin
def listar_torneos():
    # pedir los torneos a la base de datos
    # y devolver una vista (un html) donde listarlos
    torneos = repositorio.obtener_torneos()
    return render_template("torneos.html", data = torneos)

@app.route("/registrar-torneo")
@validar_admin
def registrar_torneo():
    # muestra el formulario vacio para crear un torneo
    return render_template("nuevo-torneo.html")

@app.route("/guardar-nuevo-torneo", methods = ["POST"])
@validar_admin
def guardar_nuevo_torneo():
    # Recibe los datos del formulario y los registra en la base de datos.
    # request.form.get("juego", "") lee el campo con name="juego" (o "" si no viene).
    # .strip() quita los espacios que sobran al principio y al final.
    juego = request.form.get("juego", "").strip()
    plataforma = request.form.get("plataforma", "").strip()
    ciudad = request.form.get("ciudad", "").strip()
    fecha = request.form.get("fecha", "").strip()
    precio_inscripcion = request.form.get("precio_inscripcion", "").strip()
    estado = request.form.get("estado", "")
    notas = request.form.get("notas", "").strip()
    genero = request.form.get("genero", "").strip()
    modo = request.form.get("modo", "").strip()
    desarrolladora = request.form.get("desarrolladora", "").strip()
    pegi = request.form.get("pegi", "")

    # validaciones
    error = validar_torneo(juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas,
                           genero, modo, desarrolladora, pegi)
    portada = request.files.get("portada")   # la imagen del <input type="file" name="portada">
    if not error and ( not portada or not portada.filename ):
        error = "debes subir una portada"
    if error:
        # volvemos a mostrar el formulario con el error y con lo que ya habia escrito
        # (t = request.form) para que no tenga que escribirlo todo otra vez
        return render_template("nuevo-torneo.html", error = error, t = request.form)

    # el formulario envia "2027-05-22T18:30" y lo guardamos como "2027-05-22 18:30"
    fecha = fecha.replace("T", " ")
    id_generada = repositorio.registrar_torneo(juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas,
                                               genero, modo, desarrolladora, pegi)

    # la portada se guarda con la id del torneo como nombre: 11.jpg
    ruta_portada = os.path.join( RUTA_IMAGENES , str(id_generada) + ".jpg" )
    portada.save(ruta_portada)
    guardar_imagenes_galeria(id_generada)

    # todo bien: volvemos al listado de torneos
    return redirect( url_for("listar_torneos") )

@app.route("/editar-torneo")
@validar_admin
def editar_torneo():
    # muestra el formulario con los datos del torneo ya rellenos
    id = request.args.get("id")
    torneo = repositorio.obtener_torneo_por_id(id)
    if not torneo:
        # si la id no existe, volvemos al listado
        return redirect( url_for("listar_torneos") )
    return render_template("editar-torneo.html", t = torneo,
                           imagenes = repositorio.obtener_imagenes_torneo(id))

@app.route("/guardar-cambios-torneo", methods = ["POST"])
@validar_admin
def guardar_cambios_torneo():
    # igual que guardar_nuevo_torneo, pero actualizando un torneo que ya existe
    id = request.form.get("id")   # viene en un <input type="hidden"> del formulario
    juego = request.form.get("juego", "").strip()
    plataforma = request.form.get("plataforma", "").strip()
    ciudad = request.form.get("ciudad", "").strip()
    fecha = request.form.get("fecha", "").strip()
    precio_inscripcion = request.form.get("precio_inscripcion", "").strip()
    estado = request.form.get("estado", "")
    notas = request.form.get("notas", "").strip()
    genero = request.form.get("genero", "").strip()
    modo = request.form.get("modo", "").strip()
    desarrolladora = request.form.get("desarrolladora", "").strip()
    pegi = request.form.get("pegi", "")

    error = validar_torneo(juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas,
                           genero, modo, desarrolladora, pegi)
    if error:
        return render_template("editar-torneo.html", error = error, t = request.form,
                               imagenes = repositorio.obtener_imagenes_torneo(id))

    fecha = fecha.replace("T", " ")
    repositorio.editar_torneo(id, juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas,
                              genero, modo, desarrolladora, pegi)

    # la portada solo se cambia si se ha subido una nueva
    portada = request.files.get("portada")
    if portada and portada.filename:
        portada.save( os.path.join( RUTA_IMAGENES , str(id) + ".jpg" ) )
    # las imagenes nuevas del carrusel se añaden a las que ya habia
    guardar_imagenes_galeria(id)

    return redirect( url_for("listar_torneos") )

@app.route("/borrar-torneo")
@validar_admin
def borrar_torneo():
    id = request.args.get("id")
    # primero borramos los archivos de imagen del torneo (carrusel y portada)
    for imagen in repositorio.obtener_imagenes_torneo(id):
        borrar_archivo( os.path.join( RUTA_GALERIA , imagen.get("archivo") ) )
    borrar_archivo( os.path.join( RUTA_IMAGENES , str(id) + ".jpg" ) )
    # despues el torneo de la base de datos (con sus reservas e imagenes)
    repositorio.borrar_torneo(id)
    return redirect( url_for("listar_torneos") )

@app.route("/borrar-imagen")
@validar_admin
def borrar_imagen():
    # borra una sola imagen del carrusel
    id = request.args.get("id")
    imagen = repositorio.obtener_imagen_por_id(id)
    if not imagen:
        return redirect( url_for("listar_torneos") )
    borrar_archivo( os.path.join( RUTA_GALERIA , imagen.get("archivo") ) )
    repositorio.borrar_imagen(id)
    # volvemos a la pagina de editar del mismo torneo
    return redirect( url_for("editar_torneo", id = imagen.get("id_torneo")) )


# --- administracion: reservas

@app.route("/listar-reservas")
@validar_admin
def listar_reservas():
    # Si llega ?id_torneo=3 (enlace "ver reservas" de un torneo), solo se
    # muestran las reservas de ese torneo. Si no llega, se muestran todas.
    id_torneo = request.args.get("id_torneo")
    torneo = repositorio.obtener_torneo_por_id(id_torneo) if id_torneo else None
    return render_template("reservas.html", torneo = torneo,
                           reservas = repositorio.obtener_reservas( torneo.get("id") if torneo else None ))

@app.route("/editar-reserva")
@validar_admin
def editar_reserva():
    id = request.args.get("id")
    reserva = repositorio.obtener_reserva_por_id(id)
    if not reserva:
        return redirect( url_for("listar_reservas") )
    # tambien mandamos la lista de torneos para el desplegable "cambiar de torneo"
    return render_template("editar-reserva.html", r = reserva, torneos = repositorio.obtener_torneos())

@app.route("/guardar-cambios-reserva", methods = ["POST"])
@validar_admin
def guardar_cambios_reserva():
    id = request.form.get("id")
    # to_dict() convierte todos los campos del formulario en un diccionario
    reserva = request.form.to_dict()

    # mismas comprobaciones que cuando se reserva desde la web
    error = validar_reserva(reserva)
    torneo = repositorio.obtener_torneo_por_id( reserva.get("id_torneo") )
    if not error and not torneo:
        error = "el torneo elegido no existe"
    if not error:
        error = validar_edad_pegi(reserva, torneo)
    if error:
        return render_template("editar-reserva.html", error = error, r = reserva,
                               torneos = repositorio.obtener_torneos())

    repositorio.editar_reserva(id, reserva)
    return redirect( url_for("listar_reservas") )

@app.route("/borrar-reserva")
@validar_admin
def borrar_reserva():
    id = request.args.get("id")
    repositorio.borrar_reserva(id)
    return redirect( url_for("listar_reservas") )


# --- arrancar el servidor
# El "if" hace que el servidor solo arranque cuando ejecutamos este
# archivo directamente (python flask_app.py), y no cuando otro archivo
# lo importa (por ejemplo el hosting). Es la forma correcta de hacerlo.
if __name__ == "__main__":
    app.config['DEBUG'] = True   # modo pruebas: muestra los errores y se reinicia solo al guardar cambios
    app.run()
