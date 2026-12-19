from northymorse.gestures import classify
from northymorse.morse import Telegraph


def press(tg, start, duration, mode="MANUAL"):
    tg.update("fist", start, mode)
    return tg.update("open", start + duration, mode)


def test_dot_and_dash_are_classified_by_hold_time():
    tg = Telegraph()
    assert press(tg, 0.0, 0.1) == "."
    assert press(tg, 1.0, 0.8) == "-"


def test_short_press_is_ignored_as_noise():
    tg = Telegraph()
    assert press(tg, 0.0, 0.01) is None


def test_letter_is_committed_after_gap():
    tg = Telegraph()
    press(tg, 0.0, 0.1)                # E = "."
    tg.update("open", 1.0, "MANUAL")   # long idle closes the letter
    assert tg.text == "E"


def test_set_text_replaces_committed_text():
    tg = Telegraph()
    tg.set_text("HELLO WORLD")
    assert tg.text == "HELLO WORLD"


def test_classify_fist_and_cheat_gesture():
    closed = {"index": False, "middle": False, "ring": False, "pinky": False, "thumb": False}
    assert classify(closed) == "fist"
    cheat = {"index": True, "middle": False, "ring": False, "pinky": False, "thumb": True}
    assert classify(cheat) == "cheat"
