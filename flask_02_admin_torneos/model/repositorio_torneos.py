# --- repositorio: todas las operaciones con la base de datos
# Aqui estan las funciones para crear, listar, editar y borrar
# torneos, reservas e imagenes.
#
# Todas siguen los mismos pasos:
#    1. con = conexion.conectar()   -> abrir la base de datos
#    2. sql = "..."                 -> escribir la orden SQL. Los datos
#                                      van con "?" y se pasan aparte
#                                      (asi es seguro, nunca se pegan al texto)
#    3. cur = con.cursor()          -> el cursor lanza la orden
#    4. cur.execute(sql, datos)     -> ejecutar la orden
#    5. con.commit()                -> GUARDAR los cambios (solo si cambiamos algo)
#    6. cur.close() / con.close()   -> cerrar al terminar (buena practica)
#
# Formatos de los resultados:
#    - conexion.sqlite3.Row : cada fila se lee como t.juego o t["juego"]
#                             (es lo que usan las plantillas HTML)
#    - dict_factory          : cada fila se convierte en diccionario
#                             (es lo que necesita jsonify para Angular)

from . import conexion


def dict_factory(cursor, row):
    # Convierte una fila de la base de datos en un diccionario.
    # Ejemplo: (3, "Valorant") -> { "id": 3, "juego": "Valorant" }
    # cursor.description tiene los nombres de las columnas
    return { columna[0]:row[i] for i,columna in enumerate(cursor.description) }


# --- torneos

def obtener_torneos():
    # todos los torneos, el mas nuevo primero (para las plantillas del admin)
    con = conexion.conectar()
    sql = "select * from torneos order by id desc"
    con.row_factory = conexion.sqlite3.Row
    cur = con.cursor()
    # en python hay diccionarios -> como un array donde cada elemento tiene una palabra asociada
    # numeros = [4,5,6]               # numeros[0] vale 4
    # torneo = { "juego" : "Valorant" } # torneo["juego"] vale "Valorant"
    cur.execute(sql)
    resultado = cur.fetchall()   # fetchall = traer todas las filas
    cur.close()
    con.close()
    return resultado

def obtener_torneos_json():
    # lo mismo que obtener_torneos, pero en diccionarios para mandarlos a Angular
    con = conexion.conectar()
    sql = "select * from torneos order by id desc"
    con.row_factory = dict_factory
    cur = con.cursor()
    cur.execute(sql)
    torneos = cur.fetchall()
    cur.close()
    con.close()
    return torneos

def obtener_torneo_por_id(id):
    # un solo torneo buscandolo por su id
    con = conexion.conectar()
    sql = "select * from torneos where id = ? "
    con.row_factory = dict_factory
    cur = con.cursor()
    cur.execute( sql , (id,) ) # la coma es necesaria para que python entienda que los parentesis son una tupla
    torneo = cur.fetchone()    # fetchone = traer solo una fila (o None si no existe)
    cur.close()
    con.close()
    return torneo

def registrar_torneo(juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas,
                     genero, modo, desarrolladora, pegi):
    # inserta un torneo nuevo. Hay un "?" por cada dato, en el mismo orden
    con = conexion.conectar()
    sql = "insert into " \
    "torneos( juego , plataforma , ciudad , fecha , precio_inscripcion , estado , notas , "\
    "genero , modo , desarrolladora , pegi ) "\
    "values( ? , ? , ? , ? , ? , ? , ? , ? , ? , ? , ? )"
    cur = con.cursor()
    cur.execute( sql , ( juego , plataforma , ciudad , fecha , precio_inscripcion , estado , notas ,
                        genero , modo , desarrolladora , pegi ) )
    con.commit()
    cur.close()
    con.close()
    return cur.lastrowid # devuelve la id que se le ha dado al torneo nuevo (la usamos para la portada)

def editar_torneo(id, juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas,
                  genero, modo, desarrolladora, pegi):
    # cambia los datos de un torneo que ya existe ("where id = ?" dice cual)
    con = conexion.conectar()
    sql = "update torneos set " \
    "juego = ? , plataforma = ? , ciudad = ? , fecha = ? , precio_inscripcion = ? , estado = ? , notas = ? , "\
    "genero = ? , modo = ? , desarrolladora = ? , pegi = ? "\
    "where id = ? "
    cur = con.cursor()
    cur.execute( sql , ( juego , plataforma , ciudad , fecha , precio_inscripcion , estado , notas ,
                        genero , modo , desarrolladora , pegi , id ) )
    con.commit()
    cur.close()
    con.close()

def borrar_torneo(id):
    # Al borrar un torneo se borran tambien sus reservas y sus imagenes.
    # Si no, quedarian reservas "huerfanas" apuntando a un torneo que ya no existe.
    con = conexion.conectar()
    cur = con.cursor()
    cur.execute( "delete from reservas where id_torneo = ? " , (id,) )
    cur.execute( "delete from imagenes where id_torneo = ? " , (id,) )
    cur.execute( "delete from torneos where id = ? " , (id,) )
    con.commit()
    cur.close()
    con.close()


# --- imagenes extra de cada torneo (carrusel)

def registrar_imagen(archivo, id_torneo):
    # apunta que el archivo "archivo" pertenece al torneo "id_torneo"
    con = conexion.conectar()
    sql = "insert into imagenes( archivo , id_torneo ) values( ? , ? )"
    cur = con.cursor()
    cur.execute( sql , ( archivo , id_torneo ) )
    con.commit()
    cur.close()
    con.close()
    return cur.lastrowid

def obtener_imagenes_torneo(id_torneo):
    # todas las imagenes de un torneo, en el orden en que se subieron
    con = conexion.conectar()
    sql = "select * from imagenes where id_torneo = ? order by id"
    con.row_factory = dict_factory
    cur = con.cursor()
    cur.execute( sql , (id_torneo,) )
    imagenes = cur.fetchall()
    cur.close()
    con.close()
    return imagenes

def obtener_imagen_por_id(id):
    # una sola imagen (la usamos para saber que archivo borrar)
    con = conexion.conectar()
    sql = "select * from imagenes where id = ? "
    con.row_factory = dict_factory
    cur = con.cursor()
    cur.execute( sql , (id,) )
    imagen = cur.fetchone()
    cur.close()
    con.close()
    return imagen

def borrar_imagen(id):
    con = conexion.conectar()
    cur = con.cursor()
    cur.execute( "delete from imagenes where id = ? " , (id,) )
    con.commit()
    cur.close()
    con.close()


# --- reservas

def obtener_reservas(id_torneo = None):
    # Todas las reservas con el nombre y la fecha de su torneo.
    # "from reservas as r, torneos as t where r.id_torneo = t.id" junta las dos
    # tablas: a cada reserva le pega los datos de su torneo.
    # strftime cambia el formato de la fecha a dia/mes/año
    # Si nos pasan id_torneo, solo devolvemos las reservas de ese torneo.
    con = conexion.conectar()
    sql = """
    SELECT r."id", r."nombre", r."apellidos", r."email", r."telefono", r."nick", r."equipo", r."valoracion",
    r."edad", r."ciudad", r."estado_pago", r."importe", t."juego",
    strftime('%d/%m/%Y %H:%M:%S',t."fecha") as fecha
    from reservas as r, "torneos" as t where r."id_torneo" = t."id"
    """
    parametros = ()
    if id_torneo:
        sql += ' and r."id_torneo" = ? '
        parametros = (id_torneo,)
    sql += ' order by r."id" desc '
    con.row_factory = conexion.sqlite3.Row
    cur = con.cursor()
    cur.execute(sql, parametros)
    resultado = cur.fetchall()
    cur.close()
    con.close()
    return resultado

def obtener_reservas_de_torneo(id_torneo):
    # Las reservas de un torneo concreto. Solo pedimos los datos que
    # necesitan las graficas de la parte publica (no hace falta mas).
    # Solo cuentan las reservas pagadas (las "Pendiente" aun no son jugadores apuntados)
    con = conexion.conectar()
    sql = "select edad , ciudad , equipo , valoracion from reservas where id_torneo = ? and estado_pago = 'Pagado' "
    con.row_factory = dict_factory
    cur = con.cursor()
    cur.execute( sql , (id_torneo,) )
    reservas = cur.fetchall()
    cur.close()
    con.close()
    return reservas

def obtener_reserva_por_id(id):
    con = conexion.conectar()
    sql = "select * from reservas where id = ? "
    con.row_factory = dict_factory
    cur = con.cursor()
    cur.execute( sql , (id,) )
    reserva = cur.fetchone()
    cur.close()
    con.close()
    return reserva

def registrar_reserva_torneo(data, estado_pago, importe):
    # "data" es lo que envia Angular: { "id_torneo": 3, "reserva": { nombre, ... } }
    # estado_pago: "Pendiente" (va a pagar con Stripe) o "Pagado" (torneo gratis)
    con = conexion.conectar()
    sql = "insert into " \
    "reservas( nombre , apellidos , telefono , email , nick , equipo , edad , ciudad , valoracion , id_torneo , "\
    "estado_pago , importe ) "\
    "values( ? , ? , ? , ? , ? , ? , ? , ? , ? , ? , ? , ? )"
    cur = con.cursor()
    id_torneo = data.get("id_torneo")
    reserva = data.get("reserva")

    cur.execute( sql , ( reserva.get("nombre") , reserva.get("apellidos") , reserva.get("telefono") ,
                        reserva.get("email") , reserva.get("nick") , reserva.get("equipo") ,
                        reserva.get("edad") , reserva.get("ciudad") , reserva.get("valoracion") , id_torneo ,
                        estado_pago , importe ) )
    con.commit()
    cur.close()
    con.close()
    return cur.lastrowid # devuelve la id generada

def marcar_reserva_pagada(id):
    # Stripe nos ha confirmado el pago: la reserva pasa de "Pendiente" a "Pagado"
    con = conexion.conectar()
    cur = con.cursor()
    cur.execute( "update reservas set estado_pago = 'Pagado' where id = ? " , (id,) )
    con.commit()
    cur.close()
    con.close()

def editar_reserva(id, reserva):
    # "reserva" es un diccionario con los campos del formulario de editar
    con = conexion.conectar()
    sql = "update reservas set " \
    "nombre = ? , apellidos = ? , telefono = ? , email = ? , nick = ? , equipo = ? , edad = ? , ciudad = ? , "\
    "valoracion = ? , id_torneo = ? "\
    "where id = ? "
    cur = con.cursor()
    cur.execute( sql , ( reserva.get("nombre") , reserva.get("apellidos") , reserva.get("telefono") ,
                        reserva.get("email") , reserva.get("nick") , reserva.get("equipo") ,
                        reserva.get("edad") , reserva.get("ciudad") , reserva.get("valoracion") ,
                        reserva.get("id_torneo") , id ) )
    con.commit()
    cur.close()
    con.close()

def borrar_reserva(id):
    con = conexion.conectar()
    cur = con.cursor()
    cur.execute( "delete from reservas where id = ? " , (id,) )
    con.commit()
    cur.close()
    con.close()
