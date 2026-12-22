# doomsday-watch

Script en Python que revisa cada pocos minutos la web de Cines Las Vías y su
página de venta de entradas. Cuando aparece la película *Doomsday*, me avisa por
Telegram, Discord y correo. Lo hice para no tener que estar entrando a mirar.

**Está en pausa desde el 22 de diciembre de 2026**, porque la película ya ha
salido. El código sirve para vigilar cualquier otra web.

```mermaid
flowchart LR
  R["Un temporizador<br/>lo lanza cada pocos minutos"] --> G["GitHub Actions<br/>ejecuta watch.py"]
  G --> W["Lee las 4 páginas del cine"]
  W --> Q{"¿Sale la palabra?"}
  Q -- "Sí, y no había avisado" --> A["Telegram, Discord y correo"]
  Q -- "No" --> F["Termina hasta la próxima"]
```

Funciona en GitHub Actions, así que no hace falta tener el ordenador encendido.
Y la encontró. Esto es lo que salió el 22 de diciembre de 2026:

```text
SI  http://www.cineslasvias.es/
no  http://www.cineslasvias.es/Principal/index/2
no  http://www.cineslasvias.es/Principal/ProxEstrenos
SI  https://www.compraentradas.com/Cine/132/cines-las-vias
```

## Detalles

- **No repite avisos.** Guarda en `state.json` lo que ya ha enviado por cada canal. Si uno falla, lo reintenta en la siguiente ejecución.
- **Las claves no salen en los registros.** Van en los *secrets* de GitHub, y los errores se escriben sin la dirección ni el token.
- **Avisa si se rompe.** Si no puede leer ninguna página, la ejecución acaba en error y GitHub manda un correo.

## Usarlo con otra web

1. Haz un *fork* y cambia `URLS` en `watch.py`.
2. Configura al menos un canal en **Settings → Secrets and variables → Actions**:

   | Canal | Secrets |
   |---|---|
   | Telegram | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` |
   | Discord | `DISCORD_WEBHOOK_URL` |
   | Correo de Gmail | `SMTP_USER`, `SMTP_PASSWORD` y, si quieres otro destinatario, `EMAIL_TO` |

3. Activa el flujo **Vigilar cine** en la pestaña Actions y ejecútalo con una palabra que ya esté en la web para comprobar que llega el aviso.

Los horarios de GitHub Actions a veces se retrasan o no arrancan. Yo usé
[cron-job.org](https://cron-job.org) para lanzarlo.
