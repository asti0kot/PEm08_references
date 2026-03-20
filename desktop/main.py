"""
Мониторинг конкурентов - Desktop приложение на PyQt6
"""
import sys
import os
from pathlib import Path
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QLineEdit, QFrame, QScrollArea,
    QFileDialog, QStackedWidget, QSplitter, QMessageBox, QProgressBar,
    QCheckBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QFont, QIcon, QDragEnterEvent, QDropEvent

from styles import DARK_THEME
from api_client import api_client


class WorkerThread(QThread):
    """Поток для выполнения API запросов"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
    
    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class DropZone(QFrame):
    """Зона для drag & drop изображений"""
    fileDropped = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.setObjectName("uploadZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(200)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.icon_label = QLabel("📁")
        self.icon_label.setStyleSheet("font-size: 48px;")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.text_label = QLabel("Перетащите изображение или нажмите для выбора")
        self.text_label.setStyleSheet("color: #94a3b8; font-size: 14px;")
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.hint_label = QLabel("PNG, JPG, GIF, WEBP до 10MB")
        self.hint_label.setStyleSheet("color: #64748b; font-size: 12px;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.hide()
        
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)
        layout.addWidget(self.hint_label)
        layout.addWidget(self.preview_label)
        
        self.selected_file = None
    
    def mousePressEvent(self, event):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите изображение",
            "",
            "Изображения (*.png *.jpg *.jpeg *.gif *.webp)"
        )
        if file_path:
            self.set_file(file_path)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet("QFrame#uploadZone { border-color: #06b6d4; background-color: rgba(6, 182, 212, 0.1); }")
    
    def dragLeaveEvent(self, event):
        self.setStyleSheet("")
    
    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet("")
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                self.set_file(file_path)
    
    def set_file(self, file_path: str):
        self.selected_file = file_path
        
        # Показываем превью
        pixmap = QPixmap(file_path)
        if not pixmap.isNull():
            pixmap = pixmap.scaled(300, 200, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.preview_label.setPixmap(pixmap)
            self.preview_label.show()
            self.icon_label.hide()
            self.text_label.setText(Path(file_path).name)
            self.hint_label.setText("Нажмите для замены")
        
        self.fileDropped.emit(file_path)
    
    def clear(self):
        self.selected_file = None
        self.preview_label.hide()
        self.icon_label.show()
        self.text_label.setText("Перетащите изображение или нажмите для выбора")
        self.hint_label.setText("PNG, JPG, GIF, WEBP до 10MB")


class ResultBlock(QFrame):
    """Блок результата анализа"""
    def __init__(self, title: str, items: list, icon: str = "→"):
        super().__init__()
        self.setObjectName("resultBlock")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        
        title_label = QLabel(title)
        title_label.setObjectName("sectionTitle")
        layout.addWidget(title_label)
        
        for item in items:
            item_label = QLabel(f"{icon} {item}")
            item_label.setWordWrap(True)
            item_label.setStyleSheet("color: #94a3b8; margin-left: 8px; line-height: 1.5;")
            layout.addWidget(item_label)


class MainWindow(QMainWindow):
    """Главное окно приложения"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Мониторинг конкурентов | AI Ассистент")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)
        
        # Применяем стили
        self.setStyleSheet(DARK_THEME)
        
        # Главный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Главный layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.setup_sidebar(main_layout)
        
        # Content area
        self.setup_content(main_layout)
        
        # Текущий worker
        self.current_worker = None
        
        # Состояние референсов
        self.references = []
        self.selected_references = {
            0: [],  # text tab
            1: [],  # image tab
            2: []   # parse tab
        }
        
        # Загружаем референсы
        self.load_references()
        
        # Проверяем подключение к серверу
        self.check_server_connection()
    
    def setup_sidebar(self, parent_layout):
        """Создание боковой панели"""
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(280)
        
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Logo
        logo = QLabel("⚡ CompetitorAI")
        logo.setObjectName("logo")
        layout.addWidget(logo)
        
        # Navigation
        nav_widget = QWidget()
        nav_layout = QVBoxLayout(nav_widget)
        nav_layout.setContentsMargins(12, 16, 12, 16)
        nav_layout.setSpacing(4)
        
        self.nav_buttons = []
        nav_items = [
            ("📝 Анализ текста", 0),
            ("🖼️ Анализ изображений", 1),
            ("🌐 Парсинг сайта", 2),
            ("📋 История", 3),
            ("📚 Референсы", 4)
        ]
        
        for text, index in nav_items:
            btn = QPushButton(text)
            btn.setObjectName("navButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, idx=index: self.switch_tab(idx))
            nav_layout.addWidget(btn)
            self.nav_buttons.append(btn)
        
        self.nav_buttons[0].setChecked(True)
        
        nav_layout.addStretch()
        
        # Status
        self.status_label = QLabel("● Проверка подключения...")
        self.status_label.setStyleSheet("color: #f59e0b; padding: 16px;")
        nav_layout.addWidget(self.status_label)
        
        layout.addWidget(nav_widget)
        parent_layout.addWidget(sidebar)
    
    def setup_content(self, parent_layout):
        """Создание области контента"""
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(40, 32, 40, 32)
        
        # Header
        header = QWidget()
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 24)
        
        title = QLabel("Мониторинг конкурентов")
        title.setObjectName("title")
        
        subtitle = QLabel("AI-ассистент для анализа конкурентной среды")
        subtitle.setObjectName("subtitle")
        
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        content_layout.addWidget(header)
        
        # Stacked widget для вкладок
        self.stacked_widget = QStackedWidget()
        
        # Добавляем вкладки
        self.stacked_widget.addWidget(self.create_text_tab())
        self.stacked_widget.addWidget(self.create_image_tab())
        self.stacked_widget.addWidget(self.create_parse_tab())
        self.stacked_widget.addWidget(self.create_history_tab())
        self.stacked_widget.addWidget(self.create_references_tab())
        
        content_layout.addWidget(self.stacked_widget)
        
        # Results area
        self.results_scroll = QScrollArea()
        self.results_scroll.setWidgetResizable(True)
        self.results_scroll.setMinimumHeight(500)
        self.results_scroll.hide()
        
        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout(self.results_widget)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_scroll.setWidget(self.results_widget)
        
        content_layout.addWidget(self.results_scroll)
        
        # Loading indicator
        self.loading_widget = QWidget()
        loading_layout = QVBoxLayout(self.loading_widget)
        loading_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Indeterminate
        self.progress_bar.setFixedWidth(300)
        
        self.loading_label = QLabel("Анализирую данные...")
        self.loading_label.setStyleSheet("color: #94a3b8; font-size: 16px;")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        loading_layout.addWidget(self.progress_bar, alignment=Qt.AlignmentFlag.AlignCenter)
        loading_layout.addWidget(self.loading_label)
        
        self.loading_widget.hide()
        content_layout.addWidget(self.loading_widget)
        
        parent_layout.addWidget(content_widget)
    
    def create_text_tab(self) -> QWidget:
        """Вкладка анализа текста"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Card
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        
        title = QLabel("Анализ текста конкурента")
        title.setObjectName("cardTitle")
        
        desc = QLabel("Вставьте текст с сайта конкурента, из рекламы или описания продукта")
        desc.setObjectName("cardDescription")
        
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Вставьте текст конкурента для анализа...\n\nНапример: описание продукта, текст с лендинга, рекламное объявление...")
        self.text_input.setMinimumHeight(200)
        
        # Селектор референсов для текста
        self.text_ref_selector = self.create_reference_selector(0)
        
        self.analyze_text_btn = QPushButton("⚡ Проанализировать")
        self.analyze_text_btn.setObjectName("primaryButton")
        self.analyze_text_btn.clicked.connect(self.analyze_text)
        
        card_layout.addWidget(title)
        card_layout.addWidget(desc)
        card_layout.addSpacing(16)
        card_layout.addWidget(self.text_input)
        card_layout.addSpacing(16)
        card_layout.addWidget(self.text_ref_selector)
        card_layout.addWidget(self.analyze_text_btn)
        
        layout.addWidget(card)
        layout.addStretch()
        
        return widget
    
    def create_image_tab(self) -> QWidget:
        """Вкладка анализа изображений"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Card
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        
        title = QLabel("Анализ изображений")
        title.setObjectName("cardTitle")
        
        desc = QLabel("Загрузите скриншот сайта, баннер или фото упаковки конкурента")
        desc.setObjectName("cardDescription")
        
        self.drop_zone = DropZone()
        
        self.image_ref_selector = self.create_reference_selector(1)
        
        self.analyze_image_btn = QPushButton("⚡ Проанализировать")
        self.analyze_image_btn.setObjectName("primaryButton")
        self.analyze_image_btn.clicked.connect(self.analyze_image)
        
        card_layout.addWidget(title)
        card_layout.addWidget(desc)
        card_layout.addSpacing(16)
        card_layout.addWidget(self.drop_zone)
        card_layout.addSpacing(16)
        card_layout.addWidget(self.image_ref_selector)
        card_layout.addSpacing(16)
        card_layout.addWidget(self.analyze_image_btn)
        
        layout.addWidget(card)
        layout.addStretch()
        
        return widget
    
    def create_parse_tab(self) -> QWidget:
        """Вкладка парсинга сайта"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Card
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        
        title = QLabel("Парсинг сайта конкурента")
        title.setObjectName("cardTitle")
        
        desc = QLabel("Введите URL сайта для автоматического извлечения и анализа контента")
        desc.setObjectName("cardDescription")
        
        # URL input
        url_layout = QHBoxLayout()
        
        prefix = QLabel("https://")
        prefix.setStyleSheet("background-color: #243049; padding: 12px 16px; border-radius: 8px 0 0 8px; color: #64748b;")
        
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("example.com")
        self.url_input.setStyleSheet("border-radius: 0 8px 8px 0;")
        
        url_layout.addWidget(prefix)
        url_layout.addWidget(self.url_input)
        
        self.parse_ref_selector = self.create_reference_selector(2)
        
        self.parse_btn = QPushButton("⚡ Парсить и анализировать")
        self.parse_btn.setObjectName("primaryButton")
        self.parse_btn.clicked.connect(self.parse_site)
        
        card_layout.addWidget(title)
        card_layout.addWidget(desc)
        card_layout.addSpacing(16)
        card_layout.addLayout(url_layout)
        card_layout.addSpacing(16)
        card_layout.addWidget(self.parse_ref_selector)
        card_layout.addSpacing(16)
        card_layout.addWidget(self.parse_btn)
        
        layout.addWidget(card)
        layout.addStretch()
        
        return widget
    
    def create_history_tab(self) -> QWidget:
        """Вкладка истории"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Header with clear button
        header = QHBoxLayout()
        
        title = QLabel("История запросов")
        title.setObjectName("cardTitle")
        
        self.clear_history_btn = QPushButton("🗑️ Очистить")
        self.clear_history_btn.setObjectName("secondaryButton")
        self.clear_history_btn.clicked.connect(self.clear_history)
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.clear_history_btn)
        
        layout.addLayout(header)
        
        # History scroll area
        self.history_scroll = QScrollArea()
        self.history_scroll.setWidgetResizable(True)
        
        self.history_widget = QWidget()
        self.history_layout = QVBoxLayout(self.history_widget)
        self.history_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.history_scroll.setWidget(self.history_widget)
        layout.addWidget(self.history_scroll)
        
        return widget
    
    def create_references_tab(self) -> QWidget:
        """Вкладка референсов"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Card добавления референса
        add_card = QFrame()
        add_card.setObjectName("card")
        add_card_layout = QVBoxLayout(add_card)
        add_card_layout.setContentsMargins(24, 24, 24, 24)
        
        add_title = QLabel("Добавить референс")
        add_title.setObjectName("cardTitle")
        
        add_desc = QLabel("Добавьте материалы для сравнения (текст, изображение, сайт)")
        add_desc.setObjectName("cardDescription")
        
        # Выбор типа
        self.ref_type_btns = []
        type_layout = QHBoxLayout()
        
        for ref_type, label in [("text", "📝 Текст"), ("image", "🖼️ Изображение"), ("website", "🌐 Сайт")]:
            btn = QPushButton(label)
            btn.setObjectName("secondaryButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, t=ref_type: self.on_ref_type_changed(t))
            type_layout.addWidget(btn)
            self.ref_type_btns.append((ref_type, btn))
        
        self.ref_type_btns[0][1].setChecked(True)
        
        # Поля ввода
        self.ref_name_input = QLineEdit()
        self.ref_name_input.setPlaceholderText("Название референса (например: Наш сайт)")
        
        self.ref_text_input = QTextEdit()
        self.ref_text_input.setPlaceholderText("Текст референса...")
        self.ref_text_input.setMinimumHeight(100)
        self.ref_text_input.show()
        
        self.ref_url_input = QLineEdit()
        self.ref_url_input.setPlaceholderText("example.com")
        self.ref_url_input.hide()
        
        self.ref_image_drop = DropZone()
        self.ref_image_drop.hide()
        
        self.add_ref_btn = QPushButton("➕ Добавить референс")
        self.add_ref_btn.setObjectName("primaryButton")
        self.add_ref_btn.clicked.connect(self.add_reference)
        
        add_card_layout.addWidget(add_title)
        add_card_layout.addWidget(add_desc)
        add_card_layout.addSpacing(16)
        add_card_layout.addLayout(type_layout)
        add_card_layout.addSpacing(16)
        add_card_layout.addWidget(self.ref_name_input)
        add_card_layout.addWidget(self.ref_text_input)
        add_card_layout.addWidget(self.ref_url_input)
        add_card_layout.addWidget(self.ref_image_drop)
        add_card_layout.addSpacing(16)
        add_card_layout.addWidget(self.add_ref_btn)
        
        layout.addWidget(add_card)
        
        # Список референсов
        list_card = QFrame()
        list_card.setObjectName("card")
        list_card_layout = QVBoxLayout(list_card)
        list_card_layout.setContentsMargins(24, 24, 24, 24)
        
        list_title = QLabel("Мои референсы")
        list_title.setObjectName("cardTitle")
        
        self.ref_list_scroll = QScrollArea()
        self.ref_list_scroll.setWidgetResizable(True)
        
        self.ref_list_widget = QWidget()
        self.ref_list_layout = QVBoxLayout(self.ref_list_widget)
        self.ref_list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.ref_list_scroll.setWidget(self.ref_list_widget)
        
        list_card_layout.addWidget(list_title)
        list_card_layout.addWidget(self.ref_list_scroll)
        
        layout.addWidget(list_card)
        layout.addStretch()
        
        return widget
    
    def create_reference_selector(self, tab_index: int) -> QWidget:
        """Создание виджета выбора референсов для анализа"""
        selector = QFrame()
        selector.setObjectName("card")
        selector.setStyleSheet("QFrame#card { background: #1e293b; border: 1px solid #334155; }")
        layout = QVBoxLayout(selector)
        layout.setContentsMargins(16, 12, 16, 12)
        
        header = QLabel("📚 Референсы для сравнения")
        header.setStyleSheet("color: #94a3b8; font-size: 13px; font-weight: bold;")
        
        self.ref_checkboxes = {}
        refs_container = QWidget()
        refs_layout = QVBoxLayout(refs_container)
        refs_layout.setContentsMargins(0, 0, 0, 0)
        refs_layout.setSpacing(4)
        
        layout.addWidget(header)
        layout.addWidget(refs_container)
        
        return selector
    
    def update_reference_selectors(self):
        """Обновление списков референсов в селекторах"""
        refs = self.references
        
        for tab_idx in [0, 1, 2]:
            selector = getattr(self, f"text_ref_selector" if tab_idx == 0 else f"image_ref_selector" if tab_idx == 1 else "parse_ref_selector", None)
            if selector:
                # Найти контейнер для чекбоксов (второй виджет в layout)
                if selector.layout().count() > 1:
                    container = selector.layout().itemAt(1).widget()
                    if container:
                        # Очистить контейнер
                        while container.layout().count():
                            child = container.layout().takeAt(0)
                            if child.widget():
                                child.widget().deleteLater()
                        
                        if not refs:
                            empty = QLabel("Нет доступных референсов")
                            empty.setStyleSheet("color: #64748b; font-size: 12px; padding: 8px;")
                            container.layout().addWidget(empty)
                        else:
                            for ref in refs:
                                checkbox = QCheckBox(f"{ref.get('name', '')} ({ref.get('reference_type', '')})")
                                checkbox.setStyleSheet("color: #94a3b8; font-size: 12px; padding: 4px;")
                                checkbox.stateChanged.connect(lambda state, rid=ref['id'], idx=tab_idx: self.on_ref_checkbox_changed(state, rid, idx))
                                container.layout().addWidget(checkbox)
    
    def on_ref_type_changed(self, ref_type: str):
        """Изменение типа референса"""
        for t, btn in self.ref_type_btns:
            btn.setChecked(t == ref_type)
        
        self.ref_text_input.hide()
        self.ref_url_input.hide()
        self.ref_image_drop.hide()
        
        if ref_type == "text":
            self.ref_text_input.show()
        elif ref_type == "website":
            self.ref_url_input.show()
        elif ref_type == "image":
            self.ref_image_drop.show()
    
    def on_ref_checkbox_changed(self, state, ref_id, tab_index):
        """Обработка изменения чекбокса референса"""
        if not hasattr(self, 'selected_references'):
            self.selected_references = {0: [], 1: [], 2: []}
        if state == 2:
            if ref_id not in self.selected_references[tab_index]:
                self.selected_references[tab_index].append(ref_id)
        else:
            if ref_id in self.selected_references[tab_index]:
                self.selected_references[tab_index].remove(ref_id)
    
    def add_reference(self):
        """Добавление референса"""
        name = self.ref_name_input.text().strip()
        if not name:
            self.show_error("Введите название референса")
            return
        
        ref_type = None
        for t, btn in self.ref_type_btns:
            if btn.isChecked():
                ref_type = t
                break
        
        if not ref_type:
            self.show_error("Выберите тип референса")
            return
        
        result = None
        
        if ref_type == "text":
            content = self.ref_text_input.toPlainText().strip()
            if len(content) < 10:
                self.show_error("Введите текст минимум 10 символов")
                return
            result = api_client.add_text_reference(name, content)
        elif ref_type == "image":
            if not self.ref_image_drop.selected_file:
                self.show_error("Выберите изображение")
                return
            result = api_client.add_image_reference(name, self.ref_image_drop.selected_file)
        elif ref_type == "website":
            url = self.ref_url_input.text().strip()
            if not url:
                self.show_error("Введите URL сайта")
                return
            if not url.startswith("http"):
                url = "https://" + url
            result = api_client.add_website_reference(name, url)
        
        if result and result.get("id"):
            self.ref_name_input.clear()
            self.ref_text_input.clear()
            self.ref_url_input.clear()
            self.ref_image_drop.clear()
            self.load_references()
        else:
            self.show_error(result.get("error", "Ошибка при добавлении референса"))
    
    def load_references(self):
        """Загрузка референсов"""
        result = api_client.get_references()
        
        self.references = result.get("items", [])
        
        while self.ref_list_layout.count():
            child = self.ref_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        if self.references:
            for ref in self.references:
                frame = QFrame()
                frame.setObjectName("historyItem")
                layout = QHBoxLayout(frame)
                
                icons = {"text": "📝", "image": "🖼️", "website": "🌐"}
                icon = QLabel(icons.get(ref.get("reference_type", ""), "📄"))
                icon.setStyleSheet("font-size: 24px;")
                
                content = QWidget()
                content_layout = QVBoxLayout(content)
                content_layout.setContentsMargins(0, 0, 0, 0)
                
                name_label = QLabel(ref.get("name", ""))
                name_label.setStyleSheet("color: #22d3ee; font-size: 12px; font-weight: bold;")
                
                type_labels = {"text": "Текст", "image": "Изображение", "website": "Сайт"}
                type_label = QLabel(type_labels.get(ref.get("reference_type", ""), ""))
                type_label.setStyleSheet("color: #64748b; font-size: 11px;")
                
                content_layout.addWidget(name_label)
                content_layout.addWidget(type_label)
                
                delete_btn = QPushButton("🗑️")
                delete_btn.setStyleSheet("background: transparent; border: none; color: #ef4444;")
                delete_btn.clicked.connect(lambda checked, rid=ref["id"]: self.delete_reference(rid))
                
                layout.addWidget(icon)
                layout.addWidget(content, stretch=1)
                layout.addWidget(delete_btn)
                
                self.ref_list_layout.addWidget(frame)
        else:
            empty_label = QLabel("📚 Референсы не добавлены")
            empty_label.setStyleSheet("color: #64748b; font-size: 16px; padding: 40px;")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.ref_list_layout.addWidget(empty_label)
        
        self.ref_list_layout.addStretch()
        
        self.update_reference_selectors()
    
    def delete_reference(self, ref_id: str):
        """Удаление референса"""
        api_client.delete_reference(ref_id)
        self.load_references()
    
    def switch_tab(self, index: int):
        """Переключение вкладок"""
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
        
        self.stacked_widget.setCurrentIndex(index)
        self.results_scroll.hide()
        self.stacked_widget.show()
              
        # Загружаем референсы при переключении на вкладку
        if index == 4:
            self.load_references()
        
        # Загружаем историю при переключении на вкладку
        if index == 3:
            self.load_history()

    def hide_results(self):
        """Скрыть результаты и показать форму ввода"""
        self.results_scroll.hide()
        self.stacked_widget.show()
        
        # Возвращаемся на вкладку с которой был анализ
        if hasattr(self, 'last_result_type'):
            tab_map = {"text": 0, "image": 1, "parse": 2}
            idx = tab_map.get(self.last_result_type, 0)
            self.stacked_widget.setCurrentIndex(idx)
            self.nav_buttons[idx].setChecked(True)

    def check_server_connection(self):
        """Проверка подключения к серверу"""
        if api_client.check_health():
            self.status_label.setText("● Система активна")
            self.status_label.setStyleSheet("color: #10b981; padding: 16px;")
        else:
            self.status_label.setText("● Сервер недоступен")
            self.status_label.setStyleSheet("color: #ef4444; padding: 16px;")
    
    def show_loading(self, message: str = "Анализирую данные..."):
        """Показать индикатор загрузки"""
        self.loading_label.setText(message)
        self.loading_widget.show()
        self.results_scroll.hide()
        
        # Отключаем кнопки
        self.analyze_text_btn.setEnabled(False)
        self.analyze_image_btn.setEnabled(False)
        self.parse_btn.setEnabled(False)
    
    def hide_loading(self):
        """Скрыть индикатор загрузки"""
        self.loading_widget.hide()
        
        # Включаем кнопки
        self.analyze_text_btn.setEnabled(True)
        self.analyze_image_btn.setEnabled(True)
        self.parse_btn.setEnabled(True)
    
    def _create_analysis_widget(self, analysis: dict, result_type: str = "text") -> QFrame:
        """Создание виджета с результатами анализа"""
        container = QFrame()
        layout = QVBoxLayout(container)
        
        # Блок сравнения с референсом
        if analysis.get("comparison_score") is not None:
            comp_frame = QFrame()
            comp_frame.setObjectName("resultBlock")
            comp_frame.setStyleSheet("QFrame#resultBlock { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(6, 182, 212, 0.15), stop:1 rgba(139, 92, 246, 0.15)); border-left: 4px solid #06b6d4; }")
            comp_layout = QVBoxLayout(comp_frame)
            comp_layout.setContentsMargins(16, 12, 16, 12)
            
            comp_title = QLabel("📊 Сравнение с референсом")
            comp_title.setObjectName("sectionTitle")
            
            score = analysis["comparison_score"]
            score_color = "#22c55e" if score > 0 else "#ef4444" if score < 0 else "#eab308"
            score_prefix = "+" if score > 0 else ""
            score_desc = ""
            if score == -5: score_desc = "Максимально хуже"
            elif score == -4: score_desc = "Значительно хуже"
            elif score == -3: score_desc = "Умеренно хуже"
            elif score == -2: score_desc = "Немного хуже"
            elif score == -1: score_desc = "Чуть хуже"
            elif score == 0: score_desc = "Примерно равно"
            elif score == 1: score_desc = "Чуть лучше"
            elif score == 2: score_desc = "Немного лучше"
            elif score == 3: score_desc = "Умеренно лучше"
            elif score == 4: score_desc = "Значительно лучше"
            elif score == 5: score_desc = "Максимально лучше"
            
            score_label = QLabel(f"Скоринг: <span style='color: {score_color}; font-size: 24px; font-weight: bold;'>{score_prefix}{score}</span> - {score_desc}")
            score_label.setStyleSheet("font-size: 14px;")
            
            comp_layout.addWidget(comp_title)
            comp_layout.addWidget(score_label)
            
            if analysis.get("comparison_description"):
                comp_desc = QLabel(analysis["comparison_description"])
                comp_desc.setWordWrap(True)
                comp_desc.setStyleSheet("color: #94a3b8; margin-top: 8px; line-height: 1.5;")
                comp_layout.addWidget(comp_desc)
            
            layout.addWidget(comp_frame)
        
        if result_type == "text" or result_type == "parse":
            if analysis.get("strengths"):
                block = ResultBlock("✅ Сильные стороны", analysis["strengths"])
                layout.addWidget(block)
            if analysis.get("weaknesses"):
                block = ResultBlock("⚠️ Слабые стороны", analysis["weaknesses"])
                layout.addWidget(block)
            if analysis.get("unique_offers"):
                block = ResultBlock("⭐ Уникальные предложения", analysis["unique_offers"])
                layout.addWidget(block)
            if analysis.get("recommendations"):
                block = ResultBlock("💡 Рекомендации", analysis["recommendations"])
                layout.addWidget(block)
            if analysis.get("summary"):
                summary_frame = QFrame()
                summary_frame.setObjectName("resultBlock")
                summary_frame.setStyleSheet("QFrame#resultBlock { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(6, 182, 212, 0.1), stop:1 rgba(139, 92, 246, 0.1)); }")
                summary_layout = QVBoxLayout(summary_frame)
                summary_title = QLabel("📝 Резюме")
                summary_title.setObjectName("sectionTitle")
                summary_text = QLabel(analysis["summary"])
                summary_text.setWordWrap(True)
                summary_text.setStyleSheet("color: #f1f5f9; font-size: 15px; line-height: 1.6;")
                summary_layout.addWidget(summary_title)
                summary_layout.addWidget(summary_text)
                layout.addWidget(summary_frame)
        
        elif result_type == "image":
            if analysis.get("description"):
                desc_frame = QFrame()
                desc_frame.setObjectName("resultBlock")
                desc_layout = QVBoxLayout(desc_frame)
                desc_title = QLabel("🖼️ Описание изображения")
                desc_title.setObjectName("sectionTitle")
                desc_text = QLabel(analysis["description"])
                desc_text.setWordWrap(True)
                desc_text.setStyleSheet("color: #94a3b8;")
                desc_layout.addWidget(desc_title)
                desc_layout.addWidget(desc_text)
                layout.addWidget(desc_frame)
            if "visual_style_score" in analysis:
                score = analysis["visual_style_score"]
                score_frame = QFrame()
                score_frame.setObjectName("resultBlock")
                score_layout = QVBoxLayout(score_frame)
                score_title = QLabel("⭐ Оценка визуального стиля")
                score_title.setObjectName("sectionTitle")
                score_value = QLabel(f"{score}/10")
                score_value.setStyleSheet("font-size: 32px; font-weight: bold; color: #22d3ee;")
                score_layout.addWidget(score_title)
                score_layout.addWidget(score_value)
                if analysis.get("visual_style_analysis"):
                    score_desc = QLabel(analysis["visual_style_analysis"])
                    score_desc.setWordWrap(True)
                    score_desc.setStyleSheet("color: #94a3b8;")
                    score_layout.addWidget(score_desc)
                layout.addWidget(score_frame)
            if analysis.get("marketing_insights"):
                block = ResultBlock("💡 Маркетинговые инсайты", analysis["marketing_insights"])
                layout.addWidget(block)
            if analysis.get("recommendations"):
                block = ResultBlock("📋 Рекомендации", analysis["recommendations"])
                layout.addWidget(block)
        
        return container
    
    def show_results(self, analysis: dict, result_type: str = "text"):
        """Отображение результатов анализа"""
        # Сохраняем текущий тип для возврата
        self.last_result_type = result_type
        
        # Очищаем предыдущие результаты
        while self.results_layout.count():
            child = self.results_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        # Кнопка возврата
        back_btn = QPushButton("← Вернуться к заданию")
        back_btn.setObjectName("secondaryButton")
        back_btn.clicked.connect(self.hide_results)
        self.results_layout.addWidget(back_btn)
        
        # Заголовок
        title = QLabel("📊 Результаты анализа")
        title.setObjectName("cardTitle")
        title.setStyleSheet("font-size: 18px; margin-bottom: 16px;")
        self.results_layout.addWidget(title)
        
        # Блок сравнения с референсом
        if analysis.get("comparison_score") is not None:
            comp_frame = QFrame()
            comp_frame.setObjectName("resultBlock")
            comp_frame.setStyleSheet("QFrame#resultBlock { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(6, 182, 212, 0.15), stop:1 rgba(139, 92, 246, 0.15)); border-left: 4px solid #06b6d4; }")
            comp_layout = QVBoxLayout(comp_frame)
            comp_layout.setContentsMargins(16, 12, 16, 12)
            
            comp_title = QLabel("📊 Сравнение с референсом")
            comp_title.setObjectName("sectionTitle")
            
            score = analysis["comparison_score"]
            score_color = "#22c55e" if score > 0 else "#ef4444" if score < 0 else "#eab308"
            score_prefix = "+" if score > 0 else ""
            score_desc = ""
            if score == -5: score_desc = "Максимально хуже"
            elif score == -4: score_desc = "Значительно хуже"
            elif score == -3: score_desc = "Умеренно хуже"
            elif score == -2: score_desc = "Немного хуже"
            elif score == -1: score_desc = "Чуть хуже"
            elif score == 0: score_desc = "Примерно равно"
            elif score == 1: score_desc = "Чуть лучше"
            elif score == 2: score_desc = "Немного лучше"
            elif score == 3: score_desc = "Умеренно лучше"
            elif score == 4: score_desc = "Значительно лучше"
            elif score == 5: score_desc = "Максимально лучше"
            
            score_label = QLabel(f"Скоринг: <span style='color: {score_color}; font-size: 24px; font-weight: bold;'>{score_prefix}{score}</span> - {score_desc}")
            score_label.setStyleSheet("font-size: 14px;")
            
            comp_layout.addWidget(comp_title)
            comp_layout.addWidget(score_label)
            
            if analysis.get("comparison_description"):
                comp_desc = QLabel(analysis["comparison_description"])
                comp_desc.setWordWrap(True)
                comp_desc.setStyleSheet("color: #94a3b8; margin-top: 8px; line-height: 1.5;")
                comp_layout.addWidget(comp_desc)
            
            self.results_layout.addWidget(comp_frame)
        
        if result_type == "text" or result_type == "parse":
            # Сильные стороны
            if analysis.get("strengths"):
                block = ResultBlock("✅ Сильные стороны", analysis["strengths"])
                self.results_layout.addWidget(block)
            
            # Слабые стороны
            if analysis.get("weaknesses"):
                block = ResultBlock("⚠️ Слабые стороны", analysis["weaknesses"])
                self.results_layout.addWidget(block)
            
            # Уникальные предложения
            if analysis.get("unique_offers"):
                block = ResultBlock("⭐ Уникальные предложения", analysis["unique_offers"])
                self.results_layout.addWidget(block)
            
            # Рекомендации
            if analysis.get("recommendations"):
                block = ResultBlock("💡 Рекомендации", analysis["recommendations"])
                self.results_layout.addWidget(block)
            
            # Резюме
            if analysis.get("summary"):
                summary_frame = QFrame()
                summary_frame.setObjectName("resultBlock")
                summary_frame.setStyleSheet("QFrame#resultBlock { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(6, 182, 212, 0.1), stop:1 rgba(139, 92, 246, 0.1)); }")
                summary_layout = QVBoxLayout(summary_frame)
                
                summary_title = QLabel("📝 Резюме")
                summary_title.setObjectName("sectionTitle")
                
                summary_text = QLabel(analysis["summary"])
                summary_text.setWordWrap(True)
                summary_text.setStyleSheet("color: #f1f5f9; font-size: 15px; line-height: 1.6;")
                
                summary_layout.addWidget(summary_title)
                summary_layout.addWidget(summary_text)
                self.results_layout.addWidget(summary_frame)
        
        elif result_type == "image":
            # Описание
            if analysis.get("description"):
                desc_frame = QFrame()
                desc_frame.setObjectName("resultBlock")
                desc_layout = QVBoxLayout(desc_frame)
                
                desc_title = QLabel("🖼️ Описание изображения")
                desc_title.setObjectName("sectionTitle")
                
                desc_text = QLabel(analysis["description"])
                desc_text.setWordWrap(True)
                desc_text.setStyleSheet("color: #94a3b8;")
                
                desc_layout.addWidget(desc_title)
                desc_layout.addWidget(desc_text)
                self.results_layout.addWidget(desc_frame)
            
            # Оценка стиля
            if "visual_style_score" in analysis:
                score = analysis["visual_style_score"]
                score_frame = QFrame()
                score_frame.setObjectName("resultBlock")
                score_layout = QVBoxLayout(score_frame)
                
                score_title = QLabel("⭐ Оценка визуального стиля")
                score_title.setObjectName("sectionTitle")
                
                score_value = QLabel(f"{score}/10")
                score_value.setStyleSheet("font-size: 32px; font-weight: bold; color: #22d3ee;")
                
                if analysis.get("visual_style_analysis"):
                    score_desc = QLabel(analysis["visual_style_analysis"])
                    score_desc.setWordWrap(True)
                    score_desc.setStyleSheet("color: #94a3b8;")
                    score_layout.addWidget(score_desc)
                
                score_layout.addWidget(score_title)
                score_layout.addWidget(score_value)
                self.results_layout.addWidget(score_frame)
            
            # Маркетинговые инсайты
            if analysis.get("marketing_insights"):
                block = ResultBlock("💡 Маркетинговые инсайты", analysis["marketing_insights"])
                self.results_layout.addWidget(block)
            
            # Рекомендации
            if analysis.get("recommendations"):
                block = ResultBlock("📋 Рекомендации", analysis["recommendations"])
                self.results_layout.addWidget(block)
        
        self.results_layout.addStretch()
        
        # Скрываем вкладку и показываем результаты
        self.stacked_widget.hide()
        self.results_scroll.show()
        self.results_scroll.raise_()
    
    def show_error(self, message: str):
        """Показать сообщение об ошибке"""
        QMessageBox.critical(self, "Ошибка", message)
    
    # === API методы ===
    
    def analyze_text(self):
        """Анализ текста"""
        text = self.text_input.toPlainText().strip()
        
        if len(text) < 10:
            self.show_error("Введите текст минимум 10 символов")
            return
        
        self.show_loading("Анализирую текст...")
        
        ref_ids = self.selected_references.get(0, [])
        self.current_worker = WorkerThread(api_client.analyze_text, text, ref_ids)
        self.current_worker.finished.connect(self.on_text_analysis_complete)
        self.current_worker.error.connect(lambda e: self.on_error(e))
        self.current_worker.start()
    
    def on_text_analysis_complete(self, result: dict):
        """Обработка результата анализа текста"""
        self.hide_loading()
        
        if result.get("success") and result.get("analysis"):
            self.show_results(result["analysis"], "text")
        else:
            self.show_error(result.get("error", "Неизвестная ошибка"))
    
    def analyze_image(self):
        """Анализ изображения"""
        if not self.drop_zone.selected_file:
            self.show_error("Выберите изображение для анализа")
            return
        
        self.show_loading("Анализирую изображение...")
        
        ref_ids = self.selected_references.get(1, [])
        self.current_worker = WorkerThread(api_client.analyze_image, self.drop_zone.selected_file, ref_ids)
        self.current_worker.finished.connect(self.on_image_analysis_complete)
        self.current_worker.error.connect(lambda e: self.on_error(e))
        self.current_worker.start()
    
    def on_image_analysis_complete(self, result: dict):
        """Обработка результата анализа изображения"""
        self.hide_loading()
        
        if result.get("success") and result.get("analysis"):
            self.show_results(result["analysis"], "image")
        else:
            self.show_error(result.get("error", "Неизвестная ошибка"))
    
    def parse_site(self):
        """Парсинг сайта"""
        url = self.url_input.text().strip()
        
        if not url:
            self.show_error("Введите URL сайта")
            return
        
        self.show_loading("Загружаю и анализирую сайт...")
        
        ref_ids = self.selected_references.get(2, [])
        self.current_worker = WorkerThread(api_client.parse_demo, url, ref_ids)
        self.current_worker.finished.connect(self.on_parse_complete)
        self.current_worker.error.connect(lambda e: self.on_error(e))
        self.current_worker.start()
    
    def on_parse_complete(self, result: dict):
        """Обработка результата парсинга"""
        self.hide_loading()
        
        if result.get("success") and result.get("data"):
            data = result["data"]
            if data.get("analysis"):
                self.show_results(data["analysis"], "parse")
            else:
                self.show_error("Не удалось проанализировать сайт")
        else:
            self.show_error(result.get("error", "Неизвестная ошибка"))
    
    def load_history(self):
        """Загрузка истории"""
        result = api_client.get_history()
        
        # Очищаем
        while self.history_layout.count():
            child = self.history_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        if result.get("items"):
            for item in result["items"]:
                frame = QFrame()
                frame.setObjectName("historyItem")
                frame.setStyleSheet("#historyItem { border: 1px solid #334155; border-radius: 8px; padding: 12px; margin-bottom: 8px; background: #1e293b; } #historyItem:hover { border-color: #475569; background: #263548; }")
                layout = QHBoxLayout(frame)
                layout.setContentsMargins(8, 8, 8, 8)
                
                # Делаем кликабельным
                captured_item = item
                def make_click_handler(item_data):
                    def handler(event):
                        self.show_history_item_detail(item_data)
                    return handler
                frame.mousePressEvent = make_click_handler(captured_item)
                frame.setCursor(Qt.CursorShape.PointingHandCursor)
                
                # Иконка
                icons = {"text": "📝", "image": "🖼️", "parse": "🌐"}
                icon = QLabel(icons.get(item.get("request_type", ""), "📄"))
                icon.setStyleSheet("font-size: 24px;")
                
                # Контент
                content = QWidget()
                content_layout = QVBoxLayout(content)
                content_layout.setContentsMargins(0, 0, 0, 0)
                
                type_labels = {"text": "Анализ текста", "image": "Анализ изображения", "parse": "Парсинг сайта"}
                type_label = QLabel(type_labels.get(item.get("request_type", ""), item.get("request_type", "")))
                type_label.setStyleSheet("color: #22d3ee; font-size: 12px; font-weight: bold;")
                
                summary = QLabel(item.get("request_summary", "")[:60] + "...")
                summary.setStyleSheet("color: #94a3b8;")
                
                content_layout.addWidget(type_label)
                content_layout.addWidget(summary)
                
                # Время
                timestamp = item.get("timestamp", "")
                if timestamp:
                    try:
                        dt = datetime.fromisoformat(timestamp)
                        time_str = dt.strftime("%d.%m %H:%M")
                    except:
                        time_str = timestamp[:16]
                else:
                    time_str = ""
                
                time_label = QLabel(time_str)
                time_label.setStyleSheet("color: #64748b; font-size: 12px;")
                
                layout.addWidget(icon)
                layout.addWidget(content, stretch=1)
                layout.addWidget(time_label)
                
                self.history_layout.addWidget(frame)
        else:
            empty_label = QLabel("📋 История пуста")
            empty_label.setStyleSheet("color: #64748b; font-size: 16px; padding: 40px;")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.history_layout.addWidget(empty_label)
        
        self.history_layout.addStretch()
    
    def show_history_item_detail(self, item: dict):
        """Показать детали элемента истории"""
        if not item.get("full_response"):
            self.show_error("Полный результат анализа недоступен")
            return
        
        full_response = item["full_response"]
        request_type = item.get("request_type", "text")
        
        # Скрываем вкладку и показываем результаты
        self.stacked_widget.hide()
        
        # Очищаем предыдущие результаты
        while self.results_layout.count():
            child = self.results_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        # Кнопка возврата
        back_btn = QPushButton("← Вернуться к истории")
        back_btn.setObjectName("secondaryButton")
        back_btn.clicked.connect(lambda: self.switch_tab(3))
        self.results_layout.addWidget(back_btn)
        
        # Заголовок
        title = QLabel("📋 Результат из истории")
        title.setObjectName("cardTitle")
        title.setStyleSheet("font-size: 18px; margin-bottom: 16px;")
        self.results_layout.addWidget(title)
        
        # Запрос
        request_label = item.get("request_type", "") == "text" and "Текст для анализа:" or \
                       item.get("request_type", "") == "image" and "Изображение:" or \
                       "URL сайта:"
        
        req_frame = QFrame()
        req_frame.setObjectName("resultBlock")
        req_layout = QVBoxLayout(req_frame)
        req_layout.setContentsMargins(16, 12, 16, 12)
        
        req_title = QLabel(request_label)
        req_title.setStyleSheet("color: #94a3b8; font-size: 13px; font-weight: bold;")
        req_content = QLabel(item.get("full_request", "") or item.get("request_summary", ""))
        req_content.setStyleSheet("color: #e2e8f0; line-height: 1.5;")
        req_content.setWordWrap(True)
        
        req_layout.addWidget(req_title)
        req_layout.addWidget(req_content)
        self.results_layout.addWidget(req_frame)
        
        # Показываем результат анализа
        self.results_layout.addWidget(self._create_analysis_widget(full_response, request_type))
        
        self.results_layout.addStretch()
        self.results_scroll.show()
        self.results_scroll.raise_()
    
    def clear_history(self):
        """Очистка истории"""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Вы уверены, что хотите очистить историю?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            api_client.clear_history()
            self.load_history()
    
    def on_error(self, error: str):
        """Обработка ошибки"""
        self.hide_loading()
        self.show_error(error)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

