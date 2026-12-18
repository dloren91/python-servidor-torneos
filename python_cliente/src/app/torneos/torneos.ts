// --- pagina: listado de torneos
// Pide los torneos al servidor y los muestra en tarjetas.
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { Torneo } from '../model/torneo';
import { ServicioTorneos } from '../servicio-torneos';
import { Router } from '@angular/router';

@Component({
  imports: [],
  selector: 'app-torneos',
  styleUrl: './torneos.css',
  templateUrl: './torneos.html',
})
export class Torneos implements OnInit {

  // signal = una variable "vigilada": cuando cambia, Angular repinta el HTML solo
  torneos = signal<Torneo[]>([])   // empieza vacia hasta que llegan los datos

  // BUSCADOR: lo que el usuario escribe en la caja de buscar
  busqueda = signal<string>("")

  // computed = una signal que se calcula a partir de otras.
  // Cada vez que cambian "torneos" o "busqueda", se vuelve a calcular sola:
  // deja solo los torneos cuyo juego, ciudad o plataforma contienen el texto buscado
  torneosFiltrados = computed( () => {
    let texto = this.busqueda().trim().toLowerCase()   // en minusculas para que "mario" encuentre "Mario"
    return this.torneos().filter( t =>
      ( t.juego + " " + t.ciudad + " " + t.plataforma ).toLowerCase().includes(texto) )
  })

  // inject() nos da las herramientas que necesitamos (lo mismo que pedirlas en el constructor)
  servicioTorneos:ServicioTorneos = inject(ServicioTorneos)
  router:Router = inject(Router)   // para navegar a otra pagina

  // ngOnInit se ejecuta solo una vez, al abrir la pagina
  ngOnInit():void{
    // pedimos los torneos y, cuando lleguen, los guardamos
    this.servicioTorneos.obtenerTorneos().subscribe(
      res => this.procesarRespuestaTorneos(res) )
  }

  procesarRespuestaTorneos(res:Torneo[]){
    this.torneos.set(res)   // al cambiar la signal, el HTML muestra las tarjetas
  }

  buscar(evento:Event){
    // se ejecuta cada vez que se escribe una letra en el buscador
    this.busqueda.set( (evento.target as HTMLInputElement).value )
  }

  mostrarDetalles(t:Torneo){
    // navegar al componente detalles y darle la id que queremos mostrar
    // ej. /detalles-torneo/3
    this.router.navigate([ "detalles-torneo", t.id ])
  }

  ponerImagenPorDefecto(evento:Event){
    // si la portada no existe (da error al cargarla), ponemos la imagen por defecto
    (evento.target as HTMLImageElement).src = this.servicioTorneos.urlImagenPorDefecto()
  }

}
