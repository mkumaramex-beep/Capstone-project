"""Load the cleaned care tables into a local SQLite database."""
import csv
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "data/care.db"
TABLE_FILES = {
    "subscribers": ROOT / "data/clean/subscribers.csv",
    "monthly_usage": ROOT / "data/clean/monthly_usage.csv",
    "tickets": ROOT / "data/clean/tickets.csv",
    "agents": ROOT / "data/agents.csv",
}


def _rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def main():
    DATABASE.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DATABASE) as connection:
        connection.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
        for table in reversed(TABLE_FILES):
            connection.execute(f'DELETE FROM "{table}"')
        for table, path in TABLE_FILES.items():
            columns, rows = _rows(path)
            quoted_columns = ", ".join(f'"{column}"' for column in columns)
            placeholders = ", ".join("?" for _ in columns)
            connection.executemany(
                f'INSERT INTO "{table}" ({quoted_columns}) VALUES ({placeholders})',
                [[row[column] for column in columns] for row in rows],
            )
        query = (ROOT / "queries.sql").read_text(encoding="utf-8")
        result = connection.execute(query).fetchall()
        columns = [description[0] for description in connection.execute(query).description]

    with (ROOT / "outputs/sql_sample_query.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(result)


if __name__ == "__main__":
    main()
