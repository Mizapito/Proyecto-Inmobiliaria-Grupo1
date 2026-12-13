# Punto de entrada para Apache + mod_wsgi (COMP-B00).
# mod_wsgi busca una variable llamada "application".
from app import crear_app

application = crear_app()
app = application  # para usar "flask --app wsgi ..." en la terminal
