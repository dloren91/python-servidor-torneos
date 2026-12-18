# --- conexion con la base de datos
# Usamos SQLite: una base de datos que se guarda en un solo archivo
# (torneos.db) dentro de esta misma carpeta. No hay que instalar nada.
# Es como el H2 que usabamos en java.
#
# Cada vez que alguien se conecta, la funcion iniciar_bd() comprueba que
# las tablas existen. Si no existen, las crea; y si es la primera vez,
# mete unos torneos de prueba.

import sqlite3   # herramienta de python para usar bases de datos SQLite
import os        # para construir la ruta del archivo

# Ruta completa del archivo de la base de datos: .../model/torneos.db
DB_PATH = os.path.join( os.path.dirname(__file__) , "torneos.db" )


def conectar():
    # abre la base de datos, se asegura de que las tablas existen y devuelve la conexion
    con = sqlite3.connect(DB_PATH)
    iniciar_bd(con)
    return con


def anadir_columnas_que_falten(cursor, tabla, columnas_nuevas):
    # Si la base de datos es de una version anterior del proyecto, a una tabla
    # le pueden faltar columnas que hemos añadido despues. Esta funcion las añade
    # sin borrar nada de lo que ya habia.
    # columnas_nuevas es un diccionario:  { "nombre_columna" : "TIPO" }

    # PRAGMA table_info nos dice que columnas tiene ya la tabla
    columnas_actuales = [ c[1] for c in cursor.execute("PRAGMA table_info(" + tabla + ")") ]
    for columna in columnas_nuevas:
        if columna not in columnas_actuales:
            cursor.execute("ALTER TABLE " + tabla + " ADD COLUMN " + columna + " " + columnas_nuevas[columna])


def iniciar_bd(con):
    # crear las tablas de la aplicacion si no existen
    cursor = con.cursor()   # el cursor es lo que usamos para lanzar ordenes SQL

    # ---------- TABLA TORNEOS ----------
    # "IF NOT EXISTS" hace que solo se cree la primera vez
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS torneos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,   -- numero unico que se pone solo (1, 2, 3...)
        juego TEXT NOT NULL,                    -- NOT NULL = obligatorio
        plataforma TEXT NOT NULL,
        ciudad TEXT NOT NULL,
        fecha TEXT NOT NULL,                    -- formato: 'YYYY-MM-DD HH:MM'
        precio_inscripcion REAL,                -- REAL = numero con decimales
        estado TEXT DEFAULT 'Abierto',          -- 'Abierto', 'Completo' o 'Cancelado'
        notas TEXT
    );
    ''')
    # columnas de la "ficha del juego", añadidas despues
    anadir_columnas_que_falten(cursor, "torneos", {
        "genero" : "TEXT", "modo" : "TEXT", "desarrolladora" : "TEXT", "pegi" : "INTEGER"
    })

    # ---------- TABLA RESERVAS ----------
    # cada reserva es un jugador apuntado a un torneo (id_torneo)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reservas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            apellidos TEXT NOT NULL,
            telefono TEXT NOT NULL,
            email TEXT NOT NULL,
            nick TEXT NOT NULL,
            equipo TEXT,
            edad INTEGER,
            ciudad TEXT,
            valoracion INTEGER,                 -- estrellas que le da al juego (1 a 5)
            id_torneo INTEGER,
            FOREIGN KEY (id_torneo) REFERENCES torneos(id)   -- relaciona la reserva con su torneo
        );
        ''')
    anadir_columnas_que_falten(cursor, "reservas", {
        "nick" : "TEXT DEFAULT ''", "equipo" : "TEXT", "edad" : "INTEGER",
        "ciudad" : "TEXT", "valoracion" : "INTEGER"
    })
    # columnas del pago con Stripe:
    #   estado_pago    -> "Pagado" o "Pendiente" (las reservas antiguas quedan como "Pagado")
    #   importe        -> euros que cuesta la inscripcion
    anadir_columnas_que_falten(cursor, "reservas", {
        "estado_pago" : "TEXT DEFAULT 'Pagado'", "importe" : "REAL"
    })

    # ---------- TABLA IMAGENES (carrusel) ----------
    # guarda el nombre de cada imagen extra y a que torneo pertenece
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS imagenes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            archivo TEXT NOT NULL,              -- nombre del archivo, ej. CarruselTekken1.jpg
            id_torneo INTEGER,
            FOREIGN KEY (id_torneo) REFERENCES torneos(id)
        );
        ''')

    # ---------- DATOS DE PRUEBA ----------
    # Contamos cuantos torneos hay. Si no hay ninguno, metemos 10 de ejemplo.
    cursor.execute("SELECT COUNT(*) FROM torneos")
    cantidad = cursor.fetchone()[0]

    if cantidad == 0:
        # cada linea es un torneo: (juego, plataforma, ciudad, fecha, precio, estado, notas)
        torneos_prueba = [
            ("League of Legends", "PC", "Madrid", "2027-01-16 17:00", 25.00, "Completo", "Equipos de 5 jugadores - Formato eliminatoria"),
            ("EA Sports FC 26", "PlayStation 5", "Barcelona", "2027-01-30 11:00", 10.00, "Abierto", "Partidos 1 contra 1 de 6 minutos por parte"),
            ("Valorant", "PC", "Sevilla", "2027-02-13 16:00", 20.00, "Abierto", "Equipos de 5 - Mapas elegidos por veto"),
            ("Super Smash Bros Ultimate", "Nintendo Switch", "Bilbao", "2027-02-27 12:00", 8.00, "Completo", "Trae tu propio mando"),
            ("Rocket League", "PC", "Valencia", "2027-03-13 17:30", 12.00, "Abierto", "Equipos de 3 jugadores"),
            ("Street Fighter 6", "PlayStation 5", "Madrid", "2027-03-27 18:00", 15.00, "Abierto", "Doble eliminación"),
            ("Mario Kart 8 Deluxe", "Nintendo Switch", "Zaragoza", "2027-04-10 11:30", 5.00, "Abierto", None),
            ("Fortnite", "PC", "Málaga", "2027-04-24 16:00", 10.00, "Cancelado", "Reembolso automático en proceso"),
            ("Counter-Strike 2", "PC", "A Coruña", "2027-05-08 17:00", 25.00, "Abierto", "Prohibida la participación a menores de 16 sin autorización"),
            ("Tekken 8", "Xbox Series X", "Valladolid", "2027-05-22 18:30", 12.00, "Abierto", "Premio para los tres primeros puestos")
        ]

        # executemany lanza el mismo INSERT una vez por cada torneo de la lista.
        # Los "?" se sustituyen por los datos (asi nunca metemos texto directamente
        # en el SQL, que es una mala practica y es peligroso)
        cursor.executemany('''
            INSERT INTO torneos (juego, plataforma, ciudad, fecha, precio_inscripcion, estado, notas)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', torneos_prueba)

    # ---------- FICHA DE LOS JUEGOS DE PRUEBA ----------
    # Rellenamos genero, modo, desarrolladora y PEGI de los 10 juegos de prueba,
    # pero solo si todavia no la tienen (pegi IS NULL). Asi no machacamos lo que
    # se haya cambiado desde la administracion.
    # (edades PEGI oficiales de pegi.info, diciembre 2026)
    fichas = {
        "League of Legends" : ( "MOBA" , "Equipos de 5 contra 5" , "Riot Games" , 12 ),
        "EA Sports FC 26" : ( "Fútbol" , "1 contra 1" , "EA Sports" , 16 ),
        "Valorant" : ( "Shooter táctico" , "Equipos de 5 contra 5" , "Riot Games" , 16 ),
        "Super Smash Bros Ultimate" : ( "Lucha" , "Todos contra todos" , "Nintendo" , 12 ),
        "Rocket League" : ( "Fútbol con coches" , "Equipos de 3 contra 3" , "Psyonix" , 3 ),
        "Street Fighter 6" : ( "Lucha" , "1 contra 1" , "Capcom" , 12 ),
        "Mario Kart 8 Deluxe" : ( "Carreras" , "Hasta 12 jugadores" , "Nintendo" , 3 ),
        "Fortnite" : ( "Battle royale" , "Escuadras de 4" , "Epic Games" , 12 ),
        "Counter-Strike 2" : ( "Shooter táctico" , "Equipos de 5 contra 5" , "Valve" , 16 ),
        "Tekken 8" : ( "Lucha" , "1 contra 1" , "Bandai Namco" , 16 )
    }
    for juego in fichas:
        genero, modo, desarrolladora, pegi = fichas[juego]
        cursor.execute('''
            UPDATE torneos SET genero = ? , modo = ? , desarrolladora = ? , pegi = ?
            WHERE juego = ? AND pegi IS NULL
        ''', ( genero , modo , desarrolladora , pegi , juego ))

    # commit = guardar de verdad los cambios en el archivo (sin esto se perderian)
    con.commit()
