from setuptools import setup, find_packages

setup(
    name="modelp",
    version="0.1.0",
    description="ModelPulse SDK — instrument ML models with 3 lines of code",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "redis>=4.0.0",
    ],
    extras_require={
        "api": [],  # Uses stdlib urllib, no extra deps
    },
)
