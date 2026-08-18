import sys
import subprocess

# Авто-установка нужных библиотек (pynput вместо keyboard)
required_modules = ['pyautogui', 'PyQt5', 'pynput']
for module in required_modules:
    try:
        __import__(module)
    except ImportError:
        print(f"Установка отсутствующего модуля: {module}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", module])

import time
import threading
import pyautogui
from pynput import keyboard
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QLineEdit, QSpinBox, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject


class WorkerSignals(QObject):
    status_signal = pyqtSignal(str)


class ScrollApp(QWidget):
    def __init__(self):
        super().__init__()
        self.is_running = False
        self.scroll_thread = None
        self.target_x = 0
        self.target_y = 0
        self.signals = WorkerSignals()
        self.signals.status_signal.connect(self.update_status)

        self.listener = None
        self.current_hotkey = "f8"

        self.init_ui()
        self.setup_hotkey()

    def init_ui(self):
        self.setWindowTitle("Scroll Control")
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setFixedSize(280, 300)

        layout = QVBoxLayout()

        # Поля координат (X, Y)
        coord_layout = QHBoxLayout()
        self.lbl_x = QLabel("X:")
        self.input_x = QSpinBox()
        self.input_x.setMaximum(9999)
        self.lbl_y = QLabel("Y:")
        self.input_y = QSpinBox()
        self.input_y.setMaximum(9999)
        
        coord_layout.addWidget(self.lbl_x)
        coord_layout.addWidget(self.input_x)
        coord_layout.addWidget(self.lbl_y)
        coord_layout.addWidget(self.input_y)
        layout.addLayout(coord_layout)

        # Захват координат
        self.btn_pick = QPushButton("Захватить позицию (через 3 сек)")
        self.btn_pick.clicked.connect(self.pick_coordinates)
        layout.addWidget(self.btn_pick)

        # Настройка хоткея
        hk_layout = QHBoxLayout()
        hk_layout.addWidget(QLabel("Горячая клавиша:"))
        self.input_hotkey = QLineEdit("f8")
        self.input_hotkey.setFixedWidth(50)
        hk_layout.addWidget(self.input_hotkey)
        self.btn_apply_hk = QPushButton("ОК")
        self.btn_apply_hk.clicked.connect(self.setup_hotkey)
        hk_layout.addWidget(self.btn_apply_hk)
        layout.addLayout(hk_layout)

        # Параметры скролла
        scroll_param_layout = QHBoxLayout()
        scroll_param_layout.addWidget(QLabel("Сила скролла:"))
        self.input_scroll_amount = QSpinBox()
        self.input_scroll_amount.setRange(-5000, 5000)
        self.input_scroll_amount.setValue(-100)
        scroll_param_layout.addWidget(self.input_scroll_amount)
        layout.addLayout(scroll_param_layout)

        # Статус
        self.lbl_status = QLabel("Статус: Остановлен")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        self.lbl_status.setStyleSheet("font-weight: bold; color: red;")
        layout.addWidget(self.lbl_status)

        # Кнопка старта / стопа
        self.btn_toggle = QPushButton("Запустить")
        self.btn_toggle.clicked.connect(self.toggle_scroll)
        layout.addWidget(self.btn_toggle)

        # Кнопка Инструкции
        self.btn_help = QPushButton("Инструкция")
        self.btn_help.clicked.connect(self.show_instruction)
        layout.addWidget(self.btn_help)

        self.setLayout(layout)

    def show_instruction(self):
        """Отображение всплывающего окна с подробной инструкцией."""
        instruction_text = (
            "<b>Как пользоваться программой:</b><br><br>"
            "<b>1. Выбор позиции:</b><br>"
            "• Нажмите <i>'Захватить позицию (через 3 сек)'</i> и за 3 секунды "
            "наведите курсор мыши на то место на экране, где требуется скролл.<br>"
            "• Координаты X и Y заполнятся автоматически.<br><br>"
            "<b>2. Настройка скролла:</b><br>"
            "• <b>Сила скролла:</b> Отрицательные значения (например, -100) скроллят <b>вниз</b>, "
            "положительные (например, 100) — <b>вверх</b>.<br><br>"
            "<b>3. Горячая клавиша:</b><br>"
            "• По умолчанию стоит <b>F8</b>.<br>"
            "• Чтобы изменить хоткей, впишите нужную клавишу (например: f4, f10, q) и нажмите <b>'ОК'</b>.<br><br>"
            "<b>4. Запуск и остановка:</b><br>"
            "• Нажмите горячую клавишу (F8) или кнопку <b>'Запустить'</b> в окне.<br>"
            "• Повторное нажатие останавливает скроллинг."
        )
        msg = QMessageBox(self)
        msg.setWindowTitle("Инструкция по использованию")
        msg.setText(instruction_text)
        msg.setIcon(QMessageBox.Information)
        msg.exec_()

    def pick_coordinates(self):
        self.btn_pick.setEnabled(False)
        
        def countdown():
            for i in range(3, 0, -1):
                self.signals.status_signal.emit(f"Наведите мышь... {i}")
                time.sleep(1)
            x, y = pyautogui.position()
            self.input_x.setValue(x)
            self.input_y.setValue(y)
            self.signals.status_signal.emit(f"Координаты: {x}, {y}")
            self.btn_pick.setEnabled(True)

        threading.Thread(target=countdown, daemon=True).start()

    def on_key_press(self, key):
        try:
            key_name = key.name if hasattr(key, 'name') else key.char
            if key_name and key_name.lower() == self.current_hotkey.lower():
                self.toggle_scroll()
        except Exception:
            pass

    def setup_hotkey(self):
        try:
            if self.listener:
                self.listener.stop()

            hk = self.input_hotkey.text().strip().lower()
            if hk:
                self.current_hotkey = hk
                self.listener = keyboard.Listener(on_press=self.on_key_press)
                self.listener.start()
                self.lbl_status.setText(f"Хоткей {hk.upper()} активен")
                self.lbl_status.setStyleSheet("color: black;")
        except Exception:
            self.lbl_status.setText("Ошибка хоткея!")
            self.lbl_status.setStyleSheet("color: red;")

    def update_status(self, text):
        self.lbl_status.setText(text)

    def toggle_scroll(self):
        if self.is_running:
            self.stop_scroll()
        else:
            self.start_scroll()

    def start_scroll(self):
        self.is_running = True
        self.lbl_status.setText("Статус: РАБОТАЕТ")
        self.lbl_status.setStyleSheet("font-weight: bold; color: green;")
        self.btn_toggle.setText("Остановить")

        self.target_x = self.input_x.value()
        self.target_y = self.input_y.value()
        scroll_val = self.input_scroll_amount.value()

        def scroll_loop():
            while self.is_running:
                pyautogui.scroll(scroll_val, x=self.target_x, y=self.target_y)
                time.sleep(0.1)

        self.scroll_thread = threading.Thread(target=scroll_loop, daemon=True)
        self.scroll_thread.start()

    def stop_scroll(self):
        self.is_running = False
        self.lbl_status.setText("Статус: Остановлен")
        self.lbl_status.setStyleSheet("font-weight: bold; color: red;")
        self.btn_toggle.setText("Запустить")

    def closeEvent(self, event):
        self.stop_scroll()
        if self.listener:
            self.listener.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ScrollApp()
    window.show()
    sys.exit(app.exec_())