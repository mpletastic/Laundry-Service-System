from abc import ABC, abstractmethod


class LaundryService(ABC):
    """Abstract base class representing a laundry service type."""

    def __init__(self, rate_per_kg: float):
        self._rate_per_kg = rate_per_kg  # Protected attribute

    @property
    @abstractmethod
    def service_name(self) -> str:
        """Return the display/database name of the service."""
        pass

    @abstractmethod
    def calculate_price(self, weight_kg: float) -> float:
        """Polymorphic method to compute total cost based on weight."""
        pass


class WashAndFold(LaundryService):
    """Standard wash, dry, and fold service."""

    def __init__(self):
        super().__init__(rate_per_kg=65.0)

    @property
    def service_name(self) -> str:
        return "Wash and Fold"

    def calculate_price(self, weight_kg: float) -> float:
        return round(weight_kg * self._rate_per_kg, 2)


class DryCleaning(LaundryService):
    """Delicate garment dry cleaning service at ₱50.00 per kg."""

    def __init__(self):
        super().__init__(rate_per_kg=50.0)

    @property
    def service_name(self) -> str:
        return "Dry Cleaning"

    def calculate_price(self, weight_kg: float) -> float:
        return round(weight_kg * self._rate_per_kg, 2)


class Ironing(LaundryService):
    """Pressing and ironing service only."""

    def __init__(self):
        super().__init__(rate_per_kg=50.0)

    @property
    def service_name(self) -> str:
        return "Ironing"

    def calculate_price(self, weight_kg: float) -> float:
        return round(weight_kg * self._rate_per_kg, 2)


class ServiceFactory:
    """Helper factory to instantiate the correct LaundryService subclass."""

    _services = {
        "Wash and Fold": WashAndFold,
        "Dry Cleaning": DryCleaning,
        "Ironing": Ironing,
    }

    @classmethod
    def get_service(cls, service_type: str) -> LaundryService:
        service_cls = cls._services.get(service_type)
        if not service_cls:
            raise ValueError(f"Unsupported service type: '{service_type}'")
        return service_cls()

    @classmethod
    def available_services(cls) -> list[str]:
        return list(cls._services.keys())


class LaundryOrder:
    """Encapsulates a single laundry order record and its pricing logic."""

    VALID_STATUSES = ("Pending", "In Progress", "Ready", "Completed")

    def __init__(
        self,
        customer_name: str,
        service_type: str,
        weight_kg: float,
        status: str = "Pending",
        order_id: int | None = None,
        total_price: float | None = None,
    ):
        self.__order_id = order_id
        self.customer_name = customer_name  # Uses setter validation
        self.__service: LaundryService = ServiceFactory.get_service(service_type)
        self.weight_kg = weight_kg          # Uses setter validation & price calc
        self.status = status                # Uses setter validation

        # Preserve stored price if loaded from DB; otherwise compute polymorphically
        if total_price is not None:
            self.__total_price = round(float(total_price), 2)

    @property
    def order_id(self) -> int | None:
        return self.__order_id

    @property
    def customer_name(self) -> str:
        return self.__customer_name

    @customer_name.setter
    def customer_name(self, value: str):
        if not value or not value.strip():
            raise ValueError("Customer name cannot be empty.")
        self.__customer_name = value.strip()

    @property
    def service_type(self) -> str:
        return self.__service.service_name

    @property
    def weight_kg(self) -> float:
        return self.__weight_kg

    @weight_kg.setter
    def weight_kg(self, value: float):
        if value <= 0:
            raise ValueError("Weight must be greater than 0 kg.")
        self.__weight_kg = round(float(value), 2)
        # Polymorphic call: delegates calculation to the specific service subclass
        self.__total_price = self.__service.calculate_price(self.__weight_kg)

    @property
    def status(self) -> str:
        return self.__status

    @status.setter
    def status(self, value: str):
        if value not in self.VALID_STATUSES:
            raise ValueError(f"Invalid status '{value}'. Must be one of {self.VALID_STATUSES}.")
        self.__status = value

    @property
    def total_price(self) -> float:
        return self.__total_price

    @staticmethod
    def calculate_total_sales(orders: list["LaundryOrder"], completed_only: bool = True) -> float:
        """Compute total revenue across a list of LaundryOrder objects (Completed orders by default)."""
        if completed_only:
            return round(sum(o.total_price for o in orders if o.status == "Completed"), 2)
        return round(sum(o.total_price for o in orders), 2)