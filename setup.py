"""Setup configuration for Deribit Price Tracker."""

from setuptools import find_packages, setup

setup(
    name="deribit-price-tracker",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "fastapi==0.109.0",
        "uvicorn[standard]==0.27.0",
        "sqlalchemy==2.0.25",
        "celery==5.3.6",
        "redis==5.0.1",
        "aiohttp==3.9.1",
        "pydantic==2.5.3",
        "pydantic-settings==2.1.0",
        "psycopg2-binary==2.9.9",
        "python-dotenv==1.0.0",
    ],
    extras_require={
        "test": [
            "hypothesis==6.98.3",
            "pytest==7.4.4",
            "pytest-asyncio==0.23.3",
        ],
        "dev": [
            "mypy==1.8.0",
            "black==24.1.1",
            "flake8==7.0.0",
        ],
    },
    python_requires=">=3.11",
)
