from flask import Flask
from flask_security import Security

from config import config
from database import db
from user_datastore import user_datastore

def create_app():
    app = Flask(__name__)
    app.config.from_object(config)

    db.init_app(app)
    Security(app, user_datastore)

    return app

app = create_app()
