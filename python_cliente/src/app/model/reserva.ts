// --- modelo reserva
// Los datos que rellena un jugador para apuntarse a un torneo.
// Empiezan vacios ("") y se van llenando con el formulario.
export class Reserva{
    id:number = -1
    nombre:string = ""
    apellidos:string = ""
    email:string = ""
    telefono:string = ""
    nick:string = ""          // nombre de jugador
    equipo:string = ""
    edad?:number              // sin valor hasta que la escriba
    ciudad:string = ""
    valoracion:number = 0     // estrellas que le da al juego (0 = sin elegir)
}
