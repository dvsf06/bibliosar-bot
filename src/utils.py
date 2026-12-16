from datetime import datetime, date, timedelta

class Utils:
    #ottiene la data relativa partendo da date in formato YYYY-MM-DD
    def get_data_relativa(data):
        oggi = date.today()
        tgt_date = datetime.strptime(data, "%Y-%m-%d").date()

        diff = (tgt_date - oggi).days
        if diff == 0:
            return "Oggi"
        elif diff == 1:
            return "Domani"
        elif diff == 2:
            return "Tra 2 giorni"
        else:
            return datetime.strftime(tgt_date, "%d/%m/%Y")
        
    def date_to_ISO(data, format):
        data = datetime.strptime(data, format)
        return datetime.strftime(data, "%Y-%m-%d")
    
    def number_to_dayofweek(number):
        days = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]
        return days[int(number) - 1]
    
    def daynumber_to_closest_date(number):
        today = datetime.now()
        current_day = today.weekday()
        days_ahead = (number - 1) - current_day
        if days_ahead < 0:
            days_ahead += 7
        closest_date = today + timedelta(days=days_ahead)
        return closest_date.strftime("%Y-%m-%d")
    
    def get_time_table(plans):
        time_table = []
        lastDay = 0
        lastTime = 0
        lastTime_end = 0
        current_startTime = 0
        current_endTime = 0
        for plan in plans:
            if plan[8] > lastDay:
                if lastDay != 0:
                    current_endTime = lastTime_end
                    time_table.append(f"{lastDay}_{current_startTime}-{current_endTime}:00")
                current_startTime = f"{plan[6]}:{plan[9]}"
                lastTime = 0
                lastDay = plan[8]

            if plan[6] > lastTime:
                lastTime = plan[6]
                lastTime_end = plan[7]
        current_endTime = lastTime_end
        time_table.append(f"{lastDay}_{current_startTime}-{current_endTime}:00")
        return time_table