import aiosqlite
from datetime import datetime

from utils import Utils

#from api_client import BibliosarAPI

class Database():

    #costruttore, quando chiamato assegna come default la path al file .db
    def __init__(self, db_path="../bot_database.db"):
        self.db_path = db_path

    #si connette al db
    async def _connect(self):
        return await aiosqlite.connect(self.db_path)

    #inizializza il database inserendo le tabelle se non esistono
    async def init_db(self): #TODO SISTEMARE LE CREATE TABLE CON LE MODIFICHE EFFETTUATE AL DB
        db = await self._connect()
        #attiva la modalità WAL per gestire gli accessi concorrenti del worker e del main
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA foreign_keys = ON;")
        #tabella utenti, i dati saranno popolati dopo il login
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tblUsers (
                telegramId INTEGER PRIMARY KEY,
                name TEXT,
                oauthToken TEXT,
                tkPda TEXT,
                bibliosarUser TEXT,
                lastTokenCheck DATETIME,
                isActive INTEGER DEFAULT 1                    
            )
        """)

        #tabella preferenze
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tblFavourites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegramId INTEGER NOT NULL,
                idBiblioteca INTEGER NOT NULL,
                nomeBiblioteca TEXT NOT NULL,
                idRisorsa INTEGER NOT NULL,
                nomeRisorsa TEXT NOT NULL,
                orarioInizio INTEGER NOT NULL,
                orarioFine INTEGER NOT NULL,
                prenoRapida INTEGER NOT NULL DEFAULT 0,
                giornoSettimana INTEGER NOT NULL,
                FOREIGN KEY (telegramId) REFERENCES tblUsers(telegramId) ON DELETE CASCADE  
            )
        """)

        #tabella delle task del radar
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tblRadarTasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegramId INTEGER NOT NULL,
                idBiblioteca INTEGER NOT NULL,
                nomeBiblioteca TEXT NOT NULL,
                idRisorsa INTEGER NOT NULL,
                nomeRisorsa INTEGER NOT NULL,
                orarioInizio INTEGER NOT NULL,
                orarioFine INTEGER NOT NULL,
                data DATETIME NOT NULL,
                stato TEXT DEFAULT 'in attesa',
                fromPlan INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (telegramId) REFERENCES tblUsers(telegramId) ON DELETE CASCADE
            )
        """)

        #tabella delle preontazioni attive
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tblPrenotazioni (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegramId INTEGER NOT NULL,
                idBiblioteca INTEGER NOT NULL,
                nomeBiblioteca TEXT NOT NULL,
                idRisorsa INTEGER NOT NULL,
                nomeRisorsa TEXT NOT NULL,
                orarioInizio INTEGER NOT NULL,
                orarioFine INTEGER NOT NULL,
                data DATETIME NOT NULL,
                IDPRENO INTEGER NOT NULL UNIQUE,
                FOREIGN KEY (telegramId) REFERENCES tblUsers(telegramId) ON DELETE CASCADE
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS tblFasceOrarie (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                idBiblioteca INTEGER NOT NULL,
                orarioInizio INTEGER NOT NULL,
                orarioFine INTEGER NOT NULL,
                giornoSettimana INTEGER NOT NULL,
                idRisorsa INTEGER NOT NULL,
                nomeRisorsa TEXT NOT NULL
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS tblWeekPlans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegramId INTEGER NOT NULL,
                idBiblioteca INTEGER NOT NULL,
                nomeBiblioteca TEXT NOT NULL,
                idRisorsa INTEGER NOT NULL,
                nomeRisorsa TEXT NOT NULL,                         
                orarioInizio INTEGER NOT NULL,
                orarioFine INTEGER NOT NULL,
                giornoSettimana INTEGER NOT NULL,
                FOREIGN KEY (telegramId) REFERENCES tblUsers(telegramId) ON DELETE CASCADE
            )
        """)      

        await db.commit()

    #restituisce la lista degli id degli utenti abilitati
    async def get_users_whitelist(self):
        db = await self._connect()
        async with db.execute("SELECT telegramId FROM tblUsers") as cursor:
            rows = await cursor.fetchall()
            #print(rows) #debug only
            return [row[0] for row in rows]
        
    async def get_user_data(self, id):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblUsers WHERE telegramId = {id}") as cursor:
            rows = await cursor.fetchall()
            #print(rows) #debug only
            return rows
        
    #aggiunge i dati dell'utente al db
    #formato di secrets:
    #secrets = {
    #    "OAUTH_TOKEN": str,
    #    "tkPDA": str,
    #    "USER": str
    #}
    async def configure_user(self, id, nome, secrets):
        db = await self._connect()
        ts = datetime.datetime.now().replace(microsecond=0).isoformat(' ')
        await db.execute(f"UPDATE tblUsers SET name = '{nome}', oauthToken = '{secrets["OAUTH_TOKEN"]}', tkPda = '{secrets["tkPDA"]}', bibliosarUser = '{secrets["USER"]}', lastTokenCheck = '{ts}', isActive = 1 WHERE telegramId = {id}")
        await db.commit()

    #ottiene i dati dell'utente
    async def get_user_secrets(self, telegramId):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblUsers WHERE telegramId = {telegramId}") as cursor:
            row = await cursor.fetchone()
            
            user_secrets = {
                "OAUTH_TOKEN": row[2],
                "tkPDA": row[3],
                "USER": row[4]
            }
            return user_secrets
        
    #ottiene le prenotazioni caricate nel db
    async def get_prenotazioni_attive(self, telegramId):
        db = await self._connect()
        prenotazioni = ""
        async with db.execute(f"SELECT * FROM tblPrenotazioni WHERE telegramId = {telegramId}") as cursor:
            prenotazioni = await cursor.fetchall()
        return prenotazioni
        
    #aggiorna le prenotazioni di un determinato utente presenti nel db
    async def update_prenotazioni(self, telegramId, prenotazioni_api):
        #api_client = BibliosarAPI()
        #prenotazioni_api = await api_client.get_prenotazioni_attive(telegramId)["PRENOTAZIONI"]
        prenotazioni_db = await self.get_prenotazioni_attive(telegramId)

        if prenotazioni_api:
            #controllo se mancano prenotazioni nel db e in caso aggiungo
            for pren_api in prenotazioni_api:
                id = pren_api["IDPRENO"]
                presente = False
                for pren_db in prenotazioni_db:
                    if str(pren_db[9]) == id:
                        presente = True
                        break
                if not presente:
                    await self.aggiungi_prenotazione(telegramId, pren_api)

            #controllo se ci sono prneotazioni salvare non più attive e in caso elimino
            for pren_db in prenotazioni_db:
                id = pren_db[9]
                presente = False
                for pren_api in prenotazioni_api:
                    if str(pren_api["IDPRENO"]) == str(id):
                        presente = True
                        break
                if not presente:
                    await self.elimina_prenotazione(id)
        else:
            for pren_db in prenotazioni_db:
                await self.elimina_prenotazione(pren_db[9])
        return
    
    #aggiunge una prenotazione al db, la prenotazione passata è la risposta dell'api
    async def aggiungi_prenotazione(self, telegramId, pren):
        data = datetime.strptime(pren["DATA"], "%d/%m/%Y")
        data = datetime.strftime(data, "%Y-%m-%d")

        ore = str(pren["ORA_DA"]).split(":")[0]
        minuti = str(pren["ORA_DA"]).split(":")[1]

        db = await self._connect()
        await db.execute(f"INSERT INTO tblPrenotazioni (telegramId, idBiblioteca, nomeBiblioteca, idRisorsa, nomeRisorsa, orarioInizio, orarioFine, data, IDPRENO, minutiInizio) VALUES ({telegramId},{pren["IDPROP"]},'{pren["DSPROP"]}',{pren["IDRISORSA"]},'{pren["DSRISORSA"]}',{ore},{pren["ORA_A"].split(":")[0]},'{data}',{pren["IDPRENO"]}, {minuti})")
        await db.commit()
        return
    
    #elimina una prenotazione dal db dato un id
    async def elimina_prenotazione(self, id):
        db = await self._connect()
        await db.execute(f"DELETE FROM tblPrenotazioni WHERE IDPRENO = {id}")
        await db.commit()
        return
    
    #restituisce i dati di una singola prenotazione
    async def get_dett_prenotazione(self, id_preno):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblPrenotazioni WHERE IDPRENO = {id_preno}") as cursor:
            preno = await cursor.fetchone()
            return preno
        
    async def get_preferiti(self, user_id):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblFavourites WHERE telegramId = {user_id}") as cursor:
            prefe = await cursor.fetchall()
            return prefe
    
    async def get_dati_preferito(self, id_preferito):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblFavourites WHERE id = {id_preferito}") as cursor:
            pref = await cursor.fetchone()
            return pref
        
    async def aggiungi_utente(self, id):
        db = await self._connect()
        await db.execute(f"INSERT INTO tblUsers (telegramId) VALUES ({id})")
        await db.commit()
        return
    
    #restituisce i tipi di risorse selezionabili nel menu di aggiunta dei preferiti
    #presi dalla tabella delle fasce orarie
    async def get_servizi_preferibili(self, idBiblioteca):
        db = await self._connect()
        async with db.execute(f"SELECT idRisorsa, nomeRisorsa FROM tblFasceOrarie WHERE idBiblioteca = {idBiblioteca} GROUP BY idRisorsa") as cursor:
            content = await cursor.fetchall()
            return content
        
    async def get_available_days(self, idRisorsa):
        db = await self._connect()
        async with db.execute(f"SELECT giornoSettimana FROM tblFasceOrarie WHERE idRisorsa = {idRisorsa} GROUP BY giornoSettimana") as cursor:
            days = await cursor.fetchall()
            return days
        
    async def get_available_times(self, idRisorsa, day):
        db = await self._connect()
        async with db.execute(f"SELECT id, orarioInizio, orarioFine, minutiInizio FROM tblFasceOrarie WHERE idRisorsa = {idRisorsa} AND giornoSettimana = {day}") as cursor:
            times = await cursor.fetchall()
            return times
        
    async def get_dati_fasciaoraria(self, idFascia):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblFasceOrarie WHERE id = {idFascia}") as cursor:
            fascia = await cursor.fetchone()
            return fascia        

    async def aggiungi_preferito(self, telegramId, idFascia, nomeBiblio):
        db = await self._connect()
        fascia = await self.get_dati_fasciaoraria(idFascia)

        async with db.execute("SELECT idBiblioteca, idRisorsa, orarioInizio, giornoSettimana FROM tblFavourites") as cursor:
            prefs = await cursor.fetchall()
        
        duplicato = False
        for pr in prefs:
            if pr[0] == fascia[1] and pr[1] == fascia[5] and pr[2] == fascia[2] and pr[3] == fascia[4]:
                duplicato = True
                print("DUPLICATO")

        if not duplicato:
            await db.execute(f"INSERT INTO tblFavourites (telegramId, idBiblioteca, nomeBiblioteca, idRisorsa, nomeRisorsa, orarioInizio, orarioFine, giornoSettimana, minutiInizio) VALUES ({telegramId}, {fascia[1]}, '{nomeBiblio}', {fascia[5]}, '{fascia[6]}', {fascia[2]}, {fascia[3]}, {fascia[4]}, {fascia[7]})")
            await db.commit()
            return
        else:
            return -1

    async def elimina_preferito(self, idPreferito):
        db = await self._connect()
        await db.execute(f"DELETE FROM tblFavourites WHERE id = {idPreferito}")
        await db.commit()

    async def get_all_radar_tasks(self):
        db = await self._connect()
        async with db.execute("SELECT * FROM tblRadarTasks") as cursor:
            tasks = await cursor.fetchall()
            return tasks
        
    async def get_radar_tasks(self, telegramId):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblRadarTasks WHERE telegramId = {telegramId}") as cursor:
            tasks = await cursor.fetchall()
            return tasks
        
    async def add_radar_task_from_pref(self, telegramId, prefId):
        db = await self._connect()
        pref = await self.get_dati_preferito(prefId)
        date = Utils.daynumber_to_closest_date(pref[9])
        startTime = pref[6]
        if not await self.does_task_exist(date, startTime, telegramId):
            await db.execute(f"INSERT INTO tblRadarTasks (telegramId, idBiblioteca, nomeBiblioteca, idRisorsa, nomeRisorsa, orarioInizio, orarioFine, data, stato, minutiInizio) VALUES ({pref[1]}, {pref[2]}, '{pref[3]}', {pref[4]}, '{pref[5]}', {pref[6]}, {pref[7]}, '{date}', 'in attesa', {pref[10]})")
            await db.commit()

    async def mark_task_done(self, taskId):
        db = await self._connect()
        await db.execute(f"UPDATE tblRadarTasks SET stato = 'prenotato' WHERE id = {taskId}")
        await db.commit()

    async def get_done_tasks(self):
        db = await self._connect()
        async with db.execute("SELECT * FROM tblRadarTasks WHERE stato = 'prenotato'") as cursor:
            tasks = await cursor.fetchall()
            return tasks
        
    async def delete_task(self, taskId):
        db = await self._connect()
        await db.execute(f"DELETE FROM tblRadarTasks WHERE id = {taskId}")
        await db.commit()

    async def get_single_task(self, taskId):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblRadarTasks WHERE id = {taskId}") as cursor:
            task = await cursor.fetchone()
            return task
        
    async def get_week_plan(self, telegramId):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblWeekPlans WHERE telegramId = {telegramId} ORDER BY giornoSettimana ASC, orarioInizio ASC") as cursor:
            plans = await cursor.fetchall()
            return plans

    async def get_day_plan(self, telegramId, dayNumber):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblWeekPlans WHERE telegramId = {telegramId} AND giornoSettimana = {dayNumber} ORDER BY orarioInizio ASC") as cursor:
            plans = await cursor.fetchall()
            return plans
        
    async def add_plan_from_pref(self, telegramId, prefId, dayNumber):
        db = await self._connect()
        pref = await self.get_dati_preferito(prefId)
        await db.execute(f"INSERT INTO tblWeekPlans (telegramId, idBiblioteca, nomeBiblioteca, idRisorsa, nomeRisorsa, orarioInizio, orarioFine, giornoSettimana, minutiInizio) VALUES ({pref[1]}, {pref[2]}, '{pref[3]}', {pref[4]}, '{pref[5]}', {pref[6]}, {pref[7]}, {dayNumber}, {pref[10]})")
        await db.commit()

    async def get_single_plan(self, planId):
        db = await self._connect()
        async with db.execute(f"SELECT * FROM tblWeekPlans WHERE id = {planId}") as cursor:
            plan = await cursor.fetchone()
            return plan
        
    async def delete_plan(self, planId):
        db = await self._connect()
        await db.execute(f"DELETE FROM tblWeekPlans WHERE id = {planId}")
        await db.commit()

    async def does_task_exist(self, date, startTime, telegramId):
        tasks = await self.get_radar_tasks(telegramId)
        for task in tasks:
            if task[8] == date and task[6] == startTime:
                return True
        return False
    
    async def create_task_from_plan(self, plan, data):
        db = await self._connect()
        await db.execute(f"INSERT INTO tblRadarTasks (telegramId, idBiblioteca, nomeBiblioteca, idRisorsa, nomeRisorsa, orarioInizio, orarioFine, data, stato, fromPlan, minutiInizio) VALUES ({plan[1]}, {plan[2]}, '{plan[3]}', {plan[4]}, '{plan[5]}', {plan[6]}, {plan[7]}, '{data}', 'in attesa', 1, {plan[9]})")
        await db.commit()

    async def get_plan_tasks(self, telegramId):
        db = await self._connect()
        async with db.execute(f"SELECT id FROM tblRadarTasks WHERE telegramId = {telegramId} AND fromPlan = 1 AND stato = 'in attesa'") as cursor:
            tasks = await cursor.fetchall()
            return tasks