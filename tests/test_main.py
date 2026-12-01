import datetime as dt
import tempfile
import unittest
from pathlib import Path
from main import add_bike, connect, due_services, record_service, update_odometer

class BikeLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.conn = connect(Path(self.temp.name) / "test.db")
        self.bike = add_bike(self.conn, "Commuter", 1200)
    def tearDown(self):
        self.conn.close(); self.temp.cleanup()
    def test_registration(self):
        row = self.conn.execute("SELECT name,odometer_km FROM bikes WHERE id=?", (self.bike,)).fetchone()
        self.assertEqual((row["name"], row["odometer_km"]), ("Commuter", 1200))
    def test_odometer_cannot_decrease(self):
        with self.assertRaises(ValueError): update_odometer(self.conn, self.bike, 1199)
    def test_distance_interval(self):
        record_service(self.conn,self.bike,"Chain",1200,"2026-01-01",interval_km=500)
        update_odometer(self.conn,self.bike,1700)
        self.assertEqual(due_services(self.conn,dt.date(2026,2,1))[0]["reasons"],["distance"])
    def test_date_interval(self):
        record_service(self.conn,self.bike,"Brake check",1200,"2026-01-01",interval_days=30)
        self.assertEqual(due_services(self.conn,dt.date(2026,1,31))[0]["reasons"],["date"])
    def test_interval_required(self):
        with self.assertRaises(ValueError):
            record_service(self.conn,self.bike,"Chain",1200,"2026-01-01")

if __name__ == "__main__": unittest.main()
