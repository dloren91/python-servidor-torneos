// --- configuracion general de la app
// Aqui se activan las herramientas que usa toda la aplicacion
import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter } from '@angular/router';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),   // muestra en la consola los errores que no se hayan controlado
    provideRouter(routes)                   // activa la navegacion entre paginas (las rutas de app.routes.ts)
  ]
};
