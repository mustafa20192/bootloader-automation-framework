from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="bootloader-fw-automation",
    version="0.1.0",
    author="Steven Shehabi",
    author_email="mtm20192@gmail.com",mtm20192@gmail.com",
    description="Professional bootloader firmware automation framework",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/mustafa20192/bootloader-automation-framework",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Testing",
        "Topic :: System :: Hardware",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "pytest>=7.4.0",
        "pytest-html>=3.2.0",
        "pytest-cov>=4.1.0",
        "pyyaml>=6.0",
        "colorama>=0.4.6",
        "tabulate>=0.9.0",
    ],
)
