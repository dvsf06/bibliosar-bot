from database import Database
from api_client import BibliosarAPI
from utils import Utils

import asyncio
import time
import random
import json
from datetime import datetime, date, timedelta

#variabili di config, da spostare in file config
jitter_percent = 0.10

db_update_interval = 900 #15 min
radar_check_interval = 900 #successivamente sarà dinamico in base alla lontananza del task attivo
update_plan_tasks_interval = 60

last_db_update = 0
next_db_update = 0
last_radar_check = 0
next_radar_check = 0
last_plan_update = 0
next_plan_update = 0

async def main_loop():
    current_ts = time.time()

    global db_update_interval
    global jitter_percent
    global next_db_update
    global last_db_update
    global radar_check_interval
    global last_radar_check
    global next_radar_check
    global last_plan_update
    global next_plan_update
    global update_plan_tasks_interval

    if(last_db_update == 0 or current_ts > next_db_update):
        print("SYNC")
        last_db_update = current_ts
        next_db_update = get_next_update(last_db_update, db_update_interval, jitter_percent)
        await sync_prenotazioni_db()

    if(last_plan_update == 0 or current_ts > next_plan_update):
        last_plan_update = current_ts
        next_plan_update = get_next_update(last_plan_update, update_plan_tasks_interval, jitter_percent)
        await update_plan_tasks()

    if(last_radar_check == 0 or current_ts > next_radar_check):
        print("CHECKING RADAR")
        last_radar_check = current_ts
        next_radar_check = get_next_update(last_radar_check, radar_check_interval, jitter_percent)
        await check_radar()    

async def check_radar():
    print(f"{time.time()} - radar check")
    db = Database()
    api_client = BibliosarAPI()
    tasks = await db.get_all_radar_tasks()
    for task in tasks:
        id = task[0]
        telegramId = task[1]
        idPropr = task[2]
        idRisorsa = task[4]
        target_data = task[8]

        if task[11] == 0:
            target_ora = f"{task[6]}:00"
        else:
            target_ora = f"{task[6]}:{task[11]}"

        stato = task[9]
        disp = await api_client.get_disponibilita(telegramId, idPropr)
        if stato == "in attesa" and disp != 0:
            for risorsa in disp:
                if risorsa["IDRISORSA"] == idRisorsa:
                    orari = risorsa["ORARI"]
                    for orario in orari:
                        if Utils.date_to_ISO(orario["giorno"], "%d/%m/%Y") == target_data and str(orario["ora_da"]).lstrip("0") == target_ora:
                            resp = await api_client.prenota_posto(telegramId, idRisorsa, orario["giorno"].replace("/", "-"), orario["ora_da"])
                            print(f"RESPONSE: {resp}")
                            if "OK" in resp:
                                await db.mark_task_done(id)
                                await updtPrenotazioniDb(telegramId)

async def update_plan_tasks():
    print(f"{time.time()} - plan update")
    db = Database()
    users = await db.get_users_whitelist()

    for telegramId in users:

        #elimina i task precedenti
        old_tasks = await db.get_plan_tasks(telegramId)
        for task in old_tasks:

            await db.delete_task(task[0])

        #crea i nuovi task
        plans = await db.get_week_plan(telegramId)
        for plan in plans:

            date = Utils.daynumber_to_closest_date(plan[8])
            doesExist = await db.does_task_exist(date, plan[6], telegramId)
            if not doesExist:
                await db.create_task_from_plan(plan, Utils.daynumber_to_closest_date(plan[8]))

async def sync_prenotazioni_db():
    db = Database()
    users = await db.get_users_whitelist()
    api_client = BibliosarAPI()

    for user_id in users:
        preno_api = await api_client.get_prenotazioni_attive(telegramId=user_id)
        print("DEBUG: ")
        print(preno_api)
        preno_api = json.loads(preno_api)["PRENOTAZIONI"]
        await db.update_prenotazioni(user_id, preno_api)
    print(f"{time.time()} - pren db sync")

def get_next_update(last_update, interval, jitter):
    return last_update + (interval + interval * (jitter * (random.randrange(0, 100) / 100)))

async def updtPrenotazioniDb(telegramId):
    print("UPDT FUN")
    api_client = BibliosarAPI()
    prenotazioni_api = await api_client.get_prenotazioni_attive(telegramId)
    prenotazioni_api = json.loads(prenotazioni_api)
    prenotazioni_api = prenotazioni_api["PRENOTAZIONI"]
    db = Database()
    await db.update_prenotazioni(telegramId, prenotazioni_api)

if __name__ == "__main__":
    while True:
        asyncio.run(main_loop())