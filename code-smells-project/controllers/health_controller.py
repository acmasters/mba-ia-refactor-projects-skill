class HealthController:
    def __init__(self, db, settings):
        self._db = db
        self._settings = settings

    def check(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": self._db.counts(),
            "versao": self._settings.version,
            "ambiente": self._settings.environment,
        }, 200
