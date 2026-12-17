import json
from pathlib import Path
from datetime import datetime

from django.conf import settings
from django.shortcuts import redirect, render

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

data_path = Path(__file__).resolve().parent / "data"
bürger = data_path / "bürger.json"
staat = data_path / "staat_konto.json"
transaktionen = data_path / "transaktionen.json"
unternehmen = data_path / "unternehmen.json"
finanzausgleich = data_path / "finanzausgleichprotokoll.json"


LOGIN_COOKIE = "kontenregister_login"
LOGIN_COOKIE_SALT = "kontenregister.login"
LOGIN_COOKIE_MAX_AGE = 8 * 60 * 60


def login(request):
    if request.method != "POST":
        return render(request, "login.html", {"selected_role": ""})

    role = request.POST.get("account_type", "")
    if role == "citizen":
        data_file, id_field, destination = bürger, "personenId", "person"
    elif role == "business":
        data_file, id_field, destination = unternehmen, "unternehmenId", "unternehmen"
    else:
        return render(request, "login.html", {
            "error": "Anmeldedaten oder Kontotyp sind nicht korrekt.",
            "selected_role": role,
        })

    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    with open(data_file, "r", encoding="utf-8") as file:
        accounts = json.load(file)

    valid_login = any(
        account.get(id_field) == username and account.get("passwort") == password
        for account in accounts
    )
    if valid_login:
        response = redirect(destination)
        response.set_signed_cookie(
            LOGIN_COOKIE,
            f"{role}:{username}",
            salt=LOGIN_COOKIE_SALT,
            max_age=LOGIN_COOKIE_MAX_AGE,
            httponly=True,
            secure=not settings.DEBUG,
            samesite="Lax",
        )
        return response

    return render(request, "login.html", {
        "error": "Anmeldedaten oder Kontotyp sind nicht korrekt.",
        "selected_role": role,
    })


def login_required(request, role):
    account = request.get_signed_cookie(
        LOGIN_COOKIE,
        default="",
        salt=LOGIN_COOKIE_SALT,
        max_age=LOGIN_COOKIE_MAX_AGE,
    )
    return account.startswith(f"{role}:")


def person(request):
    if not login_required(request, "citizen"):
        return redirect("login")
    return render(request, 'person.html')


def unternehmen(request):
    if not login_required(request, "business"):
        return redirect("login")
    return render(request, 'unternehmen.html')


def _konto_aus_json(konto_id):
    with open(staat, "r", encoding="utf-8") as file:
        konten = json.load(file)

    return next(konto for konto in konten if konto["konto_id"] == konto_id)



def _ausgleiche_fuer_register(konto_id):

    with open(finanzausgleich, "r", encoding="utf-8") as file:
        protokoll = json.load(file)

    ausgleiche = []

    for ausgleich in protokoll:

        if konto_id == ausgleich["empfaenger"]:
            ausgleiche.append({
                "id": ausgleich["id"],
                "datum": ausgleich["datum"],
                "gegenkonto": ausgleich["zahlendes_register"],
                "betrag": ausgleich["betrag"],
                "art": "Erhalten"
            })

        elif konto_id == ausgleich["zahlendes_register"]:
            ausgleiche.append({
                "id": ausgleich["id"],
                "datum": ausgleich["datum"],
                "gegenkonto": ausgleich["empfaenger"],
                "betrag": ausgleich["betrag"],
                "art": "Gezahlt"
            })

    return ausgleiche


def register_finanzausgleich(konto_id):

    with open(staat, "r", encoding="utf-8") as f:
        konten = json.load(f)

    with open(finanzausgleich, "r", encoding="utf-8") as f:
        protokoll = json.load(f)

    ziel = None

    for konto in konten:
        if konto["konto_id"] == konto_id:
            ziel = konto
            break

    if ziel is None or ziel["kontostand"] >= 0:
        return

    fehlbetrag = ziel["kontostand"] * -1

    for konto in konten:

        if konto["konto_id"] != konto_id and konto["kontostand"] > 0:

            betrag = min(konto["kontostand"], fehlbetrag)

            konto["kontostand"] = konto["kontostand"] - betrag
            ziel["kontostand"] = ziel["kontostand"] + betrag
            fehlbetrag = fehlbetrag - betrag

            nummer = len(protokoll) + 1

            protokoll.append({
                "id": f"FA-{nummer:04d}",
                "datum": datetime.now().isoformat(),
                "empfaenger": konto_id,
                "zahlendes_register": konto["konto_id"],
                "betrag": betrag
            })

            if fehlbetrag == 0:
                break

    with open(staat, "w", encoding="utf-8") as f:
        json.dump(konten, f, indent=4)

    with open(finanzausgleich, "w", encoding="utf-8") as f:
        json.dump(protokoll, f, indent=4)

def personenregister(request):
    register_finanzausgleich("S-01")
    ausgleiche = _ausgleiche_fuer_register("S-01")
    konto = _konto_aus_json("S-01")

    return render(request, "personenregister.html", {
        "konto": konto,
        "ausgleiche": ausgleiche,
    })


def gewerberegister(request):
    register_finanzausgleich("S-02")
    ausgleiche = _ausgleiche_fuer_register("S-02")
    konto = _konto_aus_json("S-02")

    return render(request, "gewerberegister.html", {
        "konto": konto,
        "ausgleiche": ausgleiche,
    })


def infrastrukturregister(request):
    register_finanzausgleich("S-03")
    ausgleiche = _ausgleiche_fuer_register("S-03")
    konto = _konto_aus_json("S-03")

    return render(request, "infrastrukturregister.html", {
        "konto": konto,
        "ausgleiche": ausgleiche,
    })


def verwaltung(request):
    return render(request, 'admin.html')


def logout(request):
    if request.method != "POST":
        return redirect("login")
    response = redirect("login")
    response.delete_cookie(LOGIN_COOKIE, samesite="Lax")
    return response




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

        return Response({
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






# Automatische Erstellung eines Unternehmenskontos

@api_view(["POST"])
def unternehmenskonto_erstellen(request):

    daten = request.data

    if "unternehmenId" not in daten:
        return Response({
            "status": "Unternehmens-ID fehlt"
        }, status=400)

    unternehmens_id = daten["unternehmenId"]

    if type(unternehmens_id) != str or unternehmens_id == "":
        return Response({
            "status": "Ungültige Unternehmens-ID"
        }, status=400)

    # Vorhandene Konten einlesen und überprüfen

    with open(data_path / "unternehmen.json", "r", encoding="utf-8") as datei:
        unternehmenskonten = json.load(datei)

    for konto in unternehmenskonten:
        if konto["unternehmenId"] == unternehmens_id:
            return Response({
                "status": "Konto bereits vorhanden",
                "unternehmenId": unternehmens_id,
                "konto_id": konto["konto_id"]
            }, status=200)

    # Neues Unternehmenskonto erstellen

    konto_id = "KU-" + unternehmens_id

    neues_konto = {
        "unternehmenId": unternehmens_id,
        "konto_id": konto_id,
        "kontostand": 0.00
    }

    unternehmenskonten.append(neues_konto)

    with open(data_path / "unternehmen.json", "w", encoding="utf-8") as datei:
        json.dump(unternehmenskonten, datei, indent=4)

    return Response({
        "status": "Konto erfolgreich erstellt",
        "unternehmenId": unternehmens_id,
        "konto_id": konto_id
    }, status=201)


# Automatische Erstellung eines Personenkontos

@api_view(["POST"])
def personenkonto_erstellen(request):

    daten = request.data

    if "personenId" not in daten:
        return Response({
            "status": "Personen-ID fehlt"
        }, status=400)

    personen_id = daten["personenId"]

    if type(personen_id) != str or personen_id == "":
        return Response({
            "status": "Ungültige Personen-ID"
        }, status=400)

    # Vorhandene Konten einlesen und überprüfen

    with open(data_path / "bürger.json", "r", encoding="utf-8") as datei:
        personenkonten = json.load(datei)

    for konto in personenkonten:
        if konto["personenId"] == personen_id:
            return Response({
                "status": "Konto bereits vorhanden",
                "personenId": personen_id,
                "konto_id": konto["konto_id"]
            }, status=200)

    # Neues Personenkonto erstellen

    konto_id = "KP-" + personen_id

    neues_konto = {
        "personenId": personen_id,
        "konto_id": konto_id,
        "kontostand": 0.00
    }

    personenkonten.append(neues_konto)

    with open(data_path / "bürger.json", "w", encoding="utf-8") as datei:
        json.dump(personenkonten, datei, indent=4)

    return Response({
        "status": "Konto erfolgreich erstellt",
        "personenId": personen_id,
        "konto_id": konto_id
    }, status=201)


# Übertragung des Restguthabens an den Staat

hauptstaatskonto_id = "?????"


def restguthaben_uebertragen(konto_id, kontostand):

    if hauptstaatskonto_id == "":
        return False

    with open(data_path / "staat_konto.json", "r", encoding="utf-8") as datei:
        staatskonten = json.load(datei)

    for staatskonto in staatskonten:
        if staatskonto["konto_id"] == hauptstaatskonto_id:

            with open(data_path / "transaktionen.json", "r", encoding="utf-8") as datei:
                inhalt = datei.read()

            if inhalt.strip() == "":
                buchungen = []
            else:
                buchungen = json.loads(inhalt)

            staatskonto["kontostand"] += kontostand

            transaktion = {
                "vonKonto": konto_id,
                "nachKonto": hauptstaatskonto_id,
                "betrag": kontostand,
                "verwendungszweck": "Kontoaufloesung"
            }

            buchungen.append(transaktion)

            with open(data_path / "staat_konto.json", "w", encoding="utf-8") as datei:
                json.dump(staatskonten, datei, indent=4)

            with open(data_path / "transaktionen.json", "w", encoding="utf-8") as datei:
                json.dump(buchungen, datei, indent=4)

            return True

    return False


# Automatische Auflösung eines Unternehmenskontos

@api_view(["POST"])
def unternehmenskonto_aufloesen(request):

    daten = request.data

    if "unternehmenId" not in daten:
        return Response({
            "status": "Unternehmens-ID fehlt"
        }, status=400)

    unternehmens_id = daten["unternehmenId"]

    with open(data_path / "unternehmen.json", "r", encoding="utf-8") as datei:
        unternehmenskonten = json.load(datei)

    # Unternehmenskonto suchen und auflösen

    for konto in unternehmenskonten:
        if konto["unternehmenId"] == unternehmens_id:

            konto_id = konto["konto_id"]
            kontostand = konto["kontostand"]

            if kontostand > 0:
                if restguthaben_uebertragen(konto_id, kontostand) == False:
                    return Response({
                        "status": "Restguthaben konnte nicht übertragen werden"
                    }, status=400)

            unternehmenskonten.remove(konto)

            with open(data_path / "unternehmen.json", "w", encoding="utf-8") as datei:
                json.dump(unternehmenskonten, datei, indent=4)

            return Response({
                "status": "Unternehmenskonto erfolgreich aufgelöst",
                "unternehmenId": unternehmens_id,
                "konto_id": konto_id
            }, status=200)

    return Response({
        "status": "Unternehmenskonto nicht gefunden"
    }, status=404)


# Automatische Auflösung eines Personenkontos

@api_view(["POST"])
def personenkonto_aufloesen(request):

    daten = request.data

    if "personenId" not in daten:
        return Response({
            "status": "Personen-ID fehlt"
        }, status=400)

    personen_id = daten["personenId"]

    with open(data_path / "bürger.json", "r", encoding="utf-8") as datei:
        personenkonten = json.load(datei)

    # Personenkonto suchen und auflösen

    for konto in personenkonten:
        if konto["personenId"] == personen_id:

            konto_id = konto["konto_id"]
            kontostand = konto["kontostand"]

            if kontostand > 0:
                if restguthaben_uebertragen(konto_id, kontostand) == False:
                    return Response({
                        "status": "Restguthaben konnte nicht übertragen werden"
                    }, status=400)

            personenkonten.remove(konto)

            with open(data_path / "bürger.json", "w", encoding="utf-8") as datei:
                json.dump(personenkonten, datei, indent=4)

            return Response({
                "status": "Personenkonto erfolgreich aufgelöst",
                "personenId": personen_id,
                "konto_id": konto_id
            }, status=200)

    return Response({
        "status": "Personenkonto nicht gefunden"
    }, status=404)
