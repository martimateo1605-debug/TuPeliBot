# --- 1. IMPORTACIONES ---
# Importamos las librerías necesarias
import telebot
import requests
from telebot import types

# --- 2. CONFIGURACIÓN DE TOKENS ---
# (Esta API_KEY la saqué de tus archivos 'utils.py' y 'peliculas.py')
API_KEY_TMDB = "42313cace48eb0ad27ea99196dbd9385"

# ¡¡¡TU TOKEN DE TELEGRAM VA AQUÍ!!!
TOKEN = "8291236327:AAG9nPflA_fLbXevl1TQd_xo8Z0onEMqkHc"

# --- 3. CONTENIDO DE 'generos.py' ---
# (Copiado y pegado de tu archivo)
generos_tmdb = {
    "accion": 28,
    "aventura": 12,
    "animacion": 16,
    "comedia": 35,
    "crimen": 80,
    "documental": 99,
    "drama": 18,
    "fantasia": 14,
    "musical": 10402,
    "romance": 10749,
    "ciencia ficcion": 878,
    "terror": 27,
    "suspenso": 53,
    "thriller": 53
}

# --- 4. CONTENIDO DE 'utils.py' ---
# (Copiado y pegado de tu archivo, usando la API_KEY_TMDB que definimos arriba)

def convertir_duracion(respuesta):
    """Convierte la respuesta 'corta', 'media' o 'larga' a minutos"""
    if respuesta == "corta":
        return 90  # 1h 30m
    elif respuesta == "media":
        return 120 # 2h
    elif respuesta == "larga":
        return 999 # Cualquier cosa de más de 2h
    else:
        return 120 # Un valor por defecto si no se entiende

def filtro_fecha(tipo):
    """Define el rango de fechas para 'nueva' o 'vieja'"""
    if tipo == "nueva":
        return {"gte": "2010-01-01"} # gte = greater than or equal (mayor o igual)
    elif tipo == "vieja":
        return {"lte": "2009-12-31"} # lte = less than or equal (menor o igual)
    else:
        return {}

def obtener_descripcion_alternativa(tmdb_id):
    """Busca la sinopsis en inglés si no está en español"""
    url = f"https://api.themoviedb.org/3/movie/{tmdb_id}"
    params = {
        "api_key": API_KEY_TMDB,
        "language": "en-US" # Pedimos la data en inglés
    }
    response = requests.get(url, params=params)
    if response.status_code == 200:
        data = response.json()
        return data.get("overview", "Sin sinopsis disponible.")
    return "Sin sinopsis disponible."

# --- 5. CONTENIDO DE 'peliculas.py' ---
# (Copiado y pegado de tu archivo, usando API_KEY_TMDB)

def buscar_peliculas(genero_id, duracion_max, nacionalidad, antiguedad, cantidad=5):
    """Busca películas en la API de TMDB con los filtros del usuario"""
    url = "https://api.themoviedb.org/3/discover/movie"

    idioma = "es-ES"
    # Filtra por país de origen solo si el usuario pidió "nacional"
    pais_origen = "AR" if nacionalidad == "nacional" else None
    fechas = filtro_fecha(antiguedad)

    params = {
        "api_key": API_KEY_TMDB,
        "with_genres": genero_id,           # El género elegido
        "language": idioma,
        "sort_by": "popularity.desc",     # Ordena por las más populares
        "region": "AR",                   # Para que muestre data de Argentina
        "with_runtime.lte": duracion_max, # Duración máxima (less than or equal)
        "with_origin_country": pais_origen, # Filtra por país
        "watch_region": "AR",             # Asegura que esté en...
        "with_watch_providers": "8",      # ...el proveedor "8" (que es Netflix)
        "include_adult": False,
        "page": 1
    }

    # Agrega los filtros de fecha si existen
    if "gte" in fechas:
        params["primary_release_date.gte"] = fechas["gte"]
    elif "lte" in fechas:
        params["primary_release_date.lte"] = fechas["lte"]

    # Saca el filtro de país si el usuario puso "extranjera" para no limitarlo
    if pais_origen is None:
        params.pop("with_origin_country", None)

    response = requests.get(url, params=params)

    if response.status_code == 200:
        # Devuelve solo la cantidad pedida (ej: las 5 primeras)
        return response.json().get("results", [])[:cantidad]
    else:
        print(f"❌ Error al consultar TMDB: {response.status_code}")
        print(f"Respuesta: {response.text}") # Muestra más detalle del error
        return []

# --- 6. ADAPTACIÓN DE 'encuesta.py' y 'peliculas.py' PARA TELEGRAM ---
# (Estas funciones fueron MODIFICADAS para DEVOLVER texto en vez de imprimirlo)

def get_generos_string():
    """
    MODIFICACIÓN de 'mostrar_generos'
    Ahora devuelve un string para enviarlo por Telegram.
    """
    texto = "🎞️ Géneros disponibles:\n\n"
    for g in generos_tmdb:
        texto += f"  • {g.title()}\n" # .title() pone la primera letra en mayúscula

    texto += "\nEscribe uno de la lista:"
    return texto

def formatear_resultados_para_telegram(resultados):
    """
    MODIFICACIÓN de 'mostrar_resultados'
    Ahora devuelve un string formateado con HTML para Telegram.
    """
    if not resultados:
        return "😕 No encontré pelis con esos criterios.\n\nPrueba de nuevo con /start"

    texto = "🍿 ¡Te recomiendo estas películas! 🍿\n\n"

    for peli in resultados:
        titulo = peli.get("title", "Sin título")
        descripcion = peli.get("overview") # Sinopsis en español
        tmdb_id = peli.get("id")

        # Si no hay descripción en español, busca la de inglés
        if not descripcion:
            descripcion = obtener_descripcion_alternativa(tmdb_id)
            descripcion = f"<i>(Sinopsis en inglés) {descripcion}</i>" # Avisa que está en inglés

        # Crea los links con formato HTML para Telegram
        tmdb_link = f"https://www.themoviedb.org/movie/{tmdb_id}"

        # URL-encode del título para el link de Netflix
        titulo_encoded = requests.utils.quote(titulo)
        netflix_link = f"https://www.netflix.com/search?q={titulo_encoded}"

        texto += f"➡️ <b>{titulo}</b>:\n\n" # <b> es negrita en HTML
        texto += f"   ↪️ {descripcion[:300]}...\n\n" # Acorta la sinopsis
        texto += f'   🔗 <a href="{tmdb_link}">Ficha en TMDB</a>\n'
        texto += f'   🎬 <a href="{netflix_link}">Buscar en Netflix</a>\n'
        texto += "-" * 40 + "\n\n"

    texto += "¡Espero que las disfrutes! Para una nueva búsqueda, usa /start."
    return texto

# --- 7. LÓGICA DEL BOT (El nuevo 'main.py') ---
# (Esto reemplaza tu archivo 'main.py' y usa la lógica de la clase del profe)

# [cite_start]Creamos el bot [cite: 149]
bot = telebot.TeleBot(TOKEN)

# ---
# Comando /start: Muestra el menú principal
# ---
@bot.message_handler(commands=['start'])
def send_welcome(message):
    # Mensaje de bienvenida de tu 'main.py'
    bienvenida = "🎬 ¡Bienvenido a TuPeliBot! 🎬\nTu bot recomendador de películas de Netflix AR.\n"

    markup = types.ReplyKeyboardMarkup(row_width=1, resize_keyboard=True)
    btn1 = types.KeyboardButton("🤖 Recomendarme una Película")
    markup.add(btn1)

    bot.send_message(message.chat.id, bienvenida, reply_markup=markup)

# ---
# Handler para el botón "Recomendarme una Película"
# ---
@bot.message_handler(func=lambda message: message.text == "🤖 Recomendarme una Película")
def iniciar_encuesta(message):
    # 1. Obtenemos la lista de géneros (adaptada)
    lista_generos = get_generos_string()

    # 2. Hacemos la primera pregunta (Género)
    msg = bot.send_message(message.chat.id, lista_generos)

    # 3. Registramos el *siguiente* mensaje para que lo maneje 'handle_genero'
    bot.register_next_step_handler(msg, handle_genero)

# ---
# CONVERSACIÓN PASO A PASO
# ---

# Paso 2: Recibe el GÉNERO y pregunta DURACIÓN
def handle_genero(message):
    try:
        genero_usuario = message.text.strip().lower()

        # Validación: (de tu 'main.py')
        genero_id = generos_tmdb.get(genero_usuario)

        if not genero_id:
            # Si el género es inválido, vuelve a preguntar
            msg = bot.reply_to(message, "⚠️ Género no reconocido. Por favor, escribe uno de la lista.")
            bot.register_next_step_handler(msg, handle_genero) # Vuelve a este mismo paso
            return

        # Si es válido, pregunta la Duración
        msg = bot.send_message(message.chat.id, "2️⃣ ¿Qué duración buscás? (corta / media / larga)")
        bot.register_next_step_handler(msg, handle_duracion, genero_id) # Pasa el 'genero_id'

    except Exception as e:
        bot.reply_to(message, f"¡Ups! Ocurrió un error: {e}")

# Paso 3: Recibe DURACIÓN y pregunta NACIONALIDAD
def handle_duracion(message, genero_id):
    try:
        duracion = message.text.strip().lower()

        # Validación simple
        if duracion not in ["corta", "media", "larga"]:
            msg = bot.reply_to(message, "⚠️ Respuesta inválida. Escribe 'corta', 'media' o 'larga'.")
            bot.register_next_step_handler(msg, handle_duracion, genero_id) # Vuelve a este paso
            return

        # Si es válido, pregunta la Nacionalidad
        msg = bot.send_message(message.chat.id, "3️⃣ ¿Querés una peli nacional o extranjera?")
        bot.register_next_step_handler(msg, handle_nacionalidad, genero_id, duracion)

    except Exception as e:
        bot.reply_to(message, f"¡Ups! Ocurrió un error: {e}")

# Paso 4: Recibe NACIONALIDAD y pregunta ANTIGÜEDAD
def handle_nacionalidad(message, genero_id, duracion):
    try:
        nacionalidad = message.text.strip().lower()

        if nacionalidad not in ["nacional", "extranjera"]:
            msg = bot.reply_to(message, "⚠️ Respuesta inválida. Escribe 'nacional' o 'extranjera'.")
            bot.register_next_step_handler(msg, handle_nacionalidad, genero_id, duracion)
            return

        # Si es válido, pregunta la Antigüedad
        msg = bot.send_message(message.chat.id, "4️⃣ ¿Querés una peli nueva (desde 2010) o vieja (antes de 2010)?\n\nEscribe 'nueva' o 'vieja'.")
        bot.register_next_step_handler(msg, handle_antiguedad, genero_id, duracion, nacionalidad)

    except Exception as e:
        bot.reply_to(message, f"¡Ups! Ocurrió un error: {e}")

# Paso 5: Recibe ANTIGÜEDAD y BUSCA RESULTADOS
def handle_antiguedad(message, genero_id, duracion, nacionalidad):
    try:
        antiguedad = message.text.strip().lower()

        if antiguedad not in ["nueva", "vieja"]:
            msg = bot.reply_to(message, "⚠️ Respuesta inválida. Escribe 'nueva' o 'vieja'.")
            bot.register_next_step_handler(msg, handle_antiguedad, genero_id, duracion, nacionalidad)
            return

        # --- ¡Tenemos todas las respuestas! ---
        bot.send_message(message.chat.id, "Buscando películas... 🕵️‍♂️")

        # 1. Convertir duración (de 'utils.py' y 'main.py')
        duracion_max = convertir_duracion(duracion)

        # 2. Buscar películas (de 'peliculas.py' y 'main.py')
        resultados = buscar_peliculas(genero_id, duracion_max, nacionalidad, antiguedad)

        # 3. Formatear y enviar respuesta
        # (Tu 'main.py' tenía un 'while' para 2 intentos,
        # en un bot es mejor que el usuario lo reintente si quiere con /start)

        respuesta_final = formatear_resultados_para_telegram(resultados)

        # Usamos parse_mode="HTML" para que se vean los links y negritas
        bot.send_message(message.chat.id, respuesta_final, parse_mode="HTML", disable_web_page_preview=True)

    except Exception as e:
        bot.reply_to(message, f"¡Ups! Ocurrió un error: {e}")

# ---
# Handler para cualquier otro mensaje
# ---
@bot.message_handler(func=lambda message: True)
def echo_all(message):
    bot.reply_to(message, "No entendí ese comando. 🤔\nPara empezar, usa /start")

# --- 8. INICIAR EL BOT ---
print("Iniciando TuPeliBot...")
print("¡Habla con tu bot en Telegram!")
bot.infinity_polling()