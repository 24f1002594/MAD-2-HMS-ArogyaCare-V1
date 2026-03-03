from flask_caching import Cache

# Shared cache instance — initialised in app.py via cache.init_app(app)
cache = Cache()
