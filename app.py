import shutil
import os
from PySide6 import QtWidgets as wg
from PySide6.QtGui import QPixmap
from PySide6.QtCore import QDate

from design import Ui_Form as UI_Main
from product import Ui_Form as UI_Product
from product_form import Ui_Form as UI_Product_Form
from order_form import Ui_Form as UI_Order_Form
from order import Ui_Form as UI_Order

import db_func as db


class MainApp(wg.QWidget):
    """Главное окно приложения (в нём живут все страницы)"""

    def __init__(self):
        super().__init__()
        # 1. Загружаем дизайн главного окна
        self.ui = UI_Main()
        self.ui.setupUi(self)

        # 2. Начальные настройки
        self.role = "Гость"
        self.user_id = None

        # 3. Запускаем всё
        self.setup_buttons()
        self.refresh_products()      # Показываем товары
        self.refresh_orders()        # Показываем заказы

        self.ui.lineEdit.clearFocus()

    # ========== НАСТРОЙКА КНОПОК (одно место, всё видно) ==========
    def setup_buttons(self):
        # Кнопки авторизации
        self.ui.pushButton_2.clicked.connect(self.login_as_guest)    # Гость
        self.ui.pushButton.clicked.connect(self.login_as_user)       # Войти
        self.ui.pushButton_3.clicked.connect(self.logout)            # Выход из списка товаров к окну авторизации

        # Кнопки навигации
        self.ui.pushButton_4.clicked.connect(self.open_product_form)    # Добавить товар
        self.ui.pushButton_13.clicked.connect(self.go_to_orders)        # К заказам
        self.ui.pushButton_5.clicked.connect(self.open_order_form)      # Добавить заказ
        self.ui.pushButton_6.clicked.connect(self.go_back)              # Назад

        # Фильтры (при изменении обновляем товары)
        self.ui.lineEdit_3.textChanged.connect(self.apply_filters)
        self.ui.comboBox.currentIndexChanged.connect(self.apply_filters)
        self.ui.comboBox_2.currentIndexChanged.connect(self.apply_filters)

    # ========== ВХОД / ВЫХОД ==========
    def login_as_guest(self):
        """Вход без пароля"""
        self.ui.stackedWidget.setCurrentIndex(1)  # На главный экран
        self.ui.widget.hide()                      # Скрываем панель входа
        self.ui.pushButton_4.hide()                # Гость не может добавлять товары
        self.ui.pushButton_13.hide()               # Гость не видит заказы

    def login_as_user(self):
        """Вход с проверкой пароля"""
        user_data = self.check_auth()
        if not user_data:
            return

        self.ui.stackedWidget.setCurrentIndex(1)
        self.ui.label_5.setText(user_data["full_name"])
        self.ui.label_11.setText(user_data["full_name"])
        self.role = user_data["role"]
        self.user_id = user_data["user_id"]

    def check_auth(self):
        """Проверяет логин и пароль, возвращает данные пользователя или None"""
        login = self.ui.lineEdit.text()
        password = self.ui.lineEdit_2.text()
        user = db.get_user(login)

        if user is None:
            wg.QMessageBox.warning(self, "Ошибка", "Пользователь не найден")
        elif user["user_password"] != password:
            wg.QMessageBox.warning(self, "Ошибка", "Неверный пароль")
        else:
            return user
        return None

    def logout(self):
        """Выход из системы"""
        self.role = "Гость"
        self.user_id = None
        self.ui.label_5.setText("Гость")
        self.ui.label_11.setText("Гость")
        self.ui.widget.show()
        self.ui.pushButton_4.show()
        self.ui.pushButton_13.show()
        self.ui.stackedWidget.setCurrentIndex(0)  # На экран входа

    def go_back(self):
        """Вернуться на главный экран"""
        self.ui.stackedWidget.setCurrentIndex(1)

    def go_to_orders(self):
        """Переключиться на страницу заказов"""
        self.ui.stackedWidget.setCurrentIndex(2)

    # ========== ТОВАРЫ: ОТОБРАЖЕНИЕ И ФИЛЬТРАЦИЯ ==========
    def refresh_products(self):
        """Обновить список товаров (без фильтрации)"""
        products = db.get_all_products()
        self.display_products(products)

    def apply_filters(self):
        """Применить фильтры и обновить список"""
        search = self.ui.lineEdit_3.text()
        supplier = self.ui.comboBox.currentText()
        quantity = self.ui.comboBox_2.currentText()

        filtered_products = db.get_products_filter(search, supplier, quantity)
        self.display_products(filtered_products)

    def display_products(self, products_list):
        """Показать товары на экране (удалив старые)"""
        self.clear_products_from_screen()
        for product in products_list:
            card = self.create_product_card(product)
            self.ui.scrollAreaWidgetContents.layout().addWidget(card)

    def clear_products_from_screen(self):
        """Удалить все карточки товаров с экрана"""
        layout = self.ui.scrollAreaWidgetContents.layout()
        while layout.count():
            widget = layout.takeAt(0).widget()
            if widget:
                widget.deleteLater()

    def create_product_card(self, product):
        """Создаёт одну карточку товара"""
        card = wg.QWidget()
        ui = UI_Product()
        ui.setupUi(card)

        # Заполняем информацией
        ui.label.setText(f"{product['category']} | {product['product_name']}")
        ui.label_2.setText(f"Описание: {product['description']}")
        ui.label_3.setText(f"Производитель: {product['manufacturer']}")
        ui.label_4.setText(f"Поставщик: {product['supplier']}")
        ui.label_6.setText(f"Ед. измерения: {product['unit']}")
        ui.label_7.setText(f"На складе: {product['stock_quantity']}")
        ui.label_9.setText(f"{int(product['discount'])}%")
        ui.label_2.setWordWrap(True)

        # Цена со скидкой
        if int(product['discount']) > 0:
            new_price = round(int(product['price']) * ((100 - product['discount']) / 100), 2)
            ui.label_5.setText(f"Цена: {product['price']} → {new_price}")
        else:
            ui.label_5.setText(f"Цена: {product['price']}")

        # Фото
        photo_path = f"imports\\{product['photo']}" if product['photo'] else "imports\\picture.png"
        pixmap = QPixmap(photo_path)
        ui.label_8.setPixmap(pixmap)
        ui.label_8.setScaledContents(True)

        # Подсветка
        if product["stock_quantity"] == 0:
            ui.label_7.setStyleSheet("color: blue")
        if int(product["discount"]) > 15:
            card.setStyleSheet("background-color: #2E8B57")

        # Клик по карточке
        card.mousePressEvent = lambda event, p=product: self.open_product_form(p)

        return card

    # ========== ТОВАРЫ: ФОРМА РЕДАКТИРОВАНИЯ ==========
    def open_product_form(self, product):
        """Открыть окно для редактирования/создания товара"""
        if self.role != "Администратор":
            return

        dialog = wg.QDialog()
        ui = UI_Product_Form()
        ui.setupUi(dialog)

        if product:  # Редактируем существующий
            self.fill_product_form(ui, product)
        else:        # Создаём новый
            ui.pushButton_2.hide()  # Прячем кнопку "Удалить"

        # Настройка кнопок
        ui.pushButton.clicked.connect(lambda: self.save_product(ui, dialog, product))
        ui.pushButton_2.clicked.connect(lambda: self.delete_product(dialog, product))
        ui.label.mousePressEvent = lambda event: self.choose_product_photo(ui)

        dialog.exec()

    def fill_product_form(self, ui, product):
        """Заполняет форму данными товара"""
        ui.label_19.setText(str(product["id"]))
        ui.lineEdit.setText(product["product_name"])
        ui.comboBox.setCurrentText(product["category"])
        ui.lineEdit_2.setText(product["description"])
        ui.comboBox_2.setCurrentText(product["manufacturer"])
        ui.lineEdit_4.setText(product["supplier"])
        ui.lineEdit_5.setText(str(product["price"]))
        ui.lineEdit_6.setText(product["unit"])
        ui.lineEdit_13.setText(str(product["stock_quantity"]))
        ui.lineEdit_7.setText(str(product["discount"]))

        if product["photo"]:
            pixmap = QPixmap(f"imports\\{product['photo']}")
            ui.label.setPixmap(pixmap)
            ui.label.setScaledContents(True)
    
        def choose_product_photo(self, ui):
        """Выбрать фото для товара"""
        path, _ = wg.QFileDialog.getOpenFileName(
            self, "Выбрать фото", "", "Images (*.png *.jpg *.jpeg)"
        )
        if path:
            filename = os.path.basename(path)
            dest_path = f"imports\\{filename}"

            if os.path.abspath(path) != os.path.abspath(dest_path):
                shutil.copy(path, dest_path)

            pixmap = QPixmap(dest_path).scaled(300, 200)
            ui.label.setPixmap(pixmap)
            ui.label.setScaledContents(True)
            ui.label.filename = filename
            
    def save_product(self, ui, dialog, product):
        """Сохранить товар (создать или обновить)"""
        # 1. Определяем фото
        if ui.label.filename: # выбираем новое фото
            filename = ui.label.filename
        elif product: # оставляем старое фото
            filename = product["photo"]
        else: # вообще без фото
            filename = None

        # 2. Удаляем старое фото, если заменили
        if product and product["photo"] != filename:
            old_path = f"imports\\{product['photo']}"
            if os.path.exists(old_path):
                os.remove(old_path)

        # 3. Собираем данные из формы
        data = {
            "product_name": ui.lineEdit.text(),
            "category": ui.comboBox.currentText(),
            "description": ui.lineEdit_2.text(),
            "manufacturer": ui.comboBox_2.currentText(),
            "supplier": ui.lineEdit_4.text(),
            "price": float(ui.lineEdit_5.text()),
            "unit": ui.lineEdit_6.text(),
            "stock_quantity": int(ui.lineEdit_13.text()),
            "discount": int(ui.lineEdit_7.text()),
            "photo": filename,
        }

        # 4. Сохраняем в базу
        if product:
            db.update_product(product["id"], data)
        else:
            db.create_product(data)

        # 5. Закрываем окно и обновляем экран
        dialog.accept()
        self.apply_filters()  # Обновляем список с учётом фильтров

    def delete_product(self, dialog, product):
        """Удалить товар"""
        if product:
            db.delete_product(product)
            if product["photo"] and os.path.exists(f"imports\\{product['photo']}"):
                os.remove(f"imports\\{product['photo']}")
            dialog.accept()
            self.apply_filters()



    # ========== ЗАКАЗЫ ==========
    def refresh_orders(self):
        """Обновить список заказов"""
        orders = db.get_all_orders()
        self.display_orders(orders)

    def display_orders(self, orders_list):
        """Показать заказы на экране"""
        self.clear_orders_from_screen()
        for order in orders_list:
            card = self.create_order_card(order)
            self.ui.scrollAreaWidgetContents_2.layout().addWidget(card)

    def clear_orders_from_screen(self):
        """Удалить все карточки заказов"""
        layout = self.ui.scrollAreaWidgetContents_2.layout()
        while layout.count():
            widget = layout.takeAt(0).widget()
            if widget:
                widget.deleteLater()

    def create_order_card(self, order):
        """Создаёт одну карточку заказа"""
        card = wg.QWidget()
        ui = UI_Order()
        ui.setupUi(card)

        ui.label.setText(order["article"])
        ui.label_2.setText(order["status"])
        ui.label_3.setText(db.get_pickup_address(order["pickup_point_id"]))
        ui.label_4.setText(str(order["order_date"]))
        ui.label_5.setText(str(order["delivery_date"]))

        card.mousePressEvent = lambda event, o=order: self.open_order_form(o)
        return card

    def open_order_form(self, order):
        """Открыть окно для редактирования/создания заказа"""
        if self.role != "Администратор":
            return

        dialog = wg.QDialog()
        ui = UI_Order_Form()
        ui.setupUi(dialog)
        ui.comboBox_2.addItems(db.get_all_pickup_addresses())

        if order:
            self.fill_order_form(ui, order)
        else:
            ui.pushButton_2.hide()

        ui.pushButton.clicked.connect(lambda: self.save_order(ui, dialog, order))
        ui.pushButton_2.clicked.connect(lambda: self.delete_order(dialog, order))

        dialog.exec()

    def fill_order_form(self, ui, order):
        """Заполняет форму заказа данными"""
        ui.lineEdit.setText(order["article"])
        ui.comboBox.setCurrentText(order["status"])
        ui.dateEdit.setDate(QDate(order["order_date"]))
        ui.comboBox_2.setCurrentText(db.get_pickup_address(order["pickup_point_id"]))
        ui.dateEdit_2.setDate(QDate(order["delivery_date"]))

    def save_order(self, ui, dialog, order):
        """Сохранить заказ"""
        data = {
            "order_date": ui.dateEdit.date().toPython(),
            "delivery_date": ui.dateEdit_2.date().toPython(),
            "pickup_point_id": db.get_pickup_id(ui.comboBox_2.currentText()),
            "user_id": self.user_id,
            "article": ui.lineEdit.text(),
            "status": ui.comboBox.currentText(),
        }

        # Проверка артикулов
        is_valid, error_msg = self.validate_article(data["article"])
        if not is_valid:
            wg.QMessageBox.warning(self, "Ошибка", error_msg)
            return

        if order:
            db.update_order(order["order_id"], data)
        else:
            db.create_order(data)

        self.refresh_orders()
        dialog.accept()

    def delete_order(self, dialog, order):
        """Удалить заказ"""
        if order:
            db.delete_order(order)
            self.refresh_orders()
            dialog.accept()

    def validate_article(self, article: str):
        parts = [p.strip() for p in article.split(",")]

        if len(parts) % 2 != 0:
            return False, "Формат должен быть <артикул товара>, <количество>"

        for i in range(0, len(parts), 2):
            art = parts[i]
            qty = parts[i+1]

            if not qty.isdigit():
                return False, "Количество товара должно быть числом"

            if not db.get_product_id_by_article(art):
                return False, "Артикул товара не найден"

        return True, ""


# ========== ЗАПУСК ==========
app = wg.QApplication()
main_window = MainApp()
main_window.show()
app.exec()
