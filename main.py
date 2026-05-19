# -*- coding: utf-8 -*-
"""
Legion Fan Acoustic Analyzer - Акустический анализатор систем охлаждения
Автор: Senior Python Developer / DSP Expert
"""

import sys
from PyQt5.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel

# Сначала определяем диалог выбора языка (он используется самым первым при запуске)
class LanguageSelectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_lang = "RU"  # default
        self.setWindowTitle("Select Language / Выбор языка")
        self.setFixedSize(400, 220)
        # Убираем кнопку "?" и делаем диалог чистым и аккуратным
        self.setWindowFlags(sys.flags.interactive or QtCore.Qt.Window | QtCore.Qt.CustomizeWindowHint | QtCore.Qt.WindowTitleHint)
        self.init_ui()
        self.apply_styles()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        title = QLabel("Select Interface Language\nВыберите язык интерфейса", self)
        title.setStyleSheet("font-size: 15px; font-weight: bold; color: #ffffff; line-height: 1.4;")
        title.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(title)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)
        
        self.btn_ru = QPushButton("🇷🇺 Русский", self)
        self.btn_ru.setMinimumHeight(50)
        self.btn_ru.clicked.connect(lambda: self.select_language("RU"))
        btn_layout.addWidget(self.btn_ru)
        
        self.btn_en = QPushButton("🇬🇧 English", self)
        self.btn_en.setMinimumHeight(50)
        self.btn_en.clicked.connect(lambda: self.select_language("EN"))
        btn_layout.addWidget(self.btn_en)
        
        layout.addLayout(btn_layout)
        
    def select_language(self, lang):
        self.selected_lang = lang
        self.accept()
        
    def apply_styles(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0b0b0c;
                border: 2px solid #ff2a5f;
                border-radius: 10px;
            }
            QLabel {
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QPushButton {
                font-family: 'Segoe UI', Arial, sans-serif;
                background-color: #1a1a1c;
                border: 1px solid #313135;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #2a2a2e;
                border-color: #ff2a5f;
            }
            QPushButton:pressed {
                background-color: #121214;
            }
        """)

# Инициализируем QApplication самым первым делом в файле!
# Это раз и навсегда гарантирует, что импорты тяжелых библиотек (типа pyqtgraph),
# которые могут неявно создавать Qt-виджеты при загрузке, не вызовут ошибку.
app = QApplication.instance()
if app is None:
    app = QApplication(sys.argv)

from PyQt5 import QtCore
# Передаем Qt флаги для нашего диалога
LanguageSelectionDialog.__bases__ = (QDialog,)

# Запуск диалога выбора языка прямо при входе
lang_dialog = LanguageSelectionDialog()
if lang_dialog.exec_() == QDialog.Accepted:
    SELECTED_LANG = lang_dialog.selected_lang
else:
    SELECTED_LANG = "RU"  # default fallback

import os

# Интеллектуальный поиск FFmpeg: если пользователь установил его в C:\ffmpeg\bin,
# мы автоматически добавляем этот путь в системный PATH текущего процесса Python.
# Это исключает необходимость перезапускать терминал или IDE после установки!
ffmpeg_path = r"C:\ffmpeg\bin"
if os.path.exists(ffmpeg_path):
    os.environ["PATH"] = ffmpeg_path + os.pathsep + os.environ.get("PATH", "")

import numpy as np
import scipy.signal
import scipy.ndimage
from scipy.signal import find_peaks
from scipy.ndimage import uniform_filter1d
import librosa
from pydub import AudioSegment
import pyqtgraph as pg
import sounddevice as sd
import tempfile
import scipy.io.wavfile as wavfile
import ctypes

from PyQt5 import QtGui, QtWidgets
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QMessageBox, QSlider, QFrame,
    QSplitter, QScrollArea, QRadioButton, QButtonGroup, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer, QRectF, QUrl
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent

# Словарь локализации (Русский / Английский)
TRANSLATIONS = {
    "RU": {
        "title": "Legion Fan Acoustic Analyzer (Акустический диагностический движок)",
        "spec_title": "Спектрограмма сигнала (Временной-частотный анализ)",
        "fft_title": "Амплитудно-частотная характеристика (АЧХ / FFT)",
        "baseline_title": "ЭТАЛОННЫЙ ЗВУК (Baseline)",
        "test_title": "ТЕСТИРУЕМЫЙ КУЛЕР (Test)",
        "play": "▶  Воспроизвести",
        "pause": "⏸  Пауза",
        "stop": "⏹  Стоп",
        "listen_test": "Слушать Тест",
        "listen_base": "Слушать Эталон",
        "clear_base": "✕ Очистить эталон",
        "card_title": "МЕДИЦИНСКАЯ КАРТА КУЛЕРА",
        "waiting": "ОЖИДАНИЕ ФАЙЛОВ",
        "waiting_desc": "<div style='line-height: 140%; text-align: center; color: #dcdcdc; font-size: 13px;'>Для запуска диагностики перетащите аудио- или видеозапись работы вентилятора в окно справа.</div>",
        "healthy_title": "КУЛЕР В НОРМЕ (HEALTHY)",
        "healthy_desc": "<div style='line-height: 145%; text-align: center; color: #ffffff; font-size: 13px; font-weight: 500;'>Анализ выявил исключительно плавный, естественный аэродинамический шум (Airflow).<br><br>Явных признаков механического износа, биения подшипника или задевания лопастей не обнаружено.</div>",
        "anomaly_title": "МЕХАНИЧЕСКИЙ ДЕФЕКТ (WARN)",
        "anomaly_desc": "<div style='line-height: 145%; text-align: center; color: #ffffff; font-size: 13px; font-weight: 500;'>Внимание! В критическом спектральном диапазоне (1-5 кГц) обнаружено выраженное тональное излучение ({msg}).<br><br>Это свидетельствует о механическом дефекте вращающихся элементов.</div>",
        "anomalous_peaks_label": "Обнаруженные аномальные пики:",
        "rec_label": "Рекомендации по обслуживанию:",
        "rec_desc_waiting": "<div style='line-height: 140%; color: #888888; font-size: 12px;'>Загрузите файл для получения рекомендаций.</div>",
        "airflow_zone": "Нормальный поток",
        "normal_flow_label": "нормальный поток",
        "spike_label": "СПАЙК!",
        "rec_healthy": "<div style='line-height: 145%; color: #e2e2e4; font-size: 13px;'>✅ <b>Система охлаждения работает в штатном режиме.</b><br><br>• Акустический профиль ровный, преобладает здоровый аэродинамический шелест.<br>• Текущее обслуживание не требуется. Рекомендуется плановая продувка от пыли раз в 6 месяцев.</div>",
        "rec_anomaly_low": "<div style='line-height: 145%; color: #e2e2e4; font-size: 13px;'>⚠️ <b>РЕКОМЕНДУЕТСЯ ТЕХНИЧЕСКОЕ ОБСЛУЖИВАНИЕ:</b><br><br>Характерный пик в районе <b>{freq:.0f} Гц</b> указывает на <b>низкочастотный рокот/биение</b>.<br><br>• <b>Наиболее вероятная причина:</b> микролюфт крыльчатки, износ втулки скольжения или разбалансировка ротора.<br>• <b>Рекомендация:</b> Разборка кулера, тщательная очистка оси от налипшей пыли, смазка силиконовой или специализированной синтетической смазкой высокой вязкости. При неустранении - замена кулера.</div>",
        "rec_anomaly_high": "<div style='line-height: 145%; color: #e2e2e4; font-size: 13px;'>⚠️ <b>РЕКОМЕНДУЕТСЯ ТЕХНИЧЕСКОЕ ОБСЛУЖИВАНИЕ:</b><br><br>Высокочастотный пик в районе <b>{freq:.0f} Гц</b> указывает на <b>свист/скрежет/трение</b>.<br><br>• <b>Наиболее вероятная причина:</b> лопасти вентилятора задевают пластиковый кожух радиатора или накопившуюся плотную корку пыли ('валеночек'). Также возможен сильный износ сухого шарикоподшипника.<br>• <b>Рекомендация:</b> Немедленно осмотреть вентилятор на предмет царапин на внутренней стороне лопастей. Проверить форму лопастей и прижим кожуха. Удалить пылевой войлок с решетки радиатора.</div>",
        "drop_sub_text": "Перетащите файл сюда\nили кликните для выбора",
        "clean_list": "Список чист.",
        "clean_res": "Спектр чист. Явных резонансов не обнаружено.",
        "clean_res_flow": "Спектр чист от высокочастотных пиков.\nНайдены гармоники потока:\n",
        "anomalous_header": "ВНИМАНИЕ! Обнаружены тональные дефекты:\n\n  Частота    | Амплитуда | Относит. пик (Prom)\n-------------|-----------|---------------------\n",
        "err_load_base": "Ошибка загрузки эталона",
        "err_load_test": "Ошибка загрузки тестируемого файла",
        "loaded_lbl": "Загружен",
        "hz_lbl": "Гц",
        "sec_lbl": "с"
    },
    "EN": {
        "title": "Legion Fan Acoustic Analyzer (Acoustic Diagnostic Engine)",
        "spec_title": "Signal Spectrogram (Time-Frequency Analysis)",
        "fft_title": "Amplitude-Frequency Characteristic (FFT / AFC)",
        "baseline_title": "BASELINE AUDIO (Baseline)",
        "test_title": "TEST FAN AUDIO (Test)",
        "play": "▶  Play",
        "pause": "⏸  Pause",
        "stop": "⏹  Stop",
        "listen_test": "Listen Test",
        "listen_base": "Listen Baseline",
        "clear_base": "✕ Clear Baseline",
        "card_title": "FAN HEALTH REPORT CARD",
        "waiting": "WAITING FOR FILES",
        "waiting_desc": "<div style='line-height: 140%; text-align: center; color: #dcdcdc; font-size: 13px;'>To start diagnostics, drag and drop an audio or video recording of the fan into the box on the right.</div>",
        "healthy_title": "FAN IS HEALTHY (NORMAL)",
        "healthy_desc": "<div style='line-height: 145%; text-align: center; color: #ffffff; font-size: 13px; font-weight: 500;'>The analysis revealed an exceptionally smooth, natural aerodynamic noise (Airflow).<br><br>No clear signs of mechanical wear, bearing runout, or blade friction were found.</div>",
        "anomaly_title": "MECHANICAL WEAR (WARN)",
        "anomaly_desc": "<div style='line-height: 145%; text-align: center; color: #ffffff; font-size: 13px; font-weight: 500;'>Warning! Strong tonal noise ({msg}) was detected in the critical spectral range (1-5 kHz).<br><br>This indicates mechanical wear of the rotating elements.</div>",
        "anomalous_peaks_label": "Detected anomalous peaks:",
        "rec_label": "Maintenance Recommendations:",
        "rec_desc_waiting": "<div style='line-height: 140%; color: #888888; font-size: 12px;'>Upload a file to get recommendations.</div>",
        "airflow_zone": "Normal flow",
        "normal_flow_label": "normal flow",
        "spike_label": "SPIKE!",
        "rec_healthy": "<div style='line-height: 145%; color: #e2e2e4; font-size: 13px;'>✅ <b>Cooling system is operating normally.</b><br><br>• Acoustic profile is flat, healthy aerodynamic air-flow dominates.<br>• No current maintenance needed. Planned dust cleaning once in 6 months is recommended.</div>",
        "rec_anomaly_low": "<div style='line-height: 145%; color: #e2e2e4; font-size: 13px;'>⚠️ <b>MAINTENANCE RECOMMENDED:</b><br><br>The characteristic peak around <b>{freq:.0f} Hz</b> points to a <b>low-frequency rumble/beat</b>.<br><br>• <b>Most likely cause:</b> rotor micro-play, wear of sleeve bearing, or rotor unbalance.<br>• <b>Recommendation:</b> Disassemble the fan, clean the axle from dust, lubricate with high-viscosity silicone or specialty synthetic lubricant. If unresolved, replace the fan.</div>",
        "rec_anomaly_high": "<div style='line-height: 145%; color: #e2e2e4; font-size: 13px;'>⚠️ <b>MAINTENANCE RECOMMENDED:</b><br><br>The high-frequency peak around <b>{freq:.0f} Hz</b> points to <b>whistling/grinding/friction</b>.<br><br>• <b>Most likely cause:</b> fan blades touching the plastic shroud or accumulated dust pad. Severe wear of dry ball bearing is also possible.<br>• <b>Recommendation:</b> Inspect the fan for scratches on blades. Check blade shape and shroud fitment. Remove dust pad from heatsink fins.</div>",
        "drop_sub_text": "Drag and drop file here\nor click to browse",
        "clean_list": "List is clean.",
        "clean_res": "Spectrum is clean. No obvious resonances found.",
        "clean_res_flow": "Spectrum is clean of high-frequency peaks.\nFlow harmonics found:\n",
        "anomalous_header": "WARNING! Tonal defects detected:\n\n  Frequency  | Amplitude | Relative Peak (Prom)\n-------------|-----------|---------------------\n",
        "err_load_base": "Baseline Loading Error",
        "err_load_test": "Test File Loading Error",
        "loaded_lbl": "Loaded",
        "hz_lbl": "Hz",
        "sec_lbl": "s"
    }
}


class AudioPlayer:
    """
    Аудио-плеер на базе QMediaPlayer для 100% надежного воспроизведения звука
    на любых аудиокартах Windows без конфликтов с PortAudio/sounddevice.
    Использует конвертацию в 16-битный PCM WAV для обхода любых ограничений DirectShow.
    """
    def __init__(self):
        self.player = QMediaPlayer()
        self.samples = None
        self.sr = None
        self.temp_file_path = None

    def load_audio(self, samples, sr):
        """Сохраняет PCM-данные во временный int16 WAV-файл и загружает его в QMediaPlayer."""
        self.stop()
        self.samples = samples
        self.sr = sr
        
        try:
            self._cleanup_temp_file()
            
            # Генерируем уникальный временный путь во временной директории ОС
            temp_dir = tempfile.gettempdir()
            self.temp_file_path = os.path.join(temp_dir, f"analyzer_playback_{os.getpid()}.wav")
            
            # Преобразуем сэмплы в 16-битный PCM (int16) для 100% стабильности в DirectShow/QMediaPlayer
            max_val = np.max(np.abs(samples))
            if max_val > 0:
                normalized = samples / max_val
            else:
                normalized = samples
            int16_samples = (normalized * 32767.0).astype(np.int16)
            
            # Записываем сэмплы в WAV
            wavfile.write(self.temp_file_path, sr, int16_samples)
            
            # Загружаем в QMediaPlayer
            url = QUrl.fromLocalFile(self.temp_file_path)
            content = QMediaContent(url)
            self.player.setMedia(content)
            
        except Exception as e:
            print(f"Error creating temp WAV file for QMediaPlayer: {e}")

    def start(self):
        """Запуск воспроизведения."""
        if self.temp_file_path and os.path.exists(self.temp_file_path):
            self.player.play()

    def pause(self):
        """Пауза."""
        self.player.pause()

    def stop(self):
        """Остановка и сброс на начало."""
        self.player.stop()

    def set_position(self, seconds):
        """Перемотка на указанную секунду."""
        ms = int(seconds * 1000.0)
        self.player.setPosition(ms)

    @property
    def is_playing(self):
        """Возвращает статус воспроизведения."""
        return self.player.state() == QMediaPlayer.PlayingState

    @property
    def current_frame(self):
        """Возвращает текущий индекс сэмпла."""
        if self.sr is not None:
            ms = self.player.position()
            return int((ms / 1000.0) * self.sr)
        return 0

    def _cleanup_temp_file(self):
        """Удаляет временный WAV-файл."""
        if self.temp_file_path and os.path.exists(self.temp_file_path):
            try:
                self.player.setMedia(QMediaContent())  # Освобождаем файл
                os.remove(self.temp_file_path)
            except Exception:
                pass
            self.temp_file_path = None

    def __del__(self):
        self._cleanup_temp_file()


class FileDropWidget(QFrame):
    """
    Кастомный интерактивный виджет для Drag-and-Drop загрузки файлов.
    Поддерживает визуальный отклик при наведении и перетаскивании.
    """
    fileDropped = QtCore.pyqtSignal(str)

    def __init__(self, title, accent_color, lang, parent=None):
        super().__init__(parent)
        self.title = title
        self.accent_color = accent_color
        self.lang = lang
        self.setAcceptDrops(True)
        self.setMinimumHeight(100)
        self.setObjectName("DropWidget")
        
        self.init_ui()
        self.set_hover_state(False)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        self.icon_label = QLabel("📥", self)
        self.icon_label.setStyleSheet("font-size: 24px;")
        self.icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.icon_label)
        
        self.text_label = QLabel(self.title, self)
        self.text_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        self.text_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.text_label)
        
        self.sub_label = QLabel(TRANSLATIONS[self.lang]["drop_sub_text"], self)
        self.sub_label.setStyleSheet("color: #888888; font-size: 11px;")
        self.sub_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.sub_label)

    def set_hover_state(self, is_hover):
        """Изменение цвета границ при перетаскивании над виджетом для лучшего UX."""
        if is_hover:
            border_style = f"2px dashed {self.accent_color}"
            bg_color = "#252525"
        else:
            border_style = "2px dashed #3a3a3a"
            bg_color = "#1e1e1e"
            
        self.setStyleSheet(f"""
            #DropWidget {{
                background-color: {bg_color};
                border: {border_style};
                border-radius: 8px;
            }}
        """)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.set_hover_state(True)

    def dragLeaveEvent(self, event):
        self.set_hover_state(False)

    def dropEvent(self, event):
        self.set_hover_state(False)
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if os.path.isfile(file_path):
                self.fileDropped.emit(file_path)
                break

    def mousePressEvent(self, event):
        """Клик открывает системный диалог выбора файлов в качестве альтернативы Drag-and-Drop."""
        if event.button() == Qt.LeftButton:
            t = TRANSLATIONS[self.lang]
            file_path, _ = QFileDialog.getOpenFileName(
                self, f"{t['loaded_lbl']} {self.title}", "",
                "Audio/Video files (*.wav *.mp3 *.ogg *.m4a *.mp4 *.mov);;All files (*.*)"
            )
            if file_path:
                self.fileDropped.emit(file_path)


class LegionAnalyzerApp(QMainWindow):
    """
    Главное окно приложения Legion Fan Acoustic Analyzer.
    """
    def __init__(self):
        super().__init__()
        # Присваиваем глобально выбранный язык
        self.lang = SELECTED_LANG
        
        self.setWindowTitle(TRANSLATIONS[self.lang]["title"])
        self.setMinimumSize(1200, 750)
        
        # Переменные для хранения аудиоданных
        self.baseline_samples = None
        self.baseline_sr = None
        self.baseline_path = None
        
        self.test_samples = None
        self.test_sr = None
        self.test_path = None
        
        # Вычисленные характеристики (FFT, Spectrogram)
        self.baseline_fft_db = None
        self.baseline_fft_freqs = None
        
        self.test_fft_db = None
        self.test_fft_freqs = None
        self.test_spec_db = None
        self.test_spec_times = None
        self.test_spec_freqs = None
        
        # Инстанс плеера и таймер обновления таймлайна
        self.player = AudioPlayer()
        self.ui_timer = QTimer()
        self.ui_timer.setInterval(30)  # ~33 FPS для плавной отрисовки бегущей линии
        self.ui_timer.timeout.connect(self.update_playback_ui)
        
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        t = TRANSLATIONS[self.lang]
        
        # Главный контейнер
        main_widget = QWidget(self)
        self.setCentralWidget(main_widget)
        
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)
        
        # Сплиттер делит экран на графики (слева) и панель управления/диагностики (справа)
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # ------------------- ЛЕВАЯ ПАНЕЛЬ (ГРАФИКИ И ТАЙМЛАЙН) -------------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)
        
        # 1. Верхний график: Спектрограмма (Spectrogram)
        self.spec_widget = pg.PlotWidget(title=t["spec_title"])
        self.spec_widget.setLabel('left', 'Частота' if self.lang == "RU" else "Frequency", units='Гц' if self.lang == "RU" else "Hz")
        self.spec_widget.setLabel('bottom', 'Время' if self.lang == "RU" else "Time", units='сек' if self.lang == "RU" else "s")
        self.spec_widget.showGrid(x=True, y=True, alpha=0.15)
        left_layout.addWidget(self.spec_widget)
        
        # Элемент спектрограммы в PyQtGraph
        self.spec_image = pg.ImageItem()
        self.spec_widget.addItem(self.spec_image)
        
        # Настройка кастомной палитры "Legion Inferno"
        pos = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
        color = np.array([
            [12, 12, 12, 255],     # Фон глубокий
            [90, 10, 50, 255],     # Темный пурпур
            [216, 27, 96, 255],    # Яркий Legion Pink
            [255, 112, 67, 255],   # Насыщенный оранжевый
            [255, 238, 88, 255]    # Яркий желтый (пики интенсивности)
        ], dtype=np.ubyte)
        cmap = pg.ColorMap(pos, color)
        self.spec_lut = cmap.getLookupTable(0.0, 1.0, 256)
        self.spec_image.setLookupTable(self.spec_lut)
        
        # Вертикальная бегущая линия воспроизведения на спектрограмме
        self.timeline_line = pg.InfiniteLine(
            angle=90, movable=True, 
            pen=pg.mkPen('#ff2a5f', width=2, style=Qt.DashLine)
        )
        self.spec_widget.addItem(self.timeline_line)
        self.timeline_line.sigDragged.connect(self.on_timeline_line_dragged)
        
        # 2. Нижний график: АЧХ / FFT
        self.fft_widget = pg.PlotWidget(title=t["fft_title"])
        self.fft_widget.setLabel('left', 'Интенсивность' if self.lang == "RU" else "Intensity", units='дБ' if self.lang == "RU" else "dB")
        self.fft_widget.setLabel('bottom', 'Частота' if self.lang == "RU" else "Frequency", units='Гц' if self.lang == "RU" else "Hz")
        self.fft_widget.showGrid(x=True, y=True, alpha=0.15)
        left_layout.addWidget(self.fft_widget)
        
        # Подсветка диапазонов
        # Зеленая полупрозрачная зона для Broadband Airflow (100 - 800 Гц)
        self.airflow_region = pg.LinearRegionItem(
            [100, 800], movable=False, 
            brush=(0, 230, 118, 12), pen=pg.mkPen(0, 230, 118, 30)
        )
        self.fft_widget.addItem(self.airflow_region)
        
        # Красная полупрозрачная зона для Tonal Anomalies (1000 - 5000 Гц)
        self.anomaly_region = pg.LinearRegionItem(
            [1000, 5000], movable=False, 
            brush=(255, 45, 85, 12), pen=pg.mkPen(255, 45, 85, 30)
        )
        self.fft_widget.addItem(self.anomaly_region)
        
        # Кривые графиков FFT
        # Baseline - полупрозрачный синий график
        self.baseline_curve = pg.PlotDataItem(
            pen=pg.mkPen((0, 172, 237, 160), width=2),
            brush=pg.mkBrush(0, 172, 237, 25),
            fillLevel=-100
        )
        self.fft_widget.addItem(self.baseline_curve)
        
        # Test - яркий оранжевый/красный график
        self.test_curve = pg.PlotDataItem(
            pen=pg.mkPen((255, 112, 67), width=2.5),
            brush=pg.mkBrush(255, 112, 67, 15),
            fillLevel=-100
        )
        self.fft_widget.addItem(self.test_curve)
        
        # Элемент для отображения точек аномалий (красные маркеры)
        self.peaks_scatter = pg.ScatterPlotItem(
            size=12, pen=pg.mkPen('#ff2a5f', width=1.5), 
            brush=pg.mkBrush('#ff1744'), symbol='o'
        )
        self.fft_widget.addItem(self.peaks_scatter)
        
        # Вертикальная бегущая линия воспроизведения на нижнем графике АЧХ (масштабируется по частоте)
        self.fft_timeline_line = pg.InfiniteLine(
            angle=90, movable=False, 
            pen=pg.mkPen('#ff2a5f', width=1.5, style=Qt.DashLine)
        )
        self.fft_widget.addItem(self.fft_timeline_line)
        
        # 3. Панель управления плеером под графиками
        player_control_widget = QWidget()
        player_control_layout = QHBoxLayout(player_control_widget)
        player_control_layout.setContentsMargins(5, 5, 5, 5)
        
        self.play_button = QPushButton(t["play"])
        self.play_button.setFixedWidth(150)
        self.play_button.clicked.connect(self.toggle_playback)
        player_control_layout.addWidget(self.play_button)
        
        self.stop_button = QPushButton(t["stop"])
        self.stop_button.setFixedWidth(100)
        self.stop_button.clicked.connect(self.stop_playback)
        player_control_layout.addWidget(self.stop_button)
        
        # Выбор трека для прослушивания (Baseline или Test)
        self.audio_selector_group = QButtonGroup(self)
        
        self.play_test_radio = QRadioButton(t["listen_test"])
        self.play_test_radio.setChecked(True)
        self.play_test_radio.toggled.connect(self.on_playback_source_changed)
        self.audio_selector_group.addButton(self.play_test_radio)
        player_control_layout.addWidget(self.play_test_radio)
        
        self.play_baseline_radio = QRadioButton(t["listen_base"])
        self.play_baseline_radio.toggled.connect(self.on_playback_source_changed)
        self.audio_selector_group.addButton(self.play_baseline_radio)
        player_control_layout.addWidget(self.play_baseline_radio)
        
        # Ползунок таймлайна
        self.timeline_slider = QSlider(Qt.Horizontal)
        self.timeline_slider.setRange(0, 1000)  # Разрешение 1/1000 от длины трека
        self.timeline_slider.sliderMoved.connect(self.on_slider_moved)
        player_control_layout.addWidget(self.timeline_slider)
        
        # Метка текущего времени
        self.time_label = QLabel(f"0.00 / 0.00 {t['sec_lbl']}")
        self.time_label.setFixedWidth(120)
        self.time_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        player_control_layout.addWidget(self.time_label)
        
        left_layout.addWidget(player_control_widget)
        
        splitter.addWidget(left_widget)
        
        # ------------------- ПРАВАЯ ПАНЕЛЬ (ЗАГРУЗЧИКИ И ДИАГНОСТИКА) -------------------
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setMinimumWidth(360)
        
        right_content = QWidget()
        right_layout = QVBoxLayout(right_content)
        right_layout.setContentsMargins(10, 0, 10, 0)
        right_layout.setSpacing(15)
        
        # Заголовок приложения
        logo_label = QLabel("LEGION FAN ANALYZER", self)
        logo_label.setStyleSheet("""
            font-size: 20px;
            font-weight: 800;
            color: #ffffff;
            letter-spacing: 2px;
            padding-bottom: 5px;
        """)
        logo_label.setAlignment(Qt.AlignCenter)
        right_layout.addWidget(logo_label)
        
        brand_line = QFrame()
        brand_line.setFrameShape(QFrame.HLine)
        brand_line.setFrameShadow(QFrame.Sunken)
        brand_line.setStyleSheet("background-color: #ff2a5f; max-height: 2px; border: none;")
        right_layout.addWidget(brand_line)
        
        # Интерактивные зоны загрузки файлов
        self.baseline_drop_widget = FileDropWidget(t["baseline_title"], "#00b0ff", self.lang, self)
        self.baseline_drop_widget.fileDropped.connect(self.load_baseline_file)
        right_layout.addWidget(self.baseline_drop_widget)
        
        self.test_drop_widget = FileDropWidget(t["test_title"], "#ff6d00", self.lang, self)
        self.test_drop_widget.fileDropped.connect(self.load_test_file)
        right_layout.addWidget(self.test_drop_widget)
        
        # Кнопка сброса эталонного графика (для очистки оверлея)
        self.clear_baseline_btn = QPushButton(t["clear_base"])
        self.clear_baseline_btn.setStyleSheet("""
            background-color: #1a1a1a; 
            border: 1px solid #333333; 
            color: #aaaaaa;
            font-size: 11px;
        """)
        self.clear_baseline_btn.clicked.connect(self.clear_baseline)
        right_layout.addWidget(self.clear_baseline_btn)
        
        # Секция Диагностики
        diag_section_title = QLabel(t["card_title"], self)
        diag_section_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #ff2a5f; margin-top: 10px;")
        right_layout.addWidget(diag_section_title)
        
        # Карточка Вердикта
        self.verdict_card = QFrame()
        self.verdict_card.setObjectName("VerdictCard")
        self.verdict_card.setFrameShape(QFrame.StyledPanel)
        self.verdict_card_layout = QVBoxLayout(self.verdict_card)
        self.verdict_card_layout.setContentsMargins(15, 15, 15, 15)
        
        self.verdict_title = QLabel(t["waiting"], self)
        self.verdict_title.setStyleSheet("font-size: 18px; font-weight: bold; letter-spacing: 1px;")
        self.verdict_title.setAlignment(Qt.AlignCenter)
        self.verdict_card_layout.addWidget(self.verdict_title)
        
        self.verdict_desc = QLabel(t["waiting_desc"], self)
        self.verdict_desc.setWordWrap(True)
        self.verdict_desc.setAlignment(Qt.AlignCenter)
        self.verdict_desc.setStyleSheet("font-size: 13px; margin-top: 8px;")
        self.verdict_card_layout.addWidget(self.verdict_desc)
        
        right_layout.addWidget(self.verdict_card)
        self.update_verdict_card("WAITING")
        
        # Секция деталей аномалий
        self.anomaly_details_label = QLabel(t["anomalous_peaks_label"], self)
        self.anomaly_details_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #ffffff; margin-top: 8px;")
        right_layout.addWidget(self.anomaly_details_label)
        
        self.anomaly_list_widget = QLabel(t["clean_list"], self)
        self.anomaly_list_widget.setWordWrap(True)
        self.anomaly_list_widget.setStyleSheet("""
            background-color: #131315; 
            border: 1px solid #2d2d30; 
            border-radius: 6px; 
            padding: 12px; 
            color: #dcdcdc;
            font-family: Consolas, monospace;
            font-size: 12px;
        """)
        right_layout.addWidget(self.anomaly_list_widget)
        
        # Рекомендации
        self.rec_title = QLabel(t["rec_label"], self)
        self.rec_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #ffffff; margin-top: 8px;")
        right_layout.addWidget(self.rec_title)
        
        self.rec_text_widget = QLabel(t["rec_desc_waiting"], self)
        self.rec_text_widget.setWordWrap(True)
        self.rec_text_widget.setStyleSheet("""
            background-color: #131315; 
            border: 1px solid #2d2d30; 
            border-radius: 6px; 
            padding: 12px; 
            color: #e2e2e4;
            font-size: 13px;
        """)
        right_layout.addWidget(self.rec_text_widget)
        
        right_layout.addStretch()
        right_scroll.setWidget(right_content)
        splitter.addWidget(right_scroll)
        
        # Базовое распределение сплиттера: 70% на графики, 30% на сайдбар
        splitter.setSizes([850, 350])

    def apply_styles(self):
        """Применение премиальных стилей в Legion/Cyberpunk стиле."""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0b0b0c;
            }
            QWidget {
                font-family: 'Segoe UI', Arial, sans-serif;
                color: #e2e2e4;
            }
            QLabel {
                font-size: 12px;
            }
            QPushButton {
                background-color: #1a1a1c;
                border: 1px solid #313135;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: bold;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #2a2a2e;
                border-color: #ff2a5f;
            }
            QPushButton:pressed {
                background-color: #121214;
            }
            QSlider::groove:horizontal {
                border: 1px solid #2d2d30;
                height: 6px;
                background: #141416;
                margin: 2px 0;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #ff2a5f;
                border: 1px solid #ff2a5f;
                width: 14px;
                height: 14px;
                margin: -4px 0;
                border-radius: 7px;
            }
            QSlider::handle:horizontal:hover {
                background: #ff5782;
                border-color: #ff5782;
            }
            QRadioButton {
                font-size: 12px;
                font-weight: bold;
                spacing: 6px;
            }
            QRadioButton::indicator {
                width: 14px;
                height: 14px;
                border-radius: 7px;
                border: 1px solid #444;
                background-color: #1a1a1c;
            }
            QRadioButton::indicator:checked {
                background-color: #ff2a5f;
                border: 1px solid #ff2a5f;
            }
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)

    def update_verdict_card(self, state, msg=""):
        """Визуальное обновление карточки вердикта в зависимости от состояния здоровья кулера."""
        t = TRANSLATIONS[self.lang]
        if state == "WAITING":
            self.verdict_card.setStyleSheet("""
                #VerdictCard {
                    background-color: #141416;
                    border: 1.5px solid #2a2a2e;
                    border-radius: 8px;
                }
            """)
            self.verdict_title.setText(t["waiting"])
            self.verdict_title.setStyleSheet("font-size: 16px; font-weight: 900; color: #888888; letter-spacing: 1px;")
            self.verdict_desc.setText(t["waiting_desc"])
        elif state == "HEALTHY":
            self.verdict_card.setStyleSheet("""
                #VerdictCard {
                    background-color: rgba(0, 230, 118, 0.08);
                    border: 1.5px solid #00e676;
                    border-radius: 8px;
                }
            """)
            self.verdict_title.setText(t["healthy_title"])
            self.verdict_title.setStyleSheet("font-size: 16px; font-weight: 900; color: #00e676; letter-spacing: 1px;")
            self.verdict_desc.setText(t["healthy_desc"])
        elif state == "ANOMALY":
            self.verdict_card.setStyleSheet("""
                #VerdictCard {
                    background-color: rgba(255, 23, 68, 0.08);
                    border: 1.5px solid #ff1744;
                    border-radius: 8px;
                }
            """)
            self.verdict_title.setText(t["anomaly_title"])
            self.verdict_title.setStyleSheet("font-size: 16px; font-weight: 900; color: #ff1744; letter-spacing: 1px;")
            self.verdict_desc.setText(t["anomaly_desc"].format(msg=msg))

    # ------------------- DSP ЛОГИКА АНАЛИЗА ЗВУКА -------------------
    def analyze_audio_data(self, samples, sr, is_test=True):
        """
        Математическое ядро цифровой обработки сигналов (DSP).
        Выполняет:
        1. Расчет STFT (Short-Time Fourier Transform) для построения спектрограммы.
        2. Осреднение амплитудного спектра (Average FFT) для выявления стабильных во времени тонов.
        3. Фильтрацию огибающей спектра для удаления broadband-составляющей (воздушного потока).
        4. Поиск узкополосных спайков (Tonal Peaks) с использованием алгоритма Prominence на dB-шкале.
        """
        n_fft = 2048
        hop_length = 512
        
        # 1. Расчет комплексного спектра методом оконного преобразования Фурье
        stft = librosa.stft(samples, n_fft=n_fft, hop_length=hop_length)
        stft_db = librosa.amplitude_to_db(np.abs(stft), ref=np.max)
        
        freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
        times = librosa.frames_to_time(np.arange(stft.shape[1]), sr=sr, hop_length=hop_length)
        
        max_freq = 8000
        idx_max = np.searchsorted(freqs, max_freq)
        
        freqs_cropped = freqs[:idx_max]
        stft_db_cropped = stft_db[:idx_max, :]
        
        # 2. Вычисление усредненной по времени АЧХ (FFT)
        amplitude_avg = np.mean(np.abs(stft[:idx_max, :]), axis=1)
        ref_val = np.max(amplitude_avg) if np.max(amplitude_avg) > 0 else 1.0
        fft_db = 20 * np.log10(amplitude_avg / ref_val + 1e-8)
        
        if is_test:
            self.test_fft_db = fft_db
            self.test_fft_freqs = freqs_cropped
            self.test_spec_db = stft_db_cropped
            self.test_spec_times = times
            self.test_spec_freqs = freqs_cropped
            
            # --- Запуск Алгоритма Выделения Тональных Аномалий (Anomaly Detection Engine) ---
            bin_resolution = sr / n_fft
            min_dist_bins = max(3, int(120 / bin_resolution))
            peaks, properties = find_peaks(fft_db, prominence=7.5, distance=min_dist_bins)
            
            anomalous_peaks = []
            normal_peaks = []
            
            for i, p in enumerate(peaks):
                f = freqs_cropped[p]
                db_val = fft_db[p]
                prom = properties['prominences'][i]
                
                # Если пик в зоне 1000 - 5000 Гц, классифицируем как механическую аномалию
                if 1000 <= f <= 5000:
                    anomalous_peaks.append((f, db_val, prom))
                elif 100 <= f <= 800:
                    normal_peaks.append((f, db_val, prom))
            
            self.display_diagnostics(anomalous_peaks, normal_peaks)
        else:
            self.baseline_fft_db = fft_db
            self.baseline_fft_freqs = freqs_cropped

    def display_diagnostics(self, anomalous_peaks, normal_peaks):
        """Формирование вердикта, заполнение списка аномалий и генерация рекомендаций."""
        t = TRANSLATIONS[self.lang]
        if not anomalous_peaks:
            self.update_verdict_card("HEALTHY")
            
            # Отображаем список нормальных вентиляторных частот
            if normal_peaks:
                normal_lines = []
                for f, db_val, prom in sorted(normal_peaks, key=lambda x: x[0]):
                    normal_lines.append(f"  {f:7.1f} {t['hz_lbl']}  |  {db_val:5.1f} dB  ({t['normal_flow_label']})")
                self.anomaly_list_widget.setText(
                    t["clean_res_flow"] + "\n".join(normal_lines)
                )
            else:
                self.anomaly_list_widget.setText(t["clean_res"])
                
            self.rec_text_widget.setText(t["rec_healthy"])
            # Очищаем маркеры аномалий на графике
            self.peaks_scatter.setData(x=[], y=[])
        else:
            # Сортируем аномалии по степени выраженности (проминенсу)
            anomalous_peaks = sorted(anomalous_peaks, key=lambda x: x[2], reverse=True)
            primary_anomaly = anomalous_peaks[0]
            
            freq_label = t["hz_lbl"]
            msg = f"{t['spike_label'].lower()} {primary_anomaly[0]:.0f} {freq_label}"
            self.update_verdict_card("ANOMALY", msg)
            
            # Выводим подробный список аномалий в лог
            list_text = t["anomalous_header"]
            
            peak_xs = []
            peak_ys = []
            
            for f, db_val, prom in anomalous_peaks:
                list_text += f"  {f:7.1f} {freq_label}  |  {db_val:5.1f} dB  |  +{prom:4.1f} dB ({t['spike_label']})\n"
                peak_xs.append(f)
                peak_ys.append(db_val)
                
            self.anomaly_list_widget.setText(list_text)
            
            # Подсвечиваем аномалии красными точками на нижнем графике АЧХ
            self.peaks_scatter.setData(x=peak_xs, y=peak_ys)
            
            # Интеллектуальный генератор рекомендаций на базе физики звука
            highest_prom_freq = primary_anomaly[0]
            
            if 1000 <= highest_prom_freq < 2500:
                rec_text = t["rec_anomaly_low"].format(freq=highest_prom_freq)
            else:
                rec_text = t["rec_anomaly_high"].format(freq=highest_prom_freq)
            self.rec_text_widget.setText(rec_text)

    # ------------------- ОБРАБОТЧИКИ ЗАГРУЗКИ ФАЙЛОВ -------------------
    def load_audio_file_robustly(self, file_path):
        """
        Универсальный загрузчик медиафайлов.
        Обеспечивает поддержку любых контейнеров (.wav, .mp3, .ogg, .m4a, .mp4, .mov)
        путем декодирования через pydub/ffmpeg с надежными фоллбеками.
        """
        ext = os.path.splitext(file_path)[1].lower()
        t = TRANSLATIONS[self.lang]
        
        # 1. Попытка загрузки через pydub (требуется ffmpeg в системе)
        try:
            audio = AudioSegment.from_file(file_path)
            # Приводим к моно для упрощения DSP-алгоритмов
            audio = audio.set_channels(1)
            sr = audio.frame_rate
            
            # Конвертируем бинарные сэмплы в float32 массив
            raw_data = audio.get_array_of_samples()
            samples = np.array(raw_data, dtype=np.float32)
            
            # Нормализация амплитуды к шкале [-1.0, 1.0] в соответствии с разрядностью
            if audio.sample_width == 2:
                samples /= 32768.0
            elif audio.sample_width == 4:
                samples /= 2147483648.0
            elif audio.sample_width == 1:
                samples = (samples - 128.0) / 128.0
                
            return samples, sr
            
        except Exception as pydub_err:
            # 2. Если pydub упал (например, нет ffmpeg), но файл - WAV, пытаемся прочитать его
            # напрямую штатными библиотеками scipy
            if ext == '.wav':
                try:
                    import scipy.io.wavfile as wavfile
                    sr, data = wavfile.read(file_path)
                    
                    if data.dtype == np.int16:
                        samples = data.astype(np.float32) / 32768.0
                    elif data.dtype == np.int32:
                        samples = data.astype(np.float32) / 2147483648.0
                    elif data.dtype == np.uint8:
                        samples = (data.astype(np.float32) - 128.0) / 128.0
                    else:
                        samples = data.astype(np.float32)
                    
                    # Если стерео - усредняем каналы в моно
                    if len(samples.shape) > 1:
                        samples = np.mean(samples, axis=1)
                        
                    return samples, sr
                except Exception as wav_err:
                    raise RuntimeError(
                        f"Не удалось декодировать WAV напрямую: {wav_err}\n"
                        "Убедитесь, что файл не поврежден и сохранен в PCM-формате."
                    )
            else:
                # Информативная ошибка о нехватке ffmpeg для сжатых контейнеров
                raise RuntimeError(
                    f"Ошибка декодирования '{os.path.basename(file_path)}':\n\n{pydub_err}\n\n"
                    "Для чтения форматов MP3, M4A, MP4, MOV системе необходим установленный пакет FFmpeg.\n"
                    "Инструкция по установке:\n"
                    "1. Скачайте сборку ffmpeg (например, с gyan.dev/ffmpeg/builds/)\n"
                    "2. Распакуйте и добавьте путь к папке 'bin' в системную переменную PATH.\n"
                    "3. Перезапустите приложение."
                )

    def load_baseline_file(self, file_path):
        """Загрузка эталонного (чистого) аудиофайла для наложения спектра."""
        t = TRANSLATIONS[self.lang]
        try:
            samples, sr = self.load_audio_file_robustly(file_path)
            self.baseline_samples = samples
            self.baseline_sr = sr
            self.baseline_path = file_path
            
            # Расчет FFT
            self.analyze_audio_data(samples, sr, is_test=False)
            
            # Визуальное отображение
            self.baseline_curve.setData(x=self.baseline_fft_freqs, y=self.baseline_fft_db)
            self.baseline_drop_widget.sub_label.setText(
                f"{t['loaded_lbl']}: {os.path.basename(file_path)}\n"
                f"{sr} {t['hz_lbl']} | {(len(samples)/sr):.1f} {t['sec_lbl']}"
            )
            
            # Если плеер пустой, инициализируем его этой дорожкой
            if self.test_samples is None:
                self.player.load_audio(self.baseline_samples, self.baseline_sr)
                self.update_time_label(0, len(self.baseline_samples)/self.baseline_sr)
                self.play_baseline_radio.setChecked(True)
                
            # Перемасштабируем график АЧХ под новые данные
            self.fft_widget.autoRange()
            
        except Exception as e:
            QMessageBox.critical(self, t["err_load_base"], str(e))

    def load_test_file(self, file_path):
        """Загрузка тестируемого аудиофайла, отрисовка спектрограммы, FFT и диагностика."""
        t = TRANSLATIONS[self.lang]
        try:
            samples, sr = self.load_audio_file_robustly(file_path)
            self.test_samples = samples
            self.test_sr = sr
            self.test_path = file_path
            
            # Расчет спектрограммы и FFT с обнаружением аномалий
            self.analyze_audio_data(samples, sr, is_test=True)
            
            # 1. Отрисовка спектрограммы
            self.spec_image.setImage(self.test_spec_db.T)
            
            duration = len(samples) / sr
            rect = QRectF(0, 0, duration, self.test_spec_freqs[-1])
            self.spec_image.setRect(rect)
            
            # Корректируем границы осей верхнего графика
            self.spec_widget.setXRange(0, duration)
            self.spec_widget.setYRange(0, self.test_spec_freqs[-1])
            self.spec_widget.setLimits(xMin=0, xMax=duration, yMin=0, yMax=self.test_spec_freqs[-1])
            
            # Инициализируем линию воспроизведения на обоих графиках
            self.update_timeline_cursor(0)
            
            # 2. Отрисовка FFT кривой
            self.test_curve.setData(x=self.test_fft_freqs, y=self.test_fft_db)
            
            # Корректируем границы осей нижнего графика
            self.fft_widget.setXRange(0, self.test_fft_freqs[-1])
            self.fft_widget.autoRange()
            
            # Обновление UI загрузчика
            self.test_drop_widget.sub_label.setText(
                f"{t['loaded_lbl']}: {os.path.basename(file_path)}\n"
                f"{sr} {t['hz_lbl']} | {duration:.1f} {t['sec_lbl']}"
            )
            
            # Инициализация плеера
            self.play_test_radio.setChecked(True)
            self.player.load_audio(self.test_samples, self.test_sr)
            self.update_time_label(0, duration)
            
        except Exception as e:
            QMessageBox.critical(self, t["err_load_test"], str(e))

    def clear_baseline(self):
        """Очистка эталонных данных с графика и памяти."""
        t = TRANSLATIONS[self.lang]
        self.baseline_samples = None
        self.baseline_sr = None
        self.baseline_path = None
        self.baseline_fft_db = None
        self.baseline_fft_freqs = None
        
        self.baseline_curve.setData(x=[], y=[])
        self.baseline_drop_widget.sub_label.setText(t["drop_sub_text"])
        self.play_test_radio.setChecked(True)

    # ------------------- УПРАВЛЕНИЕ ВОСПРОИЗВЕДЕНИЕМ (PLAYER) -------------------
    def toggle_playback(self):
        """Переключение состояния проигрывания (Play / Pause)."""
        t = TRANSLATIONS[self.lang]
        if self.player.samples is None:
            return
            
        if self.player.is_playing:
            self.player.pause()
            self.ui_timer.stop()
            self.play_button.setText(t["play"])
        else:
            # Убеждаемся, что текущая позиция синхронизирована
            curr_sec = self.timeline_line.value()
            self.player.set_position(curr_sec)
            
            self.player.start()
            self.ui_timer.start()
            self.play_button.setText(t["pause"])

    def stop_playback(self):
        """Остановка воспроизведения и сброс позиций."""
        t = TRANSLATIONS[self.lang]
        self.player.stop()
        self.ui_timer.stop()
        self.play_button.setText(t["play"])
        
        # Сброс ползунков
        self.timeline_slider.setValue(0)
        self.update_timeline_cursor(0)
        self.update_time_label(0)

    def on_playback_source_changed(self):
        """Переключение аудиопотока в плеере при выборе радиокнопки."""
        self.stop_playback()
        
        if self.play_test_radio.isChecked() and self.test_samples is not None:
            self.player.load_audio(self.test_samples, self.test_sr)
            duration = len(self.test_samples) / self.test_sr
            self.update_time_label(0, duration)
        elif self.play_baseline_radio.isChecked() and self.baseline_samples is not None:
            self.player.load_audio(self.baseline_samples, self.baseline_sr)
            duration = len(self.baseline_samples) / self.baseline_sr
            self.update_time_label(0, duration)

    def update_timeline_cursor(self, current_sec):
        """Синхронно позиционирует бегущую линию воспроизведения на верхнем и нижнем графиках."""
        self.timeline_line.setValue(current_sec)
        
        # Пересчитываем положение линии на нижнем графике АЧХ (масштабируем время в частоту)
        if self.test_fft_freqs is not None and len(self.test_fft_freqs) > 0:
            duration = 1.0
            if self.player.samples is not None and self.player.sr is not None:
                duration = len(self.player.samples) / self.player.sr
            elif self.test_samples is not None:
                duration = len(self.test_samples) / self.test_sr
                
            max_freq = self.test_fft_freqs[-1]
            fft_line_pos = (current_sec / duration) * max_freq
            self.fft_timeline_line.setValue(fft_line_pos)
        else:
            self.fft_timeline_line.setValue(0)

    def on_slider_moved(self, value):
        """Синхронизация при ручном перетаскивании нижнего ползунка."""
        if self.player.samples is None:
            return
        
        duration = len(self.player.samples) / self.player.sr
        target_sec = (value / 1000.0) * duration
        
        # Перематываем плеер и линии на графиках
        self.player.set_position(target_sec)
        self.update_timeline_cursor(target_sec)
        self.update_time_label(target_sec, duration)

    def on_timeline_line_dragged(self, line):
        """Синхронизация при перетаскивании вертикальной линии прямо на спектрограмме."""
        if self.player.samples is None:
            return
            
        duration = len(self.player.samples) / self.player.sr
        target_sec = line.value()
        
        # Ограничиваем рамками трека
        target_sec = max(0.0, min(target_sec, duration))
        
        # Перематываем плеер, нижний слайдер и обновляем линии
        self.player.set_position(target_sec)
        self.update_timeline_cursor(target_sec)
        self.timeline_slider.setValue(int((target_sec / duration) * 1000.0))
        self.update_time_label(target_sec, duration)

    def update_playback_ui(self):
        """Периодическое обновление интерфейса (таймер)."""
        if self.player.samples is None or self.player.sr is None:
            self.ui_timer.stop()
            return
            
        # Проверяем, не завершилось ли проигрывание
        if not self.player.is_playing:
            self.stop_playback()
            return
            
        duration = len(self.player.samples) / self.player.sr
        current_sec = self.player.current_frame / self.player.sr
        
        # Обновляем линии, ползунок и метку времени
        self.update_timeline_cursor(current_sec)
        self.timeline_slider.setValue(int((current_sec / duration) * 1000.0))
        self.update_time_label(current_sec, duration)

    def update_time_label(self, current, duration=None):
        """Обновление текстового табло времени."""
        t = TRANSLATIONS[self.lang]
        if duration is None:
            if self.player.samples is not None and self.player.sr is not None:
                duration = len(self.player.samples) / self.player.sr
            else:
                duration = 0.0
        self.time_label.setText(f"{current:.2f} / {duration:.2f} {t['sec_lbl']}")

    def closeEvent(self, event):
        """Освобождение аудиопотоков перед закрытием приложения."""
        self.player.stop()
        self.player._cleanup_temp_file()
        event.accept()


if __name__ == "__main__":
    # Настройки PyQtGraph для темной темы и плавной отрисовки
    pg.setConfigOption('background', '#121212')
    pg.setConfigOption('foreground', '#dcdcdc')
    pg.setConfigOptions(antialias=True)
    
    # Установка темной палитры на уровне ОС (для диалоговых окон)
    app.setStyle("Fusion")
    dark_palette = QtGui.QPalette()
    dark_palette.setColor(QtGui.QPalette.Window, QtGui.QColor("#121212"))
    dark_palette.setColor(QtGui.QPalette.WindowText, QtGui.QColor("#ffffff"))
    dark_palette.setColor(QtGui.QPalette.Base, QtGui.QColor("#1e1e1e"))
    dark_palette.setColor(QtGui.QPalette.AlternateBase, QtGui.QColor("#121212"))
    dark_palette.setColor(QtGui.QPalette.ToolTipBase, QtGui.QColor("#ffffff"))
    dark_palette.setColor(QtGui.QPalette.ToolTipText, QtGui.QColor("#ffffff"))
    dark_palette.setColor(QtGui.QPalette.Text, QtGui.QColor("#ffffff"))
    dark_palette.setColor(QtGui.QPalette.Button, QtGui.QColor("#212121"))
    dark_palette.setColor(QtGui.QPalette.ButtonText, QtGui.QColor("#ffffff"))
    dark_palette.setColor(QtGui.QPalette.BrightText, QtGui.QColor("#ff2a5f"))
    dark_palette.setColor(QtGui.QPalette.Link, QtGui.QColor("#ff2a5f"))
    dark_palette.setColor(QtGui.QPalette.Highlight, QtGui.QColor("#ff2a5f"))
    dark_palette.setColor(QtGui.QPalette.HighlightedText, QtGui.QColor("#ffffff"))
    app.setPalette(dark_palette)
    
    analyzer = LegionAnalyzerApp()
    analyzer.show()
    sys.exit(app.exec_())
