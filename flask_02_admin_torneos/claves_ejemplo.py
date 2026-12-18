# --- claves de ejemplo
# Las contraseñas y claves secretas NO se suben a GitHub (cualquiera
# podria verlas). Por eso:
#
#   1) Este archivo (claves_ejemplo.py) SI se sube: es una plantilla.
#   2) Copialo con el nombre claves.py y pon ahi tus claves de verdad.
#      claves.py esta en el .gitignore, asi que git nunca lo sube.
#
# Si claves.py no existe, flask_app.py usa este archivo, y la web
# funciona igual salvo el pago (avisara de que falta la clave de Stripe).

# contraseña para entrar en la zona de administracion
ADMIN_PASS = "1234"

# clave que usa Flask para "firmar" la sesion (la cookie que recuerda
# que ya has entrado como admin). Vale cualquier texto largo y raro.
SECRET_KEY = "cambia-esto-por-un-texto-largo-y-secreto"

# clave SECRETA de Stripe en MODO PRUEBA (empieza por sk_test_).
# Se saca de: dashboard.stripe.com -> Desarrolladores -> Claves de API
# Con una clave de prueba no se mueve dinero de verdad.
STRIPE_SECRET_KEY = ""
