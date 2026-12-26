# Flask MySQL CRUD

## Setup (Windows)
1. Start MySQL (for example from XAMPP).
2. Create the tables: import `schema.sql` in phpMyAdmin, or run `mysql -u root < schema.sql`
3. In this folder:

        python -m venv venv
        venv\Scripts\activate
        pip install -r requirements.txt
        python app.py

4. Open http://127.0.0.1:5000 and register an account.

Settings come from the environment variables `SECRET_KEY`, `MYSQL_HOST`, `MYSQL_USER`,
`MYSQL_PASSWORD`, `MYSQL_DB` and `FLASK_DEBUG=1`.

If you already had an `auth_users` table, make sure the password column is long enough:

    ALTER TABLE auth_users MODIFY password VARCHAR(255) NOT NULL;
