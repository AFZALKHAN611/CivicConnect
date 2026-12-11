import os
from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()


class Config:

    SECRET_KEY = os.environ["SECRET_KEY"]

    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+pymysql",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=os.environ["DB_NAME"],
        query={
            "ssl_ca": "/etc/ssl/certs/ca-certificates.crt",
            "ssl_verify_cert": "true",
            "ssl_verify_identity": "true"
        }
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False