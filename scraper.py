import requests
from bs4 import BeautifulSoup
import sqlite3
from datetime import datetime
import os # 👈 NUEVO: Para ocultar las contraseñas

# ==========================================
# 🔑 1. CREDENCIALES TELEGRAM (AHORA SEGURAS)
# ==========================================
# Ahora las lee desde las variables de entorno de GitHub
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

def enviar_telegram(mensaje):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        print("⚠️ Faltan las credenciales de Telegram. No se puede enviar el mensaje.")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": mensaje,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, json=payload)
        print("📱 ¡Mensaje de Telegram enviado con éxito!")
    except Exception as e:
        print(f"❌ Error de conexión con Telegram: {e}")

# ==========================================
# 🧠 2. BASE DE DATOS Y LÓGICA
# ==========================================
def inicializar_bd():
    conexion = sqlite3.connect('precios_historial.db')
    cursor = conexion.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historial (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            producto TEXT,
            precio INTEGER,
            url TEXT
        )
    ''')
    conexion.commit()
    conexion.close()

def procesar_precio(titulo, precio_actual, url):
    conexion = sqlite3.connect('precios_historial.db')
    cursor = conexion.cursor()
    
    cursor.execute('SELECT precio FROM historial WHERE url = ? ORDER BY fecha DESC LIMIT 1', (url,))
    resultado = cursor.fetchone()

    if resultado:
        ultimo_precio = resultado[0]
        if precio_actual < ultimo_precio:
            print("🚨 ¡OFERTÓN DETECTADO! 🚨")
            mensaje = f"🚨 <b>¡BAJÓ DE PRECIO!</b> 🚨\n\n📦 {titulo}\n📉 De: ${ultimo_precio} ➔ <b>A: ${precio_actual}</b>\n\n🔗 <a href='{url}'>Ver en MercadoLibre</a>"
            enviar_telegram(mensaje)
        else:
            print(f"💤 Sigue igual o subió (Actual: ${precio_actual}). Nada que reportar.")
    else:
        print(f"🆕 Guardando precio base: ${precio_actual}")
        enviar_telegram(f"🤖 <b>Bot Inicializado en GitHub Actions</b>\n📦 {titulo}\n💰 Precio inicial: ${precio_actual}")

    fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute('INSERT INTO historial (fecha, producto, precio, url) VALUES (?, ?, ?, ?)', (fecha_actual, titulo, precio_actual, url))
    
    conexion.commit()
    conexion.close()

# ==========================================
# 🕵️‍♂️ 3. EL SCRAPER
# ==========================================
def cazar_precio(url):
    print(f"🕵️‍♂️ Iniciando escaneo en: {url}")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

    try:
        respuesta = requests.get(url, headers=headers)
        if respuesta.status_code != 200:
            print(f"❌ Error HTTP {respuesta.status_code}.")
            return

        soup = BeautifulSoup(respuesta.text, 'html.parser')
        titulo_tag = soup.find('h1', class_='ui-pdp-title')
        titulo = titulo_tag.text.strip() if titulo_tag else "Sin título"

        precio_tag = soup.find('span', class_='andes-money-amount__fraction')
        if precio_tag:
            precio_numero = int(precio_tag.text.strip().replace('.', ''))
            print(f"📦 {titulo} | 💰 ${precio_numero}")
            procesar_precio(titulo, precio_numero, url)
        else:
            print("❌ No se encontró el precio.")

    except Exception as e:
        print(f"❌ Error crítico: {e}")

# ==========================================
# 🚀 4. EJECUCIÓN ÚNICA (GitHub Actions lo repetirá)
# ==========================================
if __name__ == "__main__":
    inicializar_bd()
    
    # Pon tu link de la Asus TUF o lo que quieras rastrear
    LINK_OBJETIVO = "Pega_tu_link_aqui_adentro" 
    
    cazar_precio(LINK_OBJETIVO)
    
    # ⚠️ NOTA: Ya no hay 'while True' ni 'time.sleep'. 
    # El script hace su trabajo una vez y termina.