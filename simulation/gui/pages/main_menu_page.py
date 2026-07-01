from PySide6.QtWidgets import QMessageBox

from simulation.engine.runner_class import ElevatorSimulation


class MainMenuPage:
    def __init__(self, window):
        self.window = window

    def connect_buttons(self):
        self.window.startButton.clicked.connect(self.start_simulation)
        self.window.settingsButton.clicked.connect(self.window.show_settings)
        self.window.reinforcementButton.clicked.connect(self.window.show_reinforcement_panel)
        self.window.analysePushButton.clicked.connect(self.window.show_analyse_panel)

    def start_simulation(self):
        try:
            ElevatorSimulation().run_simulation()
            QMessageBox.information(self.window, "Success", "Simulation finished.")
        except Exception as e:
            QMessageBox.critical(self.window, "Error", f"Simulation failed:\n{e}")
