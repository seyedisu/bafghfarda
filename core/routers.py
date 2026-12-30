class OldNewsRouter:

    router_app_labels = {"old_news"}

    def db_for_read(self, model, **hints):
        if model._meta.app_label in self.router_app_labels:
            return "old"
        return None

    def db_for_write(self, model, **hints):
        if model._meta.app_label in self.router_app_labels:
            return "old"
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hings):
        if app_label in self.router_app_labels:
            return False
        return None