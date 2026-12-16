#Personal libs
from database import Database
from api_client import BibliosarAPI
from utils import Utils

#Other libs
from datetime import datetime
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Bot
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler
import json
import threading

#config temporaneo, da spostare in config.py con variabili d'ambiente
admin_tg_id = 1766868041

#risposta al comando /start, procedura di login o mostra direttamente il menu se l'utente è gia configurato
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    #procedura di login, defiita in pag 1 del progetto
    user_id = update.effective_user.id #id dell'utente che ha inviato il comando
    db = Database()
    whitelist = await db.get_users_whitelist()
    if user_id in whitelist:
    #if True:
        user_data = await db.get_user_data(user_id)
        if user_data[0][2] == None:
            await update.message.reply_text("Utente non configurato effettua il login con il comando /login -oauth_token- -tkPDA- -bibliosar_user-")
        else:
            await show_main_menu(update, context) #da definire se fare in questo modo
            return
    else:
        await update.message.reply_text("Utente non autorizzato ⛔")
        return

#prende dall'utente i dati personali per l'accesso all'API e modifica il record personale del db
# - Nome su telegram
# - OAUTH_TOKEN
# - tkPDA
# - USER
async def add_user_data(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    nome = update.effective_user.first_name
    user_data = {
        "OAUTH_TOKEN": context.args[0],
        "tkPDA": context.args[1],
        "USER": context.args[2]
    }

    biblio_api = BibliosarAPI()
    resp = await biblio_api.get_prenotazioni_attive(user_data)
    json_data = json.loads(resp)
    if "PRENOTAZIONI" in json_data:
        db = Database()
        await db.configure_user(user_id, nome, user_data)
        await show_main_menu(update, context)
    else:
        await update.message.reply_text(f"‼️Errore, dati non corretti, descrizione errore: {resp}‼️")

#mostra all'utente il menu principale del bot
async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, query=None) -> None:
    #controllo se l'utente è registrato o abilitato
    db = Database()
    dati_utente = await db.get_user_data(update.effective_user.id)
    dati_utente = dati_utente[0]

    #se il token è presente l'utente è registrato
    if dati_utente[2] != None and dati_utente[6] == 1:
        menu_mess = "<b>MENU PRINCIPALE</b>\n"
        menu_mess += f"👤 <b>Utente:</b> {update.effective_user.first_name}\n"
        menu_mess += f"🔑 <b>Token:</b> ok, last check x mins ago (FAKE DATA, TO DO)\n"
        menu_mess += f"📅 Prossima penotazione (TO DO)\n"
        menu_mess += f"📡 Stato radar (TODO)"

        keyboard = [
            [InlineKeyboardButton("➕ Prenota", callback_data="menu:prenota:args"), InlineKeyboardButton("📋 Lista prenotazioni", callback_data="menu:lstpren:args")],
            [InlineKeyboardButton("Monitora posti", callback_data="-1")],
            [InlineKeyboardButton("📡 Radar", callback_data="menu:radar:args")],
            [InlineKeyboardButton("⚙️ Impostazioni", callback_data="menu:settings:args"), InlineKeyboardButton("⭐Preferiti", callback_data="menu:preferiti:args")],
            [InlineKeyboardButton("📅 Piano settimanale", callback_data="menu:plan:args")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if query != None:
            await context.bot.send_message(chat_id=query.message.chat_id, text=menu_mess, reply_markup=reply_markup, parse_mode="HTML")
        else:
            await update.message.reply_text(menu_mess, reply_markup=reply_markup, parse_mode="HTML")
    else:
        #utente non registrato
        deny_mess = "⛔ Utente non registrato o non abilitato"
        if query != None:
            await context.bot.send_message(chat_id=query.message.chat_id, text=deny_mess)
        else:
            await update.message.reply_text(deny_mess)


#gestisce la pressione dei bottoni nel menu principale
async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    #Parses the CallbackQuery and updates the message text.
    #the commands are sent in this format: command:data
    query = update.callback_query
    user_id = update.effective_user.id
    await query.answer()

    print(query.data)
    #gestione della scelta nei menu
    if query.data == "-1": #funzione non ancora implementata, ovviamente temporaneo
        await context.bot.send_message(chat_id=query.message.chat_id, text=f"Funzione non implementata")
        return
    else:
        command = query.data.split(":")[0]
        data = query.data.split(":")[1]
        param = query.data.split(":")[2]

        if command == "menu":
            if data == "main":#mostra il menu
                await show_main_menu(update, context, query)
            elif data == "prenota": #avvia il wizard per la prenotazione
                await start_wizard_prenotazione(update, context, query, user_id)
            elif data == "lstpren":#mostra la lista di prenotazioni attive
                await menu_lista_prenotazioni(update, context, query)
            elif data == "settings": #mostra il menu delle impostazioni
                await menu_impostazioni(update, context, query, user_id)
            elif data == "impoadmin": #mostra il pannello amministratore
                await menu_amministratore(update, context, query)
            elif data == "preferiti": #mostra la gestione dei preferiti
                await menu_preferiti(update, context, query, user_id)
            elif data == "servpren":#continua il wizard di prenotazione mostrando i servizi disponibili
                await pren_elenca_servizi(update, context, query, user_id, param)
            elif data == "lstorari": #continua il wizard di prenotazione mostrando gli orari disponibili
                await pren_elenca_orari(update, context, query, user_id, param)
            elif data == "confprnt": #conferma una prenotazione alla fine del wizard
                await conferma_prenotazione(update, context, query, user_id, param)
            elif data == "radar":
                await menu_radar(update, context, query, user_id)
            elif data == "plan":
                await menu_plan(update, context, query, user_id)

        elif command == "impo":
            if data == "adduser":
                await context.bot.send_message(chat_id=query.message.chat_id, text="Per aggiungere un utente usa /nuovoutente {telegramId}")

        elif command == "pren":
            if data == "updt": #solo debug, aggiorna i dati nel db, verrà fatto in automatico dal worker
                await updtPrenotazioniDb(param)
            elif data == "dett": #recupera le informazioni della prenotazione e chiama la funzione per mostrare il messaggio
                print("DETT COMMAND")
                db = Database()
                preno = await db.get_dett_prenotazione(param)
                await menu_dettaglio_prenotazione(update, context, query, preno)
            elif data == "del":
                await show_conferma_elimina_prenotazione(update, context, query, param)
            elif data == "delconf":
                print("DELCONF")
                api_client = BibliosarAPI()                
                resp = await api_client.elimina_prenotazione(user_id, param)
                resp_json = json.loads(resp)
                inline_keyboard = [[InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:lstpren:args")]]
                reply_markup = InlineKeyboardMarkup(inline_keyboard)
                if "OK" in resp_json:
                    await context.bot.send_message(chat_id=query.message.chat_id, text="Cancellazione effettuata correttamente", reply_markup=reply_markup, parse_mode="HTML")
                else:
                    await context.bot.send_message(chat_id=query.message.chat_id, text=f"Errore nella cancellazione: {resp}", reply_markup=reply_markup, parse_mode="HTML")
            return
        elif command == "pref":
            if data == "add":
                await aggiungi_preferito_menu_1(update, context, query, user_id)
            elif data == "menu2":
                await aggiungi_preferito_menu_2(update, context, query, user_id, param)
            elif data == "menu3":
                await aggiungi_preferito_menu_3(update, context, query, user_id, param)
            elif data == "menu4":
                await aggiungi_preferito_menu_4(update, context, query, user_id, param)
            elif data == "riep":
                await aggiungi_preferito_riepilogo(update, context, query, user_id, param)
            elif data == "conferma":
                await aggiungi_preferito_confermato(update, context, query, user_id, param)
            elif data == "dett":
                await menu_dettaglio_preferito(update, context, query, param)
            elif data == "del":
                await elimina_preferito(update, context, query, param)
            elif data == "confdel":
                await elimina_preferito_conferma(update, context, query, param)
        elif command == "radar":
            if data == "new":
                await radar_new_task(update, context, query, user_id)
            elif data == "pref": #mostra la lista dei preferiti tra cui scegliere per creare il task
                await radar_new_preflist(update, context, query, user_id)
            elif data == "newpref":
                await radar_add_task_from_pref(update, context, query, user_id, param)
            elif data == "dett":
                await radar_task_dett(update, context, query, param)
            elif data == "del":
                await radar_task_del(update, context, query, param)
            elif data == "confdel":
                await radar_taskdel_conferma(update, context, query, param)
        elif command == "plan":
            if data == "day":
                await day_plan(update, context, query, user_id, param)
            elif data == "new":
                await new_plan(update, context, query, user_id, param)
            elif data == "pref": #mostra la lista dei preferiti tra cui scegliere per creare il piano
                await plan_new_preflist(update, context, query, user_id, param)
            elif data == "newpref":
                await plan_add_from_pref(update, context, query, user_id, param)
            elif data == "dett":
                await plan_dett(update, context, query, param)
            elif data == "del":
                await plan_del(update, context, query, param)
            elif data == "confdel":
                await plan_del_conferma(update, context, query, param)
    return

async def plan_del_conferma(update: Update, context: ContextTypes.DEFAULT_TYPE, query, planId) -> None:
    db = Database()
    await db.delete_plan(planId)

    mess = "Piano eliminato"
    inline_keyboard = [[InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:plan:args")]]
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def plan_del(update: Update, context: ContextTypes.DEFAULT_TYPE, query, planId) -> None:
    mess = "📅 <b>PIANO</b>"
    mess += "\n\nSicuro di voler eliminare il piano selezionato?"

    inline_keyboard = []
    inline_keyboard.append([
        InlineKeyboardButton(text="✅ Si", callback_data=f"plan:confdel:{planId}"),
        InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:plan:args")
    ])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def plan_dett(update: Update, context: ContextTypes.DEFAULT_TYPE, query, planId) -> None:
    db = Database()
    plan = await db.get_single_plan(planId)

    mess = "📅 <b>DETTAGLIO PIANO</b>"
    mess += f"\n\n📍{str(plan[3]).replace("_", " ")}"
    mess += f"\n 🟢 {plan[5]}"
    mess += f"\n🕑 {plan[6]}:{plan[9]} - {plan[7]}:00"

    inline_keyboard = []
    inline_keyboard.append([InlineKeyboardButton(text="🗑️ Elimina piano", callback_data=f"plan:del:{planId}")])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna indietro", callback_data=f"plan:day:{plan[8]}")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def new_plan(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, dayNumber) -> None:
    inline_keyboard = []
    inline_keyboard.append([InlineKeyboardButton(text="⭐ Seleziona dai preferiti", callback_data=f"plan:pref:{dayNumber}")])
    inline_keyboard.append([InlineKeyboardButton(text="Altro (WIP)", callback_data="-1")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"📅 <b>PIANO</b> - Nuovo", reply_markup=reply_markup, parse_mode="HTML")

async def plan_add_from_pref(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, param) -> None:
    db = Database()

    prefId = str(param).split("-")[0]
    dayNumber = str(param).split("-")[1]

    await db.add_plan_from_pref(telegramId, prefId, dayNumber)
    inline_keyboard = []
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna al menu", callback_data=f"plan:day:{dayNumber}")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"📅 <b>PIANO</b> - Nuovo\n\nPiano creato correttamente", reply_markup=reply_markup, parse_mode="HTML")

async def plan_new_preflist(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, dayNumber) -> None:
    db = Database()
    preferiti = await db.get_preferiti(telegramId)

    inline_keyboard = []
    if len(preferiti) != 0:
        for pref in preferiti:
            inline_keyboard.append([InlineKeyboardButton(
                text=f"{pref[6]}:{pref[10]} - {pref[7]}:00 | {str(pref[5]).replace("_", " ")}",
                callback_data=f"plan:newpref:{pref[0]}-{dayNumber}"
            )])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:plan:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"📅 <b>PIANO</b> - Nuovo", reply_markup=reply_markup, parse_mode="HTML")

async def day_plan(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, dayNumber) -> None:
    db = Database()
    plans = await db.get_day_plan(telegramId, dayNumber)

    mess = f"📅 <b>IL TUO PIANO</b> - {Utils.number_to_dayofweek(dayNumber)}"
    inline_keyboard = []
    for plan in plans:
        inline_keyboard.append([InlineKeyboardButton(
            text = f"{plan[6]}:{plan[9]}-{plan[7]}:00 | {str(plan[3]).replace("_", " ")}",
            callback_data = f"plan:dett:{plan[0]}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="➕ Aggiungi un piano", callback_data=f"plan:new:{dayNumber}")])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:plan:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def menu_plan(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    db = Database()
    plans = await db.get_week_plan(telegramId) #TODO inserire dati all'interno del menu come riepilogo delle informazioni
    time_table = Utils.get_time_table(plans)
    print(f"TIMETABLE: {time_table}")

    mess = "📅 <b>IL TUO PIANO</b>"
    inline_keyboard = []
    for i in range(1, 6):
        time = "Nessun piano"
        for row in time_table:
            day = str(row).split("_")[0]
            if int(day) == i:
                time = str(row).split("_")[1]
                break
        
        inline_keyboard.append([InlineKeyboardButton(
            text = f"{Utils.number_to_dayofweek(i)} | {time}",
            callback_data = f"plan:day:{i}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:main:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def radar_taskdel_conferma(update: Update, context: ContextTypes.DEFAULT_TYPE, query, taskId) -> None:
    db = Database()
    await db.delete_task(taskId)

    mess = "Incarico eliminato"
    inline_keyboard = [[InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:radar:args")]]
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def radar_task_del(update: Update, context: ContextTypes.DEFAULT_TYPE, query, taskId) -> None:
    mess = "📡 <b>RADAR</b>"
    mess += "\n\nSicuro di voler eliminare l'incarico selezionato?"

    inline_keyboard = []
    inline_keyboard.append([
        InlineKeyboardButton(text="✅ Si", callback_data=f"radar:confdel:{taskId}"),
        InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:radar:args")
    ])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def radar_task_dett(update: Update, context: ContextTypes.DEFAULT_TYPE, query, taskId) -> None:
    db = Database()
    task = await db.get_single_task(taskId)
    print(task)
    date = datetime.strptime(task[8], "%Y-%m-%d")
    date = datetime.strftime(date, "%d/%m/%Y")

    mess = "📡 <b>DETTAGLIO INCARICO</b>"
    mess += f"\n\n📍{str(task[3]).replace("_", " ")}"
    mess += f"\n\n 🟢 {task[5]}"
    mess += f"\n📅 {date}"
    mess += f"\n🕑 {task[6]}:{task[11]} - {task[7]}:00"

    inline_keyboard = []
    inline_keyboard.append([InlineKeyboardButton(text="🗑️ Elimina task", callback_data=f"radar:del:{taskId}")])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:radar:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")


async def menu_radar(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    db = Database()
    tasks = await db.get_radar_tasks(telegramId)

    inline_keyboard = []

    for task in tasks:
        inline_keyboard.append([InlineKeyboardButton(
            text = f"{Utils.get_data_relativa(task[8])} | {task[6]}:{task[11]}-{task[7]}:00 | {task[3]}",
            callback_data = f"radar:dett:{task[0]}"
        )])

    inline_keyboard.append([InlineKeyboardButton(text="➕ Nuovo incarico", callback_data="radar:new:args")])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna al menu", callback_data="menu:main:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"📡 <b>RADAR</b>", reply_markup=reply_markup, parse_mode="HTML")

async def radar_new_task(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    inline_keyboard = []
    inline_keyboard.append([InlineKeyboardButton(text="⭐ Seleziona dai preferiti", callback_data="radar:pref:args")])
    inline_keyboard.append([InlineKeyboardButton(text="Altro (WIP)", callback_data="-1")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"📡 <b>RADAR</b> - Nuovo incarico", reply_markup=reply_markup, parse_mode="HTML")

async def radar_new_preflist(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    db = Database()
    preferiti = await db.get_preferiti(telegramId)

    inline_keyboard = []
    if len(preferiti) != 0:
        for pref in preferiti:
            inline_keyboard.append([InlineKeyboardButton(
                text=f"{Utils.number_to_dayofweek(pref[9])} | {pref[6]}:{pref[10]} - {pref[7]}:00 | {str(pref[5]).replace("_", " ")}",
                callback_data=f"radar:newpref:{pref[0]}"
            )])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna al menu radar", callback_data="menu:radar:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"📡 <b>RADAR</b> - Nuovo incarico", reply_markup=reply_markup, parse_mode="HTML")

async def radar_add_task_from_pref(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, prefId) -> None:
    db = Database()
    await db.add_radar_task_from_pref(telegramId, prefId)
    inline_keyboard = []
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna al menu radar", callback_data="menu:radar:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"📡 <b>RADAR</b> - Nuovo incarico\n\nIncarico creato correttamente", reply_markup=reply_markup, parse_mode="HTML")

async def aggiungi_utente(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    id_nuovo_utente = context.args[0]
    if update.effective_user.id == admin_tg_id:
        db = Database()
        await db.aggiungi_utente(id_nuovo_utente)
    else:
        await update.message.reply_text("⛔ Non sei un amministratore", parse_mode="HTML")

async def aggiungi_preferito_menu_1(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    #1. ottenere i nomi delle risorse in modo da mostrare i nomi nelle fasce orarie
    #2. mostrare le risorse in una lista in modo che l'utente possa scegliere
    api_client = BibliosarAPI()
    biblioteche = await api_client.get_biblioteche(telegramId)

    inline_keyboard = []
    for biblio in biblioteche:
        inline_keyboard.append([InlineKeyboardButton(
            text=f"{str(biblio["DS"]).replace("_", " ")}",
            callback_data= f"pref:menu2:{biblio["ID"]}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:preferiti:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"⭐ <b>PREFERITI</b> - Seleziona una biblioteca", reply_markup=reply_markup, parse_mode="HTML")

async def aggiungi_preferito_menu_2(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, id_biblio) -> None:
    #visualizza le risorse disponibili per la biblioteca scelta
    db = Database()
    servizi = await db.get_servizi_preferibili(id_biblio)
    print(servizi) #temp debug

    inline_keyboard = []
    for s in servizi:
        inline_keyboard.append([InlineKeyboardButton(
            text=f"{s[1]}",
            callback_data=f"pref:menu3:{id_biblio}-{s[0]}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:preferiti:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"⭐ <b>PREFERITI</b> - Seleziona un servizio", reply_markup=reply_markup, parse_mode="HTML")

async def aggiungi_preferito_menu_3(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, param) -> None:
    #visualizza i giorni in cui è prenotabile il servizio selezionato
    db = Database()
    idRisorsa = str(param).split("-")[1]
    days = await db.get_available_days(idRisorsa)
    print(days) #temp debug

    inline_keyboard = []
    for day in days:
        inline_keyboard.append([InlineKeyboardButton(
            text=f"{Utils.number_to_dayofweek(day[0])}",
            callback_data=f"pref:menu4:{param}-{day[0]}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:preferiti:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"⭐ <b>PREFERITI</b> - Seleziona un giorno", reply_markup=reply_markup, parse_mode="HTML")

async def aggiungi_preferito_menu_4(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, param) -> None:
    #visualizza gli orari disponibili per il giorno selezionato
    db = Database()
    idRisorsa = str(param).split("-")[1]
    day = str(param).split("-")[2]

    times = await db.get_available_times(idRisorsa, day)
    print(times) #temp debug

    inline_keyboard = []
    for time in times:
        inline_keyboard.append([InlineKeyboardButton(
            text=f"{time[1]}:{time[3]} - {time[2]}:00",
            callback_data=f"pref:riep:{time[0]}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:preferiti:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"⭐ <b>PREFERITI</b> - Seleziona un orario", reply_markup=reply_markup, parse_mode="HTML")

async def aggiungi_preferito_riepilogo(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, id_fascia) -> None:
    db = Database()
    fascia = await db.get_dati_fasciaoraria(id_fascia)
    print(fascia) #temp debug
    mess = "⭐ <b>PREFERITI</b> - Conferma aggiunta"
    mess += f"\n\nAggiungere <b>{fascia[6]}</b> ai preferiti?"
    mess += f"\n\n🕑 {fascia[2]}:{fascia[7]} - {fascia[3]}:00"
    mess += f"\n📅 {Utils.number_to_dayofweek(fascia[4])}"

    inline_keyboard = []
    inline_keyboard.append([
        InlineKeyboardButton(text="✅ Si", callback_data=f"pref:conferma:{id_fascia}"),
        InlineKeyboardButton(text="⛔ No", callback_data="menu:preferiti:args")
    ])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def aggiungi_preferito_confermato(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, id_fascia) -> None:
    db = Database()
    fascia = await db.get_dati_fasciaoraria(id_fascia)
    api_client = BibliosarAPI()
    biblio = await api_client.get_dati_biblio(telegramId, fascia[1])
    nomeBiblio = biblio["DS"]
    result = await db.aggiungi_preferito(telegramId, id_fascia, nomeBiblio)

    inline_keyboard = []
    inline_keyboard.append([
        InlineKeyboardButton(text="⬅️ Torna alla lista dei preferiti", callback_data="menu:preferiti:args")
    ])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)

    if result != -1:
        await context.bot.send_message(chat_id=query.message.chat_id, text="Preferito salvato", reply_markup=reply_markup, parse_mode="HTML")
    else:
        await context.bot.send_message(chat_id=query.message.chat_id, text="Preferito gia presente", reply_markup=reply_markup, parse_mode="HTML")
        

async def menu_dettaglio_preferito(update: Update, context: ContextTypes.DEFAULT_TYPE, query, idPreferito) -> None:
    db = Database()
    pref = await db.get_dati_preferito(idPreferito)

    mess = "⭐ <b>PREFERITI</b>"
    mess += f"\n\n📍{str(pref[3]).replace("_", " ")}"
    mess += f"\n 🟢 {pref[5]}"
    mess += f"\n📅 {Utils.number_to_dayofweek(pref[9])}"
    mess += f"\n🕑 {pref[6]}:{pref[10]} - {pref[7]}:00"

    inline_keyboard = []
    inline_keyboard.append([InlineKeyboardButton(text="🗑️ Elimina preferito", callback_data=f"pref:del:{pref[0]}")])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:preferiti:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def elimina_preferito(update: Update, context: ContextTypes.DEFAULT_TYPE, query, idPreferito) -> None:
    mess = "⭐ <b>PREFERITI</b>"
    mess += "\n\nSicuro di voler eliminare il preferito selezionato?"

    inline_keyboard = []
    inline_keyboard.append([
        InlineKeyboardButton(text="✅ Si", callback_data=f"pref:confdel:{idPreferito}"),
        InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:preferiti:args")
    ])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def elimina_preferito_conferma(update: Update, context: ContextTypes.DEFAULT_TYPE, query, idPreferito) -> None:
    db = Database()
    await db.elimina_preferito(idPreferito)

    mess = "Preferito eliminato"
    inline_keyboard = [[InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:preferiti:args")]]
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def menu_preferiti(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    db = Database()
    preferiti = await db.get_preferiti(telegramId)

    inline_keyboard = []
    if len(preferiti) != 0:
        for pref in preferiti:
            inline_keyboard.append([InlineKeyboardButton(
                text=f"{Utils.number_to_dayofweek(pref[9])} | {pref[6]}:{pref[10]} - {pref[7]}:00 | {str(pref[3]).replace("_", " ")}",
                callback_data=f"pref:dett:{pref[0]}"
            )])

    inline_keyboard.append([InlineKeyboardButton(text="➕ Agginugi nuovo", callback_data="pref:add:args")])
    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna al menu principale", callback_data="menu:main:args")])

    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=f"⭐ <b>PREFERITI</b>", reply_markup=reply_markup, parse_mode="HTML")


async def menu_amministratore(update: Update, context: ContextTypes.DEFAULT_TYPE, query,) -> None:
    mess = "⚙️ <b>IMPOSTAZIONI AMMINISTRATORE</b>\n"

    inline_keyboard = [
        [InlineKeyboardButton("➕ Aggiungi un utente", callback_data="impo:adduser:args")],
        [InlineKeyboardButton(text="⬅️ Torna al menu principale", callback_data="menu:main:args")]
    ]

    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def menu_impostazioni(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    mess = "⚙️ <b>IMPOSTAZIONI</b>\n\n"
    mess += f"👤 <b>Utente:</b> {update.effective_user.first_name}\n"
    mess += f"🏷️ <b>ID telegram:</b> <code>{telegramId}</code>"

    inline_keyboard = []

    if telegramId == admin_tg_id:
        inline_keyboard.append([InlineKeyboardButton(text="Impostazioni amministratore", callback_data="menu:impoadmin:args")])

    inline_keyboard.append([InlineKeyboardButton(text="⬅️ Torna al menu principale", callback_data="menu:main:args")])
    reply_markup = InlineKeyboardMarkup(inline_keyboard)

    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def start_wizard_prenotazione(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId) -> None:
    api_client = BibliosarAPI()
    biblioteche = await api_client.get_biblioteche(telegramId)

    mess = "<b>📝 NUOVA PRENOTAZIONE</b>\n\n"
    mess += "Seleziona una biblioteca:"

    inline_keyboard = []
    for biblio in biblioteche:
        inline_keyboard.append([InlineKeyboardButton(
            text=f"{biblio["DS"]}",
            callback_data=f"menu:servpren:{biblio["ID"]}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:main:args")])

    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def pren_elenca_servizi(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, idBiblio) -> None:
    api_client = BibliosarAPI()
    risorse = await api_client.get_disponibilita(telegramId, idBiblio)

    mess = "📝 <b>NUOVA PRENOTAZIONE</b>\n\n"
    mess += "Seleziona un servizio:"

    inline_keyboard = []
    for ris in risorse:
        inline_keyboard.append([InlineKeyboardButton(
            text=ris["DSRISORSA"],
            callback_data=f"menu:lstorari:{idBiblio}-{ris["IDRISORSA"]}"
        )])
    inline_keyboard.append([InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:main:args")])

    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def pren_elenca_orari(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, param) -> None:
    idBiblio = param.split("-")[0]
    idRisorsa = param.split("-")[1]

    api_client = BibliosarAPI()
    risorse = await api_client.get_disponibilita(telegramId, idBiblio)

    for ris in risorse:
        if str(ris["IDRISORSA"]) == idRisorsa:
            orari = ris["ORARI"]
            break
    
    inline_keyboard = []
    mess = "📝 <b>NUOVA PRENOTAZIONE</b>\n\n"
    if len(orari) == 0:
        mess += "Nessuna disponibilità"
    else:
        mess += "Seleziona un orario:"
        for orario in orari:
            inline_keyboard.append([InlineKeyboardButton(
                text=f"{orario["giorno"]}, {orario["ora_da"]} - {orario["ora_a"]} ({orario["dispo"]} posti disponibili)",
                callback_data=f"menu:confprnt:{idRisorsa}_{orario["giorno"].replace("/", "-")}_{str(orario["ora_da"]).replace(":", ".")}"
            )])
    inline_keyboard.append([InlineKeyboardButton(text="⛔ Annulla", callback_data="menu:main:args")])

    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")
    
async def conferma_prenotazione(update: Update, context: ContextTypes.DEFAULT_TYPE, query, telegramId, param) -> None:
    print(f"PARAM: {param}")
    idRisorsa = param.split("_")[0]
    data = param.split("_")[1]
    orario = f"{param.split("_")[2]}"
    ore = str(orario).split(".")[0]
    minuti = str(orario).split(".")[1]
    orario = f"{ore}:{minuti}"
    print(f"ORARIO: {orario}")

    api_client = BibliosarAPI()
    resp = await api_client.prenota_posto(telegramId, idRisorsa, data, orario)
    resp_json = json.loads(resp)
    inline_keyboard = [[InlineKeyboardButton(text="⬅️ Torna al menu principale", callback_data="menu:main:args")]]
    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    if "OK" in resp_json:
        await updtPrenotazioniDb(telegramId)
        await context.bot.send_message(chat_id=query.message.chat_id, text="Prenotazione effettuata correttamente", reply_markup=reply_markup, parse_mode="HTML")
    else:
        await context.bot.send_message(chat_id=query.message.chat_id, text=f"Errore nella prenotazione: {resp}", reply_markup=reply_markup, parse_mode="HTML")


async def show_conferma_elimina_prenotazione(update: Update, context: ContextTypes.DEFAULT_TYPE, query, idPreno) -> None:
    mess = "‼️<b>CONFERMA CANCELLAZIONE</b>‼️\n\n"
    mess += "Sei sicuro di voler <b>eliminare definitivamente</b> la prenotazione?"

    inline_keyboard = [
        [InlineKeyboardButton(text="🗑️ Conferma", callback_data=f"pren:delconf:{idPreno}")],
        [InlineKeyboardButton(text="⬅️ Annulla", callback_data="menu:lstpren:args")]
    ]

    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def menu_lista_prenotazioni(update: Update, context: ContextTypes.DEFAULT_TYPE, query) -> None:
    api_client = BibliosarAPI()
    prenotazioni = json.loads(await api_client.get_prenotazioni_attive(update.effective_user.id))["PRENOTAZIONI"]
    mess = "📅 <b>PRENOTAZIONI ATTIVE</b>"
    inline_keyboard = []
    if prenotazioni:
        for item in prenotazioni:
            inline_keyboard.append([InlineKeyboardButton(
                text = f"{Utils.get_data_relativa(Utils.date_to_ISO(item["DATA"], "%d/%m/%Y"))} ({item["ORA_DA"]} - {item["ORA_A"]})",
                callback_data=f"pren:dett:{item["IDPRENO"]}"
            )])
    else:
        mess += "\n\n Nessuna prenotazione attiva"
    
    inline_keyboard.append([InlineKeyboardButton("⬅️ Torna al menu principale", callback_data="menu:main:args")])

    reply_markup = InlineKeyboardMarkup(inline_keyboard)
    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

async def menu_dettaglio_prenotazione(update: Update, context: ContextTypes.DEFAULT_TYPE, query, prenotazione) -> None:
    mess = "<b>DETTAGLIO PRENOTAZIONE</b>\n\n"
    mess += f"📅 <b>{Utils.get_data_relativa(prenotazione[8])}</b>\n"
    mess += f"📍 {prenotazione[3]} - id:{prenotazione[2]}\n"
    mess += f"🟢 {prenotazione[5]}\n"
    mess += f"🕑 {prenotazione[6]}:00 - {prenotazione[7]}:00\n"
    mess += f"🏷️ ID: <code>{prenotazione[9]}</code>"

    inline_keyboard = [
        [InlineKeyboardButton(text="🗑️ Elimina prenotazione", callback_data=f"pren:del:{prenotazione[9]}")],
        [InlineKeyboardButton(text="⬅️ Torna indietro", callback_data="menu:lstpren:args")]
    ]

    reply_markup = InlineKeyboardMarkup(inline_keyboard)

    await context.bot.send_message(chat_id=query.message.chat_id, text=mess, reply_markup=reply_markup, parse_mode="HTML")

#funzioni ausiliarie
async def updtPrenotazioniDb(telegramId):
    print("UPDT FUN")
    api_client = BibliosarAPI()
    prenotazioni_api = await api_client.get_prenotazioni_attive(telegramId)
    prenotazioni_api = json.loads(prenotazioni_api)
    prenotazioni_api = prenotazioni_api["PRENOTAZIONI"]
    db = Database()
    await db.update_prenotazioni(telegramId, prenotazioni_api)

async def main():
    db = Database()
    await db.init_db()

async def alert_loop():    
    bot = Bot(token='8587150754:AAGmW1cp9r-uXmC7JP0STtzQGuqJjvawN0Y')
    db = Database()

    print("Alert loop start")
    while True:
        await asyncio.sleep(10)
        tasks = await db.get_done_tasks()
        for task in tasks:
            date = datetime.strptime(task[8], "%Y-%m-%d")
            date = datetime.strftime(date, "%d/%m/%Y")
            await bot.send_message(chat_id = task[1], text = f"✅ Posto per il {date} alle {task[6]} prenotato!")
            await db.delete_task(task[0])

def start_alert_loop(core):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(core)

if __name__ == "__main__":
    asyncio.run(main())

    thread_sec = threading.Thread(target=start_alert_loop, args=(alert_loop(),), daemon=True)
    thread_sec.start()

    app = ApplicationBuilder().token("8587150754:AAGmW1cp9r-uXmC7JP0STtzQGuqJjvawN0Y").build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("login", add_user_data))
    app.add_handler(CommandHandler("menu", show_main_menu))
    app.add_handler(CommandHandler("nuovoutente", aggiungi_utente))
    app.add_handler(CallbackQueryHandler(menu_callback))
    app.run_polling()