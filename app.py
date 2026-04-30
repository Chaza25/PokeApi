from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
import requests
import re
import os
from dotenv import load_dotenv

app = Flask(__name__)

# -------------------- CARGAR ENV --------------------
load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")
DB_PORT = os.getenv("DB_PORT")
DB_TABLE = os.getenv("DB_TABLE")

conexion = None
cursor = None

# -------------------- CONEXIÓN AUTOMÁTICA --------------------
def conectar_db():
    global conexion, cursor

    try:
        conexion = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            port=int(DB_PORT)
        )

        cursor = conexion.cursor()

        # Crear DB si no existe
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        conexion.database = DB_NAME

        # Crear tabla fija
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {DB_TABLE} (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(255),
                url VARCHAR(255),
                imagen VARCHAR(255),
                tipo VARCHAR(100)
            )
        """)

        conexion.commit()

    except mysql.connector.Error as err:
        print("Error conexión DB:", err)

# Ejecutar conexión al iniciar
conectar_db()

# -------------------- HOME --------------------
@app.route('/')
def index():
    return redirect(url_for('listar_pokemon'))


# -------------------- POKEAPI --------------------
def buscar_pokemon(nombre_pokemon):
    try:
        if not nombre_pokemon:
            return None

        url = f"https://pokeapi.co/api/v2/pokemon/{nombre_pokemon.lower()}"
        response = requests.get(url)

        if response.status_code == 200:
            data = response.json()
            return {
                "nombre": data["name"],
                "url": url,
                "imagen": data["sprites"]["front_default"],
                "tipo": data["types"][0]["type"]["name"]
            }
        return None

    except Exception as e:
        print("Error API:", e)
        return None


# -------------------- GUARDAR --------------------
@app.route('/guardar_pokemon', methods=['GET', 'POST'])
def guardar_pokemon():

    mensaje = None
    error = None

    if request.method == 'POST':
        pokemon_name = request.form.get('pokemon-name')

        if not pokemon_name:
            error = "Debe ingresar un nombre"
        else:
            pokemon = buscar_pokemon(pokemon_name)

            if pokemon:
                cursor.execute(
                    f"INSERT INTO {DB_TABLE} (nombre, url, imagen, tipo) VALUES (%s, %s, %s, %s)",
                    (pokemon["nombre"], pokemon["url"], pokemon["imagen"], pokemon["tipo"])
                )
                conexion.commit()

                mensaje = f"{pokemon['nombre']} guardado correctamente"
            else:
                error = "Pokémon no encontrado"

    return render_template('guardar_pokemon.html', mensaje=mensaje, error=error)


# -------------------- LISTAR --------------------
@app.route('/listar_pokemon')
def listar_pokemon():

    page = request.args.get('page', 1, type=int)
    per_page = 6
    offset = (page - 1) * per_page

    cursor.execute(f"SELECT * FROM {DB_TABLE} LIMIT %s OFFSET %s", (per_page, offset))
    pokemon_lista = cursor.fetchall()

    cursor.execute(f"SELECT COUNT(*) FROM {DB_TABLE}")
    total = cursor.fetchone()[0]

    has_next = offset + per_page < total
    has_prev = page > 1

    return render_template(
        'listar_pokemon.html',
        pokemon_lista=pokemon_lista,
        page=page,
        has_next=has_next,
        has_prev=has_prev
    )


# -------------------- ABMC --------------------
@app.route('/abmc', methods=['GET', 'POST'])
def abmc():

    operation = None
    mensaje = None
    error = None
    resultado = None

    if request.method == 'POST':

        if request.form.get('action') == 'select':
            operation = request.form.get('operation')
            return render_template('abmc.html', operation=operation)

        operation = request.form.get('operation')

        # CREATE
        if operation == 'create':
            nombre = request.form.get('pokemon-name')

            if nombre:
                pokemon = buscar_pokemon(nombre)

                if pokemon:
                    cursor.execute(
                        f"INSERT INTO {DB_TABLE} (nombre, url, imagen, tipo) VALUES (%s, %s, %s, %s)",
                        (pokemon["nombre"], pokemon["url"], pokemon["imagen"], pokemon["tipo"])
                    )
                    conexion.commit()
                    mensaje = "Creado correctamente"
                else:
                    error = "No encontrado"

        # READ
        elif operation == 'read':
            pokemon_id = request.form.get('pokemon-id')

            if pokemon_id:
                cursor.execute(f"SELECT * FROM {DB_TABLE} WHERE id = %s", (pokemon_id,))
                resultado = cursor.fetchone()

                if not resultado:
                    error = "No encontrado"

        # UPDATE
        elif operation == 'update':
            pokemon_id = request.form.get('update-id')
            new_name = request.form.get('new-pokemon-name')

            if pokemon_id and new_name:
                cursor.execute(
                    f"UPDATE {DB_TABLE} SET nombre = %s WHERE id = %s",
                    (new_name, pokemon_id)
                )
                conexion.commit()
                mensaje = "Actualizado"

        # DELETE
        elif operation == 'delete':
            pokemon_id = request.form.get('delete-id')

            if pokemon_id:
                cursor.execute(f"DELETE FROM {DB_TABLE} WHERE id = %s", (pokemon_id,))
                conexion.commit()
                mensaje = "Eliminado"

    return render_template(
        'abmc.html',
        operation=operation,
        mensaje=mensaje,
        error=error,
        resultado=resultado
    )


# -------------------- RUN --------------------
if __name__ == '__main__':
    app.run(debug=True)