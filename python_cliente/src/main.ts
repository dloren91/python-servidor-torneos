// --- punto de arranque de la app de angular
// Es lo primero que se ejecuta: arranca el componente principal (App)
// con la configuracion de app.config.ts
import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { App } from './app/app';

bootstrapApplication(App, appConfig)
  .catch((err) => console.error(err));   // si algo falla al arrancar, lo muestra en la consola
