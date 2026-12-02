import sys
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QComboBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QAbstractItemView,
    QLabel,
)
from PyQt6.QtCore import Qt

from models import LaundryOrder, ServiceFactory
from database import DatabaseManager


class LaundryAppWindow(QMainWindow):
    """Main PyQt6 GUI window integrating OOP models and SQLite persistence."""

    def __init__(self):
        super().__init__()
        self.db = DatabaseManager("laundry_service.db")
        self.selected_order_id: int | None = None

        self.setWindowTitle("Laundry Service Management System")
        self.resize(860, 520)

        self._setup_ui()
        self._connect_signals()
        self.load_orders_table()

    def _setup_ui(self) -> None:
        """Initialize layouts, input controls, buttons, and data table."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # --- Left Panel: Order Entry & Edit Form ---
        form_group = QGroupBox("Order Details")
        form_group.setFixedWidth(300)
        form_layout = QVBoxLayout(form_group)

        fields_layout = QFormLayout()

        self.order_id_label = QLabel("New Order")
        self.order_id_label.setStyleSheet("font-weight: bold; color: #2b579a;")

        self.customer_input = QLineEdit()
        self.customer_input.setPlaceholderText("e.g., Juan Dela Cruz")

        self.service_combo = QComboBox()
        self.service_combo.addItems(ServiceFactory.available_services())

        self.weight_input = QLineEdit()
        self.weight_input.setPlaceholderText("e.g., 3.5")

        self.status_combo = QComboBox()
        self.status_combo.addItems(LaundryOrder.VALID_STATUSES)

        self.price_preview_label = QLabel("₱0.00")
        self.price_preview_label.setStyleSheet("font-weight: bold; font-size: 14px;")

        fields_layout.addRow("Order ID:", self.order_id_label)
        fields_layout.addRow("Customer Name:", self.customer_input)
        fields_layout.addRow("Service Type:", self.service_combo)
        fields_layout.addRow("Weight (kg):", self.weight_input)
        fields_layout.addRow("Order Status:", self.status_combo)
        fields_layout.addRow("Estimated Total:", self.price_preview_label)

        form_layout.addLayout(fields_layout)
        form_layout.addStretch()

        # Action Buttons
        self.add_btn = QPushButton("Create Order")
        self.update_btn = QPushButton("Update Selected")
        self.delete_btn = QPushButton("Delete Selected")
        self.clear_btn = QPushButton("Clear Form")

        self.update_btn.setEnabled(False)
        self.delete_btn.setEnabled(False)

        form_layout.addWidget(self.add_btn)
        form_layout.addWidget(self.update_btn)
        form_layout.addWidget(self.delete_btn)
        form_layout.addWidget(self.clear_btn)

        # --- Right Panel: Orders Table ---
        table_group = QGroupBox("Active Laundry Orders")
        table_layout = QVBoxLayout(table_group)

        self.orders_table = QTableWidget()
        self.orders_table.setColumnCount(6)
        self.orders_table.setHorizontalHeaderLabels(
            ["ID", "Customer Name", "Service Type", "Weight (kg)", "Status", "Total Price"]
        )
        self.orders_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.orders_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.orders_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.orders_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.orders_table.verticalHeader().setVisible(False)

        table_layout.addWidget(self.orders_table)

        main_layout.addWidget(form_group)
        main_layout.addWidget(table_group)

    def _connect_signals(self) -> None:
        """Connect PyQt widget signals to slot handler methods."""
        self.add_btn.clicked.connect(self.handle_create_order)
        self.update_btn.clicked.connect(self.handle_update_order)
        self.delete_btn.clicked.connect(self.handle_delete_order)
        self.clear_btn.clicked.connect(self.reset_form)

        # Live price calculation preview when weight or service changes
        self.weight_input.textChanged.connect(self.update_price_preview)
        self.service_combo.currentTextChanged.connect(self.update_price_preview)

        # Populate form when a table row is clicked
        self.orders_table.itemSelectionChanged.connect(self.handle_row_selected)

    def update_price_preview(self) -> None:
        """Calculate and display estimated price dynamically using polymorphic service classes."""
        try:
            weight = float(self.weight_input.text().strip())
            if weight <= 0:
                self.price_preview_label.setText("₱0.00")
                return
            service = ServiceFactory.get_service(self.service_combo.currentText())
            total = service.calculate_price(weight)
            self.price_preview_label.setText(f"₱{total:,.2f}")
        except ValueError:
            self.price_preview_label.setText("₱0.00")

    def _parse_and_validate_weight(self) -> float:
        """Validate numeric weight input from QLineEdit."""
        raw_weight = self.weight_input.text().strip()
        if not raw_weight:
            raise ValueError("Weight field cannot be empty.")
        try:
            weight = float(raw_weight)
        except ValueError:
            raise ValueError("Weight must be a valid numeric value (e.g., 3.5).")
        if weight <= 0:
            raise ValueError("Weight must be greater than 0 kg.")
        return weight

    def handle_create_order(self) -> None:
        """Slot: Validate inputs, instantiate LaundryOrder, and insert into SQLite."""
        try:
            weight = self._parse_and_validate_weight()
            order = LaundryOrder(
                customer_name=self.customer_input.text(),
                service_type=self.service_combo.currentText(),
                weight_kg=weight,
                status=self.status_combo.currentText(),
            )
            new_id = self.db.create_order(order)
            self.load_orders_table()
            self.reset_form()
            QMessageBox.information(
                self,
                "Order Created",
                f"Order #{new_id} for {order.customer_name} saved successfully!\nTotal: ₱{order.total_price:,.2f}",
            )
        except (ValueError, RuntimeError) as err:
            QMessageBox.warning(self, "Validation / Input Error", str(err))

    def handle_update_order(self) -> None:
        """Slot: Update the selected LaundryOrder and persist changes to SQLite."""
        if self.selected_order_id is None:
            return

        try:
            weight = self._parse_and_validate_weight()
            updated_order = LaundryOrder(
                order_id=self.selected_order_id,
                customer_name=self.customer_input.text(),
                service_type=self.service_combo.currentText(),
                weight_kg=weight,
                status=self.status_combo.currentText(),
            )
            if self.db.update_order(updated_order):
                self.load_orders_table()
                self.reset_form()
                QMessageBox.information(
                    self,
                    "Order Updated",
                    f"Order #{updated_order.order_id} updated successfully!",
                )
        except (ValueError, RuntimeError) as err:
            QMessageBox.warning(self, "Update Error", str(err))

    def handle_delete_order(self) -> None:
        """Slot: Confirm deletion and remove the selected order from SQLite."""
        if self.selected_order_id is None:
            return

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to permanently delete Order #{self.selected_order_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                if self.db.delete_order(self.selected_order_id):
                    deleted_id = self.selected_order_id
                    self.load_orders_table()
                    self.reset_form()
                    QMessageBox.information(
                        self, "Order Deleted", f"Order #{deleted_id} has been deleted."
                    )
            except RuntimeError as err:
                QMessageBox.critical(self, "Database Error", str(err))

    def handle_row_selected(self) -> None:
        """Slot: Load clicked QTableWidget row data into the form controls."""
        selected_rows = self.orders_table.selectionModel().selectedRows()
        if not selected_rows:
            return

        row = selected_rows[0].row()
        self.selected_order_id = int(self.orders_table.item(row, 0).text())
        self.order_id_label.setText(f"#{self.selected_order_id}")
        self.customer_input.setText(self.orders_table.item(row, 1).text())
        self.service_combo.setCurrentText(self.orders_table.item(row, 2).text())
        self.weight_input.setText(self.orders_table.item(row, 3).text())
        self.status_combo.setCurrentText(self.orders_table.item(row, 4).text())

        self.add_btn.setEnabled(False)
        self.update_btn.setEnabled(True)
        self.delete_btn.setEnabled(True)

    def load_orders_table(self) -> None:
        """Retrieve all records from SQLite and populate the QTableWidget."""
        try:
            orders = self.db.get_all_orders()
            self.orders_table.setRowCount(len(orders))

            for row_idx, order in enumerate(orders):
                id_item = QTableWidgetItem(str(order.order_id))
                id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                weight_item = QTableWidgetItem(f"{order.weight_kg:.2f}")
                weight_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

                price_item = QTableWidgetItem(f"₱{order.total_price:,.2f}")
                price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

                self.orders_table.setItem(row_idx, 0, id_item)
                self.orders_table.setItem(row_idx, 1, QTableWidgetItem(order.customer_name))
                self.orders_table.setItem(row_idx, 2, QTableWidgetItem(order.service_type))
                self.orders_table.setItem(row_idx, 3, weight_item)
                self.orders_table.setItem(row_idx, 4, QTableWidgetItem(order.status))
                self.orders_table.setItem(row_idx, 5, price_item)
        except RuntimeError as err:
            QMessageBox.critical(self, "Load Error", str(err))

    def reset_form(self) -> None:
        """Clear form inputs and return to New Order mode."""
        self.selected_order_id = None
        self.order_id_label.setText("New Order")
        self.customer_input.clear()
        self.service_combo.setCurrentIndex(0)
        self.weight_input.clear()
        self.status_combo.setCurrentIndex(0)
        self.price_preview_label.setText("₱0.00")
        self.orders_table.clearSelection()

        self.add_btn.setEnabled(True)
        self.update_btn.setEnabled(False)
        self.delete_btn.setEnabled(False)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LaundryAppWindow()
    window.show()
    sys.exit(app.exec())