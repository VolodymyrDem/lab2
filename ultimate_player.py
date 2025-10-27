import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QSlider, QLabel, 
                             QFileDialog, QFrame, QLineEdit, QMessageBox, 
                             QStatusBar, QStyle, QMenu, QMenuBar, QToolBar,
                             QSizePolicy, QSpinBox)
from PyQt6.QtCore import Qt, QTimer, QSize, QSettings
from PyQt6.QtGui import QFont, QAction, QKeySequence, QIcon
import vlc
from datetime import timedelta
import json


class UltimateMediaPlayer(QMainWindow):
    
    def __init__(self):
        super().__init__()
        self.current_file = None
        self.is_seeking = False
        self.playlist = []
        self.current_index = -1
        
        # Налаштування
        self.settings = QSettings('PremiumPlayer', 'Ultimate')
        
        # VLC з оптимальними налаштуваннями
        vlc_args = [
            '--no-xlib',
            '--quiet',
            '--avcodec-hw=any',
            '--file-caching=1000',
            '--network-caching=3000',
            '--live-caching=1000',
            '--clock-jitter=0',
            '--clock-synchro=0',
            '--audio-time-stretch',
            '--no-video-title-show',
            '--no-osd',
            '--no-stats',
        ]
        
        self.instance = vlc.Instance(vlc_args)
        self.player = self.instance.media_player_new()
        
        # Налаштування подій VLC
        self.event_manager = self.player.event_manager()
        self.event_manager.event_attach(vlc.EventType.MediaPlayerEndReached, self.on_end_reached)
        self.event_manager.event_attach(vlc.EventType.MediaPlayerPlaying, self.on_playing)
        self.event_manager.event_attach(vlc.EventType.MediaPlayerPaused, self.on_paused)
        
        self.init_ui()
        self.restore_settings()
        
        # Таймер для оновлення UI
        self.timer = QTimer()
        self.timer.setInterval(50)  # 20 FPS для плавності
        self.timer.timeout.connect(self.update_ui)
        self.timer.start()
        
    def init_ui(self):
        self.setWindowTitle("Ultimate Media Player Pro")
        self.setGeometry(100, 100, 1280, 720)
        
        
        # Центральний віджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Відео віджет
        self.video_frame = QFrame()
        self.video_frame.setStyleSheet("background-color: #000000;")
        self.video_frame.setMinimumSize(800, 450)
        self.video_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # Встановлення вікна для відео
        if sys.platform == "win32":
            self.player.set_hwnd(int(self.video_frame.winId()))
        elif sys.platform == "darwin":
            self.player.set_nsobject(int(self.video_frame.winId()))
        else:
            self.player.set_xwindow(int(self.video_frame.winId()))
            
        main_layout.addWidget(self.video_frame, 1)
        
        # Панель управління
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel)
        
        # Статус бар
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.setStyleSheet("""
            QStatusBar {
                background-color: #1a1a1a;
                color: #ffffff;
                border-top: 1px solid #333333;
                padding: 3px;
            }
        """)
        
        # Інформаційні лейбли в статус барі
        self.info_label = QLabel("Готовий до роботи")
        self.status_bar.addWidget(self.info_label)
        
        self.fps_label = QLabel("")
        self.status_bar.addPermanentWidget(self.fps_label)
        
    def setup_modern_theme(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1a1a1a;
            }
            QWidget {
                background-color: #252525;
                color: #e0e0e0;
                font-family: 'Segoe UI', 'San Francisco', Arial;
                font-size: 9.5pt;
            }
            QMenuBar {
                background-color: #1a1a1a;
                color: #e0e0e0;
                border-bottom: 1px solid #333333;
                padding: 3px;
            }
            QMenuBar::item {
                background-color: transparent;
                padding: 5px 10px;
            }
            QMenuBar::item:selected {
                background-color: #0078d4;
            }
            QMenu {
                background-color: #252525;
                border: 1px solid #333333;
            }
            QMenu::item:selected {
                background-color: #0078d4;
            }
            QPushButton {
                background-color: #353535;
                border: 1px solid #404040;
                border-radius: 6px;
                padding: 10px 18px;
                color: #e0e0e0;
                min-width: 85px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #404040;
                border: 1px solid #505050;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
            QPushButton:disabled {
                background-color: #2a2a2a;
                color: #666666;
            }
            QSlider::groove:horizontal {
                border: none;
                height: 6px;
                background: #353535;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #0078d4;
                border: none;
                width: 14px;
                height: 14px;
                margin: -4px 0;
                border-radius: 7px;
            }
            QSlider::handle:horizontal:hover {
                background: #1084d8;
                width: 16px;
                height: 16px;
                margin: -5px 0;
                border-radius: 8px;
            }
            QSlider::sub-page:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0078d4, stop:1 #00a0e9);
                border-radius: 3px;
            }
            QLineEdit {
                background-color: #353535;
                border: 1px solid #404040;
                border-radius: 4px;
                padding: 6px 10px;
                color: #e0e0e0;
            }
            QLineEdit:focus {
                border: 1px solid #0078d4;
            }
            QLabel {
                color: #e0e0e0;
                background-color: transparent;
            }
            QSpinBox {
                background-color: #353535;
                border: 1px solid #404040;
                border-radius: 4px;
                padding: 4px;
                color: #e0e0e0;
            }
        """)
        
    def create_control_panel(self):
        panel = QFrame()
        panel.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2a2a2a, stop:1 #252525);
                border-top: 1px solid #333333;
            }
        """)
        panel.setMaximumHeight(180)
        
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(12)
        
        # URL інпут
        url_layout = QHBoxLayout()
        url_label = QLabel("🎬")
        url_label.setFont(QFont('Segoe UI Emoji', 12))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Вставте посилання на відео або оберіть файл...")
        self.url_input.returnPressed.connect(self.load_url)
        
        load_btn = QPushButton("▶ Відкрити")
        load_btn.clicked.connect(self.load_url)
        load_btn.setMaximumWidth(120)
        
        url_layout.addWidget(url_label)
        url_layout.addWidget(self.url_input, 1)
        url_layout.addWidget(load_btn)
        layout.addLayout(url_layout)
        
        # Повзунок часу з часом
        time_container = QHBoxLayout()
        time_container.setSpacing(15)
        
        self.current_time_label = QLabel("00:00")
        self.current_time_label.setFont(QFont('Consolas', 9, QFont.Weight.Bold))
        self.current_time_label.setMinimumWidth(50)
        self.current_time_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        self.time_slider = QSlider(Qt.Orientation.Horizontal)
        self.time_slider.setRange(0, 1000)
        self.time_slider.sliderPressed.connect(self.slider_pressed)
        self.time_slider.sliderReleased.connect(self.slider_released)
        self.time_slider.sliderMoved.connect(self.slider_preview)
        
        self.total_time_label = QLabel("00:00")
        self.total_time_label.setFont(QFont('Consolas', 9, QFont.Weight.Bold))
        self.total_time_label.setMinimumWidth(50)
        
        time_container.addWidget(self.current_time_label)
        time_container.addWidget(self.time_slider, 1)
        time_container.addWidget(self.total_time_label)
        layout.addLayout(time_container)
        
        # Кнопки управління
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(8)
        
        # Відкрити файл
        open_btn = QPushButton("📁")
        open_btn.setMaximumWidth(50)
        open_btn.setToolTip("Відкрити файл (Ctrl+O)")
        open_btn.clicked.connect(self.open_file)
        controls_layout.addWidget(open_btn)
        
        controls_layout.addSpacing(15)
        
        # Назад 10с
        rewind_btn = QPushButton("⏪")
        rewind_btn.setMaximumWidth(50)
        rewind_btn.setToolTip("Назад 10 секунд")
        rewind_btn.clicked.connect(lambda: self.seek_relative(-10000))
        controls_layout.addWidget(rewind_btn)
        
        # Play/Pause
        self.play_pause_btn = QPushButton("▶")
        self.play_pause_btn.setMinimumWidth(70)
        self.play_pause_btn.setMaximumWidth(80)
        self.play_pause_btn.setToolTip("Відтворити/Пауза (Пробіл)")
        self.play_pause_btn.clicked.connect(self.toggle_play_pause)
        font = self.play_pause_btn.font()
        font.setPointSize(14)
        self.play_pause_btn.setFont(font)
        controls_layout.addWidget(self.play_pause_btn)
        
        # Вперед 10с
        forward_btn = QPushButton("⏩")
        forward_btn.setMaximumWidth(50)
        forward_btn.setToolTip("Вперед 10 секунд")
        forward_btn.clicked.connect(lambda: self.seek_relative(10000))
        controls_layout.addWidget(forward_btn)
        
        controls_layout.addSpacing(15)
        
        # Стоп
        stop_btn = QPushButton("⏹")
        stop_btn.setMaximumWidth(50)
        stop_btn.setToolTip("Зупинити (S)")
        stop_btn.clicked.connect(self.stop)
        controls_layout.addWidget(stop_btn)
        
        controls_layout.addStretch()
        
        # Швидкість
        speed_label = QLabel("Швидкість:")
        self.speed_spinbox = QSpinBox()
        self.speed_spinbox.setRange(25, 400)
        self.speed_spinbox.setValue(100)
        self.speed_spinbox.setSuffix("%")
        self.speed_spinbox.setSingleStep(25)
        self.speed_spinbox.setMaximumWidth(80)
        self.speed_spinbox.valueChanged.connect(lambda v: self.set_playback_speed(v/100))
        
        controls_layout.addWidget(speed_label)
        controls_layout.addWidget(self.speed_spinbox)
        
        controls_layout.addSpacing(20)
        
        # Гучність
        vol_label = QLabel("🔊")
        vol_label.setFont(QFont('Segoe UI Emoji', 10))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        self.volume_slider.setMaximumWidth(120)
        self.volume_slider.valueChanged.connect(self.change_volume)
        
        self.volume_label = QLabel("70%")
        self.volume_label.setMinimumWidth(45)
        self.volume_label.setFont(QFont('Consolas', 9))
        
        controls_layout.addWidget(vol_label)
        controls_layout.addWidget(self.volume_slider)
        controls_layout.addWidget(self.volume_label)
        
        layout.addLayout(controls_layout)
        
        # Початкова гучність
        self.player.audio_set_volume(70)
        
        return panel
        
    def open_file(self):
        last_dir = self.settings.value('last_directory', '')
        
        file_names, _ = QFileDialog.getOpenFileNames(
            self,
            "Відкрити медіа файл(и)",
            last_dir,
            "Відео (*.mp4 *.avi *.mkv *.mov *.flv *.webm *.wmv *.m4v);;"
            "Аудіо (*.mp3 *.wav *.flac *.aac *.ogg *.m4a *.wma);;"
            "Всі файли (*.*)"
        )
        
        if file_names:
            self.playlist = file_names
            self.current_index = 0
            
            # Зберегти останню директорію
            self.settings.setValue('last_directory', str(Path(file_names[0]).parent))
            
            self.load_media(file_names[0])
            
    def load_url(self):
        url = self.url_input.text().strip()
        if url:
            self.playlist = [url]
            self.current_index = 0
            self.load_media(url)
            
    def focus_url(self):
        self.url_input.setFocus()
        self.url_input.selectAll()
        
    def load_media(self, path):
        try:
            self.current_file = path
            
            # Створення медіа об'єкту
            media = self.instance.media_new(path)
            
            # Додаткові опції для якості
            media.add_option(':avcodec-hw=any')
            media.add_option(':network-caching=1000')
            
            self.player.set_media(media)
            self.player.play()
            
            self.url_input.setText(path)
            
            # Оновлення UI
            if os.path.exists(path):
                file_name = os.path.basename(path)
                self.setWindowTitle(f"Ultimate Media Player - {file_name}")
                self.info_label.setText(f"📂 {file_name}")
                
                # Додати в останні файли
                self.add_to_recent(path)
            else:
                self.setWindowTitle("Ultimate Media Player - Потоковий контент")
                self.info_label.setText("📡 Потоковий контент")
                
        except Exception as e:
            QMessageBox.critical(self, "Помилка", f"Не вдалося завантажити медіа:\n{str(e)}")
            
    def toggle_play_pause(self):
        if not self.player.is_playing():
            if self.current_file is None:
                self.open_file()
            else:
                self.player.play()
        else:
            self.player.pause()
            
    def stop(self):
        self.player.stop()
        self.time_slider.setValue(0)
        self.current_time_label.setText("00:00")
        self.total_time_label.setText("00:00")
        
    def seek_relative(self, ms):
        current = self.player.get_time()
        if current != -1:
            length = self.player.get_length()
            new_time = max(0, min(length, current + ms))
            self.player.set_time(int(new_time))
            
    def slider_pressed(self):
        self.is_seeking = True
        
    def slider_released(self):
        if self.player.get_length() > 0:
            position = self.time_slider.value() / 1000.0
            self.player.set_position(position)
        self.is_seeking = False
        
    def slider_preview(self, value):
        if self.is_seeking:
            length = self.player.get_length()
            if length > 0:
                preview_time = (value / 1000.0) * length
                self.current_time_label.setText(self.format_time(preview_time / 1000))
                
    def change_volume(self, value):
        self.player.audio_set_volume(value)
        self.volume_label.setText(f"{value}%")
        
        # Зберегти налаштування
        self.settings.setValue('volume', value)
        
    def set_playback_speed(self, speed):
        self.player.set_rate(speed)
        self.speed_spinbox.setValue(int(speed * 100))
        
    def previous_media(self):
        if self.playlist and self.current_index > 0:
            self.current_index -= 1
            self.load_media(self.playlist[self.current_index])
            
    def next_media(self):
        if self.playlist and self.current_index < len(self.playlist) - 1:
            self.current_index += 1
            self.load_media(self.playlist[self.current_index])
            
    def on_end_reached(self, event):
        if self.playlist and self.current_index < len(self.playlist) - 1:
            # Автоматично відтворити наступне
            self.next_media()
            
    def on_playing(self, event):
        self.play_pause_btn.setText("⏸")
        
    def on_paused(self, event):
        self.play_pause_btn.setText("▶")
        
    def update_ui(self):
        if not self.is_seeking and self.player.get_length() > 0:
            # Позиція
            position = self.player.get_position()
            self.time_slider.setValue(int(position * 1000))
            
            # Час
            current = self.player.get_time()
            length = self.player.get_length()
            
            if current != -1 and length != -1:
                self.current_time_label.setText(self.format_time(current / 1000))
                self.total_time_label.setText(self.format_time(length / 1000))
                
        # FPS info
        if self.player.get_fps():
            fps = self.player.get_fps()
            self.fps_label.setText(f"📊 {fps:.1f} FPS")
        else:
            self.fps_label.setText("")
            
    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
            
    @staticmethod
    def format_time(seconds):
        if seconds is None or seconds < 0:
            return "00:00"
        td = timedelta(seconds=int(seconds))
        hours = td.seconds // 3600
        minutes = (td.seconds % 3600) // 60
        secs = td.seconds % 60
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"
        
    def add_to_recent(self, path):
        recent = self.settings.value('recent_files', [])
        if not isinstance(recent, list):
            recent = []
            
        if path in recent:
            recent.remove(path)
        recent.insert(0, path)
        recent = recent[:10]  # Зберігати тільки 10
        
        self.settings.setValue('recent_files', recent)
        
    def restore_settings(self):
        # Гучність
        volume = self.settings.value('volume', 70, type=int)
        self.volume_slider.setValue(volume)
        
        # Розмір вікна
        geometry = self.settings.value('geometry')
        if geometry:
            self.restoreGeometry(geometry)
            
    def closeEvent(self, event):
        # Зберегти налаштування
        self.settings.setValue('geometry', self.saveGeometry())
        
        # Зупинити плеєр
        self.timer.stop()
        self.player.stop()
        
        event.accept()


def main():
    # Налаштування для Windows
    if sys.platform == 'win32':
        import ctypes
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('UltimateMediaPlayer.Pro.1.0')
        except:
            pass
    
    app = QApplication(sys.argv)
    app.setApplicationName("Ultimate Media Player Pro")
    app.setOrganizationName("PremiumPlayer")
    
    try:
        player = UltimateMediaPlayer()
        player.show()
        
        # Якщо є аргументи командного рядка
        if len(sys.argv) > 1:
            files = sys.argv[1:]
            player.playlist = files
            player.current_index = 0
            player.load_media(files[0])
        
        sys.exit(app.exec())
        
    except Exception as e:
        QMessageBox.critical(
            None,
            "Критична помилка",
            f"Не вдалося запустити плеєр:\n\n{str(e)}\n\n"
            "Переконайтеся, що встановлено:\n"
            "• PyQt6: pip install PyQt6\n"
            "• python-vlc: pip install python-vlc\n"
            "• VLC Player: https://www.videolan.org/"
        )
        sys.exit(1)


if __name__ == '__main__':
    main()
