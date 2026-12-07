import sqlite3
import hashlib
import secrets
import hmac
from pathlib import Path


DATABASE = Path(__file__).resolve().parent.parent / "onedevos.db"


class BrukerService:

    def __init__(self):
        self.opprett_database()
        self.opprett_testbrukere()

    def opprett_database(self):
        tilkobling = sqlite3.connect(DATABASE)
        peker = tilkobling.cursor()

        peker.execute("""
            CREATE TABLE IF NOT EXISTS brukere (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                navn TEXT NOT NULL,
                brukernavn TEXT UNIQUE NOT NULL,
                passord_hash TEXT NOT NULL,
                salt TEXT NOT NULL
            )
        """)

        tilkobling.commit()
        tilkobling.close()

    def lag_passord_hash(self, passord, salt):
        return hashlib.pbkdf2_hmac(
            "sha256",
            passord.encode("utf-8"),
            bytes.fromhex(salt),
            200000
        ).hex()

    def opprett_testbrukere(self):
        tilkobling = sqlite3.connect(DATABASE)
        peker = tilkobling.cursor()

        testbrukere = [
            ("Ola Hansen", "ola", "1234"),
            ("Kari Nordmann", "kari", "1234")
        ]

        for navn, brukernavn, passord in testbrukere:
            salt = secrets.token_hex(16)
            passord_hash = self.lag_passord_hash(passord, salt)

            peker.execute("""
                INSERT OR IGNORE INTO brukere
                (navn, brukernavn, passord_hash, salt)
                VALUES (?, ?, ?, ?)
            """, (navn, brukernavn, passord_hash, salt))

        tilkobling.commit()
        tilkobling.close()

    def logg_inn(self, brukernavn, passord):
        tilkobling = sqlite3.connect(DATABASE)
        tilkobling.row_factory = sqlite3.Row
        peker = tilkobling.cursor()

        peker.execute(
            "SELECT * FROM brukere WHERE brukernavn = ?",
            (brukernavn,)
        )

        bruker = peker.fetchone()
        tilkobling.close()

        if bruker is None:
            return None

        passord_hash = self.lag_passord_hash(
            passord,
            bruker["salt"]
        )

        if hmac.compare_digest(passord_hash, bruker["passord_hash"]):
            return {
                "id": bruker["id"],
                "navn": bruker["navn"],
                "brukernavn": bruker["brukernavn"]
            }

        return None
