from app import er_gyldig_email

def test_gyldig_email():
    assert er_gyldig_email("mor@eksempel.dk") == True

def test_ugyldig_email():
    assert er_gyldig_email("mor") == False
    assert er_gyldig_email("mor@") == False