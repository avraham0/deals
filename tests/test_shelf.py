import pytest

from deals.shelf import is_shelf_stable


@pytest.mark.parametrize(
    "name, detail, expected",
    [
        ("Grand Italia Penne tradizionali", "500 g", True),
        ("AH Kidneybonen", "blik 400 g", True),
        ("Bellarom Espresso koffiebonen", "1,2 kg", True),
        ("Page toiletpapier", "24 rollen", True),
        ("Hak bruine bonen", "Diverse soorten", True),
        ("AH Sperziebonen", "300 g", False),
        ("AH Mandarijnen net 1 kilo", "", False),
        ("AH Liefde & Passie speltbrood heel", "Vers uit onze oven", False),
        ("Milbona Geraspte kaas jong belegen", "250 g", False),
        ("Select & go Sushi family tray", "462.5 g", False),
        ("AH Kerststerren potmaat", "", False),
    ],
)
def test_is_shelf_stable(name, detail, expected):
    assert is_shelf_stable(name, detail) is expected
