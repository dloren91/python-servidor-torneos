// --- servicio de torneos
// Es el "mensajero" entre Angular y el servidor Flask. Todas las
// peticiones al servidor estan aqui, asi los componentes no tienen que
// saber direcciones ni detalles: solo llaman a estas funciones.
import { inject, Service } from '@angular/core';
import { Observable, map } from 'rxjs';
import { Torneo } from './model/torneo';
import { Reserva } from './model/reserva';
import { Estadisticas } from './model/estadisticas';
import { HttpClient } from '@angular/common/http';

@Service()
export class ServicioTorneos {

    // Direccion del servidor segun donde estemos:
    // - en local, npm start redirige "/server/" a Flask (ver proxy.conf.json)
    // - en pythonanywhere, Angular y Flask estan en el mismo sitio: "/"
    servidor_pythonanywhere:string = "/"
    servidor_local = "/server/"

    // Segun donde estemos hay que usar una u otra. En vez de cambiarlo a mano
    // antes de subirlo al hosting, lo decidimos solos mirando el puerto:
    // - "npm start" (ng serve) abre la web en el puerto 4200 -> estamos en local
    // - en cualquier otro caso (hosting, o Flask en el 5000) -> Flask sirve la web
    // window.location.port es el puerto de la direccion del navegador
    enLocal:boolean = window.location.port == "4200"
    servidor:string = this.enLocal ? this.servidor_local : this.servidor_pythonanywhere

    // Direccion de la zona de administracion (la hace Flask)
    // - en local, Flask esta en el puerto 5000
    // - en el hosting, en la misma web: /admin
    urlAdmin:string = this.enLocal ? "http://127.0.0.1:5000/admin" : "/admin"

    // HttpClient es la herramienta de Angular para hacer peticiones al servidor
    http:HttpClient = inject(HttpClient) // lo mismo que pedirlo en el constructor

    // ---------- direcciones de las imagenes ----------
    // Estan aqui (y no escritas en cada HTML) para cambiarlas en un solo sitio

    urlPortada(id:number):string{
        return this.servidor + "static/imagenes/" + id + ".jpg"
    }

    urlGaleria(archivo:string):string{
        return this.servidor + "static/imagenes/galeria/" + archivo
    }

    urlImagenPorDefecto():string{
        // se usa cuando una imagen no existe
        return this.servidor + "static/imagen_por_defecto/sin_imagen.jpg"
    }

    // ---------- fechas ----------

    // convierte la fecha de la base de datos "2027-05-22 18:30"
    // al formato español "22/05/2027 18:30"
    formatearFecha(fecha?:string):string{
        if ( !fecha ){
            return ""
        }
        let partes = fecha.replace("T", " ").split(" ")      // ["2027-05-22", "18:30"]
        let [anio, mes, dia] = partes[0].split("-")          // "2027", "05", "22"
        let hora = partes[1] ? " " + partes[1].substring(0, 5) : ""
        return dia + "/" + mes + "/" + anio + hora
    }

    // ---------- peticiones al servidor ----------
    // Devuelven un Observable: una "promesa" de que la respuesta llegara.
    // Quien las llama usa .subscribe( res => ... ) para recibir los datos.

    obtenerTorneos():Observable<Torneo[]>{
        // .pipe(map(...)) transforma la respuesta antes de entregarla:
        // aqui cambiamos la fecha de cada torneo al formato español
        return this.http.get<Torneo[]>(this.servidor + "rest/obtener-torneos").pipe(
            map( torneos => torneos.map( t => ({ ...t, fecha : this.formatearFecha(t.fecha) }) ) )
        )
    }

    obtenerDetallesTorneo(id:number):Observable<Torneo>{
        return this.http.get<Torneo>(
            this.servidor + "rest/obtener-detalles-torneo?id=" + id
        ).pipe(
            map( t => ({ ...t, fecha : this.formatearFecha(t.fecha) }) )
        )
    }

    obtenerImagenesTorneo(id:number):Observable<string[]>{
        // devuelve la lista de nombres de archivo del carrusel
        return this.http.get<string[]>(
            this.servidor + "rest/obtener-imagenes-torneo?id=" + id
        )
    }

    obtenerEstadisticasTorneo(id:number):Observable<Estadisticas>{
        // datos para las graficas de jugadores apuntados
        return this.http.get<Estadisticas>(
            this.servidor + "rest/obtener-estadisticas-torneo?id=" + id
        )
    }

    registrarReserva(reserva:Reserva, id_torneo:number):Observable<number|string>{
        // POST = enviar datos para guardarlos.
        // El servidor contesta con la id de la reserva (un numero) si todo va bien,
        // o con el texto del error si algo esta mal
        return this.http.post<number|string>(
            this.servidor + "rest/registrar-reserva-torneo" ,
            {
                id_torneo : id_torneo ,
                reserva : reserva
            }
        )
    }

    irAPagar(id_reserva:number){
        // nos vamos a la ruta de Flask que crea el pago y nos lleva a Stripe
        // (como el boton "PAGAR AHORA" del ejemplo de clase).
        // No es una pagina de Angular, asi que cambiamos la direccion del navegador entera
        window.location.href = this.servidor + "create-checkout-session?id_reserva=" + id_reserva
    }

}
