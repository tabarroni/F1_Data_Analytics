import getpass
from sqlalchemy import create_engine, URL, text

# Solicitar la contraseña sin mostrarla en pantalla
password = getpass.getpass("Contraseña de PostgreSQL: ")

# Configuración de conexión
url = URL.create(
    drivername="postgresql+psycopg",
    username="postgres",
    password=password,
    host="localhost",
    port=5432,
    database="f1_data_warehouse"
)

try:
    engine = create_engine(url)

    with engine.connect() as connection:
        resultado = connection.execute(
            text("SELECT version();")
        )
        print("\nConexión exitosa con PostgreSQL.")
        print(resultado.scalar())

    engine.dispose()

except Exception as error:
    print("\nNo se pudo conectar con PostgreSQL.")
    print(error)
