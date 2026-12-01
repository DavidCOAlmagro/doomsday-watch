"""Vigila la web de Cines Las Vias y avisa cuando aparece "doomsday"."""

import json
import os
import smtplib
import sys
from email.message import EmailMessage

import requests

URLS = [
    "http://www.cineslasvias.es/",
    "http://www.cineslasvias.es/Principal/index/2",
    "http://www.cineslasvias.es/Principal/ProxEstrenos",
    "https://www.compraentradas.com/Cine/132/cines-las-vias",
]

# La palabra se puede cambiar para hacer pruebas
PALABRA = (os.getenv("PALABRA") or "doomsday").lower()
FICHERO_ESTADO = "state.json"


def buscar():
    """Devuelve las paginas donde sale la palabra y cuantas han fallado."""
    encontradas = []
    fallos = 0
    for url in URLS:
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (doomsday-watch)"})
            r.raise_for_status()
        except requests.RequestException as e:
            print(f"No se ha podido leer {url}: {e}")
            fallos += 1
            continue
        esta = PALABRA in r.text.lower()
        print(f"{'SI' if esta else 'no'}  {url}")
        if esta:
            encontradas.append(url)
    return encontradas, fallos


def enviar_telegram(texto):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
    r = requests.post(url, data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": texto}, timeout=30)
    # No usamos raise_for_status porque el error mostraria la URL con el token
    if not r.ok:
        raise RuntimeError(f"Telegram respondio {r.status_code}")


def enviar_discord(texto):
    r = requests.post(os.environ["DISCORD_WEBHOOK_URL"], json={"content": texto}, timeout=30)
    if not r.ok:
        raise RuntimeError(f"Discord respondio {r.status_code}")


def enviar_correo(texto):
    usuario = os.environ["SMTP_USER"]
    mensaje = EmailMessage()
    mensaje["Subject"] = f"Aviso del cine: {PALABRA}"
    mensaje["From"] = usuario
    # Si no se indica destinatario, te lo mandas a ti mismo
    mensaje["To"] = os.getenv("EMAIL_TO") or usuario
    mensaje.set_content(texto)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as servidor:
        servidor.login(usuario, os.environ["SMTP_PASSWORD"])
        servidor.send_message(mensaje)


# Cada canal con las variables que necesita
CANALES = {
    "telegram": (enviar_telegram, ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]),
    "discord": (enviar_discord, ["DISCORD_WEBHOOK_URL"]),
    "correo": (enviar_correo, ["SMTP_USER", "SMTP_PASSWORD"]),
}


def cargar_estado():
    try:
        with open(FICHERO_ESTADO, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def guardar_estado(estado):
    with open(FICHERO_ESTADO, "w", encoding="utf-8") as f:
        json.dump(estado, f, indent=2, sort_keys=True)


def main():
    encontradas, fallos = buscar()
    estado = cargar_estado()
    hay_error = False
    configurados = 0

    for nombre, (enviar, variables) in CANALES.items():
        if not all(os.getenv(v) for v in variables):
            print(f"{nombre}: sin configurar, me lo salto")
            continue
        configurados += 1

        # Se guarda por canal: si uno falla, se reintenta en la siguiente ejecucion
        clave = f"{PALABRA}:{nombre}"
        ya_avisadas = estado.get(clave, [])
        nuevas = [u for u in encontradas if u not in ya_avisadas]
        if not nuevas:
            continue

        texto = f'Ha aparecido "{PALABRA}" en Cines Las Vias:\n' + "\n".join(nuevas)
        try:
            enviar(texto)
            estado[clave] = ya_avisadas + nuevas
            print(f"{nombre}: aviso enviado")
        except Exception as e:
            # Solo el tipo de error, para no imprimir claves en los logs
            detalle = e if isinstance(e, RuntimeError) else type(e).__name__
            print(f"{nombre}: no se ha podido enviar ({detalle})")
            hay_error = True

    guardar_estado(estado)

    if configurados == 0:
        print("No hay ningun canal configurado")
    # Si la ejecucion acaba en error, GitHub te manda un correo
    if hay_error or fallos == len(URLS) or (encontradas and configurados == 0):
        sys.exit(1)


if __name__ == "__main__":
    main()
