from app.ui.theme import COLORS, ui_font


def test_theme_tokens_and_font():
    assert COLORS["accent"] == "#6FB3A8"
    assert COLORS["success"] == "#9BC98A"
    assert COLORS["bg"] == "#171A1F"
    font = ui_font(16, "bold")
    assert font[1] == 16
    assert font[2] == "bold"
