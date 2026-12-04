from app.core.config import Settings


def test_postgres_urls_are_normalized_for_async_engine() -> None:
    secret = "test-secret-key-with-at-least-thirty-two-characters"
    for scheme in ("postgres://", "postgresql://"):
        settings = Settings(
            database_url=f"{scheme}user:password@db.example.com:5432/expense_tracker",
            jwt_secret_key=secret,
        )
        assert settings.database_url == (
            "postgresql+asyncpg://user:password@db.example.com:5432/expense_tracker"
        )

