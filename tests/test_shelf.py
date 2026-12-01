import pytest

from deals.shelf import is_shelf_stable


@pytest.mark.parametrize(
    "name, detail, expected",
    [
        ("Grand Italia Penne tradizionali", "500 g", True),
        ("AH Kidneybonen", "blik 400 g", True),
        ("Bellarom Espresso koffiebonen", "1,2 kg", False),
        ("Senseo Koffiepads", "Alle zakken à 36 stuks", False),
        ("Alle Nescafé oploskoffie", "35% korting", False),
        ("Page toiletpapier", "24 rollen", True),
        ("Hak bruine bonen", "Diverse soorten", True),
        ("AH Sperziebonen", "300 g", False),
        ("AH Mandarijnen net 1 kilo", "", False),
        ("AH Liefde & Passie speltbrood heel", "Vers uit onze oven", False),
        ("Milbona Geraspte kaas jong belegen", "250 g", False),
        ("Select & go Sushi family tray", "462.5 g", False),
        ("AH Kerststerren potmaat", "", False),
        ("Leffe Blond Blik 4x6-pack", ". 25% korting", False),
        ("Red Bull", "Tray blikken á 24x250ml, voor 29,99", False),
        ("Dash water", "Alle blikken à 330 ml. 50% korting", False),
        ("Coca-Cola, Fanta, Sprite of Fernandes", "12 blikken, Blik 330 ml", False),
        ("Amstel", "Tray met 24 blikken à 33cl, voor 18,99", False),
        ("Texels", "Set à 4 of 6 flesjes of blikjes of los flesje", False),
        ("Alcoholvrije bieren van Hertog Jan", "Krat of set à 4 of 6 flesjes of blikjes", False),
        ("2x gratis Winter Edition bij aankoop van een multipack", "Maximaal 2 blikjes per bestelling", False),
        ("Princes Tonijn Pouch", "Water of Zonnebloemolie. Zak 85 gram.", True),
        ("Unox Soep in Blik", "Alle soorten blikken 800 ml", True),
        ("Kühne wijnazijn", "fles 750 ml", True),
        ("Lipton thee", "Alle doosjes à 10-20 stuks", True),
    ],
)
def test_is_shelf_stable(name, detail, expected):
    assert is_shelf_stable(name, detail) is expected
