
# LibraryApp

Lasītāju apkalpošanas sistēma bibliotēkā.

Individuālais projekts 2 — Transporta un sakaru institūts.

## Tehnoloģijas

- Python 3.14
- Django 5.2
- PostgreSQL 18
- Docker Compose
- HTML, CSS

## Palaišana

Nepieciešams Docker ar Docker Compose atbalstu.

1. Lejupielādēt projekta pirmkodu.
2. Projekta saknes direktorijā izveidot `.env` failu no `.env.example`:

   ```bash
   cp .env.example .env
   ```

3. Palaist lietojumprogrammu:

   ```bash
   docker compose up -d --build
   ```

4. Atvērt pārlūkprogrammā:

   http://localhost:8000

Pirmās palaišanas laikā tukšā PostgreSQL datubāzē automātiski tiek importēts `database/init/01-library.sql`, kurā ir demonstrācijas dati.

Ja nepieciešams, Django migrācijas var izpildīt ar:

```bash
docker compose exec web python manage.py migrate
```

## Apturēšana

```bash
docker compose down
```

## Piezīmes

Digitālo izdevumu demonstrācijas PDF faili atrodas `media/library_items/` direktorijā.

Komanda `docker compose down -v` dzēš arī datubāzes Docker datu sējumu.
