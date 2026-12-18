# --- cargar datos de prueba
# Mete 20 reservas inventadas en cada torneo para que las graficas de
# "Jugadores apuntados" tengan datos que mostrar.
#
# Como se usa (una sola vez, con Flask parado o arrancado, da igual):
#      cd flask_02_admin_torneos
#      python cargar_datos_prueba.py
#
# Se puede ejecutar las veces que quieras: antes de meter las nuevas,
# borra las reservas de prueba anteriores (las que tienen un email
# terminado en @prueba.com). Las reservas de verdad no se tocan.

import random                    # para elegir datos al azar
import model.conexion as conexion

# Con una "semilla" fija, el azar sale siempre igual: cada vez que se
# ejecuta el script se generan exactamente los mismos datos
random.seed(2027)

RESERVAS_POR_TORNEO = 20

# --- Listas de donde se sacan los datos al azar ---
NOMBRES = [ "Lucía", "Hugo", "Martina", "Mateo", "Sofía", "Leo", "Valeria", "Daniel",
            "Paula", "Pablo", "Julia", "Álvaro", "Carla", "Adrián", "Sara", "Diego",
            "Alba", "Javier", "Noa", "Marcos", "Irene", "Sergio", "Elena", "Iván",
            "Carmen", "Rubén", "Laura", "Andrés", "Nerea", "Óscar" ]

APELLIDOS = [ "García", "Martínez", "López", "Sánchez", "Pérez", "Gómez", "Fernández",
              "Ruiz", "Díaz", "Moreno", "Muñoz", "Álvarez", "Romero", "Navarro",
              "Torres", "Domínguez", "Vázquez", "Ramos", "Gil", "Serrano" ]

TROZOS_NICK = [ "Shadow", "Pixel", "Ninja", "Rayo", "Lobo", "Fenix", "Titan", "Zero",
                "Blaze", "Ghost", "Viper", "Nova", "Storm", "Ace", "Rex", "Kira" ]

EQUIPOS = [ "Los Invencibles", "Team Rayo", "Dragones Rojos", "Furia Gamer", "Lobos Negros",
            "Titanes", "Escuadron Alfa", "Clan Fenix", "Tormenta", "Los Veteranos" ]

# Ciudades cercanas a la ciudad de cada torneo (la gente suele ir a torneos cerca de casa)
CIUDADES_CERCANAS = {
    "Madrid" : [ "Madrid", "Alcalá de Henares", "Getafe", "Toledo", "Guadalajara" ],
    "Barcelona" : [ "Barcelona", "Badalona", "Sabadell", "Girona", "Tarragona" ],
    "Sevilla" : [ "Sevilla", "Cádiz", "Huelva", "Córdoba", "Jerez" ],
    "Bilbao" : [ "Bilbao", "Vitoria", "San Sebastián", "Santander", "Barakaldo" ],
    "Valencia" : [ "Valencia", "Alicante", "Castellón", "Gandía", "Elche" ],
    "Zaragoza" : [ "Zaragoza", "Huesca", "Teruel", "Logroño", "Pamplona" ],
    "Málaga" : [ "Málaga", "Marbella", "Granada", "Almería", "Jaén" ],
    "A Coruña" : [ "A Coruña", "Santiago", "Vigo", "Lugo", "Ourense" ],
    "Valladolid" : [ "Valladolid", "Palencia", "Burgos", "León", "Salamanca" ],
}

# Tramos de edad con su "peso" (cuanto mas peso, mas jugadores de ese tramo).
# Asi salen mas jugadores jovenes, como en la realidad, pero hay de todo.
TRAMOS_EDAD = [ ( (12, 17) , 3 ), ( (18, 29) , 6 ), ( (30, 64) , 3 ), ( (65, 75) , 1 ) ]


def edad_al_azar(minima):
    # elige un tramo segun su peso y una edad dentro de el,
    # pero nunca por debajo de la edad minima (el PEGI del juego)
    while True:
        tramo = random.choices( [ t for t, peso in TRAMOS_EDAD ] , weights = [ peso for t, peso in TRAMOS_EDAD ] )[0]
        edad = random.randint( tramo[0] , tramo[1] )
        if edad >= minima:
            return edad


def ciudad_al_azar(ciudad_torneo):
    # el 50% de los jugadores son de la misma ciudad del torneo; el resto, de cerca
    cercanas = CIUDADES_CERCANAS.get( ciudad_torneo , [ ciudad_torneo ] )
    if random.random() < 0.5:
        return ciudad_torneo
    return random.choice(cercanas)


def valoracion_al_azar():
    # la mayoria de la gente valora bien el juego al que se apunta (3, 4 o 5 estrellas)
    return random.choices( [ 1, 2, 3, 4, 5 ] , weights = [ 1, 2, 5, 9, 8 ] )[0]


def main():
    con = conexion.conectar()
    cur = con.cursor()

    # 1. borramos las reservas de prueba que hubiera de antes
    cur.execute( "delete from reservas where email like '%@prueba.com'" )
    print("Reservas de prueba anteriores borradas:", cur.rowcount)

    # 2. recorremos todos los torneos
    cur.execute( "select id , juego , ciudad , pegi from torneos" )
    torneos = cur.fetchall()

    total = 0
    for id_torneo, juego, ciudad_torneo, pegi in torneos:
        # cada torneo tiene 5 equipos distintos (asi se repiten entre jugadores)
        equipos_torneo = random.sample( EQUIPOS , 5 )
        edad_minima = max( 12 , pegi or 12 )   # nunca menos de 12 (es lo que permite la web)

        for i in range(RESERVAS_POR_TORNEO):
            nombre = random.choice(NOMBRES)
            apellidos = random.choice(APELLIDOS) + " " + random.choice(APELLIDOS)
            nick = random.choice(TROZOS_NICK) + "_" + str( random.randint(10, 99) )
            # email unico: nombre + numero de torneo + numero de jugador
            email = nick.lower() + "." + str(id_torneo) + "." + str(i) + "@prueba.com"
            telefono = random.choice( [ "6", "7" ] ) + str( random.randint(10000000, 99999999) )

            cur.execute( "insert into " \
                "reservas( nombre , apellidos , telefono , email , nick , equipo , edad , ciudad , valoracion , id_torneo ) " \
                "values( ? , ? , ? , ? , ? , ? , ? , ? , ? , ? )" ,
                ( nombre , apellidos , telefono , email , nick ,
                  random.choice(equipos_torneo) , edad_al_azar(edad_minima) ,
                  ciudad_al_azar(ciudad_torneo) , valoracion_al_azar() , id_torneo ) )
            total += 1

        print("  " + juego + ": " + str(RESERVAS_POR_TORNEO) + " reservas (edad minima " + str(edad_minima) + ")")

    # 3. guardamos los cambios
    con.commit()
    cur.close()
    con.close()
    print("Listo: " + str(total) + " reservas de prueba creadas.")


# solo se ejecuta si lanzamos este archivo directamente
if __name__ == "__main__":
    main()