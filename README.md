# pynpi

<div align="center">

![pynpi](images/pynpi_logo.png)

**A fast, open-source desktop tool and CLI for validating NPI numbers and comparing provider data against the NPPES Registry.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PySide6](https://img.shields.io/badge/GUI-PySide6-green.svg)](https://www.qt.io/qt-for-python)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

[Installation](#installation) • [Quick Start](#quick-start) • [Batch CLI](#batch-validation-cli-no-gui) • [Documentation](#documentation) • [Contributing](#contributing)

</div>

---

## Overview

**pynpi** is a Python application that helps healthcare organizations validate provider information against the official NPPES (National Plan and Provider Enumeration System) NPI Registry. Whether you need to verify a single NPI or validate thousands of provider records, you can use the **desktop app** (spreadsheet-style UI) or the **`pynpi-batch` CLI** for unattended file-in / file-out runs and automation.

## Features

- **Real-Time NPI Validation** – Validate individual NPIs instantly via the NPPES API
- **Spreadsheet Interface** – Excel-like workspace for manual data entry and bulk validation
- **Batch Processing** – Validate entire CSV/Excel files with provider data
- **Batch CLI (`pynpi-batch`)** – No-GUI validation with enrollment-style Excel workbooks (Summary, Needs attention, Mismatch detail) or CSV summary; same engine as the GUI
- **Smart Comparison** – Side-by-side comparison of your data vs. registry fields with mismatch highlighting
- **Export Results** – Export validation results to CSV or Excel format with detailed mismatch reports
- **Auto-Save** – Automatic saving of your work to prevent data loss
- **Modern GUI** – Beautiful, responsive interface built with PySide6 (Qt)
- **Local Caching** – SQLite cache for faster repeated lookups
- **Update Checks** – Built-in version checking for latest releases

## Screenshots

### Main Spreadsheet Interface
![Main Interface](images/main_interface.png)
*The spreadsheet-like interface allows you to enter, import, and validate provider data in real-time.*

> **Note**: Screenshots coming soon! Check back after the first release.

## Installation

### Option 1: Install from Source (Development)

```bash
# Clone the repository
git clone https://github.com/shalofty/pynpi.git
cd pynpi

# Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode with dev dependencies
pip install -e ".[dev]"
```

### Option 2: Install from PyPI (Coming Soon)

```bash
pip install pynpi
```

### Option 3: Download Binary Executable

For non-technical users, standalone executables are available for Windows, macOS, and Linux:

- **Windows**: [Download pynpi-Windows-x64.exe](https://github.com/shalofty/pynpi/releases/latest)
- **macOS**: [Download pynpi-macOS-x64.dmg](https://github.com/shalofty/pynpi/releases/latest)
- **Linux**: [Download pynpi-Linux-x64.AppImage](https://github.com/shalofty/pynpi/releases/latest)

Visit the [Releases](https://github.com/shalofty/pynpi/releases) page for all available downloads.

## Quick Start

### Running the Application

```bash
# If installed via pip
pynpi

# Or run directly from source
python -m pynpi.app
```

### Batch validation CLI (no GUI)

For **CSV or Excel rosters** without opening the desktop app, use **`pynpi-batch`**. It writes an **`.xlsx`** workbook (multiple sheets) or a **`.csv`** summary.

```bash
pynpi-batch validate -i ./roster.csv -o ./results.xlsx
```

Optional JSON **column mapping** and flags for Excel sheets, exit codes, and logging are documented in the **[Batch CLI user guide](docs/cli-batch-validation-user-guide.md)**.

You can also run:

```bash
python -m pynpi.cli.main validate --help
```

### Basic Workflow (desktop app)

1. **Open the application** – Launch pynpi from your terminal or desktop shortcut
2. **Enter or import data** – Type NPIs directly into the spreadsheet or import a CSV/Excel file
3. **Validate** – Click the "Validate" button to check all NPIs against the NPPES registry
4. **Review results** – Compare your data with registry information in color-coded rows
5. **Copy-up data** – Use the copy-up feature to overwrite your data with verified registry information
6. **Export** – Export your validated results to a new CSV or Excel file

### Example: Validating a Single NPI

```
1. Open pynpi
2. Enter NPI in the first row: 1003782970
3. Click "Validate" or right-click the row → "Validate Row"
4. Review the registry comparison row showing all available fields
5. Optionally copy registry data to your row using the copy-up feature
```

## Documentation

In [`docs/`](docs/):

- **[Batch CLI user guide](docs/cli-batch-validation-user-guide.md)** – How to run `pynpi-batch`, mapping files, output formats, exit codes, troubleshooting
- **[Batch CLI vision](docs/cli-batch-validation-vision.md)** – Product and technical vision for the command-line batch path
- **[Vision & Goals](docs/vision.md)** – Project overview and requirements
- **[Architecture](docs/architecture.md)** – System design and structure
- **[Deployment Guide](docs/deployment.md)** – Building and distributing the application
- **[Versioning Strategy](docs/versioning.md)** – Version management approach

At the repository root:

- **[Roadmap](roadmap.md)** – Planned GUI features and improvements (batch CLI is documented above)

For developers, see the [Contributing](#contributing) section below.

## Architecture Overview

pynpi follows a **layered/hexagonal architecture** with **MVVM pattern** for the GUI:

```
┌─────────────────────────────────────────────────────────┐
│                  GUI Layer (PySide6)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Widgets    │  │  ViewModels  │  │  Main Window │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                         ↓ ↑
┌─────────────────────────────────────────────────────────┐
│              Application Services Layer                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Lookup      │  │    Batch     │  │   Export     │  │
│  │  Service     │  │   Service    │  │   Service    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                         ↓ ↑
┌─────────────────────────────────────────────────────────┐
│                 Domain Layer (Models)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Provider    │  │ Validation   │  │  Exceptions  │  │
│  │   Record     │  │   Result     │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                         ↓ ↑
┌─────────────────────────────────────────────────────────┐
│            Infrastructure Layer                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   NPPES      │  │    Cache     │  │  File I/O    │  │
│  │   Client     │  │   (SQLite)   │  │  (CSV/XLSX)  │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

**Key Principles:**
- **Separation of Concerns** – Clear boundaries between presentation, business logic, and infrastructure
- **Dependency Inversion** – Domain layer doesn't depend on infrastructure details
- **Testability** – Each layer can be tested independently
- **Maintainability** – Easy to modify or extend features without affecting other parts

For layered design detail, see [Architecture](docs/architecture.md). The CLI reuses the same application and domain services as the GUI; see also [Batch CLI vision](docs/cli-batch-validation-vision.md).

## Roadmap

### Current (v0.1.0)
- Live validation spreadsheet interface
- **`pynpi-batch` CLI** – batch validate CSV/Excel to `.xlsx` (enrollment workbook) or `.csv` summary
- Import/export CSV and Excel files
- NPI validation against NPPES registry
- Side-by-side data comparison
- Copy-up feature for merging registry data
- Auto-save functionality

### Planned Features

#### High Priority
- **Row Management** – Insert, delete, and duplicate rows with keyboard shortcuts
- **Find & Replace** – Search and replace across all columns (Ctrl+F, Ctrl+H)
- **Copy/Paste** – Excel-like clipboard operations with smart paste
- **Column Reordering** – Drag-and-drop column headers to reorder

#### Medium Priority
- **Column Visibility Toggle** – Show/hide columns via context menu or toolbar
- **Cell Navigation** – Enhanced keyboard navigation (Tab, Enter, Arrow keys)
- **Freeze Panes** – Lock first N columns or rows while scrolling
- **Cell Validation** – Real-time validation with error tooltips (NPI format, dates, etc.)
- **Enhanced Undo/Redo** – Expand undo system to track all edits, deletions, and insertions

#### Low Priority
- **Column Auto-Fit** – Double-click header to auto-fit content width
- **Row Highlighting** – Highlight entire row/column on hover or selection
- **Column Grouping** – Group related columns with collapse/expand
- **Data Type Formatting** – Automatic formatting for dates, phone numbers, etc.
- **Save/Load Workspace** – Save column order, widths, and visibility preferences
- **Conditional Formatting** – Color-code cells based on validation rules

### Implementation Priority

**Quick Wins** (Easy to Implement)
1. Column drag-and-drop reordering
2. Row insert/delete (keyboard shortcuts)
3. Find & Replace dialog
4. Column auto-fit (double-click header)
5. Freeze panes (lock first column)

**Medium Complexity**
- Column visibility toggle
- Copy/paste with smart paste
- Enhanced undo/redo stack
- Cell validation rules

**Higher Complexity**
- Column grouping with collapse/expand
- Conditional formatting engine
- Workspace save/load system

See the [Roadmap](roadmap.md) for the complete feature list with detailed descriptions, implementation notes, and complexity assessments.

## Contributing

Contributions are welcome! Here's how you can help:

### Development Setup

1. **Fork and clone the repository**
   ```bash
   git clone https://github.com/your-username/pynpi.git
   cd pynpi
   ```

2. **Set up your environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -e ".[dev]"
   ```

3. **Make your changes**
   - Create a feature branch: `git checkout -b feature/your-feature-name`
   - Make your changes following the coding standards below

4. **Test your changes**
   ```bash
   # Run tests
   pytest
   
   # Run linting
   ruff check src tests
   black --check src tests
   ```

5. **Submit a pull request**
   - Push your branch: `git push origin feature/your-feature-name`
   - Open a PR on GitHub with a clear description

### Coding Standards

- **Code Style**: We use [Black](https://black.readthedocs.io/) with 100-character line length
- **Linting**: [Ruff](https://ruff.rs/) for fast Python linting
- **Testing**: [pytest](https://pytest.org/) and [pytest-qt](https://pytest-qt.readthedocs.io/) for GUI tests
- **Type Hints**: Type hints are encouraged but not strictly required
- **Docstrings**: Follow Google-style docstrings for public APIs

### Branch Naming

- `feature/` – New features
- `fix/` – Bug fixes
- `docs/` – Documentation updates
- `refactor/` – Code refactoring

### Issue Reporting

Found a bug or have a feature request? [Open an issue](https://github.com/shalofty/pynpi/issues) with:
- A clear title and description
- Steps to reproduce (for bugs)
- Expected vs. actual behavior
- Screenshots (if applicable)

## Requirements

- **Python**: 3.10 or higher
- **Operating System**: Windows 10+, macOS 10.15+, or Linux (Ubuntu 20.04+)
- **Dependencies**: See [`pyproject.toml`](pyproject.toml) for the complete list

## License

This project is licensed under the **MIT License** – see the [LICENSE](LICENSE) file for details.

**Note**: The **desktop GUI** uses **PySide6** (Qt for Python), which is available under the **LGPL v3** license. See [`docs/lgpl.md`](docs/lgpl.md) for LGPL compliance information. The **`pynpi-batch` CLI** does not load PySide6.

## Acknowledgments

Built by **Stephan Haloftis**

Inspired by the Python community and modern healthcare tooling. Special thanks to:

- The **NPPES** team at CMS for providing the public API
- **Qt Project** for PySide6
- All contributors and users who help improve pynpi

## Support

- **Issues**: [GitHub Issues](https://github.com/shalofty/pynpi/issues)
- **Discussions**: [GitHub Discussions](https://github.com/shalofty/pynpi/discussions)
- **Releases**: [GitHub Releases](https://github.com/shalofty/pynpi/releases)

---

<div align="center">

Made for the healthcare community

**[Back to Top](#pynpi)**

</div>
