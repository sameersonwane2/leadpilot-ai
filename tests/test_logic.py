from app import lead_score

def test_lead_score_has_baseline():
    assert lead_score("Other", "", "") == 20

def test_lead_score_detects_purchase_intent():
    assert lead_score("Pricing", "I want to buy and book a demo", "Acme") > 60

def test_score_is_capped():
    assert lead_score("buy pricing demo", "urgent purchase quote enterprise", "Company") == 100
