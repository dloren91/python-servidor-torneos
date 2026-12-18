// --- rutas de la app
// Dicen que componente (pagina) se muestra segun la direccion:
//    localhost:4200/torneos              -> listado de torneos
//    localhost:4200/detalles-torneo/3    -> detalles del torneo con id 3
//    localhost:4200/registro-reserva/3   -> formulario para apuntarse al torneo 3
// El ":id" es una parte variable de la direccion (el numero del torneo)
import { Routes } from '@angular/router';
import { Torneos } from './torneos/torneos';
import { DetallesTorneo } from './detalles-torneo/detalles-torneo';
import { RegistroReserva } from './registro-reserva/registro-reserva';

export const routes: Routes = [
    // si se entra sin nada (localhost:4200), se manda al listado
    { path : "" , redirectTo : "torneos" , pathMatch : "full" },
    { path : "torneos" , component: Torneos } ,
    { path : "detalles-torneo/:id" , component : DetallesTorneo },
    { path : "registro-reserva/:id" , component : RegistroReserva },
    // cualquier otra direccion que no exista, tambien al listado
    { path : "**" , redirectTo : "torneos" }
];
