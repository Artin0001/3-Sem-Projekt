from app import er_gyldig_email

from app import er_gyldig_email, er_staerk_adgangskode

def test_staerk_adgangskode():
    assert er_staerk_adgangskode("Smartstok1") == True

def test_svag_adgangskode():
    assert er_staerk_adgangskode("test") == False
    assert er_staerk_adgangskode("smartstok1") == False

def test_gyldig_email():
    assert er_gyldig_email("mor@eksempel.dk") == True

def test_ugyldig_email():
    assert er_gyldig_email("mor") == False
    assert er_gyldig_email("mor@") == False