from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
import requests
import re

app = Flask(__name__)

conexion = None
cursor = None
table_name = None


# -------------------- CONEXIÓN --------------------
@app.route('/', methods=['GET', 'POST'])
def index():
    global conexion, cursor

    if request.method == 'POST':
        host_db = request.form['host-db']
        user_db = request.form['user-db']
        pass_db = request.form['pass-db']

        try:
            conexion = mysql.connector.connect(
                host=host_db,
                user=user_db,
                password=pass_db
            )
            cursor = conexion.cursor()
            return redirect(url_for('crear_base'))

        except mysql.connector.Error as err:
            return f"Error al conectar: {err}"

    return render_template('index.html')


# -------------------- CREAR BD + TABLA --------------------
@app.route('/create_db', methods=['GET', 'POST'])
def crear_base():
    global table_name

    if conexion is None or cursor is None:
        return "Primero conectate a la base de datos"

    if request.method == 'POST':
        name_db = request.form['database-name']
        table_name = request.form['table-name']

        if not re.match(r"^[a-zA-Z0-9_]+$", name_db) or not re.match(r"^[a-zA-Z0-9_]+$", table_name):
            return "Nombre inválido"

        try:
            cursor.execute(f"DROP DATABASE IF EXISTS {name_db}")
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {name_db}")
            conexion.database = name_db

            campos = []

            for key in request.form:
                if key.startswith("field-name-"):
                    index = key.split("-")[-1]
                    nombre = request.form.get(f"field-name-{index}")
                    tipo = request.form.get(f"field-type-{index}")

                    if nombre and tipo:
                        campos.append((nombre, tipo))

            if not campos:
                return "Debe ingresar al menos un campo"

            campos_sql = ", ".join([f"{c[0]} {c[1]}" for c in campos])

            create_table_query = f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    {campos_sql}
                );
            """

            cursor.execute(create_table_query)
            conexion.commit()

            return redirect(url_for('guardar_pokemon'))

        except mysql.connector.Error as err:
            return f"Error: {err}"

    return render_template('create_db.html')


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
    global table_name

    if conexion is None or cursor is None or table_name is None:
        return "Error: conexión o tabla no definida"

    mensaje = None
    error = None

    if request.method == 'POST':
        pokemon_name = request.form.get('pokemon-name')

        if not pokemon_name:
            error = "Debe ingresar un nombre de Pokémon"
        else:
            pokemon = buscar_pokemon(pokemon_name)

            if pokemon:
                try:
                    query = f"INSERT INTO {table_name} (nombre, url, imagen, tipo) VALUES (%s, %s, %s, %s)"
                    cursor.execute(query, (pokemon["nombre"], pokemon["url"], pokemon["imagen"], pokemon["tipo"]))
                    conexion.commit()

                    mensaje = f"Pokémon {pokemon['nombre']} guardado con éxito"

                except mysql.connector.Error as err:
                    error = f"Error DB: {err}"
            else:
                error = "Pokémon no encontrado"

    return render_template('guardar_pokemon.html', mensaje=mensaje, error=error)


# -------------------- LISTAR --------------------
@app.route('/listar_pokemon')
def listar_pokemon():

    if conexion is None or cursor is None:
        return "No hay conexión"

    try:
        # PAGINACIÓN
        page = request.args.get('page', 1, type=int)
        per_page = 6
        offset = (page - 1) * per_page

        # Traer solo los necesarios
        cursor.execute(f"SELECT * FROM {table_name} LIMIT %s OFFSET %s", (per_page, offset))
        pokemon_lista = cursor.fetchall()

        # Total para saber si hay más páginas
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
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

    except mysql.connector.Error as err:
        return f"Error: {err}"


# -------------------- ABMC --------------------
@app.route('/abmc', methods=['GET', 'POST'])
def abmc():

    if conexion is None or cursor is None:
        return "No hay conexión"

    operation = None
    mensaje = None
    error = None
    resultado = None

    if request.method == 'POST':

        # SOLO SELECCIONAR OPERACIÓN
        if request.form.get('action') == 'select':
            operation = request.form.get('operation')
            return render_template('abmc.html', operation=operation)

        operation = request.form.get('operation')

        # -------- CREATE --------
        if operation == 'create':

            pokemon_name = request.form.get('pokemon-name')

            if not pokemon_name:
                return render_template('abmc.html', operation='create')

            pokemon = buscar_pokemon(pokemon_name)

            if pokemon:
                cursor.execute(
                    f"INSERT INTO {table_name} (nombre, url, imagen, tipo) VALUES (%s, %s, %s, %s)",
                    (pokemon["nombre"], pokemon["url"], pokemon["imagen"], pokemon["tipo"])
                )
                conexion.commit()
                mensaje = f"Pokémon {pokemon['nombre']} creado correctamente"
            else:
                error = "Pokémon no encontrado"

        # -------- READ --------
        elif operation == 'read':

            pokemon_id = request.form.get('pokemon-id')

            if not pokemon_id:
                return render_template('abmc.html', operation='read')

            cursor.execute(
                f"SELECT * FROM {table_name} WHERE id = %s",
                (pokemon_id,)
            )
            resultado = cursor.fetchone()

            if not resultado:
                error = "No encontrado"

        # -------- UPDATE --------
        elif operation == 'update':

            pokemon_id = request.form.get('update-id')
            new_name = request.form.get('new-pokemon-name')

            if pokemon_id and new_name:
                cursor.execute(
                    f"UPDATE {table_name} SET nombre = %s WHERE id = %s",
                    (new_name, pokemon_id)
                )
                conexion.commit()
                mensaje = "Actualizado correctamente"
            else:
                error = "Faltan datos"

        # -------- DELETE --------
        elif operation == 'delete':

            pokemon_id = request.form.get('delete-id')

            if pokemon_id:
                cursor.execute(
                    f"DELETE FROM {table_name} WHERE id = %s",
                    (pokemon_id,)
                )
                conexion.commit()
                mensaje = "Eliminado correctamente"
            else:
                error = "Falta ID"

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