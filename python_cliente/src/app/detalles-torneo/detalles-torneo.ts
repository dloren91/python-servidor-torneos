// --- pagina: detalles de un torneo
// Muestra todo sobre un torneo:
//   - carrusel con la portada y las imagenes extra
//   - graficas de los jugadores apuntados
//   - cuenta atras hasta que empieza
//   - datos del torneo, ficha del juego y boton para apuntarse
import { Component, inject, OnDestroy, OnInit, signal } from '@angular/core';
import { Torneo } from '../model/torneo';
import { Estadisticas } from '../model/estadisticas';
import { ActivatedRoute, Router } from '@angular/router';
import { ServicioTorneos } from '../servicio-torneos';

// Un "trozo" de la grafica circular de edades
interface TrozoGrafica {
  nombre:string       // ej. "18 a 29"
  total:number        // cuantos jugadores hay en ese tramo
  porcentaje:number   // ej. 44 (para la leyenda)
  dash:string         // cuanto ocupa el trozo en el circulo (lo usa el SVG)
  offset:number       // donde empieza el trozo dentro del circulo
  color:string        // clase CSS con su color: "color-0", "color-1"...
}

// Lo que se muestra en la cuenta atras
interface CuentaAtras {
  dias:string
  horas:string
  minutos:string
  segundos:string
  terminado:boolean   // true si el torneo ya ha empezado
}

@Component({
  imports: [],
  selector: 'app-detalles-torneo',
  styleUrl: './detalles-torneo.css',
  templateUrl: './detalles-torneo.html',
})
export class DetallesTorneo implements OnInit, OnDestroy {

  // datos del torneo (empieza vacio hasta que responde el servidor)
  torneo = signal<Torneo>(new Torneo)
  id_torneo:number = -1

  // ---------- carrusel ----------
  imagenes = signal<string[]>([])   // direcciones de todas las imagenes (la portada la primera)
  indice = signal<number>(0)        // cual se esta viendo ahora (0 = la primera)

  // ---------- graficas de jugadores apuntados ----------
  estadisticas = signal<Estadisticas>(new Estadisticas)
  trozosEdades = signal<TrozoGrafica[]>([])   // trozos de la grafica circular
  maximoCiudades = signal<number>(1)          // la ciudad con mas jugadores (su barra mide el 100%)
  estrellasLlenas = signal<number>(0)         // estrellas que se pintan amarillas en la valoracion

  // ---------- cuenta atras ----------
  cuentaAtras = signal<CuentaAtras>({ dias: "0", horas: "00", minutos: "00", segundos: "00", terminado: false })
  temporizador?:ReturnType<typeof setInterval>   // el "reloj" que la actualiza cada segundo

  activatedRoute:ActivatedRoute = inject(ActivatedRoute)   // para leer la id de la direccion
  servicioTorneos:ServicioTorneos = inject(ServicioTorneos)
  router:Router = inject(Router)

  // se ejecuta una vez al abrir la pagina
  ngOnInit(){
    // leemos la id de la direccion: /detalles-torneo/3 -> 3
    this.id_torneo = Number(this.activatedRoute.snapshot.paramMap.get("id"))

    // mientras llegan las imagenes extra, el carrusel ya muestra la portada
    this.imagenes.set([ this.servicioTorneos.urlPortada(this.id_torneo) ])

    // hacemos las tres peticiones al servidor a la vez.
    // Cada una, cuando llegue su respuesta, llama a su funcion "procesar..."
    this.servicioTorneos.obtenerDetallesTorneo(this.id_torneo)
      .subscribe(res => this.procesarRespuesta(res) )
    this.servicioTorneos.obtenerImagenesTorneo(this.id_torneo)
      .subscribe(res => this.procesarImagenes(res) )
    this.servicioTorneos.obtenerEstadisticasTorneo(this.id_torneo)
      .subscribe(res => this.procesarEstadisticas(res) )
  }

  // se ejecuta al salir de la pagina
  ngOnDestroy(){
    // paramos el reloj de la cuenta atras (si no, seguiria funcionando por detras
    // aunque ya no se vea, gastando memoria: es una buena practica pararlo)
    clearInterval(this.temporizador)
  }

  procesarRespuesta(res:Torneo){
    this.torneo.set(res)
    // calculamos la cuenta atras ya, y despues cada 1000 milisegundos (1 segundo)
    this.actualizarCuentaAtras()
    this.temporizador = setInterval( () => this.actualizarCuentaAtras() , 1000 )
  }

  procesarImagenes(res:string[]){
    // res es una lista de nombres de archivo: ["CarruselTekken1.jpg", ...]
    // los convertimos en direcciones completas y ponemos la portada la primera
    let galeria = res.map( archivo => this.servicioTorneos.urlGaleria(archivo) )
    this.imagenes.set([ this.servicioTorneos.urlPortada(this.id_torneo) , ...galeria ])
  }

  procesarEstadisticas(res:Estadisticas){
    this.estadisticas.set(res)

    // --- grafica circular de edades ---
    // El circulo del SVG mide 100 de contorno, asi cada trozo ocupa
    // exactamente su porcentaje: un 25% ocupa 25 de los 100.
    let acumulado = 0   // cuanto circulo llevamos ocupado con los trozos anteriores
    let trozos = res.edades.map( (e, i) => {
      let porcentaje = res.total > 0 ? e.total * 100 / res.total : 0
      let trozo:TrozoGrafica = {
        nombre : e.nombre,
        total : e.total,
        porcentaje : Math.round(porcentaje),
        dash : porcentaje + " " + (100 - porcentaje),   // "25 75" = 25 pintado y 75 vacio
        offset : 25 - acumulado,   // empieza donde acabo el anterior (25 = empezar arriba, no a la derecha)
        color : "color-" + i
      }
      acumulado += porcentaje
      return trozo
    })
    this.trozosEdades.set(trozos)

    // --- grafica de barras de ciudades ---
    // la ciudad con mas jugadores tiene la barra entera; las demas, proporcional
    this.maximoCiudades.set( Math.max( 1, ...res.ciudades.map( c => c.total ) ) )

    // --- estrellas de la valoracion media (redondeando: 4.3 -> 4 estrellas) ---
    this.estrellasLlenas.set( Math.round(res.valoracion_media) )
  }

  actualizarCuentaAtras(){
    // la fecha llega como "08/05/2027 17:00"
    let fecha = this.torneo().fecha
    if ( !fecha ){
      return
    }
    // la separamos en partes para crear una fecha de JavaScript
    let [dia, hora] = fecha.split(" ")                       // "08/05/2027" y "17:00"
    let [d, m, a] = dia.split("/").map(Number)               // 8, 5, 2027
    let [h, min] = (hora || "00:00").split(":").map(Number)  // 17, 0
    let inicio = new Date(a, m - 1, d, h, min)               // ojo: en JavaScript los meses empiezan en 0

    // segundos que faltan desde ahora hasta el inicio
    let restante = Math.floor( (inicio.getTime() - Date.now()) / 1000 )
    if ( restante <= 0 ){
      this.cuentaAtras.set({ dias: "0", horas: "00", minutos: "00", segundos: "00", terminado: true })
      return
    }

    // pasamos los segundos a dias, horas, minutos y segundos
    // (86400 segundos = 1 dia, 3600 = 1 hora, 60 = 1 minuto; % es "el resto de dividir")
    let dosCifras = (n:number) => String(n).padStart(2, "0")   // 5 -> "05"
    this.cuentaAtras.set({
      dias : String( Math.floor(restante / 86400) ),
      horas : dosCifras( Math.floor(restante % 86400 / 3600) ),
      minutos : dosCifras( Math.floor(restante % 3600 / 60) ),
      segundos : dosCifras( restante % 60 ),
      terminado : false
    })
  }

  // ---------- botones del carrusel ----------

  anterior(){
    // va a la imagen anterior; si estamos en la primera, salta a la ultima
    let total = this.imagenes().length
    this.indice.set( (this.indice() - 1 + total) % total )
  }

  siguiente(){
    // va a la imagen siguiente; si estamos en la ultima, vuelve a la primera
    let total = this.imagenes().length
    this.indice.set( (this.indice() + 1) % total )
  }

  ponerImagenPorDefecto(evento:Event){
    // si una imagen no existe, ponemos la imagen por defecto
    (evento.target as HTMLImageElement).src = this.servicioTorneos.urlImagenPorDefecto()
  }

  // ---------- navegacion ----------

  registrarReserva(id:number){
    // va al formulario de reserva de este torneo
    this.router.navigate(["registro-reserva", id])
  }

  volver(){
    this.router.navigate(["torneos"])
  }

}
