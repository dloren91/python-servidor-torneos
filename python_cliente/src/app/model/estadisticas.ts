// --- modelo estadisticas
// Los datos que envia Flask para dibujar las graficas de "Jugadores
// apuntados" en la pagina de detalles de un torneo.

// un dato de una grafica: un nombre y cuantos hay
// ej. { nombre: "Madrid", total: 3 }
export class Dato{
    nombre:string = ""
    total:number = 0
}

export class Estadisticas{
    total:number = 0              // numero de jugadores apuntados
    edad_media:number = 0
    equipos:number = 0            // cuantos equipos distintos hay
    valoracion_media:number = 0   // media de estrellas (ej. 4.3)
    valoraciones:number = 0       // cuantos jugadores han valorado
    edades:Dato[] = []            // jugadores por tramo de edad (grafica circular)
    ciudades:Dato[] = []          // jugadores por ciudad (grafica de barras)
}
