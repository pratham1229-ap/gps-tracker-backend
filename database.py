from sqlalchemy import create_engine, text

# This connects Python to your PostgreSQL
DATABASE_URL = "postgresql://postgres:1229@localhost:5432/gpstracker"

engine = create_engine(DATABASE_URL)

def test_connection():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        print("Database connected successfully!")

test_connection()
