// --- modelo torneo
// Describe que datos tiene un torneo. Coincide con las columnas de la
// tabla "torneos" de la base de datos (y con el JSON que envia Flask).
// El "?" significa que ese dato puede venir vacio.
export class Torneo{
    id:number = -1                // numero unico del torneo (-1 = todavia no cargado)
    juego?:string                 // ej. "Valorant"
    plataforma?:string            // ej. "PC"
    ciudad?:string                // donde se juega
    fecha?:string                 // ya viene formateada: "13/02/2027 16:00"
    precio_inscripcion?:number    // en euros
    estado?:string                // "Abierto", "Completo" o "Cancelado"
    notas?:string                 // texto libre del organizador
    // ficha del juego
    genero?:string                // ej. "Shooter táctico"
    modo?:string                  // ej. "Equipos de 5 contra 5"
    desarrolladora?:string        // ej. "Riot Games"
    pegi?:number                  // edad minima recomendada: 3, 7, 12, 16 o 18
}
