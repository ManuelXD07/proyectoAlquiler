import mysql.connector
from mysql.connector import Error

try:
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="admind",
        database="AlquilerDB"
    )
    if db.is_connected():
        print("¡Conexión exitosa a la base de datos MySQL!")
except Error as e:
    print("Error al conectar a MySQL:", e)
finally:
    if db.is_connected():
        db.close()
        print("Conexión cerrada.")
