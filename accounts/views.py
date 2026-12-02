from django.shortcuts import render

# Create your views here.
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
