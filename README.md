# Apúntate a un Torneo

Proyecto de la asignatura Cliente Servidor (DAW). Es una web de torneos de videojuegos hecha con Flask y Angular, a partir del ejemplo de conciertos de clase.

Parte pública (Angular):
- listado de torneos con buscador
- detalles de cada torneo con carrusel de imágenes, gráficas de los jugadores apuntados y cuenta atrás
- formulario de reserva con pago de prueba con Stripe

Administración (Flask), con contraseña:
- crear, editar y borrar torneos e imágenes
- ver, editar y borrar reservas (todas o las de un torneo)

La base de datos es SQLite y está en flask_02_admin_torneos/model/torneos.db

## Cómo arrancarlo en local

Antes hay que copiar flask_02_admin_torneos/claves_ejemplo.py como claves.py y poner ahí la clave de prueba de Stripe.

Terminal 1:

    cd flask_02_admin_torneos
    pip install -r requirements.txt
    python flask_app.py

Terminal 2:

    cd python_cliente
    npm install
    npm start

Y abrir http://localhost:4200

Para pagar se usa la tarjeta de prueba 4242 4242 4242 4242, con cualquier fecha futura y cualquier CVC.
