from database import Database
import httpx
import json
from datetime import date, datetime

class BibliosarAPI:
    def __init__(self):
        self.url = "https://opac.regione.sardegna.it/SebinaOpac/wss"

    def _get_standard_body(self, user_data):
        #ritorna il body standard per ogni richiesta da fare all'api bibliosar, a questo body saranno aggiunti altri valori per ogni richiesta
        return {
            "APP_NAME": "CAG_APP",
            "lc": "it",
            "OAUTH_TOKEN": user_data["OAUTH_TOKEN"],
            "tkPDA": user_data["tkPDA"],
            "USER": user_data["USER"]
        }
    
    #ottiene la lista di prenotazioni attive, utilizzata anche per verificare i token
    async def get_prenotazioni_attive(self, user_data):
        req_data = self._get_standard_body(user_data)
        req_data["ac"] = "prenoSale"

        client = httpx.AsyncClient()
        resp = await client.post(self.url, data=req_data)
        return resp.text
    
    #ottiene la lista di prenotazioni attive
    async def get_prenotazioni_attive(self, telegramId):
        db = Database()
        user_secrets = await db.get_user_secrets(telegramId)
        req_data = self._get_standard_body(user_secrets)
        req_data["ac"] = "prenoSale"

        print("GET REQUEST:")
        print(req_data)

        client = httpx.AsyncClient()
        resp = await client.post(self.url, data=req_data)
        return resp.text
    
    #elimina una prenotazione dato l'id
    async def elimina_prenotazione(self, telegramId, idPrenotazione):
        db = Database()
        user_secrets = await db.get_user_secrets(telegramId)
        req_data = self._get_standard_body(user_secrets)
        req_data["ac"] = "prenoSaleDelete"
        req_data["idPreno"] = idPrenotazione

        client = httpx.AsyncClient()
        resp = await client.post(self.url, data=req_data)
        return resp.text
    
    async def get_biblioteche(self, telegramId):        
        db = Database()
        user_secrets = await db.get_user_secrets(telegramId)
        req_data = self._get_standard_body(user_secrets)
        req_data["ac"] = "listaProprietari"

        client = httpx.AsyncClient()
        resp = await client.post(self.url, data=req_data)
        resp_json = json.loads(resp.text)
        if "PROPRIETARI_S" in resp_json:
            return resp_json["PROPRIETARI_S"]
        else:
            print("Errore get biblioteche, proprietari s non presente")
    
    async def get_dati_biblio(self, telegramId, id_biblio):
        lista_biblio = await self.get_biblioteche(telegramId)
        for biblio in lista_biblio:
            if biblio["ID"] == id_biblio:
                return biblio
        print("Errore, id biblio non trovato")

    async def get_disponibilita(self, telegramId, idProp):
        db = Database()
        user_secrets = await db.get_user_secrets(telegramId)
        req_data = self._get_standard_body(user_secrets)
        req_data["ac"] = "listaRisorse"
        req_data["tpRisorsa"] = "S"
        req_data["idProp"] = idProp
        req_data["dataDa"] = datetime.strftime(date.today(), "%d-%m-%Y")

        client = httpx.AsyncClient()
        resp = await client.post(self.url, data=req_data)
        resp_json = json.loads(resp.text)
        return resp_json["RISORSE"]
    
    async def prenota_posto(self, telegramId, idRisorsa, data, orario):
        db = Database()
        user_secrets = await db.get_user_secrets(telegramId)
        req_data = self._get_standard_body(user_secrets)
        req_data["ac"] = "prenoSaleInsert"
        req_data["nrPosti"] = 1
        req_data["data"] = data
        req_data["orario"] = orario
        req_data["idRisorsa"] = idRisorsa
        
        client = httpx.AsyncClient()
        resp = await client.post(self.url, data=req_data)
        return resp.text