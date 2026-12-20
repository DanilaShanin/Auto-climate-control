
from tk_loader import Screensaver


def login(window, username):
    splash = Screensaver(
        window, on_complete=lambda: start_main(window, username)
    )
    window.show_frame(splash, geometry="600x400", title="Загрузка…")


def start_main(window, username):
    from main import Main

    app = Main(window, window.db, username)
    window.show_frame(
        app,
        geometry="1500x820",
        title=f"Энергопотребление — {username}",
    )