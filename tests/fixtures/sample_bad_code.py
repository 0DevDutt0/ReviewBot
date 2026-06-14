"""Sample code containing deliberate anti-patterns for ReviewBot demo and testing."""

from os import *  # noqa: F403 — intentional star import for testing


class DatabaseConnection:
    def __init__(self):
        self.host = "localhost"
        self.port = 5432


class UserRepository:
    def __init__(self):
        self.db = DatabaseConnection()


class CacheManager:
    def __init__(self):
        self.store = {}


class EmailService:
    def __init__(self):
        self.smtp_host = "smtp.example.com"


class NotificationService:
    def __init__(self):
        self.email = EmailService()


GLOBAL_COUNTER = 0


class GodClass:
    """Class with tight coupling — instantiates 4+ concrete classes."""

    def __init__(self):
        self.db = DatabaseConnection()
        self.repo = UserRepository()
        self.cache = CacheManager()
        self.email = EmailService()
        self.notif = NotificationService()

    def process_users(self, user_ids, include_deleted, apply_filters, send_email, notify_admin, use_cache, batch_size):
        """Function with 7 parameters and many issues."""
        results = []
        for uid in user_ids:
            user = self.db.host  # N+1 pattern simulation
            results.append(user)
        return results

    def fetch_and_process_and_save_and_notify_users_with_all_features_enabled(self):
        """God function that does too many things — exceeds 50 lines."""
        users = []
        for i in range(100):
            users.append({"id": i, "name": f"user_{i}"})

        processed = []
        for user in users:
            if user["id"] % 2 == 0:
                processed.append(user)
            elif user["id"] % 3 == 0:
                processed.append(user)
            elif user["id"] % 5 == 0:
                processed.append(user)
            elif user["id"] % 7 == 0:
                processed.append(user)
            elif user["id"] % 11 == 0:
                processed.append(user)
            else:
                pass

        filtered = []
        for p in processed:
            name = p.get("name", "")
            if name.startswith("user_0"):
                filtered.append(p)
            elif name.startswith("user_1"):
                filtered.append(p)
            elif name.startswith("user_2"):
                filtered.append(p)
            else:
                filtered.append(p)

        final = []
        for f in filtered:
            result = {
                "id": f["id"],
                "name": f["name"],
                "processed": True,
                "timestamp": "2024-01-01",
                "version": 1,
                "active": True,
            }
            final.append(result)

        for item in final:
            if item["active"]:
                print(item)
            self.email.smtp_host  # feature envy on email

        notify_list = [u for u in final if u["id"] > 50]
        for n in notify_list:
            self.notif.email  # more feature envy

        if not final:
            return []

        return final

    def read_config(self):
        """Missing error handling around file I/O."""
        f = open("config.txt")  # no try/except
        data = f.read()
        f.close()
        return data


def accumulate(items=[]):  # mutable default argument
    """Append and return — but shares the list across calls."""
    items.append("new_item")
    return items


def risky_operation():
    try:
        _result = 1 / 0  # noqa: F841
    except:  # noqa: E722 — intentional bare except for testing
        pass


def increment_global():
    global GLOBAL_COUNTER  # global mutation
    GLOBAL_COUNTER += 1
    return GLOBAL_COUNTER


def dead_code_example():
    return 42
    print("this is never reached")  # dead code


def feature_envy_example(order):
    """Accesses order attributes too many times — should be a method on Order."""
    total = order.price * order.quantity
    tax = order.price * order.tax_rate
    discount = order.price * order.discount
    final = total + tax - discount
    return final
