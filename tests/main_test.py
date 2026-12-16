from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

import json
import requests

whitelist = [1766868041]

bibliosar_url = "https://opac.regione.sardegna.it/SebinaOpac/wss"



req_body = {
    "ac": "prenoSale",
    "APP_NAME": "CAG_APP",
    "USER": "SFRDVD06R15H118T@AGID",
    "OAUTH_TOKEN": "HLu8Mbb4MDgVfmfapOwZvqEQoBUftwgA2wXrvRyomZMLXvgc1a5Mssc3MTTZve2NCeaWe5eVoRfOObQJbpP7UnAwM6XbqrawMyY7dx1Xm5yDtXPueY4XSOx2qYrYwJb7fmEObUIBW5zIIrwkXrWD98Jsq0noLMMOWqO6IuheHHoidRb6vdfLirsL5DAmTes32EPnDZbP0bAHitsDP09fk5VUxlRaYdL7MSkPptA7EN53rTw9znq4VgsVsJvYZVm0M3RPuazg2EE37Gl0GqqqKbkaxBO2djdBgqzkcPAKtHuX49cTfspCNCItdVIMjob75tqvuO7H4ZCWdOs92QmxWumUhY5BCB5DHMFmvokqE5MMVNGoXInLcotETSahgUgFNJi8GSzo7tSEBeZzh5fJ9s8YyYf1aoL1S6OeW6l5Z0VLN2OoSFvRsmj2f8vDdVO4EPDj2EGzDXN2o0Kam49cqodyuRWhxDs57smQIeGDZN942D6DICCz3EUgyUCZjN7jN9EGTAtm0Ys2EdEGKuLmJj1H0f97kPO3fFOdFX8VY2QLtnOeguYpSFdlhiAaY0kiolDLJy3R7qfYksQ1Mdn2oAPhDC8kVP7wri30l6JNL5rOYPxw1v40yDLKvyL5efWQmybmVLndsABAsJLwssvFgPz4J9oZ7px371k2U6Ws8fgy0SSraeX0VMvPrX9S7hQQwke2U9IHbwQ84ZJOF9aaDMs3Wtkj3yd5o1h3uKUPN271GUxPRRB88QGGRiZlEEZShJNh4D4lcXr64t8LrtGWfR6KrdPSN6oAVoSKJ5JP6jPy4vKBV4iet5N3Z63lFw5CLceoigme2O7S6bMpw5iqFljO8R77bvMQC2l86EVfudRgvEl3xdJtiC4FYlBPHVok8E1THhprbncKah8GZtGqbVNDx5WQ62pSvSX4KcLspgQ3gLwFYxc5WKWOjqI5j3EfH3shQ81mwbCaOiXcVaG8vEEUFa5hYey2b70KVE6UamBFwDt3iGc1IJKBzW4EuONL",
    "lc": "it",
    "tkPDA": "AndrepI4xlllaAT_t8lSY-YFDu%3AAPA91bE9sVfWEzxGZshrWZe6Z7XtzDqyB-DrNBHEC5Q2fLVJoUUykf4wbuBGvUu5RVnnDz1OqeLxNDwTt2vxAvAO-uuesAh9UhKf3cfDrI1bSfw5wm2j5EY",
    "scadute": "s"
}

req_get_biblio = {
    "ac": "listaProprietari",
    "APP_NAME": "CAG_APP",
    "USER": "SFRDVD06R15H118T@AGID",
    "OAUTH_TOKEN": "HLu8Mbb4MDgVfmfapOwZvqEQoBUftwgA2wXrvRyomZMLXvgc1a5Mssc3MTTZve2NCeaWe5eVoRfOObQJbpP7UnAwM6XbqrawMyY7dx1Xm5yDtXPueY4XSOx2qYrYwJb7fmEObUIBW5zIIrwkXrWD98Jsq0noLMMOWqO6IuheHHoidRb6vdfLirsL5DAmTes32EPnDZbP0bAHitsDP09fk5VUxlRaYdL7MSkPptA7EN53rTw9znq4VgsVsJvYZVm0M3RPuazg2EE37Gl0GqqqKbkaxBO2djdBgqzkcPAKtHuX49cTfspCNCItdVIMjob75tqvuO7H4ZCWdOs92QmxWumUhY5BCB5DHMFmvokqE5MMVNGoXInLcotETSahgUgFNJi8GSzo7tSEBeZzh5fJ9s8YyYf1aoL1S6OeW6l5Z0VLN2OoSFvRsmj2f8vDdVO4EPDj2EGzDXN2o0Kam49cqodyuRWhxDs57smQIeGDZN942D6DICCz3EUgyUCZjN7jN9EGTAtm0Ys2EdEGKuLmJj1H0f97kPO3fFOdFX8VY2QLtnOeguYpSFdlhiAaY0kiolDLJy3R7qfYksQ1Mdn2oAPhDC8kVP7wri30l6JNL5rOYPxw1v40yDLKvyL5efWQmybmVLndsABAsJLwssvFgPz4J9oZ7px371k2U6Ws8fgy0SSraeX0VMvPrX9S7hQQwke2U9IHbwQ84ZJOF9aaDMs3Wtkj3yd5o1h3uKUPN271GUxPRRB88QGGRiZlEEZShJNh4D4lcXr64t8LrtGWfR6KrdPSN6oAVoSKJ5JP6jPy4vKBV4iet5N3Z63lFw5CLceoigme2O7S6bMpw5iqFljO8R77bvMQC2l86EVfudRgvEl3xdJtiC4FYlBPHVok8E1THhprbncKah8GZtGqbVNDx5WQ62pSvSX4KcLspgQ3gLwFYxc5WKWOjqI5j3EfH3shQ81mwbCaOiXcVaG8vEEUFa5hYey2b70KVE6UamBFwDt3iGc1IJKBzW4EuONL",
    "lc": "it",
    "tkPDA": "AndrepI4xlllaAT_t8lSY-YFDu%3AAPA91bE9sVfWEzxGZshrWZe6Z7XtzDqyB-DrNBHEC5Q2fLVJoUUykf4wbuBGvUu5RVnnDz1OqeLxNDwTt2vxAvAO-uuesAh9UhKf3cfDrI1bSfw5wm2j5EY"
}

req_get_servizi = { #verrà aggiunto l'id della biblio
    "ac": "listaRisorse",
    "nrPosti": "1",
    "idProp": "",
    "tpRisorsa": "S",
    "dataDa": "21-12-2025",
    "APP_NAME": "CAG_APP",
    "USER": "SFRDVD06R15H118T@AGID",
    "OAUTH_TOKEN": "HLu8Mbb4MDgVfmfapOwZvqEQoBUftwgA2wXrvRyomZMLXvgc1a5Mssc3MTTZve2NCeaWe5eVoRfOObQJbpP7UnAwM6XbqrawMyY7dx1Xm5yDtXPueY4XSOx2qYrYwJb7fmEObUIBW5zIIrwkXrWD98Jsq0noLMMOWqO6IuheHHoidRb6vdfLirsL5DAmTes32EPnDZbP0bAHitsDP09fk5VUxlRaYdL7MSkPptA7EN53rTw9znq4VgsVsJvYZVm0M3RPuazg2EE37Gl0GqqqKbkaxBO2djdBgqzkcPAKtHuX49cTfspCNCItdVIMjob75tqvuO7H4ZCWdOs92QmxWumUhY5BCB5DHMFmvokqE5MMVNGoXInLcotETSahgUgFNJi8GSzo7tSEBeZzh5fJ9s8YyYf1aoL1S6OeW6l5Z0VLN2OoSFvRsmj2f8vDdVO4EPDj2EGzDXN2o0Kam49cqodyuRWhxDs57smQIeGDZN942D6DICCz3EUgyUCZjN7jN9EGTAtm0Ys2EdEGKuLmJj1H0f97kPO3fFOdFX8VY2QLtnOeguYpSFdlhiAaY0kiolDLJy3R7qfYksQ1Mdn2oAPhDC8kVP7wri30l6JNL5rOYPxw1v40yDLKvyL5efWQmybmVLndsABAsJLwssvFgPz4J9oZ7px371k2U6Ws8fgy0SSraeX0VMvPrX9S7hQQwke2U9IHbwQ84ZJOF9aaDMs3Wtkj3yd5o1h3uKUPN271GUxPRRB88QGGRiZlEEZShJNh4D4lcXr64t8LrtGWfR6KrdPSN6oAVoSKJ5JP6jPy4vKBV4iet5N3Z63lFw5CLceoigme2O7S6bMpw5iqFljO8R77bvMQC2l86EVfudRgvEl3xdJtiC4FYlBPHVok8E1THhprbncKah8GZtGqbVNDx5WQ62pSvSX4KcLspgQ3gLwFYxc5WKWOjqI5j3EfH3shQ81mwbCaOiXcVaG8vEEUFa5hYey2b70KVE6UamBFwDt3iGc1IJKBzW4EuONL",
    "lc": "it",
    "tkPDA": "AndrepI4xlllaAT_t8lSY-YFDu%3AAPA91bE9sVfWEzxGZshrWZe6Z7XtzDqyB-DrNBHEC5Q2fLVJoUUykf4wbuBGvUu5RVnnDz1OqeLxNDwTt2vxAvAO-uuesAh9UhKf3cfDrI1bSfw5wm2j5EY"
}

req_prenota = {
    "ac": "prenoSaleInsert",
    "nrPosti": "1",
    "idRisorsa": "",
    "data": "",
    "orario": "",
    "APP_NAME": "CAG_APP",
    "USER": "SFRDVD06R15H118T@AGID",
    "OAUTH_TOKEN": "HLu8Mbb4MDgVfmfapOwZvqEQoBUftwgA2wXrvRyomZMLXvgc1a5Mssc3MTTZve2NCeaWe5eVoRfOObQJbpP7UnAwM6XbqrawMyY7dx1Xm5yDtXPueY4XSOx2qYrYwJb7fmEObUIBW5zIIrwkXrWD98Jsq0noLMMOWqO6IuheHHoidRb6vdfLirsL5DAmTes32EPnDZbP0bAHitsDP09fk5VUxlRaYdL7MSkPptA7EN53rTw9znq4VgsVsJvYZVm0M3RPuazg2EE37Gl0GqqqKbkaxBO2djdBgqzkcPAKtHuX49cTfspCNCItdVIMjob75tqvuO7H4ZCWdOs92QmxWumUhY5BCB5DHMFmvokqE5MMVNGoXInLcotETSahgUgFNJi8GSzo7tSEBeZzh5fJ9s8YyYf1aoL1S6OeW6l5Z0VLN2OoSFvRsmj2f8vDdVO4EPDj2EGzDXN2o0Kam49cqodyuRWhxDs57smQIeGDZN942D6DICCz3EUgyUCZjN7jN9EGTAtm0Ys2EdEGKuLmJj1H0f97kPO3fFOdFX8VY2QLtnOeguYpSFdlhiAaY0kiolDLJy3R7qfYksQ1Mdn2oAPhDC8kVP7wri30l6JNL5rOYPxw1v40yDLKvyL5efWQmybmVLndsABAsJLwssvFgPz4J9oZ7px371k2U6Ws8fgy0SSraeX0VMvPrX9S7hQQwke2U9IHbwQ84ZJOF9aaDMs3Wtkj3yd5o1h3uKUPN271GUxPRRB88QGGRiZlEEZShJNh4D4lcXr64t8LrtGWfR6KrdPSN6oAVoSKJ5JP6jPy4vKBV4iet5N3Z63lFw5CLceoigme2O7S6bMpw5iqFljO8R77bvMQC2l86EVfudRgvEl3xdJtiC4FYlBPHVok8E1THhprbncKah8GZtGqbVNDx5WQ62pSvSX4KcLspgQ3gLwFYxc5WKWOjqI5j3EfH3shQ81mwbCaOiXcVaG8vEEUFa5hYey2b70KVE6UamBFwDt3iGc1IJKBzW4EuONL",
    "lc": "it",
    "tkPDA": "AndrepI4xlllaAT_t8lSY-YFDu%3AAPA91bE9sVfWEzxGZshrWZe6Z7XtzDqyB-DrNBHEC5Q2fLVJoUUykf4wbuBGvUu5RVnnDz1OqeLxNDwTt2vxAvAO-uuesAh9UhKf3cfDrI1bSfw5wm2j5EY"
}

req_get_prenotazioni = {
    "ac": "prenoSale",
    "APP_NAME": "CAG_APP",
    "USER": "SFRDVD06R15H118T@AGID",
    "OAUTH_TOKEN": "HLu8Mbb4MDgVfmfapOwZvqEQoBUftwgA2wXrvRyomZMLXvgc1a5Mssc3MTTZve2NCeaWe5eVoRfOObQJbpP7UnAwM6XbqrawMyY7dx1Xm5yDtXPueY4XSOx2qYrYwJb7fmEObUIBW5zIIrwkXrWD98Jsq0noLMMOWqO6IuheHHoidRb6vdfLirsL5DAmTes32EPnDZbP0bAHitsDP09fk5VUxlRaYdL7MSkPptA7EN53rTw9znq4VgsVsJvYZVm0M3RPuazg2EE37Gl0GqqqKbkaxBO2djdBgqzkcPAKtHuX49cTfspCNCItdVIMjob75tqvuO7H4ZCWdOs92QmxWumUhY5BCB5DHMFmvokqE5MMVNGoXInLcotETSahgUgFNJi8GSzo7tSEBeZzh5fJ9s8YyYf1aoL1S6OeW6l5Z0VLN2OoSFvRsmj2f8vDdVO4EPDj2EGzDXN2o0Kam49cqodyuRWhxDs57smQIeGDZN942D6DICCz3EUgyUCZjN7jN9EGTAtm0Ys2EdEGKuLmJj1H0f97kPO3fFOdFX8VY2QLtnOeguYpSFdlhiAaY0kiolDLJy3R7qfYksQ1Mdn2oAPhDC8kVP7wri30l6JNL5rOYPxw1v40yDLKvyL5efWQmybmVLndsABAsJLwssvFgPz4J9oZ7px371k2U6Ws8fgy0SSraeX0VMvPrX9S7hQQwke2U9IHbwQ84ZJOF9aaDMs3Wtkj3yd5o1h3uKUPN271GUxPRRB88QGGRiZlEEZShJNh4D4lcXr64t8LrtGWfR6KrdPSN6oAVoSKJ5JP6jPy4vKBV4iet5N3Z63lFw5CLceoigme2O7S6bMpw5iqFljO8R77bvMQC2l86EVfudRgvEl3xdJtiC4FYlBPHVok8E1THhprbncKah8GZtGqbVNDx5WQ62pSvSX4KcLspgQ3gLwFYxc5WKWOjqI5j3EfH3shQ81mwbCaOiXcVaG8vEEUFa5hYey2b70KVE6UamBFwDt3iGc1IJKBzW4EuONL",
    "lc": "it",
    "tkPDA": "AndrepI4xlllaAT_t8lSY-YFDu%3AAPA91bE9sVfWEzxGZshrWZe6Z7XtzDqyB-DrNBHEC5Q2fLVJoUUykf4wbuBGvUu5RVnnDz1OqeLxNDwTt2vxAvAO-uuesAh9UhKf3cfDrI1bSfw5wm2j5EY"
}

token = ""
cache_risorse = ""
ultimo_id_risorsa = ""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a message with three inline buttons attached."""
    keyboard = [
        [
            InlineKeyboardButton("Option 1", callback_data="1"),
            InlineKeyboardButton("Option 2", callback_data="2"),
        ],
        [InlineKeyboardButton("Option 3", callback_data="3")],
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text("Please choose:", reply_markup=reply_markup)

async def hello(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    await update.message.reply_text(f'Hello {update.effective_user.first_name}')

async def pushtoken(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    global token
    token = context.args[0]
    await update.message.reply_text("Token received")

async def printtoken(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    await update.message.reply_text(token)

async def getstorico(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    resp = requests.post(bibliosar_url, data=req_body)
    #print(resp.text)

    resp_json = json.loads(resp.text)
    for item in resp_json["PRENOTAZIONI"]:
        await update.message.reply_text(item)
        #print(item)

    await update.message.reply_text("END OF FILE")

async def getBiblio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    resp = requests.post(bibliosar_url, data=req_get_biblio)
    resp_json = json.loads(resp.text)
    for item in resp_json["PROPRIETARI_S"]:
        mess = f"ID: {item["ID"]}, {item["DS"]}"
        await update.message.reply_text(mess)

    await update.message.reply_text("END")

async def getRisorse(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    req_body = req_get_servizi
    req_body["idProp"] = context.args[0]
    resp = requests.post(bibliosar_url, data=req_body)
    resp_json = json.loads(resp.text)

    global cache_risorse
    cache_risorse = resp_json["RISORSE"]

    for item in resp_json["RISORSE"]:
        mess = f"ID: {item["IDRISORSA"]} - {item["DSRISORSA"]}"
        await update.message.reply_text(mess)

    await update.message.reply_text("END")

async def getPosti(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    global ultimo_id_risorsa
    id = context.args[0]
    ultimo_id_risorsa = id
    lista_posti = ""
    for item in cache_risorse:
        if item["IDRISORSA"] == int(id):
            lista_posti = item["ORARI"]

    for item in lista_posti:
        mess = f"{item["giorno"]} - {item["label"]}"
        await update.message.reply_text(mess)

    await update.message.reply_text("END")
    await update.message.reply_text("Per prenotare scrivi /prenota GG-MM-AAAA HH:MM")

async def prenotaPosto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    giorno = context.args[0]
    ora = context.args[1]

    req_body = req_prenota
    req_body["data"] = giorno
    req_body["orario"] = ora
    req_body["idRisorsa"] = ultimo_id_risorsa

    resp = requests.post(bibliosar_url, data=req_body)
    await update.message.reply_text(resp.text)

async def elencaPrenotazioni(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_authorized(update): return
    resp = requests.post(bibliosar_url, data=req_get_prenotazioni)
    resp_json = json.loads(resp.text)
    for item in resp_json["PRENOTAZIONI"]:
        mess = f"{item["DSRISORSA"]} - {item["ORA_DA"]} - {item["ORA_A"]} - {item["DATA"]}"
        await update.message.reply_text(mess)
    await update.message.reply_text("END")

async def is_authorized(update: Update):
    user_id = update.effective_user.id
    if user_id not in whitelist:
        await update.message.reply_text("Accesso negato. Non sei autorizzato.")
        return False
    return True

app = ApplicationBuilder().token("8587150754:AAGmW1cp9r-uXmC7JP0STtzQGuqJjvawN0Y").build()

app.add_handler(CommandHandler("hello", hello))
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("pushtoken", pushtoken))
app.add_handler(CommandHandler("printtoken", printtoken))
app.add_handler(CommandHandler("getstorico", getstorico))
app.add_handler(CommandHandler("getbiblio", getBiblio))
app.add_handler(CommandHandler("getrisorse", getRisorse))
app.add_handler(CommandHandler("getposti", getPosti))
app.add_handler(CommandHandler("prenota", prenotaPosto))
app.add_handler(CommandHandler("prenotazioni", elencaPrenotazioni))

app.run_polling()