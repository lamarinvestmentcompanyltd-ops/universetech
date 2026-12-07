"""A database cache that can never take the site down.

Rate limits and login lock-outs are stored in a small database table (shared by all workers, kept across redeploys).
If that table does not exist yet (for example `migrate` has not been run after an update), this backend quietly uses
per-process memory instead of raising an error, and writes one warning to the log. Once the table exists it is used again.
"""
import logging

from django.core.cache.backends.db import DatabaseCache
from django.core.cache.backends.locmem import LocMemCache
from django.db import DatabaseError

log = logging.getLogger("ut.cache")


class SafeDatabaseCache(DatabaseCache):
    def __init__(self, table, params):
        super().__init__(table, params)
        self._fallback = LocMemCache("ut-cache-fallback", params)
        self._warned = False

    def _note(self):
        if not self._warned:
            self._warned = True
            log.warning("Cache table %r is not available; using memory instead. Run: python manage.py migrate "
                        "(or python manage.py createcachetable)", self.cache_model_class._meta.db_table)


def _guard(name):
    def method(self, *args, **kwargs):
        try:
            return getattr(super(SafeDatabaseCache, self), name)(*args, **kwargs)
        except DatabaseError:
            self._note()
            return getattr(self._fallback, name)(*args, **kwargs)
    method.__name__ = name
    return method


for _name in ("get", "get_many", "set", "set_many", "add", "touch", "delete", "delete_many", "has_key", "clear"):
    setattr(SafeDatabaseCache, _name, _guard(_name))
