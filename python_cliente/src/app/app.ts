// --- componente principal (app)
// Es el "marco" de toda la web: la cabecera, el pie de pagina y, en
// medio, el <router-outlet>, donde se pinta la pagina que toque segun
// la direccion (ver app.routes.ts).
import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { ServicioTorneos } from './servicio-torneos';

@Component({
  imports: [RouterOutlet],     // componentes/herramientas que usa su HTML
  selector: 'app-root',        // etiqueta con la que se usa: <app-root> (esta en index.html)
  styleUrl: './app.css',       // sus estilos
  templateUrl: './app.html',   // su HTML
})
export class App {
  // La redireccion al listado de torneos la hacen las rutas (app.routes.ts).
  // Solo necesitamos el servicio para saber la direccion del boton de administracion
  servicioTorneos:ServicioTorneos = inject(ServicioTorneos)
}
