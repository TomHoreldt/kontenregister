from django.shortcuts import render
import json
from pathlib import Path
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

bürger = Path(__file__).resolve().parent / "bürger.json"
staat = Path(__file__).resolve().parent / "staat_konto.json"
transaktionen = Path(__file__).resolve().parent / "transaktionen.json"
unternehmen = Path(__file__).resolve().parent / "unternehmen.json"


def login(request):
    return render(request, 'login.html')

def person(request):
    return render(request, 'person.html')

def unternehmen(request):
    return render(request, 'unternehmen.html')

def staat(request):
    return render(request, 'staat.html')

def verwaltung(request):
    return render(request, 'admin.html')

def logout(request):
    return render(request, 'logout.html')




@api_view(['POST'])
def receive_data(request):

    data = request.data
    vonKonto = str(data["vonKonto"])
    nachKonto = str(data["nachKonto"])
    betrag = str(data["betrag"])
    verwendungszweck = str(data["verwendungszweck"])

    with open (bürger, "r", encoding="utf-8") as file:
        bürger_data = json.load(file)

    with open (staat, "r", encoding="utf-8") as file:
        staat_data = json.load(file)

    with open (unternehmen, "r", encoding="utf-8") as file:
        unternehmen_data = json.load(file)

    for bürger in bürger_data:
        if bürger["konto_id"] == vonKonto:
            sender = bürger
            
        else: 
            for unternehmen in unternehmen_data:
                if unternehmen["konto_id"] == vonKonto:
                    sender = unternehmen
                    
                else:
                    for staat in staat_data:
                        if staat["konto_id"] == vonKonto:
                            sender = staat
                        
    for bürger in bürger_data:
        if bürger["konto_id"] == nachKonto:
            empfänger = bürger
            
        else: 
            for unternehmen in unternehmen_data:
                if unternehmen["konto_id"] == nachKonto:
                    empfänger = unternehmen
                    
                else:
                    for staat in staat_data:
                        if staat["konto_id"] == nachKonto:
                            empfänger = staat 

    if sender == None or empfänger == None:
        return Response({
            "success": False,
            "status": "Sender oder Empfänger nicht gefunden"
        }, status=status.HTTP_400_BAD_REQUEST)
    
    else:
        if betrag > sender["kontostand"]:
            return Response({
                "success": False,
                "status": "Unzureichender Kontostand"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        sender["kontostand"] -= betrag
        empfänger["kontostand"] += betrag

        transaktion = {
            "vonKonto": vonKonto,
            "nachKonto": nachKonto,
            "betrag": betrag,
            "verwendungszweck": verwendungszweck
        }

        with open(transaktionen, "r", encoding="utf-8") as file:
            transaktionen1 = json.load(file)

        transaktionen1.append(transaktion)

        with open(transaktionen, "w", encoding="utf-8") as file:
            json.dump(transaktionen1, file, indent=4, ensure_ascii=False)

        return response({
            "success": True,
            "status": "Transaktion erfolgreich"
        })




















    try:
        
        if JSON_FILE.exists():
            with open(JSON_FILE, "r", encoding="utf-8") as file:
                existing_data = json.load(file)
        else:
            existing_data = {}

        
        existing_data.update(data)

        
        with open(JSON_FILE, "w", encoding="utf-8") as file:
            json.dump(
                existing_data,
                file,
                indent=4,
                ensure_ascii=False
            )

        return Response({
            "success": True,
            "message": "JSON-Datei erfolgreich aktualisiert"
        })

    except (OSError, json.JSONDecodeError) as error:
        return Response({
            "success": False,
            "error": str(error)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)