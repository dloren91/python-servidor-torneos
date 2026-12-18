// --- pagina: formulario de reserva
// El jugador rellena sus datos para apuntarse a un torneo.
// Primero se comprueban aqui (para avisar rapido) y luego el servidor
// los vuelve a comprobar (porque desde el navegador se pueden saltar).
import { Component, inject, OnInit, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { Reserva } from '../model/reserva';
import { FormsModule } from '@angular/forms';
import { ServicioTorneos } from '../servicio-torneos';
import { Torneo } from '../model/torneo';

@Component({
  imports: [FormsModule],   // FormsModule permite usar [(ngModel)] en los inputs
  selector: 'app-registro-reserva',
  styleUrl: './registro-reserva.css',
  templateUrl: './registro-reserva.html',
})
export class RegistroReserva implements OnInit {

  id_torneo:number = -1
  // los datos del formulario. Gracias a [(ngModel)], lo que se escribe
  // en cada input se guarda automaticamente aqui
  reserva:Reserva = new Reserva
  torneo = signal<Torneo>(new Torneo)   // para mostrar a que torneo se apunta y su PEGI
  enviando = signal<boolean>(false)     // true mientras esperamos al servidor (desactiva el boton)

  servicioTorneos:ServicioTorneos = inject(ServicioTorneos)
  activatedRoute:ActivatedRoute = inject(ActivatedRoute)   // para leer la id de la direccion
  router:Router = inject(Router)

  ngOnInit(){
    // leemos la id de la direccion: /registro-reserva/3 -> 3
    this.id_torneo = Number(this.activatedRoute.snapshot.paramMap.get("id"))
    // y pedimos los datos de ese torneo
    this.servicioTorneos.obtenerDetallesTorneo(this.id_torneo)
      .subscribe( res => this.torneo.set(res) )
  }

  esGratis():boolean{
    // Stripe no cobra menos de 0.50 euros: por debajo, el torneo es gratis
    return Number(this.torneo().precio_inscripcion) < 0.5
  }

  volver(){
    // vuelve a los detalles del mismo torneo
    this.router.navigate(["detalles-torneo", this.id_torneo])
  }

  registrarReserva(){
    // 1. comprobamos los datos aqui
    let error = this.validarReserva()
    if ( error != "" ){
      alert(error)   // si hay error, avisamos y no seguimos
      return
    }
    // 2. si estan bien, los mandamos al servidor
    this.enviando.set(true)   // desactivamos el boton para no enviar dos veces
    this.servicioTorneos.registrarReserva(
      this.reserva, this.id_torneo).subscribe({
        next : res => this.respuestaRegistroReserva(res),
        // si el servidor no contesta (Flask apagado...), avisamos y reactivamos el boton
        error : () => {
          alert("no se ha podido conectar con el servidor")
          this.enviando.set(false)
        }
      })
  }

  // Validaciones en el cliente. Devuelve el texto del error, o "" si todo esta bien.
  // .test(texto) comprueba si el texto cumple la "plantilla" (expresion regular).
  // .trim() quita los espacios de los lados.
  validarReserva():string{
    let r = this.reserva
    if ( ! /^[a-zA-Z\sáéíóúñüÁÉÍÓÚÑÜ]{2,50}$/.test(r.nombre.trim()) ){
      return "nombre debe tener entre 2 y 50 letras"
    }
    if ( ! /^[a-zA-Z\sáéíóúñüÁÉÍÓÚÑÜ\-]{2,80}$/.test(r.apellidos.trim()) ){
      return "apellidos debe tener entre 2 y 80 letras"
    }
    if ( ! /^[\w\.\-]+@[\w\-]+(\.[\w\-]+)+$/.test(r.email.trim()) ){
      return "el email no tiene un formato valido"
    }
    if ( ! /^[6789]\d{8}$/.test(r.telefono.trim()) ){
      return "el telefono debe tener 9 cifras y empezar por 6, 7, 8 o 9"
    }
    if ( ! /^[a-zA-Z0-9_\-\.]{3,20}$/.test(r.nick.trim()) ){
      return "el nick debe tener entre 3 y 20 caracteres (letras, numeros, _ - .)"
    }
    if ( ! /^[a-zA-Z0-9\sáéíóúñüÁÉÍÓÚÑÜ\-]{2,40}$/.test(r.equipo.trim()) ){
      return "equipo debe tener entre 2 y 40 caracteres"
    }
    // la edad tiene que existir, ser un numero entero y estar entre 12 y 99
    if ( r.edad == undefined || r.edad == null || !Number.isInteger(Number(r.edad))
        || r.edad < 12 || r.edad > 99 ){
      return "la edad debe ser un numero entre 12 y 99"
    }
    if ( ! /^[a-zA-Z\sáéíóúñüÁÉÍÓÚÑÜ\-]{2,50}$/.test(r.ciudad.trim()) ){
      return "ciudad debe tener entre 2 y 50 letras"
    }
    if ( r.valoracion < 1 || r.valoracion > 5 ){
      return "valora el juego de 1 a 5 estrellas"
    }
    // el jugador tiene que tener la edad PEGI del juego
    let pegi = this.torneo().pegi
    if ( pegi && r.edad < pegi ){
      return "este juego es PEGI " + pegi + ": tienes que tener al menos " + pegi + " años"
    }
    return ""
  }

  respuestaRegistroReserva(res:number|string){
    // typeof dice de que tipo es un dato: "number" (numero) o "string" (texto)
    if ( typeof res == "number" ){
      // ha llegado la id de la reserva: todo bien, nos vamos a pagar
      this.servicioTorneos.irAPagar(res)
    }else{
      // ha llegado un texto: es un error, lo mostramos y dejamos corregirlo
      alert(res)
      this.enviando.set(false)
    }
  }

}
